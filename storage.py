"""Private deployment. Postgres selects authorized revisions before either search."""
import json
import os
from dataclasses import dataclass
from functools import lru_cache
from uuid import uuid4

import psycopg
import requests
from psycopg.types.json import Jsonb
from psycopg.rows import dict_row
from langchain_core.documents import Document
from rag_engine import Workspace, digest, parse_pdf, sha256
from src.config import Config, get_embeddings


@dataclass(frozen=True)
class Principal:
    uid: str
    team: str
    role: str

    @property
    def editor(self):
        return self.role in ("editor", "admin")

    def visible(self, row):
        return row["team"] == self.team and (
            row["audience"] == "team" or row["audience"] == self.role or self.role == "admin")


def authenticate(token):
    """Resolve the user on the server. Never trust client-submitted role claims."""
    url = os.environ["SUPABASE_URL"].rstrip("/")
    if not url.startswith("https://"):
        raise PermissionError
    r = requests.get(url + "/auth/v1/user",
                     headers={"apikey":os.environ["SUPABASE_ANON_KEY"],"Authorization":"Bearer "+token},
                     timeout=8, allow_redirects=False)
    if r.status_code != 200:
        raise PermissionError
    uid = r.json()["id"]
    member = json.loads(os.environ["RAG_MEMBERS"]).get(uid)
    if not member or not member.get("team") or member.get("role") not in ("viewer","editor","admin"):
        raise PermissionError
    return Principal(uid, member["team"], member["role"])


def db():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row, connect_timeout=5)


def init():
    with db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS revisions(
            team text, logical text, name text, version int, revision text PRIMARY KEY,
            audience text, hash text, passages jsonb, embedding text, active boolean,
            created timestamptz DEFAULT now(), UNIQUE(team,logical,version))""")
        conn.execute("""CREATE UNIQUE INDEX IF NOT EXISTS current_pdf ON revisions(team,logical) WHERE active""")
        conn.execute("""CREATE TABLE IF NOT EXISTS activity(
            id text PRIMARY KEY, team text, uid text, metrics jsonb, rating int,
            created timestamptz DEFAULT now())""")


@lru_cache(maxsize=1)
def vectors():
    from qdrant_client import QdrantClient
    return QdrantClient(url=os.environ["QDRANT_URL"], api_key=os.getenv("QDRANT_API_KEY"), timeout=30)


@lru_cache(maxsize=1)
def cache():
    import redis
    return redis.Redis.from_url(os.environ["REDIS_URL"], socket_timeout=2, socket_connect_timeout=2)


COLLECTION = "pdf_" + digest(Config.EMBEDDING_MODEL)[:16]


def write_points(revision, docs):
    from qdrant_client import models as m
    q = vectors()
    embeddings = get_embeddings()
    for i in range(0,len(docs),64):
        part = docs[i:i+64]
        batch = embeddings.embed_documents([d.page_content for d in part])
        if not i and not q.collection_exists(COLLECTION):
            try:
                q.create_collection(COLLECTION, vectors_config=m.VectorParams(
                    size=len(batch[0]), distance=m.Distance.COSINE))
            except Exception:
                if not q.collection_exists(COLLECTION):
                    raise
        q.upsert(COLLECTION, points=[m.PointStruct(id=str(uuid4()),vector=v,
                 payload={"revision":revision,"index":i+j}) for j,v in enumerate(batch)], wait=True)


def ingest(user, name, data, audience="team", *, logical=None, ocr=False):
    if not user.editor or audience not in ("team","editor","admin") or (
            audience=="admin" and user.role!="admin"):
        raise PermissionError
    if not name.lower().endswith(".pdf") or len(name)>200 or not data.startswith(b"%PDF"):
        raise ValueError("PDF required")
    logical = logical or "upload:" + name
    fingerprint = sha256(data).hexdigest()
    with db() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (user.team,))
        prior = conn.execute("""SELECT * FROM revisions WHERE team=%s AND logical=%s
                             ORDER BY version DESC LIMIT 1""",(user.team,logical)).fetchone()
        if prior and not user.visible(prior):
            raise PermissionError
        if prior and prior["active"] and (prior["hash"],prior["audience"],prior["embedding"],prior["name"]) == (
                fingerprint,audience,Config.EMBEDDING_MODEL,name):
            return {"version":prior["version"],"duplicate":True}
        version = prior["version"]+1 if prior else 1
        docs = parse_pdf(data,name,ocr)
        total = conn.execute("""SELECT COALESCE(sum(jsonb_array_length(passages)),0) AS n FROM revisions
                            WHERE team=%s AND active AND logical<>%s""",(user.team,logical)).fetchone()["n"]
        if total + len(docs)>10000:
            raise ValueError("Team limit exceeded")
        revision = uuid4().hex
        for d in docs:
            d.metadata.update(version=version, revision=revision)
        write_points(revision,docs)
        conn.execute("UPDATE revisions SET active=false WHERE team=%s AND logical=%s AND active",
                     (user.team,logical))
        conn.execute("""INSERT INTO revisions(team,logical,name,version,revision,audience,hash,passages,
                     embedding,active) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,true)""",
                     (user.team,logical,name,version,revision,audience,fingerprint,
                      Jsonb([{"page_content":d.page_content,"metadata":d.metadata} for d in docs]),
                      Config.EMBEDDING_MODEL))
        return {"version":version,"count":len(docs),"revision":revision}


def catalog(user, history=False):
    with db() as conn:
        rows = conn.execute("""SELECT team,name,logical,version,revision,audience,active,created,
                         jsonb_array_length(passages) AS count FROM revisions
                         WHERE team=%s AND (active OR %s) ORDER BY created DESC""",
                         (user.team,history and user.role=="admin")).fetchall()
        return [r for r in rows if user.visible(r)]


def retire(user, revision):
    if user.role!="admin":
        raise PermissionError
    with db() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (user.team,))
        conn.execute("UPDATE revisions SET active=false WHERE team=%s AND revision=%s",
                     (user.team,revision))


def workspace(user):
    from qdrant_client import models as m
    with db() as conn:
        rows = conn.execute("""SELECT revision, name, passages FROM revisions WHERE active AND team=%s
                             AND embedding=%s AND (audience='team' OR audience=%s OR %s='admin')
                             ORDER BY revision""",(user.team,Config.EMBEDDING_MODEL,user.role,user.role)).fetchall()
    records = {r["revision"]:dict(revision=r["revision"],name=r["name"],
               docs=[Document(**d) for d in r["passages"]]) for r in rows}
    def dense(query, limit):
        if not records:
            return []
        filt = m.Filter(must=[m.FieldCondition(key="revision", match=m.MatchAny(any=list(records)))])
        points = vectors().query_points(collection_name=COLLECTION, query=get_embeddings().embed_query(query),
                                      query_filter=filt,limit=limit,with_payload=True).points
        return [records[p.payload["revision"]]["docs"][p.payload["index"]] for p in points
                if p.payload["revision"] in records]
    return Workspace(records,dense,cache(),scope=[user.team,user.role,user.uid])


def log(user, result):
    with db() as conn:
        conn.execute("INSERT INTO activity(id,team,uid,metrics) VALUES (%s,%s,%s,%s)",
                     (result["id"],user.team,user.uid,Jsonb(result["metrics"])))


def rate(user):
    key = "minute:"+digest([user.uid,user.team])
    calls,_ = cache().pipeline().incr(key).expire(key,60,nx=True).execute()
    return calls <= int(os.getenv("RAG_REQUESTS_PER_MINUTE","25"))

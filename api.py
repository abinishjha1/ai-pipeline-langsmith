"""Authenticated API for the separate private deployment."""
import json
from contextlib import asynccontextmanager
from uuid import UUID
from fastapi import FastAPI, Depends, File, Form, HTTPException, UploadFile
from fastapi.security import HTTPBearer
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from rag_engine import summarize
from src.providers import settings, SERVICES
import storage as store


@asynccontextmanager
async def lifespan(app):
    store.init()
    yield


app = FastAPI(title="RAG",lifespan=lifespan)
bearer = HTTPBearer()


def user(credentials=Depends(bearer)):
    try:
        return store.authenticate(credentials.credentials)
    except Exception:
        raise HTTPException(403,"Sign in with an authorized account")


def providers():
    return [p for p in SERVICES if all(settings(p))]


@app.get("/api/workspace")
def details(actor=Depends(user)):
    return dict(role=actor.role,documents=store.catalog(actor,True),providers=providers())


@app.post("/api/documents")
def add(file:UploadFile=File(...),audience:str=Form("team"),ocr:bool=Form(False),actor=Depends(user)):
    if not store.rate(actor):
        raise HTTPException(429,"Slow down")
    data=file.file.read(15*1024**2+1)
    if len(data)>15*1024**2:
        raise HTTPException(413,"15 MB maximum")
    try:
        return store.ingest(actor,file.filename or "",data,audience,ocr=ocr)
    except PermissionError:
        raise HTTPException(403,"Access denied")
    except ValueError:
        raise HTTPException(422,"Check file type, text, OCR or limits")


@app.delete("/api/documents/{revision}")
def remove(revision:UUID,actor=Depends(user)):
    if actor.role!="admin":
        raise HTTPException(403,"Admin required")
    store.retire(actor,revision.hex)
    return {"retired":True}


class Query(BaseModel):
    question:str=Field(min_length=1,max_length=2000)
    provider:str
    fallback:str|None=None
    session:UUID
    semantic:bool=True
    rerank:bool=True


@app.post("/api/ask")
def ask(q:Query,actor=Depends(user)):
    if not store.rate(actor):
        raise HTTPException(429,"Try again later")
    allowed=providers()
    if not q.question.strip() or q.provider not in allowed or (q.fallback and q.fallback not in allowed):
        raise HTTPException(422,"Check the model and question")
    engine=store.workspace(actor)
    if not engine.records:
        raise HTTPException(409,"No accessible indexed documents")
    key="chat:"+str(q.session)+":"+actor.uid+":"+actor.team+":"+actor.role+":"+engine.revision
    memory=json.loads(store.cache().get(key) or "[]")
    def events():
        try:
            secondary=(q.fallback,*settings(q.fallback)) if q.fallback and q.fallback!=q.provider else None
            for event in engine.ask(q.question,memory,(q.provider,*settings(q.provider)),fallback=secondary,
                                    semantic=q.semantic,rerank=q.rerank):
                if "result" in event:
                    result=event["result"]
                    store.log(actor,result)
                    store.cache().setex(key,1800,json.dumps([{"question":q.question,"answer":result["answer"][:900]}]))
                yield json.dumps(event)+"\n"
        except Exception:
            yield json.dumps({"error":"Request failed. Check model configuration and retry."})+"\n"
    return StreamingResponse(events(),media_type="application/x-ndjson",
                             headers={"Cache-Control":"no-store","X-Accel-Buffering":"no"})


@app.put("/api/feedback/{answer_id}")
def feedback(answer_id:UUID,rating:int,actor=Depends(user)):
    if rating not in (-1,1):
        raise HTTPException(422,"Expected 1 or -1")
    with store.db() as conn:
        row=conn.execute("UPDATE activity SET rating=%s WHERE team=%s AND uid=%s AND id=%s RETURNING id",
                         (rating,actor.team,actor.uid,answer_id.hex)).fetchone()
        if not row:
            raise HTTPException(404,"Answer not found")
        return row


@app.get("/api/metrics")
def metrics(actor=Depends(user)):
    with store.db() as conn:
        rows=conn.execute("""SELECT metrics, rating FROM activity WHERE team=%s AND (uid=%s OR %s)
                            AND created > now()-interval '30 days'""",
                          (actor.team,actor.uid,actor.role=="admin")).fetchall()
    return summarize([{**r["metrics"],"rating":r["rating"]} for r in rows])

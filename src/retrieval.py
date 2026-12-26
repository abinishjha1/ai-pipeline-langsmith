"""Session-local lexical retrieval and reciprocal rank fusion."""
import math
import re
from collections import Counter


def terms(text):
    return Counter(re.findall(r"[\w-]+", text.casefold()))


def identity(doc):
    return (doc.metadata.get("source_file"), doc.metadata.get("page"),
            doc.metadata.get("chunk_index"), doc.page_content)


class KeywordIndex:
    def __init__(self):
        self.rows = []
        self.df = Counter()
        self.total = 0

    def add(self, documents):
        for doc in documents:
            counts = terms(doc.page_content)
            length = sum(counts.values())
            self.rows.append((doc, counts, length))
            self.df.update(counts.keys())
            self.total += length

    def search(self, query, limit):
        if not self.total:
            return []
        n = len(self.rows)
        average = self.total / n
        weights = {t: math.log((n + 1) / (self.df[t] + .5)) for t in terms(query)}
        hits = []
        for doc, counts, length in self.rows:
            norm = 1.2 * (.25 + .75 * length / average)
            score = sum(w * counts[t] * 2.2 / (counts[t] + norm)
                        for t, w in weights.items() if counts[t])
            if score:
                hits.append((score, doc))
        return [doc for _, doc in sorted(hits, key=lambda h: -h[0])[:limit]]


def fuse(dense, lexical, limit):
    scores = Counter()
    docs = {}
    for ranking in (dense, lexical):
        for rank, doc in enumerate(ranking, 1):
            key = identity(doc)
            docs.setdefault(key, doc)
            scores[key] += 1 / (60 + rank)
    return [docs[key] for key, _ in scores.most_common(limit)]

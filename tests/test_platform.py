import io
import os
import shutil
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from langchain_core.documents import Document

import api
import storage
from rag_engine import Answers, Workspace, citations, compress, parse_pdf, rewrite, summarize

PDF = Path(__file__).parents[1] / 'sample_document.pdf'
MODEL = ('Gemini', 'test', 'dummy')


def test_cache_boundaries():
    cache = Answers()
    def lookup(q, scope='a'):
        return cache.lookup(scope, q, lambda _: [1., 0.], True)
    lookup('Is A required in 2025?')[2]({'answer': 'yes'})
    assert lookup('Is A required in 2025?')[1] == 'exact'
    assert lookup('Please is A mandatory in 2025?')[1] == 'semantic'
    assert lookup('Is A not required in 2025?')[1] == 'miss'
    assert lookup('Is A required in 2026?')[1] == 'miss'
    assert lookup('Is A required in 2025?', 'b')[1] == 'miss'


def test_references():
    assert citations('Yes [Source 2, 1]', 2) == [1, 2]
    assert not citations('Yes [2] [3]', 2)
    assert not citations('Yes', 2)
    history = [{'question':'Leave policy?', 'answer':'Annual leave'}]
    assert 'Annual leave' in rewrite('How long is it?', history)
    assert rewrite('Meal allowance?', history) == 'Meal allowance?'
    d = Document(page_content='alpha\nbeta')
    assert len(compress([d,d], 'alpha')) == 1
    assert len(compress([d], 'alpha', 5)[0].page_content) <= 5


def test_real_pdf_and_revision():
    with patch('src.vectorstore.qdrant_store.QdrantStore'):
        w = Workspace()
        data = PDF.read_bytes()
        assert w.add('a.pdf', data) > 0
        rev = w.revision
        assert not w.add('a.pdf', data)
        w.answers.local['stale'] = 1
        assert w.add('a.pdf', data+b'\n')
        assert w.records['a.pdf']['version'] == 2
        assert rev != w.revision and not w.answers.local


def test_stream_and_fallback():
    w = Workspace()
    w.retrieve = lambda *_: [Document(page_content='June', metadata={'page':1})]
    def stream(provider, *args):
        if provider == 'Gemini':
            raise RuntimeError
        yield 'June [Source 1]'
    def ask(primary=MODEL, **opts):
        return list(w.ask('When?', [], primary, semantic=False, **opts))[-1]['result']
    alt = ('OpenAI','test','dummy')
    assert ask(stream=stream, fallback=alt)['metrics']['calls'] == 2
    assert not ask(stream=lambda *_: iter(['Unsupported [3]']))['references']
    first = ask(alt, stream=stream)
    cached = ask(alt, stream=stream)
    assert cached['metrics']['calls'] == 0
    assert summarize([first['metrics'],cached['metrics']])['hits'] == 1
    def partial(*args):
        yield 'Draft'
        raise RuntimeError
    with pytest.raises(RuntimeError):
        ask(stream=partial, fallback=alt)


def test_permissions():
    v = storage.Principal('u','one','viewer')
    assert not v.visible(dict(team='two',audience='team'))
    assert not v.visible(dict(team='one',audience='editor'))
    with pytest.raises(PermissionError):
        storage.ingest(v,'a.pdf',b'%PDF')
    client = TestClient(api.app)
    assert client.get('/api/workspace').status_code in (401,403)
    api.app.dependency_overrides[api.user] = lambda: v
    try:
        assert client.delete('/api/documents/'+uuid4().hex).status_code == 403
        assert client.put('/api/feedback/'+uuid4().hex+'?rating=4').status_code == 422
    finally:
        api.app.dependency_overrides.clear()


@pytest.mark.skipif(not shutil.which('tesseract'), reason='Tesseract unavailable')
def test_scan(monkeypatch):
    from PIL import Image, ImageDraw, ImageFont
    monkeypatch.setenv('OCR_LANGS','eng')
    img = Image.new('RGB',(960,240),'white')
    ImageDraw.Draw(img).text((60,60),'Annual Leave Policy',fill='black',font=ImageFont.load_default(size=64))
    out = io.BytesIO()
    img.save(out,'PDF')
    assert 'leave' in parse_pdf(out.getvalue(),'scan.pdf',True)[0].page_content.lower()


@pytest.mark.skipif(os.getenv('RAG_TEST_SERVICES') != '1', reason='Needs disposable databases')
def test_private_services(monkeypatch):
    from qdrant_client import QdrantClient
    from langchain_core.embeddings import DeterministicFakeEmbedding
    q = QdrantClient(':memory:')
    monkeypatch.setattr(storage,'vectors',lambda:q)
    monkeypatch.setattr(storage,'get_embeddings',lambda:DeterministicFakeEmbedding(size=16))
    storage.init()
    admin = storage.Principal('a',uuid4().hex,'admin')
    viewer = storage.Principal('v',admin.team,'viewer')
    assert storage.rate(admin)
    data = PDF.read_bytes()
    first = storage.ingest(admin,'a.pdf',data,'admin')
    assert not storage.workspace(viewer).records
    assert storage.workspace(admin).retrieve('learning')
    second = storage.ingest(admin,'a.pdf',data,'team')
    assert second['version'] == 2
    assert first['revision'] not in storage.workspace(viewer).records
    assert storage.workspace(viewer).retrieve('learning')
    storage.retire(admin,second['revision'])
    assert not storage.workspace(viewer).records
    q.close()

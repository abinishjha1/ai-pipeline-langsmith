from unittest import TestCase
from unittest.mock import Mock, patch
from types import SimpleNamespace
from src.retrieval import KeywordIndex, fuse


class SearchTests(TestCase):
    def test_rare_id_and_duplicate(self):
        docs = [SimpleNamespace(page_content=t, metadata={})
                for t in ("Leave policy", "Policy HR-104", "Travel")]
        index = KeywordIndex()
        index.add(docs)
        lexical = index.search("HR-104", 4)
        self.assertEqual(lexical, [docs[1]])
        self.assertEqual(fuse(docs, lexical, 2), [docs[1], docs[0]])

    def test_empty(self):
        self.assertEqual(KeywordIndex().search("x", 3), [])


class SessionTests(TestCase):
    def test_cache_invalidation(self):
        from src.agents.rag_agent import RAGAgent
        from langchain_core.documents import Document
        doc = Document(page_content="Policy HR-104", metadata={"page": 1})
        store = Mock()
        store.similarity_search.return_value = [doc]
        with patch("src.agents.rag_agent.get_llm") as model:
            agent = RAGAgent(store)
            agent.pdf_processor.process_pdf_bytes = Mock(return_value=[doc])
            model.return_value.invoke.return_value.content = [{"type":"text", "text":"Policy [Source 1]"}]
            self.assertEqual(agent.add_pdf_bytes(b"a", "a.pdf"), 1)
            self.assertEqual(agent.add_pdf_bytes(b"a", "a.pdf"), 0)
            agent.query_documents("policy?")
            self.assertTrue(agent.query_documents("policy?")["cached"])
            self.assertEqual(model.return_value.invoke.call_count, 1)
            agent.add_pdf_bytes(b"b", "b.pdf")
            agent.query_documents("policy?")
            self.assertEqual(model.return_value.invoke.call_count, 2)
            agent.clear_documents()
            store.similarity_search.return_value = []
            self.assertFalse(agent.query_documents("policy?")["context_used"])

    def test_only_gemini_required(self):
        from src.config import Config
        with patch.object(Config, "OPENWEATHERMAP_API_KEY", None):
            with patch.object(Config, "GEMINI_API_KEY", "test"):
                self.assertTrue(Config.validate())
            with patch.object(Config, "GEMINI_API_KEY", None):
                with self.assertRaises(ValueError):
                    Config.validate()

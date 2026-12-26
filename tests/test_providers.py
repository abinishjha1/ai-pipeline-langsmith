from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from src.providers import client, settings


class ProviderTests(TestCase):
    def setUp(self):
        self.messages = [SimpleNamespace(content=text) for text in ("rules", "question")]

    @patch("src.providers.requests.post")
    def test_openai_compatible(self, post):
        post.return_value.json.return_value = {"choices": [{"message": {"content": "answer"}}]}
        for provider in ("Groq", "DeepSeek", "OpenAI", "OpenRouter", "Mistral"):
            model, _ = settings(provider)
            result = client(provider, model, "test").invoke(self.messages)
            self.assertEqual(result.content, "answer")
            args, kw = post.call_args
            self.assertTrue(args[0].endswith("/chat/completions"))
            self.assertFalse(kw["allow_redirects"])
            self.assertEqual(kw["headers"]["Authorization"], "Bearer test")
            self.assertEqual(kw["json"]["messages"][0]["role"], "system")

    @patch("src.providers.requests.post")
    def test_anthropic(self, post):
        post.return_value.json.return_value = {"content": [{"type":"text", "text":"reply"}]}
        result = client("Claude", "example", "test").invoke(self.messages)
        args, kw = post.call_args
        self.assertEqual(args[0], "https://api.anthropic.com/v1/messages")
        self.assertEqual(kw["json"]["system"], "rules")
        self.assertEqual(kw["headers"]["x-api-key"], "test")
        self.assertEqual(result.content[0]["text"], "reply")

    @patch("src.providers.get_llm")
    def test_gemini(self, chat):
        client("Gemini", "model", "test")
        chat.assert_called_once_with(temperature=0.2, model="model", key="test")

    def test_no_credentials(self):
        with self.assertRaises(ValueError):
            client("OpenAI", "example", "")

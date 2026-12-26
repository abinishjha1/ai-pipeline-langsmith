"""Provider-specific credentials and destinations. Visitors never set a base URL."""
import os
from types import SimpleNamespace
from urllib.parse import urlsplit

import requests
from src.config import Config, get_llm


# Display name -> environment prefix, default model, API root.
SERVICES = {
    "Gemini": ("GEMINI", Config.GEMINI_MODEL, ""),
    "OpenAI": ("OPENAI", "gpt-4.1-mini", "https://api.openai.com/v1"),
    "Claude": ("ANTHROPIC", "claude-sonnet-4-6", "https://api.anthropic.com/v1"),
    "Groq": ("GROQ", "llama-3.3-70b-versatile", "https://api.groq.com/openai/v1"),
    "DeepSeek": ("DEEPSEEK", "deepseek-v4-flash", "https://api.deepseek.com"),
    "OpenRouter": ("OPENROUTER", "openai/gpt-4.1-mini", "https://openrouter.ai/api/v1"),
    "Mistral": ("MISTRAL", "mistral-small-latest", "https://api.mistral.ai/v1"),
}
root = os.getenv("COMPATIBLE_BASE_URL", "").rstrip("/")
if root and urlsplit(root).scheme == "https" and urlsplit(root).hostname and os.getenv("COMPATIBLE_MODEL"):
    SERVICES["Custom"] = ("COMPATIBLE", os.environ["COMPATIBLE_MODEL"], root)


def settings(name):
    prefix, default, _ = SERVICES[name]
    key = Config.GEMINI_API_KEY if name == "Gemini" else os.getenv(prefix + "_API_KEY")
    return os.getenv(prefix + "_MODEL") or default, key


class RemoteChat:
    def __init__(self, provider, model, key):
        self.provider, self.model, self._key = provider, model, key

    def invoke(self, messages):
        system, user = (message.content for message in messages)
        claude = self.provider == "Claude"
        url = SERVICES[self.provider][2] + ("/messages" if claude else "/chat/completions")
        data = {"model": self.model, "messages": [{"role": "user", "content": user}]}
        if claude:
            headers = {"x-api-key": self._key, "anthropic-version": "2023-06-01"}
            data.update(system=system, max_tokens=1500)
        else:
            headers = {"Authorization": "Bearer " + self._key}
            data["messages"].insert(0, {"role": "system", "content": system})
        response = requests.post(url, headers=headers, json=data, timeout=(8, 90),
                                 allow_redirects=False)
        response.raise_for_status()
        result = response.json()
        content = result["content"] if claude else result["choices"][0]["message"]["content"]
        return SimpleNamespace(content=content)


def client(name, model, key):
    if not key or not model:
        raise ValueError("Missing model or key")
    if name == "Gemini":
        return get_llm(temperature=0.2, model=model, key=key)
    return RemoteChat(name, model, key)

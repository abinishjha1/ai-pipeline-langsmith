"""Configuration and environment setup for the AI pipeline."""

import os
from dotenv import load_dotenv
from functools import lru_cache
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_huggingface import HuggingFaceEmbeddings

# Load environment variables
load_dotenv()


class Config:
    """Application configuration."""
    
    # API Keys
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    OPENWEATHERMAP_API_KEY = os.getenv("OPENWEATHERMAP_API_KEY")
    LANGCHAIN_API_KEY = os.getenv("LANGCHAIN_API_KEY")
    
    # LangSmith settings
    LANGCHAIN_TRACING_V2 = os.getenv("LANGCHAIN_TRACING_V2", "false")
    LANGCHAIN_PROJECT = os.getenv("LANGCHAIN_PROJECT", "ai-pipeline-assignment")
    
    # Model settings
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
    
    # Embedding model (using free HuggingFace embeddings)
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    
    # Vector store settings
    QDRANT_COLLECTION_NAME = "pdf_documents"
    CHUNK_SIZE = 500
    CHUNK_OVERLAP = 50
    
    @classmethod
    def validate(cls) -> bool:
        """Validate that all required environment variables are set."""
        if not cls.GEMINI_API_KEY:
            raise ValueError("Set GEMINI_API_KEY or GOOGLE_API_KEY in Space secrets.")
        return True


def get_llm(temperature: float = 0.0, *, model=None, key=None) -> ChatGoogleGenerativeAI:
    """Get configured LLM instance using Gemini."""
    return ChatGoogleGenerativeAI(
        model=model or Config.GEMINI_MODEL,
        temperature=temperature,
        api_key=key or Config.GEMINI_API_KEY,
    )


def message_text(message):
    content = message.content
    if isinstance(content, str):
        return content
    return "".join(block if isinstance(block, str) else block.get("text", "")
                   for block in content if isinstance(block, str) or not block.get("thought"))


@lru_cache(maxsize=1)
def get_embeddings() -> HuggingFaceEmbeddings:
    """Get configured embeddings instance using HuggingFace (free, runs locally)."""
    return HuggingFaceEmbeddings(
        model_name=Config.EMBEDDING_MODEL,
    )

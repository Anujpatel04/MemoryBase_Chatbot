import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_name: str = "MemoryBasedChatbot"
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_chat_model: str = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
    openai_embed_model: str = os.getenv("OPENAI_EMBED_MODEL", "text-embedding-3-large")
    pinecone_api_key: str = os.getenv("PINECONE_API_KEY", "")
    pinecone_index: str = os.getenv("PINECONE_INDEX", "")
    pinecone_host: str = os.getenv("PINECONE_HOST", "")
    short_term_limit: int = int(os.getenv("SHORT_TERM_LIMIT", "8"))
    memory_top_k: int = int(os.getenv("MEMORY_TOP_K", "5"))


def get_settings() -> Settings:
    return Settings()

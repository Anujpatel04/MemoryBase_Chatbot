import os

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "MemoryBasedChatbot"
    environment: str = "development"

    openai_api_key: str
    openai_chat_model: str = "gpt-4o-mini"
    openai_embed_model: str = "text-embedding-3-large"

    pinecone_api_key: str
    pinecone_index: str
    pinecone_host: str = ""

    database_url: str = ""
    redis_url: str

    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    jwt_access_minutes: int = 30
    jwt_refresh_days: int = 7

    short_term_limit: int = 8
    memory_top_k: int = 5
    memory_ttl_days: int = 90
    pinecone_vector_dim: int = int(os.getenv("PINECONE_VECTOR_DIM", "3072"))

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()

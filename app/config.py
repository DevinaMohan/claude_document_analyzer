from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    anthropic_api_key: str
    upload_dir: str = "data/uploads"
    vectordb_dir: str = "data/vectordb"
    max_upload_mb: int = 50
    chunk_size_tokens: int = 512
    chunk_overlap_tokens: int = 64
    top_k_chunks: int = 6

    model_config = {"env_file": ".env"}


@lru_cache
def get_settings() -> Settings:
    return Settings()

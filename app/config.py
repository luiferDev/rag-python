"""Application configuration using pydantic-settings."""

import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # Database Configuration
    database_url: str = "sqlite:///./rag_python.db"
    
    # Get DATABASE_URL from env if set (for compatibility)
    @property
    def DATABASE_URL(self) -> str:
        return os.getenv("DATABASE_URL", self.database_url)

    # Auth Configuration
    secret_key: str = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 24 * 60  # 24 hours
    
    # Pinecone Configuration
    pinecone_api_key: str = ""

    # Ollama Configuration
    ollama_base_url: str = "http://localhost:11434"

    # Embedding Model - default to mxbai-embed-large (1024 dimensions, matches Pinecone index)
    embedding_model: str = "mxbai-embed-large"

    # LLM Model - default to llama3.2:1b
    llm_model: str = "llama3.2:1b"

    # Pinecone Index
    pinecone_index_name: str = "rag-index"

    # RAG Configuration
    retrieval_k: int = 2
    chunk_size: int = 1000
    chunk_overlap: int = 200


# Singleton instance for easy import
settings = Settings()

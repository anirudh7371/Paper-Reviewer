"""Application configuration using Pydantic Settings."""

from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Google Gemini Configuration
    google_api_key: str
    llm_model: str = "gemini-2.0-flash-lite"
    llm_temperature: float = 0.7

    # AWS Configuration
    aws_region: str = "us-east-1"
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    s3_bucket_name: str = "research-paper-reviewer-papers"

    # Application Configuration
    app_env: str = "development"
    log_level: str = "INFO"
    max_upload_size_mb: int = 25

    # ChromaDB Configuration
    chroma_persist_directory: str = "./chroma_db"

    # Model Configuration
    embedding_model: str = "all-MiniLM-L6-v2"

    # Chunking Configuration
    chunk_size: int = 1000
    chunk_overlap: int = 200

    # Retrieval Configuration
    top_k_results: int = 5

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()

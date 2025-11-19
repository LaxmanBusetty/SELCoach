"""Configuration management using Pydantic settings."""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    db_dsn: str = "postgresql+psycopg://seluser:selpass@localhost:5432/seldb"
    openai_api_key: str
    llm_model: str = "gpt-4-turbo-preview"
    embed_model: str = "text-embedding-3-large"
    safety_mode: str = "fail-open"  # fail-open | fail-closed
    log_level: str = "INFO"
    admin_enabled: bool = False  # Set to True to enable admin endpoints
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()


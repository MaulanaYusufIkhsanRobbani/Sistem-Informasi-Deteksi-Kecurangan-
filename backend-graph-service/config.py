"""Configuration settings for the application"""
import os
from typing import Dict, Any
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    
    # API Settings
    app_name: str = "Suspicious Customer Analysis API"
    version: str = "1.0.0"
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"  # Use env var for production
    host: str = os.getenv("APP_HOST", "0.0.0.0")
    port: int = int(os.getenv("APP_PORT", "8000"))
    
    # BigQuery Settings
    project_id: str = "data-analytics"
    sa_path: str = os.getenv("SA_PATH", "app/cred/bq_dev.json")
    
    
    # Security
    secret_key: str = "your-secret-key-here"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Google OAuth Settings
    google_client_id: str = os.getenv("GOOGLE_CLIENT_ID")
    google_client_secret: str = os.getenv("GOOGLE_CLIENT_SECRET")
    
    # Caching
    cache_ttl: int = 300  # 5 minutes

    # PostgreSQL Settings
    pg_host: str = os.getenv("PG_HOST")
    pg_port: int = int(os.getenv("PG_PORT", 5432))
    pg_database: str = os.getenv("PG_DATABASE")
    pg_user: str = os.getenv("PG_USER")
    pg_password: str = os.getenv("PG_PASSWORD")



# Global settings instance
settings = Settings()



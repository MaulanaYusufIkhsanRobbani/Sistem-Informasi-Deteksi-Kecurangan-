"""Configuration settings for the application"""
import os
from typing import Dict, Any
from pydantic_settings import BaseSettings
from pydantic import Field
from app.cryp import CryptoCipher as AESCipher
import json

class SaGoogle:
    vertex = ""
    bq_dev = ""


    def __init__(self):
        try:
            aes = AESCipher('P93233','Lt_03_kenari')
            vertex = aes.decrypt(os.environ.get("vertex"))
            bq_dev = aes.decrypt(os.environ.get("bq_dev"))
        except Exception:
            vertex = ""
            bq_dev = ""

        self.vertex = vertex
        self.bq_dev = bq_dev



# BQ Cred
sa_google = SaGoogle()
try:
    bq_key_dict = json.loads(sa_google.bq_dev) if sa_google.bq_dev else {}
    bq_project_id = bq_key_dict.get("project_id") or os.getenv("GCP_PROJECT_ID", "")
except Exception:
    bq_key_dict = {}
    bq_project_id = os.getenv("GCP_PROJECT_ID", "")

class Settings(BaseSettings):
    """Application settings"""
    
    # API Settings
    app_name: str = "Suspicious Customer Analysis API"
    version: str = "1.0.0"
    debug: bool = os.getenv("DEBUG","true").lower() == "true"  # Use env var for production
    host: str = os.getenv("HOST","0.0.0.0")
    port: int = int(os.getenv("PORT","8000"))
    
    # BigQuery Settings    
    pgd_project_id: str = bq_project_id or ""
    pgd_sa_path: Dict[str, Any] = Field(default=bq_key_dict, env=None)
    bigquery_user_table: str = os.getenv("BIGQUERY_USER_TABLE", "")

    # Security
    secret_key: str = os.getenv("SECRET_KEY", "")
    algorithm: str = os.getenv("ALGORITHM", "HS256")
    access_token_expire_minutes: int = 60

    # Google OAuth Settings
    google_client_id: str = os.getenv("GOOGLE_CLIENT_ID", "")
    google_client_secret: str = os.getenv("GOOGLE_CLIENT_SECRET", "")
    
    # Caching
    cache_ttl: int = 300  # 5 minutes

    # PostgreSQL Settings
    pg_host: str = os.getenv("PG_HOST", "")
    pg_port: int = int(os.getenv("PG_PORT", "5432"))
    pg_database: str = os.getenv("PG_DATABASE", "")
    pg_user: str = os.getenv("PG_USER", "")
    pg_password: str = os.getenv("PG_PASSWORD", "")

    class Config:
        case_sensitive = False
        extra = "ignore"


# Global settings instance
settings = Settings()


def get_bigquery_config() -> Dict[str, Any]:
    """Get BigQuery configuration"""
    return {
        "pgd": {
            "project_id": settings.pgd_project_id,
            "service_account_path": settings.pgd_sa_path,
            "user_table_id": settings.bigquery_user_table
        }
    }




def get_postgres_config() -> Dict[str, Any]:
    """Get PostgreSQL configuration"""
    return {
        "host": settings.pg_host,
        "port": settings.pg_port,
        "database": settings.pg_database,
        "user": settings.pg_user,
        "password": settings.pg_password
    }
# 

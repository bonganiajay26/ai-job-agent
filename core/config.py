from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # ── App ───────────────────────────────────────────────────────────────────
    APP_NAME: str = "AI Job Application Agent"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    SECRET_KEY: str = "change-me-in-production"
    API_PREFIX: str = "/api/v1"

    # ── Database ──────────────────────────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/job_agent"
    DATABASE_URL_SYNC: str = "postgresql://postgres:postgres@localhost:5432/job_agent"

    # ── Redis / Celery ────────────────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    # ── OpenAI ────────────────────────────────────────────────────────────────
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"

    # ── Pinecone (optional — falls back to FAISS) ─────────────────────────────
    PINECONE_API_KEY: str = ""
    PINECONE_ENV: str = ""
    PINECONE_INDEX: str = "job-agent"
    USE_PINECONE: bool = False

    # ── FAISS ─────────────────────────────────────────────────────────────────
    FAISS_INDEX_PATH: str = "data/faiss_index"
    EMBEDDING_DIM: int = 384  # all-MiniLM-L6-v2 output dim

    # ── Job Matching ──────────────────────────────────────────────────────────
    MIN_MATCH_SCORE: float = 0.70
    MAX_JOBS_PER_RUN: int = 100
    SEARCH_INTERVAL_MINUTES: int = 60

    # ── Scraping ──────────────────────────────────────────────────────────────
    SCRAPING_DELAY_SECONDS: float = 2.0
    MAX_RETRIES: int = 3
    USER_AGENT_ROTATE: bool = True

    # ── Job Portals ───────────────────────────────────────────────────────────
    LINKEDIN_EMAIL: str = ""
    LINKEDIN_PASSWORD: str = ""
    INDEED_API_KEY: str = ""
    GLASSDOOR_API_KEY: str = ""

    # ── Security ──────────────────────────────────────────────────────────────
    ENCRYPT_RESUME_DATA: bool = True
    DATA_RETENTION_DAYS: int = 90
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # ── Storage ───────────────────────────────────────────────────────────────
    UPLOAD_DIR: str = "uploads"
    RESUME_VERSIONS_DIR: str = "uploads/resumes"
    COVER_LETTERS_DIR: str = "uploads/cover_letters"

    # ── Notifications ─────────────────────────────────────────────────────────
    SLACK_WEBHOOK_URL: str = ""
    EMAIL_FROM: str = ""
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

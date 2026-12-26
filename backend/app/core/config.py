from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "NEXORA 90 API"
    app_env: str = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"

    database_url: str = "sqlite:///./nexora90.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    secret_key: str = "dev-only-change-before-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # File upload settings (Phase 2 Document Centre)
    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 10

    # Gemini AI & RAG settings (Phase 5)
    gemini_api_key: str = ""
    gemini_chat_model: str = "gemini-3.1-flash-lite"
    gemini_embedding_model: str = "gemini-embedding-001"
    gemini_timeout_seconds: int = 30
    knowledge_base_dir: str = "./knowledge_base"
    vector_index_dir: str = "./vector_store"

    # Smart Nudges & Friction Detection scheduler (Phase 6)
    nudge_evaluator_enabled: bool = True
    nudge_evaluator_interval_seconds: int = 3600

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

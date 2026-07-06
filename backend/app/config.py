from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    REDIS_URL: str = "redis://redis:6379/0"
    NEO4J_URI: str = "bolt://neo4j:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "caissa_secret"
    DATABASE_URL: str = "postgresql+asyncpg://caissa:caissa_secret@postgres:5432/caissaminds"
    CHROMA_PERSIST_DIR: str = "/data/chroma"
    GOOGLE_API_KEY: str = ""
    CELERY_BROKER_URL: str = "redis://redis:6379/1"
    SECRET_KEY: str = "change-me-in-production-use-openssl-rand-hex-32"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    ALLOWED_ORIGINS: str = "http://localhost:5173"
    STOCKFISH_PATH: str = "/usr/games/stockfish"
    ENCRYPTION_KEY: str = "change-me-generate-with-fernet-generate-key"
    LICHESS_CLIENT_ID: str = "caissaminds"
    BACKEND_PUBLIC_URL: str = "http://localhost:8000"
    FRONTEND_PUBLIC_URL: str = "http://localhost:5173"
    PLATFORM_SYNC_INTERVAL_MINUTES: int = 30
    PLATFORM_SYNC_MAX_GAMES_PER_RUN: int = 500

    @property
    def allowed_origins_list(self) -> list[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

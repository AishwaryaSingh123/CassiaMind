"""
Application configuration module loading environment settings via Pydantic BaseSettings.

TECHNICAL: Uses Pydantic BaseSettings / SettingsConfigDict to parse variables from .env
with strongly-typed fallbacks for development, database connections, and feature flags.

PLAIN ENGLISH: Loads configuration values like database links and feature switches from your .env file.

Phase: 3 | Sprint: R2 | Author: Cursor
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    TECHNICAL: Central Pydantic settings model mapping system environment variables.
    PLAIN ENGLISH: Defines configuration options for database URLs, keys, and feature toggles.
    """
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_ENV: str = "development"
    PREMIUM_MODE: bool = False
    SECRET_KEY: str = "dev_secret_key_change_in_prod"
    JWT_SECRET: str = "dev_secret_key_change_in_prod"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Feature Flags
    FACE_ANALYSIS_ENABLED: bool = False
    CHAMPION_PERSONA_ENABLED: bool = False
    INTENT_CLASSIFIER_ENABLED: bool = False
    EYE_TRACKING_ENABLED: bool = False

    # Databases
    POSTGRES_URL: str = "postgresql://localhost:5432/caissaminds_dev"
    MONGODB_URL: str = "mongodb://localhost:27017"
    REDIS_URL: str = "redis://localhost:6379/0"

    # LLM & External
    GEMINI_API_KEY: str = ""
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen2.5"
    CHESSCOM_API_URL: str = "https://api.chess.com/pub/"
    LICHESS_API_TOKEN: str = ""
    TELEGRAM_BOT_TOKEN: str = ""
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"


settings = Settings()

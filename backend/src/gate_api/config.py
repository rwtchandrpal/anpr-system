from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://gate:change-me@localhost:5432/gate"
    secret_key: str = "dev-only-change-me"
    cors_origins: str = "http://localhost:5173"
    media_dir: str = "./media"
    image_retention_days: int = 30
    confidence_threshold: float = 0.80
    duplicate_window_seconds: int = 120


settings = Settings()

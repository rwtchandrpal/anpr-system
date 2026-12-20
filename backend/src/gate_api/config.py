from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://gate:change-me@localhost:5432/gate"
    secret_key: str = "dev-only-change-me"
    cors_origins: str = "http://localhost:5173"
    media_dir: str = "./media"
    model_dir: str = "./models"
    image_retention_days: int = 30
    confidence_threshold: float = 0.80
    duplicate_window_seconds: int = 120
    unresolved_after_minutes: int = 10
    local_timezone: str = "Asia/Kolkata"
    max_upload_mb: int = 8

    # Worker (architecture §5.2). The worker sends WORKER_TOKEN as a bearer header.
    worker_token: str = ""
    camera_offline_seconds: int = 15
    # Periodic jobs (camera status, unresolved Checks). Tests turn them off.
    background_jobs: bool = True

    # Login sessions (architecture §10).
    session_idle_hours: int = 12
    session_max_days: int = 7
    # Browsers treat http://localhost as secure, so Secure cookies work in development too.
    cookie_secure: bool = True

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()

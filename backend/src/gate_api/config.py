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
    # Photos larger than this (width x height) are refused before decoding.
    max_image_megapixels: int = 40

    # Failed logins: per username from one IP, and per IP for all usernames (architecture §10).
    login_max_failures: int = 5
    login_max_failures_per_ip: int = 20
    login_window_minutes: int = 15

    # Reverse proxies (Caddy) whose X-Forwarded-For is believed: comma-separated IPs or CIDRs.
    # Empty: the connecting address is the client (development without Caddy).
    trusted_proxies: str = ""

    # Swagger UI and the OpenAPI schema at /api/docs. Off unless turned on (PIL-05).
    api_docs: bool = False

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

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    redis_url: str = "redis://redis:6379/0"
    secret_key: str
    access_token_minutes: int = 30
    refresh_token_days: int = 7
    public_url: str = "http://localhost"
    minio_endpoint: str = "minio:9000"
    minio_bucket: str = "media"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    seed_email: str = "owner@demo.local"
    seed_password: str = "DemoOwner123!"
    tz: str = "Asia/Kolkata"
    whatsapp_webhook_verify_token: str = "change-me-whatsapp-verify"
    whatsapp_graph_version: str = "v21.0"


settings = Settings()

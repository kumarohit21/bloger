"""Application configuration using Pydantic Settings."""

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """All configuration values, loaded from environment / .env."""

    # Server
    port: int = Field(default=8000, alias="PORT")
    debug: bool = Field(default=False, alias="DEBUG")
    site_url: str = Field(default="http://localhost:8000", alias="SITE_URL")

    # MongoDB
    mongo_uri: str = Field(
        default="mongodb://mongo:27017/goodtable", alias="MONGO_URI"
    )

    # Admin seed
    admin_user: str = Field(default="admin", alias="ADMIN_USER")
    admin_password: str = Field(default="change-me", alias="ADMIN_PASSWORD")

    # Session / cookie signing
    session_secret: str = Field(
        default="super-secret-change-me-in-production", alias="SESSION_SECRET"
    )

    # Google OAuth
    google_client_id: str = Field(default="", alias="GOOGLE_CLIENT_ID")
    google_client_secret: str = Field(default="", alias="GOOGLE_CLIENT_SECRET")
    google_callback_url: str = Field(
        default="http://localhost:8000/auth/google/callback",
        alias="GOOGLE_CALLBACK_URL",
    )

    # S3-compatible storage (optional)
    s3_bucket: str = Field(default="", alias="S3_BUCKET")
    s3_endpoint: str = Field(default="", alias="S3_ENDPOINT")
    s3_region: str = Field(default="auto", alias="S3_REGION")
    s3_access_key_id: str = Field(default="", alias="S3_ACCESS_KEY_ID")
    s3_secret_access_key: str = Field(default="", alias="S3_SECRET_ACCESS_KEY")
    s3_public_base_url: str = Field(default="", alias="S3_PUBLIC_BASE_URL")

    @property
    def google_configured(self) -> bool:
        return bool(self.google_client_id and self.google_client_secret)

    @property
    def s3_configured(self) -> bool:
        return bool(
            self.s3_bucket
            and self.s3_endpoint
            and self.s3_access_key_id
            and self.s3_secret_access_key
            and self.s3_public_base_url
        )

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
        "populate_by_name": True,
    }


settings = Settings()

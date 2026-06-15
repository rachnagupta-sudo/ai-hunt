from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: Literal["dev", "staging", "prod", "test"] = "dev"
    log_level: str = "INFO"
    log_json: bool = False

    database_url: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/ai_hunt",
        description="SQLAlchemy URL. Overridden via DATABASE_URL env var in deployed envs.",
    )
    redis_url: str = "redis://localhost:6379/0"
    upstash_redis_rest_url: str = Field(
        default="",
        description=(
            "Upstash Redis REST URL (e.g. 'https://...upstash.io'). "
            "Empty in dev/test → cache uses an in-memory fallback."
        ),
    )
    upstash_redis_rest_token: str = Field(
        default="",
        description="Upstash Redis REST token paired with upstash_redis_rest_url.",
    )

    typesense_host: str = "localhost"
    typesense_port: int = 8108
    typesense_api_key: str = "xyz-dev-key"

    cors_allow_origins: list[str] = ["http://localhost:3000"]

    # Clerk
    clerk_jwks_url: str = Field(
        default="",
        description=(
            "Full JWKS URL for the Clerk Frontend API "
            "(e.g. https://<your-app>.clerk.accounts.dev/.well-known/jwks.json). "
            "Required in non-test envs to verify session JWTs."
        ),
    )
    clerk_issuer: str = Field(
        default="",
        description=(
            "Expected JWT 'iss' claim — the Clerk Frontend API base URL "
            "(e.g. https://<your-app>.clerk.accounts.dev)."
        ),
    )
    clerk_audience: str | None = None
    clerk_jwks_cache_seconds: int = 3600
    clerk_webhook_signing_secret: str = Field(
        default="",
        description=(
            "Svix signing secret for the Clerk webhook (e.g. 'whsec_...'). "
            "Required to accept /api/webhooks/clerk events."
        ),
    )

    # Rate limits — overridable by env so a quick incident can throttle
    # without a deploy. The defaults match NFR-15 and the assistant
    # acceptance:
    #   * assistant_per_user / hour — gates the LLM cost-per-user
    #   * assistant_per_ip / min    — anti-bot
    #   * auth_per_ip / min         — NFR-15 brute-force throttle
    rate_limit_assistant_per_user_per_hour: int = 60
    rate_limit_assistant_per_ip_per_minute: int = 20
    rate_limit_auth_per_ip_per_minute: int = 5
    clerk_secret_key: str = Field(
        default="",
        description=(
            "Clerk Backend API secret key (e.g. 'sk_test_...'). Used by the "
            "GDPR hard-delete cron to call DELETE /v1/users/{id}. Empty in "
            "test/dev — the cron logs a warning and skips the Clerk call."
        ),
    )
    clerk_api_base: str = "https://api.clerk.com"
    gdpr_hard_delete_after_days: int = 30


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

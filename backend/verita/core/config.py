"""Application settings, loaded from ``VERITA_*`` environment variables (and ``.env`` in dev).

Settings are validated once at startup; an invalid production configuration refuses to boot
instead of failing on the first request.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import AliasChoices, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from verita.pipeline.config import REPO_ROOT

Environment = Literal["dev", "test", "prod"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="VERITA_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: Environment = "dev"
    database_url: str = "sqlite+pysqlite:///./verita-dev.sqlite"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    # Password for `verita users seed-demo` (environment or .env); unset → a random one.
    demo_password: SecretStr | None = None
    # Hosted demo only: a "Try the demo" button signs in as the seeded `analyst` user with no
    # password. Analyst rights only (no approve/sign); off everywhere else.
    public_demo: bool = False

    # Where the pipeline artifacts live, and which dataset the API serves.
    data_root: Path = REPO_ROOT
    dataset: str = "hi_small"

    # Defend: narrative drafting. Providers are tried in order; "offline" (the deterministic
    # template) always works and is the fallback when no key is set.
    llm_providers: list[str] = Field(default_factory=lambda: ["gemini", "groq"])
    # Checked against every configured key on 2026-10-20 (`verita llm keys`): gemini-2.5-flash
    # is closed to new projects and Groq retired llama-3.3-70b-versatile.
    gemini_model: str = "gemini-3.5-flash"
    groq_model: str = "openai/gpt-oss-120b"
    groq_max_output_tokens: int = Field(default=2000, ge=256, le=32_000)
    groq_reasoning_effort: Literal["low", "medium", "high"] | None = "low"
    gemini_api_key: SecretStr | None = Field(
        default=None, validation_alias=AliasChoices("VERITA_GEMINI_API_KEY", "GEMINI_API_KEY")
    )
    groq_api_key: SecretStr | None = Field(
        default=None, validation_alias=AliasChoices("VERITA_GROQ_API_KEY", "GROQ_API_KEY")
    )
    # Key pools, comma-separated in priority order: the first key with quota left is used, and a
    # key whose quota runs out is skipped at once until its retry time (verita.defend.keypool).
    # The single-key variables above are used only when the pool for that provider is empty.
    gemini_api_keys: Annotated[list[SecretStr], NoDecode] = Field(default_factory=list)
    groq_api_keys: Annotated[list[SecretStr], NoDecode] = Field(default_factory=list)
    llm_timeout_seconds: float = Field(default=45.0, gt=0, le=300)
    # Ed25519 signing key (PEM). Created on first use in dev; a mounted secret in production.
    signing_key_path: Path = REPO_ROOT / "keys" / "verita-signing.pem"
    public_key_path: Path = REPO_ROOT / "keys" / "verita-pub.pem"
    # Observability (M9.07-08): OTLP/HTTP traces endpoint, and a bearer token for /api/metrics.
    otel_endpoint: str | None = None
    metrics_token: SecretStr | None = None
    # A verified demo pack (verita demo pack) to serve instead of the build machine's artifacts.
    demo_pack: Path | None = None
    # Run queued jobs in-process right after enqueueing (dev/demo); production runs `verita worker`.
    inline_jobs: bool = True

    # Rate limits per minute (M9.01). Off by default under VERITA_ENV=test so suites can log in
    # freely; tests that check the limiter enable it explicitly.
    rate_limit_enabled: bool | None = None
    rate_limit_per_ip: int = Field(default=600, ge=1)
    rate_limit_login_per_ip: int = Field(default=20, ge=1)
    rate_limit_mutations_per_session: int = Field(default=120, ge=1)

    @property
    def rate_limits_on(self) -> bool:
        return (
            self.rate_limit_enabled if self.rate_limit_enabled is not None else self.env != "test"
        )

    session_ttl_minutes: int = Field(default=480, ge=5, le=7 * 24 * 60)
    login_max_failures: int = Field(default=5, ge=1, le=50)
    login_lockout_minutes: int = Field(default=15, ge=1, le=24 * 60)

    @property
    def is_prod(self) -> bool:
        return self.env == "prod"

    @property
    def cookie_secure(self) -> bool:
        """Cookies are Secure everywhere except local dev/test over plain HTTP."""
        return self.is_prod

    @field_validator("gemini_api_keys", "groq_api_keys", mode="before")
    @classmethod
    def _split_keys(cls, value: Any) -> Any:
        if isinstance(value, str):
            return [k.strip() for k in value.split(",") if k.strip()]
        return value

    def llm_keys(self, provider: str) -> list[str]:
        """The keys for PROVIDER in priority order (de-duplicated); empty when none is set."""
        pool = {"gemini": self.gemini_api_keys, "groq": self.groq_api_keys}.get(provider, [])
        single = {"gemini": self.gemini_api_key, "groq": self.groq_api_key}.get(provider)
        keys = [k.get_secret_value() for k in pool] or (
            [single.get_secret_value()] if single else []
        )
        return list(dict.fromkeys(keys))

    @model_validator(mode="after")
    def _prod_requires_postgres(self) -> Settings:
        if self.is_prod and not self.database_url.startswith("postgresql"):
            msg = "VERITA_DATABASE_URL must be a PostgreSQL URL when VERITA_ENV=prod"
            raise ValueError(msg)
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

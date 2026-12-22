"""Runtime configuration (pydantic-settings).

Values come from the environment / ``.env``; see ``.env.example`` for the full surface.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

__all__ = ["Settings", "get_settings"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Graph
    neo4j_uri: str = "bolt://localhost:7687"
    # Admin user: migrations, seeding, provisioning (``graph.provisioning.provision_role_users``)
    # and ``run_admin_query`` only. Runtime reads/writes use the role users below.
    neo4j_user: str = "neo4j"
    neo4j_password: str = "socius"
    neo4j_database: str = "neo4j"
    # Least-privilege DB role users provisioned by ``graph.provisioning.provision_role_users``:
    # ``reader`` for ``GraphRepository`` and ``editor`` for ``Writer``.
    neo4j_read_user: str = "socius_ro"
    neo4j_read_password: str = "socius_ro"
    neo4j_write_user: str = "socius_rw"
    neo4j_write_password: str = "socius_rw"

    # Inference (OpenAI-compatible HTTP; System 1 and System 2 are independent roles)
    llm_base_url: str = "http://localhost:8080"
    llm_model_alias: str = "sys1-q4_k_m"
    llm_system2_base_url: str = "http://localhost:8080"
    llm_system2_model_alias: str = "sys2-q4_k_m"
    llm_timeout_ms: int = 5000
    llm_max_retries: int = 2
    llm_seed: int = 42
    # Provider credentials (X1). SecretStr keeps them out of repr/logs; empty by default so the
    # local profile never needs a key.
    llm_api_key: SecretStr | None = None
    llm_system2_api_key: SecretStr | None = None
    allow_remote: bool = False

    @field_validator("llm_api_key", "llm_system2_api_key", mode="before")
    @classmethod
    def _empty_key_is_none(cls, value: object) -> object:
        """An empty ``LLM_API_KEY=`` means "no key", not an empty secret."""
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("interactive_system2_every", mode="before")
    @classmethod
    def _empty_interactive_throttle_is_none(cls, value: object) -> object:
        """An empty ``INTERACTIVE_SYSTEM2_EVERY=`` means off (``None``), not invalid input."""
        if isinstance(value, str) and not value.strip():
            return None
        return value

    # Budgets — single source of truth: thesis ch.3 (S1 context 1200 / S2 3200, 160 calls/tick).
    max_context_tokens: int = 1200
    max_queue_wait_ms: int = 8000
    batch_size: int = Field(16, ge=1)
    cognitive_budget: int = Field(160, ge=1)  # max LLM calls per tick (village profile)
    ttft_budget_ms: int = 1500
    consistency_interval: int = 10

    # Rejection diagnostics (X2-T2b): off by default, excerpts bounded and redacted
    capture_rejections: bool = False
    rejection_excerpt_chars: int = Field(2048, ge=0, le=8192)

    # D55 interactive driver profile: explicit opt-in, default off (non-interactive unchanged).
    interactive: bool = False
    # D55: System 2 throttle on interactive ticks; None = S2 off the interactive tick barrier.
    interactive_system2_every: int | None = Field(default=None, ge=1)

    # Runtime
    trace_dir: str = "traces/"
    run_seed: int = 42
    log_level: str = "INFO"
    api_cors_origins: str = "http://localhost:5173"


@lru_cache
def get_settings() -> Settings:
    return Settings()

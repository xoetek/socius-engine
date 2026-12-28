"""Runtime configuration (pydantic-settings).

Values come from the environment / ``.env``; see ``.env.example`` for the full surface.
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import lru_cache
from typing import Any

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic.fields import FieldInfo
from pydantic_settings import (
    BaseSettings,
    DotEnvSettingsSource,
    EnvSettingsSource,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)

from ..domain.day_clock import (
    NIGHT_END_HOUR,
    NIGHT_START_HOUR,
    validate_days_per_year,
    validate_night_window,
    validate_ticks_per_day,
)

__all__ = ["Settings", "get_settings"]

# D96: consolidated from the D57 ``ticks_per_day`` duplication into one int env/.env decoder for
# all integer clock settings (TD-105).
_INT_ENV_FIELDS = frozenset(
    {"ticks_per_day", "days_per_year", "night_start_hour", "night_end_hour"}
)


def _decode_int_env(value: object) -> object:
    """Decode an env/``.env`` string for an integer clock field before validation.

    Only environment text is decoded: init kwargs keep their raw type so the shared
    validators refuse e.g. a programmatic ``"20"``. Non-numeric text is returned as-is so
    the validator raises its clear non-int error.
    """
    if isinstance(value, str):
        try:
            return int(value.strip(), 10)
        except ValueError:
            return value
    return value


class _IntEnvSource(EnvSettingsSource):
    """Env source that decodes integer clock fields to ``int`` before validation.

    Built from the source pydantic-settings configured, so per-call overrides
    (``_env_prefix``, ``_case_sensitive``, ...) keep their meaning.
    """

    def __init__(self, configured: EnvSettingsSource) -> None:
        super().__init__(
            configured.settings_cls,
            case_sensitive=configured.case_sensitive,
            env_prefix=configured.env_prefix,
            env_prefix_target=configured.env_prefix_target,
            env_nested_delimiter=configured.env_nested_delimiter,
            env_nested_max_split=configured.env_nested_max_split,
            env_ignore_empty=configured.env_ignore_empty,
            env_parse_none_str=configured.env_parse_none_str,
            env_parse_enums=configured.env_parse_enums,
            _init_state=configured._init_state,
        )

    def prepare_field_value(
        self, field_name: str, field: FieldInfo, value: Any, value_is_complex: bool
    ) -> Any:
        if field_name in _INT_ENV_FIELDS:
            value = _decode_int_env(value)
        return super().prepare_field_value(field_name, field, value, value_is_complex)


class _IntDotEnvSource(DotEnvSettingsSource):
    """``.env`` source that decodes integer clock fields to ``int`` before validation.

    Built from the source pydantic-settings configured, so ``Settings(_env_file=None)`` and
    ``Settings(_env_file=path)`` keep pointing at the intended file.
    """

    def __init__(self, configured: DotEnvSettingsSource) -> None:
        super().__init__(
            configured.settings_cls,
            env_file=configured.env_file,
            env_file_encoding=configured.env_file_encoding,
            env_file_depth=configured.env_file_depth,
            dotenv_filtering=configured.dotenv_filtering,
            case_sensitive=configured.case_sensitive,
            env_prefix=configured.env_prefix,
            env_prefix_target=configured.env_prefix_target,
            env_nested_delimiter=configured.env_nested_delimiter,
            env_nested_max_split=configured.env_nested_max_split,
            env_ignore_empty=configured.env_ignore_empty,
            env_parse_none_str=configured.env_parse_none_str,
            env_parse_enums=configured.env_parse_enums,
            _init_state=configured._init_state,
        )

    def prepare_field_value(
        self, field_name: str, field: FieldInfo, value: Any, value_is_complex: bool
    ) -> Any:
        if field_name in _INT_ENV_FIELDS:
            value = _decode_int_env(value)
        return super().prepare_field_value(field_name, field, value, value_is_complex)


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

    # Budgets — context budget from thesis ch.3 (S1 context 1200 / S2 3200).
    max_context_tokens: int = 1200
    max_queue_wait_ms: int = 8000
    batch_size: int = Field(16, ge=1)
    # D75-D1: per-tick active-agent cap (max active turns per tick). Default 8, evaluated at a
    # 20-agent world (the old 160 "village profile" never bit there, so 15-20 agents woke every
    # tick). Validated >= 1.
    cognitive_budget: int = Field(8, ge=1)
    ttft_budget_ms: int = 1500
    consistency_interval: int = 10

    # Rejection diagnostics (X2-T2b): off by default, excerpts bounded and redacted
    capture_rejections: bool = False
    rejection_excerpt_chars: int = Field(2048, ge=0, le=8192)

    # D55 interactive driver profile: explicit opt-in, default off (non-interactive unchanged).
    interactive: bool = False
    # D55: System 2 throttle on interactive ticks; None = S2 off the interactive tick barrier.
    interactive_system2_every: int | None = Field(default=None, ge=1)

    # D57-D1: configurable day-clock length (env-configurable); validated by the single shared
    # contract in ``domain.day_clock.validate_ticks_per_day`` (4..240, divisible by 4).
    ticks_per_day: int = 20

    @field_validator("ticks_per_day", mode="before")
    @classmethod
    def _validate_ticks_per_day(cls, value: object) -> int:
        return validate_ticks_per_day(value)

    # D96: logical calendar (default 20 days/year -> 1 year = 400 ticks at 20 ticks/day) and
    # day/night window [start, end) in clock hours, validated by the single shared contracts.
    days_per_year: int = 20
    night_start_hour: int = 21
    night_end_hour: int = 5

    @field_validator("days_per_year", mode="before")
    @classmethod
    def _validate_days_per_year(cls, value: object) -> int:
        return validate_days_per_year(value)

    @model_validator(mode="before")
    @classmethod
    def _validate_night_window_fields(cls, data: object) -> object:
        if isinstance(data, Mapping):
            resolved = dict(data)
            start = resolved.get("night_start_hour", NIGHT_START_HOUR)
            end = resolved.get("night_end_hour", NIGHT_END_HOUR)
            validate_night_window(start, end)
        return data

    # Runtime
    trace_dir: str = "traces/"
    run_seed: int = 42
    log_level: str = "INFO"
    api_cors_origins: str = "http://localhost:5173"

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """Keep precedence (init > env > .env > secrets) with int-decoding env sources."""
        env_source: PydanticBaseSettingsSource = (
            _IntEnvSource(env_settings)
            if isinstance(env_settings, EnvSettingsSource)
            else env_settings
        )
        dotenv_source: PydanticBaseSettingsSource = (
            _IntDotEnvSource(dotenv_settings)
            if isinstance(dotenv_settings, DotEnvSettingsSource)
            else dotenv_settings
        )
        return (init_settings, env_source, dotenv_source, file_secret_settings)


@lru_cache
def get_settings() -> Settings:
    return Settings()

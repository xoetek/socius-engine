"""Provider factory: one place that selects the credentials for a role (X2-T1).

System 1 and System 2 must never share a key by accident, so the role is explicit:

    build_inference(settings, role="s1")  -> LLM_BASE_URL / LLM_MODEL_ALIAS / LLM_API_KEY
    build_inference(settings, role="s2")  -> LLM_SYSTEM2_* (own URL, model and key)

A misconfigured S2 endpoint fails visibly (``ProviderConfigError``) instead of silently falling back
to the S1 client.
"""

from __future__ import annotations

from typing import Literal

from ..config.settings import Settings
from .capabilities import InferenceCapabilities
from .client import InferenceClient

__all__ = ["ProviderConfigError", "build_inference", "Role"]

Role = Literal["s1", "s2"]


class ProviderConfigError(RuntimeError):
    """The requested role has no usable provider configuration."""


def build_inference(
    settings: Settings,
    role: Role = "s1",
    *,
    capabilities: InferenceCapabilities | None = None,
) -> InferenceClient:
    if role == "s2":
        base_url = settings.llm_system2_base_url
        model = settings.llm_system2_model_alias
        api_key = (
            settings.llm_system2_api_key.get_secret_value()
            if settings.llm_system2_api_key
            else None
        )
        remote = (
            base_url.startswith("http")
            and "localhost" not in base_url
            and "127.0.0.1" not in base_url
        )
        if remote and api_key is None:
            raise ProviderConfigError(
                "System 2 points at a remote endpoint but LLM_SYSTEM2_API_KEY is not set; "
                "refusing to fall back to the System 1 key"
            )
    elif role == "s1":
        base_url = settings.llm_base_url
        model = settings.llm_model_alias
        api_key = settings.llm_api_key.get_secret_value() if settings.llm_api_key else None
    else:  # pragma: no cover - typing guard
        raise ProviderConfigError(f"unknown role: {role!r}")

    return InferenceClient(
        base_url,
        model,
        api_key=api_key,
        timeout_ms=settings.llm_timeout_ms,
        max_retries=settings.llm_max_retries,
        seed=settings.llm_seed,
        ttft_deadline_ms=settings.ttft_budget_ms,
        allow_remote=settings.allow_remote,
        capabilities=capabilities,
    )

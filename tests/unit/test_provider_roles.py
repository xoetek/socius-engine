"""X2-T1: System 1 and System 2 use their own URL, model and key — never each other's."""

from __future__ import annotations

import httpx
import pytest

from socius_engine.config import Settings
from socius_engine.inference import ProviderConfigError, build_inference
from socius_engine.inference.capabilities import InferenceCapabilities


def _settings(**kw) -> Settings:
    base = dict(
        _env_file=None,
        llm_base_url="http://localhost:8080",
        llm_model_alias="s1-model",
        llm_api_key="sk-s1",
        llm_system2_base_url="http://localhost:8081",
        llm_system2_model_alias="s2-model",
        llm_system2_api_key="sk-s2",
    )
    base.update(kw)
    return Settings(**base)  # type: ignore[arg-type]


async def test_roles_use_their_own_endpoint_model_and_key():
    caps = InferenceCapabilities(provider="openai_compatible", supports_json_schema=True)

    s1 = build_inference(_settings(), role="s1", capabilities=caps)
    s2 = build_inference(_settings(), role="s2", capabilities=caps)
    assert (s1.base_url, s1.model, s1.api_key) == ("http://localhost:8080", "s1-model", "sk-s1")
    assert (s2.base_url, s2.model, s2.api_key) == ("http://localhost:8081", "s2-model", "sk-s2")
    assert s1.api_key != s2.api_key


def test_s2_remote_without_key_fails_visibly():
    """A misconfigured S2 must not silently reuse the S1 key."""
    settings = _settings(
        llm_system2_base_url="https://api.example.com",
        llm_system2_api_key=None,
        allow_remote=True,
    )
    with pytest.raises(ProviderConfigError) as exc:
        build_inference(settings, role="s2")
    assert "LLM_SYSTEM2_API_KEY" in str(exc.value)


async def test_requests_carry_the_role_key(monkeypatch):
    seen: dict[str, str | None] = {}
    caps = InferenceCapabilities(provider="openai_compatible", supports_json_schema=True)

    def handler(role: str):
        async def _h(request: httpx.Request) -> httpx.Response:
            seen[role] = request.headers.get("authorization")
            return httpx.Response(
                200,
                text='data: {"choices":[{"delta":{"content":"{}"},"index":0}]}\n\ndata: [DONE]\n\n',
            )

        return _h

    s1 = build_inference(_settings(), role="s1", capabilities=caps)
    s2 = build_inference(_settings(), role="s2", capabilities=caps)
    s1._client = httpx.AsyncClient(transport=httpx.MockTransport(handler("s1")))
    s2._client = httpx.AsyncClient(transport=httpx.MockTransport(handler("s2")))
    await s1.generate([{"role": "user", "content": "x"}], json_schema={"type": "object"})
    await s2.generate([{"role": "user", "content": "x"}], json_schema={"type": "object"})
    assert seen["s1"] == "Bearer sk-s1"
    assert seen["s2"] == "Bearer sk-s2"
    await s1.close()
    await s2.close()

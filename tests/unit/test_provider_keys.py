"""X1-T1/T3: provider credentials and the json_object structured-output mode."""

from __future__ import annotations

import json

import httpx
import pytest

from socius_engine.config import Settings
from socius_engine.inference import InferenceCapabilities, InferenceClient
from socius_engine.inference.errors import InferenceClientError


def _client(handler, *, api_key: str | None = None, caps=None) -> InferenceClient:
    return InferenceClient(
        "http://localhost:8080",
        "m",
        api_key=api_key,
        capabilities=caps,
        transport=httpx.MockTransport(handler),
    )


def test_settings_masks_api_key():
    """The key must never leak through repr/logs (X1-T1)."""
    settings = Settings(llm_api_key="sk-super-secret-value")  # type: ignore[arg-type]
    assert "sk-super-secret-value" not in repr(settings)
    assert "sk-super-secret-value" not in str(settings)
    assert settings.llm_api_key is not None
    assert settings.llm_api_key.get_secret_value() == "sk-super-secret-value"


def test_settings_defaults_to_no_key():
    # isolate from the developer's .env (which may hold real keys)
    settings = Settings(_env_file=None)
    assert settings.llm_api_key is None and settings.llm_system2_api_key is None


async def test_client_sends_bearer_header():
    seen: dict = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        seen["auth"] = request.headers.get("authorization")
        return httpx.Response(200, text="data: [DONE]\n\n")

    caps = InferenceCapabilities(provider="openai_compatible", supports_json_schema=True)
    c = _client(handler, api_key="sk-test-123", caps=caps)
    with pytest.raises(InferenceClientError):
        await c.generate([{"role": "user", "content": "x"}])
    assert seen["auth"] == "Bearer sk-test-123"


async def test_client_without_key_sends_no_header():
    seen: dict = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        seen["auth"] = request.headers.get("authorization")
        return httpx.Response(200, text="data: [DONE]\n\n")

    caps = InferenceCapabilities(provider="openai_compatible", supports_json_schema=True)
    c = _client(handler, caps=caps)
    with pytest.raises(InferenceClientError):
        await c.generate([{"role": "user", "content": "x"}])
    assert seen["auth"] is None


async def test_json_object_mode_used_when_schema_unsupported():
    """X1-T3: a provider with only json_object must get response_format json_object, not 'none'."""
    captured: dict = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured["payload"] = json.loads(request.content)
        return httpx.Response(
            200,
            text='data: {"choices":[{"delta":{"content":"{\\"type\\":\\"WAIT\\"}"},"index":0}]}\n\ndata: [DONE]\n\n',
        )

    caps = InferenceCapabilities(
        provider="openai_compatible", supports_json_object=True, supports_json_schema=False
    )
    c = _client(handler, caps=caps)
    outcome = await c.generate([{"role": "user", "content": "x"}], json_schema={"type": "object"})
    assert outcome.mode == "json_object"
    assert captured["payload"]["response_format"] == {"type": "json_object"}


async def test_json_schema_preferred_when_available():
    captured: dict = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured["payload"] = json.loads(request.content)
        return httpx.Response(
            200, text='data: {"choices":[{"delta":{"content":"{}"},"index":0}]}\n\ndata: [DONE]\n\n'
        )

    caps = InferenceCapabilities(provider="openai_compatible", supports_json_schema=True)
    c = _client(handler, caps=caps)
    outcome = await c.generate([{"role": "user", "content": "x"}], json_schema={"type": "object"})
    assert outcome.mode == "json_schema"
    assert captured["payload"]["response_format"]["type"] == "json_schema"

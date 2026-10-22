"""Inference client: capability probe, structured-output payload, grammar, mock (M4 gate)."""

from __future__ import annotations

import hashlib
import json

import httpx
import pytest

from socius_engine.inference import (
    CapabilityError,
    InferenceCapabilities,
    InferenceClient,
    MockInference,
    grammar_hash,
    load_grammar,
)


def _client(handler) -> InferenceClient:
    return InferenceClient("http://localhost:8080", "sys1", transport=httpx.MockTransport(handler))


async def test_probe_openai_compatible():
    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": "sys1"}]})
        return httpx.Response(404)

    caps = await _client(handler).probe()
    assert caps.provider == "openai_compatible"
    assert caps.supports_json_schema is True


async def test_probe_llama_cpp_grammar():
    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/health":
            return httpx.Response(200, json={"status": "ok"})
        if request.url.path == "/v1/models":
            return httpx.Response(404)
        return httpx.Response(404)

    caps = await _client(handler).probe()
    assert caps.provider == "llama_cpp"
    assert caps.supports_grammar is True


async def test_probe_unknown_raises():
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404)

    with pytest.raises(CapabilityError):
        await _client(handler).probe()


async def test_generate_sends_json_schema():
    captured: dict = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url.path)
        captured["payload"] = json.loads(request.content)
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"type":"WAIT"}'}}]})

    client = _client(handler)
    schema = {"type": "object", "properties": {"type": {"const": "WAIT"}}}
    content = await client.generate([{"role": "user", "content": "act"}], json_schema=schema)
    assert content == '{"type":"WAIT"}'
    assert captured["url"] == "/v1/chat/completions"
    assert captured["payload"]["response_format"]["type"] == "json_schema"


async def test_generate_sends_grammar():
    captured: dict = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured["payload"] = json.loads(request.content)
        return httpx.Response(200, json={"choices": [{"message": {"content": "{}"}}]})

    client = _client(handler)
    await client.generate([{"role": "user", "content": "act"}], grammar='root ::= "{}"')
    assert captured["payload"]["grammar"] == 'root ::= "{}"'


async def test_warmup_records_ttft():
    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/models":
            return httpx.Response(200, json={"data": []})
        return httpx.Response(200, json={"choices": [{"message": {"content": "{}"}}]})

    caps = await _client(handler).warmup("hi", json_schema={"type": "object"})
    assert caps.warmup_ttft_ms is not None and caps.warmup_ttft_ms >= 0


def test_grammar_load_and_hash(tmp_path):
    path = tmp_path / "decision.gbnf"
    path.write_text('root ::= "{}"', encoding="utf-8")
    assert load_grammar(path) == 'root ::= "{}"'
    assert grammar_hash(path) == hashlib.sha256(path.read_bytes()).hexdigest()


async def test_mock_inference_scripted():
    mock = MockInference(['{"type":"MOVE"}'])
    assert await mock.generate([]) == '{"type":"MOVE"}'
    assert await mock.generate([]) == "{}"  # exhausted -> empty object
    caps = await mock.probe()
    assert isinstance(caps, InferenceCapabilities)
    assert caps.provider == "mock"

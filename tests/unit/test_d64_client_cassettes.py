"""D64-D2: cassette (record/replay) tests for the real ``InferenceClient``.

Every client is driven through an ``httpx.MockTransport`` backed by a JSON cassette under
``tests/fixtures/d64/cassettes``; no test touches the network (the loader rejects non-loopback
``base_url`` values) and the clock/sleep seams are deterministic (no wall-clock time, no real
sleeps). Cassette replay is strict: each outgoing request is checked against the next recorded
exchange (method, path and selected JSON body fields), exchanges are consumed in order, and any
request mismatch, unexpected request or unconsumed exchange fails the test (the ``cassettes``
fixture verifies every replay in teardown; the strictness test also checks the messages directly).
"""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable, Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, NoReturn

import httpx
import pytest

from socius_engine.inference import (
    InferenceCapabilities,
    InferenceClient,
    InferenceClientError,
    InferenceOutcome,
    RetryableError,
    is_loopback,
)
from socius_engine.inference.client import CANARY_GRAMMAR, CANARY_JSON_SCHEMA

CASSETTE_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "d64" / "cassettes"

_RECORDED_EXCEPTIONS: dict[str, type[Exception]] = {
    "ConnectError": httpx.ConnectError,
    "ConnectTimeout": httpx.ConnectTimeout,
    "ReadError": httpx.ReadError,
    "ReadTimeout": httpx.ReadTimeout,
    "RemoteProtocolError": httpx.RemoteProtocolError,
    "TimeoutException": httpx.TimeoutException,
}

_NO_CAPS = InferenceCapabilities(provider="openai_compatible")
_BOTH_JSON_MODES = InferenceCapabilities(
    provider="openai_compatible", supports_json_schema=True, supports_json_object=True
)
_JSON_OBJECT_ONLY = InferenceCapabilities(provider="openai_compatible", supports_json_object=True)
_GRAMMAR_ONLY = InferenceCapabilities(provider="llama_cpp", supports_grammar=True)

_HI = [{"role": "user", "content": "hi"}]
_DECIDE = [{"role": "user", "content": "decide"}]
_DECISION_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {"action": {"type": "string"}},
    "required": ["action"],
}
_GRAMMAR = 'root ::= "WAIT"'


class CassetteError(ValueError):
    """A cassette fixture is malformed or would not be safe to replay locally."""


@dataclass(frozen=True)
class RequestSpec:
    method: str
    path: str
    json_subset: Mapping[str, Any] = field(default_factory=dict)
    json_exact: Mapping[str, Any] = field(default_factory=dict)
    json_absent: tuple[str, ...] = ()


@dataclass(frozen=True)
class ResponseSpec:
    status: int = 200
    headers: Mapping[str, str] = field(default_factory=dict)
    body: str | None = None
    json_body: Any = None
    sse_frames: tuple[Mapping[str, Any], ...] | None = None
    error: str | None = None
    error_message: str = ""


@dataclass(frozen=True)
class ExchangeSpec:
    request: RequestSpec
    response: ResponseSpec


@dataclass(frozen=True)
class Cassette:
    name: str
    description: str
    base_url: str
    model: str
    exchanges: tuple[ExchangeSpec, ...]
    expected_sleeps_ms: tuple[int, ...] = ()


def _expect_dict(value: Any, where: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise CassetteError(f"{where}: expected an object, got {type(value).__name__}")
    return value


def _expect_str(value: Any, where: str) -> str:
    if not isinstance(value, str) or not value:
        raise CassetteError(f"{where}: expected a non-empty string, got {value!r}")
    return value


def _check_keys(obj: Mapping[str, Any], allowed: set[str], where: str) -> None:
    unknown = sorted(set(obj) - allowed)
    if unknown:
        raise CassetteError(f"{where}: unknown key(s) {unknown}")


def _parse_request(raw: Any, where: str) -> RequestSpec:
    obj = _expect_dict(raw, where)
    _check_keys(obj, {"method", "path", "json", "json_exact", "json_absent"}, where)
    method = _expect_str(obj.get("method"), f"{where}.method").upper()
    path = _expect_str(obj.get("path"), f"{where}.path")
    if not path.startswith("/"):
        raise CassetteError(f"{where}.path: must start with '/', got {path!r}")
    json_subset = _expect_dict(obj.get("json", {}), f"{where}.json")
    json_exact = _expect_dict(obj.get("json_exact", {}), f"{where}.json_exact")
    absent_raw = obj.get("json_absent", [])
    if not isinstance(absent_raw, list) or not all(isinstance(k, str) for k in absent_raw):
        raise CassetteError(f"{where}.json_absent: expected a list of field names")
    return RequestSpec(
        method=method,
        path=path,
        json_subset=json_subset,
        json_exact=json_exact,
        json_absent=tuple(absent_raw),
    )


def _parse_response(raw: Any, where: str) -> ResponseSpec:
    obj = _expect_dict(raw, where)
    _check_keys(obj, {"status", "headers", "body", "json", "sse", "error", "error_message"}, where)
    status = obj.get("status", 200)
    if not isinstance(status, int) or isinstance(status, bool) or not 100 <= status <= 599:
        raise CassetteError(f"{where}.status: expected an HTTP status int, got {status!r}")
    headers_raw = obj.get("headers", {})
    if not isinstance(headers_raw, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in headers_raw.items()
    ):
        raise CassetteError(f"{where}.headers: expected an object of string headers")
    kinds = [key for key in ("body", "json", "sse", "error") if key in obj]
    if len(kinds) != 1:
        raise CassetteError(f"{where}: exactly one of body/json/sse/error is required, got {kinds}")

    body: str | None = None
    json_body: Any = None
    sse_frames: tuple[Mapping[str, Any], ...] | None = None
    error: str | None = None
    error_message = str(obj.get("error_message", ""))

    if "body" in obj:
        raw_body = obj["body"]
        if not isinstance(raw_body, str):
            raise CassetteError(f"{where}.body: expected a string, got {raw_body!r}")
        body = raw_body
    elif "json" in obj:
        json_body = obj["json"]
    elif "sse" in obj:
        frames_raw = obj["sse"]
        if not isinstance(frames_raw, list) or not frames_raw:
            raise CassetteError(f"{where}.sse: expected a non-empty list of frames")
        frames: list[Mapping[str, Any]] = []
        for index, frame_raw in enumerate(frames_raw):
            frame_where = f"{where}.sse[{index}]"
            frame = _expect_dict(frame_raw, frame_where)
            _check_keys(frame, {"data"}, frame_where)
            if "data" not in frame:
                raise CassetteError(f"{frame_where}: missing 'data'")
            frames.append(frame)
        sse_frames = tuple(frames)
    else:
        error = _expect_str(obj.get("error"), f"{where}.error")
        if error not in _RECORDED_EXCEPTIONS:
            raise CassetteError(
                f"{where}.error: unsupported recorded error {error!r}; "
                f"allowed: {sorted(_RECORDED_EXCEPTIONS)}"
            )

    return ResponseSpec(
        status=status,
        headers=dict(headers_raw),
        body=body,
        json_body=json_body,
        sse_frames=sse_frames,
        error=error,
        error_message=error_message,
    )


def _parse_exchange(raw: Any, where: str) -> ExchangeSpec:
    obj = _expect_dict(raw, where)
    _check_keys(obj, {"request", "response"}, where)
    if "request" not in obj or "response" not in obj:
        raise CassetteError(f"{where}: both 'request' and 'response' are required")
    return ExchangeSpec(
        request=_parse_request(obj["request"], f"{where}.request"),
        response=_parse_response(obj["response"], f"{where}.response"),
    )


def load_cassette(source: str | Path) -> Cassette:
    """Load and validate a JSON cassette; ``source`` is a fixture name or a path."""
    if isinstance(source, Path):
        path = source
    else:
        filename = source if source.endswith(".json") else f"{source}.json"
        path = CASSETTE_DIR / filename
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CassetteError(f"{path}: invalid JSON: {exc}") from exc

    where = str(path)
    obj = _expect_dict(raw, where)
    _check_keys(
        obj,
        {"name", "description", "base_url", "model", "exchanges", "expected_sleeps_ms"},
        where,
    )
    name = _expect_str(obj.get("name"), f"{where}.name")
    description = obj.get("description", "")
    if not isinstance(description, str):
        raise CassetteError(f"{where}.description: expected a string")
    base_url = _expect_str(obj.get("base_url"), f"{where}.base_url")
    if not is_loopback(base_url):
        raise CassetteError(
            f"{where}.base_url: cassettes must target loopback only, got {base_url!r}"
        )
    model = _expect_str(obj.get("model"), f"{where}.model")
    sleeps_raw = obj.get("expected_sleeps_ms", [])
    if not isinstance(sleeps_raw, list) or not all(
        isinstance(value, int) and not isinstance(value, bool) and value >= 0
        for value in sleeps_raw
    ):
        raise CassetteError(f"{where}.expected_sleeps_ms: expected a list of non-negative ints")
    exchanges_raw = obj.get("exchanges")
    if not isinstance(exchanges_raw, list) or not exchanges_raw:
        raise CassetteError(f"{where}.exchanges: at least one exchange is required")
    exchanges = tuple(
        _parse_exchange(item, f"{where}.exchanges[{index}]")
        for index, item in enumerate(exchanges_raw)
    )
    return Cassette(
        name=name,
        description=description,
        base_url=base_url,
        model=model,
        exchanges=exchanges,
        expected_sleeps_ms=tuple(sleeps_raw),
    )


def _serialize_sse(frames: tuple[Mapping[str, Any], ...]) -> str:
    rendered: list[str] = []
    for frame in frames:
        data = frame["data"]
        token = data if isinstance(data, str) else json.dumps(data, separators=(",", ":"))
        rendered.append(f"data: {token}\n\n")
    return "".join(rendered)


class CassetteReplay:
    """Strict in-order replay transport for one cassette."""

    def __init__(self, cassette: Cassette) -> None:
        self.cassette = cassette
        self._index = 0
        self.requests: list[httpx.Request] = []
        self.payloads: list[Any] = []
        self.served: list[ExchangeSpec] = []
        self.violations: list[str] = []

    @property
    def consumed(self) -> int:
        return self._index

    def _violate(self, message: str) -> NoReturn:
        self.violations.append(message)
        raise AssertionError(message)

    async def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        raw_content = request.content
        payload: Any = None
        if raw_content:
            try:
                payload = json.loads(raw_content)
            except json.JSONDecodeError:
                payload = None
        self.payloads.append(payload)

        if self._index >= len(self.cassette.exchanges):
            self._violate(
                f"cassette {self.cassette.name!r}: unexpected request with no recorded exchange "
                f"left (method={request.method}, path={request.url.path}); "
                f"all {len(self.cassette.exchanges)} exchange(s) already consumed"
            )

        exchange = self.cassette.exchanges[self._index]
        self._check_request(exchange.request, request, payload, raw_content)
        self._index += 1
        self.served.append(exchange)
        return self._serve(exchange.response)

    def _check_request(
        self,
        expected: RequestSpec,
        request: httpx.Request,
        payload: Any,
        raw_content: bytes,
    ) -> None:
        prefix = (
            f"cassette {self.cassette.name!r} exchange {self._index} "
            f"({expected.method} {expected.path})"
        )
        if request.method != expected.method:
            self._violate(
                f"{prefix}: method mismatch: expected {expected.method!r}, got {request.method!r}"
            )
        if request.url.path != expected.path:
            self._violate(
                f"{prefix}: path mismatch: expected {expected.path!r}, got {request.url.path!r}"
            )
        if expected.method == "GET":
            if raw_content:
                self._violate(f"{prefix}: GET request body must be empty, got {raw_content!r}")
            return
        if not isinstance(payload, dict):
            self._violate(f"{prefix}: expected a JSON object body, got {raw_content[:200]!r}")

        for key, expected_value in expected.json_subset.items():
            if key not in payload:
                self._violate(
                    f"{prefix}: body is missing expected field {key!r}; "
                    f"actual keys: {sorted(payload)}"
                )
            self._check_subset(f"{prefix}: body field {key!r}", expected_value, payload[key])
        for key, expected_value in expected.json_exact.items():
            if key not in payload:
                self._violate(
                    f"{prefix}: body is missing expected field {key!r}; "
                    f"actual keys: {sorted(payload)}"
                )
            actual = payload[key]
            if actual != expected_value:
                self._violate(
                    f"{prefix}: body field {key!r} mismatch: "
                    f"expected exactly {expected_value!r}, got {actual!r}"
                )
        for key in expected.json_absent:
            if key in payload:
                self._violate(f"{prefix}: body field {key!r} must be absent, got {payload[key]!r}")

    def _check_subset(self, label: str, expected_value: Any, actual: Any) -> None:
        if isinstance(expected_value, dict):
            if not isinstance(actual, dict):
                self._violate(
                    f"{label}: expected an object matching {expected_value!r}, got {actual!r}"
                )
            for key, nested in expected_value.items():
                if key not in actual:
                    self._violate(
                        f"{label}: missing expected key {key!r} "
                        f"(expected subset {expected_value!r}, got {actual!r})"
                    )
                self._check_subset(f"{label}.{key}", nested, actual[key])
        elif actual != expected_value:
            self._violate(f"{label}: expected {expected_value!r}, got {actual!r}")

    def _serve(self, response: ResponseSpec) -> httpx.Response:
        if response.error is not None:
            exc_type = _RECORDED_EXCEPTIONS[response.error]
            raise exc_type(response.error_message or f"recorded {response.error}")
        headers = dict(response.headers)
        if response.sse_frames is not None:
            body = _serialize_sse(response.sse_frames)
            return httpx.Response(response.status, headers=headers, content=body.encode("utf-8"))
        if response.body is not None:
            return httpx.Response(
                response.status, headers=headers, content=response.body.encode("utf-8")
            )
        return httpx.Response(response.status, headers=headers, json=response.json_body)

    def assert_consumed(self) -> None:
        remaining = self.cassette.exchanges[self._index :]
        if remaining:
            described = ", ".join(
                f"[{self._index + offset}] {exchange.request.method} {exchange.request.path}"
                for offset, exchange in enumerate(remaining)
            )
            raise AssertionError(
                f"cassette {self.cassette.name!r}: {len(remaining)} unconsumed exchange(s): "
                f"{described}"
            )

    def verify(self) -> None:
        if self.violations:
            raise AssertionError(
                f"cassette {self.cassette.name!r}: {len(self.violations)} request violation(s): "
                + " | ".join(self.violations)
            )
        self.assert_consumed()


class DeterministicClock:
    """Injected clock: every read advances a fixed step (no wall-clock dependence)."""

    def __init__(self, step_ms: int = 5) -> None:
        self.step_ms = step_ms
        self._next = 0
        self.reads: list[int] = []

    def __call__(self) -> int:
        value = self._next
        self._next += self.step_ms
        self.reads.append(value)
        return value


class RecordingSleep:
    """Injected sleep: records the requested seconds and returns immediately."""

    def __init__(self) -> None:
        self.seconds: list[float] = []

    async def __call__(self, seconds: float) -> None:
        self.seconds.append(seconds)


def _sleeps_ms(sleep: RecordingSleep) -> list[int]:
    return [round(seconds * 1000) for seconds in sleep.seconds]


def _client(
    replay: CassetteReplay,
    *,
    model: str | None = None,
    capabilities: InferenceCapabilities | None = None,
    max_retries: int = 2,
    timeout_ms: int = 5000,
    ttft_deadline_ms: int = 1500,
    clock: Callable[[], int] | None = None,
    sleep: Callable[[float], Awaitable[None]] | None = None,
) -> InferenceClient:
    cassette = replay.cassette
    return InferenceClient(
        cassette.base_url,
        model if model is not None else cassette.model,
        timeout_ms=timeout_ms,
        max_retries=max_retries,
        ttft_deadline_ms=ttft_deadline_ms,
        capabilities=capabilities,
        transport=httpx.MockTransport(replay.handle),
        clock=clock if clock is not None else DeterministicClock(),
        sleep=sleep if sleep is not None else RecordingSleep(),
    )


@pytest.fixture
def cassettes() -> Iterator[Callable[[str], CassetteReplay]]:
    created: list[CassetteReplay] = []

    def load(name: str) -> CassetteReplay:
        replay = CassetteReplay(load_cassette(name))
        created.append(replay)
        return replay

    yield load

    failures: list[str] = []
    for replay in created:
        try:
            replay.verify()
        except AssertionError as exc:
            failures.append(str(exc))
    if failures:
        raise AssertionError("cassette replay verification failed:\n" + "\n".join(failures))


# --- real SSE streaming, tail usage, finish_reason=length --------------------


async def test_sse_stream_parses_deltas_tail_usage_length_and_done(cassettes):
    replay = cassettes("stream_sse_length_usage")
    clock = DeterministicClock(step_ms=5)
    sleep = RecordingSleep()
    async with _client(replay, capabilities=_NO_CAPS, clock=clock, sleep=sleep) as client:
        outcome = await client.generate(
            [{"role": "user", "content": "continue the decision"}],
            max_tokens=128,
        )

    assert isinstance(outcome, InferenceOutcome)
    assert outcome.content == '{"action":"WAIT","reason":"truncated'
    assert outcome.finish_reason == "length"
    assert outcome.attempts == 1
    assert outcome.mode == "none"
    assert outcome.completion_tokens == 17
    assert outcome.prompt_tokens == 21
    assert outcome.total_tokens == 38
    # ttft is stamped at the first delta: the client reads the injected clock once at the attempt
    # start, once before waiting for a line and once when the first content delta arrives.
    assert outcome.ttft_ms == 2 * clock.step_ms
    assert clock.reads[0] == 0
    assert sleep.seconds == []
    assert _sleeps_ms(sleep) == list(replay.cassette.expected_sleeps_ms)
    assert len(replay.served) == 1
    assert replay.served[0].response.status == 200


# --- retries: backoff, transport errors and the shared overall deadline ------


async def test_retry_503_then_success_records_backoff_sleep(cassettes):
    replay = cassettes("retry_503_then_success")
    clock = DeterministicClock(step_ms=5)
    sleep = RecordingSleep()
    async with _client(replay, capabilities=_NO_CAPS, clock=clock, sleep=sleep) as client:
        outcome = await client.generate(_HI)

    assert outcome.content == "recovered"
    assert outcome.finish_reason == "stop"
    assert outcome.attempts == 2
    assert outcome.ttft_ms == 2 * clock.step_ms
    assert [exchange.response.status for exchange in replay.served] == [503, 200]
    assert _sleeps_ms(sleep) == [100]
    assert _sleeps_ms(sleep) == list(replay.cassette.expected_sleeps_ms)


async def test_retries_share_one_overall_deadline(cassettes):
    replay = cassettes("retry_deadline_repeated_503")
    clock = DeterministicClock(step_ms=250)
    sleep = RecordingSleep()
    async with _client(
        replay,
        capabilities=_NO_CAPS,
        max_retries=5,
        timeout_ms=2000,
        ttft_deadline_ms=1000,
        clock=clock,
        sleep=sleep,
    ) as client:
        with pytest.raises(InferenceClientError) as excinfo:
            await client.generate(_HI)

    error = excinfo.value
    assert isinstance(error.cause, RetryableError)
    assert "retryable HTTP 503" in str(error.cause)
    assert error.attempts == 3
    assert error.attempts < 6  # max_retries + 1: the shared deadline cut retries short
    assert len(replay.requests) == 3
    assert [exchange.response.status for exchange in replay.served] == [503, 503, 503]
    assert _sleeps_ms(sleep) == [100, 300]
    assert _sleeps_ms(sleep) == list(replay.cassette.expected_sleeps_ms)
    assert clock.reads[-1] >= 2000  # the deadline check observed elapsed >= overall deadline


async def test_recorded_transport_errors_are_retried(cassettes):
    replay = cassettes("retry_transport_errors_then_success")
    clock = DeterministicClock(step_ms=5)
    sleep = RecordingSleep()
    async with _client(
        replay, capabilities=_NO_CAPS, max_retries=2, clock=clock, sleep=sleep
    ) as client:
        outcome = await client.generate(_HI)

    assert outcome.content == "recovered after transport errors"
    assert outcome.attempts == 3
    assert [exchange.response.error for exchange in replay.served] == [
        "ConnectError",
        "ReadTimeout",
        None,
    ]
    assert _sleeps_ms(sleep) == [100, 300]
    assert _sleeps_ms(sleep) == list(replay.cassette.expected_sleeps_ms)


# --- empty-response retry ----------------------------------------------------


async def test_empty_response_is_retried_then_succeeds(cassettes):
    replay = cassettes("empty_response_then_success")
    clock = DeterministicClock(step_ms=5)
    sleep = RecordingSleep()
    async with _client(
        replay, capabilities=_NO_CAPS, max_retries=2, clock=clock, sleep=sleep
    ) as client:
        outcome = await client.generate(_HI)

    assert outcome.content == '{"action":"WAIT"}'
    assert outcome.finish_reason == "stop"
    assert outcome.attempts == 2
    assert [exchange.response.status for exchange in replay.served] == [200, 200]
    assert _sleeps_ms(sleep) == [100]
    assert _sleeps_ms(sleep) == list(replay.cassette.expected_sleeps_ms)


async def test_empty_response_exhausted_surfaces_named_cause(cassettes):
    replay = cassettes("empty_response_exhausted")
    sleep = RecordingSleep()
    async with _client(
        replay,
        capabilities=_NO_CAPS,
        max_retries=0,
        clock=DeterministicClock(),
        sleep=sleep,
    ) as client:
        with pytest.raises(InferenceClientError) as excinfo:
            await client.generate(_HI)

    error = excinfo.value
    assert error.attempts == 1
    assert isinstance(error.cause, RetryableError)
    assert "empty response" in str(error.cause)
    assert sleep.seconds == []


# --- structured-output negotiation: json_schema -> json_object -> none -------


async def test_negotiation_prefers_json_schema_and_forwards_schema(cassettes):
    replay = cassettes("negotiate_json_schema")
    async with _client(replay, capabilities=_BOTH_JSON_MODES) as client:
        outcome = await client.generate(_DECIDE, max_tokens=64, json_schema=_DECISION_SCHEMA)

    assert outcome.mode == "json_schema"
    assert outcome.content == '{"action":"WAIT"}'
    response_format = replay.payloads[0]["response_format"]
    assert response_format["type"] == "json_schema"
    assert response_format["json_schema"]["name"] == "decision"
    assert response_format["json_schema"]["strict"] is True
    assert response_format["json_schema"]["schema"] == _DECISION_SCHEMA


async def test_negotiation_degrades_json_schema_to_json_object_without_schema(cassettes):
    replay = cassettes("negotiate_json_object")
    async with _client(replay, capabilities=_JSON_OBJECT_ONLY) as client:
        outcome = await client.generate(_DECIDE, max_tokens=64, json_schema=_DECISION_SCHEMA)

    assert outcome.mode == "json_object"
    response_format = replay.payloads[0]["response_format"]
    assert response_format == {"type": "json_object"}
    assert "schema" not in response_format
    assert "json_schema" not in response_format


async def test_negotiation_degrades_to_none_without_response_format(cassettes):
    replay = cassettes("negotiate_plain_none")
    async with _client(replay, capabilities=_NO_CAPS) as client:
        outcome = await client.generate(_DECIDE, max_tokens=64, json_schema=_DECISION_SCHEMA)

    assert outcome.mode == "none"
    payload = replay.payloads[0]
    assert "response_format" not in payload
    assert "grammar" not in payload
    assert "canary" not in json.dumps(payload)


async def test_negotiation_grammar_path_when_supported(cassettes):
    replay = cassettes("negotiate_grammar")
    async with _client(replay, capabilities=_GRAMMAR_ONLY) as client:
        outcome = await client.generate([{"role": "user", "content": "say wait"}], grammar=_GRAMMAR)

    assert outcome.mode == "grammar"
    assert outcome.content == "WAIT"
    assert replay.payloads[0]["grammar"] == _GRAMMAR
    assert "response_format" not in replay.payloads[0]


# --- canary probes -----------------------------------------------------------


async def test_probe_llama_cpp_verifies_all_three_canaries(cassettes):
    replay = cassettes("probe_llama_cpp_all_modes")
    async with _client(replay) as client:
        caps = await client.probe()

    assert caps.provider == "llama_cpp"
    assert caps.model == replay.cassette.model
    assert caps.supports_json_schema is True
    assert caps.supports_json_object is True
    assert caps.supports_grammar is True
    assert caps.warmup_ttft_ms is None
    assert len(replay.requests) == 4
    assert [(request.method, request.url.path) for request in replay.requests] == [
        ("GET", "/health"),
        ("POST", "/v1/chat/completions"),
        ("POST", "/v1/chat/completions"),
        ("POST", "/v1/chat/completions"),
    ]
    assert replay.payloads[1]["response_format"]["json_schema"]["schema"] == CANARY_JSON_SCHEMA
    assert replay.payloads[2]["response_format"] == {"type": "json_object"}
    assert replay.payloads[3]["grammar"] == CANARY_GRAMMAR
    assert "grammar" not in replay.payloads[1]
    assert "grammar" not in replay.payloads[2]


async def test_probe_openai_compatible_skips_grammar_canary(cassettes):
    replay = cassettes("probe_openai_compatible_partial")
    async with _client(replay) as client:
        caps = await client.probe()

    assert caps.provider == "openai_compatible"
    assert caps.model == replay.cassette.model
    assert caps.supports_json_schema is False
    assert caps.supports_json_object is True
    assert caps.supports_grammar is False
    assert len(replay.requests) == 4
    assert [(request.method, request.url.path) for request in replay.requests] == [
        ("GET", "/health"),
        ("GET", "/v1/models"),
        ("POST", "/v1/chat/completions"),
        ("POST", "/v1/chat/completions"),
    ]
    # The grammar canary is llama.cpp-only: no outgoing request may carry a grammar field.
    assert all(payload is None or "grammar" not in payload for payload in replay.payloads)
    assert replay.payloads[2]["response_format"]["type"] == "json_schema"
    assert replay.payloads[3]["response_format"] == {"type": "json_object"}


# --- resolve_model_id --------------------------------------------------------


async def test_resolve_model_id_match_order_replayed_across_calls(cassettes):
    replay = cassettes("resolve_model_id_matches")
    async with _client(replay, capabilities=_NO_CAPS) as client:
        resolved = [await client.resolve_model_id() for _ in range(4)]

    assert resolved == [
        {"id": "deepseek-flash", "name": "DeepSeek Flash", "owned_by": "vendor"},
        {"id": "deepseek-flash-0715", "name": "DeepSeek Flash 0715", "owned_by": "vendor"},
        {"id": "ds-0715", "name": "DeepSeek-Flash (renamed 0715)"},
        {"id": "some-other-model"},
    ]
    assert len(replay.requests) == 4
    assert all(
        request.method == "GET" and request.url.path == "/v1/models" for request in replay.requests
    )


async def test_resolve_model_id_unavailable_returns_none_without_raising(cassettes):
    replay = cassettes("resolve_model_id_unavailable")
    async with _client(replay, capabilities=_NO_CAPS) as client:
        resolved = [await client.resolve_model_id() for _ in range(4)]

    assert resolved == [None] * 4
    assert len(replay.requests) == 4
    assert all(
        request.method == "GET" and request.url.path == "/v1/models" for request in replay.requests
    )


# --- strict replay: loader validation, mismatch, unexpected and unconsumed ---


def _write_cassette(path: Path, payload: Mapping[str, Any]) -> Path:
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def _valid_cassette_payload(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "name": "synthetic",
        "description": "synthetic cassette for loader/strictness tests",
        "base_url": "http://localhost:8080",
        "model": "sys1",
        "expected_sleeps_ms": [],
        "exchanges": [
            {
                "request": {"method": "GET", "path": "/health"},
                "response": {"status": 200, "body": "ok"},
            }
        ],
    }
    payload.update(overrides)
    return payload


def test_cassette_loader_rejects_malformed_fixtures(tmp_path):
    empty_path = _write_cassette(tmp_path / "empty.json", _valid_cassette_payload(exchanges=[]))
    with pytest.raises(CassetteError, match="at least one exchange"):
        load_cassette(empty_path)

    remote_path = _write_cassette(
        tmp_path / "remote.json", _valid_cassette_payload(base_url="https://api.example.com/v1")
    )
    with pytest.raises(CassetteError, match="loopback"):
        load_cassette(remote_path)

    bad_error_path = _write_cassette(
        tmp_path / "bad_error.json",
        _valid_cassette_payload(
            exchanges=[
                {
                    "request": {"method": "GET", "path": "/health"},
                    "response": {"error": "NotARealHttpxError"},
                }
            ]
        ),
    )
    with pytest.raises(CassetteError, match="unsupported recorded error"):
        load_cassette(bad_error_path)


async def test_cassette_replay_rejects_mismatch_and_unconsumed(tmp_path):
    cassette = load_cassette(_write_cassette(tmp_path / "strict.json", _valid_cassette_payload()))
    replay = CassetteReplay(cassette)

    wrong_method = httpx.Request("POST", f"{cassette.base_url}/health", json={"model": "sys1"})
    with pytest.raises(AssertionError, match="method mismatch"):
        await replay.handle(wrong_method)
    assert replay.consumed == 0

    wrong_path = httpx.Request("GET", f"{cassette.base_url}/v1/models")
    with pytest.raises(AssertionError, match="path mismatch"):
        await replay.handle(wrong_path)
    assert replay.consumed == 0

    with pytest.raises(AssertionError, match="unconsumed exchange"):
        replay.assert_consumed()

    response = await replay.handle(httpx.Request("GET", f"{cassette.base_url}/health"))
    assert response.status_code == 200
    assert response.text == "ok"
    replay.assert_consumed()

    unexpected = httpx.Request("GET", f"{cassette.base_url}/health")
    with pytest.raises(AssertionError, match="unexpected request"):
        await replay.handle(unexpected)
    assert replay.violations  # recorded even when a caller swallows the assertion

    model_replay = CassetteReplay(load_cassette("retry_503_then_success"))
    wrong_model = httpx.Request(
        "POST",
        f"{model_replay.cassette.base_url}/v1/chat/completions",
        json={
            "model": "other-model",
            "messages": [{"role": "user", "content": "hi"}],
            "temperature": 0.0,
            "stream": True,
        },
    )
    with pytest.raises(AssertionError, match="body field 'model'"):
        await model_replay.handle(wrong_model)
    assert model_replay.consumed == 0

    body_replay = CassetteReplay(load_cassette("negotiate_plain_none"))
    wrong_body = httpx.Request(
        "POST",
        f"{body_replay.cassette.base_url}/v1/chat/completions",
        json={
            "model": body_replay.cassette.model,
            "messages": [{"role": "user", "content": "decide"}],
            "temperature": 0.0,
            "stream": True,
            "max_tokens": 64,
            "response_format": {"type": "json_object"},
        },
    )
    with pytest.raises(AssertionError, match="must be absent"):
        await body_replay.handle(wrong_body)
    assert body_replay.consumed == 0

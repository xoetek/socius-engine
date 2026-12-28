"""D95-D3.2 (TD-287): demo bridge --capture-rejections flag and rejection excerpts in the trace."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import pytest

from socius_engine.graph.snapshot import GraphContext, GraphNode
from socius_engine.inference import MockInference
from socius_engine.orchestrator.turn import TurnRunner

REPO_ROOT = Path(__file__).resolve().parents[2]
BRIDGE_PATH = REPO_ROOT / "examples" / "bridge" / "server.py"


def _load_bridge() -> Any:
    import importlib.util

    spec = importlib.util.spec_from_file_location("d95_bridge_server", BRIDGE_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_bridge_cli_exposes_capture_rejections_off_by_default() -> None:
    bridge = _load_bridge()
    parser = bridge.build_arg_parser()
    defaults = parser.parse_args(["--replay", "trace.jsonl"])
    assert defaults.capture_rejections is False
    assert defaults.rejection_excerpt_chars is None

    enabled = parser.parse_args(
        ["--replay", "trace.jsonl", "--capture-rejections", "--rejection-excerpt-chars", "256"]
    )
    assert enabled.capture_rejections is True
    assert enabled.rejection_excerpt_chars == 256


def test_apply_capture_settings_threads_flag_and_bounds_the_excerpt() -> None:
    bridge = _load_bridge()
    settings = bridge.get_settings()
    assert settings.capture_rejections is False
    parser = bridge.build_arg_parser()

    defaulted = bridge._apply_capture_settings(settings, parser.parse_args(["--replay", "t"]))
    assert defaulted.capture_rejections is False
    assert defaulted.rejection_excerpt_chars == settings.rejection_excerpt_chars

    enabled = bridge._apply_capture_settings(
        settings,
        parser.parse_args(["--replay", "t", "--capture-rejections"]),
    )
    assert enabled.capture_rejections is True

    bounded = bridge._apply_capture_settings(
        settings,
        parser.parse_args(
            ["--replay", "t", "--capture-rejections", "--rejection-excerpt-chars", "0"]
        ),
    )
    assert bounded.capture_rejections is True
    assert bounded.rejection_excerpt_chars == 0

    for bad in ("-1", "9000"):
        with pytest.raises(ValueError, match=r"0\.\.8192"):
            bridge._apply_capture_settings(
                settings,
                parser.parse_args(
                    ["--replay", "t", "--capture-rejections", "--rejection-excerpt-chars", bad]
                ),
            )


def test_demo_bridge_health_reports_capture_rejection_fields(tmp_path: Path) -> None:
    bridge = _load_bridge()
    trace = tmp_path / "trace.jsonl"
    trace.write_text("", encoding="utf-8")
    demo = bridge.DemoBridge(
        mode="replay",
        trace_path=trace,
        session_id="d95:health",
        fixture=bridge.load_fixture(bridge.DEFAULT_SCENARIO),
        settings=bridge.get_settings(),
        graph_enabled=False,
        capture_rejections=True,
        rejection_excerpt_chars=128,
    )
    try:
        payload = demo.health()
    finally:
        demo.close()
    assert payload["capture_rejections"] is True
    assert payload["rejection_excerpt_chars"] == 128
    with pytest.raises(ValueError, match=r"0\.\.8192"):
        bridge.DemoBridge(
            mode="replay",
            trace_path=trace,
            session_id="d95:health-bad",
            fixture=bridge.load_fixture(bridge.DEFAULT_SCENARIO),
            settings=bridge.get_settings(),
            graph_enabled=False,
            rejection_excerpt_chars=9000,
        )


class _Repo:
    async def open_tasks(self, *_a: Any, **_k: Any) -> list[Any]:
        return []

    async def recent_events(self, *_a: Any, **_k: Any) -> list[Any]:
        return []

    async def routes(self) -> list[Any]:
        return []


class _Retriever:
    def __init__(self, ctx: GraphContext) -> None:
        self.repository = _Repo()
        self._ctx = ctx

    async def retrieve(self, *_a: Any, **_k: Any) -> GraphContext:
        return self._ctx


class _Gate:
    async def commit_turn(self, *_a: Any, **_k: Any) -> Any:
        raise AssertionError("rejected payloads must never reach a commit")


async def test_capture_rejections_flag_records_bounded_payload_excerpt_on_the_turn() -> None:
    bridge = _load_bridge()
    resolved = bridge._apply_capture_settings(
        bridge.get_settings(),
        bridge.build_arg_parser().parse_args(
            ["--replay", "t", "--capture-rejections", "--rejection-excerpt-chars", "32"]
        ),
    )
    assert resolved.capture_rejections is True
    assert resolved.rejection_excerpt_chars == 32
    ctx = GraphContext(
        root_key="kael",
        tick=0,
        depth=2,
        graph_version=1,
        nodes=(GraphNode(key="kael", label="Agent", props={"visibility": "PUBLIC"}),),
        edges=(),
    )
    raw = json.dumps(
        {
            "schema_version": "1.0",
            "decision_id": str(UUID(int=1)),
            "session_id": "d95:bridge",
            "tick_id": 0,
            "agent_id": "kael",
            "context_id": str(UUID(int=2)),
            "action": {"type": "WAIT", "duration_ticks": 999, "rationale": "x"},
            "rationale": "x",
        }
    )
    runner = TurnRunner(
        retriever=_Retriever(ctx),  # type: ignore[arg-type]
        inference=MockInference([raw, raw, raw]),
        gatekeeper=_Gate(),  # type: ignore[arg-type]
        executor=SimpleNamespace(),  # type: ignore[arg-type]
        session_id="d95:bridge",
        capture_rejections=resolved.capture_rejections,
        rejection_excerpt_chars=resolved.rejection_excerpt_chars,
        max_attempts=3,
    )
    result = await runner.run("kael", 0)
    assert result.report.degraded is True
    first = result.report.rejected_attempts[0]
    assert first.payload_excerpt is not None
    assert len(first.payload_excerpt) <= 32
    assert first.payload_sha256 is not None


def test_run_replay_preserves_an_explicit_zero_rejection_excerpt_chars(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """D95-D3.2 rider: replay must not turn an explicit `--rejection-excerpt-chars 0` into 2048."""
    bridge = _load_bridge()
    trace = tmp_path / "trace.jsonl"
    trace.write_text("", encoding="utf-8")
    captured: list[dict[str, Any]] = []

    class _FakeBridge:
        def __init__(self, **kwargs: Any) -> None:
            captured.append(kwargs)

        def close(self) -> None:
            pass

    class _FakeServer:
        server_address = ("127.0.0.1", 0)

        def serve_forever(self) -> None:
            pass

        def shutdown(self) -> None:
            pass

        def server_close(self) -> None:
            pass

    monkeypatch.setattr(bridge, "DemoBridge", _FakeBridge)
    monkeypatch.setattr(bridge, "create_server", lambda *_a, **_k: _FakeServer())
    parser = bridge.build_arg_parser()
    zero = parser.parse_args(
        [
            "--replay",
            str(trace),
            "--capture-rejections",
            "--rejection-excerpt-chars",
            "0",
        ]
    )
    assert bridge.run_replay(zero) == 0
    assert captured[-1]["capture_rejections"] is True
    assert captured[-1]["rejection_excerpt_chars"] == 0

    default_args = parser.parse_args(["--replay", str(trace), "--capture-rejections"])
    assert bridge.run_replay(default_args) == 0
    assert captured[-1]["rejection_excerpt_chars"] == 2048

"""D59 unit tests: Player identity, PRIVATE guard, digest/session compatibility."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

import pytest
from pydantic import ValidationError

from socius_engine.api import Player, PlayerReceipt, PlayerTurn
from socius_engine.api.adapter_loading import AdapterInfo
from socius_engine.api.binding import ClientBindingRegistry
from socius_engine.api.engine import SociusEngine, _RecordingAdapter
from socius_engine.api.session import (
    MANIFEST_FILE,
    SESSION_BUNDLE_VERSION,
    SessionManifest,
    SessionTickDigest,
    TickDecisionsRecord,
    fixture_sha256,
    prompt_manifest_sha256,
    read_session_bundle,
    write_session_bundle,
)
from socius_engine.config import Settings
from socius_engine.domain import (
    Agent,
    AgentDecision,
    AgentKind,
    AgentTurnReport,
    Event,
    SpeakTo,
    TickReport,
    Visibility,
    WaitAction,
    WorldFixture,
    player_key_for,
)
from socius_engine.domain import (
    PlayerReceipt as DomainPlayerReceipt,
)
from socius_engine.domain import (
    PlayerTurn as DomainPlayerTurn,
)
from socius_engine.orchestrator import EventQueue, TickEngine
from socius_engine.simulation import NullAdapter
from socius_engine.telemetry import TraceWriter

ROOT = Path(__file__).resolve().parents[2]
WORLD = ROOT / "world" / "demo_v1.json"


def _fixture() -> WorldFixture:
    return WorldFixture.model_validate(json.loads(WORLD.read_text(encoding="utf-8")))


def _facade(tmp_path: Path, *, session_id: str = "d59:unit", max_pending: int = 64) -> SociusEngine:
    fixture = _fixture()
    adapter = NullAdapter()
    trace = TraceWriter(tmp_path / "trace.jsonl")
    tick_engine = TickEngine(
        adapter=adapter,
        event_queue=EventQueue(),
        trace=trace,
        session_seed=42,
        agents=[agent.key for agent in fixture.agents],
        session_id=session_id,
        enable_planner=False,
    )
    return SociusEngine(
        settings=Settings(_env_file=None),
        fixture=fixture,
        adapter=adapter,
        adapter_info=AdapterInfo(
            name="null",
            source="builtin",
            protocol_version="1.0",
            capabilities=adapter.capabilities,
        ),
        session_id=session_id,
        next_tick=0,
        tick_engine=tick_engine,
        recording_adapter=_RecordingAdapter(adapter),
        trace=trace,
        seed=42,
        max_pending_external_events=max_pending,
    )


def test_player_is_derived_from_binding_and_key_is_valid_deterministic() -> None:
    registry = ClientBindingRegistry(known_agents=["kael", "barris"])
    assert registry.player_for_client("alice") is None
    binding = registry.bind_client("alice", "kael")
    assert binding.client_id == "alice" and binding.agent_id == "kael"
    player = registry.player_for_client("alice")
    assert player == Player(player_id="alice", agent_id="kael")
    assert player is not None and player.client_id == "alice"
    registry.bind_client("bob", "barris")
    assert registry.players == (
        Player(player_id="alice", agent_id="kael"),
        Player(player_id="bob", agent_id="barris"),
    )
    assert registry.unbind("alice") is not None
    assert registry.player_for_client("alice") is None
    assert registry.players == (Player(player_id="bob", agent_id="barris"),)

    assert player_key_for("alice") == "player:alice"
    weird = player_key_for("Alice With Spaces!")
    assert weird == player_key_for("Alice With Spaces!")
    assert weird.startswith("player:alice-with-spaces-p") or weird.startswith(
        "player:alice-with-spaces:"
    )
    assert 3 <= len(weird) <= 80
    assert weird != player_key_for("alice with spaces!")
    with pytest.raises(ValueError):
        player_key_for("")
    with pytest.raises(ValueError):
        player_key_for("x" * 129)
    # AgentKind.PLAYER stays an inert fixture enum value; players are never :Agent.
    assert AgentKind.PLAYER.value == "player"
    assert Player.__dataclass_fields__.keys() == {"player_id", "agent_id"}


def test_private_visibility_model_guard_requires_owner_id() -> None:
    assert Visibility.PRIVATE.value == "PRIVATE"
    with pytest.raises(ValidationError):
        Event(
            key="e_private_missing_owner",
            kind="dialogue",
            tick=0,
            summary="secret",
            actor_key="kael",
            visibility=Visibility.PRIVATE,
        )
    event = Event(
        key="e_private_ok",
        kind="dialogue",
        tick=0,
        summary="secret",
        actor_key="kael",
        visibility=Visibility.PRIVATE,
        owner_id="barris",
    )
    assert event.visibility is Visibility.PRIVATE and event.owner_id == "barris"
    with pytest.raises(ValidationError):
        Agent(
            key="kael",
            name="Kael",
            gender="female",
            birth_tick=0,
            visibility=Visibility.PRIVATE,
        )
    agent = Agent(
        key="kael",
        name="Kael",
        gender="female",
        birth_tick=0,
        visibility=Visibility.PRIVATE,
        owner_id="barris",
    )
    assert agent.owner_id == "barris"


def test_tick_digest_excludes_player_receipts_and_keeps_default_digest() -> None:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    report = TickReport(
        session_id="s:1",
        tick_id=0,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=0,
        graph_version_after=1,
        agents=(AgentTurnReport(agent_id="kael", action_type="WAIT", attempts=1),),
        trace_id="s:1:tick:0",
        started_at=now,
        finished_at=now,
    )
    assert report.player_outcomes == ()
    enriched = report.model_copy(
        update={
            "player_outcomes": (
                PlayerReceipt(
                    kind="dialogue",
                    player_id="alice",
                    agent_id="kael",
                    status="rejected",
                    reason="E_CYPHER_LEAK",
                ),
            )
        }
    )
    assert enriched.deterministic_digest() == report.deterministic_digest()
    # Default TickReport JSON carries the additive field (default empty) but digest is unchanged.
    assert "player_outcomes" in report.model_dump(mode="json")


async def test_session_bundle_roundtrip_player_turns_and_old_record_default(
    tmp_path: Path,
) -> None:
    fixture = _fixture()
    now = datetime(2026, 1, 1, tzinfo=UTC)
    report = TickReport(
        session_id="d59:bundle",
        tick_id=0,
        status="COMMIT",
        rng_seed=42,
        graph_version_before=0,
        graph_version_after=1,
        trace_id="d59:bundle:tick:0",
        started_at=now,
        finished_at=now,
    )
    action = SpeakTo(
        type="SPEAK_TO",
        target_agent_id="a:barris",
        dialogue="Cześć",
        rationale="player message",
    )
    turn = DomainPlayerTurn(
        kind="dialogue",
        player_id="alice",
        agent_id="kael",
        action=action,
        private=False,
        decision_id=UUID("00000000-0000-4000-8000-000000000101"),
        context_id=UUID("00000000-0000-4000-8000-000000000102"),
    )
    manifest = SessionManifest(
        bundle_version=SESSION_BUNDLE_VERSION,
        fixture_sha256=fixture_sha256(fixture),
        seed=42,
        session_id="d59:bundle",
        profile={"interactive": False},
        prompt_manifest_sha256=await prompt_manifest_sha256(),
        last_tick=0,
        tick_digests=(
            SessionTickDigest(tick_id=0, deterministic_digest=report.deterministic_digest()),
        ),
    )
    root = tmp_path / "bundle"
    write_session_bundle(
        root,
        manifest=manifest,
        reports=[report],
        decisions={0: {}},
        degraded_reports={0: {}},
        external={0: ()},
        player_turns={0: [turn]},
    )
    loaded = read_session_bundle(root)
    assert loaded.player_turns[0] == (turn,)
    assert json.loads((root / MANIFEST_FILE).read_text(encoding="utf-8"))["seed"] == 42

    # Older decisions rows without player_turns still parse (additive compatibility).
    record = TickDecisionsRecord.model_validate({"tick_id": 0, "decisions": {}})
    assert record.player_turns == ()


async def test_unbound_and_wrong_agent_player_submissions_are_typed_rejections(
    tmp_path: Path,
) -> None:
    engine = _facade(tmp_path, session_id="d59:bindings")
    try:
        unbound = await engine.submit_player_message("spectator", "barris", "hello")
        assert unbound.status == "rejected" and unbound.reason == "unbound_client"
        bad = await engine.submit_player_message("   ", "barris", "hello")
        assert bad.status == "rejected" and bad.reason == "invalid_client_id"
        unbound_action = await engine.submit_player_action(
            "spectator", WaitAction(type="WAIT", duration_ticks=1, rationale="czekam")
        )
        assert unbound_action.status == "rejected" and unbound_action.reason == "unbound_client"
        engine.bind_client("alice", "kael")
        assert engine.player_for_client("alice") == Player(player_id="alice", agent_id="kael")
        assert engine.players == (Player(player_id="alice", agent_id="kael"),)
        wrong = await engine.submit_player_action(
            "alice",
            {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"},
            agent_id="barris",
        )
        assert wrong.status == "rejected" and wrong.reason == "binding_mismatch"
        # Wrong/invalid action payloads carry schema reason codes and never queue.
        bad_action = await engine.submit_player_action("alice", {"type": "WAIT"})
        assert bad_action.status == "rejected"
        assert bad_action.reason in {"E_SCHEMA_MISSING_FIELD", "E_SCHEMA_TYPE"}
        bad_private = await engine.submit_player_action(
            "alice",
            {"type": "WAIT", "duration_ticks": 1, "rationale": "czekam"},
            private=True,
        )
        assert bad_private.status == "rejected" and bad_private.reason == "E_SCHEMA_TYPE"
        # No runner is attached to this facade: accepted validation is unavailable, not silent.
        no_runner = await engine.submit_player_action(
            "alice", WaitAction(type="WAIT", duration_ticks=1, rationale="czekam")
        )
        assert no_runner.status == "rejected" and no_runner.reason == "validator_unavailable"
        assert engine._pending_player == []
        assert DomainPlayerReceipt is PlayerReceipt
        assert DomainPlayerTurn is PlayerTurn
        decision = AgentDecision(
            decision_id=UUID("00000000-0000-4000-8000-000000000201"),
            session_id="d59:unit",
            tick_id=0,
            agent_id="kael",
            context_id=UUID("00000000-0000-4000-8000-000000000202"),
            action=WaitAction(type="WAIT", duration_ticks=1, rationale="czekam"),
            rationale="czekam",
        )
        assert decision.action.type == "WAIT"
    finally:
        await engine.close()

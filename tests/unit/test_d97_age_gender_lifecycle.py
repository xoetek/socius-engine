"""D97 unit tests: age, gender, life stages, prompt rendering and the circadian rule.

Pure unit tests (no Neo4j, no network, no provider). Covers the closed Gender enum, model and
seed validation, the seed template, the worldgen third RNG stream, the derived age/stage
rendering (header + AGENT line), the pure night/day energy rule and the C16 registration.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import ValidationError

from socius_engine.domain import (
    ActivationPlan,
    Agent,
    AgentSeed,
    AgentTurnReport,
    CognitiveState,
    WorldFixture,
)
from socius_engine.domain.character import character_needs_tick, character_tick
from socius_engine.domain.day_clock import age_days, life_stage_for
from socius_engine.domain.invariants import CHECK_BY_INVARIANT, CHECKS
from socius_engine.graph.queries import CHECK_QUERIES
from socius_engine.graph.seed import _NODE_TEMPLATES, _agent_row
from socius_engine.graph.snapshot import GraphContext, GraphNode
from socius_engine.orchestrator import ContextBuilder, EventQueue, TickEngine
from socius_engine.orchestrator.activation import ActivationScheduler, AgentSignals
from socius_engine.orchestrator.consistency import RULES
from socius_engine.simulation import NullAdapter
from socius_engine.simulation.worldgen import generate_fixture
from socius_engine.telemetry import TraceWriter

ROOT = Path(__file__).resolve().parents[2]
SCALE_20_PATH = ROOT / "scenarios" / "scale-20.json"
WORLD_PATH = ROOT / "world" / "demo_v1.json"

# Pre-D97 canonical hash of generate_fixture(20, seed=42, cognitive_ratio=0.25, locations=4)
# after removing only the new gender/birth_tick fields (recorded before the D97 change).
PRE_D97_WORLDGEN_HASH = "b0a555289c0e53d127cd9d62f0861f35862effd87678347142f291c71c78b291"


def _agent_context(
    *,
    tick: int,
    props: dict[str, Any],
    builder: ContextBuilder | None = None,
) -> GraphContext:
    node = GraphNode(
        key="kael", label="Agent", props={"name": "Kael", "visibility": "PUBLIC", **props}
    )
    return GraphContext(
        root_key="kael",
        tick=tick,
        depth=1,
        graph_version=0,
        nodes=(node,),
        edges=(),
    )


def _agent_line(built_text: str) -> str:
    return next(line for line in built_text.splitlines() if line.startswith("AGENT a:kael"))


# --------------------------------------------------------------------------- D97-D2/A1: models


def test_gender_enum_is_closed_female_male() -> None:
    from socius_engine.domain.enums import Gender

    assert {member.value for member in Gender} == {"female", "male"}
    assert Gender("female") is Gender.FEMALE
    assert Gender("male") is Gender.MALE
    with pytest.raises(ValueError):
        Gender("other")


def test_agent_seed_requires_and_validates_gender_and_birth_tick() -> None:
    seed = AgentSeed(key="kael", name="Kael", gender="female", birth_tick=-16800)
    assert seed.gender.value == "female" and seed.birth_tick == -16800
    assert AgentSeed(key="kael", name="Kael", gender="male", birth_tick=0).birth_tick == 0
    with pytest.raises(ValidationError):
        AgentSeed(key="kael", name="Kael", gender="other", birth_tick=0)
    for bad in (True, False, "0", 1.5, None):
        with pytest.raises(ValidationError):
            AgentSeed(key="kael", name="Kael", gender="female", birth_tick=bad)  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        AgentSeed(key="kael", name="Kael", gender="female")  # type: ignore[call-arg]
    with pytest.raises(ValidationError):
        AgentSeed(key="kael", name="Kael", birth_tick=0)  # type: ignore[call-arg]


def test_agent_model_validates_gender_and_birth_tick() -> None:
    agent = Agent(key="kael", name="Kael", gender="male", birth_tick=-12400)
    assert agent.gender.value == "male" and agent.birth_tick == -12400
    with pytest.raises(ValidationError):
        Agent(key="kael", name="Kael", gender="other", birth_tick=0)
    for bad in (True, False, "0", 1.5, None):
        with pytest.raises(ValidationError):
            Agent(key="kael", name="Kael", gender="male", birth_tick=bad)  # type: ignore[arg-type]


def test_seed_row_and_agent_merge_template_carry_lifecycle_props() -> None:
    seed = AgentSeed(key="kael", name="Kael", gender="female", birth_tick=-123)
    row = _agent_row(seed)
    assert row["gender"] == "female"
    assert row["birth_tick"] == -123
    template = _NODE_TEMPLATES["Agent"]
    assert "n.gender = row.gender" in template
    assert "n.birth_tick = row.birth_tick" in template


# --------------------------------------------------------------------------- D97-D7/A2: fixtures


def test_worldgen_third_stream_preserves_pre_d97_fields_and_adds_lifecycle() -> None:
    fixture = generate_fixture(20, seed=42, cognitive_ratio=0.25, locations=4)
    again = generate_fixture(20, seed=42, cognitive_ratio=0.25, locations=4)
    assert fixture == again
    dumped = fixture.model_dump(mode="json", by_alias=True)
    for agent in dumped["agents"]:
        assert set(agent) >= {"gender", "birth_tick"}
        assert agent["gender"] in {"female", "male"}
        assert isinstance(agent["birth_tick"], int)
        assert agent["birth_tick"] <= 0
    stripped = json.loads(json.dumps(dumped))
    for agent in stripped["agents"]:
        agent.pop("gender")
        agent.pop("birth_tick")
    digest = hashlib.sha256(
        json.dumps(stripped, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    ).hexdigest()
    assert digest == PRE_D97_WORLDGEN_HASH

    stages = [life_stage_for(age_days(agent.birth_tick, 0)) for agent in fixture.agents]
    assert set(stages) <= {"adult", "elder"}
    assert "child" not in stages and "elder" in stages and "adult" in stages


def test_scale_20_and_demo_fixture_lifecycle_table_at_tick_zero() -> None:
    generated = generate_fixture(20, seed=42, cognitive_ratio=0.25, locations=4)
    expected_bytes = json.dumps(
        generated.model_dump(mode="json", by_alias=True), ensure_ascii=False, indent=1
    )
    assert SCALE_20_PATH.read_text(encoding="utf-8") == expected_bytes
    scale = WorldFixture.model_validate_json(SCALE_20_PATH.read_text(encoding="utf-8"))
    scale_stages = [life_stage_for(age_days(a.birth_tick, 0)) for a in scale.agents]
    assert "child" not in scale_stages
    assert scale_stages.count("adult") >= 2 and scale_stages.count("elder") >= 1

    demo = WorldFixture.model_validate(json.loads(WORLD_PATH.read_text(encoding="utf-8")))
    rows = {}
    for agent in demo.agents:
        days = age_days(agent.birth_tick, 0)
        rows[agent.key] = (
            agent.gender.value,
            agent.birth_tick,
            days // 20,
            life_stage_for(days),
        )
    assert rows == {
        "kael": ("male", -16800, 42, "adult"),
        "barris": ("male", -12400, 31, "adult"),
        "marta": ("female", -23200, 58, "elder"),
    }
    assert [stage for _, _, _, stage in rows.values()].count("elder") == 1
    assert [stage for _, _, _, stage in rows.values()].count("adult") == 2


# --------------------------------------------------------------------------- D97-D4/D5/A3: prompt


def test_day_header_renders_derived_hour_and_night_cue() -> None:
    builder = ContextBuilder(budget_tokens=1200)
    expected = {
        0: "DZIEN 1 | faza=rano | godzina=0 | noc=tak",
        4: "DZIEN 1 | faza=rano | godzina=4 | noc=tak",
        5: "DZIEN 1 | faza=poludnie | godzina=6 | noc=nie",
        19: "DZIEN 1 | faza=noc | godzina=22 | noc=tak",
        20: "DZIEN 2 | faza=rano | godzina=0 | noc=tak",
    }
    for tick, line in expected.items():
        built = builder.build(
            _agent_context(tick=tick, props={}),
            agent_key="kael",
        )
        assert built.text.splitlines()[1] == line

    custom = ContextBuilder(
        budget_tokens=1200,
        ticks_per_day=4,
        days_per_year=4,
        night_start_hour=0,
        night_end_hour=12,
    )
    assert custom.ticks_per_day == 4
    assert custom.days_per_year == 4
    assert (custom.night_start_hour, custom.night_end_hour) == (0, 12)
    custom_text = custom.build(_agent_context(tick=2, props={}), agent_key="kael").text
    assert custom_text.splitlines()[1] == "DZIEN 1 | faza=wieczor | godzina=12 | noc=nie"


def test_agent_line_renders_plec_wiek_etap_after_existing_fragments() -> None:
    props = {
        "role": "szynkarz",
        "mood": 0.6,
        "energy": 0.8,
        "gold": 14,
        "traits": ["lojalny"],
        "social": 0.5,
        "purpose": 0.5,
        "gender": "male",
        "birth_tick": -16800,
    }
    built = ContextBuilder(budget_tokens=1200).build(
        _agent_context(tick=1000, props=props), agent_key="kael"
    )
    assert _agent_line(built.text) == (
        "AGENT a:kael (Kael)|szynkarz|mood=0.60|energy=0.80|gold=14|traits=lojalny|"
        "social=0.50|purpose=0.50|plec=male|wiek=44l|etap=adult"
    )


def test_agent_line_without_lifecycle_props_is_pre_d97_identical() -> None:
    props = {"role": "szynkarz", "mood": 0.6, "energy": 0.8, "gold": 14}
    built = ContextBuilder(budget_tokens=1200).build(
        _agent_context(tick=1000, props=props), agent_key="kael"
    )
    assert _agent_line(built.text) == ("AGENT a:kael (Kael)|szynkarz|mood=0.60|energy=0.80|gold=14")
    assert "plec=" not in built.text and "wiek=" not in built.text and "etap=" not in built.text
    # A sibling node carrying the lifecycle props renders them appended: this is the D97 change.
    with_props = {**props, "gender": "male", "birth_tick": -16800}
    changed = ContextBuilder(budget_tokens=1200).build(
        _agent_context(tick=1000, props=with_props), agent_key="kael"
    )
    assert _agent_line(changed.text).endswith("|plec=male|wiek=44l|etap=adult")


@pytest.mark.parametrize(
    ("age_days_value", "years", "stage"),
    [
        (15 * 400 + 364, 15, "child"),  # 15y 364d under a 400-day year
        (16 * 400, 16, "adult"),
        (54 * 400 + 399, 54, "adult"),
        (55 * 400, 55, "elder"),
    ],
)
def test_age_and_stage_boundaries_render_right_etap(
    age_days_value: int, years: int, stage: str
) -> None:
    builder = ContextBuilder(budget_tokens=1200, ticks_per_day=20, days_per_year=400)
    props = {"gender": "female", "birth_tick": -(age_days_value * 20)}
    built = builder.build(_agent_context(tick=0, props=props), agent_key="kael")
    assert _agent_line(built.text) == (
        f"AGENT a:kael (Kael)|plec=female|wiek={years}l|etap={stage}"
    )


def test_advancing_the_tick_moves_age_and_stage() -> None:
    builder = ContextBuilder(budget_tokens=1200, ticks_per_day=20, days_per_year=20)
    props = {"gender": "male", "birth_tick": 0}
    cases = {
        6399: ("wiek=15l", "etap=child"),
        6400: ("wiek=16l", "etap=adult"),
        21999: ("wiek=54l", "etap=adult"),
        22000: ("wiek=55l", "etap=elder"),
    }
    for tick, (years_bit, stage_bit) in cases.items():
        line = _agent_line(
            builder.build(_agent_context(tick=tick, props=props), agent_key="kael").text
        )
        assert years_bit in line and stage_bit in line


def test_future_birth_tick_clamps_age_to_zero_without_crashing() -> None:
    props = {"gender": "male", "birth_tick": 50}
    built = ContextBuilder(budget_tokens=1200).build(
        _agent_context(tick=0, props=props), agent_key="kael"
    )
    assert _agent_line(built.text) == "AGENT a:kael (Kael)|plec=male|wiek=0l|etap=child"


# --------------------------------------------------------------------------- D97-D6/A4: circadian


def test_character_circadian_night_day_energy_and_unchanged_mood() -> None:
    day_active = character_tick(
        0.6,
        0.5,
        was_active=True,
        spoke_target_of_agent=True,
        completed_task_by_agent=False,
        is_night=False,
    )
    night_active = character_tick(
        0.6,
        0.5,
        was_active=True,
        spoke_target_of_agent=True,
        completed_task_by_agent=False,
        is_night=True,
    )
    assert day_active[1] == pytest.approx(0.48)
    assert night_active[1] == pytest.approx(0.47)
    # Mood and mood_delta are identical: night is felt only through energy.
    assert day_active[0] == night_active[0]
    assert day_active[2] == night_active[2]

    day_resting = character_tick(
        0.0,
        0.5,
        was_active=False,
        spoke_target_of_agent=False,
        completed_task_by_agent=False,
        is_night=False,
    )
    night_resting = character_tick(
        0.0,
        0.5,
        was_active=False,
        spoke_target_of_agent=False,
        completed_task_by_agent=False,
        is_night=True,
    )
    assert day_resting[1] == pytest.approx(0.54)
    assert night_resting[1] == pytest.approx(0.56)

    # Default is_night=False reproduces pre-D97 numbers exactly.
    default = character_tick(
        0.6,
        0.5,
        was_active=True,
        spoke_target_of_agent=True,
        completed_task_by_agent=False,
    )
    assert default == day_active


def test_character_needs_night_changes_only_energy_not_social_or_purpose() -> None:
    day = character_needs_tick(
        0.6,
        0.8,
        0.6,
        0.4,
        was_active=True,
        spoke_target_of_agent=False,
        completed_task_by_agent=False,
        spoke_involved=True,
        began_task=False,
        completed_task=False,
        is_night=False,
    )
    night = character_needs_tick(
        0.6,
        0.8,
        0.6,
        0.4,
        was_active=True,
        spoke_target_of_agent=False,
        completed_task_by_agent=False,
        spoke_involved=True,
        began_task=False,
        completed_task=False,
        is_night=True,
    )
    assert day[1] == pytest.approx(0.78)
    assert night[1] == pytest.approx(0.77)
    assert (day[0], day[2], day[3], day[4]) == (night[0], night[2], night[3], night[4])


class _FakeRepo:
    async def activation_signals(self, tick: int) -> list[dict[str, Any]]:
        return []

    async def world_state(self) -> dict[str, Any]:
        return {"tick": 0, "graph_version": 0}

    async def agent_core(self, agent_key: str) -> dict[str, Any]:
        return {
            "agent": {"mood": 0.5, "energy": 0.5, "version": 1, "updated_tick": 0},
            "location": None,
            "neighbours": [],
        }


class _SpyGatekeeper:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    async def commit_turn(self, ctx: Any, decision: Any, **kwargs: Any) -> Any:
        self.calls.append({"ctx": ctx, "decision": decision, **kwargs})
        return SimpleNamespace(
            outcome=SimpleNamespace(
                replayed=False, turn_id="char-turn", graph_version_after=int(ctx.graph_version) + 1
            )
        )


class _FakeWriter:
    async def seal_tick(self, tick: int) -> None:
        return None


class _FakeRunner:
    def __init__(self, gatekeeper: _SpyGatekeeper) -> None:
        self.gatekeeper = gatekeeper

    async def run(self, agent_id: str, tick_id: int, *, observations: Sequence[Any] = ()) -> Any:
        report = AgentTurnReport(agent_id=agent_id, attempts=1, degraded=False, action_type="WAIT")
        return SimpleNamespace(report=report, command=None)


class _OneActiveScheduler(ActivationScheduler):
    def activate(
        self,
        agents: Sequence[str],
        states: Mapping[str, CognitiveState] | None,
        events: Sequence[Any],
        tick: int,
        signals: Mapping[str, AgentSignals] | None = None,
    ) -> ActivationPlan:
        return ActivationPlan(
            state={"kael": CognitiveState.ACTIVE},
            active=("kael",),
            deferred=(),
            stats={},
            reasons={},
        )


async def test_engine_call_site_passes_derived_night_flag(tmp_path: Path) -> None:
    # tick 0 hour 0 is night (-0.03 active); tick 5 hour 6 is day (-0.02 active).
    for tick, expected_energy in ((0, 0.47), (5, 0.48)):
        gatekeeper = _SpyGatekeeper()
        trace = TraceWriter(tmp_path / f"trace-{tick}.jsonl")
        engine = TickEngine(
            adapter=NullAdapter(),
            event_queue=EventQueue(),
            trace=trace,
            session_seed=42,
            agents=["kael"],
            scheduler=_OneActiveScheduler(),
            repository=_FakeRepo(),
            writer=_FakeWriter(),
            session_id="session",
            turn_runner=_FakeRunner(gatekeeper),
        )
        try:
            await engine.run_tick(tick)
        finally:
            trace.close()
        assert engine.character_errors == []
        character_calls = [call for call in gatekeeper.calls if call["decision"].agent_id == "kael"]
        assert len(character_calls) == 1
        params = character_calls[0]["actions"][0].params
        assert params["energy"] == pytest.approx(expected_energy)


# --------------------------------------------------------------------------- D97-D8/A5: check


def test_c16_agent_lifecycle_check_is_registered_and_static() -> None:
    assert "C16_agent_lifecycle" in CHECK_QUERIES
    text = CHECK_QUERIES["C16_agent_lifecycle"]
    assert "birth_tick" in text and "w.tick" in text and "birth_tick > w.tick" in text
    assert "gender" in text and "['female', 'male']" in text
    assert "INV-17" in CHECK_BY_INVARIANT and CHECK_BY_INVARIANT["INV-17"] == "C16"
    assert "C16" in CHECKS
    assert "C16" in RULES
    assert ".format" not in text and 'f"MATCH' not in text

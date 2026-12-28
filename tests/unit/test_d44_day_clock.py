"""D44 pure day-clock and deterministic daily planner tests (A1-A3, no I/O)."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from socius_engine.domain import WorldFixture
from socius_engine.domain.day_clock import (
    DAILY_ARCHETYPES,
    PHASE_LENGTH,
    PHASES,
    PLANNER_CREATED_BY,
    PLANNER_MAX_OPEN,
    PLANNER_PRIORITY,
    TICKS_PER_DAY,
    DailyPlan,
    FixtureRefs,
    coerce_fixture_refs,
    daily_task_key,
    day_for,
    is_open_planner_task,
    phase_for,
    phase_window,
    plan_daily_task,
)
from socius_engine.simulation.rng import derive_seed, make_rng

WORLD = Path(__file__).resolve().parents[2] / "world" / "demo_v1.json"

_BOUNDARY_TICKS = [0, 4, 5, 19, 20, 39, 40]
_TABLE = [
    (0, 1, "rano", (0, 4)),
    (4, 1, "rano", (0, 4)),
    (5, 1, "poludnie", (5, 9)),
    (9, 1, "poludnie", (5, 9)),
    (10, 1, "wieczor", (10, 14)),
    (14, 1, "wieczor", (10, 14)),
    (15, 1, "noc", (15, 19)),
    (19, 1, "noc", (15, 19)),
    (20, 2, "rano", (20, 24)),
    (25, 2, "poludnie", (25, 29)),
    (30, 2, "wieczor", (30, 34)),
    (35, 2, "noc", (35, 39)),
    (39, 2, "noc", (35, 39)),
    (40, 3, "rano", (40, 44)),
]


def test_constants_match_gate_contract():
    assert TICKS_PER_DAY == 20
    assert PHASE_LENGTH == 5
    assert PHASES == ("rano", "poludnie", "wieczor", "noc")
    assert DAILY_ARCHETYPES == ("talk", "visit", "free")
    assert PLANNER_CREATED_BY == "planner"
    assert PLANNER_PRIORITY == 5
    assert PLANNER_MAX_OPEN == 2


@pytest.mark.parametrize("tick,day", [(t, (t // 20) + 1) for t in _BOUNDARY_TICKS])
def test_day_for_boundaries(tick: int, day: int):
    assert day_for(tick) == day


@pytest.mark.parametrize("tick,day,phase,window", _TABLE)
def test_day_phase_window_table(tick: int, day: int, phase: str, window: tuple[int, int]):
    assert day_for(tick) == day
    assert phase_for(tick) == phase
    assert phase_window(tick) == window
    start, end = phase_window(tick)
    assert start <= tick <= end
    assert end - start + 1 == PHASE_LENGTH


@pytest.mark.parametrize("tick", [-1, -5, -20, -100])
def test_negative_tick_raises_value_error(tick: int):
    with pytest.raises(ValueError):
        day_for(tick)
    with pytest.raises(ValueError):
        phase_for(tick)
    with pytest.raises(ValueError):
        phase_window(tick)


def test_daily_task_key_format_and_validation():
    assert daily_task_key(1, "kael") == "daily:1:kael:0"
    assert daily_task_key(3, "barris", 2) == "daily:3:barris:2"
    with pytest.raises(ValueError):
        daily_task_key(0, "kael")
    with pytest.raises(ValueError):
        daily_task_key(-2, "kael")
    with pytest.raises(ValueError):
        daily_task_key(1, "")


# --------------------------------------------------------------------------- fixture refs


def test_coerce_none_is_empty():
    assert coerce_fixture_refs(None) == FixtureRefs(agents=(), locations=()) == FixtureRefs()


def test_coerce_mapping_sorts_dedupes_and_accepts_item_forms():
    refs = coerce_fixture_refs(
        {
            "agents": ["marta", "kael", "marta", SimpleNamespace(key="barris")],
            "locations": [{"key": "rynek"}, SimpleNamespace(key="karczma"), "rynek"],
        }
    )
    assert refs.agents == ("barris", "kael", "marta")
    assert refs.locations == ("karczma", "rynek")


def test_coerce_world_fixture_like_object_matches_mapping():
    like = SimpleNamespace(
        agents=[SimpleNamespace(key="kael"), SimpleNamespace(key="barris")],
        locations=[SimpleNamespace(key="rynek"), SimpleNamespace(key="karczma")],
    )
    mapping = {
        "agents": ["kael", "barris"],
        "locations": ["rynek", "karczma"],
    }
    assert coerce_fixture_refs(like) == coerce_fixture_refs(mapping)
    assert coerce_fixture_refs(like) == FixtureRefs(
        agents=("barris", "kael"), locations=("karczma", "rynek")
    )


def test_coerce_real_world_fixture_matches_mapping():
    raw = json.loads(WORLD.read_text(encoding="utf-8"))
    fixture = WorldFixture.model_validate(raw)
    from_fixture = coerce_fixture_refs(fixture)
    from_mapping = coerce_fixture_refs({"agents": raw["agents"], "locations": raw["locations"]})
    assert from_fixture == from_mapping
    assert set(from_fixture.agents) == {"barris", "kael", "marta"}
    assert set(from_fixture.locations) == {"karczma", "rynek"}


def test_planner_works_with_mapping_and_world_fixture_like_object():
    mapping = {"agents": ["kael", "barris", "marta"], "locations": ["karczma", "rynek"]}
    like = SimpleNamespace(
        agents=[SimpleNamespace(key=a) for a in ("marta", "kael", "barris")],
        locations=[SimpleNamespace(key=loc) for loc in ("rynek", "karczma")],
    )
    raw = json.loads(WORLD.read_text(encoding="utf-8"))
    fixture = WorldFixture.model_validate(raw)
    fixture_mapping = coerce_fixture_refs({"agents": raw["agents"], "locations": raw["locations"]})
    display = {
        "kael": "Kael",
        "barris": "Barris",
        "marta": "Marta",
        "karczma": "Karczma",
        "rynek": "Rynek",
    }
    for seed in range(8):
        for day in (1, 2, 3):
            for agent in ("kael", "barris", "marta"):
                plan = plan_daily_task(seed, day, agent, mapping)
                assert plan_daily_task(seed, day, agent, like) == plan
                # world/demo_v1.json has the same agent/location keys as the synthetic refs, but
                # it also carries display names (D80), so only the title differs from key-only refs.
                for named_refs in (fixture, fixture_mapping):
                    named = plan_daily_task(seed, day, agent, named_refs)
                    if plan is None:
                        assert named is None
                        continue
                    assert named is not None
                    assert replace(named, title=plan.title) == plan
                    # D93: talk titles name no agent; visit titles still use location names.
                    assert named.title == (
                        "Porozmawiaj z kimś"
                        if plan.archetype == "talk"
                        else f"Odwiedź {display[plan.target]}"
                    )
                    if plan.archetype == "visit":
                        assert named.title != plan.title


def test_coerce_fixture_refs_extracts_display_names_and_preserves_them():
    refs = coerce_fixture_refs(
        {
            "agents": [
                {"key": "kael", "name": "  Kael  "},
                SimpleNamespace(key="barris", name="Barris"),
                "marta",
                {"key": "marta", "name": "Marta"},
                SimpleNamespace(key="barris", name=""),
            ],
            "locations": [
                {"key": "rynek", "name": "Rynek"},
                SimpleNamespace(key="karczma", name="Karczma"),
                {"key": "karczma", "name": "   "},
                SimpleNamespace(key="rynek"),
            ],
        }
    )
    assert refs.agents == ("barris", "kael", "marta")
    assert refs.agent_names == (("barris", "Barris"), ("kael", "Kael"), ("marta", "Marta"))
    assert refs.locations == ("karczma", "rynek")
    assert refs.location_names == (("karczma", "Karczma"), ("rynek", "Rynek"))
    # Display names survive re-coercion of a FixtureRefs.
    assert coerce_fixture_refs(refs) == refs
    # A named duplicate wins over a key-only entry regardless of input order.
    reordered = coerce_fixture_refs(
        {
            "agents": [
                SimpleNamespace(key="marta"),
                {"key": "marta", "name": "Marta"},
                {"key": "kael", "name": "Kael"},
                "kael",
            ],
            "locations": [],
        }
    )
    assert reordered.agent_names == (("kael", "Kael"), ("marta", "Marta"))
    # Name-less refs keep the empty display-name defaults and unchanged equality.
    bare = coerce_fixture_refs({"agents": ["kael"], "locations": []})
    assert bare == FixtureRefs(agents=("kael",), locations=())
    assert bare.agent_names == ()
    assert bare.location_names == ()


def test_planner_titles_use_display_names_when_present_and_keys_otherwise():
    display = {
        "kael": "Kael",
        "barris": "Barris",
        "marta": "Marta",
        "karczma": "Karczma",
        "rynek": "Rynek",
    }
    named_refs = {
        "agents": [{"key": key, "name": display[key]} for key in ("kael", "barris", "marta")],
        "locations": [{"key": key, "name": display[key]} for key in ("karczma", "rynek")],
    }
    plain_refs = {"agents": ["kael", "barris", "marta"], "locations": ["karczma", "rynek"]}
    seen_talk = False
    seen_visit = False
    for seed in range(12):
        for day in range(1, 6):
            for agent in ("kael", "barris", "marta"):
                named = plan_daily_task(seed, day, agent, named_refs)
                plain = plan_daily_task(seed, day, agent, plain_refs)
                if plain is None:
                    assert named is None
                    continue
                assert named is not None
                assert named.target == plain.target
                assert replace(named, title=plain.title) == plain
                if plain.archetype == "talk":
                    seen_talk = True
                    # D93-D4.4: a stored talk title carries no agent name (or raw key).
                    assert named.title == plain.title == "Porozmawiaj z kimś"
                else:
                    seen_visit = True
                    assert named.title == f"Odwiedź {display[plain.target]}"
                    assert plain.title == f"Odwiedź {plain.target}"
                    assert named.title != plain.title
    assert seen_talk and seen_visit


def test_plan_target_is_raw_key_and_rng_selection_unchanged_with_names():
    named_refs = FixtureRefs(
        agents=("barris", "kael", "marta"),
        locations=("karczma", "rynek"),
        agent_names=(("barris", "Barris"), ("kael", "Kael"), ("marta", "Marta")),
        location_names=(("karczma", "Karczma"), ("rynek", "Rynek")),
    )
    plain_refs = {"agents": ["barris", "kael", "marta"], "locations": ["karczma", "rynek"]}
    for seed in range(12):
        for day in range(1, 6):
            for agent in ("kael", "barris", "marta"):
                rng = make_rng(derive_seed(seed, day, agent))
                archetype = rng.choice(DAILY_ARCHETYPES)
                named = plan_daily_task(seed, day, agent, named_refs)
                plain = plan_daily_task(seed, day, agent, plain_refs)
                assert named == plan_daily_task(seed, day, agent, named_refs)
                if archetype == "free":
                    assert named is None
                    assert plain is None
                    continue
                assert named is not None
                assert plain is not None
                assert named.archetype == plain.archetype == archetype
                if archetype == "talk":
                    eligible = tuple(r for r in ("barris", "kael", "marta") if r != agent)
                    expected_target = rng.choice(eligible)
                    assert named.title == plain.title == "Porozmawiaj z kimś"
                else:
                    expected_target = rng.choice(("karczma", "rynek"))
                    assert named.title == (
                        f"Odwiedź {dict(named_refs.location_names)[expected_target]}"
                    )
                # The structured target stays the raw key; only the title carries the name.
                assert named.target == plain.target == expected_target
                assert expected_target in (
                    named_refs.agents if archetype == "talk" else named_refs.locations
                )
                assert replace(named, title=plain.title) == plain


# --------------------------------------------------------------------------- planner


def test_same_seed_is_deterministic_across_calls():
    refs = {"agents": ["kael", "barris", "marta"], "locations": ["karczma", "rynek"]}
    first = plan_daily_task(42, 3, "kael", refs)
    for _ in range(10):
        again = plan_daily_task(42, 3, "kael", refs)
        assert again == first
        if first is not None:
            assert again is not None
            assert again.params(40) == first.params(40)


def test_archetypes_and_targets_vary_statistically():
    refs = {"agents": ["kael", "barris", "marta"], "locations": ["karczma", "rynek"]}
    archetypes: set[str] = set()
    talk_targets: set[str] = set()
    visit_targets: set[str] = set()
    plans = 0
    for seed in range(12):
        for day in range(1, 6):
            for agent in ("kael", "barris", "marta"):
                archetype = make_rng(derive_seed(seed, day, agent)).choice(DAILY_ARCHETYPES)
                plan = plan_daily_task(seed, day, agent, refs)
                archetypes.add(archetype)
                if plan is None:
                    continue
                plans += 1
                assert plan.archetype == archetype
                if plan.archetype == "talk":
                    assert plan.target is not None
                    talk_targets.add(plan.target)
                elif plan.archetype == "visit":
                    assert plan.target is not None
                    visit_targets.add(plan.target)
    assert archetypes == set(DAILY_ARCHETYPES)
    assert len(talk_targets) >= 2
    assert len(visit_targets) >= 2
    assert plans > 0


def test_generated_targets_exist_in_fixture_refs_and_titles_match():
    refs = {"agents": ["kael", "barris", "marta"], "locations": ["karczma", "rynek"]}
    coerced = coerce_fixture_refs(refs)
    seen_talk = False
    seen_visit = False
    for seed in range(12):
        for day in range(1, 6):
            for agent in ("kael", "barris", "marta"):
                plan = plan_daily_task(seed, day, agent, refs)
                if plan is None:
                    continue
                assert plan.task_key == f"daily:{day}:{agent}:0"
                assert plan.assignee == agent
                assert plan.day == day
                assert plan.due_tick == (day - 1) * TICKS_PER_DAY + TICKS_PER_DAY - 1
                assert plan.priority == PLANNER_PRIORITY
                assert plan.created_by == PLANNER_CREATED_BY
                if plan.archetype == "talk":
                    seen_talk = True
                    assert plan.target in coerced.agents
                    assert plan.target != agent
                    assert plan.title == "Porozmawiaj z kimś"
                elif plan.archetype == "visit":
                    seen_visit = True
                    assert plan.target in coerced.locations
                    assert plan.title == f"Odwiedź {plan.target}"
                else:  # pragma: no cover - free never yields a plan
                    raise AssertionError(f"unexpected plan archetype: {plan.archetype}")
    assert seen_talk and seen_visit


def test_free_day_creates_nothing():
    refs = {"agents": ["kael", "barris", "marta"], "locations": ["karczma", "rynek"]}
    free_samples = [
        (seed, day, agent)
        for seed in range(5)
        for day in range(1, 4)
        for agent in ("kael", "barris", "marta")
        if make_rng(derive_seed(seed, day, agent)).choice(DAILY_ARCHETYPES) == "free"
    ]
    assert free_samples, "expected at least one deterministic free pick in the sample table"
    for seed, day, agent in free_samples:
        assert plan_daily_task(seed, day, agent, refs) is None


@pytest.mark.parametrize("seed,day,agent", [(0, 1, "kael"), (1, 1, "kael"), (2, 2, "kael")])
def test_cap_of_two_open_planner_tasks_returns_none(seed: int, day: int, agent: str):
    refs = {"agents": ["kael", "barris", "marta"], "locations": ["karczma", "rynek"]}
    # Ensure we start from a day/agent that would otherwise generate a plan.
    if make_rng(derive_seed(seed, day, agent)).choice(DAILY_ARCHETYPES) == "free":
        seed += 100
    assert plan_daily_task(seed, day, agent, refs) is not None
    assert plan_daily_task(seed, day, agent, refs, open_planner_tasks=1) is not None
    assert plan_daily_task(seed, day, agent, refs, open_planner_tasks=2) is None
    assert plan_daily_task(seed, day, agent, refs, open_planner_tasks=3) is None


def test_plan_is_none_when_no_solvable_target():
    only_self = {"agents": ["kael"], "locations": []}
    for seed in range(30):
        assert plan_daily_task(seed, 1, "kael", only_self) is None

    # With self excluded, a talk pick against a sole-agent fixture has no eligible target.
    assert all(plan_daily_task(seed, 1, "kael", only_self) is None for seed in range(50))

    # No locations means a visit pick can never produce a plan.
    no_locations = {"agents": ["kael", "barris"], "locations": []}
    for seed in range(30):
        plan = plan_daily_task(seed, 1, "kael", no_locations)
        assert plan is None or plan.archetype == "talk"


def test_talk_never_targets_self():
    refs = {"agents": ["kael", "barris", "marta"], "locations": ["karczma", "rynek"]}
    talk_plans = []
    for seed in range(12):
        for day in range(1, 6):
            for agent in ("kael", "barris", "marta"):
                plan = plan_daily_task(seed, day, agent, refs)
                if plan is not None and plan.archetype == "talk":
                    talk_plans.append(plan)
                    assert plan.target != agent
    assert talk_plans


def test_existing_day_key_is_idempotent_noop():
    refs = {"agents": ["kael", "barris", "marta"], "locations": ["karczma", "rynek"]}
    plan = plan_daily_task(0, 1, "kael", refs)
    assert plan is not None  # (0, 1, kael) is a non-free sample
    key = daily_task_key(1, "kael")
    assert plan_daily_task(0, 1, "kael", refs, existing_keys=[key]) is None
    assert plan_daily_task(0, 1, "kael", refs, existing_keys={key, "t_other"}) is None
    assert plan_daily_task(0, 1, "kael", refs, existing_keys=["t_other"]) == plan


def test_seeded_and_world_init_tasks_do_not_count():
    seeded = [
        {
            "key": "t_seed_debt",
            "title": "Ściągnąć dług",
            "status": "open",
            "created_by": "world_init",
        },
        {"key": "t_seed_herbs", "title": "Dostarczyć zioła", "status": "in_progress"},
        {
            "key": "t_seed_roof",
            "title": "Naprawić dach",
            "status": "blocked",
            "created_by": "narrator",
        },
    ]
    assert not any(is_open_planner_task(task) for task in seeded)
    assert sum(is_open_planner_task(task) for task in seeded) == 0

    planner_tasks = [
        {"key": "daily:1:kael:0", "status": "open"},
        {"task_key": "daily:1:kael:1", "status": "in_progress", "created_by": "planner"},
    ]
    assert all(is_open_planner_task(task) for task in planner_tasks)
    assert is_open_planner_task({"key": "daily:1:kael:0"}) is True  # status defaults to open
    assert is_open_planner_task({"key": "daily:1:kael:0", "status": "blocked"}) is True
    assert is_open_planner_task({"key": "daily:1:kael:0", "status": "done"}) is False
    assert (
        is_open_planner_task(
            {"key": "daily:1:kael:0", "status": "open", "created_by": "world_init"}
        )
        is False
    )

    refs = {"agents": ["kael", "barris", "marta"], "locations": ["karczma", "rynek"]}
    open_count = sum(is_open_planner_task(task) for task in seeded)
    assert plan_daily_task(0, 1, "kael", refs, open_planner_tasks=open_count) is not None


def test_daily_plan_params_contract():
    refs = {"agents": ["kael", "barris", "marta"], "locations": ["karczma", "rynek"]}
    plan = DailyPlan(
        task_key=daily_task_key(2, "kael"),
        title="Odwiedź karczma",
        assignee="kael",
        archetype="visit",
        target="karczma",
        day=2,
        due_tick=39,
    )
    params = plan.params(20)
    for field in ("task_key", "assignee", "title", "priority", "due_tick", "created_by", "source"):
        assert field in params
    assert params["task_key"] == "daily:2:kael:0"
    assert params["assignee"] == "kael"
    assert params["title"] == "Odwiedź karczma"
    assert params["priority"] == 5
    assert params["due_tick"] == 39
    assert params["created_by"] == "planner"
    assert params["source"] == "system"

    generated = plan_daily_task(0, 1, "kael", refs)
    assert generated is not None
    assert generated.params(0)["due_tick"] == 19


def test_d96_calendar_constants_leave_existing_default_clock_unchanged():
    from socius_engine.domain.day_clock import (
        ADULT_AGE_YEARS,
        DAYS_PER_YEAR,
        ELDER_AGE_YEARS,
        HOLIDAYS,
        MAX_DAYS_PER_YEAR,
        MIN_DAYS_PER_YEAR,
        NIGHT_END_HOUR,
        NIGHT_START_HOUR,
        SEASONS,
        clock_for,
        day_end_tick,
    )

    assert DAYS_PER_YEAR == 20
    assert (MIN_DAYS_PER_YEAR, MAX_DAYS_PER_YEAR) == (4, 400)
    assert SEASONS == ("wiosna", "lato", "jesien", "zima")
    assert (NIGHT_START_HOUR, NIGHT_END_HOUR) == (21, 5)
    assert (ADULT_AGE_YEARS, ELDER_AGE_YEARS) == (16, 55)
    assert "boze_narodzenie" in HOLIDAYS
    # Existing D44 defaults stay byte-identical at 20 ticks/day.
    for tick, day, phase, window in _TABLE:
        assert day_for(tick) == day
        assert phase_for(tick) == phase
        assert phase_window(tick) == window
    assert day_end_tick(1) == 19
    assert day_end_tick(2) == 39
    view = clock_for(0)
    assert (view.day, view.phase) == (day_for(0), phase_for(0))

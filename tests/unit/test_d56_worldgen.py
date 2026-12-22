"""D56-T3: scale world fixture — routes, items, facts and satisfiable task conditions."""

from __future__ import annotations

import json
from pathlib import Path

from socius_engine.domain import RESERVED_PREFIXES, WorldFixture
from socius_engine.domain.ontology import RouteEdge, find_route
from socius_engine.simulation.worldgen import generate_fixture

REPO_ROOT = Path(__file__).resolve().parents[2]
SCALE_20_PATH = REPO_ROOT / "scenarios" / "scale-20.json"
ITEM_KINDS = {"weapon", "tool", "food", "key", "treasure"}


def _assert_condition_references(fixture: WorldFixture) -> None:
    agent_keys = {agent.key for agent in fixture.agents}
    location_keys = {location.key for location in fixture.locations}
    item_keys = {item.key for item in fixture.items}
    fact_keys = {fact.key for fact in fixture.facts}
    for task in fixture.tasks:
        cond = task.effective_condition()
        assert cond is not None, f"task {task.key!r} has no condition"
        if cond.kind == "at":
            assert cond.agent in agent_keys
            assert cond.location in location_keys
        elif cond.kind == "item_at":
            assert cond.item in item_keys
            assert cond.location in location_keys
        elif cond.kind == "item_owned":
            assert cond.item in item_keys
            assert cond.agent in agent_keys
        elif cond.kind == "debt_amount":
            assert cond.fact in fact_keys


def _assert_routes_connected(fixture: WorldFixture) -> None:
    routes = tuple(
        RouteEdge(edge.from_key, edge.to, edge.travel_ticks or 0)
        for edge in fixture.edges
        if edge.type == "CONNECTS"
    )
    assert routes, "fixture has no CONNECTS route edges"
    keys = [location.key for location in fixture.locations]
    for edge in fixture.edges:
        if edge.type == "CONNECTS":
            assert edge.travel_ticks is not None and 1 <= edge.travel_ticks <= 10
    for origin in keys:
        for destination in keys:
            assert find_route(routes, origin, destination) is not None, (
                f"no route {origin!r} -> {destination!r}"
            )


def test_worldgen_is_deterministic_for_same_args() -> None:
    a = generate_fixture(20, seed=42, cognitive_ratio=0.25, locations=4)
    b = generate_fixture(20, seed=42, cognitive_ratio=0.25, locations=4)
    assert a.model_dump(mode="json", by_alias=True) == b.model_dump(mode="json", by_alias=True)
    assert a == b


def test_scale_20_fixture_has_connected_routes_items_facts_and_valid_conditions() -> None:
    fixture = generate_fixture(20, seed=42, cognitive_ratio=0.25, locations=4)
    assert len(fixture.agents) == 20
    assert len(fixture.locations) >= 2
    assert fixture.items, "generated fixture has no items"
    assert fixture.facts, "generated fixture has no facts"
    assert fixture.tasks, "generated fixture has no tasks"

    _assert_routes_connected(fixture)
    _assert_condition_references(fixture)

    agent_keys = {agent.key for agent in fixture.agents}
    location_keys = {location.key for location in fixture.locations}
    for item in fixture.items:
        assert item.kind in ITEM_KINDS
        assert item.owner in agent_keys
        assert not item.key.startswith(RESERVED_PREFIXES)
    owned = {(item.owner, item.key) for item in fixture.items}
    for task in fixture.tasks:
        cond = task.effective_condition()
        assert cond is not None and cond.kind == "item_owned"
        # satisfiable at seed time: the assignee owns the referenced item
        assert (cond.agent, cond.item) in owned
        assert cond.agent == task.assignee

    assert len(fixture.facts) == len(fixture.agents)
    for fact, agent in zip(fixture.facts, fixture.agents, strict=True):
        assert fact.predicate == "PRACUJE_W"
        assert fact.subject == agent.key
        assert fact.object in location_keys
        assert fact.known_by == [agent.key]
        assert fact.statement
        assert 0.0 <= fact.confidence <= 1.0
        assert not fact.key.startswith(RESERVED_PREFIXES)


def test_scale_20_file_matches_generator_exactly() -> None:
    fixture = generate_fixture(20, seed=42, cognitive_ratio=0.25, locations=4)
    expected = json.dumps(
        fixture.model_dump(mode="json", by_alias=True), ensure_ascii=False, indent=1
    )
    actual = SCALE_20_PATH.read_text(encoding="utf-8")
    assert actual == expected
    assert len(fixture.agents) == 20
    loaded = WorldFixture.model_validate_json(actual)
    assert loaded.model_dump(mode="json", by_alias=True) == fixture.model_dump(
        mode="json", by_alias=True
    )
    assert '"from"' in actual
    assert '"from_key"' not in actual


def test_scale_200_count_pins() -> None:
    fixture = generate_fixture(200, seed=42, cognitive_ratio=0.05)
    assert len(fixture.agents) == 200
    assert len(fixture.locations) == 20
    assert len(fixture.tasks) == 10
    _assert_routes_connected(fixture)
    _assert_condition_references(fixture)
    assert len(fixture.items) == len(fixture.tasks)
    assert len(fixture.facts) == len(fixture.agents)


# --- D73-D3: identity & naming hygiene -------------------------------------


def _first_tokens(fixture: WorldFixture) -> list[str]:
    return [agent.name.split()[0] for agent in fixture.agents]


def test_d73_first_names_unique_at_scale_20_and_200() -> None:
    for count, kwargs in (
        (20, {"seed": 42, "cognitive_ratio": 0.25, "locations": 4}),
        (200, {"seed": 42, "cognitive_ratio": 0.05}),
    ):
        fixture = generate_fixture(count, **kwargs)
        first_tokens = _first_tokens(fixture)
        assert len(first_tokens) == count
        assert len(set(first_tokens)) == count, f"duplicate first names at scale {count}"
        assert len({agent.name for agent in fixture.agents}) == count


def test_d73_first_names_stay_unique_beyond_the_pool() -> None:
    fixture = generate_fixture(210, seed=42, cognitive_ratio=0.05)
    first_tokens = _first_tokens(fixture)
    assert len(first_tokens) == 210
    assert len(set(first_tokens)) == 210


def test_d73_location_names_are_polish_and_unique() -> None:
    english_tokens = ("Tavern", "Market", "Road", "Room")
    for count, kwargs in (
        (20, {"seed": 42, "cognitive_ratio": 0.25, "locations": 4}),
        (200, {"seed": 42, "cognitive_ratio": 0.05}),
    ):
        fixture = generate_fixture(count, **kwargs)
        names = [location.name for location in fixture.locations]
        assert len(set(names)) == len(names), f"duplicate location names at scale {count}"
        for location in fixture.locations:
            assert location.name
            assert location.kind in ("tavern", "market", "road", "room")
            for token in english_tokens:
                assert token not in location.name


def test_d73_fact_statements_name_generated_locations() -> None:
    fixture = generate_fixture(20, seed=42, cognitive_ratio=0.25, locations=4)
    location_names = {location.key: location.name for location in fixture.locations}
    for fact in fixture.facts:
        assert fact.object in location_names
        assert location_names[fact.object] in fact.statement
    used_names = {
        location_names[fact.object]
        for fact in fixture.facts
        if location_names[fact.object] in fact.statement
    }
    assert used_names == set(location_names.values())


def test_d73_rng_draw_order_preserved() -> None:
    """RNG-derived fields are byte-identical to the pre-D73 generator (values captured then)."""
    fixture = generate_fixture(20, seed=42, cognitive_ratio=0.25, locations=4)
    first_agent = fixture.agents[0]
    assert (first_agent.mood, first_agent.energy, first_agent.gold) == (0.28, 0.22, 17)
    knows = [edge for edge in fixture.edges if edge.type == "KNOWS"]
    assert (knows[0].trust, knows[0].affinity) == (0.66, 0.09)
    assert (fixture.tasks[0].priority, fixture.tasks[0].due_tick) == (4, 62)
    assert (fixture.tasks[1].priority, fixture.tasks[1].due_tick) == (7, 13)
    connects = [edge for edge in fixture.edges if edge.type == "CONNECTS"]
    assert [edge.travel_ticks for edge in connects] == [2, 2, 1]
    assert (fixture.items[0].kind, fixture.items[0].value) == ("weapon", 15)
    assert fixture.facts[0].confidence == 0.98

    fixture_200 = generate_fixture(200, seed=42, cognitive_ratio=0.05)
    agent_200 = fixture_200.agents[0]
    assert (agent_200.mood, agent_200.energy, agent_200.gold) == (0.28, 0.22, 17)
    knows_200 = [edge for edge in fixture_200.edges if edge.type == "KNOWS"]
    assert (knows_200[0].trust, knows_200[0].affinity) == (0.66, 0.09)
    assert (fixture_200.tasks[0].priority, fixture_200.tasks[0].due_tick) == (4, 62)
    connects_200 = [edge for edge in fixture_200.edges if edge.type == "CONNECTS"]
    assert connects_200[0].travel_ticks == 2
    assert (fixture_200.items[0].kind, fixture_200.items[0].value) == ("key", 12)
    assert fixture_200.facts[0].confidence == 0.97


async def test_d73_scripted_inference_parses_named_and_bare_agent_lines() -> None:
    import json as json_module

    from socius_engine.simulation.scripted_inference import ScriptedInference

    cases = {
        "AGENT a:agent_0007 (Jan z Rynku)|szynkarz|WAIT": "agent_0007",
        "AGENT a:kael|ego|WAIT": "kael",
    }
    for line, expected in cases.items():
        model = ScriptedInference()
        outcome = await model.generate([{"role": "user", "content": f"t=1 kontekst\n{line}\n"}])
        payload = json_module.loads(outcome.content)
        assert payload["agent_id"] == expected

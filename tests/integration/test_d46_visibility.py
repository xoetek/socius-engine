"""D46-T3 integration: ambient visibility is location-scoped and renders in world voice."""

from __future__ import annotations

from typing import Any

from socius_engine.domain import ValidatedAction, ValidatedTurn
from socius_engine.graph import GraphRepository
from socius_engine.graph.writer import Writer
from socius_engine.orchestrator import ContextBuilder

BEAT = "Deszcz pada nad karczmą."


async def _ambient_turn(driver: Any, tick: int = 2) -> None:
    repo = GraphRepository(driver)
    writer = Writer(driver)
    gv = int((await repo.world_state())["graph_version"])
    outcome = await writer.commit_turn(
        ValidatedTurn(
            turn_id=f"d46:ambient:{tick}",
            session_id="d46:visibility",
            tick=tick,
            agent_key="world",
            graph_version=gv,
            actions=(
                ValidatedAction(
                    kind="ambient_beat",
                    params={"summary": BEAT, "location_key": "karczma"},
                ),
            ),
        ),
        lease_owner="world-worker",
    )
    assert outcome.replayed is False


async def _context_for(repo: GraphRepository, agent: str, tick: int):
    ctx = await repo.ego_subgraph(agent, tick, depth=2, allowed_visibility=["PUBLIC"])
    return ctx, ContextBuilder(budget_tokens=2000).build(ctx, agent_key=agent)


async def _move_agent(driver: Any, agent: str, location: str, tick: int) -> None:
    async with driver.session() as session:
        await session.run(
            "MATCH (:Agent {key: $agent})-[r:LOCATED_IN]->() "
            "WHERE r.valid_to_tick IS NULL SET r.valid_to_tick = $tick",
            agent=agent,
            tick=tick,
        )
        await session.run(
            "MATCH (a:Agent {key: $agent}), (l:Location {key: $location}) "
            "CREATE (a)-[r:LOCATED_IN {valid_from_tick: $tick, since_tick: $tick, "
            "valid_to_tick: null, source: 'world_init', confidence: 1.0, version: 1}]->(l)",
            agent=agent,
            location=location,
            tick=tick,
        )


async def test_ambient_event_is_visible_only_at_its_location_and_renders_in_world_voice(seeded):
    await _ambient_turn(seeded, tick=2)
    repo = GraphRepository(seeded)

    # kael and barris are in karczma; marta is in rynek.
    ctx_kael, built_kael = await _context_for(repo, "kael", 2)
    assert "ambient:2" in {node.key for node in ctx_kael.nodes}
    line = f'ZDARZ t=2 swiat: "{BEAT}"'
    assert line in built_kael.text
    assert line in built_kael.sections["ZDARZENIA"]
    assert "ambient:2" not in "\n".join(built_kael.sections["PRAWDA"])
    assert "ambient:2" not in "\n".join(built_kael.sections["PRZEKONANIA"])
    assert not any(
        row.startswith("KRAW") and "ambient:2" in row for row in built_kael.text.splitlines()
    )
    # Byte-identical deterministic re-render.
    _, built_again = await _context_for(repo, "kael", 2)
    assert built_again.text == built_kael.text
    assert built_again.prompt_hash == built_kael.prompt_hash

    # marta in rynek does not see it.
    ctx_marta, built_marta = await _context_for(repo, "marta", 2)
    assert "ambient:2" not in {node.key for node in ctx_marta.nodes}
    assert BEAT not in built_marta.text
    assert 'swiat: "' not in built_marta.text

    # Moving marta to karczma at tick 3 makes the ambient beat visible there at tick 4.
    await _move_agent(seeded, "marta", "karczma", 3)
    ctx_moved, built_moved = await _context_for(repo, "marta", 4)
    assert "ambient:2" in {node.key for node in ctx_moved.nodes}
    assert line in built_moved.text

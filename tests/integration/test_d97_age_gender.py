"""D97 integration (real Neo4j): seeded lifecycle props and C16 consistency check."""

from __future__ import annotations

from typing import Any

from socius_engine.graph import GraphRepository


async def _props(driver: Any, key: str) -> dict[str, Any]:
    async with driver.session() as session:
        record = await (
            await session.run("MATCH (a:Agent {key: $key}) RETURN properties(a) AS props", key=key)
        ).single()
    assert record is not None
    return dict(record["props"])


async def test_seeded_agents_persist_gender_and_birth_tick(seeded: Any) -> None:
    props = {key: await _props(seeded, key) for key in ("kael", "barris", "marta")}
    assert {key: (row["gender"], row["birth_tick"]) for key, row in props.items()} == {
        "kael": ("male", -16800),
        "barris": ("male", -12400),
        "marta": ("female", -23200),
    }


async def test_c16_clean_graph_green_and_reports_lifecycle_violations(seeded: Any) -> None:
    repo = GraphRepository(seeded)
    assert await repo.run_check("C16_agent_lifecycle") == []

    async with seeded.session() as session:
        await session.run("MATCH (a:Agent {key: 'kael'}) SET a.birth_tick = 1")
        await session.run("MATCH (a:Agent {key: 'marta'}) SET a.gender = 'other'")

    rows = await repo.run_check("C16_agent_lifecycle")
    by_agent = {str(row["agent"]): row for row in rows}
    assert set(by_agent) == {"kael", "marta"}
    assert by_agent["kael"]["birth_tick"] == 1
    assert by_agent["marta"]["gender"] == "other"

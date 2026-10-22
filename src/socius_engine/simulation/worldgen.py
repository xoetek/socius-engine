"""Procedural world generation (M6-T3): ``socius gen-world``.

Deterministic from the seed: roles, locations, relationships and tasks, plus a routine state
machine label per agent so the scale profile can keep most agents non-cognitive.
"""

from __future__ import annotations

import random
from typing import Any

from ..domain import WorldFixture

__all__ = ["generate_fixture", "ROLES", "LOCATION_KINDS"]

ROLES = ("szynkarz", "najemnik", "gończyni", "kupiec", "strażnik", "rzemieślnik")
LOCATION_KINDS = ("tavern", "market", "road", "room")
_FIRST = ("Kael", "Barris", "Marta", "Iwan", "Zofia", "Piotr", "Hanka", "Jur", "Aldona", "Mikołaj")
_LAST = ("z Karczmy", "z Rynku", "z Traktu", "z Bramy", "z Młyna", "z Kuźni")


def generate_fixture(
    agents: int,
    *,
    seed: int = 42,
    cognitive_ratio: float = 0.05,
    locations: int | None = None,
) -> WorldFixture:
    rng = random.Random(seed)
    n_locations = locations or max(2, agents // 10)

    locs: list[dict[str, Any]] = []
    for i in range(n_locations):
        kind = LOCATION_KINDS[i % len(LOCATION_KINDS)]
        locs.append(
            {
                "key": f"loc_{i:04d}",
                "name": f"{kind.title()} {i}",
                "kind": kind,
                "region": "Stare Miasto" if i % 2 == 0 else "Przedmieście",
            }
        )

    agent_rows: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    tasks: list[dict[str, Any]] = []
    cognitive_cutoff = max(1, int(agents * cognitive_ratio))

    for i in range(agents):
        key = f"agent_{i:04d}"
        role = ROLES[i % len(ROLES)]
        agent_rows.append(
            {
                "key": key,
                "name": f"{_FIRST[i % len(_FIRST)]} {_LAST[(i // len(_FIRST)) % len(_LAST)]}",
                "kind": "npc",
                "role": role,
                "mood": round(rng.uniform(-1.0, 1.0), 2),
                "energy": round(rng.uniform(0.2, 1.0), 2),
                "gold": rng.randint(0, 50),
                "traits": [],
            }
        )
        loc = locs[i % len(locs)]["key"]
        edges.append({"type": "LOCATED_IN", "from": key, "to": loc, "since_tick": 0})
        # a bounded social neighbourhood keeps the ego slice cheap
        if i > 0:
            edges.append(
                {
                    "type": "KNOWS",
                    "from": key,
                    "to": f"agent_{(i - 1) % agents:04d}",
                    "trust": round(rng.uniform(-0.5, 0.8), 2),
                    "affinity": round(rng.uniform(0.0, 1.0), 2),
                    "since_tick": 0,
                }
            )
        if i < cognitive_cutoff:
            tasks.append(
                {
                    "key": f"task_{i:04d}",
                    "title": f"Zadanie {i}",
                    "priority": rng.randint(1, 9),
                    "assignee": key,
                    "due_tick": rng.randint(5, 200),
                    "created_by": "world_init",
                }
            )

    return WorldFixture.model_validate(
        {
            "world": {"key": "world", "tick": 0, "seed": seed, "schema_version": 1},
            "agents": agent_rows,
            "locations": locs,
            "edges": edges,
            "facts": [],
            "tasks": tasks,
            "events": [],
            "items": [],
        }
    )

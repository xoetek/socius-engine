"""Procedural world generation (M6-T3): ``socius gen-world``.

Deterministic from the seed: roles, locations, routes, relationships, items, facts and tasks,
plus a routine state machine label per agent so the scale profile can keep most agents
non-cognitive. The generated world is loadable and its tasks are satisfiable at seed time:
``CONNECTS`` routes keep every location reachable and each task owns an item held by its
assignee (``item_owned`` condition).
"""

from __future__ import annotations

import random
from typing import Any

from ..domain import PRACUJE_W, WorldFixture
from ..domain.day_clock import DAYS_PER_YEAR, TICKS_PER_DAY

__all__ = ["generate_fixture", "ROLES", "LOCATION_KINDS"]

ROLES = ("szynkarz", "najemnik", "gończyni", "kupiec", "strażnik", "rzemieślnik")
LOCATION_KINDS = ("tavern", "market", "road", "room")
_ITEM_KINDS = ("weapon", "tool", "food", "key", "treasure")
# Separate RNG stream for the D56 additions so the pre-existing agent/task draw sequence is
# unchanged byte-for-byte. Names and locations (D73-D3) are derived from indices only and draw
# from neither RNG stream, so the RNG-derived fields stay byte-identical.
_EXTRA_STREAM_SALT = 0xD56
# Third, distinct RNG stream for the D97 lifecycle fields (gender, birth_tick) so neither the
# main stream nor the extra stream's draw order or values change.
_LIFECYCLE_STREAM_SALT = 0xD97
# 200 distinct Polish first names (D73-D3): every roster slot below 200 gets its own first name;
# larger rosters cycle the pool with a deterministic numeric suffix instead of repeating a name.
_FIRST = (
    "Kael",
    "Barris",
    "Marta",
    "Iwan",
    "Zofia",
    "Piotr",
    "Hanka",
    "Jur",
    "Aldona",
    "Mikołaj",
    "Adam",
    "Adrian",
    "Albert",
    "Aleksander",
    "Aleksy",
    "Alfred",
    "Ambroży",
    "Andrzej",
    "Antoni",
    "Arkadiusz",
    "Artur",
    "Bartłomiej",
    "Bartosz",
    "Benedykt",
    "Bernard",
    "Błażej",
    "Bogdan",
    "Bogumił",
    "Bogusław",
    "Bolesław",
    "Borys",
    "Bronisław",
    "Bruno",
    "Cezary",
    "Czesław",
    "Damian",
    "Daniel",
    "Dariusz",
    "Dawid",
    "Dionizy",
    "Dominik",
    "Donat",
    "Edward",
    "Emil",
    "Eryk",
    "Eugeniusz",
    "Fabian",
    "Feliks",
    "Ferdynand",
    "Filip",
    "Franciszek",
    "Fryderyk",
    "Gabriel",
    "Gerard",
    "Ginter",
    "Gracjan",
    "Grzegorz",
    "Gustaw",
    "Henryk",
    "Herbert",
    "Hieronim",
    "Hubert",
    "Ignacy",
    "Igor",
    "Ireneusz",
    "Jacek",
    "Jakub",
    "Jan",
    "Janusz",
    "Jarosław",
    "Jerzy",
    "Joachim",
    "Józef",
    "Julian",
    "Juliusz",
    "Justyn",
    "Kacper",
    "Kajetan",
    "Kalikst",
    "Karol",
    "Kazimierz",
    "Klemens",
    "Konrad",
    "Konstanty",
    "Kornel",
    "Krystian",
    "Krzysztof",
    "Ksawery",
    "Leon",
    "Leonard",
    "Leszek",
    "Lech",
    "Longin",
    "Lucjan",
    "Ludwik",
    "Łukasz",
    "Maciej",
    "Maksymilian",
    "Marcel",
    "Marceli",
    "Marek",
    "Mariusz",
    "Marcin",
    "Mateusz",
    "Maurycy",
    "Michał",
    "Mieczysław",
    "Miłosz",
    "Miron",
    "Mścisław",
    "Norbert",
    "Olaf",
    "Oleg",
    "Olgierd",
    "Oskar",
    "Otto",
    "Patryk",
    "Paweł",
    "Przemysław",
    "Rafał",
    "Rajmund",
    "Radosław",
    "Radomir",
    "Remigiusz",
    "Robert",
    "Roman",
    "Rudolf",
    "Ryszard",
    "Sebastian",
    "Seweryn",
    "Sławomir",
    "Stanisław",
    "Stefan",
    "Sylwester",
    "Szymon",
    "Tadeusz",
    "Teodor",
    "Tymon",
    "Tymoteusz",
    "Tobiasz",
    "Tomasz",
    "Urban",
    "Walenty",
    "Walerian",
    "Wacław",
    "Wiesław",
    "Wiktor",
    "Wincenty",
    "Wit",
    "Władysław",
    "Włodzimierz",
    "Wojciech",
    "Wszebor",
    "Zbigniew",
    "Zdzisław",
    "Zenon",
    "Zygmunt",
    "Żegota",
    "Agata",
    "Agnieszka",
    "Aleksandra",
    "Alicja",
    "Amalia",
    "Anastazja",
    "Aniela",
    "Anna",
    "Antonina",
    "Aneta",
    "Barbara",
    "Beata",
    "Berenika",
    "Bianka",
    "Blanka",
    "Bogna",
    "Bogumiła",
    "Bożena",
    "Bronisława",
    "Cecylia",
    "Celina",
    "Czesława",
    "Dagmara",
    "Danuta",
    "Daria",
    "Dobrosława",
    "Dominika",
    "Dorota",
    "Edyta",
    "Elżbieta",
    "Eliza",
    "Elwira",
    "Emilia",
    "Ewa",
    "Ewelina",
    "Felicja",
    "Franciszka",
    "Gabriela",
    "Genowefa",
    "Gertruda",
    "Grażyna",
    "Halina",
)
_LAST = ("z Karczmy", "z Rynku", "z Traktu", "z Bramy", "z Młyna", "z Kuźni")
# Polish location names per kind (D73-D3). A per-kind pool cycle gets a plain numeric suffix so
# generated names stay unique for any roster size.
_LOCATION_NAMES: dict[str, tuple[str, ...]] = {
    "tavern": (
        "Karczma pod Lipą",
        "Karczma pod Złotym Lwem",
        "Zajazd pod Koroną",
        "Karczma Stara Piwnica",
        "Zajazd Pod Białym Orłem",
        "Karczma U Woźnicy",
        "Karczma pod Dębem",
        "Zajazd pod Trzema Gwiazdami",
        "Karczma Nad Rzeką",
        "Karczma pod Jeleniem",
    ),
    "market": (
        "Rynek Główny",
        "Targ Starego Miasta",
        "Rynek Solny",
        "Targ Rybny",
        "Plac Targowy",
        "Rynek Zbożowy",
        "Targ Kramarski",
        "Rynek pod Zamkiem",
        "Plac Kupiecki",
        "Targ Świętojański",
    ),
    "road": (
        "Trakt Królewski",
        "Gościniec Kupiecki",
        "Trakt Solny",
        "Droga do Młyna",
        "Gościniec Starego Miasta",
        "Trakt na Przedmieście",
        "Droga Bramna",
        "Gościniec Bursztynowy",
        "Trakt Wschodni",
        "Droga pod Górę",
    ),
    "room": (
        "Izba Gościnna",
        "Izba pod Dachem",
        "Komnata za Piecem",
        "Izba Czynszowa",
        "Pokój na Piętrze",
        "Izba Starej Gospody",
        "Komora za Sklepem",
        "Izba na Zapleczu",
        "Pokój pod Strychem",
        "Izba Strażnicza",
    ),
}


def _first_name(index: int) -> str:
    """A unique first name for the roster slot (D73-D3); pool cycles get an index suffix."""
    if index < len(_FIRST):
        return _FIRST[index]
    return f"{_FIRST[index % len(_FIRST)]}-{index // len(_FIRST) + 1}"


def _location_name(index: int) -> str:
    """A Polish location name for ``index`` (D73-D3); a pool cycle gets a numeric suffix."""
    kind = LOCATION_KINDS[index % len(LOCATION_KINDS)]
    pool = _LOCATION_NAMES[kind]
    occurrence = index // len(LOCATION_KINDS)
    base = pool[occurrence % len(pool)]
    cycle = occurrence // len(pool)
    return base if cycle == 0 else f"{base} {cycle + 1}"


def generate_fixture(
    agents: int,
    *,
    seed: int = 42,
    cognitive_ratio: float = 0.05,
    locations: int | None = None,
) -> WorldFixture:
    rng = random.Random(seed)
    extra_rng = random.Random(seed ^ _EXTRA_STREAM_SALT)
    lifecycle_rng = random.Random(seed ^ _LIFECYCLE_STREAM_SALT)
    n_locations = locations or max(2, agents // 10)

    locs: list[dict[str, Any]] = []
    for i in range(n_locations):
        kind = LOCATION_KINDS[i % len(LOCATION_KINDS)]
        locs.append(
            {
                "key": f"loc_{i:04d}",
                "name": _location_name(i),
                "kind": kind,
                "region": "Stare Miasto" if i % 2 == 0 else "Przedmieście",
            }
        )

    agent_rows: list[dict[str, Any]] = []
    agent_locations: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    tasks: list[dict[str, Any]] = []
    facts: list[dict[str, Any]] = []
    items: list[dict[str, Any]] = []
    cognitive_cutoff = max(1, int(agents * cognitive_ratio))

    for i in range(agents):
        key = f"agent_{i:04d}"
        role = ROLES[i % len(ROLES)]
        # D97: settled-village population (adults and elders only, no children); every
        # lifecycle draw comes from the third stream so the other two stay byte-identical.
        gender = lifecycle_rng.choice(("female", "male"))
        years = lifecycle_rng.randint(55, 80) if i % 5 == 4 else lifecycle_rng.randint(18, 54)
        day_in_year = lifecycle_rng.randrange(DAYS_PER_YEAR)
        tick_in_day = lifecycle_rng.randrange(TICKS_PER_DAY)
        age_days = years * DAYS_PER_YEAR + day_in_year
        birth_tick = -(age_days * TICKS_PER_DAY + tick_in_day)
        agent_rows.append(
            {
                "key": key,
                "name": f"{_first_name(i)} {_LAST[i % len(_LAST)]}",
                "kind": "npc",
                "role": role,
                "mood": round(rng.uniform(-1.0, 1.0), 2),
                "energy": round(rng.uniform(0.2, 1.0), 2),
                "gold": rng.randint(0, 50),
                "traits": [],
                "gender": gender,
                "birth_tick": birth_tick,
            }
        )
        agent_loc = locs[i % len(locs)]
        agent_locations.append(agent_loc)
        edges.append({"type": "LOCATED_IN", "from": key, "to": agent_loc["key"], "since_tick": 0})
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

    # D56-T3: connected chain of CONNECTS routes so every location is reachable via find_route.
    for i in range(n_locations - 1):
        edges.append(
            {
                "type": "CONNECTS",
                "from": locs[i]["key"],
                "to": locs[i + 1]["key"],
                "travel_ticks": extra_rng.randint(1, 3),
                "since_tick": 0,
            }
        )

    # D56-T3: one item per generated task, owned by the assignee, and a satisfiable
    # ``item_owned`` condition referencing it (WorldFixture validates every reference).
    for idx, task in enumerate(tasks):
        item_key = f"item_{idx:04d}"
        assignee = task["assignee"]
        items.append(
            {
                "key": item_key,
                "name": f"Przedmiot {idx}",
                "kind": _ITEM_KINDS[extra_rng.randrange(len(_ITEM_KINDS))],
                "value": extra_rng.randint(1, 20),
                "owner": assignee,
            }
        )
        task["condition"] = {"kind": "item_owned", "item": item_key, "agent": assignee}

    # D56-T3: one PRACUJE_W fact per agent pointing at its initial location.
    for i, (agent_row, loc) in enumerate(zip(agent_rows, agent_locations, strict=True)):
        facts.append(
            {
                "key": f"fact_{i:04d}",
                "subject": agent_row["key"],
                "predicate": PRACUJE_W,
                "object": loc["key"],
                "known_by": [agent_row["key"]],
                "statement": f"{agent_row['name']} pracuje w {loc['name']}",
                "confidence": round(extra_rng.uniform(0.85, 1.0), 2),
            }
        )

    return WorldFixture.model_validate(
        {
            "world": {"key": "world", "tick": 0, "seed": seed, "schema_version": 1},
            "agents": agent_rows,
            "locations": locs,
            "edges": edges,
            "facts": facts,
            "tasks": tasks,
            "events": [],
            "items": items,
        }
    )

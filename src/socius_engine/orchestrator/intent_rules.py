"""Default per-world intent synonym table fallback (D52 A3).

The fixture's ``intent_synonyms`` table is the per-world source of truth. Call sites that do not
receive an explicit table (existing ``TurnRunner`` / ``SemanticValidator`` usage and the CLI)
fall back to the tracked demo fixture via :func:`default_intent_rules`; a missing or invalid
fixture is a clean empty table, never a guessed rule.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from ..domain import IntentRule
from ..domain.ontology import WorldFixture

__all__ = ["default_intent_rules"]

_DEMO_FIXTURE_PATH = Path(__file__).resolve().parents[3] / "world" / "demo_v1.json"


@lru_cache(maxsize=1)
def default_intent_rules() -> tuple[IntentRule, ...]:
    """Return the demo fixture's validated synonym table, or ``()`` on any failure."""
    try:
        fixture = WorldFixture.model_validate(
            json.loads(_DEMO_FIXTURE_PATH.read_text(encoding="utf-8"))
        )
        return tuple(fixture.intent_synonyms)
    except Exception:
        return ()

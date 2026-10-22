"""Deterministic orchestrator core (B).

M3: ``TickEngine``, ``EventQueue``, activation, validators, gatekeeper, executor.
ContextBuilder / MemorySynthesizer / ConsistencyChecker land in M5/M8.
"""

from __future__ import annotations

from .activation import ActivationScheduler
from .conflict_suite import SCENARIOS as CONFLICT_SCENARIOS
from .event_queue import EventQueue
from .executor import ActionExecutor
from .gatekeeper import TransactionGatekeeper, strip_handle, to_validated_actions
from .tick_engine import TickEngine
from .validators import GrammarValidator, SemanticValidator

__all__ = [
    "CONFLICT_SCENARIOS",
    "ActionExecutor",
    "ActivationScheduler",
    "EventQueue",
    "GrammarValidator",
    "SemanticValidator",
    "TickEngine",
    "TransactionGatekeeper",
    "strip_handle",
    "to_validated_actions",
]

"""Deterministic orchestrator core (B).

M3: ``TickEngine``, ``EventQueue``, activation, validators, gatekeeper, executor.
ContextBuilder / MemorySynthesizer / ConsistencyChecker land in M5/M8.
"""

from __future__ import annotations

from .activation import ActivationScheduler, AgentSignals
from .batching import BatchCoordinator, BatchItem, BatchOutcome, BatchRequest
from .conflict_suite import SCENARIOS as CONFLICT_SCENARIOS
from .consistency import RULES as CONSISTENCY_RULES
from .consistency import CheckReport, ConsistencyChecker
from .context_builder import S1_BUDGET, S2_BUDGET, BuiltContext, ContextBuilder
from .event_queue import EventQueue
from .executor import ActionExecutor
from .gatekeeper import TransactionGatekeeper, strip_handle, to_validated_actions
from .synthesizer import MemorySynthesizer, validate_system2_proposal
from .tick_engine import TickEngine
from .turn import TurnRunner
from .validators import GrammarValidator, SemanticValidator

__all__ = [
    "CONFLICT_SCENARIOS",
    "ActionExecutor",
    "ActivationScheduler",
    "AgentSignals",
    "BatchCoordinator",
    "BatchItem",
    "BatchOutcome",
    "BatchRequest",
    "EventQueue",
    "GrammarValidator",
    "SemanticValidator",
    "ConsistencyChecker",
    "CheckReport",
    "CONSISTENCY_RULES",
    "ContextBuilder",
    "BuiltContext",
    "S1_BUDGET",
    "S2_BUDGET",
    "TurnRunner",
    "MemorySynthesizer",
    "validate_system2_proposal",
    "TickEngine",
    "TransactionGatekeeper",
    "strip_handle",
    "to_validated_actions",
]

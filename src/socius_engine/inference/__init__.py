"""Inference port: provider-agnostic HTTP client, capability probe, grammar, mock backend."""

from __future__ import annotations

from .capabilities import CapabilityError, InferenceCapabilities
from .client import InferenceClient
from .grammar import grammar_hash, load_grammar
from .mock import MockInference

__all__ = [
    "InferenceClient",
    "InferenceCapabilities",
    "CapabilityError",
    "MockInference",
    "load_grammar",
    "grammar_hash",
]

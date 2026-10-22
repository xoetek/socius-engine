"""Inference port: provider-agnostic HTTP client, capability probe, grammar, mock backend."""

from __future__ import annotations

from .capabilities import CapabilityError, InferenceCapabilities, InferenceOutcome
from .client import InferenceClient, is_loopback
from .errors import InferenceClientError, RetryableError
from .grammar import grammar_hash, load_grammar
from .mock import MockInference

__all__ = [
    "InferenceClient",
    "InferenceCapabilities",
    "InferenceOutcome",
    "CapabilityError",
    "InferenceClientError",
    "RetryableError",
    "MockInference",
    "is_loopback",
    "load_grammar",
    "grammar_hash",
]

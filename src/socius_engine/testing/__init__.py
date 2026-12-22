"""Testing kit for external adapter authors (D54-R6, P3 slice).

Exports the adapter conformance runner, a minimal conforming adapter skeleton, and a
quickstart snippet demonstrating the D54 recorded-ingress and typed-failure semantics.
"""

from __future__ import annotations

from .conformance import (
    AdapterConformanceError,
    ConformanceFailure,
    ConformanceReport,
    run_adapter_conformance,
)
from .quickstart import QUICKSTART_SNIPPET
from .skeleton import AdapterSkeleton

__all__ = [
    "AdapterConformanceError",
    "AdapterSkeleton",
    "ConformanceFailure",
    "ConformanceReport",
    "QUICKSTART_SNIPPET",
    "run_adapter_conformance",
]

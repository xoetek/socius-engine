"""Narrative summary rendering for engine-initiated tick events."""

from __future__ import annotations

from ..domain.prompts_pl import EVENT_SUMMARY_TEMPLATES

__all__ = ["arrival_summary"]


def arrival_summary(to_label: str, route_text: str) -> str:
    """Render the arrival event summary from the shared Polish template table (D93: no person name)."""
    return EVENT_SUMMARY_TEMPLATES["arrival"] % {
        "to_label": to_label,
        "route_text": route_text,
    }

"""Shared, strictly typed helpers for tests.

Kept deliberately small and dependency-free so ``tests/conftest.py`` and unit tests can both
import it without pulling in application state. Type-checked with ``mypy --strict`` by
``make typecheck`` (D63-D5).
"""

from __future__ import annotations

import re
import tokenize
from collections.abc import Iterator
from pathlib import Path

# Repository root: ``<repo>/tests/helpers.py`` -> two parents up.
REPO_ROOT = Path(__file__).resolve().parents[1]

# A single ticket code: an upper-case prefix with digits (``D62``, ``X2``, ``E3``, ``D48-T2``)
# or a rider suffix (``R-a``, ``R-b``). Segments are joined by ``-`` and continuation codes
# such as ``E3`` or ``D3`` are handled by splitting the comment into tokens first.
_TICKET_TOKEN = re.compile(r"^[A-Z][A-Z0-9]*(?:-[A-Za-z0-9]+)*$")
_TOKEN_SPLIT = re.compile(r"[\s/,;:()\[\].]+")


def read_repo_text(rel: str) -> str:
    """Read a UTF-8 text file at *rel* relative to the repository root."""
    return (REPO_ROOT / rel).read_text(encoding="utf-8")


def iter_python_comments(path: Path) -> Iterator[tuple[int, str]]:
    """Yield ``(line_number, comment_text)`` for every ``#`` comment token in *path*.

    Uses :mod:`tokenize`, so ``#`` inside string literals is not mistaken for a comment.
    """
    with path.open("rb") as handle:
        for token in tokenize.tokenize(handle.readline):
            if token.type == tokenize.COMMENT:
                yield token.start[0], token.string.strip()


def is_ticket_only_comment(text: str) -> bool:
    """Return ``True`` when *text* is a comment consisting only of ticket codes.

    Accepts text with or without the leading ``#``. Ticket codes look like ``D48-T2/E3``,
    ``X2-T5``, ``D70 R-a``, ``M7-T2`` or ``D51 I5``: upper-case alphanumeric tokens, possibly
    hyphenated, separated by whitespace or slash/comma/punctuation. A comment that carries any
    prose reason next to the ticket (for example ``# D55 session rewind``) returns ``False``.
    """
    body = text.strip().lstrip("#").strip()
    if not body or not any(ch.isdigit() for ch in body):
        return False
    tokens = [token for token in _TOKEN_SPLIT.split(body) if token]
    return bool(tokens) and all(_TICKET_TOKEN.match(token) for token in tokens)

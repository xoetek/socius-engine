"""GBNF grammar loading and hash-checking (A §1.7, B §1.4 warm-up)."""

from __future__ import annotations

import hashlib
from pathlib import Path

__all__ = ["load_grammar", "grammar_hash"]


def load_grammar(path: Path | str) -> str:
    return Path(path).read_text(encoding="utf-8")


def grammar_hash(path: Path | str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

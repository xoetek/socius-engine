"""Locate stored arm traces for the read-only D25 recomputation (never a provider call).

The raw A/B traces are gitignored by policy, so they live in ``traces/`` (a live run directory) or
in the retained worktrees that produced them. Both D25 entry points — the derived table
(``benchmarks/harness/measurement_v2.py``) and the blind review sheet (``benchmarks/harness/review_sample.py``) — resolve
traces through this one function, so "which trace did the table read" has exactly one answer.

Resolution order (first hit wins):

1. every ``--root`` given on the command line, in order;
2. every path in ``$D25_TRACE_ROOTS`` (``os.pathsep``-separated);
3. ``benchmarks/results/external``, ``traces`` and ``.worktrees`` in the current directory.

A ``.worktrees`` root is expanded to ``.worktrees/*/benchmarks/results/external`` because that is
where a retained gate keeps its arm directories. The resolved path is never written into an
artefact: the derived table records the trace's SHA-256 instead, so two trees with the same traces
produce byte-identical output.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
from collections.abc import Iterable, Iterator
from pathlib import Path

__all__ = [
    "DEFAULT_ARM_DIRS",
    "TRACE_NAME",
    "default_roots",
    "find_trace",
    "search_dirs",
    "sha256_file",
]

# arm label -> output directory name used by every A/B gate so far.
DEFAULT_ARM_DIRS: dict[str, str] = {
    "B_d16": "ab-armB-d16",
    "B_d20": "ab-armB-d20",
    "B_d20_s2": "ab-armB-s2-d20",
    "B_d21_base": "ab-armB-d21-base",
    "B_d21": "ab-armB-d21",
}

TRACE_NAME = "trace.jsonl"


def _worktree_root() -> Path | None:
    """The main checkout's ``.worktrees`` directory, or ``None`` outside a git repository.

    A gate runs *inside* ``.worktrees/<gate>``, where the sibling worktrees that retain the raw
    traces are not reachable as ``.worktrees`` — the common git dir is what points back at the main
    checkout. Read-only and non-fatal: without git the explicit/default roots still apply.
    """
    try:
        completed = subprocess.run(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None
    common = completed.stdout.strip()
    if not common:
        return None
    # ``--git-common-dir`` is the checkout's ``.git`` directory even from a linked worktree.
    return Path(common).parent / ".worktrees"


def default_roots() -> list[Path]:
    """The roots to search, ``$D25_TRACE_ROOTS`` first so a gate can pin them explicitly."""
    roots = [
        Path(value) for value in os.environ.get("D25_TRACE_ROOTS", "").split(os.pathsep) if value
    ]
    roots.extend([Path("benchmarks/results/external"), Path("traces"), Path(".worktrees")])
    sibling = _worktree_root()
    if sibling is not None and sibling not in roots:
        roots.append(sibling)
    return roots


def search_dirs(roots: Iterable[Path]) -> Iterator[Path]:
    """Expand each root into the directories that may contain an arm directory."""
    for root in roots:
        yield root
        if root.name == ".worktrees" and root.is_dir():
            yield from sorted(root.glob("*/benchmarks/results/external"))


def find_trace(arm_dir: str, roots: Iterable[Path]) -> Path | None:
    """The first ``<root>/<arm_dir>/trace.jsonl`` that exists, or ``None``."""
    for candidate in search_dirs(roots):
        path = candidate / arm_dir / TRACE_NAME
        if path.is_file():
            return path
    return None


def sha256_file(path: Path) -> str:
    """Content hash of a trace, recorded in place of its path (path-free, tree-independent)."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()

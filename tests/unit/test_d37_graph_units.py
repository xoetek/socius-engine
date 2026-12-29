"""D37 graph/domain unit gaps: query parity, invariants consumer, migration immutability.

No Neo4j required.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from socius_engine.domain import CHECK_BY_INVARIANT, CHECKS, INVARIANTS
from socius_engine.graph.migrations import (
    ImmutableMigrationError,
    MigrationError,
    MigrationRunner,
)
from socius_engine.graph.queries import READ_QUERIES, WRITE_QUERIES, write_query

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SRC_ROOT = _REPO_ROOT / "src" / "socius_engine"
_SRC = _SRC_ROOT / "graph"
_REPOSITORY = _SRC / "repository.py"
_WRITER = _SRC / "writer.py"
_CHECKS_DIR = _SRC / "cypher" / "checks"

_CYPHER_KEYWORD_RE = re.compile(r"\b(?:MATCH|MERGE|CREATE|SET|WHERE|RETURN|UNWIND|DELETE|DETACH)\b")

# Anchored inline-Cypher query detector: a string literal that starts with a Cypher
# query keyword and contains a node/relationship pattern. Docstrings and admin DDL
# fragments (CREATE CONSTRAINT/INDEX/USER) are excluded separately.
_INLINE_CYPHER_QUERY_RE = re.compile(
    r"^\s*(?:MATCH|MERGE|CREATE|SET|WHERE|RETURN|UNWIND|DELETE|DETACH)\b\s+[\s\S]*\("
)
_ADMIN_DDL_RE = re.compile(r"^\s*CREATE\s+(?:CONSTRAINT|INDEX|USER)\b")

# D61-T4 (TD-044): verified inline-Cypher literal allowances for the whole src tree.
# Every entry is (maximum literal count, one-line reason); any other file must have zero.
_INLINE_CYPHER_ALLOWLIST: dict[str, tuple[int, str]] = {
    "graph/migrations.py": (2, "bootstrap migration metadata read/write, no template registry yet"),
    "graph/maintenance.py": (2, "admin maintenance reset/count queries"),
    "graph/seed.py": (18, "bulk world-seeding UNWIND/MERGE statements"),
    "orchestrator/conflict_suite.py": (
        5,
        "concurrency-suite setup/assertion admin queries",
    ),
}


def _parse(path: Path) -> tuple[str, ast.Module]:
    source = path.read_text(encoding="utf-8")
    return source, ast.parse(source, filename=str(path))


def _literal_query_calls(tree: ast.Module, func_name: str) -> list[str]:
    names: list[str] = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == func_name
            and node.args
            and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)
        ):
            names.append(node.args[0].value)
    return names


@pytest.mark.parametrize("path", [_REPOSITORY, _WRITER], ids=["repository", "writer"])
def test_no_inline_cypher_string_literals(path: Path):
    _, tree = _parse(path)
    offenders = [
        (node.lineno, node.value)
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and _CYPHER_KEYWORD_RE.search(node.value)
    ]
    assert offenders == []


def _docstring_node_ids(tree: ast.Module) -> set[int]:
    ids: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = node.body
            if (
                body
                and isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant)
                and isinstance(body[0].value.value, str)
            ):
                ids.add(id(body[0].value))
    return ids


def _inline_cypher_literals(tree: ast.Module) -> list[tuple[int, str]]:
    """Return ``(lineno, text)`` for each inline Cypher query literal in ``tree``.

    Plain string constants (including implicitly concatenated ones) and JoinedStr
    skeletons are inspected; docstrings and admin DDL fragments are ignored.
    """
    docstrings = _docstring_node_ids(tree)
    joined_fragments: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            for value in node.values:
                if isinstance(value, ast.Constant) and isinstance(value.value, str):
                    joined_fragments.add(id(value))
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        text: str | None = None
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if id(node) in docstrings or id(node) in joined_fragments:
                continue
            text = node.value
        elif isinstance(node, ast.JoinedStr):
            text = "".join(
                value.value
                if isinstance(value, ast.Constant) and isinstance(value.value, str)
                else "<>"
                for value in node.values
            )
        if text is None or _ADMIN_DDL_RE.search(text):
            continue
        if _INLINE_CYPHER_QUERY_RE.search(text):
            found.append((node.lineno, text))
    return found


def _inline_cypher_offenders(root: Path) -> dict[str, int]:
    """Count inline Cypher query literals per ``*.py`` file under ``root``."""
    offenders: dict[str, int] = {}
    for path in sorted(root.rglob("*.py")):
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
        count = len(_inline_cypher_literals(tree))
        if count:
            offenders[path.relative_to(root).as_posix()] = count
    return offenders


def _allowlist_violations(
    offenders: dict[str, int],
    allowlist: dict[str, tuple[int, str]] | None = None,
) -> list[str]:
    """Return human-readable violations for files outside or above the allow-list."""
    allowed = _INLINE_CYPHER_ALLOWLIST if allowlist is None else allowlist
    violations: list[str] = []
    for rel_path, count in sorted(offenders.items()):
        if rel_path not in allowed:
            violations.append(f"unexpected inline Cypher in {rel_path}: {count} literal(s)")
            continue
        allowance = allowed[rel_path][0]
        if count > allowance:
            violations.append(
                f"{rel_path}: {count} inline Cypher literal(s) exceeds allow-list allowance "
                f"{allowance}"
            )
    return violations


def test_inline_cypher_literals_match_repo_allowlist():
    offenders = _inline_cypher_offenders(_SRC_ROOT)
    assert _allowlist_violations(offenders) == []
    assert offenders == {
        path: allowance for path, (allowance, _reason) in _INLINE_CYPHER_ALLOWLIST.items()
    }


def _write_inline_cypher_file(root: Path, rel_path: str, count: int) -> None:
    path = root / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f'QUERY_{index} = "MATCH (n:Entity) RETURN n.key AS key"' for index in range(count)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_inline_cypher_allowlist_rejects_new_offender_file(tmp_path: Path):
    _write_inline_cypher_file(tmp_path, "graph/new_module.py", 1)
    offenders = _inline_cypher_offenders(tmp_path)
    assert offenders == {"graph/new_module.py": 1}
    violations = _allowlist_violations(offenders)
    assert violations == ["unexpected inline Cypher in graph/new_module.py: 1 literal(s)"]


def test_inline_cypher_allowlist_rejects_count_above_allowance(tmp_path: Path):
    _write_inline_cypher_file(tmp_path, "graph/maintenance.py", 3)
    offenders = _inline_cypher_offenders(tmp_path)
    assert offenders == {"graph/maintenance.py": 3}
    violations = _allowlist_violations(offenders)
    assert violations == [
        "graph/maintenance.py: 3 inline Cypher literal(s) exceeds allow-list allowance 2"
    ]


def test_repository_query_names_exist_in_read_registry():
    _, tree = _parse(_REPOSITORY)
    names = _literal_query_calls(tree, "read_query")
    assert {"world_state", "graph_version", "agent_keys"} <= set(names)
    assert set(names) <= set(READ_QUERIES)


def test_writer_query_names_exist_in_write_registry():
    source, tree = _parse(_WRITER)
    names = _literal_query_calls(tree, "write_query")
    assert {
        "L5_seal_tick",
        "G1_replay_check",
        "G2_read_graph_version",
        "G5_bump_graph_version",
    } <= set(names)
    assert set(names) <= set(WRITE_QUERIES)
    # The graph-version guard is a Python-selected pair of static templates, not interpolation.
    assert {"G3_graph_version_eq", "G4_graph_version_ge"} <= set(WRITE_QUERIES)
    assert "G3_graph_version_eq" in source and "G4_graph_version_ge" in source


def test_writer_has_no_fstring_cypher_guard():
    source, tree = _parse(_WRITER)
    assert 'f"MATCH' not in source
    assert "f'MATCH" not in source
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            for value in node.values:
                if isinstance(value, ast.Constant) and isinstance(value.value, str):
                    assert not _CYPHER_KEYWORD_RE.search(value.value)


def test_graph_version_guard_templates_keep_eq_and_ge_semantics():
    eq = write_query("G3_graph_version_eq")
    ge = write_query("G4_graph_version_ge")
    assert "WHERE w.graph_version = $gv" in eq
    assert "WHERE w.graph_version >= $gv" in ge
    assert ">=" not in eq


def test_invariants_checks_and_referenced_files():
    assert tuple(f"C{i}" for i in range(1, 20)) == CHECKS
    check_files = sorted(path.name for path in _CHECKS_DIR.glob("*.cypher"))
    assert len(check_files) == 19

    def _check_dir_prefix(check: str) -> str:
        assert re.fullmatch(r"C[1-9]\d*", check), check
        return f"C{int(check[1:]):02d}_"

    referenced = {inv.check for inv in INVARIANTS if inv.check is not None}
    referenced |= set(CHECK_BY_INVARIANT.values())
    for check in referenced:
        assert check in CHECKS
        assert not check.startswith("test_")
        prefix = _check_dir_prefix(check)
        assert any(name.startswith(prefix) for name in check_files), check

    for inv in INVARIANTS:
        if inv.check is not None:
            assert not inv.check.startswith("test_")
        text = f"{inv.code} {inv.description} {inv.enforcement}"
        assert "test_no_dynamic_cypher" not in text
        assert "test_fact_supersession" not in text


def test_invariant_check_mapping_excludes_unit_only_and_matches_checks():
    expected = {
        "INV-01": "C1",
        "INV-02": "C2",
        "INV-03": "C3",
        "INV-04": "C4",
        "INV-05": "C5",
        "INV-06": "C6",
        "INV-09": "C11",
        "INV-10": "C8",
        "INV-11": "C9",
        "INV-12": "C10",
        "INV-13": "C12",
        "INV-14": "C13",
        "INV-15": "C14",
        "INV-16": "C15",
        "INV-17": "C16",
        "INV-18": "C17",
        "INV-19": "C18",
        # D99: partnership relation symmetry/exclusivity/since-tick (INV-20).
        "INV-20": "C19",
    }
    assert expected == CHECK_BY_INVARIANT
    assert "INV-07" not in CHECK_BY_INVARIANT
    assert "INV-08" not in CHECK_BY_INVARIANT
    by_code = {inv.code: inv for inv in INVARIANTS}
    assert by_code["INV-07"].check is None
    assert by_code["INV-08"].check is None


class _MismatchedMigrationRunner(MigrationRunner):
    async def _applied(self) -> dict[str, str]:
        return {"V001_constraints": "0" * 64}


async def test_immutable_migration_error_on_changed_checksum():
    runner = _MismatchedMigrationRunner(object())  # type: ignore[arg-type]
    with pytest.raises(
        ImmutableMigrationError,
        match="checksum changed for applied migration V001_constraints",
    ) as excinfo:
        await runner.apply()
    assert isinstance(excinfo.value, MigrationError)
    assert issubclass(ImmutableMigrationError, MigrationError)

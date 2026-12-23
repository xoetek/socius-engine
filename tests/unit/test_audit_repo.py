"""D61-T3 (TD-010b): content-hash DOCX freshness check in ``tools/audit_repo.py``.

The tool is loaded directly from ``tools/audit_repo.py`` so the test pins the standalone script.
Freshness must depend on the source digest recorded in ``docs/thesis/DOCX_NOTES.md`` rather than
on file mtimes, and every failure mode stays a WARN (never a FAIL).
"""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOL_PATH = ROOT / "tools" / "audit_repo.py"
GATE_STATUS_PATH = ROOT / "tools" / "gate_status.py"
DOCX_REL = Path("docs/thesis/praca inzynierska Marcin Nisio.docx")
NOTES_REL = Path("docs/thesis/DOCX_NOTES.md")


def _load_tool() -> Any:
    spec = importlib.util.spec_from_file_location("audit_repo_tool", TOOL_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


audit_repo = _load_tool()


def _make_tree(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, record: bool = True) -> None:
    (tmp_path / "tools").mkdir(parents=True)
    (tmp_path / "tools" / "pages_to_docx.py").write_text("print('docx')\n", encoding="utf-8")
    thesis = tmp_path / "docs" / "thesis"
    thesis.mkdir(parents=True)
    (thesis / "ch1.md").write_text("# Chapter 1\n", encoding="utf-8")
    (thesis / "ch2.md").write_text("# Chapter 2\n", encoding="utf-8")
    (tmp_path / DOCX_REL).write_bytes(b"fake docx")
    if record:
        digest = audit_repo.docx_source_digest(str(tmp_path))
        (tmp_path / NOTES_REL).write_text(
            f"# Notes\n\nDOCX_SOURCE_SHA256: {digest}\n", encoding="utf-8"
        )
    else:
        (tmp_path / NOTES_REL).write_text("# Notes\n\nno marker here\n", encoding="utf-8")
    monkeypatch.setattr(audit_repo, "ROOT", str(tmp_path))


def _thesis_warnings() -> list[tuple[str, str, str, str]]:
    report = audit_repo.Report()
    audit_repo.check_docx_freshness(report)
    return [item for item in report.items if item[0] == audit_repo.WARN]


def test_docx_freshness_ignores_mtime(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _make_tree(tmp_path, monkeypatch)
    newer = (tmp_path / DOCX_REL).stat().st_mtime + 100
    os.utime(tmp_path / "tools" / "pages_to_docx.py", (newer, newer))
    assert _thesis_warnings() == []


def test_docx_freshness_warns_on_changed_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _make_tree(tmp_path, monkeypatch)
    (tmp_path / "docs" / "thesis" / "ch1.md").write_text("# Chapter 1 changed\n", encoding="utf-8")
    warnings = _thesis_warnings()
    assert len(warnings) == 1
    level, code, message, path = warnings[0]
    assert level == audit_repo.WARN
    assert code == "thesis"
    assert "stale" in message
    assert path == DOCX_REL.as_posix()


def test_docx_freshness_warns_on_missing_digest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _make_tree(tmp_path, monkeypatch, record=False)
    warnings = _thesis_warnings()
    assert len(warnings) == 1
    level, code, message, path = warnings[0]
    assert level == audit_repo.WARN
    assert code == "thesis"
    assert "digest is missing" in message
    assert path == NOTES_REL.as_posix()


def test_docx_freshness_warns_on_missing_docx(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _make_tree(tmp_path, monkeypatch)
    (tmp_path / DOCX_REL).unlink()
    warnings = _thesis_warnings()
    assert len(warnings) == 1
    level, code, message, path = warnings[0]
    assert level == audit_repo.WARN
    assert code == "thesis"
    assert "missing" in message
    assert path == DOCX_REL.as_posix()


# --------------------------------------------------------------------------- D68 .PHONY check


def _write_makefile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, content: str) -> None:
    (tmp_path / "Makefile").write_text(content, encoding="utf-8")
    monkeypatch.setattr(audit_repo, "ROOT", str(tmp_path))


def test_makefile_phony_fails_when_target_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_makefile(
        tmp_path,
        monkeypatch,
        ".PHONY: up \\\n\tlogs\n\n"
        "# comment: not-a-target\n"
        "UV := uv\n"
        "URL = https://example.invalid/x\n"
        "up: ; @true\n"
        "logs: ; @true\n"
        "rogue: ; @true\n"
        "\t@echo 'recipe: not-a-target'\n",
    )
    report = audit_repo.Report()
    audit_repo.check_makefile_phony(report)
    fails = [item for item in report.items if item[0] == audit_repo.FAIL]
    assert len(fails) == 1
    level, code, message, path = fails[0]
    assert level == audit_repo.FAIL
    assert code == "phony"
    assert "rogue" in message
    assert "up" not in message.replace("rogue", "")
    assert path == "Makefile"


def test_makefile_phony_passes_on_complete_makefile(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_makefile(
        tmp_path,
        monkeypatch,
        ".PHONY: up logs \\\n\tgo extra\n\n"
        "UV := uv\n"
        "up: ; @true\n"
        "logs: ; @true\n"
        "go:\n\t@true\n"
        "extra: ; @true\n",
    )
    report = audit_repo.Report()
    audit_repo.check_makefile_phony(report)
    assert [item for item in report.items if item[0] == audit_repo.FAIL] == []
    infos = [item for item in report.items if item[0] == audit_repo.INFO and item[1] == "phony"]
    assert len(infos) == 1
    assert "4" in infos[0][2]


def test_repo_makefile_phony_is_complete() -> None:
    report = audit_repo.Report()
    audit_repo.check_makefile_phony(report)
    assert [item for item in report.items if item[0] == audit_repo.FAIL] == []


# --------------------------------------------------------------------------- D67 TD-027 dead refs


def _write_docs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, files: dict[str, str]) -> None:
    for rel, content in files.items():
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    monkeypatch.setattr(audit_repo, "ROOT", str(tmp_path))


def _dead_ref_fails() -> list[tuple[str, str, str, str]]:
    report = audit_repo.Report()
    audit_repo.check_dead_references(report)
    return [item for item in report.items if item[0] == audit_repo.FAIL]


def test_dead_reference_fails_on_missing_token(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_docs(tmp_path, monkeypatch, {"README.md": "See `tools/does_not_exist.py`.\n"})
    fails = _dead_ref_fails()
    assert len(fails) == 1
    level, code, message, path = fails[0]
    assert level == audit_repo.FAIL
    assert code == "dead-ref"
    assert "tools/does_not_exist.py" in message
    assert path == "README.md"


def test_dead_reference_ignores_existing_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_docs(
        tmp_path,
        monkeypatch,
        {
            "README.md": "See `tools/exists.py`.\n",
            "tools/exists.py": "print('here')\n",
        },
    )
    assert _dead_ref_fails() == []


def test_dead_reference_skips_placeholders_prose_history_and_allowlist(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_docs(
        tmp_path,
        monkeypatch,
        {
            "README.md": (
                "Wildcards: `tools/<name>.py`, `docs/**`, `tests/foo/*.py`.\n"
                "Prose path: `docs/register-only`.\n"
                "Historical: `tools/docker_tcp_relay.py`, "
                "`src/socius_engine/graph/cypher/read/neighbours_s2.cypher`.\n"
                "Generated: `scenarios/generated/scale-42.json`, "
                "`benchmarks/results/external/ab-armB-d37/summary.json`.\n"
            ),
            "docs/engineering/archive/OLD.md": "Deleted `tools/gone_from_history.py`.\n",
            "docs/engineering/architecture/DESIGN.md": "Planned `tests/e2e/test_api.py`.\n",
        },
    )
    assert _dead_ref_fails() == []
    report = audit_repo.Report()
    audit_repo.check_dead_references(report)
    infos = [item for item in report.items if item[0] == audit_repo.INFO and item[1] == "dead-ref"]
    assert len(infos) == 1
    assert "allowlisted/historical" in infos[0][2]


def test_dead_reference_skips_evidence_registers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_docs(
        tmp_path,
        monkeypatch,
        {
            "docs/engineering/AUDIT_REPORT.md": (
                "Quoted output: `tests/unit/test_synthetic_only.py` and "
                "`src/socius_engine/abbrev/...py` tokens.\n"
            ),
            "docs/engineering/AUDIT_ANSWERS.md": (
                "Quoted command: `python tools/synthetic_probe.py` and "
                "`automation/workflow/abbrev-d80.sh`.\n"
            ),
        },
    )
    assert _dead_ref_fails() == []
    report = audit_repo.Report()
    audit_repo.check_dead_references(report)
    infos = [item for item in report.items if item[0] == audit_repo.INFO and item[1] == "dead-ref"]
    assert len(infos) == 1
    # Skipped registers are not scanned, so they do not count towards the checked docs.
    assert infos[0][2] == "0 path-like tokens checked in 0 docs; 0 allowlisted/historical"


def test_dead_reference_still_fails_in_normal_docs_with_registers_present(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_docs(
        tmp_path,
        monkeypatch,
        {
            "docs/engineering/AUDIT_REPORT.md": "Synthetic `tests/unit/test_only_quoted.py`.\n",
            "docs/engineering/AUDIT_ANSWERS.md": "Synthetic `tools/quoted_only.py`.\n",
            "docs/engineering/WORKFLOW.md": "See `tools/does_not_exist.py`.\n",
            "README.md": "See `tests/unit/test_missing.py`.\n",
        },
    )
    fails = _dead_ref_fails()
    assert len(fails) == 2
    by_path = {item[3]: item[2] for item in fails}
    assert set(by_path) == {"docs/engineering/WORKFLOW.md", "README.md"}
    assert "tools/does_not_exist.py" in by_path["docs/engineering/WORKFLOW.md"]
    assert "tests/unit/test_missing.py" in by_path["README.md"]


def test_dead_reference_fails_in_similarly_prefixed_non_register_doc(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_docs(
        tmp_path,
        monkeypatch,
        {
            "docs/engineering/AUDIT_REPORT_EXTRA.md": "See `tools/does_not_exist.py`.\n",
            "docs/engineering/AUDIT_ANSWERS_EXTRA.md": "See `tests/unit/test_missing.py`.\n",
        },
    )
    fails = _dead_ref_fails()
    assert len(fails) == 2
    by_path = {item[3]: item[2] for item in fails}
    assert set(by_path) == {
        "docs/engineering/AUDIT_REPORT_EXTRA.md",
        "docs/engineering/AUDIT_ANSWERS_EXTRA.md",
    }
    assert all(item[1] == "dead-ref" for item in fails)


def test_dead_reference_skip_files_are_exact_paths() -> None:
    assert audit_repo.DEAD_REF_SKIP_FILES == (
        "docs/engineering/AUDIT_REPORT.md",
        "docs/engineering/AUDIT_ANSWERS.md",
    )
    assert audit_repo.DEAD_REF_SKIP_PREFIXES == (
        "docs/engineering/archive/",
        "docs/engineering/architecture/",
    )


def test_check_links_runs_dead_reference_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_docs(
        tmp_path,
        monkeypatch,
        {"README.md": ("A [broken](missing.md) link and `tools/does_not_exist.py`.\n")},
    )
    report = audit_repo.Report()
    audit_repo.check_links(report)
    fails = [item for item in report.items if item[0] == audit_repo.FAIL]
    codes = {item[1] for item in fails}
    assert "link" in codes
    assert "dead-ref" in codes
    dead = [item for item in fails if item[1] == "dead-ref"]
    assert len(dead) == 1
    assert "tools/does_not_exist.py" in dead[0][2]


def test_check_links_ignores_quoted_inline_code_link(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_docs(
        tmp_path,
        monkeypatch,
        {"README.md": ("Quoted links are text: `[x](missing.md)` and ``[y](also_missing.md)``.\n")},
    )
    report = audit_repo.Report()
    audit_repo.check_links(report)
    assert [item for item in report.items if item[0] == audit_repo.FAIL] == []


def test_check_links_ignores_fenced_block_link(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_docs(
        tmp_path,
        monkeypatch,
        {
            "README.md": (
                "Example:\n\n"
                "```markdown\n"
                "[broken](missing.md)\n"
                "```\n\n"
                "~~~text\n"
                "[also broken](missing2.md)\n"
                "~~~\n"
            )
        },
    )
    report = audit_repo.Report()
    audit_repo.check_links(report)
    assert [item for item in report.items if item[0] == audit_repo.FAIL] == []


def test_check_links_bare_broken_relative_link_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_docs(tmp_path, monkeypatch, {"README.md": "A [broken](missing.md) link.\n"})
    report = audit_repo.Report()
    audit_repo.check_links(report)
    fails = [item for item in report.items if item[0] == audit_repo.FAIL]
    assert len(fails) == 1
    level, code, message, path = fails[0]
    assert level == audit_repo.FAIL
    assert code == "link"
    assert "missing.md" in message
    assert path == "README.md"


def test_repo_check_links_has_no_dead_reference_fail() -> None:
    report = audit_repo.Report()
    audit_repo.check_links(report)
    fails = [item for item in report.items if item[0] == audit_repo.FAIL and item[1] == "dead-ref"]
    assert fails == []


# --------------------------------------------------------------------------- D67 gate-status


def _load_gate_status() -> Any:
    spec = importlib.util.spec_from_file_location("gate_status_tool", GATE_STATUS_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


gate_status = _load_gate_status()


INDEX_FIXTURE = """# TASKS\n\nSome prose.\n\n| Gate | Verdict round | Outcome | Where |\n|---|---|---|---|\n| M4 inference client | Round 10 | accepted | archive |\n| D9 sample gate | Round 20 | accepted; merged `abc1234` \\| notes | archive |\n| short | row |\n| D67 docs diet | — | active | this file |\n| D69 anti-regrowth | — | **HELD — owner decision needed** (needs PyPI access; see the hold note) | — |\n| D75 budget | Round 140 | accepted; merged `b538825` — active max 20 → 8 (closed) | archive |\n\nTrailing prose.\n"""


def test_parse_gate_index_and_derive_rows_exclude_active_and_held() -> None:
    parsed = gate_status.parse_gate_index(INDEX_FIXTURE)
    assert [row.gate for row in parsed] == [
        "M4 inference client",
        "D9 sample gate",
        "D67 docs diet",
        "D69 anti-regrowth",
        "D75 budget",
    ]
    assert parsed[0].verdict_round == "Round 10"
    assert parsed[0].outcome == "accepted"
    assert parsed[0].where == "archive"
    assert parsed[1].outcome == "accepted; merged `abc1234` | notes"

    closed = gate_status.derive_rows(INDEX_FIXTURE)
    assert [row.gate for row in closed] == ["M4 inference client", "D9 sample gate", "D75 budget"]
    assert [row.verdict_round for row in closed] == ["Round 10", "Round 20", "Round 140"]
    assert closed[1].outcome == "accepted; merged `abc1234` | notes"


def test_is_closed_excludes_current_d69_dash_verdict_deferred_row() -> None:
    d69 = gate_status.GateRow(
        "D69 anti-regrowth static gates",
        "—",
        "**CLOSED — deferred (not scheduled)**: needs PyPI network outside the sandbox",
    )
    assert gate_status.is_closed(d69) is False
    # The same outcome with a recorded verdict round is closed: the dash verdict excludes D69.
    assert gate_status.is_closed(gate_status.GateRow(d69.gate, "Round 161", d69.outcome)) is True


def test_render_block_escapes_pipes_and_round_trips() -> None:
    rows = gate_status.derive_rows(INDEX_FIXTURE)
    block = gate_status.render_block(rows)
    assert block.startswith(gate_status.GATE_STATUS_START)
    assert block.endswith(gate_status.GATE_STATUS_END)
    assert "tools/gate_status.py" in block
    assert "do not edit by hand" in block
    assert "| Gate | Verdict round | Outcome |" in block
    # Literal pipe from the index outcome must be escaped inside the rendered table.
    assert "\\| notes" in block
    assert gate_status.check_readme(block, rows) == []


def test_replace_block_inserts_and_is_idempotent() -> None:
    rows = gate_status.derive_rows(INDEX_FIXTURE)
    block = gate_status.render_block(rows)
    readme = "# Project\n\nStatus table goes here.\n"
    once = gate_status.replace_block(readme, block)
    assert once.startswith(readme.rstrip("\n"))
    assert gate_status.check_readme(once, rows) == []
    twice = gate_status.replace_block(once, block)
    assert twice == once


def test_check_readme_reports_missing_extra_and_changed_gate() -> None:
    rows = gate_status.derive_rows(INDEX_FIXTURE)

    no_markers = gate_status.check_readme("# Project\n\nno block here\n", rows)
    assert no_markers == [gate_status.NO_BLOCK_MESSAGE]

    missing = gate_status.check_readme(gate_status.render_block(rows[:-1]), rows)
    assert any("D75 budget" in problem for problem in missing)

    extra_row = gate_status.GateRow("D99 extra gate", "Round 999", "accepted")
    extra = gate_status.check_readme(gate_status.render_block([*rows, extra_row]), rows)
    assert any("D99 extra gate" in problem for problem in extra)

    changed = list(rows)
    changed[0] = gate_status.GateRow(
        changed[0].gate, "Round 10", "accepted; stale wording", changed[0].where
    )
    stale = gate_status.check_readme(gate_status.render_block(changed), rows)
    assert any("M4 inference client" in problem for problem in stale)

    round_changed = list(rows)
    round_changed[1] = gate_status.GateRow(
        round_changed[1].gate, "Round 21", round_changed[1].outcome, round_changed[1].where
    )
    stale_round = gate_status.check_readme(gate_status.render_block(round_changed), rows)
    assert any("D9 sample gate" in problem for problem in stale_round)


def _write_gate_root(tmp_path: Path, readme: str) -> Path:
    tasks = tmp_path / "docs" / "engineering" / "TASKS.md"
    tasks.parent.mkdir(parents=True, exist_ok=True)
    tasks.write_text(INDEX_FIXTURE, encoding="utf-8")
    (tmp_path / "README.md").write_text(readme, encoding="utf-8")
    return tmp_path


def _gate_status_items() -> list[tuple[str, str, str, str]]:
    report = audit_repo.Report()
    audit_repo.check_gate_status(report)
    return [item for item in report.items if item[1] == "gate-status"]


def test_audit_gate_status_no_marker_is_single_info_baseline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_gate_root(tmp_path, "# Project\n\nno generated block yet\n")
    monkeypatch.setattr(audit_repo, "ROOT", str(tmp_path))
    items = _gate_status_items()
    assert len(items) == 1
    level, code, message, path = items[0]
    assert level == audit_repo.INFO
    assert code == "gate-status"
    assert "3 closed gates" in message
    assert "--write" in message
    assert path == "README.md"


def test_audit_gate_status_matching_block_is_single_info(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rows = gate_status.derive_rows(INDEX_FIXTURE)
    _write_gate_root(tmp_path, "# Project\n\n" + gate_status.render_block(rows) + "\n")
    monkeypatch.setattr(audit_repo, "ROOT", str(tmp_path))
    items = _gate_status_items()
    assert len(items) == 1
    level, _code, message, path = items[0]
    assert level == audit_repo.INFO
    assert "matches 3 closed gates" in message
    assert path == "README.md"


def test_audit_gate_status_stale_block_fails_naming_gate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rows = gate_status.derive_rows(INDEX_FIXTURE)
    stale_rows = [row for row in rows if row.gate != "D75 budget"]
    _write_gate_root(tmp_path, "# Project\n\n" + gate_status.render_block(stale_rows) + "\n")
    monkeypatch.setattr(audit_repo, "ROOT", str(tmp_path))
    items = _gate_status_items()
    fails = [item for item in items if item[0] == audit_repo.FAIL]
    assert len(fails) == 1
    level, code, message, path = fails[0]
    assert level == audit_repo.FAIL
    assert code == "gate-status"
    assert "D75 budget" in message
    assert path == "README.md"


def test_derive_rows_from_root_reads_tasks_index(tmp_path: Path) -> None:
    root = _write_gate_root(tmp_path, "# Project\n")
    rows = gate_status.derive_rows_from_root(str(root))
    assert [row.gate for row in rows] == ["M4 inference client", "D9 sample gate", "D75 budget"]
    assert [row.verdict_round for row in rows] == ["Round 10", "Round 20", "Round 140"]


def test_gate_status_cli_print_check_write(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    rows = gate_status.derive_rows(INDEX_FIXTURE)
    stale_rows = [row for row in rows if row.gate != "M4 inference client"]
    root = _write_gate_root(tmp_path, "# Project\n\n" + gate_status.render_block(stale_rows) + "\n")

    assert gate_status.main(["--print", "--root", str(root)]) == 0
    printed = capsys.readouterr().out
    assert "| Gate | Verdict round | Outcome |" in printed
    assert "M4 inference client" in printed

    assert gate_status.main(["--check", "--root", str(root)]) == 1
    checked = capsys.readouterr().out
    assert "M4 inference client" in checked

    assert gate_status.main(["--write", "--root", str(root)]) == 0
    capsys.readouterr()
    written = (root / "README.md").read_text(encoding="utf-8")

    assert gate_status.main(["--write", "--root", str(root)]) == 0
    capsys.readouterr()
    assert (root / "README.md").read_text(encoding="utf-8") == written

    assert gate_status.main(["--check", "--root", str(root)]) == 0
    checked_ok = capsys.readouterr().out
    assert "README block matches 3 closed gates" in checked_ok


def test_repo_gate_status_check_is_green() -> None:
    items = _gate_status_items()
    assert [item for item in items if item[0] == audit_repo.FAIL] == []
    assert len(items) == 1
    assert items[0][0] == audit_repo.INFO

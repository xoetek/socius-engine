"""D61-T3 (TD-010b): content-hash DOCX freshness check in ``tools/audit_repo.py``.

The tool is loaded directly from ``tools/audit_repo.py`` so the test pins the standalone script.
Freshness must depend on the source digest recorded in ``docs/thesis/DOCX_NOTES.md`` rather than
on file mtimes, and every failure mode stays a WARN (never a FAIL).
"""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
TOOL_PATH = ROOT / "tools" / "audit_repo.py"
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

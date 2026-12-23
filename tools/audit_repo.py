#!/usr/bin/env python3
"""Repository consistency auditor (stdlib only).

Checks that the documentation, the plan, the build files and the code agree with each
other, and that the repository is in a state that can actually be built and submitted.

Usage:
    python3 tools/audit_repo.py            # exit 1 on FAIL
    python3 tools/audit_repo.py --strict   # exit 1 on WARN too
    python3 tools/audit_repo.py --warn-only

Exit codes: 0 clean, 1 findings at the configured threshold, 2 internal error.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import os
import re
import subprocess
import sys
from urllib.parse import unquote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FAIL, WARN, INFO = "FAIL", "WARN", "INFO"
RANK = {INFO: 0, WARN: 1, FAIL: 2}


class Report:
    def __init__(self):
        self.items = []

    def add(self, level, code, message, path=""):
        self.items.append((level, code, message, path))

    def fail(self, code, message, path=""):
        self.add(FAIL, code, message, path)

    def warn(self, code, message, path=""):
        self.add(WARN, code, message, path)

    def info(self, code, message, path=""):
        self.add(INFO, code, message, path)

    def counts(self):
        out = {FAIL: 0, WARN: 0, INFO: 0}
        for level, *_ in self.items:
            out[level] += 1
        return out

    def render(self, threshold):
        c = self.counts()
        print("audit: %d fail, %d warn, %d info" % (c[FAIL], c[WARN], c[INFO]))
        order = {FAIL: 0, WARN: 1, INFO: 2}
        for level, code, message, path in sorted(self.items, key=lambda i: (order[i[0]], i[1])):
            if RANK[level] < RANK[threshold]:
                continue
            location = (" " + path) if path else ""
            print("%-4s %-18s %s%s" % (level, code, message, location))


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


def exists(rel):
    return os.path.exists(os.path.join(ROOT, rel))


def markdown_files():
    out = []
    for base, _dirs, files in os.walk(os.path.join(ROOT, "docs")):
        for name in files:
            if name.endswith(".md"):
                out.append(os.path.join(base, name))
    readme = os.path.join(ROOT, "README.md")
    if os.path.exists(readme):
        out.append(readme)
    return sorted(out)


def relpath(path):
    return os.path.relpath(path, ROOT)


# --------------------------------------------------------------------------- checks


def _strip_fenced_code(text):
    """Blank out fenced code blocks (``` / ~~~) while preserving line structure."""
    out = []
    fence = None
    for line in text.splitlines(keepends=True):
        stripped = line.rstrip("\r\n")
        if fence is None:
            match = re.match(r"^[ \t]{0,3}(`{3,}|~{3,})", stripped)
            if match:
                fence = match.group(1)
                out.append("\n" if line.endswith(("\n", "\r")) else "")
                continue
            out.append(line)
        else:
            match = re.match(r"^[ \t]{0,3}(`{3,}|~{3,})[ \t]*$", stripped)
            if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence):
                fence = None
            out.append("\n" if line.endswith(("\n", "\r")) else "")
    return "".join(out)


def _strip_inline_code(text):
    """Replace inline code spans (`...`, including multi-backtick spans) with a space."""
    out = []
    index = 0
    length = len(text)
    while index < length:
        if text[index] != "`":
            out.append(text[index])
            index += 1
            continue
        run_end = index
        while run_end < length and text[run_end] == "`":
            run_end += 1
        run = run_end - index
        cursor = run_end
        close = -1
        while cursor < length:
            if text[cursor] == "`":
                close_end = cursor
                while close_end < length and text[close_end] == "`":
                    close_end += 1
                if close_end - cursor == run:
                    close = cursor
                    break
                cursor = close_end
            else:
                cursor += 1
        if close == -1:
            out.append(text[index:run_end])
            index = run_end
        else:
            out.append(" ")
            index = close + run
    return "".join(out)


def _strip_markdown_code(text):
    return _strip_inline_code(_strip_fenced_code(text))


def check_links(report):
    pattern = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
    for path in markdown_files():
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        for target in pattern.findall(_strip_markdown_code(text)):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            clean = unquote(target.split("#", 1)[0])
            if not clean:
                continue
            resolved = os.path.normpath(os.path.join(os.path.dirname(path), clean))
            if not os.path.exists(resolved):
                report.fail("link", "broken relative link -> %s" % target, relpath(path))
    check_dead_references(report)


# --------------------------------------------------------------------------- TD-027 dead refs
#
# `check_dead_references` (D67-D5, TD-027) flags path-like tokens in the live docs that do not
# resolve to an existing file. Historical mentions of deliberately deleted files stay
# allowlisted here so the registers (README/TECH_DEBT/BACKLOG) keep their provenance instead of
# having the history erased. Add a token only with a short reason; never weaken the
# wildcard/placeholder/extension filters to silence a real dead reference.
DEAD_REF_ALLOWLIST: dict[str, str] = {
    "tools/docker_tcp_relay.py": (
        "deleted in D31; historical mentions remain in live docs (e.g. README/BACKLOG/AUDIT_ANSWERS)"
    ),
    "src/socius_engine/graph/cypher/read/neighbours_s2.cypher": (
        "deleted in D61 (TD-043); historical mentions remain in live docs "
        "(e.g. README/BACKLOG/AUDIT_ANSWERS)"
    ),
    "docs/engineering/POST_ROADMAP_QUEUE.md": (
        "untracked external proposal, never committed (statement in BACKLOG.md)"
    ),
    "docs/TRACEABILITY.md": "rejected proposal (M5 triage), deliberately not created",
    "automation/runtime/warm-cache.sh": "proposed helper (TD-022 suggestion), not built",
    "tools/gate_loop.py": "plan-of-record helper superseded by automation/workflow/gate-loop.sh",
    # plan-of-record target paths in docs/engineering/ARCHITECTURE.md §2.4/§3.3 (milestone spec)
    "tests/integration/test_gatekeeper.py": "plan-of-record target path in ARCHITECTURE.md (milestone spec)",
    "tests/contract/test_context.py": "plan-of-record target path in ARCHITECTURE.md (milestone spec)",
    "tests/contract/test_decision_schema.py": "plan-of-record target path in ARCHITECTURE.md (milestone spec)",
    "tests/integration/test_queries.py": "plan-of-record target path in ARCHITECTURE.md (milestone spec)",
    "tests/e2e/test_api.py": "plan-of-record target path in ARCHITECTURE.md (milestone spec)",
    "tests/property/test_visibility.py": "plan-of-record target path in ARCHITECTURE.md (milestone spec)",
    "tests/scale/test_throughput.py": "plan-of-record target path in ARCHITECTURE.md (milestone spec)",
    "tests/e2e/test_replay.py": "plan-of-record target path in ARCHITECTURE.md (milestone spec)",
    "benchmarks/harness/ttft.py": "plan-of-record target path in ARCHITECTURE.md (milestone spec)",
    "benchmarks/harness/vram.py": "plan-of-record target path in ARCHITECTURE.md (milestone spec)",
}

# Gitignored/generated and untracked-artefact directories: paths under them never exist in a
# clean checkout, so they are skipped by prefix.
DEAD_REF_ALLOWED_PREFIXES: dict[str, str] = {
    "scenarios/generated/": "gitignored generated scenario artefacts (make gen-world)",
    "benchmarks/results/external/": "untracked host-local provider-run artefacts (never committed)",
}

# Historical records and the A-D design appendices (a target layout, not the tree).
DEAD_REF_SKIP_PREFIXES = (
    "docs/engineering/archive/",
    "docs/engineering/architecture/",
)

# Evidence registers: they quote commands and outputs, so they legitimately contain synthetic or
# abbreviated path tokens (D78/D80 post-merge repairs, D84-D2). Exact files only -- a prefix skip
# would also hide a dead reference in a real document that happens to share the name.
DEAD_REF_SKIP_FILES = (
    "docs/engineering/AUDIT_REPORT.md",
    "docs/engineering/AUDIT_ANSWERS.md",
)

_DEAD_REF_PATTERN = re.compile(
    r"(?<![\w./-])((?:src|tests|tools|automation|docs|benchmarks|migrations|world|scenarios|"
    r"\.pi|\.github)/[A-Za-z0-9_./-]+)"
)
_DEAD_REF_EXTENSIONS = (
    ".py",
    ".md",
    ".cypher",
    ".json",
    ".sh",
    ".mjs",
    ".ts",
    ".yml",
    ".yaml",
    ".toml",
    ".txt",
    ".cfg",
    ".ini",
    ".lock",
    ".docx",
    ".env",
    ".example",
)
_DEAD_REF_PLACEHOLDER_CHARS = "*<>{}…$?"


def check_dead_references(report):
    """TD-027: flag live docs that name a repo path which does not exist.

    Scans the same markdown set as ``check_links`` (``markdown_files()``) except the
    historical archive, the A-D architecture appendices and the evidence registers
    (``docs/engineering/AUDIT_REPORT.md``, ``docs/engineering/AUDIT_ANSWERS.md``, which
    quote commands/outputs with synthetic or abbreviated path tokens). Path-like tokens are
    repo-root-relative; wildcards/placeholders, tokens without a known file extension and
    paths under the generated/untracked prefix allowlist are skipped. Exact historical
    tokens live in ``DEAD_REF_ALLOWLIST``.
    """
    checked = 0
    allowlisted = 0
    docs = 0
    for path in markdown_files():
        rel = relpath(path).replace(os.sep, "/")
        if rel.startswith(DEAD_REF_SKIP_PREFIXES) or rel in DEAD_REF_SKIP_FILES:
            continue
        docs += 1
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        for match in _DEAD_REF_PATTERN.finditer(text):
            token = match.group(1)
            checked += 1
            after = text[match.end() : match.end() + 1]
            if after and after in _DEAD_REF_PLACEHOLDER_CHARS:
                continue
            if any(char in token for char in _DEAD_REF_PLACEHOLDER_CHARS):
                continue
            if not token.endswith(_DEAD_REF_EXTENSIONS):
                continue
            if os.path.exists(os.path.join(ROOT, token)):
                continue
            if token in DEAD_REF_ALLOWLIST:
                allowlisted += 1
                continue
            if token.startswith(tuple(DEAD_REF_ALLOWED_PREFIXES)):
                allowlisted += 1
                continue
            report.fail("dead-ref", "doc references a missing path -> %s" % token, rel)
    report.info(
        "dead-ref",
        "%d path-like tokens checked in %d docs; %d allowlisted/historical"
        % (checked, docs, allowlisted),
        "",
    )


def check_thesis_numbering(report):
    files = sorted(
        os.path.join(ROOT, "docs", "thesis", name)
        for name in os.listdir(os.path.join(ROOT, "docs", "thesis"))
        if name.startswith("ch") and name.endswith(".md")
    )
    seen = {}
    for path in files:
        last = None
        for line in open(path, encoding="utf-8"):
            match = re.match(r"^(#{2,4})\s+(\d+(?:\.\d+)*)\.?\s", line)
            if not match:
                continue
            number = match.group(2)
            if number in seen:
                report.fail(
                    "numbering",
                    "duplicate section %s (also in %s)" % (number, relpath(seen[number])),
                    relpath(path),
                )
            seen[number] = path
            key = [int(part) for part in number.split(".")]
            if last is not None and key <= last:
                report.warn("numbering", "section %s is out of order" % number, relpath(path))
            last = key


DOCX_NOTES_REL = "docs/thesis/DOCX_NOTES.md"
DOCX_SOURCE_MARKER = "DOCX_SOURCE_SHA256"


def docx_source_digest(root=ROOT):
    """SHA-256 digest of the DOCX source set, independent of file mtimes.

    The source set is the existing ``tools/pages_to_docx.py`` plus every existing
    ``docs/thesis/ch*.md``. Candidates are sorted by their repo-relative POSIX path. For each
    file in that order the hash input is::

        <relpath-as-posix> + b"\\x00" + <file bytes> + b"\\x00"

    Returns the lowercase hex SHA-256 of the concatenation of all entries.
    """
    root = str(root)
    candidates = [os.path.join(root, "tools", "pages_to_docx.py")]
    thesis_dir = os.path.join(root, "docs", "thesis")
    if os.path.isdir(thesis_dir):
        for name in os.listdir(thesis_dir):
            if name.startswith("ch") and name.endswith(".md"):
                candidates.append(os.path.join(thesis_dir, name))
    present = sorted(
        (os.path.relpath(path, root).replace("\\", "/"), path)
        for path in candidates
        if os.path.exists(path)
    )
    digest = hashlib.sha256()
    for rel, path in present:
        digest.update(rel.encode("utf-8"))
        digest.update(b"\x00")
        with open(path, "rb") as fh:
            digest.update(fh.read())
        digest.update(b"\x00")
    return digest.hexdigest()


def recorded_docx_source_digest(root=ROOT):
    """Return the recorded ``DOCX_SOURCE_SHA256`` digest from DOCX_NOTES.md, or None.

    The marker is a line ``DOCX_SOURCE_SHA256: <64 lowercase hex>``; leading/trailing
    whitespace on the line is accepted.
    """
    notes = os.path.join(str(root), "docs", "thesis", "DOCX_NOTES.md")
    if not os.path.exists(notes):
        return None
    marker = re.compile(r"^\s*DOCX_SOURCE_SHA256:\s*([0-9a-f]{64})\s*$")
    with open(notes, encoding="utf-8") as fh:
        for line in fh:
            match = marker.match(line)
            if match:
                return match.group(1)
    return None


def check_docx_freshness(report):
    docx = os.path.join(ROOT, "docs", "thesis", "praca inzynierska Marcin Nisio.docx")
    if not os.path.exists(docx):
        report.warn("thesis", "DOCX deliverable is missing", relpath(docx))
        return
    recorded = recorded_docx_source_digest(ROOT)
    if recorded is None:
        report.warn(
            "thesis",
            f"DOCX source digest is missing: add a `{DOCX_SOURCE_MARKER}: <64 hex>` line to "
            f"{DOCX_NOTES_REL}",
            DOCX_NOTES_REL,
        )
        return
    current = docx_source_digest(ROOT)
    if recorded != current:
        report.warn(
            "thesis",
            f"DOCX is stale: source digest mismatch (DOCX_NOTES={recorded[:12]}, "
            f"sources={current[:12]}); sources changed, rebuild the DOCX and update "
            f"{DOCX_SOURCE_MARKER}",
            relpath(docx),
        )


def registered_cli_commands():
    text = read("src/socius_engine/cli/main.py")
    names = set(re.findall(r'app\.command\(name="([^"]+)"\)', text))
    names |= set(re.findall(r'app\.add_typer\([^)]*name="([^"]+)"', text))
    return names


def check_cli_references(report):
    registered = registered_cli_commands()
    makefile = read("Makefile")
    used = set(re.findall(r"socius ([a-z][a-z-]+)", makefile))
    for command in sorted(used - registered):
        report.warn(
            "cli",
            "Makefile invokes `socius %s`, not registered in cli/main.py" % command,
            "Makefile",
        )
    report.info("cli", "registered commands: %s" % ", ".join(sorted(registered)))


def check_makefile_paths(report):
    makefile = read("Makefile")
    known_outputs = {"scenarios/generated", "benchmarks/results", "traces"}
    for token in sorted(set(re.findall(r"(?<![\w/])((?:tests|ui|infra|scenarios|prompts)/[\w./-]*)", makefile))):
        if token.startswith(tuple(known_outputs)):
            continue
        if not exists(token):
            report.warn("make", "target references missing path %s (future milestone)" % token, "Makefile")


_VARIABLE_ASSIGNMENT = re.compile(
    r"^\s*(?:export\s+|unexport\s+|override\s+)?[A-Za-z_][A-Za-z0-9_.-]*\s*"
    r"(?:\?=|\+=|:=|::=|!=|=)"
)
_TARGET_NAME = re.compile(r"^[A-Za-z0-9_./-]+$")


def makefile_targets(text):
    """Return declared Makefile target names (ignores recipes, comments, assignments, directives)."""
    targets = set()
    for raw in text.splitlines():
        if raw.startswith("\t"):
            continue
        stripped = raw.strip()
        if not stripped or stripped.startswith(("#", ".")):
            continue
        if _VARIABLE_ASSIGNMENT.match(raw):
            continue
        if ":" not in raw:
            continue
        before = raw.split(":", 1)[0].strip()
        if not before or "$" in before or "=" in before:
            continue
        for token in before.split():
            if _TARGET_NAME.match(token):
                targets.add(token)
    return targets


def makefile_phony_targets(text):
    """Return names listed in .PHONY, supporting backslash-continued declarations."""
    lines = text.splitlines()
    phony = set()
    index = 0
    while index < len(lines):
        stripped = lines[index].lstrip()
        if stripped.startswith(".PHONY:"):
            content = stripped[len(".PHONY:") :].rstrip()
            while content.endswith("\\"):
                content = content[:-1].rstrip()
                index += 1
                if index >= len(lines):
                    break
                content += " " + lines[index].strip()
            phony.update(content.split())
        index += 1
    return phony


def check_makefile_phony(report):
    makefile = read("Makefile")
    targets = makefile_targets(makefile)
    phony = makefile_phony_targets(makefile)
    missing = sorted(targets - phony)
    if missing:
        report.fail(
            "phony",
            "Makefile targets missing from .PHONY: %s" % ", ".join(missing),
            "Makefile",
        )
    else:
        report.info("phony", "%d Makefile targets listed in .PHONY" % len(targets), "Makefile")


def check_compose_paths(report):
    text = read("docker-compose.yml")
    optional = ("ui", "infra")
    tokens = set(re.findall(r"\./([A-Za-z0-9_./-]+)", text))
    tokens |= set(re.findall(r"dockerfile:\s*([A-Za-z0-9_./-]+)", text))
    tokens |= set(re.findall(r"context:\s*\./([A-Za-z0-9_./-]+)", text))
    for token in sorted(tokens):
        if token.startswith(("models", "prompts")):
            report.info("compose", "%s is user-supplied (reference provider)" % token, "docker-compose.yml")
            continue
        if not exists(token):
            if token.startswith(optional):
                report.warn("compose", "optional viewer path missing: %s (M7+)" % token, "docker-compose.yml")
            else:
                report.fail("compose", "mount/build path does not exist: %s" % token, "docker-compose.yml")
    if "llama-cpp:" in text and 'profiles: ["provider"]' not in text:
        report.warn("compose", "reference provider should live in the `provider` profile")


def check_migrations(report):
    names = sorted(
        name for name in os.listdir(os.path.join(ROOT, "migrations")) if name.endswith(".cypher")
    )
    ids = []
    for name in names:
        match = re.match(r"V(\d{3})_", name)
        if not match:
            report.fail("migrations", "bad filename (expected V###_name.cypher): %s" % name, "migrations")
            continue
        ids.append(int(match.group(1)))
    if len(ids) != len(set(ids)):
        report.fail("migrations", "duplicate migration number", "migrations")
    if ids and ids != list(range(1, len(ids) + 1)):
        report.warn("migrations", "non-contiguous numbering: %s" % ids, "migrations")


def settings_fields():
    tree = ast.parse(read("src/socius_engine/config/settings.py"))
    fields = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == "Settings":
            for item in node.body:
                if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                    fields[item.target.id] = item
    return fields


def check_env_example(report):
    env = {}
    for line in read(".env.example").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            env[key.strip()] = value.strip()
    fields = settings_fields()
    expected = {name.upper() for name in fields}
    missing = sorted(key for key in env if key not in expected)
    absent = sorted(name.upper() for name in fields if name.upper() not in env)
    for key in missing:
        if key.startswith(("NEO4J_READ_", "NEO4J_WRITE_")):
            report.info("env", "%s is a planned DB-role variable" % key, ".env.example")
        else:
            report.warn("env", "%s is not a Settings field" % key, ".env.example")
    for key in absent:
        report.warn("env", "Settings field %s is missing from .env.example" % key, ".env.example")


def check_budgets(report):
    settings = read("src/socius_engine/config/settings.py")
    budget = read("src/socius_engine/graph/budget.py")
    thesis = read("docs/thesis/ch3.md")
    values = {
        "settings.max_context_tokens": re.search(r"max_context_tokens:\s*int\s*=\s*(\d+)", settings),
        "settings.cognitive_budget": re.search(r"cognitive_budget:\s*int\s*=\s*Field\((\d+)", settings),
        "graph.budget.max_tokens": re.search(r"max_tokens:\s*int\s*=\s*(\d+)", budget),
        "thesis.context": re.search(r"(\d[\d\s]*)\s*tokenów", thesis),
    }
    found = {k: int(m.group(1).replace(" ", "")) if m else None for k, m in values.items()}
    report.info("budget", "values: %s" % {k: v for k, v in found.items() if v})
    s1 = found["graph.budget.max_tokens"]
    env = found["settings.max_context_tokens"]
    if s1 and env and s1 != env:
        report.warn(
            "budget",
            "two different context limits: settings=%s, Budget=%s" % (env, s1),
            "src/socius_engine/config/settings.py",
        )


def check_single_write_path(report):
    offenders = []
    for base, _dirs, files in os.walk(os.path.join(ROOT, "src")):
        if os.sep + "graph" + os.sep in base + os.sep:
            continue
        for name in files:
            if not name.endswith(".py"):
                continue
            path = os.path.join(base, name)
            text = open(path, encoding="utf-8").read()
            if re.search(r"\bsession\.run\(|\bexecute_write\(|\bexecute_read\(", text):
                offenders.append(relpath(path))
    for path in offenders:
        report.warn(
            "write-path",
            "direct driver call outside graph/ (maintenance code should move to graph/seed.py)",
            path,
        )


def check_lockfile(report):
    if not exists("uv.lock") and "--frozen" not in read(".github/workflows/ci.yml"):
        report.warn("lock", "uv.lock is missing; CI resolves floating versions (not reproducible)")



def _git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def _benchmark_neutral(stamped: str, head: str) -> bool:
    """True when a cleanup only removes code or changes imports/tests.

    This is deliberately conservative: it is not a general waiver. Any added
    executable line in src/ (other than imports) or a bench change without a
    test fails the neutrality check. The auditor still reviews the diff.
    """
    changed = _git(
        "diff", "--name-only", "%s..%s" % (stamped, head),
        "--", "src", "tests", "bench", "benchmarks/harness",
    ).stdout.split()
    if not changed:
        return True
    tests_changed = any(path.startswith("tests/") for path in changed)
    for path in changed:
        if path.startswith("tests/"):
            continue
        if path.startswith(("bench/", "benchmarks/harness/")):
            if not tests_changed:
                return False
            continue
        if not path.startswith("src/"):
            return False
        patch = _git("diff", "-U0", "%s..%s" % (stamped, head), "--", path).stdout
        for line in patch.splitlines():
            if not line.startswith("+") or line.startswith("+++"):
                continue
            code = line[1:].strip()
            if code and not code.startswith("#") and not re.match(r"^(from|import)\s", code):
                return False
    return True


def check_bench_artifacts(report):
    """Thesis numbers must point at tracked benchmark artefacts, not local leftovers."""
    if _git("rev-parse", "--verify", "HEAD").returncode != 0:
        report.warn("bench", "no git history; cannot verify benchmark provenance")
        return

    cited = set()
    thesis_dir = os.path.join(ROOT, "docs", "thesis")
    for name in os.listdir(thesis_dir):
        if not name.endswith(".md"):
            continue
        text = open(os.path.join(thesis_dir, name), encoding="utf-8").read()
        cited |= set(re.findall(r"benchmarks/results/[A-Za-z0-9_./-]+", text))

    for rel in sorted(cited):
        if not exists(rel):
            report.fail("bench", "thesis cites a missing benchmark file", rel)
            continue
        if _git("ls-files", "--error-unmatch", rel).returncode != 0:
            report.fail("bench", "thesis cites an untracked benchmark artefact", rel)

    head = _git("rev-parse", "HEAD").stdout.strip()
    for rel in ("benchmarks/results/summary.csv", "benchmarks/results/ablations/summary.csv"):
        if not exists(rel):
            continue
        import csv as _csv

        rows = list(_csv.DictReader(open(rel, encoding="utf-8")))
        if not rows:
            report.warn("bench", "empty benchmark summary", rel)
            continue
        commits = {row.get("commit", "") for row in rows}
        if len(commits) != 1:
            report.warn("bench", "rows stamped with different commits", rel)
        stamped = next(iter(commits))
        if stamped and stamped != head:
            ancestor = _git("merge-base", "--is-ancestor", stamped, head).returncode == 0
            if not ancestor:
                report.fail("bench", "stamped commit %s is not an ancestor of HEAD" % stamped, rel)
            else:
                changed = _git(
                    "diff", "--name-only", "%s..%s" % (stamped, head),
                    "--", "src", "tests", "bench", "benchmarks/harness",
                ).stdout.split()
                if changed and not _benchmark_neutral(stamped, head):
                    report.fail(
                        "bench",
                        "artefacts predate code changes since %s (%d files)" % (stamped, len(changed)),
                        rel,
                    )
                elif changed:
                    report.info(
                        "bench",
                        "stamped %s; benchmark-neutral cleanup since (tests/imports/deletions)" % stamped,
                        rel,
                    )
                else:
                    report.info("bench", "stamped %s; only docs/artefacts changed since" % stamped, rel)
        if any((row.get("dirty") or "").lower() in {"1", "true", "yes"} for row in rows):
            report.fail("bench", "benchmark rows produced from a dirty tree", rel)



def check_thesis_tables(report):
    """Table captions in the thesis must be unique and in document order."""
    thesis_dir = os.path.join(ROOT, "docs", "thesis")
    if not os.path.isdir(thesis_dir):
        return
    seen = {}
    per_file = {}
    for name in sorted(os.listdir(thesis_dir)):
        if not (name.startswith("ch") and name.endswith(".md")):
            continue
        path = os.path.join(thesis_dir, name)
        numbers = []
        for line in open(path, encoding="utf-8"):
            match = re.match(r"^Tabela\s+(\d+(?:\.\d+)?)\.", line)
            if not match:
                continue
            number = match.group(1)
            numbers.append(number)
            seen.setdefault(number, []).append(relpath(path))
        if numbers:
            per_file[relpath(path)] = numbers
    for number, paths in sorted(seen.items()):
        if len(paths) > 1:
            report.fail("tables", "duplicate table number %s" % number, ", ".join(sorted(set(paths))))
    for path, numbers in per_file.items():
        keys = [tuple(int(part) for part in number.split(".")) for number in numbers]
        if keys != sorted(keys):
            report.warn("tables", "table numbers are out of document order", path)


def check_ci(report):
    ci = read(".github/workflows/ci.yml")
    if "--frozen" in ci:
        if not exists("uv.lock"):
            report.fail("ci", "CI runs `uv sync --frozen` but uv.lock is absent", ".github/workflows/ci.yml")
        if "uv.lock" in read(".gitignore"):
            report.fail("ci", "uv.lock is git-ignored but required by CI", ".gitignore")


def _load_gate_status_module():
    """Load the sibling ``tools/gate_status.py`` at call time.

    Resolved from this script's directory (not ``ROOT``) so tests that monkeypatch ``ROOT``
    to a temp tree still exercise the real generator/checker against the temp content files.
    """
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gate_status.py")
    spec = importlib.util.spec_from_file_location("socius_gate_status", path)
    if spec is None or spec.loader is None:
        raise ImportError("cannot load %s" % path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def check_gate_status(report):
    """D67-D6: README gate-status block must match the closed gates in the TASKS.md index.

    ``README.md`` is architect-owned, so a missing generated block is the declared INFO
    baseline (the architect regenerates it in housekeeping with
    ``python tools/gate_status.py --write``). Once the block exists, drift from the
    gate-history index is a FAIL.
    """
    if not exists("docs/engineering/TASKS.md") or not exists("README.md"):
        return
    gate_status = _load_gate_status_module()
    rows = gate_status.derive_rows(read("docs/engineering/TASKS.md"))
    readme = read("README.md")
    if not gate_status.has_block(readme):
        report.info(
            "gate-status",
            "README has no generated gate-status block yet; %d closed gates derived from "
            "TASKS.md (run `python tools/gate_status.py --write` in housekeeping)" % len(rows),
            "README.md",
        )
        return
    problems = gate_status.check_readme(readme, rows)
    if not problems:
        report.info(
            "gate-status",
            "README gate-status block matches %d closed gates" % len(rows),
            "README.md",
        )
        return
    report.fail("gate-status", "; ".join(problems), "README.md")


MILESTONES = {
    0: ["pyproject.toml", "src/socius_engine/domain/models.py", "migrations/V001_constraints.cypher"],
    1: [
        "src/socius_engine/graph/repository.py",
        "src/socius_engine/graph/retriever.py",
        "src/socius_engine/graph/serializer.py",
        "src/socius_engine/graph/budget.py",
        "src/socius_engine/graph/seed.py",
    ],
    2: [
        "src/socius_engine/orchestrator/tick_engine.py",
        "src/socius_engine/orchestrator/event_queue.py",
        "src/socius_engine/simulation/adapter.py",
        "src/socius_engine/telemetry/tracing.py",
        "src/socius_engine/cli/commands/run.py",
    ],
    3: [
        "src/socius_engine/orchestrator/gatekeeper.py",
        "src/socius_engine/orchestrator/validators.py",
        "src/socius_engine/orchestrator/executor.py",
        "tests/concurrency",
    ],
    4: ["src/socius_engine/inference/client.py", "src/socius_engine/inference/grammar.py"],
    5: [
        "src/socius_engine/orchestrator/context_builder.py",
        "src/socius_engine/orchestrator/synthesizer.py",
    ],
    6: ["src/socius_engine/orchestrator/batching.py", "src/socius_engine/simulation/worldgen.py"],
    7: [
        "src/socius_engine/simulation/scripted.py",
        "src/socius_engine/cli/commands/replay.py",
        "src/socius_engine/cli/commands/conflict_test.py",
        "src/socius_engine/cli/commands/view.py",
    ],
    8: ["src/socius_engine/orchestrator/consistency.py"],
}


def check_milestones(report):
    readme = read("README.md")
    claims = {}
    for line in readme.splitlines():
        match = re.match(r"\|\s*M(\d)\s*\|[^|]*\|([^|]*)\|", line)
        if match:
            claims[int(match.group(1))] = match.group(2).strip().lower()
    for milestone, required in MILESTONES.items():
        present = [rel for rel in required if exists(rel)]
        complete = len(present) == len(required)
        claim = claims.get(milestone, "")
        if "done" in claim and not complete:
            missing = [rel for rel in required if not exists(rel)]
            report.fail(
                "milestone",
                "README claims M%s done but %s missing" % (milestone, ", ".join(missing)),
                "README.md",
            )
        if claim and "done" not in claim and "partial" not in claim and complete:
            report.warn(
                "milestone",
                "M%s looks complete in the tree; update the README status table" % milestone,
                "README.md",
            )


def check_stubs(report):
    stubs = {}
    for base, _dirs, files in os.walk(os.path.join(ROOT, "src")):
        for name in files:
            if not name.endswith(".py"):
                continue
            path = os.path.join(base, name)
            count = len(re.findall(r"NotImplementedError", open(path, encoding="utf-8").read()))
            if count:
                stubs[relpath(path)] = count
    for path, count in sorted(stubs.items()):
        report.info("stub", "%d NotImplementedError" % count, path)


def check_secrets(report):
    patterns = [
        r"sk-[A-Za-z0-9]{20,}",
        r"AKIA[0-9A-Z]{16}",
        r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    ]
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in {".git", ".venv", ".runtime", "__pycache__", "traces", ".mypy_cache", ".ruff_cache", ".pytest_cache"}]
        for name in files:
            if not name.endswith((".py", ".md", ".yml", ".yaml", ".toml", ".env", ".example")):
                continue
            path = os.path.join(base, name)
            if name == ".env" or name.endswith(".local.env"):
                # Local secrets file: expected to contain keys and must stay untracked.
                if _git("ls-files", "--error-unmatch", relpath(path)).returncode == 0:
                    report.fail("secret", "local secrets file is tracked", relpath(path))
                continue
            try:
                text = open(path, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            for pattern in patterns:
                if re.search(pattern, text):
                    report.fail("secret", "possible credential in %s" % name, relpath(path))


def check_git(report):
    result = subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD"], cwd=ROOT, capture_output=True, text=True
    )
    if result.returncode != 0:
        report.warn("git", "no commits yet; create a baseline commit before the next milestone")
    status = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True)
    changed = [line for line in status.stdout.splitlines() if line.strip()]
    if len(changed) > 200:
        report.info("git", "%d changed/untracked files" % len(changed))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true", help="fail on warnings too")
    parser.add_argument("--warn-only", action="store_true", help="always exit 0")
    args = parser.parse_args(argv)

    report = Report()
    checks = [
        check_links,
        check_thesis_numbering,
        check_thesis_tables,
        check_docx_freshness,
        check_cli_references,
        check_makefile_paths,
        check_makefile_phony,
        check_compose_paths,
        check_migrations,
        check_env_example,
        check_budgets,
        check_single_write_path,
        check_lockfile,
        check_bench_artifacts,
        check_ci,
        check_milestones,
        check_gate_status,
        check_stubs,
        check_secrets,
        check_git,
    ]
    for check in checks:
        check(report)

    threshold = WARN if args.strict else FAIL
    report.render(INFO)
    if args.warn_only:
        return 0
    return 1 if report.counts()[FAIL] or (args.strict and report.counts()[WARN]) else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # pragma: no cover - audit must never crash a pipeline silently
        print("audit internal error: %s" % exc, file=sys.stderr)
        sys.exit(2)

# AUDIT_ANSWERS — D78 post-queue hygiene broom

Gate: D78
Round: D78-R1
Status: READY_FOR_AUDIT

Base: `main` @ `b84118c` (merged into this branch; `git merge main` → `Already up to date.`, rc=0).
Branch: `feature/d78-hygiene-broom`, worktree `.worktrees/d78-hygiene-broom`.
Domain subagents used (`agentScope="both"`, `confirmProjectAgents=false`):
`impl-tooling` (D78-D1/D2/D6/D7: `tools/`, `tests/unit/test_audit_repo.py`, `automation/`) and
`impl-docs` (D78-D3/D4/D5: docs). Parent session reviewed the full diff, formatted the test file,
ran the suites/lint/mypy/audit and wrote this evidence.

Behaviour: benchmark-neutral, **zero provider arms** (offline tools/docs/tests/automation-only; no
provider run was performed or needed — zero is recorded as a zero result, not a caveat). No `src/`,
prompt, schema, dependency, manifest, world or benchmark change. `make audit`: 0 fail, 0 warn.

## A1 — TD-214: `check_links` ignores code spans and fenced blocks (D78-D1)

**Claim.** `tools/audit_repo.py::check_links` (`tools/audit_repo.py:155`) runs the relative-link
regex on text with fenced blocks blanked by `_strip_fenced_code` (`:94`) and inline code spans
replaced by `_strip_inline_code` (`:115`) via `_strip_markdown_code` (`:151`); fenced blocks support
``` and ~~~ fences; inline spans support single/multi-backtick runs. `check_dead_references` still
scans raw text, so backticked dead paths still FAIL as before.

**Tests** (`tests/unit/test_audit_repo.py`):
- `test_check_links_ignores_quoted_inline_code_link` (`:260`) — `` `[x](missing.md)` `` and
  ``` ``[y](also_missing.md)`` ``` produce no drop/link FAIL.
- `test_check_links_ignores_fenced_block_link` (`:273`) — broken links inside ```markdown and
  ~~~text fences are ignored.
- `test_check_links_bare_broken_relative_link_fails` (`:296`) — bare `[broken](missing.md)` still
  reports exactly one `link` FAIL.
- Existing `test_check_links_runs_dead_reference_check`, `test_repo_check_links_has_no_dead_reference_fail`
  and the other `test_audit_repo.py` tests stay green.

**Demonstrated hit** (standalone `tools/audit_repo.check_links` against a temp docs tree):
- With quoted inline + fenced + bare broken links:
  `link FAILs: [('FAIL', 'link', 'broken relative link -> missing-bare.md')]`
- With only quoted inline + fenced broken links: `no-bare link FAILs: []`

**Commands / output.**
- `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_audit_repo.py -v -o addopts="" -p no:cacheprovider`
  → `26 passed in 0.15s` (includes the three new link tests above).
- `make audit` → `audit: 0 fail, 0 warn, 12 info`, exit 0; dead-ref line:
  `INFO dead-ref 1669 path-like tokens checked in 33 docs; 42 allowlisted/historical`.

## A2 — TD-210: `derive_rows_from_root` wired + `is_closed` docstring (D78-D2)

**Decision.** **Wired into the CLI** (not removed): `tools/gate_status.py:345` now calls
`derive_rows_from_root(root)` (`:327`) instead of re-reading `TASKS.md` inline; the existing
`OSError` handler still prints the same path and returns rc=2. Rationale: keeps the public helper
used (no dead public function), removes duplicate file-read plumbing, and preserves the CLI
contract. `is_closed` docstring (`tools/gate_status.py:122-134`) now describes D69's current index
row: verdict `—`, outcome `**CLOSED — deferred (not scheduled)** (...)`, excluded because its
verdict round is empty/dash (no longer `HELD`).

**Tests** (`tests/unit/test_audit_repo.py`):
- `test_derive_rows_from_root_reads_tasks_index` (`:479`) — parses the fixture root's
  `docs/engineering/TASKS.md` and returns the three closed gates in order.
- `test_is_closed_excludes_current_d69_dash_verdict_deferred_row` (`:356`) — current D69 row is not
  closed due to dash verdict; same outcome with a verdict round is closed.
- `test_gate_status_cli_print_check_write` (`:486`) and `test_repo_gate_status_check_is_green`
  exercise the CLI path through `derive_rows_from_root`.

**Commands / output.**
- `.venv/bin/python tools/gate_status.py --check` → `gate-status: README block matches 106 closed gates`, rc=0.
- `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_audit_repo.py -q -o addopts="" -p no:cacheprovider` → `26 passed`.

## A3 — TD-211/205/212: doc stale-spots (D78-D3/D4/D5)

Re-measured final definitions in `tools/audit_repo.py`: `def _benchmark_neutral` at `:611`,
`def check_secrets` at `:872` (`grep -n 'def _benchmark_neutral\|def check_secrets' tools/audit_repo.py`).

**Edits (final tree):**
- `docs/CONTRIBUTING.md:77`: `tools/audit_repo.py::check_secrets` anchor `:816` → `:872`.
- `docs/SECURITY.md:57`: `tools/audit_repo.py::check_secrets` anchor `:816` → `:872`.
- `docs/engineering/DECISIONS.md:237`: `tools/audit_repo.py:555` (`_benchmark_neutral`) → `:611`.
- `docs/guides/RUN_GUIDE.md:5` (TD-205): removed the stale "`X1` is currently **uncommitted**"
  working-tree note; now states the DeepSeek/remote-provider wiring (`X1`) shipped and is archived
  in the gate history, `--mock` selects the local/mock path and a real provider runs when configured
  in `.env` (§3/§6).
- `docs/SECURITY.md:10` (TD-212): removed `Maintainer contact: **[maintainer contact — placeholder]** — replace before publishing.`
  Replaced with: `Maintainer contact: no personal maintainer contact is published; use the private
  GitHub security advisory on \`xoetek/socius-engine\` (sole maintainer) above.` (same 3-line block,
  so line 57 did not drift; no personal contact value added).

**Evidence.** `grep -n 'audit_repo.py::check_secrets\|audit_repo.py:611\|Maintainer contact\|Note: the DeepSeek' docs/CONTRIBUTING.md docs/SECURITY.md docs/engineering/DECISIONS.md docs/guides/RUN_GUIDE.md`
→ the four lines above. `make audit` → 0 fail, 0 warn.

## A4 — TD-213: `DEAD_REF_ALLOWLIST` prune/reword (D78-D6)

**Diff.** `tools/audit_repo.py:179-202`:
- **Removed** `docs/engineering/archive/TECH_DEBT-HISTORY.md` (obsolete: the archive file exists; the
  archive prefix is already skip-listed for historical files).
- **Reworded** the two deleted-path entries to their true post-split reasons:
  - `tools/docker_tcp_relay.py` — deleted in D31; historical mentions remain in live docs (e.g.
    README/BACKLOG/AUDIT_ANSWERS).
  - `src/socius_engine/graph/cypher/read/neighbours_s2.cypher` — deleted in D61 (TD-043); historical
    mentions remain in live docs (e.g. README/BACKLOG/AUDIT_ANSWERS).
- **Kept** (still needed; same filters unchanged) and their reasons:
  - `docs/engineering/POST_ROADMAP_QUEUE.md` — untracked external proposal, never committed (statement in BACKLOG.md).
  - `docs/TRACEABILITY.md` — rejected proposal (M5 triage), deliberately not created.
  - `automation/runtime/warm-cache.sh` — proposed helper (TD-022 suggestion), not built.
  - `tools/gate_loop.py` — plan-of-record helper superseded by `automation/workflow/gate-loop.sh`.
  - `tests/integration/test_gatekeeper.py`, `tests/contract/test_context.py`,
    `tests/contract/test_decision_schema.py`, `tests/integration/test_queries.py`,
    `tests/e2e/test_api.py`, `tests/property/test_visibility.py`, `tests/scale/test_throughput.py`,
    `tests/e2e/test_replay.py`, `benchmarks/harness/ttft.py`, `benchmarks/harness/vram.py` — all
    plan-of-record target paths in `ARCHITECTURE.md` §2.4/§3.3 (milestone spec, not the built tree).

**Command / output.** `make audit` → `audit: 0 fail, 0 warn, 12 info`; dead-ref check reports
`1669 path-like tokens checked in 33 docs; 42 allowlisted/historical` (0 dead-ref FAIL). Existing
`test_dead_reference_skips_placeholders_prose_history_and_allowlist` green.

## A5 — D7: `report_is_current` allows `CLEANUP_ANSWERS.md` (D78-D7)

**Code diff.** `automation/workflow/gate-loop.sh:245`: the post-report delta allowlist regex now
includes `CLEANUP_ANSWERS`:
`^(README\.md|docs/engineering/(AUDIT_REPORT|TASKS|BACKLOG|CLEANUP_ANSWERS)\.md)$`.
Everything else (any substantive file) still makes the report stale.

**Test** (`automation/tests/test-workflow.sh:907-945`, `D78-D7`): creates `chore/t15` with a cleanup
PASS report recording commit `t15_base`, then commits only `docs/engineering/CLEANUP_ANSWERS.md` →
`gate-loop --dry-run` reports `merge-ready` (current); then commits a substantive new file under
`src/` (outside the allowlist) → `gate-loop --dry-run` does NOT report `merge-ready` and falls
through to a role run (stale).

**Command / output.** `bash automation/tests/test-workflow.sh` → `All workflow script tests passed.`
including `PASS  D78-D7 report_is_current allows CLEANUP_ANSWERS.md delta, rejects substantive delta`.

## A6 — TD-204 README note (architect-done at gate open)

The stale "planned (M6–M8)" lines in root `README.md` ("What this is") were corrected on `main` by
the architect commit `fd3cb14` (`gate: close D69 … README TD-204 fix`). Current
`README.md:23-27` reads `implemented (M6–M8)`, `bench`/ablations implemented (M8), and adapters
implemented (M7). Cleaner should mark TD-204 `done` in the live register. Nothing was edited in
`README.md` by this implementer work (architect-owned).

## A7 — Behaviour-neutral + no-regression suites/lint/typecheck

All run from the worktree after `git merge main` (`Already up to date.`):

- `make audit` → `audit: 0 fail, 0 warn, 12 info`, rc=0; both bench rows:
  `benchmark-neutral cleanup since (tests/imports/deletions)`. No re-stamp, no waiver.
- `make lint` → `ruff check .` `All checks passed!`; `ruff format --check .`
  `317 files already formatted`, rc=0.
- `make typecheck` → `mypy --strict src/socius_engine` `Success: no issues found in 115 source files`;
  strict test-helper check `Success: no issues found in 2 source files`, rc=0.
- Docker-free suites:
  `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider`
  → `1738 passed, 1 xfailed in 8.68s` (the xfail is the pre-existing strict D64-OBS-1/TD-198;
  1733 baseline + 5 new tests).
- `bash automation/tests/test-workflow.sh` → `All workflow script tests passed.`
- `node automation/tests/test-prompt-consistency.mjs` →
  `PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)`.
- `.venv/bin/python tools/gate_status.py --check` →
  `gate-status: README block matches 106 closed gates`, rc=0.
- `git diff --check` → clean.

Integration/concurrency were not run: no `src/`, migration, fixture or graph code changed.

## A8 — Scope boundary + candidates

- `automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)`, rc=0.
- Changed files (10 incl. this evidence file): `tools/audit_repo.py`, `tools/gate_status.py`,
  `tests/unit/test_audit_repo.py`, `automation/workflow/gate-loop.sh`,
  `automation/tests/test-workflow.sh`, `docs/CONTRIBUTING.md`, `docs/SECURITY.md`,
  `docs/engineering/DECISIONS.md`, `docs/guides/RUN_GUIDE.md`,
  `docs/engineering/AUDIT_ANSWERS.md`. No `src/`, prompt, schema, dependency, manifest, `world/`,
  benchmark artefact, `README.md`, `TASKS.md`, `BACKLOG.md` or `TECH_DEBT.md` change.
- Candidates for the cleaner (not edited here): (1) `docs/guides/RUN_GUIDE.md:197` still says results
  are marked `dirty=true` until the X1 changes are committed — same stale X1 wording, outside the
  D78-D4 line-5 scope; (2) TD-209 loader refactor and TD-206/207/208 historical doc remaps remain
  parked per the D78 out-of-scope list.

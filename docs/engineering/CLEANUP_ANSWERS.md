# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D78
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d78
Branch: chore/d78
Branch base: 6175754 (D78 merge; current main 5431ffb)
Cleanup commit: 0e2c16824e2e7fe124fdbca133df88b4bd845863
Remediation commit: a01d322 (cleanup-gate Round-162 finding: dead-ref figure in review narrative)
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D78** (after the Round-161 feature PASS at `27bd241`/`446d857`,
merge `6175754`). Worktree `.worktrees/chore-d78`, branch `chore/d78`, based on current `main`
(`5431ffb`, which carries the D78 merge record, README gate-status block -> 107 closed gates,
archived D78 and the post-merge docs repair). `bash automation/workflow/gate-root.sh --status`
names `Gate: D78`, `Lifecycle: cleanup`, `Branch: chore/d78`,
`Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d78`, `Contains main: yes`;
`git merge main` before the checks reported `Already up to date.`

The merged D78 diff (`446d857^..446d857`, 10 files) is offline tools/docs/tests/automation only:
`tools/audit_repo.py` `check_links` fenced-block/inline-code stripping plus `DEAD_REF_ALLOWLIST`
prune/reword, `tools/gate_status.py` CLI wiring of `derive_rows_from_root` and `is_closed` docstring,
doc anchor/`SECURITY.md`/`RUN_GUIDE.md` updates, `automation/workflow/gate-loop.sh`
`report_is_current` allowlist, additive `automation/tests/test-workflow.sh` and
`tests/unit/test_audit_repo.py` tests, and the D78 evidence. No `src/`, prompt, schema, migration,
world, benchmark, dependency, manifest, thesis or DOCX change exists.

## Remediation (cleanup gate, Round 162)

The independent cleanup audit (`AUDIT_REPORT.md`, Round 162) returned `PARTIAL` on a single
**docs-only evidence-accuracy finding**: the cleanup-D78 review narrative in
`docs/engineering/TECH_DEBT.md` quoted the `make audit` dead-ref output as `1645 path-like tokens
checked in 33 docs; 48 allowlisted/historical`, a figure that reproduces on neither `main`
(`1645 … 44`) nor the audited HEAD `8415ef3` (`1636 … 44`). Every substantive cleanup item — the
seven row closures, verbatim archive moves, ref refreshes, TD-215 registration and the live
open-only register invariant — was accepted as-is; the audit required no `src/`, test, tool,
benchmark, archive-row, candidate-row or generated-artefact change.

Remediation (commit `a01d322`, docs-only):

- Corrected that sentence in the cleanup-D78 review narrative to the audited-HEAD figures
  (`1636 path-like tokens checked in 33 docs; 44 allowlisted/historical` at `8415ef3`) and recorded
  that the dead-ref count is text-sensitive — it re-measures as live docs change (each live-doc edit
  shifts the token total: `1631 … 41` at `2007f89`, which adds the Round-162 report text). The
  review narrative therefore anchors the quoted figures to those commits instead of asserting a
  moving tree total; `make audit` itself stays `0 fail, 0 warn` on every tree checked.
- Nothing else changed: no new cleanup scope, no gate check weakened, no generated artefact touched,
  and `TASKS.md`, `BACKLOG.md` and `AUDIT_REPORT.md` are untouched by the cleaner.
- `git merge main` re-run before the checks: `Already up to date.` (`main` = `5431ffb`).

## Clarification / decisions

Deterministic review (`ruff check`, `ruff format --check`, `mypy --strict`, `pytest`, `make audit`,
`rg`, AST/source inspection) found no dead D78 production imports, no unused D78 private helpers
(`_strip_fenced_code`, `_strip_inline_code`, `_strip_markdown_code` are all used; `derive_rows_from_root`
is wired into the CLI), no stale D78-introduced test helpers and no dead D78 tests. The approval-queue
write is unavailable in this worktree (`test -w .runtime/approvals` -> not writable; `approvals.mjs
request` -> `open` of `.runtime/approvals/D78.jsonl` denied, `Operation not permitted`), so no
ambiguous deletion or refactor was made; no source/test/tooling/benchmark edit was needed for
cleanup-D78, and all judgement calls are recorded as `candidate` or resolved by the D78 contract.

| TD | Question / intent | Decision | Rationale |
|---|---|---|---|
| D78 baseline / TD-204 | Mark the stale README milestone/status row done | **approved by contract → done** (moved verbatim to archive closed rows) | Resolved at main `fd3cb14` (architect README housekeeping): `README.md:18-27` now reads `implemented (M6–M8)`, `bench`/ablations implemented (M8), adapters implemented (M7); verified by D78-T6; no cleaner edit to `README.md` |
| D78-D4 / TD-205 | Fix stale `RUN_GUIDE.md:5` X1 working-tree note | **approved by contract → done** (archived) | Merged D78 implementation `446d857`: `:5` now states X1 shipped and is archived in gate history, `--mock` selects local/mock path and a real provider runs when configured in `.env` (§3/§6) |
| D78-D2 / TD-210 | Delete or wire `tools/gate_status.py::derive_rows_from_root` | **approved by contract → done, wired** (archived) | D78 chose **wired**: `tools/gate_status.py:345` calls `derive_rows_from_root(root)` and keeps the `OSError` -> rc=2 handler naming `tasks_path`; pinned by `tests/unit/test_audit_repo.py::test_derive_rows_from_root_reads_tasks_index` plus existing CLI tests |
| D78-D3 / TD-211 | Refresh doc line anchors for `tools/audit_repo.py` | **approved by contract → done** (archived) | D78 refreshed `docs/CONTRIBUTING.md:77`, `docs/SECURITY.md:57`, `docs/engineering/DECISIONS.md:237` to the measured definitions `:872` (`check_secrets`) and `:611` (`_benchmark_neutral`); `make audit` remains 0 fail |
| D78-D5 / TD-212 | Replace `SECURITY.md:10` maintainer-contact placeholder | **approved by contract → done** (archived) | D78 (architect decision) removed the placeholder and names the private GitHub security advisory on `xoetek/socius-engine` (sole maintainer) as the contact route; `:57` anchor did not drift |
| D78-D6 / TD-213 | Prune/reword `DEAD_REF_ALLOWLIST` | **approved by contract → done** (archived) | D78 removed the obsolete `docs/engineering/archive/TECH_DEBT-HISTORY.md` entry (archive is skip-listed) and reworded the two deleted-path entries (`tools/audit_repo.py:179-204`); dead-ref check 0 fail |
| D78-D1 / TD-214 | `check_links` false positive on links inside code spans/fences | **approved by contract → done** (archived) | D78 implemented `_strip_fenced_code`/`_strip_inline_code`/`_strip_markdown_code` (`tools/audit_repo.py:94-160`) before the link regex; three additive tests (`test_check_links_ignores_quoted_inline_code_link`, `test_check_links_ignores_fenced_block_link`, `test_check_links_bare_broken_relative_link_fails`); dead-reference scan still reads raw text |
| Round 161 obs #1 / TD-215 | Fix stale `docs/guides/RUN_GUIDE.md:197` X1 "until the X1 changes are committed" sentence | **candidate** (not changed) | Docs-only wording fix outside the D78 contract's `RUN_GUIDE.md:5` scope; approval queue not writable (`Operation not permitted`), so registered as new candidate TD-215 for a docs/housekeeping pass or explicit architect approval |
| Existing candidates | prior open rows | **candidate (unchanged)** | No new approval; only refreshed D78-shifted line refs in TD-142 (`tools/audit_repo.py:259-333` -> `:322-395`, `sed` `255,335p` -> `320,398p`), TD-206 (`:118-143` -> `:179-204`) and TD-209 (`:683-700` -> `:746-759`, `sed` `683,700p` -> `746,760p`) |

## Removed / changed

- **No `src/`, test, tooling/harness, benchmark, dependency, generated-artefact, fixture, thesis/DOCX,
  contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md` change,
  and no deletion/refactor.**
- `docs/engineering/TECH_DEBT.md` (`0e2c168`): flipped the seven rows resolved by D78 (TD-204,
  TD-205, TD-210, TD-211, TD-212, TD-213, TD-214) from `candidate` to `**done**` with commit/evidence
  details, then moved them verbatim in ID order into the archive closed-rows table, restoring the
  live register invariant (only `candidate` rows); added new candidate row TD-215; refreshed the
  D78-shifted refs in active candidates TD-142, TD-206 and TD-209; moved the D67 cleanup-review block
  verbatim into the archive's cleanup review history and appended the cleanup-D78 review section.
  Live table: **150 rows, all `candidate`, unique IDs, 0 `done`/`rejected` rows**.
- `docs/engineering/archive/TECH_DEBT-HISTORY.md` (`0e2c168`): appended the seven closed rows
  (TD-204, TD-205, TD-210..TD-214; **59 closed rows total = 52 prior + 7 new**) to
  `## Closed rows (moved verbatim from the live register)` and appended the former live D67 review
  block verbatim under `## Cleanup review history (archived verbatim)` (verified byte-identical
  substring of `HEAD:docs/engineering/TECH_DEBT.md`).
- `docs/engineering/TECH_DEBT.md` (`a01d322`, remediation): corrected the quoted `make audit`
  dead-ref figure in the cleanup-D78 review narrative from the non-reproducing
  `1645 … 48` to the audited-HEAD `1636 path-like tokens checked in 33 docs; 44
  allowlisted/historical` (with the text-sensitive re-measure noted). Docs-only.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D67 handoff with this cleanup-D78
  review and READY evidence (and the Round-162 remediation record).

## Why safe

The diff is docs/register-only: it marks resolved D78/TD rows `done` with their merged-D78
commit/test evidence, moves closed rows and the superseded D67 review block verbatim to the
skip-listed archive, refreshes three D78-shifted line references and registers one new `candidate`
(TD-215). No executable source, test, harness, fixture, schema, prompt, dependency or benchmark
artefact changed, so the benchmark stamp remains valid (`make audit` reports both rows as
`benchmark-neutral cleanup since (tests/imports/deletions)`, no re-stamp or waiver). Scripted checks
confirmed: D67 review block byte-identical in archive; live table open-only (150 candidate rows, 150
unique IDs); archive closed rows = 59; `git diff --check` clean. Nothing was deleted or refactored,
so no approval or revert test for a deletion is required; all unresolved judgement calls stay
`candidate`.

## Tests / audit

Run in `.worktrees/chore-d78` after `git merge main` (`Already up to date.`).

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D78`, `Lifecycle: cleanup`, `Branch: chore/d78`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d78`, worktree matches, `Contains main: yes`, `Clean: yes` |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `317 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d78-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 115 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1738 passed, 1 xfailed in 10.52s` (`rc=0`; xfail = pre-existing strict D64-OBS-1/TD-198) |
| `.venv/bin/python -m pytest tests/unit/test_audit_repo.py -q -o addopts="" -p no:cacheprovider` | `26 passed in 0.16s` |
| `bash automation/tests/test-workflow.sh` | `PASS  D78-D7 report_is_current allows CLEANUP_ANSWERS.md delta, rejects substantive delta` / `All workflow script tests passed.` (`rc=0`) |
| `make audit` (final tree) | `audit: 0 fail, 0 warn, 12 info` (`rc=0`); `dead-ref` 0 fail, 41 allowlisted/historical, token total text-sensitive (commit-anchored: `1636 … 44` at `8415ef3`, `1631 … 41` at `2007f89`; not asserted as a tree total in the register narrative); `gate-status README gate-status block matches 107 closed gates`; both bench rows `benchmark-neutral cleanup since (tests/imports/deletions)` |
| `.venv/bin/python tools/gate_status.py --check` | `gate-status: README block matches 107 closed gates` (`rc=0`) |
| `bash automation/workflow/check-role-scope.sh cleaner main` | `docs/engineering/AUDIT_REPORT.md` only (auditor-owned report written by the audit round); cleaner-touched files are `docs/engineering/TECH_DEBT.md` and `docs/engineering/CLEANUP_ANSWERS.md`, both cleaner-allowed |
| `git diff --check` | clean (`rc=0`) |
| `automation/workflow/preflight.sh` (from `main`) | `preflight: 0 fail, 2 warn` (`rc=0`; warn = feature worktree had uncommitted changes before commit, historical sandbox denials) |

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the dev environment
exports provider keys (TD-203). `vulture`, `deptry` and `pip-audit` are not installed in `.venv` and
the sandbox blocks pypi, so they were not run; `rg` plus source inspection of every D78-added
symbol/helper was used instead. Integration/concurrency were not re-run because no engine, source,
migration or fixture file changed (the D78 Round-161 feature audit recorded the Docker-free suites
green). The approval-queue write is denied (`Operation not permitted`).

## Remaining candidates

- New in cleanup-D78 (`candidate`, not changed): TD-215 (stale `docs/guides/RUN_GUIDE.md:197` X1
  "until the X1 changes are committed" sentence; Round 161 non-blocking observation #1).
- Closed in cleanup-D78 (moved verbatim to the archive closed rows): TD-204, TD-205, TD-210,
  TD-211, TD-212, TD-213, TD-214 — all resolved by merged D78 (or main `fd3cb14` for TD-204) and not
  re-opened.
- Existing candidates unchanged apart from the D78-shifted refreshes of TD-142, TD-206 and TD-209
  (156 prior live rows - 7 closed + 1 new TD-215 = 150 live `candidate` rows). No prior candidate
  received new approval.

## Handoff

CLEANUP READY — cleanup commit `0e2c16824e2e7fe124fdbca133df88b4bd845863`, Round-162 remediation
commit `a01d322`, with this answers update in the commit that carries this file on `chore/d78` above
`a01d322`; audit against `docs/engineering/TECH_DEBT.md`,
`docs/engineering/archive/TECH_DEBT-HISTORY.md` and `docs/engineering/CLEANUP_ANSWERS.md`.

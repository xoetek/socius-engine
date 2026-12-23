# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D67
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d67
Branch: chore/d67
Branch base: d6d2651 (D67 merge; current main 245395b merged)
Cleanup commit: 6eb4f062f8719333b8ba45f4dedb895b253a407d
Remediation commit: this commit on chore/d67 (above 7197551/42b1bd3)
Verdict: BLOCKED
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D67** (after the Round-158 feature PASS at
`2946e93`/`d6d2651`, merge `d6d2651`). Worktree `.worktrees/chore-d67`, branch `chore/d67`, based
on current `main` (`245395b`, merged; it carries the D67 merge record, the regenerated README
gate-status block and opens cleanup-D67). `bash automation/workflow/gate-root.sh --status` reports
`Gate: D67`, `Lifecycle: cleanup`, `Branch: chore/d67`,
`Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d67`, `Contains main: yes`;
`git merge main` before the final checks reported `Already up to date.`

The merged D67 diff (`bca9352..d6d2651`, 16 files) is docs/tooling-only: onboarding/contributing/
security docs, three cookbooks, refreshed `REPO_MAP.md`, `DECISIONS.md`, `tools/audit_repo.py`
dead-ref + gate-status checks, new `tools/gate_status.py`, 13 additive
`tests/unit/test_audit_repo.py` tests, and the D67 evidence. No `src/`, prompt, schema, migration,
world, benchmark, dependency, thesis or DOCX change exists.

## Clarification / decisions

Deterministic review (`ruff check`, `ruff format --check`, `mypy --strict`, `pytest`, `make audit`,
`rg`, AST/source inspection) found no dead D67 production imports, no unused D67 production helpers
in `tools/audit_repo.py`, no stale D67-introduced test helpers and no dead D67 tests. Every
D67-added symbol in `tools/audit_repo.py` and every test helper in `tests/unit/test_audit_repo.py`
is referenced. The one new unreferenced tooling helper found is
`tools/gate_status.py::derive_rows_from_root`; it is recorded as a candidate rather than deleted
(public helper vs CLI-use decision). The approval-queue write is unavailable in this worktree
(`test -w .runtime/approvals` -> not writable), and no ambiguous deletion or refactor was made.

The approved cleanup action is the D67-D7/A6 `TECH_DEBT.md` live/archive split only. No source,
test, tooling, benchmark, dependency or docs-contract change was made.

| TD | Question / intent | Decision | Rationale |
|---|---|---|---|
| D67-D7 / A6 | Archive the 52 closed rows verbatim and keep only open `candidate` rows live | **approved by D67 contract → done** | `docs/engineering/TASKS.md` cleanup-D67 T1 and D67 `AUDIT_ANSWERS.md` A6 specify the exact split, header, provenance, back-link and verbatim retention; re-counted 197 rows = 145 `candidate` + 44 `done` + 8 `rejected` |
| D67-A9 #1 / TD-204 | Fix stale root `README.md:19-28` milestone/status row | **candidate** | `README.md` status rows are architect-owned housekeeping, not a cleaner edit |
| D67-A9 #2 / TD-205 | Fix stale `docs/guides/RUN_GUIDE.md:5` "X1 currently uncommitted" note | **candidate** | docs-only correction outside the split scope; deferred to docs housekeeping |
| D67-A9 #3 / TD-206 | Map plan-of-record paths in `ARCHITECTURE.md` off the dead-ref allowlist | **candidate** | documentation remap is a future docs pass/architect decision |
| D67-A9 #4 / TD-207 | Update pre-V migration names in A–D design appendices | **candidate** | historical design-document wording; future docs pass |
| D67-A9 #5 / TD-208 | Replace historical `tools/gate_loop.py` reference in `AUTONOMY_PLAN.md` | **candidate** | plan-of-record history stays allowlisted |
| D67-A9 #10 / TD-209 | Replace sibling `_load_gate_status_module` file loading with a package/shared loader | **candidate** | tooling/package refactor belongs to a future tooling gate |
| New / TD-210 | Delete or wire `tools/gate_status.py::derive_rows_from_root` (no caller) | **candidate** | public helper deletion vs CLI use needs architect/tooling decision; approval queue not writable |
| New / TD-211 | Refresh D67 doc line anchors (`tools/audit_repo.py` `:816`/`:555` -> actual `:809`/`:548`) | **candidate** | docs line-anchor refresh deferred to docs housekeeping; no `src/` effect |
| New / TD-212 | Fill `SECURITY.md` maintainer-contact placeholder | **candidate** | owner/architect value decision, not a cleaner edit |
| New / TD-213 | Prune/reword post-split `DEAD_REF_ALLOWLIST` entries | **candidate** | `tools/audit_repo.py` is outside the cleaner split write set |
| D67-A9 #6, #9 | BACKLOG allowlisted provenance; pre-submission gates have no merge commits | **no row** | provenance/history notes, not cleanup edits |
| D67-A9 #7, #8 | Closed `TECH_DEBT` dead-path citation; ~1.9k-line register | **resolved by split** | closed rows and historical review log now live in the skip-listed archive |
| Existing candidates | prior open rows | **candidate (unchanged)** | no new approval; refreshed D67-shifted TD-142 and extended TD-193 (`tools/gate_status.py`) only |

## Removed / changed

- **No `src/`, test, tooling/harness, benchmark, dependency, generated-artefact, fixture, thesis/DOCX,
  contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md` change,
  and no deletion/refactor.**
- `docs/engineering/archive/TECH_DEBT-HISTORY.md` (new, `6eb4f06`): created with header
  `# TECH_DEBT history (archived)`, the D67-A6 provenance note and a back-link to
  `../TECH_DEBT.md`; moved all **52 closed rows** (44 `done`, 8 `rejected`) **verbatim** in existing
  ID order with the same six columns, and moved the historical cleanup-review log (X2 through D68)
  there **verbatim**. The archive directory is skip-listed by the dead-ref check.
- `docs/engineering/TECH_DEBT.md` (`6eb4f06`): live register now holds only the **145 open
  `candidate` rows** in existing order, the header/owner/status-values block, a one-line pointer to
  the archive, the Rules, and the cleanup-D67 review. Refreshed active TD-142
  (`tools/audit_repo.py:139-213` -> `:259-333`, `sed` range `135,215p` -> `255,335p`) and extended
  active TD-193 with `tools/gate_status.py`; added new `candidate` rows TD-204..TD-213. No closed row
  was rewritten or deleted (`verbatim move only`).
- `docs/engineering/README.md` (`6eb4f06`): registered `archive/TECH_DEBT-HISTORY.md` in the
  `archive/` row (D67-A6 #4).
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D68 handoff with this cleanup-D67
  review and READY evidence (in the evidence commit above `6eb4f06`).

## Why safe

The diff is docs/register-only: it moves historical records verbatim to a skip-listed archive and
keeps the live register/open-row table plus new candidate rows. No executable source, test,
harness, fixture, schema, prompt, dependency or benchmark artefact changed, so the benchmark stamp
remains valid (`make audit` reports both rows as `benchmark-neutral cleanup since
(tests/imports/deletions)`, no re-stamp or waiver). Verbatim checks confirmed all 52 closed rows and
the review history block (1,651 lines in the archive; 1,647 lines from `Last review:` onward,
byte-identical to the pre-split register) are byte-identical to their originals, and the
live register has no `done`/`rejected` rows and no historical dead-path tokens
(`neighbours_s2.cypher`/`docker_tcp_relay` grep is empty per D67-A6 #5). Nothing was deleted or
refactored, so no approval or revert test for a deletion is required; all judgement calls are
recorded as `candidate`.

## Tests / audit

Run in `.worktrees/chore-d67` after `git merge main` (`Already up to date.`).

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D67`, `Lifecycle: cleanup`, `Branch: chore/d67`, worktree matches, `Contains main: yes` |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `317 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d67-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 115 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1733 passed, 1 xfailed in 8.03s` (`rc=0`; xfail = pre-existing D64-OBS-1/TD-198) |
| `.venv/bin/python -m pytest tests/unit/test_audit_repo.py -q -o addopts="" -p no:cacheprovider` | `21 passed in 0.07s` |
| `make audit` (post-edit tree) | **`audit: 1 fail, 0 warn, 12 info` (`rc=2`)** — sole FAIL `link broken relative link -> ../TECH_DEBT.md docs/engineering/AUDIT_REPORT.md` (auditor-owned report line 72 has Markdown link syntax inside an inline code span; the cleaner is forbidden to edit `AUDIT_REPORT.md`). `INFO dead-ref 1702 path-like tokens checked in 33 docs; 38 allowlisted/historical`; both bench rows `benchmark-neutral cleanup since (tests/imports/deletions)`. At content commit `6eb4f06` the dead-ref line was `1685 … 33 docs; 36 allowlisted/historical` (the answers narrative adds scanned tokens). |
| `.venv/bin/python tools/gate_status.py --check` | `gate-status: README block matches 105 closed gates` (`rc=0`) |
| `git diff --check` | clean (`rc=0`) |

## Blocked — audit gate result on the final tree

Round 159's two docs-only findings are remediated in this commit (`Gate: cleanup-D67`, corrected
archive line count, and the dead-ref figure quoted with its commit provenance). The final-tree
`make audit` cannot reach 0 fail without editing the auditor-owned `docs/engineering/AUDIT_REPORT.md`:
its line 72 contains Markdown link syntax inside an inline code span, which
`tools/audit_repo.py::check_links` (pattern at lines 94-107) parses as a broken relative link
`../TECH_DEBT.md` (resolved from `docs/engineering/`). The audit report says no tooling or
TECH_DEBT/archive change is required, and the cleaner is forbidden to edit `AUDIT_REPORT.md`,
`TASKS.md` or `BACKLOG.md`, so the report link/check must be handled by the auditor/architect.
Exact missing evidence: a `make audit` run with `0 fail` on the final `chore/d67` tree.

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the dev environment
exports provider keys (TD-203). `vulture`, `deptry` and `pip-audit` are not installed in `.venv` and
the sandbox blocks pypi, so they were not run; `rg` plus AST/source inspection of every
D67-added symbol/helper was used instead. Integration/concurrency were not re-run because no
engine/source/migration file changed (the D67 Round-158 feature audit recorded the Docker-free
suites green and the known Seatbelt loopback restriction for testcontainers).

## Remaining candidates

- New in cleanup-D67 (`candidate`, not changed): TD-204 (stale root README status row), TD-205
  (stale RUN_GUIDE X1 note), TD-206 (ARCHITECTURE plan-of-record paths allowlisted), TD-207
  (design appendices pre-V migration names), TD-208 (AUTONOMY_PLAN `gate_loop.py` reference),
  TD-209 (`_load_gate_status_module` sibling import path), TD-210 (dead
  `gate_status.derive_rows_from_root`), TD-211 (D67 doc line-anchor drift), TD-212 (`SECURITY.md`
  maintainer-contact placeholder), TD-213 (post-split `DEAD_REF_ALLOWLIST` cleanup).
- Existing candidates unchanged apart from D67-shifted TD-142 and TD-193 (`tools/gate_status.py`
  added): TD-008, TD-022, TD-030, TD-032, TD-036, TD-045, TD-046, TD-048, TD-049, TD-056..TD-069
  (as applicable), TD-071..TD-084, TD-086..TD-097, TD-099..TD-103, TD-105..TD-114, TD-115..TD-134,
  TD-136..TD-142, TD-144..TD-156, TD-159..TD-164, TD-166..TD-170, TD-172..TD-174, TD-176, TD-177,
  TD-179..TD-203 (145 prior `candidate` rows, all preserved in the live register).
- `done`/`rejected` rows now archived verbatim in `docs/engineering/archive/TECH_DEBT-HISTORY.md`
  (52 rows: 44 `done`, 8 `rejected`) and not re-opened.

## Handoff

CLEANUP BLOCKED — architect decision required: Round 159 docs-only findings are fixed in the commit
carrying this file on `chore/d67` above `7197551` (cleanup content commit
`6eb4f062f8719333b8ba45f4dedb895b253a407d`). Only the auditor-owned `docs/engineering/AUDIT_REPORT.md:72`
inline-code link keeps `make audit` at 1 fail (missing evidence: 0-fail audit on the final tree);
see the Blocked section for the command, offending report line and exact missing check.

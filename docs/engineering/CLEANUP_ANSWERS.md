# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D81
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d81
Branch: chore/d81
Branch base: 08a3148 (D81 merge record/housekeeping; current main at gate HEAD)
Cleanup commit: 2dc5171db733a4cb6ce96a675229b12e134d8238
Verdict: READY
Benchmark: neutral — no re-stamp (docs/register/archive only)
Waiver: none
```

Gate: **post-merge cleanup of D81** (after the Round-168 feature PASS at `0d31f69`, merge
`563ebb2`). Worktree `.worktrees/chore-d81`, branch `chore/d81`, based on current `main`
(`08a3148`, the D81 merge record/housekeeping with README gate-status block -> 113 closed gates
and the cleanup-D81 worktree header). `bash automation/workflow/gate-root.sh --status` names
`Gate: D81`, `Lifecycle: cleanup`, `Branch: chore/d81`,
`Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d81`, `Contains main: yes`;
`git merge main` before the final checks reported `Already up to date.`.

The merged D81 diff (`563ebb2^1..563ebb2`, 17 files) is the determinism-truth fix:
sorted-then-unique activation dedupe in `src/socius_engine/orchestrator/activation.py`
(`ActivationScheduler.activate`, `fail_closed_plan`, `_default_plan`; TD-198); `batch_ids` added
to the `TickReport.deterministic_digest()` exclude set in
`src/socius_engine/domain/decision.py:655-656` so serial == batched on all 11 golden ticks
(TD-199); TD-200 leftovers cleared (`SESSION = "d64"` deleted, both strict xfails un-xfailed,
xfail reasons removed); the golden fixture and D54 digest pins moved once and disclosed; the D81
manifest pair/base plus mock re-stamp (`13b0c4a`, V6 `mock_restamp`); and the D81 evidence. No
dependency/lockfile, migration, `world/`, thesis/DOCX, prompt-template/S2-contract/Cypher or
contract (`TASKS.md`/`BACKLOG.md`/`README.md`) change.

## Clarification / decisions

The approval-queue write is unavailable in this worktree (`test -w .runtime/approvals` -> not
writable; a blocking `node automation/workflow/approvals.mjs request --role cleaner --blocking
--question "..." --options "keep,fix,defer" --default "defer"` failed with `EPERM: operation not
permitted, open '.../.runtime/approvals/D81.jsonl'`; `approvals.mjs pending` reported
`approvals: none (pending, gate D81)`). No source/comment/test deletion or refactor decision was
therefore recorded or approved, and no ambiguous source/test/tooling edit was made. Deterministic
tools (`ruff check`, `ruff format --check`, `mypy --strict`, `pytest`, `make audit`, `rg`, source
inspection) found no dead D81 imports, unused D81 private helpers or dead D81 tests: the dedupe
drives `active`/`deferred`/`state`/`reasons`/`stats`, the `batch_ids` exclusion feeds
`deterministic_digest()`, every D81 test/import change is used, and both D81 production additions
are exercised by the un-xfailed D64 regressions.

| TD | Question / intent | Decision | Rationale |
|---|---|---|---|
| TD-198 / TD-199 / TD-200 | Rows recorded in cleanup-D64 and resolved by merged D81? | **done — closed and archived** | D81 (`e0b6c08`, merge `563ebb2`, Round 168 PASS) implemented the activation dedupe, the `batch_ids` digest exclusion and the D64 test leftover cleanup; each row carries its commit/test evidence and was moved verbatim in ID order to `archive/TECH_DEBT-HISTORY.md` closed rows |
| New / TD-222 | Fix the stale replay fallback comment at `tick_engine.py:521` ("the digest covers `batch_ids`")? | **candidate** — not changed | D81 Round 168 non-blocking observation / AUDIT_ANSWERS A7 #1; a comment-only `src/` edit would be benchmark-neutral, but no source approval is recorded (approval-queue write denied `EPERM` on D81.jsonl); fix in the next code gate or with explicit architect approval |
| New / TD-223 | Extend the `_AGENTS` Hypothesis strategy in `test_d64_properties_orchestrator.py` to generate duplicate agent keys? | **candidate** — not changed | D81 Round 168 A7 #2; duplicate-key behaviour is pinned by the dedicated INV-ACT-6 regression, and extending the property generator is a test-depth change for a future test/code gate (audit names D83) or explicit approval; approval-queue write denied (`EPERM`) |
| Existing candidates | prior open rows | **candidate (unchanged decisions)** | No new approval; only D81-shifted line refs refreshed in TD-049, TD-095, TD-173 and TD-176 |

## Removed / changed

- **No `src/`, test, tooling/harness, benchmark, dependency, generated-artefact, fixture,
  thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or
  `AUDIT_ANSWERS.md` change, and no source deletion/refactor.**
- `docs/engineering/TECH_DEBT.md` (`2dc5171`): closed **TD-198**, **TD-199** and **TD-200** as
  `done` with D81 commit/test evidence and removed them from the live table; added new candidate
  rows **TD-222** (`src/socius_engine/orchestrator/tick_engine.py:521` — stale replay comment) and
  **TD-223** (`tests/unit/test_d64_properties_orchestrator.py:38,160,191,240,291,345` — unique-only
  `_AGENTS` property strategy); refreshed D81-shifted refs in **TD-049** (`activation.py:251-263`
  -> `:263-276`, evidence `:251-264` -> `:263-276`), **TD-095** (`activation.py:142-167` ->
  `:150-176`, `_default_plan` `:214-221` -> `:226-233`, `sed` range updated), **TD-173**
  (`decision.py:683` -> `:685`) and **TD-176** (`decision.py:678` -> `:680`); moved the
  cleanup-D80 review block verbatim out of the live register. Live table: **155 rows, all
  `candidate`, unique IDs, 0 `done`/`rejected` rows**; archive closed rows: **62** (prior 59 + 3).
- `docs/engineering/archive/TECH_DEBT-HISTORY.md` (`2dc5171`): inserted the three closed D81 rows
  (`TD-198`, `TD-199`, `TD-200`) in ID order with their original text and done evidence; appended
  the cleanup-D80 review block verbatim at the end of the cleanup-review history.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D80 handoff with this cleanup-D81
  review and READY evidence (committed in the answers update above `2dc5171`).

## Why safe

The cleanup diff is docs/register/archive-only: it closes three rows resolved by merged D81,
records two new `candidate` rows with deterministic evidence, refreshes four D81-shifted line
references, and moves the superseded cleanup-D80 review block verbatim to the skip-listed archive.
No executable source, test, harness, fixture, schema, prompt, dependency or benchmark artefact
changed, so the benchmark stamp remains valid (`make audit` reports both bench rows as
`stamped 13b0c4a...; only docs/artefacts changed since`, 0 fail, 0 warn). Scripted checks
confirmed the live table is open-only (155 candidate rows, unique IDs), archive closed rows = 62,
the archived D80 block is byte-identical to the previous live block, the new candidate rows have
well-formed 7-column table rows, and `git diff --check` is clean. Nothing was deleted or
refactored, so no revert test for a deletion is required.

## Tests / audit

Run in `.worktrees/chore-d81` after `git merge main` (`Already up to date.`).

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D81`, `Lifecycle: cleanup`, `Branch: chore/d81`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d81`, worktree matches, `Contains main: yes` (clean after the final commit) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `320 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d81-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 115 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1766 passed in 10.64s` (`rc=0`, 0 xfailed) |
| `make audit` (final tree) | `audit: 0 fail, 0 warn, 12 info` (`rc=0`); dead-ref `1647 path-like tokens checked in 33 docs; 26 allowlisted/historical` (text-sensitive as live docs change; `1650` at the register commit `2dc5171` before this answers file); both bench rows `stamped 13b0c4abd0455bc5db944a2edf4d78cd40a43301; only docs/artefacts changed since`; gate-status README block matches 113 closed gates |
| `bash automation/workflow/check-role-scope.sh cleaner main` | `check-role-scope: OK (cleaner, base=main)`; cleaner-touched files are `docs/engineering/TECH_DEBT.md`, `docs/engineering/archive/TECH_DEBT-HISTORY.md` and `docs/engineering/CLEANUP_ANSWERS.md`, all cleaner-allowed |
| `git diff --check` | clean (`rc=0`) |

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the dev environment
exports provider keys (TD-203). `vulture`, `deptry` and `pip-audit` are not installed in `.venv` and
the sandbox blocks pypi, so they were not run; `rg` plus source inspection of every D81-changed
symbol was used instead. Integration/concurrency were not re-run because no engine, source,
migration or fixture file changed (the D81 Round-168 feature audit recorded those suites green:
integration 209, concurrency 6). The approval-queue write is denied (`test -w .runtime/approvals` ->
not writable; `request` -> `EPERM` on `.runtime/approvals/D81.jsonl`).

## Remaining candidates

- New in cleanup-D81 (`candidate`, not changed): **TD-222** (`tick_engine.py:521` stale replay
  fallback comment about `batch_ids` in the digest), **TD-223** (`test_d64_properties_orchestrator.py`
  `_AGENTS` property strategy still unique-only).
- Existing candidates unchanged apart from the D81-shifted ref refreshes in TD-049, TD-095, TD-173
  and TD-176 (153 prior live rows + 2 new = 155 live `candidate` rows). No prior candidate received
  new approval; TD-198/TD-199/TD-200 were closed by merged D81, not by a cleaner edit.

## Handoff

CLEANUP READY — cleanup commit `2dc5171db733a4cb6ce96a675229b12e134d8238`, with this answers update
in the commit that carries this file on `chore/d81` above `2dc5171`; audit against
`docs/engineering/TECH_DEBT.md`, `docs/engineering/archive/TECH_DEBT-HISTORY.md` and
`docs/engineering/CLEANUP_ANSWERS.md`.

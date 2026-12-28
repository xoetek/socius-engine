# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D96
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d96
Branch: chore/d96
Branch base: main @ 524c9ed (`git merge main` -> Already up to date.)
Cleanup commit: 6303480c983e37dafc7f86989bcdc02a12ab34ab (register/archive); this CLEANUP_ANSWERS.md is the follow-up commit on chore/d96
Verdict: READY
Benchmark: neutral — no re-stamp (register/archive/docs only)
Waiver: none
```

Gate: **post-merge cleanup of D96** (after the Round D96-R2 feature PASS at `11264e8`, merge `bd41147`, merge record `b91918e`, worktree record `524c9ed`). Worktree `.worktrees/chore-d96`, branch `chore/d96`, synced with `main` (`524c9ed`; `git merge main` -> `Already up to date.`). `bash automation/workflow/gate-root.sh --status` reports `Gate: D96`, `Lifecycle: cleanup`, `Branch: chore/d96`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d96`, `Contains main: yes`.

The merged D96 diff (`bd41147^1..bd41147`, 25 files, +2183/−659) is the calendar, clock and day/night-cycle gate: pure derived calendar/night/age helpers, `ClockConfig`/`ClockView`/`clock_for`, validated `days_per_year`/`night_start_hour`/`night_end_hour` settings/env/`.env`/CLI/factory/session/rewind plumbing, digest-excluded `TickReport` clock fields and `WorldStateSnapshot` clock fields, 13 `api.__all__` exports and `API.md` docs, 6 test files (new `tests/unit/test_d96_calendar.py`), and the manifest pair + value-identical mock re-stamp (`benchmarks/results/**`), plus `AUDIT_ANSWERS.md`/`AUDIT_REPORT.md`. No dependency/lockfile, migration, `world/`, `scenarios/`, thesis/DOCX, `benchmarks/harness/`, `tools/` or contract (`TASKS.md`/`BACKLOG.md`/`README.md`) change in the feature diff.

## Clarification / decisions

The deterministic review found that every D96-added or changed `src/` symbol is live or test-pinned (`ruff check`/`mypy --strict` clean; `rg`/AST inspection of every added symbol) and identified five D96 cleanup candidates plus the D96-affected prior rows below. **The approval-queue write is denied in this worktree** — `test -w .runtime/approvals` -> not writable; `node automation/workflow/approvals.mjs request --role cleaner --blocking ...` -> `Error: EPERM: operation not permitted, open '/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D96.jsonl'` (same constraint as cleanup-D37/D47/D53..D58/D62/D68/D73/D78/D80/D81/D93/D94/D95). Therefore **no ambiguous deletion or refactor was attempted**: every new question below is recorded as `candidate` in `docs/engineering/TECH_DEBT.md` and needs an architect answer via the queue when writable. The cleaner asked the architect via the queue before any ambiguous edit and no answer could be recorded (`EPERM`).

| TD | Question / intent (architect decision needed) | Decision | Rationale |
|---|---|---|---|
| TD-301 | Align `Settings` clock field defaults (`days_per_year=20`, `night_start_hour=21`, `night_end_hour=5`) with the `domain.day_clock` constants (`DAYS_PER_YEAR`/`NIGHT_START_HOUR`/`NIGHT_END_HOUR`) or document fixed defaults? | **candidate (not changed)** | Value-equal today; using shared constants is a source refactor and the approval-queue write is denied (`EPERM`). Same class as TD-064. |
| TD-302 | Consolidate the repeated calendar/night-window validation across `Settings` validators, `create_engine`, `socius run` and `TickEngine.__init__`? | **candidate (not changed)** | Three-layer fail-closed validation is intentional hardening (same class as TD-094/TD-110); sharing one validator is a source refactor needing approval. |
| TD-303 | Should `WorldStateSnapshot` share clock defaults with `ClockView`, and should `TraceView.world_state()` persist the full `ClockConfig` on the trace instead of assuming the default calendar/night window when `clock_config` is omitted? | **candidate (not changed)** | API/schema decision; D96 audit non-blocking observation and D96-D4 document the explicit-`clock_config` requirement. Carrying the config is behavioural/API work. |
| TD-304 | Replace `clock_for`'s per-helper revalidation/recomputation with a single pass over the validated `ClockConfig`? | **candidate (not changed)** | Pure-helper cost is small and tests pin equality; single-pass derivation is a source refactor needing approval. |
| TD-305 | Share the eight clock fields/comments across `ClockView`/`TickReport`/`WorldStateSnapshot` or trim the repeated per-field digest comments? | **candidate (not changed)** | A shared model/mixin changes report/view/API surface; comment trimming/source consolidation needs approval. |
| TD-105 | D96 consolidated/renamed the env sources to `_IntEnvSource`/`_IntDotEnvSource` for all four integer clock fields — does the remaining duplicated `prepare_field_value`/private `_init_state` forwarding stay a candidate? | **candidate (updated, not changed)** | D96 removed the per-field `ticks_per_day` duplication but kept the shared duplicated pair; the private-hook refactor still needs a future config code gate. |
| TD-107 | D96 added `ClockConfig`/`ClockView`/`clock_for` — does the central value-object row narrow to parameter threading? | **candidate (updated, not changed)** | D96 centralises derivation; constructors/helpers still thread three calendar params + `ticks_per_day`; row notes the narrowed residual (also TD-304). |
| Existing candidates | prior open rows | **candidate (unchanged decisions)** | Cleanup-D96 provides no new approval for any prior candidate. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md` (`6303480`):
  - Registered **TD-301..TD-305** as `candidate` (all not changed; approval queue unwritable `EPERM`).
  - Updated D96-affected evidence: **TD-105** (`_IntEnvSource`/`_IntDotEnvSource`, settings lines, test pin range), **TD-107** (`ClockConfig`/`ClockView`/`clock_for` partial centralisation), **TD-048**/**TD-149**/**TD-220**/**TD-280** (`day_clock.py` refs and bare clause refs), **TD-240** (deadline-check bare ref and stale sed evidence corrected to current `step`/`run_tick` and commit/dispatch blocks).
  - Refreshed D96-shifted line/sed refs in 48 active candidate rows (exact old -> new list in the cleanup-D96 review section), including engine/view/run/settings/day_clock/decision/tick_engine/API.md and the affected tests; historical `Dxx-shifted from` chains were left as recorded and the pre-existing stale beyond-EOF TD-127 `tick_engine.py:1178-1203` was left unrepaired (`tick_engine.py` is now 792 lines).
  - Moved the cleanup-D95 review block verbatim from the live register to the archive in a `## D95 review (cleanup of merged D95 — archived by cleanup-D96)` section and appended the cleanup-D96 review section. Live table: **209 rows** = **204 `candidate`** + 3 `closed-by-note` + 2 `done`; archive closed rows **90**.
- `docs/engineering/archive/TECH_DEBT-HISTORY.md` (`6303480`): appended the cleanup-D95 review block verbatim under the new heading.
- `docs/engineering/CLEANUP_ANSWERS.md`: this cleanup-D96 handoff (follow-up commit on `chore/d96` above `6303480`).
- **No `src/`, test, tooling/harness, benchmark, dependency, generated-artefact, fixture, thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md` change, and no source deletion/refactor or public API/schema change.**

## Why safe

- The cleanup diff is docs/register/archive-only; `make audit` reports both bench rows `stamped 08bc4f52b6e81cb4059f335029df3704c02c78df; benchmark-neutral cleanup since (tests/imports/deletions) benchmarks/results/{summary,ablations/summary}.csv` — benchmark-neutral, no re-stamp needed.
- No production symbol, test, query or harness behaviour changed; no candidate was deleted or refactored without approval (approval queue unwritable — `EPERM` on `.runtime/approvals/D96.jsonl`).
- D96 additions were checked with `rg`/AST inspection and the full suite: helpers/`ClockConfig`/`ClockView`/`clock_for` feed `TickEngine`/`WorldStateSnapshot`/exports/tests; settings env decoding/validators feed setup; factory/CLI/session/rewind validation is pinned; all eight clock fields are populated and pinned; no dead D96 import, unused private helper or dead D96 test was found beyond the recorded candidates.
- Register edits preserve history: the removed D94/D95 review blocks remain in `docs/engineering/archive/TECH_DEBT-HISTORY.md`, closed rows were untouched (no closures), and prior candidate decisions were not promoted.

## Tests / audit

Run in `.worktrees/chore-d96` (branch `chore/d96`, base `main` @ `524c9ed`; `git merge main` -> `Already up to date.`), after the register/archive edits:

- `bash automation/workflow/gate-root.sh --status` -> `Gate: D96`, `Lifecycle: cleanup`, `Branch: chore/d96`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d96`, `Contains main: yes`, `Clean: yes` before the commit.
- `.venv/bin/ruff check .` -> `All checks passed!`
- `.venv/bin/ruff format --check .` -> `347 files already formatted`
- `MYPY_CACHE_DIR=/tmp/chore-d96-mypy .venv/bin/mypy --strict src/socius_engine` -> `Success: no issues found in 116 source files`
- `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` -> `2306 passed, 1 skipped in 22.28s` (the named loopback-bind skip).
- `make audit` -> `audit: 0 fail, 0 warn, 12 info` (bench rows `stamped 08bc4f52b6e81cb4059f335029df3704c02c78df; benchmark-neutral cleanup since (tests/imports/deletions)`; dead-ref `1761 path-like tokens checked in 33 docs; 26 allowlisted/historical`; gate-status `README gate-status block matches 137 closed gates`).
- `bash automation/workflow/check-role-scope.sh cleaner main` -> `check-role-scope: OK (cleaner, base=main)`; `git diff --check` clean.
- `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi, so they were not run; `rg`/AST inspection of every D96-added or changed symbol was used instead.
- Integration/concurrency suites were not re-run in cleanup (docs/register/archive-only diff; no `src/` or test change).

## Remaining candidates

- New D96 candidates: **TD-301..TD-305** (see table above; all `candidate`, awaiting an architect decision via the approval queue when writable).
- D96-affected prior candidates: **TD-105** (env source rename/generalisation), **TD-107** (ClockConfig/ClockView partial centralisation), **TD-048**/**TD-149**/**TD-220**/**TD-280** (day_clock line shifts), **TD-240** (deadline-check/sed refs), plus all other open `candidate` rows (TD-008..TD-300 not resolved here).

## Handoff

CLEANUP READY — commit `6303480c983e37dafc7f86989bcdc02a12ab34ab` (cleanup-D96 register/archive commit on `chore/d96`; this `CLEANUP_ANSWERS.md` handoff is the follow-up commit on `chore/d96`). Auditor: audit against `TECH_DEBT.md` and this file. Architect/human: answer the TD-301..TD-305 candidates and confirm TD-105/TD-107 wording when the approval queue is writable; no `src/`/test change was made and no merge or push was performed by the cleaner.

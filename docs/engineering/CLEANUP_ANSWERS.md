# CLEANUP_ANSWERS

Gate: cleanup-D98
Verdict: READY

## Status

```text
Gate: cleanup-D98
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d98
Branch: chore/d98
Branch base: main @ c3707f4 (after `git merge main` -> Already up to date.; contains main c3707f4)
Cleanup commit: e77aa1aa85934e593cd9210b091ba9d4159e3e8e (TECH_DEBT register/archive only); this CLEANUP_ANSWERS handoff commit is the branch HEAD above it
Benchmark: neutral — no re-stamp (docs/register/archive only)
Waiver: none
```

Gate: **post-merge cleanup of D98** (after the Round D98-R1 feature PASS at `f99e3e4`, merge `f559a6d`, merge record `60f022b`; worktree `.worktrees/chore-d98`, branch `chore/d98`). The merged D98 diff (`f559a6d^1..f559a6d`, 37 files, +2536/−660) is the old-age death and memory gate: pure `old_age_death` hazard table keyed on `(seed, day, agent_key)`, `Agent.died_tick`, `EventKind.DEATH`, `E_AGENT_DEAD`, `WriteActionKind` `"death"`, the single engine-driven `T28_death.cypher` commit, `orchestrator/tick_deaths.py` death pass in the arrival-pass slot, static-roster `_living_agents()` exclusions, validator actor+target refusals + writer backstop + bound-player receipt, `C17`/`C18` checks, mock re-stamp (`benchmarks/results/**`), tests and `AUDIT_ANSWERS.md`/`AUDIT_REPORT.md`. No dependency/lockfile, migration, `examples/`, thesis/DOCX, `benchmarks/harness/`, `tools/` or contract (`TASKS.md`/`BACKLOG.md`/`README.md`) change in the feature diff.

## Clarification / decisions

Deterministic review (`ruff`, `ruff format --check`, `mypy --strict`, clean-env pytest `tests/unit tests/contract tests/e2e`, `make audit`, `gate-root.sh --status`, `check-role-scope.sh cleaner main`, `git diff --check`, and `rg`/AST inspection of every D98-added or changed symbol) found every D98-added or changed `src/` symbol live or test-pinned. No genuinely dead D98 import, unused private helper or dead D98 test was found beyond the candidates below. `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi, so they were not run.

**The approval-queue write is denied in this worktree** — `test -w .runtime/approvals` -> not writable; `node automation/workflow/approvals.mjs request --role cleaner --blocking ...` -> `Error: EPERM: operation not permitted, open '/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D98.jsonl'` (same constraint as cleanup-D37/D47/D53..D58/D62/D68/D73/D78/D80/D81/D93..D97). Therefore **no ambiguous deletion or refactor was attempted**: every new question below is recorded as `candidate` in `docs/engineering/TECH_DEBT.md` and needs an architect answer via the queue when writable. The cleaner asked the architect via the queue before any ambiguous edit and no answer could be recorded (`EPERM`).

| TD | Question / intent (architect decision needed) | Decision | Rationale |
|---|---|---|---|
| TD-311 | Delete/rewrite the tautological self-comparison assertion `old_age_death(42, 0, "marta", -36000) == old_age_death(42, 0, "marta", -36000)` in `tests/unit/test_d98_old_age_death.py:147` (both calls use the same age and key)? | **candidate (not changed)** | Test-only dead assertion; deleting/rewriting a test is a judgement call and the approval-queue write is denied (`EPERM`). |
| TD-312 | Replace the C17/C18 Cypher source-text substring assertions in `tests/unit/test_d98_old_age_death.py:522-537` with behavioural/parsed assertions? | **candidate (not changed)** | Test-depth/brittleness improvement (same class as TD-099/TD-310), not a cleanup deletion; needs a future test/code gate. |
| TD-313 | Deduplicate the death summary default `"umiera z powodu starosci"` between `tick_deaths.DEATH_SUMMARY` and `Writer._death_params` (`writer.py:497`) and cover/trim the untested default/validation branches (`writer.py:493-516`)? | **candidate (not changed)** | Value-equal today; sharing a default across `graph`/`orchestrator` or changing private validation is a source edit/refactor needing approval (`EPERM`). |
| TD-314 | Remove or keep the defensive dead-status/`died_tick` skip inside `_character_tick` (`tick_world.py:190-192`) after `_living_agents()` already excludes `_dead_agents`? | **candidate (not changed)** | Always-redundant in the normal flow (same defensive-guard class as TD-095/TD-111), but deleting it changes custom/out-of-order behaviour and is a source edit needing approval (`EPERM`). |
| Existing candidates | prior open rows | **candidate (unchanged decisions)** | Cleanup-D98 provides no new approval for any prior candidate. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md` (`e77aa1a`):
  - Registered **TD-311..TD-314** as `candidate` (all not changed; approval queue unwritable `EPERM`).
  - Updated D98-affected rows: **TD-060** now lists the sixth D98 `_death_gatekeeper` helper (`tick_deaths.py:152-159`) and refreshed five helpers' refs; **TD-307** now records the D98 `Agent._died_tick` bool/int validator duplicate (`models.py:110-117`).
  - Refreshed D98-shifted current line/sed refs in active candidate rows from the D98 delta `f559a6d^1..f559a6d`: **TD-046**, **TD-048**, **TD-057**, **TD-060**, **TD-062**, **TD-063**, **TD-074**, **TD-075**, **TD-076**, **TD-077**, **TD-094**, **TD-103**, **TD-106**, **TD-127**, **TD-129**, **TD-130**, **TD-133**, **TD-185**, **TD-186**, **TD-187**, **TD-188**, **TD-189**, **TD-191**, **TD-240**, **TD-251**, **TD-262**, **TD-267**, **TD-271**, **TD-277**, **TD-288**, **TD-292**, **TD-295**, **TD-302**, **TD-305**, **TD-307** (exact old -> new in the register D98 review section).
  - Moved the cleanup-D97 review block verbatim from the live register to `docs/engineering/archive/TECH_DEBT-HISTORY.md` and appended the cleanup-D98 review section. Live table: **218 rows** = **213 `candidate`** + 3 `closed-by-note` + 2 `done`; archive closed rows **90**.
- `docs/engineering/archive/TECH_DEBT-HISTORY.md` (`e77aa1a`): appended the cleanup-D97 review block verbatim.
- `docs/engineering/CLEANUP_ANSWERS.md`: this cleanup-D98 handoff (follow-up commit on `chore/d98` above `e77aa1a`).
- **No `src/`, test, tooling/harness, benchmark, dependency, generated-artefact, fixture, thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md` change, and no source deletion/refactor or public API/schema change.**

## Why safe

- The cleanup diff is docs/register/archive-only; `make audit` reports both bench rows `stamped 75572f83870756902475a7c04897949f7946b391; only docs/artefacts changed since benchmarks/results/{summary,ablations/summary}.csv` — benchmark-neutral, no re-stamp needed (`git diff --name-only c3707f4..HEAD -- src tests benchmarks/harness` is empty).
- No production symbol, test, query or harness behaviour changed; no candidate was deleted or refactored without approval (approval queue unwritable — `EPERM` on `.runtime/approvals/D98.jsonl`).
- D98 additions were checked with `rg`/AST inspection and the full fast suite: `old_age_death`/`HAZARD_TABLE` feed `tick_deaths` and tests; `died_tick`/`EventKind.DEATH`/`E_AGENT_DEAD`/`WriteActionKind` `"death"` feed models/errors/writer/validator/receipts; `T28_death` + `_death_params` + `_guard_agent_alive` feed the death commit/backstop; `C17`/`C18` feed `CHECK_QUERIES`/`CHECKS`/`RULES`; `DEATH_TURN_NAMESPACE`/`DEATH_LEASE_OWNER` feed the death pass and public re-exports; `_living_agents`/`_dead_agents` feed exclusions. No dead D98 import, unused private helper or dead D98 test was found beyond the recorded candidates.
- Register/archive edits preserve history: the removed D97 review block remains verbatim in `docs/engineering/archive/TECH_DEBT-HISTORY.md`, closed rows were untouched, and prior candidate decisions were not promoted.

## Tests / audit

Run in `.worktrees/chore-d98` (branch `chore/d98`, base `main` @ `c3707f4`; `git merge main` -> `Already up to date.`):

- `bash automation/workflow/gate-root.sh --status` -> `Gate: D98`, `Lifecycle: cleanup`, `Branch: chore/d98`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d98`, `Contains main: yes`.
- `.venv/bin/ruff check .` -> `All checks passed!`
- `.venv/bin/ruff format --check .` -> `354 files already formatted`
- `MYPY_CACHE_DIR=/tmp/chore-d98-mypy .venv/bin/mypy --strict src/socius_engine` -> `Success: no issues found in 118 source files`
- `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY -u DEEPSEEK_API_KEY -u OPENAI_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` -> `2354 passed, 1 skipped in 26.36s` (the named loopback-bind skip; baseline run before the register edits `2354 passed, 1 skipped in 29.99s`).
- `make audit` (re-run after the register/archive edits and the `1842` dead-ref count fill) -> `audit: 0 fail, 0 warn, 12 info` (both bench rows `stamped 75572f83870756902475a7c04897949f7946b391; only docs/artefacts changed since benchmarks/results/{summary,ablations/summary}.csv`; dead-ref `1842 path-like tokens checked in 33 docs; 26 allowlisted/historical`; gate-status `README gate-status block matches 142 closed gates`).
- `bash automation/workflow/check-role-scope.sh cleaner main` -> `check-role-scope: OK (cleaner, base=main)`; `git diff --check` clean.
- `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi, so they were not run; `rg`/AST inspection of every D98-added or changed symbol was used instead.
- Integration/concurrency suites were not re-run in cleanup (docs/register/archive-only diff; no `src/` or test change).

## Remaining candidates

- New D98 candidates: **TD-311..TD-314** (see table above; all `candidate`, awaiting an architect decision via the approval queue when writable).
- D98-affected prior candidates: refreshed refs/notes listed above; all other open `candidate` rows (not resolved here) remain unchanged candidates.
- Pre-existing stale-beyond-EOF references noted in earlier reviews remain unrepaired.

## Handoff

CLEANUP READY — cleanup commit `e77aa1aa85934e593cd9210b091ba9d4159e3e8e` on `chore/d98` (TECH_DEBT register/archive) plus this `CLEANUP_ANSWERS.md` handoff commit at branch HEAD; auditor: audit against `TECH_DEBT.md` and this file. Architect/human: answer the TD-311..TD-314 candidates when the approval queue is writable; no `src/`/test change was made and no merge or push was performed by the cleaner.

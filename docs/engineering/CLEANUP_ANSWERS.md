# CLEANUP_ANSWERS

Gate: cleanup-D97
Verdict: READY

## Status

```text
Gate: cleanup-D97
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d97
Branch: chore/d97
Branch base: main @ 4bd2243 (after `git merge main` -> Already up to date.; contains main 4bd2243)
Cleanup commit: b504d251e138fd7c9cd3fe5d7633f7fbe89def0e (API.md/TECH_DEBT.md/archive); cleanup-D97-R1 remediation: a81ff14f0bf34a18f2713f444764b53ca636c60d; this final CLEANUP_ANSWERS.md handoff/verification commit is on chore/d97 after that
Verdict note: READY — cleanup-D97-R1 PARTIAL remediated (docs-only stale quoted audit count fixed) and re-verified on a81ff14
Benchmark: neutral — no re-stamp (docs/register/archive only)
Waiver: none
```

Gate: **post-merge cleanup of D97** (after the Round D97-R2 feature PASS at `b0ac82e`, merge `e29cfa2`, merge record `0099b44`; worktree `.worktrees/chore-d97`, branch `chore/d97`). The merged D97 diff (`e29cfa2^1..e29cfa2`, 52 files, +9915/−757) is the age, gender and life-stage gate: closed `Gender` enum + required `birth_tick` on `AgentSeed`/`Agent`/seed template, worldgen third RNG stream + regenerated `scenarios/scale-20.json`, demo fixture lifecycle values, derived age/stage rendering in the day header (`godzina`/`noc`) and `AGENT` line (`plec`/`wiek`/`etap`), pure circadian energy rule, `C16_agent_lifecycle`/`INV-17`, the manifest `pair_required` pair + mock re-stamp (`benchmarks/results/**`), tests, and `AUDIT_ANSWERS.md`/`AUDIT_REPORT.md`. No dependency/lockfile, migration, `examples/`, thesis/DOCX, `benchmarks/harness/`, `tools/` or contract (`TASKS.md`/`BACKLOG.md`/`README.md`) change in the feature diff.

## Clarification / decisions

Deterministic review (`ruff`, `ruff format --check`, `mypy --strict`, clean-env pytest, `make audit`, `gate-root.sh --status`, `check-role-scope.sh`, `git diff --check`, and `rg`/AST inspection of every D97-added or changed symbol) found every D97-added or changed `src/` symbol live or test-pinned. No genuinely dead D97 import/helper/test was found beyond the candidates below. `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi, so they were not run.

**The approval-queue write is denied in this worktree** — `test -w .runtime/approvals` -> not writable; `node automation/workflow/approvals.mjs request --role cleaner --blocking ...` -> `Error: EPERM: operation not permitted, open '/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D97.jsonl'` (same constraint as cleanup-D37/D47/D53..D58/D62/D68/D73/D78/D80/D81/D93/D94/D95/D96). Therefore **no ambiguous deletion or refactor was attempted**: every new question below is recorded as `candidate` in `docs/engineering/TECH_DEBT.md` and needs an architect answer via the queue when writable. The cleaner asked the architect via the queue before any ambiguous edit and no answer could be recorded (`EPERM`).

| TD | Question / intent (architect decision needed) | Decision | Rationale |
|---|---|---|---|
| TD-307 | Deduplicate the verbatim `birth_tick` bool/int validator in `domain/models.py:101-106`, `domain/ontology.py:137-142` and the same guard in `domain/day_clock.py:269-270`? | **candidate (not changed)** | Value-equal today; sharing one validator across the pydantic models and `day_clock` is a source refactor and the approval-queue write is denied (`EPERM`). |
| TD-308 | Should generated `birth_tick` values stay calibrated to the default 20/20 clock when a fixture is run with custom `--ticks-per-day`/`--days-per-year` (rendering then yields different ages/stages), or be documented/reinterpreted? | **candidate (not changed)** | Behaviour/contract decision, not a cleanup edit; default 20/20 is exact and pinned by `test_d97_age_gender_lifecycle.py`. |
| TD-309 | Keep or trim the new test-pinned-only `ContextBuilder.days_per_year`/`night_start_hour`/`night_end_hour` properties (`context_builder.py:196-209`)? | **candidate (not changed)** | Public builder convenience surface; removal is an interface/test decision needing approval. |
| TD-310 | Replace the D97 source-text assertions in `tests/unit/test_d97_age_gender_lifecycle.py:111-119,470-478` (`_NODE_TEMPLATES` string checks and static C16 query-text checks) with behavioural/parsed assertions? | **candidate (not changed)** | Test-depth/brittleness improvement (same class as TD-099), not a cleanup deletion; needs a future test/code gate. |
| Existing candidates | prior open rows | **candidate (unchanged decisions)** | Cleanup-D97 provides no new approval for any prior candidate. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md` (`b504d25`):
  - Registered **TD-307..TD-310** as `candidate` (all not changed; approval queue unwritable `EPERM`).
  - Updated D97-affected evidence/prose: **TD-107** (D97 threads calendar/night-window values into `ContextBuilder`; refs refreshed), **TD-302** (adds the D97 `ContextBuilder.__init__` validation layer and refs), **TD-105** (`test_d57_clock_granularity.py` range), plus shifted current line/sed refs in **TD-048**, **TD-060**, **TD-064**, **TD-103**, **TD-106**, **TD-108**, **TD-125**, **TD-127**, **TD-134**, **TD-149**, **TD-150**, **TD-153**, **TD-159**, **TD-163**, **TD-164**, **TD-172**, **TD-176**, **TD-177**, **TD-192**, **TD-218**, **TD-220**, **TD-221**, **TD-233**, **TD-235**, **TD-274**, **TD-280**, **TD-283**, **TD-284**, **TD-291**, **TD-296**, **TD-300**, **TD-304**, **TD-305** from the D97 delta `e29cfa2^1..e29cfa2`. Also fixed the previously stale bare TD-280 refs (`:351` -> `:597`, `:410-411` -> `:416-417`, `:495,504,509` -> `:501,510,515`).
  - Corrected pre-existing stale `API.md` line refs in **TD-117**, **TD-119**, **TD-122**, **TD-123**, **TD-124**, **TD-133**, **TD-138** to current post-edit sections.
  - Moved the cleanup-D96 review block verbatim from the live register to `docs/engineering/archive/TECH_DEBT-HISTORY.md` and appended the cleanup-D97 review section. Live table: **214 rows** = **209 `candidate`** + 3 `closed-by-note` + 2 `done`; archive closed rows **90**.
- `docs/engineering/archive/TECH_DEBT-HISTORY.md` (`b504d25`): appended the cleanup-D96 review block verbatim under `## D96 review (cleanup of merged D96 — archived by cleanup-D97)`.
- `docs/engineering/API.md` (`b504d25`, lines 364-366): replaced the stale D96 sentence "No prompt text changed (the rendered `DZIEN` line stays day + phase only)" with the D97-accurate note that D97 later extended the rendered `DZIEN` line with `godzina`/`noc` and the `AGENT` line with `plec`/`wiek`/`etap` (explicitly assigned to cleanup by the D97-R2 audit).
- `docs/engineering/CLEANUP_ANSWERS.md`: this cleanup-D97 handoff (follow-up commits on `chore/d97` above `b504d25`: handoff `ec10908`, remediation `a81ff14`, and this final verification/handoff commit), refreshed for the cleanup-D97-R1 remediation and final tool/test/audit re-run.
- **cleanup-D97-R1 remediation (docs-only, `TECH_DEBT.md:251`):** replaced the stale quoted dead-ref count `1808 path-like tokens checked in 33 docs; 30 allowlisted/historical` in the cleanup-D97 review block with the exact `make audit` output on the remediated tree (`1819 path-like tokens checked in 33 docs; 26 allowlisted/historical`), as required by `AUDIT_REPORT.md` (No other blocker; no source, test, decision, candidate or ref-refresh change).
- **No `src/`, test, tooling/harness, benchmark, dependency, generated-artefact, fixture, thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md` change, and no source deletion/refactor or public API/schema change.**

## Why safe

- The cleanup diff is docs/register/archive-only; `make audit` reports both bench rows `stamped f47806b5d3134c741ff6a99b1b92fc5d0fbb6ada; only docs/artefacts changed since benchmarks/results/{summary,ablations/summary}.csv` — benchmark-neutral, no re-stamp needed (`git diff --name-only f47806b..HEAD -- src tests benchmarks/harness` is empty).
- No production symbol, test, query or harness behaviour changed; no candidate was deleted or refactored without approval (approval queue unwritable — `EPERM` on `.runtime/approvals/D97.jsonl`).
- D97 additions were checked with `rg`/AST inspection and the full unit/contract/e2e suite: `Gender`/fields/seed template feed seeding, C16 and prompt rendering; `age_days`/`life_stage_for`/`hour_of_day`/`is_night` feed header/`AGENT` rendering; `is_night` feeds `character_tick`; worldgen third stream feeds fixtures; C16 registration feeds `CHECK_QUERIES`/`RULES`/`CHECKS`. No dead D97 import, unused private helper or dead D97 test was found beyond the recorded candidates.
- Register/archive edits preserve history: the removed D96 review block remains verbatim in `docs/engineering/archive/TECH_DEBT-HISTORY.md`, closed rows were untouched, and prior candidate decisions were not promoted. The `API.md` edit is a stale-doc wording correction only, explicitly assigned by the D97 audit; it adds no executable behaviour and changes no benchmark or prompt bytes.

## Tests / audit

Run in `.worktrees/chore-d97` (branch `chore/d97`, base `main` @ `4bd2243`; `git merge main` -> `Already up to date.`), after the register/archive/API edits and again after the cleanup-D97-R1 remediation:

- `bash automation/workflow/gate-root.sh --status` -> `Gate: D97`, `Lifecycle: cleanup`, `Branch: chore/d97`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d97`, `Contains main: yes`.
- `.venv/bin/ruff check .` -> `All checks passed!`
- `.venv/bin/ruff format --check .` -> `350 files already formatted`
- `MYPY_CACHE_DIR=/tmp/chore-d97-mypy .venv/bin/mypy --strict src/socius_engine` -> `Success: no issues found in 116 source files`
- `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` -> `2338 passed, 1 skipped in 25.90s` (the named loopback-bind skip; re-run after the remediation).
- `make audit` (re-run after the cleanup-D97-R1 remediation and current handoff edit) -> `audit: 0 fail, 0 warn, 12 info` (both bench rows `stamped f47806b5d3134c741ff6a99b1b92fc5d0fbb6ada; only docs/artefacts changed since benchmarks/results/{summary,ablations/summary}.csv`; dead-ref `1819 path-like tokens checked in 33 docs; 26 allowlisted/historical`; gate-status `README gate-status block matches 140 closed gates`).
- `bash automation/workflow/check-role-scope.sh cleaner main` passed at `b504d25`; on the remediation tree it reports only the auditor's `docs/engineering/AUDIT_REPORT.md` (committed on `chore/d97` after `main`, not a cleaner edit); `git diff --check` clean.
- `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi, so they were not run; `rg`/AST inspection of every D97-added or changed symbol was used instead.
- Integration/concurrency suites were not re-run in cleanup (docs/register/archive-only diff; no `src/` or test change).

## Remaining candidates

- New D97 candidates: **TD-307..TD-310** (see table above; all `candidate`, awaiting an architect decision via the approval queue when writable).
- D97-affected prior candidates: refreshed refs/notes listed above; all other open `candidate` rows (TD-008..TD-306 not resolved here) remain unchanged candidates.
- Pre-existing stale-beyond-EOF references noted in earlier reviews remain unrepaired.

## Handoff

CLEANUP READY — cleanup-D97-R1 remediation commit `a81ff14f0bf34a18f2713f444764b53ca636c60d` on `chore/d97` above `ec10908` (cleanup-D97 API/register/archive commit `b504d251e138fd7c9cd3fe5d7633f7fbe89def0e`; this final `CLEANUP_ANSWERS.md` handoff/verification is the follow-up commit on `chore/d97`), fixing the only PARTIAL blocker in `AUDIT_REPORT.md` (stale `make audit` count quote in `TECH_DEBT.md:251`). Auditor: audit against `TECH_DEBT.md` and this file. Architect/human: answer the TD-307..TD-310 candidates when the approval queue is writable; no `src/`/test change was made and no merge or push was performed by the cleaner.

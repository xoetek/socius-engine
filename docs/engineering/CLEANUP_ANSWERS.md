# CLEANUP_ANSWERS

Gate: cleanup-D99
Verdict: READY

## Status

```text
Gate: cleanup-D99
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d99
Branch: chore/d99
Branch base: main @ bedae91 (after `git merge main` -> Already up to date.; contains main bedae91)
Cleanup commit: e431b177b70f5aad267cbf83aa865c5b62474665 (TECH_DEBT register/archive only); this CLEANUP_ANSWERS handoff commit is the branch HEAD above it
Benchmark: neutral — no re-stamp (docs/register/archive only)
Waiver: none
```

Gate: **post-merge cleanup of D99** (after the Round D99-R1 feature PASS at `74b6bfc`, merge `58b0e4c`, merge record `3aa94c4`; worktree `.worktrees/chore-d99`, branch `chore/d99`). The merged D99 diff (`58b0e4c^1..58b0e4c`, 50 files, +11838/−697) is the romance/courtship gate: `PROPOSE`/`ACCEPT`/`DECLINE_PARTNERSHIP` action models and envelope/executor wiring, `T30_propose_partnership`/`T29_partner`/`T31_decline_partnership` write templates, the Event-derived `COURTSHIP_WINDOW_TICKS` pending-proposal helper, three-layer eligibility gates with `E_COURTSHIP_INELIGIBLE`/`E_NO_PROPOSAL`, `PARTNER` in `HOP1_TYPES`/`TYPE_RANK` and prompt/hint/affordance surfaces, `C19_partner`/INV-20 with dead-partner exclusivity scope, `pair_required` recorded pair + mock re-stamp (`benchmarks/results/**`), tests, and `API.md`/`AUDIT_ANSWERS.md`/`AUDIT_REPORT.md`. No dependency/lockfile, migration, `examples/`, `world/`, `scenarios/`, thesis/DOCX, `benchmarks/harness/`, `tools/` or contract (`TASKS.md`/`BACKLOG.md`/`README.md`) change in the feature diff.

## Clarification / decisions

Deterministic review (`ruff`, `ruff format --check`, `mypy --strict`, clean-env pytest `tests/unit tests/contract tests/e2e`, `make audit`, `gate-root.sh --status`, `check-role-scope.sh cleaner main`, `git diff --check`, and `rg`/AST inspection of every D99-added or changed symbol) found every D99-added or changed `src/` symbol live or test-pinned. No genuinely dead D99 import, unused private helper or dead D99 test was found beyond the candidates below. `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi, so they were not run.

**The approval-queue write is denied in this worktree** — `test -w .runtime/approvals` -> not writable; `node automation/workflow/approvals.mjs request --role cleaner --blocking ...` -> `Error: EPERM: operation not permitted, open '/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D99.jsonl'` (same constraint as cleanup-D37/D47/D53..D58/D62/D68/D73/D78/D80/D81/D93..D98). Therefore **no ambiguous deletion or refactor was attempted**: every new question below is recorded as `candidate` in `docs/engineering/TECH_DEBT.md` and needs an architect answer via the queue when writable. The cleaner asked the architect via the queue before any ambiguous edit and no answer could be recorded (`EPERM`).

| TD | Question / intent (architect decision needed) | Decision | Rationale |
|---|---|---|---|
| TD-315 | Thread the configurable D57/D96 clock (`ticks_per_day`/`days_per_year`/`ClockConfig`) through D99 courtship age gates instead of fixed `TICKS_PER_DAY`/`DAYS_PER_YEAR` constants (audit non-blocking observation; matches D98 `T28_death` convention)? | **candidate (not changed)** | Behaviour/schema change across validator + writer params + T29/T30 templates; default 20/20 is correct and pinned. |
| TD-316 | Give `E_AGENT_DEAD`/`E_NOT_CO_LOCATED`/`E_NO_PROPOSAL` distinct `guard` reason tokens instead of the shared `courtship:ineligible` (audit non-blocking; typed codes and `actual` already correct)? | **candidate (not changed)** | Diagnostics change requiring pinned test updates; belongs to a diagnostics/code gate. |
| TD-317 | Remove or keep the unused `context_builder` public re-exports `COURTSHIP_WINDOW_TICKS`/`PARTNER_MIN_AFFINITY`/`PARTNER_MIN_TRUST` (documented in `API.md`, no code/test imports them from `context_builder`)? | **candidate (not changed)** | Public `__all__`/documented API removal needs an API decision; canonical exports are `domain.trust`/`socius_engine.domain`. |
| TD-318 | Consolidate `domain/trust.py` private `_strip_agent_handle`/`_row_actor`/`_row_targets` with `ContextBuilder` row/target helpers? | **candidate (not changed)** | Cross-module (`domain` -> `orchestrator`) source refactor; no current drift. |
| TD-319 | Deduplicate the pending-proposal `has_proposal` Cypher `EXISTS` block shared by `T29_partner`/`T31_decline_partnership` and mirrored by `trust.open_courtship_proposal`? | **candidate (not changed)** | Cypher/template sharing is a graph/code-gate design decision; all copies currently agree. |
| TD-320 | Unify/align `Writer._courtship_params` fallback summaries with `prompts_pl.EVENT_SUMMARY_TEMPLATES` (propose/decline strings differ; gatekeeper path already uses the templates)? | **candidate (not changed)** | Aligning/importing changes stored summary text for direct writer calls (source/behaviour edit). |
| TD-321 | Replace/trim D99 source-text static assertions in `tests/unit/test_d99_romance.py` with behavioural/parsed checks and remove the duplicated `e.kind = 'partnership'` assertion? | **candidate (not changed)** | Test-only brittleness/duplicate assertion (same class as TD-099/TD-310/TD-312); integration tests already execute templates/C19. |
| TD-322 | Align the missing-`KNOWS`-edge refusal reason between validator (`affinity+trust`) and T30 template (`affinity`)? | **candidate (not changed)** | Diagnostics/prompt-hint precedence change; both layers currently refuse the same typed code. |
| Existing candidates | prior open rows | **candidate (unchanged decisions)** | Cleanup-D99 provides no new approval for any prior candidate; 57 D99-affected rows had refs refreshed only. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md` (`e431b177b70f5aad267cbf83aa865c5b62474665`):
  - Registered **TD-315..TD-322** as `candidate` (all not changed; approval queue unwritable `EPERM`).
  - Refreshed D99-shifted line/sed refs in 57 active candidate rows from the D99 delta `58b0e4c^1..58b0e4c` (exact old -> new recorded in the cleanup-D99 review section), plus current bare refs in those rows and the pre-existing stale TD-076 `raw_dict` bare ref (`:385` -> `:625`). No candidate status was changed/closed.
  - Moved the cleanup-D98 review block verbatim to `docs/engineering/archive/TECH_DEBT-HISTORY.md` and appended the cleanup-D99 review section.
  - Live table: **226 rows** = **221 `candidate`** + 3 `closed-by-note` + 2 `done`; archive closed rows **90** (unchanged).
- `docs/engineering/archive/TECH_DEBT-HISTORY.md` (`e431b177b70f5aad267cbf83aa865c5b62474665`): appended the cleanup-D98 review block verbatim.
- `docs/engineering/CLEANUP_ANSWERS.md`: this cleanup-D99 handoff (follow-up commit on `chore/d99` above the cleanup commit).
- **No `src/`, test, tooling/harness, benchmark, dependency, generated-artefact, fixture, thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md` change, and no source deletion/refactor or public API/schema change.**

## Why safe

- The cleanup diff is docs/register/archive-only; `make audit` reports both bench rows `stamped a87f48f5cee52ff1dfc70c8372a6a282ce9fef66; only docs/artefacts changed since benchmarks/results/{summary,ablations/summary}.csv` — benchmark-neutral, no re-stamp needed (`git diff --name-only bedae91..HEAD -- src tests benchmarks/harness` is empty).
- No production symbol, test, query or harness behaviour changed; no candidate was deleted or refactored without approval (approval queue unwritable — `EPERM` on `.runtime/approvals/D99.jsonl`).
- D99 additions were checked with `rg`/AST inspection and the full fast suite: action models/enums/errors/writer templates feed validator/gatekeeper/writer/executor/tests; `open_courtship_proposal`/thresholds/`courtship_refusal` feed validator/gatekeeper/affordances/C19 tests; `C19_partner`/INV-20 feed `CHECK_QUERIES`/`CHECKS`/`RULES`; prompt/KRAW/hint entries feed context/tests. No dead D99 import, unused private helper or dead D99 test was found beyond the recorded candidates.
- Register/archive edits preserve history: the removed D98 review block remains verbatim in `docs/engineering/archive/TECH_DEBT-HISTORY.md`, closed rows were untouched, and prior candidate decisions were not promoted.

## Tests / audit

Run in `.worktrees/chore-d99` (branch `chore/d99`, base `main` @ `bedae91`; `git merge main` -> `Already up to date.`):

- `bash automation/workflow/gate-root.sh --status` -> `Gate: D99`, `Lifecycle: cleanup`, `Branch: chore/d99`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d99`, `Contains main: yes`, `Clean: yes`.
- `.venv/bin/ruff check .` -> `All checks passed!`
- `.venv/bin/ruff format --check .` -> `356 files already formatted`
- `MYPY_CACHE_DIR=/tmp/chore-d99-mypy .venv/bin/mypy --strict src/socius_engine` -> `Success: no issues found in 118 source files`
- `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY -u DEEPSEEK_API_KEY -u OPENAI_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` -> `2398 passed, 1 skipped in 31.06s` (the named loopback-bind skip).
- `make audit` -> `audit: 0 fail, 0 warn, 12 info` (both bench rows `stamped a87f48f5cee52ff1dfc70c8372a6a282ce9fef66; only docs/artefacts changed since benchmarks/results/{summary,ablations/summary}.csv`; dead-ref `1899 path-like tokens checked in 33 docs; 26 allowlisted/historical`; gate-status `README gate-status block matches 144 closed gates`).
- `bash automation/workflow/check-role-scope.sh cleaner main` -> `check-role-scope: OK (cleaner, base=main)`; `git diff --check` clean.
- `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi, so they were not run; `rg`/AST inspection of every D99-added or changed symbol was used instead.
- Integration/concurrency suites were not re-run in cleanup (docs/register/archive-only diff; no `src/` or test change).

## Remaining candidates

- New D99 candidates: **TD-315..TD-322** (see table above; all `candidate`, awaiting an architect decision via the approval queue when writable).
- D99-affected prior candidates: refs refreshed in 57 rows; all other open `candidate` rows (not resolved here) remain unchanged candidates.
- Pre-existing stale-beyond-EOF references noted in earlier reviews remain unrepaired.

## Handoff

CLEANUP READY — cleanup commit `e431b177b70f5aad267cbf83aa865c5b62474665` on `chore/d99` (TECH_DEBT register/archive) plus this `CLEANUP_ANSWERS.md` handoff commit at branch HEAD; auditor: audit against `TECH_DEBT.md` and this file. Architect/human: answer the TD-315..TD-322 candidates when the approval queue is writable; no `src/`/test change was made and no merge or push was performed by the cleaner.

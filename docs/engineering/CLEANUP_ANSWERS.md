# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D75
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d75
Branch: chore/d75
Branch base: 80760e9 (D75 merge b538825 + merge record 2d3b299 + VS Code default ddb1969 + housekeeping repair 80760e9)
Cleanup commit: pending (recorded in the follow-up SHA commit)
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D75** (after the Round-140 feature PASS at `42a84f0`/`b085fea`,
implementation `7557b40`, merge `b538825`). Worktree `.worktrees/chore-d75`, branch `chore/d75`,
based on current `main` (`80760e9`, which carries the D75 merge record and opens cleanup-D75).
`bash automation/workflow/gate-root.sh --status` reports `Gate: D75`, `Lifecycle: cleanup`,
`Branch: chore/d75`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d75`,
`Contains main: yes`, `Clean: yes` (at handoff); `git merge main` reports `Already up to date.`

The merged D75 diff (`1879c81..b538825`, 17 files) adds the per-tick active-agent cap default 8 in
`Settings.cognitive_budget` and `ActivationScheduler` (validation `>= 1`, bool/non-int rejection),
`ab_external.py` `--cognitive-budget`/matrix/summary `activation_scheduler` wiring, updated `API.md`
and D56/D75 tests, plus the recorded 80-tick pair, manifest eligibility and mock re-stamp evidence.
No contract, thesis, world, scenario or dependency files changed.

## Clarification / decisions

Deterministic review with `ruff`, `mypy --strict`, `pytest`, `rg` and source inspection found **no
dead imports, unused D75 private helpers, stale D75-introduced comments or dead D75 tests**. Every
D75-added production symbol/helper is referenced, and the new test helpers are used. One additive
test closes the untested D75 bool/non-int request fallback branch (TD-165); every judgement-call
observation from Round 140 was left unchanged and recorded as `candidate` (TD-166..TD-170) or
`rejected` (TD-171). The approval queue is not writable in this worktree
(`test -w .runtime/approvals` -> not writable), so no ambiguous deletion or refactor was made and no
queue request could be recorded.

| TD | Question / intent | Decision | Rationale |
|---|---|---|---|
| TD-165 | pin `_resolved_cognitive_budget` bool/non-int request fallback? | **done** | Added additive parametrized test in `tests/unit/test_d75_ab_pacing.py`; no source change. |
| TD-166 | update stale `.env.example`/`RUN_GUIDE` `COGNITIVE_BUDGET=160`? | **candidate** | Audit A9 #1 leaves update-example vs rename-knob (`max_active_per_tick`) with manifest migration to a future docs/config gate; changing the knob affects `behaviour_sha256`. |
| TD-167 | make matrix arm records read runtime `Settings`? | **candidate** | Audit Round 140 non-blocking observation; resolving Settings in `_execute_arm`/`assemble_matrix` is a harness behaviour change for a future code gate. |
| TD-168 | centralize active histogram in shared `society.activation_routine`? | **candidate** | Audit A9 #2; adding the shared metrics block would move existing `society` golden pins. |
| TD-169 | document D75 fields in `_summary_result` docstring? | **candidate** | A source-file docstring-only edit adds a non-comment line and trips the benchmark-neutral classifier (same class as TD-030). |
| TD-170 | sweep cap values 6/7/8? | **candidate** | Audit A9 #4; single chosen value (8), future run-quality measurement gate. |
| TD-171 | sub-cap post-wake ticks (3–7 active)? | **rejected** | Audit A9 #3; existing cooldown/transit/asleep pacing, not a defect. |
| Existing candidates | prior open rows | **candidate (refs refreshed only)** | Cleanup-D75 provides no new approval for any prior candidate; D75-shifted line references refreshed for affected active rows. |

## Removed / changed

- **No production `src/`, benchmark/harness, generated artefact, fixture, script, dependency,
  thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or
  `AUDIT_ANSWERS.md` change.**
- `tests/unit/test_d75_ab_pacing.py`: added
  `test_resolved_cognitive_budget_ignores_non_int_request_and_falls_back` (parametrized `True`,
  `False`, `8.0`, `"8"`, `None`), pinning the existing D75 branch that ignores invalid requested
  values and falls back to settings.
- `docs/engineering/TECH_DEBT.md`: added TD-165 (`done`), TD-166..TD-170 (`candidate`) and TD-171
  (`rejected`); refreshed D75-shifted line refs for active candidates TD-049, TD-065, TD-066,
  TD-068, TD-095, TD-097, TD-105, TD-117, TD-119, TD-122, TD-123, TD-124, TD-133, TD-138; appended
  the cleanup-D75 review section.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D74 handoff with this cleanup-D75
  review and READY evidence.

## Why safe

The only executable-tree change is one additive unit test for existing D75 behaviour; there is no
production source or benchmark change, so no runtime, schema, prompt, fixture, manifest or recorded
benchmark value can move. `tools/audit_repo.py` classifies the `tests/` + `docs/engineering/` delta
as benchmark-neutral, so the existing D75 stamp at `7557b40` remains valid and no re-stamp/waiver is
needed. The new test fails if the bool/non-int fallback branch stops falling back to settings.
Nothing was deleted or refactored, so no approval or revert test for a deletion is required.

## Tests / audit

Run in `.worktrees/chore-d75` after `git merge main` (`Already up to date.`).

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D75`, `Lifecycle: cleanup`, `Branch: chore/d75`, worktree matches, `Contains main: yes`, `Clean: yes` |
| `git merge main` | `Already up to date.` (`rc=0`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `282 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d75-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 98 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d75_ab_pacing.py tests/unit/test_d75_activation_pacing.py -q -o addopts="" -p no:cacheprovider` | `40 passed in 0.27s` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1570 passed in 6.35s` (`rc=0`) |
| `make audit` (pre-commit tree) | `audit: 0 fail, 0 warn, 9 info` (`rc=0`); both bench rows `stamped 7557b40...; only docs/artefacts changed since` |

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the dev environment
exports provider keys and `tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key`
otherwise fails only on that env artefact. `vulture`, `deptry` and `pip-audit` are not installed in
`.venv` and the sandbox blocks pypi, so they were not run; `rg` plus AST/source inspection of every
D75 symbol was used instead. Integration/concurrency were not re-run because no engine/source file
changed (D75's feature audit ran them green, `199 passed`, on the same engine code).

## Remaining candidates

- New in cleanup-D75 (`candidate`, not changed): TD-166 (stale `COGNITIVE_BUDGET=160` in
  `.env.example`/`RUN_GUIDE`/architecture part 4), TD-167 (matrix arm records resolve budget without
  runtime `Settings`), TD-168 (per-tick active histogram summary-only vs shared
  `society.activation_routine`), TD-169 (`_summary_result` docstring omits D75 additive fields),
  TD-170 (single cap value 8 not swept; disclosed negatives). TD-171 is `rejected` (sub-cap
  post-wake ticks are expected pacing).
- Existing candidates unchanged apart from D75 line-ref refreshes: TD-008, TD-022, TD-030, TD-032,
  TD-036, TD-045, TD-046, TD-048, TD-049, TD-056, TD-057, TD-058, TD-059, TD-060, TD-061, TD-062,
  TD-063, TD-064, TD-065, TD-066, TD-067, TD-068, TD-069, TD-071, TD-072, TD-073, TD-074, TD-075,
  TD-076, TD-077, TD-078, TD-079, TD-080, TD-081, TD-082, TD-083, TD-084, TD-086, TD-087, TD-088,
  TD-089, TD-090, TD-091, TD-092, TD-093, TD-094, TD-095, TD-096, TD-097, TD-099, TD-100, TD-101,
  TD-102, TD-103, TD-105, TD-106, TD-107, TD-108, TD-109, TD-110, TD-111, TD-112, TD-113, TD-114,
  TD-115, TD-116, TD-117, TD-118, TD-119, TD-120, TD-121, TD-122, TD-123, TD-124, TD-125, TD-126,
  TD-127, TD-128, TD-129, TD-130, TD-131, TD-132, TD-133, TD-134, TD-136, TD-137, TD-138, TD-139,
  TD-140, TD-141, TD-142, TD-144, TD-145, TD-146, TD-147, TD-148, TD-149, TD-150, TD-151, TD-152,
  TD-153, TD-154, TD-155, TD-156, TD-159, TD-160, TD-161, TD-162, TD-163, TD-164.
- `done`/`rejected` rows not re-opened: TD-001..007, TD-009..015, TD-017, TD-020, TD-021, TD-024,
  TD-025, TD-028, TD-031, TD-033..035, TD-037..044, TD-047, TD-050..055, TD-070, TD-085, TD-098,
  TD-104, TD-135, TD-143, TD-157, TD-158, TD-165, TD-171.

## Handoff

CLEANUP READY — commit pending (recorded in the follow-up SHA commit); audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.

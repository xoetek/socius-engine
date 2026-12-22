# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D73
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d73
Branch: chore/d73
Branch base: a5a3c36 (D73 merge 2ebebc0 + merge record d0e6ec5 + archive/index 2030052 + VS Code default a5a3c36)
Cleanup commit: d7ab7d21c2778bae081797eb602a744072d8a4f8
Remediation commit: c23013929a96f14a3f8b3ba994b6bed5e726db8f (audit Round 136 docs-only line-ref refresh; SHA recorded in the follow-up evidence commit)
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D73** (after the Round-135 feature PASS at `3da590e`/`8ce22af`,
implementation `7cce90d`, merge `2ebebc0`). Worktree `.worktrees/chore-d73`, branch `chore/d73`,
based on current `main` (`a5a3c36`, which carries the D73 merge record and opens cleanup-D73).
`bash automation/workflow/gate-root.sh --status` reports `Gate: D73`, `Lifecycle: cleanup`,
`Branch: chore/d73`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d73`,
`Contains main: yes`, `Clean: yes` (at handoff); `git merge main` reports `Already up to date.`

The merged D73 diff (`2161c00..2ebebc0`, 41 files) is identity/naming hygiene: names beside keys at the
six context render sites, Polish name-based engine summaries (gatekeeper/writer/arrival), worldgen
unique first names and Polish location names with regenerated `scenarios/scale-20.json`, the recorded
80-tick pair + manifest pair, and updated/additive tests. No docs/engineering contract, thesis, world,
or dependency files changed.

## Clarification / decisions

Deterministic review with `ruff`, `mypy --strict`, `pytest`, `rg` and AST/source inspection found **no
dead imports, unused D73 private helpers, stale D73-introduced comments or dead D73 tests**. Every
D73-added helper is referenced (`_display_name`, `_name_hint`, `_agent_ref`, `_lookup_agent_name`,
`_lookup_label`, `_event_ref`, `_edge_endpoint`, `_first_name`, `_location_name`), both parser
imports (`api/mock.py`, `simulation/scripted_inference.py`) are used, and the new test helpers are
used. One genuine coverage gap was fixed (TD-157 done); every judgement-call observation was left
unchanged and recorded as `candidate` (TD-148..TD-156). The approval queue is not writable in this
worktree (`.runtime` is a symlink outside the sandbox write allowlist; `test -w .runtime/approvals`
-> not writable), so no ambiguous deletion or refactor was made.

| TD | Question / intent | Decision | Rationale |
|---|---|---|---|
| TD-157 | pin the new D73 validator repair hint? | **done** | Added `tests/unit/test_d73_identity_naming.py::test_unknown_agent_repair_hint_keeps_id_as_identifier` (additive test for existing D73 behaviour; no source change). |
| TD-153 | remove unused `location_key` copy in merged Event rows? | **candidate** | Intent ambiguous (may be for future event-location rendering) and approval-queue write unavailable; keep. |
| TD-154 | remove unreachable `outcome_labels.get(..., "zakończone")` default? | **candidate** | Defensive fallback deletion changes constructed-action behaviour; needs approval or a code/type gate. |
| TD-155 | remove redundant single-case `test_wait_fallback_uses_context_name`? | **candidate** | Deleting a test is a judgement call needing an architect decision; keep. |
| TD-156 | clean up unused `tmp_path` and name/comment of `test_arrival_pass_summary_uses_graph_names`? | **candidate** | Test-only cleanup/strengthening is a judgement call needing an architect decision; keep. |
| TD-148..TD-152 | D73 audit A10 naming/instrument/prompt observations | **candidate** | Outside the enumerated D73 sites / behaviour, metric-definition or prompt changes that need their own gates; none is a safe cleanup deletion. |
| Existing candidates | prior open rows | **candidate (refs refreshed only)** | Cleanup-D73 provides no new approval for any prior candidate; D73-shifted line references refreshed for affected active rows. |

## Audit Round 136 remediation

The cleanup audit at `fe92968` returned PARTIAL with one docs-only blocker: TD-155 and TD-156 in
`docs/engineering/TECH_DEBT.md` still carried pre-insertion line references after cleanup-D73 added
13 lines (`ErrorCode` import + the TD-157 test) above those tests. Refreshed only those two rows:
TD-155 `tests/unit/test_d73_identity_naming.py:380-388` → `:393-401` with `nl` range
`202,228p;393,401p` (the cited `test_gatekeeper_summaries_are_polish_and_name_based` block now
starts at `:202`), and TD-156 `:330-338` → `:343-351` with `nl` range `343,351p`. No source, test,
benchmark or other register row was changed; `main` remains an ancestor (`git merge main` →
`Already up to date.`).

## Removed / changed

- **No production `src/`, benchmark/harness, generated artefact, fixture, script, dependency,
  thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md`
  change.**
- `tests/unit/test_d73_identity_naming.py`: added `ErrorCode` import and
  `test_unknown_agent_repair_hint_keeps_id_as_identifier` (pins the D73 agent-specific
  `E_REF_UNKNOWN_AGENT` repair hint, previously untested). Additive only.
- `docs/engineering/TECH_DEBT.md`: added TD-148..TD-156 (`candidate`) and TD-157 (`done`);
  refreshed D73-shifted line refs for active candidates TD-030, TD-036, TD-045, TD-046, TD-048,
  TD-056, TD-057, TD-060, TD-061, TD-062, TD-063, TD-072, TD-074, TD-076, TD-077, TD-079, TD-086,
  TD-095, TD-096, TD-103, TD-106, TD-108, TD-139; appended the cleanup-D73 review section; audit
  Round 136 remediation refreshed only the TD-155/TD-156 line refs and `nl` ranges.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D72 handoff with this cleanup-D73
  review and READY evidence, plus the Round 136 remediation note.

## Why safe

The only executable-tree change is an additive unit test for existing D73 behaviour; there is no
production source or benchmark change, so no runtime, schema, prompt, fixture, manifest or recorded
benchmark value can move. `tools/audit_repo.py::_benchmark_neutral` classifies the
`tests/` + `docs/engineering/` delta as a benchmark-neutral cleanup (`tests/imports/deletions`), so
the existing stamp at `7cce90d` remains valid and no re-stamp/waiver is needed. The new test fails if
the D73 repair-hint special case is removed/reverted; nothing was deleted or refactored, so no
approval or revert test for a deletion is required.

## Tests / audit

Run in `.worktrees/chore-d73` after `git merge main` (`Already up to date.`).

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D73`, `Lifecycle: cleanup`, `Branch: chore/d73`, worktree matches, `Contains main: yes`, `Clean: yes` |
| `git merge main` | `Already up to date.` (`rc=0`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `276 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d73-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 97 source files` (`rc=0`) |
| `.venv/bin/python -m pytest tests/unit/test_d73_identity_naming.py -q -o addopts="" -p no:cacheprovider` | `10 passed in 0.62s` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1422 passed in 6.97s` (`rc=0`) |
| `make audit` (pre-commit tree) | `audit: 0 fail, 0 warn, 9 info` (`rc=0`); both bench rows `stamped 7cce90d...; only docs/artefacts changed since` |
| `make audit` (post-commit tree) | `audit: 0 fail, 0 warn, 9 info` (`rc=0`); both bench rows `stamped 7cce90d...; benchmark-neutral cleanup since (tests/imports/deletions)` |
| Round 136 remediation checks (post-refresh, post-merge `main`) | `ruff check .` → `All checks passed!`; `ruff format --check .` → `276 files already formatted`; strict `mypy` → `Success: no issues found in 97 source files`; `pytest tests/unit/test_d73_identity_naming.py` → `10 passed in 0.08s`; `pytest tests/unit tests/contract tests/e2e` → `1422 passed in 5.96s`; `make audit` → `audit: 0 fail, 0 warn, 9 info` (all rc=0) |

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the dev environment
exports provider keys and `tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key`
otherwise fails only on that env artefact. `vulture`, `deptry` and `pip-audit` are not installed in
`.venv` and the sandbox blocks pypi, so they were not run; `rg` plus AST/source inspection of every
new D73 symbol was used instead. Integration/concurrency were not re-run because no engine/source
file changed (D73's feature audit ran them green, `199 passed`, on the same engine code).

## Remaining candidates

- New in cleanup-D73 (`candidate`, not changed): TD-148 (improv stimulus payload uses raw actor key),
  TD-149 (planner task titles interpolate raw refs), TD-150 (worldgen manual name pool / `do <name>`
  declension polish), TD-151 (`id_leakage` does not scan engine event summaries), TD-152 (treatment
  model speech still leaks ids in the recorded pair), TD-153 (unused `location_key` on merged Event
  rows), TD-154 (unreachable `outcome_labels` default `"zakończone"`), TD-155 (redundant single-case
  WAIT test), TD-156 (`test_arrival_pass_summary_uses_graph_names` unused `tmp_path` / query-only
  assertion).
- Existing candidates unchanged apart from D73 line-ref refreshes: TD-008, TD-022, TD-030, TD-032,
  TD-036, TD-045, TD-046, TD-048, TD-049, TD-056, TD-057, TD-058, TD-059, TD-060, TD-061, TD-062,
  TD-063, TD-064, TD-065, TD-066, TD-067, TD-068, TD-069, TD-071, TD-072, TD-073, TD-074, TD-075,
  TD-076, TD-077, TD-078, TD-079, TD-080, TD-081, TD-082, TD-083, TD-084, TD-086, TD-087, TD-088,
  TD-089, TD-090, TD-091, TD-092, TD-093, TD-094, TD-095, TD-096, TD-097, TD-099, TD-100, TD-101,
  TD-102, TD-103, TD-105, TD-106, TD-107, TD-108, TD-109, TD-110, TD-111, TD-112, TD-113, TD-114,
  TD-115, TD-116, TD-117, TD-118, TD-119, TD-120, TD-121, TD-122, TD-123, TD-124, TD-125, TD-126,
  TD-127, TD-128, TD-129, TD-130, TD-131, TD-132, TD-133, TD-134, TD-136, TD-137, TD-138, TD-139,
  TD-140, TD-141, TD-142, TD-144, TD-145, TD-146, TD-147.
- `done`/`rejected` rows not re-opened: TD-001..007, TD-009..015, TD-017, TD-020, TD-021, TD-024,
  TD-025, TD-028, TD-031, TD-033..035, TD-037..044, TD-047, TD-050..055, TD-070, TD-085, TD-098,
  TD-104, TD-135, TD-143, TD-157.

## Handoff

CLEANUP READY — cleanup commit d7ab7d21c2778bae081797eb602a744072d8a4f8, Round 136 remediation commit c23013929a96f14a3f8b3ba994b6bed5e726db8f; audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.

# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D62
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d62
Branch: chore/d62
Branch base: e040295 (main; D62 merge d3d2440 + merge record 4c71783 + VS Code default e040295)
Cleanup commit: 4f6a1ab9adbc274cac2fa3a47cd435f2c4c4cb38
Audit remediation: Round 149 PARTIAL finding fixed (TD-182 line reference)
Remediation commit: cccf4230bbf1ac8dd069bd31ffccbb9ffddd7bf9
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D62** (after the Round-148 feature PASS at `4b9e61a`/`3e2c6ee`,
implementation `66cf7ae`, mock re-stamp `cc1b5a6`, merge `d3d2440`). Worktree `.worktrees/chore-d62`,
branch `chore/d62`, based on current `main` (`e040295`, which carries the D62 merge record and opens
cleanup-D62). `bash automation/workflow/gate-root.sh --status` reports `Gate: D62`,
`Lifecycle: cleanup`, `Branch: chore/d62`,
`Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d62`, `Contains main: yes`;
`git merge main` reports `Already up to date.`

The merged D62 diff (`d3d2440^1..d3d2440`, 23 files) is feature code/tests plus benchmark artefacts:
tick plumbing truth (`TickReport.stage_ms`, `.conflicts`, `.commit_tx_id`, digest-excluded),
structured `(guard,node,expected,actual[,holder])` conflict diagnostics with `G7_read_lease`, live
`E_CONTEXT_STALE` via `expected_graph_version`, T7 ownership consistency for placed and unplaced
claims, removal of the duplicate flat `utterance` fallback, two new D62 test modules
(`tests/unit/test_d62_tick_truth.py`, `tests/integration/test_d62_writer_truth.py`), the D62
manifest pair/eligibility and mock re-stamped summaries. No contract, thesis, world, scenario,
dependency, `README.md`, `TASKS.md`, `BACKLOG.md` or `AUDIT_ANSWERS.md` change exists.

Remediation of the Round-149 cleanup audit (PARTIAL): the single finding was the stale TD-182
primary line reference, `tests/unit/test_d62_tick_truth.py:626` → `:623` (`repo = _Repo(graph_version=2)`
is at HEAD `:623`; the comment/assert range `:642-643` was already correct). Only
`docs/engineering/TECH_DEBT.md` and this file changed; docs/register-only and benchmark-neutral.

## Clarification / decisions

Deterministic review with `ruff`, `mypy --strict`, `pytest`, `make audit`, `rg` and AST/source
inspection found **no dead D62 imports, no unused D62 production helpers, no dead D62 test helpers
or stale D62 comments requiring a source edit**. All D62-added production helpers are referenced
(`_mark_stage`, `_note_conflict`, `TurnRejected.describe`, `conflict_counts`) and all new test
helpers/imports are used. The approval-queue write is unavailable in this worktree (`test -w
.runtime/approvals` -> not writable; write attempt -> `PermissionError [Errno 1] Operation not
permitted`), so no blocking queue request could be recorded. The one deletion clarification
(C-1/TD-182) was put to the architect and no answer was recorded; under the default `defer` TD-182
stays `candidate`, and no deletion or refactor was made.

| TD | Question / intent | Decision | Rationale |
|---|---|---|---|
| TD-182 | delete dead `repo = _Repo(graph_version=2)` local, its comment and the tautological `assert repo.graph_version == 2` in `tests/unit/test_d62_tick_truth.py`? | **candidate** | C-1 deferred: no architect answer recorded and approval-queue write denied (`EPERM`); test-only dead local/assert, same class as TD-041/TD-050 (removed in D61). Not removed in cleanup-D62. |
| TD-183 | remove unreachable `PreparedTurn.expected_graph_version is None` fallback in `turn.py:1583-1587`? | **candidate** | source edit outside docs/register-only cleanup scope; `PreparedTurn` is only constructed at `turn.py:672` where the field is set. Future code/type gate. |
| TD-184 | inline one-line live `_conflict_detail` pass-through wrapper in `turn.py:491-498`? | **candidate** | not dead (live callers at `turn.py:1189,1706`); private-helper refactor in `src/` outside docs/register-only cleanup scope. |
| TD-185..TD-189 | D62-A10 #1–#5 observations (commit_tx_id semantics, conflicts taxonomy, expected/actual type bound, `G7_read_lease` extra read, `stage_ms` boundaries) | **candidate** | documented disclosures/design observations; changing them is a future code/diagnostics/telemetry gate. |
| D62-A10 #6 | contract wording "the two new excluded fields change no digest" | **no new row (mapped)** | historical/architect-owned wording; the pin was updated once with rationale in `tests/unit/test_d54_recorded_ingress.py:379-382`; no cleanup fix. |
| Existing candidates | prior open rows | **candidate (unchanged)** | D62-shifted line references refreshed for active rows; cleanup-D62 provides no new approval for any prior candidate. |

## Removed / changed

- **No production `src/`, test, benchmark/harness, generated artefact, fixture, script, dependency,
  thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or
  `AUDIT_ANSWERS.md` change.**
- `docs/engineering/TECH_DEBT.md`: refreshed D62-shifted line references for active candidate rows
  TD-048, TD-059, TD-060, TD-061, TD-062, TD-072, TD-075, TD-076, TD-079, TD-089, TD-093, TD-094,
  TD-095, TD-103, TD-106, TD-127, TD-129, TD-130, TD-131, TD-133, TD-148, TD-152, TD-159, TD-163,
  TD-172, TD-173, TD-176; added candidate rows TD-182 (dead test local/assert), TD-183 (unreachable
  `None` fallback), TD-184 (live one-line wrapper), TD-185..TD-189 (D62-A10 #1–#5); mapped
  D62-A10 #6 to no new row; appended the cleanup-D62 review section.
- `docs/engineering/TECH_DEBT.md` (Round-149 remediation): TD-182 primary line reference corrected
  from `tests/unit/test_d62_tick_truth.py:626` to `:623` (comment/assert range `:642-643`
  unchanged); TD-182 remains `candidate`.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D77 handoff with this cleanup-D62
  review and READY evidence; added the Round-149 remediation record.

## Why safe

No executable tree changed: only `docs/engineering/TECH_DEBT.md` and
`docs/engineering/CLEANUP_ANSWERS.md`, which `tools/audit_repo.py` classifies as docs/artefacts
(benchmark-neutral), so the existing benchmark stamp at `66cf7ae` remains valid and no
re-stamp/waiver is needed. Nothing was deleted or refactored, so no approval or revert test for a
deletion is required.

## Tests / audit

Run in `.worktrees/chore-d62` after `git merge main` (`Already up to date.`).

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D62`, `Lifecycle: cleanup`, `Branch: chore/d62`, worktree matches, `Contains main: yes` |
| `git merge main` | `Already up to date.` (`rc=0`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `287 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d62-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 98 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1612 passed in 6.38s` (`rc=0`) |
| `make audit` (post-edit tree) | `audit: 0 fail, 0 warn, 9 info` (`rc=0`); both bench rows `stamped 66cf7ae...; only docs/artefacts changed since` |
| Round-149 remediation re-run: `.venv/bin/ruff check .`; `.venv/bin/ruff format --check .`; `MYPY_CACHE_DIR=/tmp/chore-d62-remediation-mypy .venv/bin/mypy --strict src/socius_engine`; unit/contract/e2e pytest; `make audit` | `All checks passed!`; `287 files already formatted`; `Success: no issues found in 98 source files`; `1612 passed in 6.35s`; `audit: 0 fail, 0 warn, 9 info` (rc=0) |

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the dev environment
exports provider keys and `tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key`
otherwise fails only on that env artefact. `vulture`, `deptry` and `pip-audit` are not installed in
`.venv` and the sandbox blocks pypi, so they were not run; `rg` plus AST/source inspection was used
instead. Integration/concurrency were not re-run because no engine/source/test file changed (the
D62 Round-148 feature audit ran them green: `212 passed`).

## Remaining candidates

- New in cleanup-D62 (`candidate`, not changed): TD-182 (dead test local/assert, C-1 deferred;
  Round-149 line reference corrected to `:623`),
  TD-183 (unreachable `expected_graph_version` fallback), TD-184 (live one-line `_conflict_detail`
  wrapper), TD-185 (commit_tx_id semantics), TD-186 (conflicts taxonomy excludes precheck
  refusals), TD-187 (`expected`/`actual` type bound), TD-188 (`G7_read_lease` extra in-tx read),
  TD-189 (`stage_ms` stage boundaries). All are test/source/design changes for a future gate.
- Existing candidates unchanged apart from the D62-shifted line refreshes: TD-008, TD-022, TD-030,
  TD-032, TD-036, TD-045, TD-046, TD-048, TD-049, TD-056, TD-057, TD-058, TD-059, TD-060, TD-061,
  TD-062, TD-063, TD-064, TD-065, TD-066, TD-067, TD-068, TD-069, TD-071, TD-072, TD-073, TD-074,
  TD-075, TD-076, TD-077, TD-078, TD-079, TD-080, TD-081, TD-082, TD-083, TD-084, TD-086, TD-087,
  TD-088, TD-089, TD-090, TD-091, TD-092, TD-093, TD-094, TD-095, TD-096, TD-097, TD-099, TD-100,
  TD-101, TD-102, TD-103, TD-105, TD-106, TD-107, TD-108, TD-109, TD-110, TD-111, TD-112, TD-113,
  TD-114, TD-115, TD-116, TD-117, TD-118, TD-119, TD-120, TD-121, TD-122, TD-123, TD-124, TD-125,
  TD-126, TD-127, TD-128, TD-129, TD-130, TD-131, TD-132, TD-133, TD-134, TD-136, TD-137, TD-138,
  TD-139, TD-140, TD-141, TD-142, TD-144, TD-145, TD-146, TD-147, TD-148, TD-149, TD-150, TD-151,
  TD-152, TD-153, TD-154, TD-155, TD-156, TD-159, TD-160, TD-161, TD-162, TD-163, TD-164, TD-166,
  TD-167, TD-168, TD-169, TD-170, TD-172, TD-173, TD-174, TD-176, TD-177, TD-179, TD-180,
  TD-181.
- `done`/`rejected` rows not re-opened: TD-001..007, TD-009..016, TD-017, TD-020, TD-021, TD-024,
  TD-025, TD-028, TD-031, TD-033..035, TD-037..044, TD-047, TD-050..055, TD-070, TD-085, TD-098,
  TD-104, TD-135, TD-143, TD-157, TD-158, TD-165, TD-171, TD-175, TD-178.

## Handoff

CLEANUP READY — commit cccf4230bbf1ac8dd069bd31ffccbb9ffddd7bf9 (cleanup commit 4f6a1ab9adbc274cac2fa3a47cd435f2c4c4cb38, remediated); audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.

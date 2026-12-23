# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D68
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d68
Branch: chore/d68
Branch base: 31c1fe0 (main; D68 merge 52497df + merge record 566c6d2 + VS Code default 31c1fe0)
Cleanup commit: 086f65cc96b142366c306da51d0630e9060c3cd6
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D68** (after the Round-156 feature PASS at `72366f1`/`c483f29`,
implementation `8fb9de7`, merge `52497df`). Worktree `.worktrees/chore-d68`, branch `chore/d68`,
based on current `main` (`31c1fe0`, which carries the D68 merge record and opens cleanup-D68).
`bash automation/workflow/gate-root.sh --status` reports `Gate: D68`, `Lifecycle: cleanup`,
`Branch: chore/d68`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d68`,
`Contains main: yes`; `git merge main` before the final checks reported `Already up to date.`

The merged D68 diff (`52497df^1..52497df`, 8 files) is the human-first local loop: `Makefile`
`bootstrap`/`doctor`/`test-fast`/`test-full` plus complete `.PHONY`; new `tools/doctor.py`
(OK/MISSING prerequisite lines with fixes, exit non-zero only on required misses, no secrets); new
`check_makefile_phony` in `tools/audit_repo.py`; new `tests/unit/test_d68_local_loop.py` and `.PHONY`
tests in `tests/unit/test_audit_repo.py`; the `WORKFLOW.md` optional-for-contributors banner and the
D68 evidence. No `src/`, prompt, schema, world or benchmark change exists.

## Clarification / decisions

Deterministic review with `ruff`, `ruff format`, `mypy --strict`, `pytest`, `make audit`, `rg` and
AST/source inspection found no dead D68 imports, no unused D68 production helpers, no stale
D68-introduced comments and no dead D68 tests. Every D68-added symbol in `tools/doctor.py` and
`tools/audit_repo.py` is referenced by production or tests, and every new test helper is used. The
only D68-audit follow-ups are the A9 observations, which are behavioural/tooling questions and are
recorded as candidates rather than edited.

The approval-queue write is unavailable in this worktree (`.runtime/approvals` -> not writable;
write attempt -> `Operation not permitted`), and no ambiguous deletion or refactor was identified.
The approved cleanup action is additive test coverage for existing D68 behaviour only; every
judgement call is recorded as `candidate`.

| TD | Question / intent | Decision | Rationale |
|---|---|---|---|
| TD-201 (D68-A9 #1) | make `check-role-scope.sh` honour `ImplementerWrite: README.md` while preserving the D33-T5 deny when absent? | **candidate** | workflow-script behaviour change; future tooling/workflow gate or explicit architect approval, with a `test-workflow.sh` case |
| TD-202 (D68-A9 #2) | add an informational optional-key `.env` drift check to `doctor`? | **candidate** | new observable `doctor` output is a tooling/behaviour change; future tooling gate or explicit approval |
| TD-203 (D68-A9 #4) | isolate `make test-fast`/`make test-full` (or `test_settings_defaults_to_no_key`) from inherited provider env keys? | **candidate** | test/tooling environment change; green in a clean env and CI, pre-existing env artefact |
| D68-A9 #3 | stale brief pointer to `README.md:128-135` | **no row** | historical brief/archive prose; README local-dev loop already links anchors instead of duplicating run commands |
| D68-A9 #5 | Seatbelt loopback restriction blocks testcontainers integration runs | **no row** | environment-only restriction, not a repo defect |
| Existing candidates | prior open rows | **candidate (unchanged)** | no new approval; only D68-shifted TD-193 ref refreshed (`Makefile:60` -> `Makefile:102`, added `tools/doctor.py`) |

## Removed / changed

- **No production `src/`, `tools/`, benchmark/harness, generated artefact, fixture, script,
  dependency, thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or
  `AUDIT_ANSWERS.md` change and no deletion/refactor.**
- `tests/unit/test_d68_local_loop.py` (`086f65c`): added 8 additive tests covering previously
  untested existing D68 `tools/doctor.py` behaviour — env-file parsing edge cases; Neo4j
  URI/loopback helpers and optional branches including non-local probe skip and socket close; Docker
  endpoint resolution, presence checks and `check_docker`; `check_uv`/`check_venv`; `check_node`;
  `check_git` clean/dirty/detached/symbolic-ref/status-failure branches; and `run_checks` assembly.
  Revert by deleting these tests.
- `docs/engineering/TECH_DEBT.md` (`086f65c`): added `candidate` rows TD-201 (D68-A9 #1 scope-checker
  README mismatch), TD-202 (D68-A9 #2 optional-key `.env` drift invisible to `doctor`), TD-203
  (D68-A9 #4 inherited provider env keys break `test_settings_defaults_to_no_key`); refreshed active
  candidate TD-193 (`Makefile:60` -> `Makefile:102`, added `tools/doctor.py` to the tools typing-scope
  finding); appended the cleanup-D68 review section. No `done`/`rejected` row was changed.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D64 handoff with this cleanup-D68
  review and READY evidence (committed above `086f65c`).

## Why safe

The only executable-tree change is additive tests for existing `tools/doctor.py` behaviour; no
production or harness code, fixture, schema or benchmark artefact changed. `make audit` classifies
the tree as benchmark-neutral (`stamped 33ddb0f...; benchmark-neutral cleanup since
(tests/imports/deletions)`), so no re-stamp or waiver is needed. Nothing was deleted or refactored,
so no approval or revert test for a deletion is required; all judgement calls are recorded as
`candidate` with the denied approval-queue evidence.

## Tests / audit

Run in `.worktrees/chore-d68` after `git merge main` (`Already up to date.`).

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D68`, `Lifecycle: cleanup`, `Branch: chore/d68`, worktree matches, `Contains main: yes` |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `317 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d68-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 115 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1719 passed, 1 xfailed in 7.99s` (`rc=0`; xfail = pre-existing strict D64-OBS-1/TD-198; 8 new D68 doctor tests pass, targeted file `14 passed`) |
| `make audit` (post-edit tree) | `audit: 0 fail, 0 warn, 10 info` (`rc=0`); both bench rows `stamped 33ddb0fa1200a33d3c92e3137dfbf3b0da257a50; benchmark-neutral cleanup since (tests/imports/deletions)` |
| `git diff --check` | clean (`rc=0`) |

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the dev environment
exports provider keys and `tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key`
otherwise fails only on that env artefact (TD-203). `vulture`, `deptry` and `pip-audit` are not
installed in `.venv` and the sandbox blocks pypi, so they were not run; `rg` plus AST/source
inspection of every D68-added symbol/helper was used instead. Integration/concurrency were not
re-run because no engine/source/test harness file changed beyond additive unit tests (the D68
Round-156 feature audit recorded Docker/Neo4j-free `1711 passed, 1 xfailed` and disclosed the
sandbox loopback restriction, A9 #5).

## Remaining candidates

- New in cleanup-D68 (`candidate`, not changed): TD-201 (scope-checker ignores
  `ImplementerWrite: README.md`), TD-202 (optional-key `.env` drift invisible to `doctor`), TD-203
  (inherited provider env keys fail `test_settings_defaults_to_no_key`).
- Existing candidates unchanged apart from the TD-193 ref refresh (`Makefile:60` -> `Makefile:102`,
  `tools/doctor.py` added): TD-008, TD-022, TD-030, TD-032, TD-036, TD-045, TD-046, TD-048, TD-049,
  TD-056, TD-057, TD-058, TD-059, TD-060, TD-061, TD-062, TD-063, TD-064, TD-065, TD-066, TD-067,
  TD-068, TD-069, TD-071, TD-072, TD-073, TD-074, TD-075, TD-076, TD-077, TD-078, TD-079, TD-080,
  TD-081, TD-082, TD-083, TD-084, TD-086, TD-087, TD-088, TD-089, TD-090, TD-091, TD-092, TD-093,
  TD-094, TD-095, TD-096, TD-097, TD-099, TD-100, TD-101, TD-102, TD-103, TD-105, TD-106, TD-107,
  TD-108, TD-109, TD-110, TD-111, TD-112, TD-113, TD-114, TD-115, TD-116, TD-117, TD-118, TD-119,
  TD-120, TD-121, TD-122, TD-123, TD-124, TD-125, TD-126, TD-127, TD-128, TD-129, TD-130, TD-131,
  TD-132, TD-133, TD-134, TD-136, TD-137, TD-138, TD-139, TD-140, TD-141, TD-142, TD-144, TD-145,
  TD-146, TD-147, TD-148, TD-149, TD-150, TD-151, TD-152, TD-153, TD-154, TD-155, TD-156, TD-159,
  TD-160, TD-161, TD-162, TD-163, TD-164, TD-166, TD-167, TD-168, TD-169, TD-170, TD-172, TD-173,
  TD-174, TD-176, TD-177, TD-179, TD-180, TD-181, TD-182, TD-183, TD-184, TD-185, TD-186, TD-187,
  TD-188, TD-189, TD-190, TD-191, TD-192, TD-193, TD-194, TD-195, TD-196, TD-197, TD-198, TD-199,
  TD-200.
- `done`/`rejected` rows not re-opened: TD-001..007, TD-009..016, TD-017, TD-020, TD-021, TD-024,
  TD-025, TD-028, TD-031, TD-033..035, TD-037..044, TD-047, TD-050..055, TD-070, TD-085, TD-098,
  TD-104, TD-135, TD-143, TD-157, TD-158, TD-165, TD-171, TD-175, TD-178.

## Handoff

CLEANUP READY — cleanup commit `086f65cc96b142366c306da51d0630e9060c3cd6`, with this answers update
in the commit that carries this file on `chore/d68` above `086f65c`; audit against TECH_DEBT.md and
CLEANUP_ANSWERS.md.

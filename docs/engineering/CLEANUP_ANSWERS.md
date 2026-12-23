# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D64
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d64
Branch: chore/d64
Branch base: 688a7ad (main; D64 merge 4d82709 + merge record c63edcb + VS Code default 688a7ad)
Cleanup commit: def576c5015de5abc4f33be34ef85174775b9128
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D64** (after the Round-154 feature PASS at `86c3ae1`/`72886b0`, merge
`4d82709`). Worktree `.worktrees/chore-d64`, branch `chore/d64`, based on current `main` (`688a7ad`,
which carries the D64 merge record and opens cleanup-D64).
`bash automation/workflow/gate-root.sh --status` reports `Gate: D64`, `Lifecycle: cleanup`,
`Branch: chore/d64`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d64`,
`Contains main: yes`, `Clean: yes`; `git merge main` before the final checks reported
`Already up to date.`

The merged D64 diff (`4d82709^1..4d82709`, 28 files) is the behaviour-neutral testing-depth gate:
six D64 unit test modules + two integration modules, `tests/coverage_ratchet.py` with
`tests/coverage_baseline.json`, 14 client cassettes and one golden-trace fixture under
`tests/fixtures/d64/`, an additive `coverage-ratchet` Makefile target, and the D64 evidence in
`AUDIT_ANSWERS.md`/`AUDIT_REPORT.md`. No `src/`, benchmark, dependency, world, thesis/DOCX or
contract (`TASKS.md`/`BACKLOG.md`/`README.md`) change exists.

## Clarification / decisions

Deterministic review with `ruff`, `mypy --strict`, `pytest`, `make coverage-ratchet`, `make audit`,
`rg` and AST/source inspection found no dead D64 production code (D64 changed no `src/` file) and no
dead helpers in the eight new D64 test modules; the only dead D64 addition is the unreferenced
`SESSION = "d64"` test constant. The Round-154 audit also routed two documented findings
(D64-OBS-1, D64-OBS-2) for registration. The approval-queue write is unavailable in this worktree:

```text
$ node automation/workflow/approvals.mjs request --role cleaner --blocking \
    --question "cleanup-D64: may I delete the unreferenced module-level constant SESSION = \"d64\" in \
      tests/unit/test_d64_gatekeeper_model.py:41 ... and update the two strict xfail reasons \
      (D64-OBS-1/2) to cite their new TECH_DEBT ids?" \
    --options "delete-and-update,keep-defer,delete-only" --default "keep-defer"
Error: EPERM: operation not permitted, open '/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D64.jsonl'
```

so no deletion/refactor approval could be recorded. Under the default (`keep-defer`), the test-only
candidate stays `candidate` and no `src/` or test file was edited.

| TD | Question / intent | Decision | Rationale |
|---|---|---|---|
| TD-198 (D64-OBS-1) | deduplicate duplicate agent keys in `ActivationScheduler.activate` / `_default_plan`? | **candidate** | behavioural `src/` fix (activation output + possible digest/benchmark effect); needs an architect decision and code gate/re-stamp |
| TD-199 (D64-OBS-2) | exclude `TickReport.batch_ids` from the deterministic digest (or otherwise align serial/batched tick-10 digests)? | **candidate** | digest-contract change with pinned/fixture digests; needs an architect digest decision and gate/re-stamp |
| TD-200 | delete dead `SESSION = "d64"` in `tests/unit/test_d64_gatekeeper_model.py:41` and cite TD-198/TD-199 in the two strict xfail reasons? | **candidate** | test-only/benchmark-neutral, but the approval-queue write is denied (`EPERM`); safe for the next code gate or explicit approval |
| Existing candidates | prior open rows | **candidate (unchanged)** | no new approval; only D64-shifted refs refreshed (TD-193 `Makefile:46` → `Makefile:60`; TD-113 `AUDIT_ANSWERS.md:47` marked as a historical D58 line) |

## Removed / changed

- **No production `src/`, test, benchmark/harness, generated artefact, fixture, script, dependency,
  thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or
  `AUDIT_ANSWERS.md` change.**
- `docs/engineering/TECH_DEBT.md` (`def576c`): added `candidate` rows TD-198 (D64-OBS-1
  `ActivationScheduler.activate` duplicate agent keys), TD-199 (D64-OBS-2 digest-covered
  `TickReport.batch_ids`, serial/batched tick-10 divergence) and TD-200 (dead `SESSION = "d64"`
  test constant + xfail-reason TD citation); refreshed D64-shifted refs in TD-193 (`Makefile:46` →
  `Makefile:60`) and marked TD-113's D58 `AUDIT_ANSWERS.md:47` evidence as a historical line;
  appended the cleanup-D64 review section. No `done`/`rejected` row was changed; no `src/` line
  number moved (D64 changed no source file).
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D63 handoff with this cleanup-D64
  review and READY evidence.

## Why safe

No executable tree changed: only `docs/engineering/TECH_DEBT.md` and
`docs/engineering/CLEANUP_ANSWERS.md`, which `tools/audit_repo.py` classifies as docs/artefacts
(benchmark-neutral), so the existing benchmark stamp at `33ddb0f` remains valid and no
re-stamp/waiver is needed. Nothing was deleted or refactored, so no approval or revert test for a
deletion is required; every judgement call is recorded as `candidate` with the denied
approval-queue evidence.

## Tests / audit

Run in `.worktrees/chore-d64` after `git merge main` (`Already up to date.`).

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D64`, `Lifecycle: cleanup`, `Branch: chore/d64`, worktree matches, `Contains main: yes`, `Clean: yes` |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `316 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d64-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 115 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1702 passed, 1 xfailed in 10.06s` (`rc=0`; xfail = strict `D64-OBS-1`/TD-198) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make coverage-ratchet` | `PASS: all 5 modules at or above recorded baseline` (`rc=0`) |
| `make audit` (post-edit tree) | `audit: 0 fail, 0 warn, 9 info` (`rc=0`); both bench rows `stamped 33ddb0fa1200a33d3c92e3137dfbf3b0da257a50; benchmark-neutral cleanup since (tests/imports/deletions)` |

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the dev environment
exports provider keys and `tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key`
otherwise fails only on that env artefact. `vulture`, `deptry` and `pip-audit` are not installed in
`.venv` and the sandbox blocks pypi, so they were not run; `rg` plus AST/source inspection of every
D64-added symbol/helper was used instead (every top-level D64 test/ratchet symbol is referenced
except the pytest-consumed autouse fixture `_close_stray_event_loop`; Hypothesis `@rule`/`@invariant`
methods are decorator-registered; all 14 cassettes and the golden fixture are referenced).
Integration/concurrency were not re-run because no engine/source/test file changed (the D64
Round-154 feature audit ran them green: `214 passed, 1 xfailed`).

## Remaining candidates

- New in cleanup-D64 (`candidate`, not changed): TD-198 (D64-OBS-1 `ActivationScheduler.activate`
  duplicate agent keys), TD-199 (D64-OBS-2 `TickReport.batch_ids` digest-covered, serial/batched
  tick-10 divergence), TD-200 (dead `SESSION = "d64"` test constant + xfail-reason TD citation).
- Existing candidates unchanged apart from the two refreshed refs: TD-008, TD-022, TD-030, TD-032,
  TD-036, TD-045, TD-046, TD-048, TD-049, TD-056, TD-057, TD-058, TD-059, TD-060, TD-061, TD-062,
  TD-063, TD-064, TD-065, TD-066, TD-067, TD-068, TD-069, TD-071, TD-072, TD-073, TD-074, TD-075,
  TD-076, TD-077, TD-078, TD-079, TD-080, TD-081, TD-082, TD-083, TD-084, TD-086, TD-087, TD-088,
  TD-089, TD-090, TD-091, TD-092, TD-093, TD-094, TD-095, TD-096, TD-097, TD-099, TD-100, TD-101,
  TD-102, TD-103, TD-105, TD-106, TD-107, TD-108, TD-109, TD-110, TD-111, TD-112, TD-113, TD-114,
  TD-115, TD-116, TD-117, TD-118, TD-119, TD-120, TD-121, TD-122, TD-123, TD-124, TD-125, TD-126,
  TD-127, TD-128, TD-129, TD-130, TD-131, TD-132, TD-133, TD-134, TD-136, TD-137, TD-138, TD-139,
  TD-140, TD-141, TD-142, TD-144, TD-145, TD-146, TD-147, TD-148, TD-149, TD-150, TD-151, TD-152,
  TD-153, TD-154, TD-155, TD-156, TD-159, TD-160, TD-161, TD-162, TD-163, TD-164, TD-166, TD-167,
  TD-168, TD-169, TD-170, TD-172, TD-173, TD-174, TD-176, TD-177, TD-179, TD-180, TD-181, TD-182,
  TD-183, TD-184, TD-185, TD-186, TD-187, TD-188, TD-189, TD-190, TD-191, TD-192, TD-193, TD-194,
  TD-195, TD-196, TD-197.
- `done`/`rejected` rows not re-opened: TD-001..007, TD-009..016, TD-017, TD-020, TD-021, TD-024,
  TD-025, TD-028, TD-031, TD-033..035, TD-037..044, TD-047, TD-050..055, TD-070, TD-085, TD-098,
  TD-104, TD-135, TD-143, TD-157, TD-158, TD-165, TD-171, TD-175, TD-178.

## Handoff

CLEANUP READY — cleanup commit `def576c5015de5abc4f33be34ef85174775b9128`, with this answers update
in the commit that carries this file on `chore/d64` above `def576c`; audit against TECH_DEBT.md and
CLEANUP_ANSWERS.md.

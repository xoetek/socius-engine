# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D71
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d71
Branch: chore/d71
Branch base: ae24bef (D71 merge ae24bef + merge record 8f11d97)
Cleanup commit: 9974543a6a1f535b070b876c0456f9c66c35a46b
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D71** (after the Round-131 feature PASS at `ffa7f1d`, implementation
`b58261c` + probe/restamp/evidence `a19a819`, merge `ae24bef`). Worktree `.worktrees/chore-d71`,
branch `chore/d71`, based on current `main` (`8f11d97`, which carries the D71 merge record and opens
cleanup-D71). `bash automation/workflow/gate-root.sh --status` reports `Gate: D71`,
`Lifecycle: cleanup`, `Branch: chore/d71`,
`Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d71`, `Contains main: yes`,
`Clean: yes` (at handoff); `git merge main` reports `Already up to date.`

The merged D71 diff (`ae24bef^1..ae24bef`, feature audited Round-131 PASS at `ffa7f1d`) adds only
measurement instruments and probe plumbing: `id_leakage`, `answerhood` v2, honest dialogue sample via
the harness-only `recent_events_targets.cypher` + `GraphRepository.recent_events_with_targets`,
`society.fairness`, evaluation extras, `--system2-every`/S2 counters, matrix pooling, the recorded
2-seed baseline probe, and the identical manifest pair (`mock_restamp`).

## Clarification / decisions

The deterministic review found one genuinely dead private helper introduced by D71:
`benchmarks/harness/metrics.py::_social_threads` (old `:2075-2082`), a "D50 compatible tuple
wrapper" around `_social_thread_details` with **zero callers** (`rg` over `src/`, `bench/`,
`benchmarks/`, `tests/`, `tools/`, `docs/` found only the definition; `evaluation_from_reports`
calls `_social_thread_details` directly). Removing an unused private helper is explicitly allowed by
the cleaner scope and is non-behavioural, so no ambiguity remained. `.runtime/approvals` is
`not-writable` in this worktree, so no approval-queue request could be recorded; no ambiguous
deletion or refactor was attempted, and every behavioural/refactor candidate was left as
`candidate` in `TECH_DEBT.md`.

| TD | Question / intent | Decision | Rationale |
|---|---|---|---|
| TD-143 | delete the dead `_social_threads` tuple wrapper introduced by D71? | **approved (`done`)** | Private, zero callers, no test/doc/registry reference; allowed unused-private-helper cleanup; revert test added. |
| TD-144 | align the two `distinct_first_content_token_ratio` vocative rules? | **candidate** | Changing degeneracy or evaluation instrument semantics changes metric values; future code/instrument gate. |
| TD-145 | consolidate the two-step fairness block overwrite? | **candidate** | Behaviour-preserving refactor changes the public `society_from_reports` helper signature; future code/instrument gate. |
| TD-065..069, TD-097 | D71-shifted benchmark line refs | **candidate (refreshed)** | Only line references updated with `D71-shifted` notes; no code changed. |
| TD-008, TD-030, TD-032, TD-036, TD-045, TD-046, TD-048, TD-049, TD-056..097, TD-099..142 | existing candidates | **candidate (unchanged)** | Cleanup-D71 provides no new approval for prior candidates; D71 auditor A10 observations are recorded in `AUDIT_ANSWERS.md`/merge record, not edited here. |

## Removed / changed

- `benchmarks/harness/metrics.py`: deleted the unused private `_social_threads` wrapper
  (`2075-2082` pre-removal, 8 lines). `_social_thread_details` and every metric output are unchanged.
- `tests/unit/test_d71_measurement_truth.py`: added additive revert test
  `test_td_143_dead_social_threads_wrapper_is_gone` (asserts the wrapper is absent; fails if it
  returns).
- `docs/engineering/TECH_DEBT.md`: added TD-143 **done** (removed), TD-144 and TD-145 **candidate**;
  refreshed D71-shifted line references for active candidate rows TD-065, TD-066, TD-067, TD-068,
  TD-069 and TD-097; appended the cleanup-D71 review section.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D61 handoff with this cleanup-D71
  review and READY evidence.
- **No behavioural source change, no `src/` change, no benchmark result/harness output change, no
  harness metric-key change, no dependency, scenario, thesis/DOCX, contract (`TASKS.md`,
  `BACKLOG.md`), `README.md`, `API.md`, `AUDIT_ANSWERS.md` or `AUDIT_REPORT.md` change.** The only
  executable edit is the deletion of an unreferenced private wrapper.

## Why safe

`_social_threads` had no callers anywhere in the repository; `evaluation_from_reports` already uses
`_social_thread_details` directly, so deleting the wrapper preserves every metric key, value, shape
and benchmark output byte-for-byte. The diff is benchmark-neutral under `WORKFLOW.md` / TD-013: a
`benchmarks/harness/**` deletion with an additive companion test (`tests/`), no added `src/` line,
and no generated artefact change. The revert test fails if the dead wrapper is reintroduced. All
behavioural/refactor observations were recorded as `candidate` and left untouched.

## Tests / audit

Run in `.worktrees/chore-d71` on the cleanup tree after `git merge main` (`Already up to date.`).

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D71`, `Lifecycle: cleanup`, `Branch: chore/d71`, worktree matches, `Contains main: yes`, `Clean: yes` |
| `git merge main` | `Already up to date.` (`rc=0`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `275 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d71-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 97 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1389 passed in 5.66s` (`rc=0`; +1 revert test) |
| `make audit` (post-commit tree) | `audit: 0 fail, 0 warn, 9 info` (`rc=0`); both bench rows `stamped b58261c...; benchmark-neutral cleanup since (tests/imports/deletions)` |
| `bash automation/workflow/check-role-scope.sh cleaner main` | `check-role-scope: OK (cleaner, base=main)` |

Environment note: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the dev environment
exports provider keys and `tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key`
otherwise fails only on that env artefact. `vulture`, `deptry` and `pip-audit` are not installed in
`.venv` and the sandbox blocks pypi, so they were not run; `rg` plus AST inspection of every new D71
symbol was used instead. Only `benchmarks/harness/metrics.py` and one unit test changed, with no
`src/` statement change, so integration/concurrency were not re-run; the D71 feature audit ran them
green (`199 passed`) on the same engine code.

## Remaining candidates

- New in cleanup-D71 (all `candidate`, not changed): TD-144 divergent vocative rules between
  degeneracy and evaluation `distinct_first_content_token_ratio`; TD-145 two-step unavailable-then-
  override fairness block construction.
- Existing candidates unchanged (line refs refreshed for TD-065..069 and TD-097 only): TD-008
  (deferred to D69), TD-022, TD-030, TD-032, TD-036, TD-045, TD-046, TD-048, TD-049, TD-056,
  TD-057, TD-058, TD-059, TD-060, TD-061, TD-062, TD-063, TD-064, TD-065, TD-066, TD-067, TD-068,
  TD-069, TD-071, TD-072, TD-073, TD-074, TD-075, TD-076, TD-077, TD-078, TD-079, TD-080, TD-081,
  TD-082, TD-083, TD-084, TD-086, TD-087, TD-088, TD-089, TD-090, TD-091, TD-092, TD-093, TD-094,
  TD-095, TD-096, TD-097, TD-099, TD-100, TD-101, TD-102, TD-103, TD-105, TD-106, TD-107, TD-108,
  TD-109, TD-110, TD-111, TD-112, TD-113, TD-114, TD-115, TD-116, TD-117, TD-118, TD-119, TD-120,
  TD-121, TD-122, TD-123, TD-124, TD-125, TD-126, TD-127, TD-128, TD-129, TD-130, TD-131, TD-132,
  TD-133, TD-134, TD-136, TD-137, TD-138, TD-139, TD-140, TD-141, TD-142, TD-144, TD-145.
- `done`/`rejected` rows not re-opened: TD-001..007, TD-009, TD-010, TD-011, TD-012, TD-013,
  TD-014, TD-015, TD-017, TD-020, TD-021, TD-024, TD-025, TD-028, TD-031, TD-033, TD-034, TD-035,
  TD-037, TD-038, TD-039, TD-040, TD-041, TD-042, TD-043, TD-044, TD-047, TD-050, TD-051, TD-052,
  TD-053, TD-054, TD-055, TD-070, TD-085, TD-098, TD-104, TD-135, TD-143.

## Handoff

CLEANUP READY — commit 9974543a6a1f535b070b876c0456f9c66c35a46b; audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.

# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D77
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d77
Branch: chore/d77
Branch base: 96262d1 (D77 merge 9355b9e + merge record 6f37cee + VS Code default 96262d1)
Cleanup commit: e397daafc28b01de16dde2dfc9084252be00111d
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D77** (after the Round-146 feature PASS at `7a829c6`/`6a067df`,
merge `9355b9e`). Worktree `.worktrees/chore-d77`, branch `chore/d77`, based on current `main`
(`96262d1`, which carries the D77 merge record and opens cleanup-D77).
`bash automation/workflow/gate-root.sh --status` reports `Gate: D77`, `Lifecycle: cleanup`,
`Branch: chore/d77`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d77`,
`Contains main: yes`, `Clean: yes` (at handoff); `git merge main` reports `Already up to date.`

The merged D77 diff (`b44019f..9355b9e`, 7 files) is measurement-only: it adds the committed
40-tick protocol-v2 post arms and matrix evidence under
`benchmarks/results/external/d77-scale-probe/**` (`B_d77_s42/summary.json`,
`B_d77_s43/summary.json`, `matrix-spec.json`, `matrix-summary.json`), the artefact-shape unit-test
module `tests/unit/test_d77_probe_artifacts.py`, and the D77 `AUDIT_ANSWERS.md`/`AUDIT_REPORT.md`
records. No `src/`, harness, world, scenario, thesis, contract, dependency or `README.md` change
exists.

## Clarification / decisions

Deterministic review with `ruff`, `mypy --strict`, `pytest`, `rg` and source inspection found **no
dead imports, unused D77 private helpers, stale D77-introduced comments or dead D77 tests**. The
only executable-tree addition is `tests/unit/test_d77_probe_artifacts.py`; every helper/constant in
it (`_load`, `_sha256`, `D71_SHA256`) is used, and the D77 diff adds no production symbol. The four
D77-A8 observations are judgement calls for future gates, recorded (or mapped to existing rows) as
`candidate`/policy; none warrants a deletion or refactor in this cleanup. The approval queue is not
writable in this worktree (`test -w .runtime/approvals` -> not writable), but no ambiguous deletion
or refactor was identified, so no queue request was needed.

| TD | Question / intent | Decision | Rationale |
|---|---|---|---|
| TD-179 | enable prompt capture or add a rendered-name counter to close D77-A8 #1? | **candidate** | Audit A8 #1; `capture_prompts=false` on protocol-v2 arms; a harness/instrument change needs its own measurement/code gate and recorded run. |
| TD-180 | add a per-tick usage accumulator to close D77-A8 #2? | **candidate** | Audit A8 #2; `usage` is arm-total only; adding a per-tick summary series changes harness/summary format. |
| TD-181 | make the S2 commit horizon explicit in the instrument to close D77-A8 #3? | **candidate** | Audit A8 #3; `s2.committed[].tick` is `produced_at_tick`; a harness change belongs to a future measurement/code gate. |
| D77-A8 #4 | backfill additive counters into the D71 baseline or edit stale `COGNITIVE_BUDGET=160` examples? | **no new row (mapped)** | Already policy TD-175 (`rejected`, historical artefact intentionally untouched) and TD-166 (`candidate`, stale examples, no D77 fix). |
| Existing candidates | prior open rows | **candidate (unchanged)** | D77 changed no `src/` or harness file, so no line refs shifted; cleanup-D77 provides no new approval for any prior candidate. |

## Removed / changed

- **No production `src/`, benchmark/harness, generated artefact, fixture, script, dependency,
  thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or
  `AUDIT_ANSWERS.md` change.**
- `docs/engineering/TECH_DEBT.md`: added TD-179, TD-180 and TD-181 (`candidate`) for the D77-A8
  #1–#3 observations; mapped D77-A8 #4 to existing TD-175/TD-166; appended the cleanup-D77 review
  section. No test/source change was needed.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D76 handoff with this cleanup-D77
  review and READY evidence.

## Why safe

No executable tree outside tests changed, and the D77 test module itself is not modified; the only
diff is docs/register (`docs/engineering/TECH_DEBT.md`, `docs/engineering/CLEANUP_ANSWERS.md`),
which `tools/audit_repo.py` classifies as benchmark-neutral, so the existing benchmark stamp at
`6daf7cc` remains valid and no re-stamp/waiver is needed. Nothing was deleted or refactored, so no
approval or revert test for a deletion is required.

## Tests / audit

Run in `.worktrees/chore-d77` after `git merge main` (`Already up to date.`).

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D77`, `Lifecycle: cleanup`, `Branch: chore/d77`, worktree matches, `Contains main: yes`, `Clean: yes` |
| `git merge main` | `Already up to date.` (`rc=0`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `285 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d77-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 98 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d77_probe_artifacts.py tests/unit/test_d71_measurement_truth.py tests/unit/test_d76_ab_s2_diagnostics.py tests/unit/test_d75_ab_pacing.py -q -o addopts="" -p no:cacheprovider` | `39 passed in 1.04s` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1591 passed in 7.32s` (`rc=0`) |
| `make audit` (post-edit tree) | `audit: 0 fail, 0 warn, 9 info` (`rc=0`); both bench rows `stamped 6daf7cc...; benchmark-neutral cleanup since (tests/imports/deletions)` |

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the dev environment
exports provider keys and `tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key`
otherwise fails only on that env artefact. `vulture`, `deptry` and `pip-audit` are not installed in
`.venv` and the sandbox blocks pypi, so they were not run; `rg` plus source inspection was used
instead. Integration/concurrency were not re-run because no engine/source file changed (D77 is
measurement-only with no engine diff; its feature audit ran the offline suites green).

## Remaining candidates

- New in cleanup-D77 (`candidate`, not changed): TD-179 (prompt-capture gap for rendered-name
  firing), TD-180 (arm-total-only token usage), TD-181 (`s2.committed[].tick` is
  `produced_at_tick`; explicit commit horizon). All are harness/instrument changes for a future
  measurement/code gate.
- Existing candidates unchanged apart from the mapping note on D77-A8 #4 (TD-166, TD-175):
  TD-008, TD-022, TD-030, TD-032, TD-036, TD-045, TD-046, TD-048, TD-049, TD-056, TD-057, TD-058,
  TD-059, TD-060, TD-061, TD-062, TD-063, TD-064, TD-065, TD-066, TD-067, TD-068, TD-069, TD-071,
  TD-072, TD-073, TD-074, TD-075, TD-076, TD-077, TD-078, TD-079, TD-080, TD-081, TD-082, TD-083,
  TD-084, TD-086, TD-087, TD-088, TD-089, TD-090, TD-091, TD-092, TD-093, TD-094, TD-095, TD-096,
  TD-097, TD-099, TD-100, TD-101, TD-102, TD-103, TD-105, TD-106, TD-107, TD-108, TD-109, TD-110,
  TD-111, TD-112, TD-113, TD-114, TD-115, TD-116, TD-117, TD-118, TD-119, TD-120, TD-121, TD-122,
  TD-123, TD-124, TD-125, TD-126, TD-127, TD-128, TD-129, TD-130, TD-131, TD-132, TD-133, TD-134,
  TD-136, TD-137, TD-138, TD-139, TD-140, TD-141, TD-142, TD-144, TD-145, TD-146, TD-147, TD-148,
  TD-149, TD-150, TD-151, TD-152, TD-153, TD-154, TD-155, TD-156, TD-159, TD-160, TD-161, TD-162,
  TD-163, TD-164, TD-166, TD-167, TD-168, TD-169, TD-170, TD-172, TD-173, TD-174, TD-176, TD-177.
- `done`/`rejected` rows not re-opened: TD-001..007, TD-009..015, TD-016, TD-017, TD-020, TD-021,
  TD-024, TD-025, TD-028, TD-031, TD-033..035, TD-037..044, TD-047, TD-050..055, TD-070, TD-085,
  TD-098, TD-104, TD-135, TD-143, TD-157, TD-158, TD-165, TD-171, TD-175, TD-178.

## Handoff

CLEANUP READY — commit e397daafc28b01de16dde2dfc9084252be00111d; audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.

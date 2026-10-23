# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-X2
Commit: ead0adb4c8d2b77886ebbaf03aab78a8f6394293
Verdict: BLOCKED
Waiver: pending — architect decision required
```

Gate: **post-merge cleanup of X2** (after the Round-42 post-merge PASS).
Worktree: `.worktrees/chore-x2-s2-contract`, branch `chore/x2-s2-contract`.
Commit: `ead0adb4c8d2b77886ebbaf03aab78a8f6394293` (cleanup commit; this file's SHA line is the
follow-up metadata commit).
Scope: `docs/engineering/TECH_DEBT.md`, `docs/engineering/CLEANUP_ANSWERS.md`, `bench/ab_external.py`,
`src/socius_engine/orchestrator/{synthesizer,turn}.py`, `tests/unit/test_ab_external.py`.
No generated artefact (`benchmarks/**`, `traces/**`, `world/**`, `docs/*.docx`), thesis source, test
fixture, Cypher file, public function, `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md` or
`AUDIT_ANSWERS.md` was edited.

## Human decisions (asked before editing)

| Candidate | Decision | Rationale |
|---|---|---|
| TD-001 `build_turn` / `_turn_id` / `_unused` | **approved — remove** | No callers in `src/`, `tests/`, `bench/` or docs; `TASKS.md:962` calls it unused and `:977` records `validated_actions_for` as the accepted fix. |
| TD-002 `fallback_decision` / `build_messages` / `context_tokens_of` | **approved — remove** | No callers; live degradation returns an `AgentTurnReport`; `build_messages` duplicated the inline `_prepare` messages and `context_tokens_of` returned a node count, not tokens. |
| TD-003 `_assemble` duplicate loop entries | **approved — dedupe** | `("ab-armB-final", "ab-armB-s2-final", ARM_B_DIR, ARM_B_S2_DIR)` contain the same two path strings twice; output unchanged. |
| TD-004 `_restamp_trace` untested | **approved — add test** | The docstring promises “checksum only”; `tests/unit/test_ab_external.py` pins it. |
| TD-005 `run_tick(..., deadline_ms)` | **rejected — keep** | Documented `run_tick` interface; tick-budget enforcement is parked architect work. |
| TD-012 `MemorySynthesizer._validator` | **approved — remove** | Private state, constructed and never read; S2 validation uses module-level `validate_system2_proposal`. |
| TD-011 `_repeated_dialogue` / `_last_said` | **candidate — do not touch** | Only the unit test calls it, so the P1-5 repeat-dialogue gate is unwired. That is a behavioural gap, not dead code; wiring it needs a feature gate. Left code and test intact and recorded for the architect. |
| TD-009 trace writer closed on happy path only | **candidate — record only** | Behavioural change; out of cleanup scope. |
| TD-008 `pytest` advisory (PYSEC-2026-1845) | **candidate — record only** | Dependency upgrade requires its own gate. |
| TD-007 / TD-006 deptry false positives (incl. new DEP001 `from metrics import …`) | **rejected — no change** | Script-local and `python-dotenv`-via-`pydantic-settings` imports are not dependency defects. |
| TD-010 DOCX freshness WARN | **rejected — no change** | Checkout-order mtime artefact: DOCX bytes are identical to `main` (sha256 `49140a76…`); rebuilding would dirty a generated deliverable for no content change. |

## Removed / changed

- `src/socius_engine/orchestrator/synthesizer.py`: removed `_turn_id`, `build_turn`, `_unused` and the
  now-unused `ValidatedTurn` / `UUID` imports; removed `MemorySynthesizer._validator` and the
  now-unused `GrammarValidator` import. Live S2 path (`validated_actions_for`, `validate_system2_proposal`)
  untouched.
- `src/socius_engine/orchestrator/turn.py`: removed `fallback_decision`, module-level `build_messages`,
  `context_tokens_of` and the now-unused `WaitAction` import. The rejection/truncation and degradation
  paths are untouched.
- `bench/ab_external.py`: `_assemble` loops over `(ARM_B_DIR, ARM_B_S2_DIR)` once instead of four
  entries with two duplicates.
- `tests/unit/test_ab_external.py` (new): one test for `_restamp_trace` — only `recorded_digest`
  changes, nested `rejected_attempts.error_detail` survives, a second pass is a no-op and does not
  rewrite the file.
- `docs/engineering/TECH_DEBT.md`: TD-001–004 and TD-012 recorded `done`; TD-007 widened to the new
  DEP001 finding; TD-010 evidence refreshed for this worktree; TD-011 added as a candidate.

## Why safe

- Every removed symbol is private or unreferenced: `rg -w` over `src/`, `tests/`, `bench/` and docs
  finds no callers (the only non-`vulture` hits are `TASKS.md` text describing them as unused, and the
  `writer_turn_id` graph property, which is unrelated).
- Removing them cannot change behaviour: they had no call sites and no side effects; the four
  behavioural paths (S2 commit, repair loop, truncation retry, degradation report) keep their tests.
- The dedupe is identity-preserving: `ARM_B_DIR == "ab-armB-final"` and
  `ARM_B_S2_DIR == "ab-armB-s2-final"` are the constants used to read the summaries afterwards, and
  `_recompute_arm_metrics` is idempotent (`tests/unit/test_ab_external.py` covers the analogous
  rewrite being a no-op).

## Tests / audit

Run from `.worktrees/chore-x2-s2-contract` (`UV_CACHE_DIR=/tmp/chore-uv`; the in-repo `.runtime`
cache is read-only in this sandbox):

| Command | Output |
|---|---|
| `uv run ruff check .` | `All checks passed!` |
| `uv run ruff format --check .` | `141 files already formatted` |
| `uv run mypy --strict src/socius_engine/{domain,graph,orchestrator,inference}` | `Success: no issues found in 47 source files` |
| `uv run pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `251 passed` |
| `uv run pytest tests/unit -k "ab_external or synthesizer or prompt_fixes or turn"` | `28 passed` |
| `uv run python tools/audit_repo.py` (= `make audit`) | **`2 fail, 1 warn, 8 info`** — see below |

### Audit status — gate conflict (TD-013), needs the architect

The two FAILs are the benchmark-stamp gate, not a code finding:

```text
FAIL bench  artefacts predate code changes since 8172211… (4 files) benchmarks/results/summary.csv
FAIL bench  artefacts predate code changes since 8172211… (4 files) benchmarks/results/ablations/summary.csv
WARN thesis DOCX is older than its sources (mtime artefact, DOCX bytes identical to main)
```

`check_bench_artifacts` fails for **any** `src/tests/bench` diff after the stamp; here that diff is
exactly `bench/ab_external.py`, `synthesizer.py`, `turn.py` (dead-code removal + loop dedupe) and the
new `tests/unit/test_ab_external.py`. The removal cannot change a benchmark number: the four
removed symbols had no call sites. The cleaner may not re-stamp `benchmarks/results/**`, and
re-running the matrix belongs to the implementer at a code gate. Resolution options for the
architect (recorded as TD-013):

1. **Recommended** — record a one-off waiver in `TASKS.md` (same form as Round 39) that a
   non-behavioural dead-code removal does not lapse the `8172211` artefact stamp; the auditor
   re-checks on `main` and confirms `git diff 8172211..HEAD -- src tests bench` contains no
   behavioural change.
2. Batch this cleanup into the next code gate and re-stamp `summary.csv`/`ablations/summary.csv`
   there (generated artefacts, implementer-owned).
3. Revert commit `ead0adb` and keep only the decisions in `TECH_DEBT.md`.

All other checks are green: lint, format, mypy-strict, 251 tests, and `audit: 0 fail` was observed
on the same tree **before** the cleanup was committed (uncommitted changes are outside the stamp
diff), which is why the conflict only appears at the commit boundary.

Optional tools: `vulture` reports only the recorded candidates/noise after the removal;
`deptry` 49 issues, all recorded in TD-006/TD-007; `pip-audit` only TD-008 (`pytest 8.4.2`).

## Remaining candidates

- TD-005 — `run_tick(..., deadline_ms)` (rejected: documented interface, parked work).
- TD-008 — `pytest` advisory, dev-only; needs a dependency gate.
- TD-009 — `TraceWriter` not closed on the error path in `bench/ab_external.py::_run`.
- TD-011 — P1-5 repeat-dialogue gate (`_repeated_dialogue`, `E_REPEATED_DIALOGUE`) is unwired; the
  architect should schedule it as a feature change.
- TD-010 — DOCX freshness WARN is a worktree mtime artefact, not a repo finding.
- TD-013 — benchmark-stamp gate blocks any code cleanup commit; architect decision required
  (waiver, batch with the next gate, or revert).

## Handoff

CLEANUP BLOCKED — architect decision required.

The gate-policy failure is the benchmark stamp (TD-013), not a cleanup defect. The cleaner did not
edit generated artefacts or weaken the audit. Hand off to the architect for a waiver / defer / revert
decision; the auditor verifies the resulting gate with `Waiver:` in the report.

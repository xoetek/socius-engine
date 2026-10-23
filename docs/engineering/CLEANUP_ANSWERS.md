# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-X2
Lifecycle: cleanup-audit-requested (TASKS.md)
Cleanup commit: ead0adb4c8d2b77886ebbaf03aab78a8f6394293
Evidence commit: 11b19f9430b76a290a7db744e555a1e9132f6749
Remediation commit: 5bfdbeff538dc21f0f624063487a6807c6d1073c
Main merges: 0809e06 (main 99e78a5), 02fa048 (main c99db7e), 74d6739 (main 9c6aa52)
Status update commit: 53c289ba1f7faeee5dfb033840dba42ab2eed9e0
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of X2** (after the Round-42 post-merge PASS), re-verified under the
benchmark-neutral policy, then remediated against cleanup audit round 1 (`AUDIT_REPORT.md`, PARTIAL
at `eef651a`).
Worktree: `.worktrees/chore-x2-s2-contract`, branch `chore/x2-s2-contract`.
Commit: `ead0adb4c8d2b77886ebbaf03aab78a8f6394293` (cleanup code commit). The evidence and
remediation commits' SHAs are recorded in the status block above.
Scope: `docs/engineering/TECH_DEBT.md`, `docs/engineering/CLEANUP_ANSWERS.md`, `bench/ab_external.py`,
`src/socius_engine/orchestrator/{synthesizer,turn}.py`, `tests/unit/test_ab_external.py`, plus the
merge of `main` (`74d6739`).
No generated artefact (`benchmarks/**`, `traces/**`, `world/**`, `docs/*.docx`), thesis source, test
fixture, Cypher file, public function, `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md` or
`AUDIT_ANSWERS.md` was edited.

## Remediation of the cleanup-X2 audit (round 1)

Audited commit `eef651a` was **PARTIAL**. Only the findings in `AUDIT_REPORT.md` §6–7 were addressed;
no new cleanup scope was added.

| Finding | Remediation |
|---|---|
| **B1** branch not synced with current `main` | Follow-up merges `02fa048` (main `c99db7e`) and `0809e06` (main `99e78a5`); `git merge-base --is-ancestor main HEAD` = 0; `scripts/preflight.sh` from `main`: `OK worktree contains main`, `0 fail, 0 warn`. |
| **B2** `bench/**` change had no in-tree identity test | Added `tests/unit/test_ab_external.py::test_assemble_preserves_output_after_the_loop_dedupe`: on two temp copies it runs the old 4-entry sequence on one, calls `_assemble` on both with a shared valid trace, and asserts the two arm `summary.json` files and `ab-summary.json` are byte-identical (and that the stale metrics were recomputed). |
| **B3** gate not formally open | **Resolved by the workflow model**: `TASKS.md` carries `Gate: cleanup-X2`, `Lifecycle: cleanup-audit-requested` and delegates execution status to this file (`Verdict: READY`); the auditor records the audited commit in `AUDIT_REPORT.md`, so it cannot go stale in `TASKS.md`. No architect handoff remains. |
| **B4** three evidence inaccuracies | Corrected below: format count is `143`; the restamp “second pass” now says the bytes are unchanged (the writer still rewrites the same content); the dedupe claim cites the new `_assemble` identity test, not `_restamp_trace`. |

## Human decisions (asked before editing)

| Candidate | Decision | Rationale |
|---|---|---|
| TD-001 `build_turn` / `_turn_id` / `_unused` | **approved — remove** | No callers in `src/`, `tests/`, `bench/` or docs; the archived M9 gate (`archive/TASKS-HISTORY.md`) calls it unused and records `validated_actions_for` as the accepted fix. |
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
| TD-014 `ScriptedAdapter.world_fixture_payload` | **candidate — no cleanup edit** | No caller and a stale docstring, but it is a public reference-adapter helper. Human decision: leave it and record an architect proposition to either wire it as the single demo seed source (tests + CLI) or remove it in an owning feature/API change. |
| TD-015 `ScriptedAdapter._seed` / `_event_cursor` | **candidate — no cleanup edit** | Write-only private state that suggests an intended incremental event drain. Human decision: leave it; proposition to the architect to implement its use or remove it in the owning feature change. |
| TD-016 `vulture` interface noise (`AdapterCapabilities`, adapter protocol methods, `warmup`, Pydantic `model_config`, `generate(**kwargs)`) | **rejected — no change** | Protocol/interface implementations and deliberate duck-typing; `warmup` is covered by `tests/unit/test_inference.py`. |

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
- `tests/unit/test_ab_external.py`: two tests. `test_restamp_changes_only_the_digest` pins the
  checksum-only rewrite (only `recorded_digest` changes, nested `rejected_attempts.error_detail`
  survives, and a second pass leaves the bytes unchanged — the writer still rewrites the same
  content). `test_assemble_preserves_output_after_the_loop_dedupe` pins the `_assemble` dedupe:
  the old 4-entry sequence and the new 2-entry loop produce byte-identical arm summaries and
  `ab-summary.json` (audit round-1 B2/B4).
- `docs/engineering/TECH_DEBT.md`: TD-001–004 and TD-012 recorded `done`; TD-003 evidence extended
  with the identity test; TD-007 widened to the new DEP001 finding; TD-010 evidence refreshed for
  this worktree; TD-011 added as a candidate.

## Why safe

- Every removed symbol is private or unreferenced: `rg -w` over `src/`, `tests/`, `bench/` and docs
  finds no callers (the only non-`vulture` hits are `TASKS.md` text describing them as unused, and the
  `writer_turn_id` graph property, which is unrelated).
- Removing them cannot change behaviour: they had no call sites and no side effects; the four
  behavioural paths (S2 commit, repair loop, truncation retry, degradation report) keep their tests.
- The dedupe is identity-preserving: `ARM_B_DIR == "ab-armB-final"` and
  `ARM_B_S2_DIR == "ab-armB-s2-final"` are the constants used to read the summaries afterwards, and
  `tests/unit/test_ab_external.py::test_assemble_preserves_output_after_the_loop_dedupe` proves the
  old 4-entry sequence and the new 2-entry loop leave byte-identical arm summaries and
  `ab-summary.json` (the `_recompute_arm_metrics` rewrite is idempotent).

## Tests / audit

Run from `.worktrees/chore-x2-s2-contract` (`UV_CACHE_DIR=/tmp/chore-uv`; the in-repo `.runtime`
cache is read-only in this sandbox):

| Command | Output |
|---|---|
| `uv run ruff check .` | `All checks passed!` |
| `uv run ruff format --check .` | `143 files already formatted` |
| `uv run mypy --strict src/socius_engine/{domain,graph,orchestrator,inference}` | `Success: no issues found in 47 source files` |
| `uv run pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `252 passed` |
| `uv run pytest tests/integration -o addopts="" -q -p no:cacheprovider` | `45 passed` |
| `uv run pytest tests/concurrency -o addopts="" -q -p no:cacheprovider` | `6 passed` |
| `uv run pytest tests/unit -k "ab_external or synthesizer or prompt_fixes or turn"` | `29 passed, 210 deselected` |
| `make UV_CACHE_DIR=/tmp/chore-uv2 audit` | **`0 fail, 1 warn, 8 info`** — see below |
| `scripts/preflight.sh` (from `main`) | `0 fail, 0 warn`; `OK worktree contains main` |
| `git merge-base --is-ancestor main HEAD` | rc=0 |

### Audit status — resolved by policy (TD-013)

`check_bench_artifacts` classifies the post-stamp `src`/`tests`/`bench` diff as a benchmark-neutral
cleanup (dead-code removal, loop dedupe, two additive unit tests), so the bench rows are INFO, not
FAIL:

```text
audit: 0 fail, 1 warn, 8 info
INFO bench  stamped 8172211…; benchmark-neutral cleanup since (tests/imports/deletions) benchmarks/results/summary.csv
INFO bench  stamped 8172211…; benchmark-neutral cleanup since (tests/imports/deletions) benchmarks/results/ablations/summary.csv
WARN thesis DOCX is older than its sources (mtime artefact; DOCX bytes identical to main)
```

Policy: benchmark-neutral cleanup does not require a waiver or a re-stamp. The worktree run is
`0 fail, 1 warn, 8 info`; the WARN is the TD-010 checkout-order mtime artefact (DOCX bytes identical
to `main`). The same audit run from `main` is `0 fail, 0 warn, 8 info` (`preflight`), so the warning
is worktree-mtime-only and not a repo finding. No generated artefact is edited.

Optional tools: `vulture` reports only the recorded candidates/noise after the removal;
`deptry` 49 issues, all recorded in TD-006/TD-007; `pip-audit` only TD-008 (`pytest 8.4.2`).

## Remaining candidates

- TD-005 — `run_tick(..., deadline_ms)` (rejected: documented interface, parked work).
- TD-008 — `pytest` advisory, dev-only; needs a dependency gate.
- TD-009 — `TraceWriter` not closed on the error path in `bench/ab_external.py::_run`.
- TD-011 — P1-5 repeat-dialogue gate (`_repeated_dialogue`, `E_REPEATED_DIALOGUE`) is unwired; the
  architect should schedule it as a feature change.
- TD-010 — DOCX freshness WARN is a worktree mtime artefact, not a repo finding.
- TD-013 — **resolved by policy**: benchmark-neutral cleanup is reported as INFO and needs no waiver
  or re-stamp.
- TD-014 — `ScriptedAdapter.world_fixture_payload` is unwired and its docstring is stale; proposition
  to the architect: make it the single demo seed source (tests + CLI) or remove it in an owning
  feature/API change.
- TD-015 — `ScriptedAdapter._seed` / `_event_cursor` are write-only; proposition to the architect:
  implement the incremental event drain/seeded-state use or remove the attributes in the owning
  feature change.
- TD-016 — `vulture` interface noise (protocol methods, `warmup`, Pydantic `model_config`,
  `generate(**kwargs)`); rejected, no change.

## Handoff

CLEANUP READY — benchmark-neutral cleanup; lifecycle `cleanup-audit-requested`.

Audit round-1 findings **B1** (main sync), **B2** (`bench/**` identity test), **B3** (contract
lifecycle vs execution status) and **B4** (evidence) are remediated: the branch contains `main`
(`99e78a5`), `preflight` is `0 fail, 0 warn`, 252/45/6 tests are green, and `make audit` is
`0 fail, 1 warn, 8 info` in the worktree (`0 fail, 0 warn, 8 info` from `main`); the single warning
is the TD-010 DOCX mtime artefact.

No architect handoff remains. The auditor can proceed with `/audit-cleanup` and records the actual
audited commit in `AUDIT_REPORT.md`; no waiver is needed.

# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D50
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d50
Branch: chore/d50
Branch base: 458b9d2 (D50 merge 8c6950d + merge records ee9c997/458b9d2)
Cleanup commit: 122b696b0ab64e8188d1732d0084dada2735f2b6
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D50** (after the Round-101 feature PASS at `686a110`/`7dfd6a2`,
implementation `7dfd6a2`, merge `8c6950d`). Worktree `.worktrees/chore-d50`, branch `chore/d50`,
based on current `main` (`458b9d2`, which carries the D50 merge record and opens cleanup-D50).
`automation/workflow/gate-root.sh --status` reports `Gate: D50`, `Lifecycle: cleanup`, `Branch:
chore/d50`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d50`, `Contains
main: yes`, `Clean: yes`; `git merge-base --is-ancestor main HEAD` returns `rc=0` and `git merge
main` reports `Already up to date.`

**Round-102 remediation:** the cleanup audit FAILed on (1) an unapproved comment-only edit to
`src/socius_engine/simulation/scripted_inference.py:23-25`, which mapped to no TD entry, and
(2) inaccurate quoted `make audit` bench-row output. This remediation reverts that `src/` edit to
`main`, records the stale comment as TD-071 `candidate` for the next code gate (same treatment as
TD-039/TD-056), and corrects the quoted audit output. The cleanup delta is now
register/evidence-only. No test, benchmark, generated artefact, thesis/DOCX, contract
(`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_ANSWERS.md` or `AUDIT_REPORT.md` file was edited.

The merged D50 diff (`8c6950d^1..8c6950d`, feature audited Round-101 PASS at `686a110`/`7dfd6a2`)
implements living-simulation evaluation and dialogue quality:

- T1 evaluation metric block and movement/speech/thread/followup metrics
  (`benchmarks/harness/metrics.py`, `tests/unit/test_d50_evaluation.py`).
- T2 four-arm matrix wiring (`--planner/--no-planner`, `--assemble-matrix`, deterministic
  evaluation/degradation aggregates and summary keys in `benchmarks/harness/ab_external.py`,
  `tests/unit/test_d50_evaluation.py`).
- T3 D22 prompt clause and D21-a 18-tick/0.65 repeat gate (`src/socius_engine/orchestrator/turn.py`,
  `tests/unit/test_d50_dialogue.py` and updated repeat-policy tests).
- T4 degradation reporting rule (`benchmarks/harness/metrics.py`), mock re-stamp, the 12-arm
  provider/base evidence and manifests.

## Clarification / architect decisions

No source edit is applied in this cleanup; the ambiguous/stale findings are recorded as
`candidate` and were **not** deleted or refactored.

| Candidate | Decision | Rationale |
|---|---|---|
| TD-071 `src/socius_engine/simulation/scripted_inference.py:23-24` | **candidate — reverted/not changed** | Round 102 flagged the earlier comment-only edit (`(0.85)` → `(0.65, D50/D21-a)`) as unapproved because it mapped to no TD entry. Reverted to `main`; recorded as TD-071 `candidate` for the next code gate together with TD-056. |
| TD-066 `_logical_arm_group` / `_arm_group` | **candidate — not deduplicated** | `ab_external.py:1011-1013` duplicates `metrics.py:1695-1697` (same `_s<digits>` regex); sharing one helper crosses the metrics/ab_external boundary (TD-054 class), so defer to a code gate or explicit approval. |
| TD-067 `_merge_counts` / `_merge_histogram` | **candidate — not removed** | `metrics.py:1776-1778` duplicates the existing `_merge_histogram` (`:296-298`); a `benchmarks/harness` edit is not docs-only and needs a companion `tests/` change to stay benchmark-neutral (TD-013), so defer. |
| TD-068 `assemble_matrix` `retry_attempts` | **candidate — not removed** | `ab_external.py:1300-1317` accepts an unused parameter (`del retry_attempts`, signature parity with `run_matrix`); no caller passes it. Dropping it is a public helper API simplification needing explicit approval/code gate. |
| TD-069 `scenario_movement` / `_transit_at_horizon` parsing | **candidate — not deduplicated** | `metrics.py:882-930,1360-1397` duplicate CONNECTS/`travel_ticks` validation for two different input shapes (world fixture vs movement descriptor); keep as documented duplication or revisit. |
| TD-070 `tests/unit/test_d50_dialogue.py::_ctx` | **candidate — not removed** | `_ctx(root="barris")` has a dead non-`barris` branch (`:136-137`); every call uses the default. Test-only cleanup deferred, same treatment as TD-041/TD-050. |
| TD-003, TD-007, TD-009, TD-011, TD-035, TD-065 | **line references refreshed only** | D50 shifted `benchmarks/harness/ab_external.py` (`_assemble` `:1838-1845`, constants `:118-119`, `from metrics import` `:60`, `trace` init `:573`, `finally` `:619-629`, `_UsageMeter` `:226-285`, `_run` `:471-496,619-629`) and `src/socius_engine/orchestrator/turn.py` (`_repeated_dialogue` `:636-663`, call/record block `:1079-1109`, observation key `:574`). Statuses stand. |
| TD-008, TD-010, TD-014, TD-015, TD-016, TD-022, TD-031, TD-032, TD-033, TD-034, TD-036, TD-037, TD-038, TD-040, TD-041, TD-042, TD-043, TD-044, TD-045, TD-046, TD-047, TD-048, TD-049, TD-050, TD-051, TD-052, TD-053, TD-054, TD-055, TD-056, TD-057, TD-058, TD-059, TD-060, TD-061, TD-062, TD-063, TD-064 | **unchanged** | Prior decisions stand; none is touched by D50 or by this cleanup. |

## Removed / changed

- `src/socius_engine/simulation/scripted_inference.py`: **reverted to `main`** — the cleanup branch
  no longer changes any source file (Round-102 remediation 1; stale comment recorded as TD-071).
- `docs/engineering/TECH_DEBT.md`: added TD-071 candidate; recorded the Round-102 remediation and
  the corrected `make audit` bench-row evidence; D50-shifted line references for TD-003, TD-007,
  TD-009, TD-011, TD-035 and TD-065 retained.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the stale cleanup-D70 handoff with this
  cleanup-D50 review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract, `README.md` or audit
  file changed.** The cleanup delta is register/evidence-only.

## Why safe

The cleanup delta is documentation-only: it changes no Python statement, runtime behaviour, test
expectation, schema, public API, dependency, Cypher query or benchmark artefact. The only
previously changed source file (`scripted_inference.py`) is now byte-identical to `main`, so
`make audit` reports both bench rows at `INFO ... only docs/artefacts changed since` (mock stamp
`7dfd6a2605691d3b93d03e5f58e8a26567d85e42` stays valid; no re-stamp or waiver). TD-066–TD-071 are
recorded without touching code; existing tests continue to pin the D50 behaviour they describe.

## Tests / audit

Run in `.worktrees/chore-d50` on the cleanup tree. `.venv/bin` provides Python 3.11, ruff and
mypy.

| Command | Output |
|---|---|
| `git merge main` | `Already up to date.` (`rc=0`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `223 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d50-cleaner-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 50 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1075 passed in 3.96s` (`rc=0`) |
| `make audit` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped 7dfd6a2605691d3b93d03e5f58e8a26567d85e42; only docs/artefacts changed since benchmarks/results/summary.csv` and `... benchmarks/results/ablations/summary.csv` |
| `git diff --check` | clean (`rc=0`) |

Environment notes: `vulture`, `deptry` and `pip-audit` are not installed in `.venv` or globally, so
they were not run; `rg`, AST/source inspection and reading of the merged D50 diff found every new
production symbol/helper referenced and no dead imports or unused new test helpers beyond the
recorded TD-070. No Python statement changed relative to the audited D50 tree (the `src/` delta is
reverted), so integration/concurrency were not re-run; the Round-101 feature audit ran the same
tree's `152 passed` integration and `6 passed` concurrency suites green against real Neo4j and CI
remains verifier.

## Remaining candidates

- TD-008 — `pytest` advisory, dev-only; needs a dependency gate.
- TD-010 — DOCX freshness WARN is an mtime check-design limitation (not a repo finding).
- TD-014 — `ScriptedAdapter.world_fixture_payload` (`scripted.py:265-270`) still has no
  production caller/stale docstring; keep pending architect decision.
- TD-015 — `ScriptedAdapter._seed` / `_event_cursor` (`scripted.py:158,161,167,169`) write-only;
  keep pending architect decision.
- TD-022 — `gate-watch.ts:178` always-true `action !== "wait"` condition; candidate, left
  unchanged pending architect decision.
- TD-031 — `synthesizer.py:453-454` unreachable guard in private `_commit_outcome`; candidate,
  left unchanged pending approval or next code gate.
- TD-032 — `tests/unit/test_d41_decision_contract.py:1-13` module header lists only A1–A4, omits
  the T7/A8 sections later in the same file (`:577,706`); candidate, test-docstring-only edit
  deferred.
- TD-033 — `gatekeeper.py:329-331` final `TurnRejected(E_UNSUPPORTED_KIND)` fallback in
  `_base_actions` is unreachable for validated decisions; candidate, source/type change deferred.
- TD-034 — `context_builder.py:215-221` `_authorised` now test-only (`test_context_builder.py:351`);
  candidate, source/test change deferred.
- TD-035 — `turn.py:574` / `tick_engine.py:262` observation key uses random UUID for same-tick
  tie-break; candidate, behavioural prompt-ordering fix deferred.
- TD-036 — `context_builder.py:243-245` missing-`learned_tick` default differs from Cypher;
  candidate, code-gate decision deferred.
- TD-037 — `validators.py:69-74` unreachable secondary kind guard in `memory_proposal_rejection`;
  candidate, left unchanged pending architect decision or code gate.
- TD-038 — `synthesizer.py:614` unreachable final `E_UNSUPPORTED_KIND` fallback in
  `validated_actions_for`; candidate, source/type change deferred to a future code/type gate.
- TD-040 — `synthesizer.py:470-509` / `writer.py:340-368` duplicated relationship-delta
  validation; candidate, intentional two-layer R7 hardening, no refactor applied.
- TD-041 — `tests/integration/test_d39_character.py:199,314` unused `repo` local + tautological
  assert in the T2 test; candidate, test-only cleanup deferred.
- TD-042 — `tests/integration/test_d39_character.py:1-7` test-module header omits the T1 test later
  in the same file; candidate, test-docstring-only edit deferred.
- TD-043 — `graph/repository.py:225-236` + `read/neighbours_s2.cypher` dead reader; candidate,
  public method + registered query, deletion deferred.
- TD-044 — inline Cypher in `migrations.py`, `maintenance.py`, `seed.py` (`:177-455`),
  `orchestrator/conflict_suite.py` (`:93,103,109,119,148,201`); candidate, documented D37
  exceptions for a future code gate.
- TD-045 — `gatekeeper.py:98,102,113-121` `to_validated_actions(..., dropped=None)` silently
  discards drop-eligible proposals when no sink is supplied; candidate, API/behaviour decision
  deferred.
- TD-046 — `validators.py:48-81,496-521` stale `E_PREDICATE_NOT_ALLOWED` repair-hint wording /
  unused hint data on the D43 drop path; candidate, source-string/API refinement deferred.
- TD-047 — `writer.py:663` unused `"task_id"` optional binding in `_params`; candidate, source
  deletion deferred to explicit approval or next code gate.
- TD-048 — `tick_engine.py:88,1035` / `day_clock.py:51,267` misleading same-name
  `_OPEN_TASK_STATUSES` constants; candidate, source rename deferred.
- TD-049 — `activation.py:235-247` unnamed `0.3` need-gate / `0.1` reason-threshold literals;
  candidate, source-only constant extraction deferred to the next code gate.
- TD-050 — `tests/integration/test_d46_ambient.py:141,154` unused `_repo2` binding + weak
  `repo.world_state()` assert; candidate, test-only cleanup deferred.
- TD-051 — `tick_engine.py:700-701` unreachable `gatekeeper is None` guard in `_ambient_beat`;
  candidate, source-only deletion deferred to a future code/type gate or explicit approval.
- TD-052 — `ontology.py:302-312` / `writer.py:398-424` duplicated `AmbientBeat` / writer
  validation that can drift; candidate, shared helper is a refactor for a future code gate.
- TD-053 — `synthesizer.py:362-363` unreachable-false `if fresh is not None` guard in
  `commit_staged`; candidate, source-only deletion deferred.
- TD-054 — `synthesizer.py:309-335` / `tick_engine.py:1029-1047` duplicated `open_tasks` reader
  adaptation; candidate, shared helper is a cross-module refactor deferred.
- TD-055 — `validators.py:292` stale `E_UNKNOWN_ACTION` repair hint omits `PAY_GOLD`; candidate,
  source string deferred to the next code gate / re-stamp.
- TD-056 — `validators.py:422-423` stale D41-T7 comment above the supported-verb guard; candidate,
  comment-only deferred with TD-055.
- TD-057 — `validators.py:464-494` / `gatekeeper.py:280-310` duplicated `PAY_GOLD` snapshot
  preconditions; candidate, two-layer duplication deferred.
- TD-058 — `executor.py:42-53,88-90` `ActionExecutor._move_routes` never cleared; candidate,
  source/behaviour change deferred.
- TD-059 — `tick_engine.py:460-462` unreachable `gatekeeper is None` guard in `_arrival_pass`;
  candidate, source-only deletion deferred.
- TD-060 — `tick_engine.py:565-572,758-765,901-908,1049-1056` four duplicated `_*_gatekeeper`
  helpers; candidate, source refactor deferred.
- TD-061 — `writer.py:668-671` D49-added `arrival_tick`/`from_key` optional bindings unreferenced
  by any template (`path` unused by `T19_arrive`); candidate, source deletion deferred.
- TD-062 — `tick_engine.py:530-541` / `writer.py:634` engine-driven arrival Event `source`
  defaults to `"llm"`; candidate, observability/source change deferred.
- TD-063 — `validators.py:368-379` / `gatekeeper.py:146-154` duplicated in-transit precheck;
  candidate, two-layer duplication deferred.
- TD-064 — `tools/prompt_manifest.py:60` `DEFAULT_CONTEXT_BUDGET` duplicates
  `ContextBuilder.S1_BUDGET`; candidate, tooling change deferred.
- TD-065 — `benchmarks/harness/ab_external.py:226-285` `_UsageMeter` explicit pass-through methods
  beyond production-used `probe`; candidate, interface simplification deferred.
- TD-071 — `src/socius_engine/simulation/scripted_inference.py:23-24` stale repeat-threshold
  comment says `(0.85)` while D50/D21-a set `DIALOGUE_SIMILARITY_THRESHOLD = 0.65` (`turn.py:73`);
  candidate, comment-only `src/` edit deferred to the next code gate with TD-056 (the earlier
  unapproved edit was reverted per Round 102).
- TD-066 — `benchmarks/harness/ab_external.py:1011-1013` / `benchmarks/harness/metrics.py:1695-1697`
  `_logical_arm_group` duplicates `_arm_group`; candidate, cross-module helper dedupe deferred.
- TD-067 — `benchmarks/harness/metrics.py:1776-1778` `_merge_counts` duplicates existing
  `_merge_histogram`; candidate, benchmarks edit deferred to a code gate.
- TD-068 — `benchmarks/harness/ab_external.py:1300-1317` `assemble_matrix` unused
  `retry_attempts` parameter; candidate, public helper API simplification deferred.
- TD-069 — `benchmarks/harness/metrics.py:882-930,1360-1397` duplicated CONNECTS/`travel_ticks`
  parsing in `scenario_movement` and `_transit_at_horizon`; candidate, refactor deferred.
- TD-070 — `tests/unit/test_d50_dialogue.py:136-137` `_ctx` dead non-`barris` branch; candidate,
  test-only cleanup deferred.

## Handoff

CLEANUP READY — commit 122b696b0ab64e8188d1732d0084dada2735f2b6; audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.

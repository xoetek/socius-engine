# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D70
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d70
Branch: chore/d70
Branch base: e4ba654 (D70 merge 450f920 + merge record e4ba654)
Cleanup commit: 6fb353c55d8eea91ff13e561f14ddd79276535f7
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D70** (after the Round-99 feature PASS at `fefbb82`/`d1dca16`,
implementation `e1998c2`/`4e9d3e9`, merge `450f920`). Worktree `.worktrees/chore-d70`, branch
`chore/d70`, based on current `main` (`e4ba654`, which contains the D70 merge record and opens
cleanup-D70). `automation/workflow/gate-root.sh --status` reports `Gate: D70`,
`Lifecycle: cleanup`, `Branch: chore/d70`, `Worktree:
/Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d70`, `Contains main: yes`, `Clean: yes`;
`git merge-base --is-ancestor main HEAD` returns `rc=0` and `git merge main` reports
`Already up to date.` No source, test, benchmark, generated artefact, thesis/DOCX, contract
(`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_ANSWERS.md` or `AUDIT_REPORT.md` file was edited.

The merged D70 diff (`450f920^1..450f920`, feature audited Round-99 PASS at `fefbb82`/`d1dca16`)
implements provider-run efficiency:

- V1 prompt-diff classifier/manifest and V6 eligibility helper (`tools/prompt_manifest.py`,
  `tests/unit/test_prompt_manifest.py`).
- V4 bounded matrix workers with per-arm Neo4j databases, transient 429/5xx retry/backoff and
  partial-attempt cleanup, and V5 usage meter/summary fields (`benchmarks/harness/ab_external.py`,
  `benchmarks/harness/metrics.py`, `tests/unit/test_ab_external.py`,
  `tests/unit/test_ab_metrics.py`).
- R-a one-shot REGENERATE conflict retry with fresh snapshot and R-b rejection detail
  (`orchestrator/turn.py`, `orchestrator/gatekeeper.py`, `graph/writer.py`, new
  `G6_read_node_version.cypher`, `domain/errors.py`, `domain/decision.py`,
  `tests/unit/test_d70_conflict_retry.py`, `tests/integration/test_d70_conflict_retry.py`).
- Provider-reported token usage (`inference/capabilities.py`, `inference/client.py`).
- V6/V3 procedure (`docs/engineering/WORKFLOW.md`), the manifest pair, re-stamped mock summaries
  and the recorded `ab-armB-d70-base`/`ab-armB-d70` provider pair.

## Clarification / architect decisions

No source deletion, refactor or behavioural change was proposed or applied for this cleanup: the
merged D70 diff is clean under `ruff check`, `ruff format --check`, strict `mypy`, `rg`
symbol/placeholder inspection and source/AST reading, with every new production helper referenced
(`arm_database`, `_UsageMeter`, `_usage_block`, `_summary_shaping`, `_summary_result`,
`_validate_workers`, `_is_transient_error`, `_retry_transient`, `_validate_matrix_specs`,
`_load_matrix`, `_matrix_entries`, `_bounded_reason`, `_execute_arm`, `run_matrix`, `_matrix_block`,
`_run_matrix_cli`, `_conflict_detail`, `_conflict_repair_note`, `build_manifest`, `manifest_hashes`,
`evaluate_eligibility`) and no dead imports, unused private helpers or unused new tests. The two
new candidates below are recorded as `candidate`, not edited; no ambiguous deletion/refactor was
proposed, so no blocking approval-queue question was needed and the cleanup delta is
register/evidence-only.

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D70 diff (`450f920`, feature `fefbb82`/`d1dca16`) | **no cleanup deletion/refactor** | `ruff check` / `ruff format --check` and strict `mypy` clean; every new production symbol/helper is referenced or test-pinned; no dead imports, unused private helpers or stale comments introduced beyond the recorded candidates. |
| TD-009 `ab_external.py::_run` | **done — resolved by merged D70** | D70's B3 remediation initialises `trace` before the `try` (`ab_external.py:508`) and closes it in the `finally` beside the driver/models (`:593-603`), so a mid-run failure cannot leave the trace writer unflushed before arm-level retry cleanup; exercised by `tests/unit/test_ab_external.py::test_matrix_retry_recovers_from_real_run_mid_run_429`. |
| TD-064 `tools/prompt_manifest.py:60` | **candidate — not changed** | `DEFAULT_CONTEXT_BUDGET = 1200` duplicates `ContextBuilder`/`S1_BUDGET = 1200` (`context_builder.py:23`); aligning it with `S1_BUDGET` (value-preserving today) or documenting a fixed baseline is a `tools/` change for the next tooling/code gate. |
| TD-065 `benchmarks/harness/ab_external.py:249-269` | **candidate — not removed** | `_UsageMeter.probe` is production-used (TurnRunner/MemorySynthesizer capability probe through the meter), while explicit pass-through `warmup`/`resolve_model_id`/`close` are only exercised by `test_usage_meter_forwards_client_attributes`; `__getattr__` already forwards. Removing test-pinned wrapper methods is an interface simplification for a future code gate or explicit approval. |
| TD-003, TD-004, TD-007 | **line/path references refreshed only** | D70 moved `benchmarks/harness/ab_external.py` constants/imports: `_assemble` `:1414`, arm constants `:104-105`, `from metrics import` `:50`. |
| TD-011, TD-035, TD-040, TD-047, TD-052, TD-061, TD-062 | **line references refreshed only** | D70 shifted `turn.py` (`_repeated_dialogue` `:632-655`, call/record block `:1075-1102`, `obs:` key `:570`), `writer.py` (`_change_relation_params` `:340-368`, `_ambient_beat_params` `:398-424`, `_params` optional tuple `:641-672`/`task_id` `:663`/`travel_ticks` `:667`/`path` `:668`/`arrival_tick` `:669`/`arrive_event_key` `:670`/`from_key` `:671`, `_arrive_params` `:557`, `$source` default `:634`). Statuses stand. |
| TD-005, TD-008, TD-010, TD-014, TD-015, TD-016, TD-022, TD-031, TD-032, TD-033, TD-034, TD-036, TD-037, TD-038, TD-041, TD-042, TD-043, TD-044, TD-045, TD-046, TD-048, TD-049, TD-050, TD-051, TD-053, TD-054, TD-055, TD-056, TD-057, TD-058, TD-059, TD-060, TD-063 | **unchanged** | Prior decisions stand; none is touched by D70 or by this cleanup. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: marked TD-009 **done** (fixed by merged D70); added TD-064
  (`DEFAULT_CONTEXT_BUDGET` duplicates `S1_BUDGET`) and TD-065 (`_UsageMeter` explicit pass-through
  methods beyond production-used `probe`), both `candidate`; refreshed D70-shifted line/path
  references for TD-003, TD-004, TD-007, TD-011, TD-035, TD-040, TD-047, TD-052, TD-061 and
  TD-062; appended the cleanup-D70 deterministic review record.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the stale cleanup-D49 handoff with this
  cleanup-D70 review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract, `README.md` or audit
  file changed.** The cleanup delta is docs-only (`TECH_DEBT.md`, `CLEANUP_ANSWERS.md`).

## Why safe

The cleanup is register/evidence-only: it changes no executable code, tests, Cypher query, schema,
public API, dependency, benchmark artefact, thesis source or DOCX. It cannot change runtime
behaviour or benchmark numbers; the mock stamp
`4e9d3e9133ac12932b5c187eec3c4090687190af` remains valid (`make audit` reports both bench rows as
`INFO ... only docs/artefacts changed since`) and no re-stamp or waiver is needed. TD-009 is
recorded as resolved by the merged D70 code; TD-064/TD-065 record maintenance candidates without
touching `src/`, `tools/`, `benchmarks/` or `tests/`.

## Tests / audit

Run in `.worktrees/chore-d70` on the cleanup tree. `.venv/bin` provides Python 3.11, ruff and
mypy.

| Command | Output |
|---|---|
| `git merge main` | `Already up to date.` |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `221 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d70-cleaner-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 50 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1055 passed in 3.83s` (`rc=0`) |
| `make audit` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped 4e9d3e9133ac12932b5c187eec3c4090687190af; only docs/artefacts changed since ...` |
| `git diff --check` | clean (`rc=0`) |

Environment notes: `vulture`, `deptry` and `pip-audit` are not installed in `.venv` or globally,
so they were not run; `rg`, placeholder scan and AST/source inspection found no dead imports,
unused new helpers or stale comments beyond TD-064/TD-065. No Python code changed, so
integration/concurrency were not re-run; the Round-99 feature audit ran the same tree's
`152 passed` integration and `6 passed` concurrency suites green against real Neo4j and CI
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
- TD-035 — `turn.py:570` / `tick_engine.py:262` observation key uses random UUID for same-tick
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
  preconditions; candidate, two-layer duplication/deferred refactor.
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
  candidate, two-layer duplication/deferred refactor.
- TD-064 — `tools/prompt_manifest.py:60` `DEFAULT_CONTEXT_BUDGET` duplicates
  `ContextBuilder.S1_BUDGET`; candidate, tooling change deferred.
- TD-065 — `benchmarks/harness/ab_external.py:249-269` `_UsageMeter` explicit pass-through methods
  beyond production-used `probe`; candidate, interface simplification deferred.

## Handoff

CLEANUP READY — commit 6fb353c55d8eea91ff13e561f14ddd79276535f7 (evidence SHA recorded in the follow-up commit); audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.

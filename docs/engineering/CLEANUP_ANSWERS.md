# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D56
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d56
Branch: chore/d56
Branch base: 783a2b9 (D56 merge d02ff11 + merge record 783a2b9)
Cleanup commit: 8fb014e6af0daaa5b51bd2743d261eb89b555a36
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D56** (after the Round-118 feature PASS at `c3706ca`, implementation
`4377942` + regression test `1f928d6` + evidence `11e034f`, merge `d02ff11`). Worktree
`.worktrees/chore-d56`, branch `chore/d56`, based on current `main` (`783a2b9`, which carries the
D56 merge record and opens cleanup-D56). `automation/workflow/gate-root.sh --status` reports
`Gate: D56`, `Lifecycle: cleanup`, `Branch: chore/d56`,
`Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d56`, `Contains main: yes`,
`Clean: yes`; `git merge main` reports `Already up to date.`

The merged D56 diff (`d02ff11^1..d02ff11^2`, feature audited Round-118 PASS at `c3706ca`) implements
societal scale mode (integration roadmap #4):

- T1/A1-D2 deterministic off-stage routine (`domain/routine.py`: closed `ROUTINE_KINDS`,
  `routine_kind_for`, validated `RoutineRecord`; `TickReport.routine` replay state covered by the
  digest; `TickEngine._routine_records` one sorted record per deferred agent; no prompt/schema
  change and no extra character-state write).
- T2-A2 additive `society` metrics block (`benchmarks/harness/metrics.py::society_from_reports`,
  `trust_graph_shape`, `_trust_graph_block`, `metrics_from_reports(trust_graph=...)`; reused by
  `benchmarks/harness/scale.py`, `benchmarks/harness/ab_external.py` and the `socius bench` rows;
  `GraphRepository.graph_shape()` + `read/graph_shape.cypher`).
- T3-A3 deterministic 20-agent fixture (`simulation/worldgen.py` CONNECTS routes, items, PRACUJE_W
  facts, satisfiable `item_owned` task conditions; `scenarios/scale-20.json`) and harness honesty
  (`ab_external.py --scenario/--batch-size/--budget-tokens`, `declared_budget_tokens`/`budget_ok`/
  `incomplete`, roster/scenario/batch size/model tiers/cost/society; `Settings.cognitive_budget`
  wiring in `api/engine.py`, `cli/commands/run.py`, `cli/commands/bench.py`).
- T4-A4 recorded 20-agent provider scale probe under
  `benchmarks/results/external/d56-scale-probe/**`.
- T5-A5 manifest pair (`benchmarks/results/external/ab-d56-manifests/**`) + eligibility and
  re-stamped mock summaries.
- New D56 unit/integration tests and `docs/engineering/API.md`.

## Clarification / architect decisions

The cleaner attempted blocking approval-queue requests for every ambiguous D56 candidate before any
source or test edit:

```bash
node automation/workflow/approvals.mjs request --role cleaner --gate cleanup-D56 --id C-1 \
  --blocking --question "TD-095: src/socius_engine/orchestrator/tick_engine.py:1235-1243
  _routine_records filters deferred agents with 'if agent_key not in active', but
  ActivationPlan.active/deferred are disjoint by construction in all three scheduler paths
  (activation.py:127-151, 198-205; fail_closed_plan active=()); only a custom plan subclass can
  overlap. Delete the always-true filter, keep it as a defensive guard, or defer?" \
  --options "delete,keep,defer" --default "defer"
```

and C-2..C-5 for TD-096..TD-100. The sandbox denied every write to
`.runtime/approvals/cleanup-D56.jsonl` (`EPERM`, the same constraint recorded for
cleanup-D37/D47/D53/D54/D55), so **no answer is recorded** and, per cleaner policy, **no source,
test, benchmark or harness deletion/refactor is applied**. Every candidate stays `candidate` in
`TECH_DEBT.md`.

| Candidate | Question asked (queue write denied) | Decision | Rationale |
|---|---|---|---|
| TD-095 `src/socius_engine/orchestrator/tick_engine.py:1235-1243` | C-1 delete/keep/defer: remove always-true `if agent_key not in active` filter in `_routine_records` | **candidate — not deleted** | `ActivationPlan.active`/`.deferred` are disjoint in `ActivationScheduler.plan`, `_default_plan` and `fail_closed_plan` (`active=()`); only a custom plan subclass can overlap. Same defensive-guard class as TD-033/TD-037/TD-038/TD-051/TD-053/TD-059/TD-090; no decision could be recorded. |
| TD-096 `src/socius_engine/simulation/worldgen.py:74,128-130` | C-2 refactor/keep/defer: facts loop recomputes `locs[i % len(locs)]` duplicating the `LOCATED_IN` derivation at `:74` | **candidate — not refactored** | Value-preserving refactor, but a `src/` edit needs approval and a companion test to stay benchmark-neutral (TD-013); the generator is pinned byte-for-byte by `test_d56_worldgen.py`. |
| TD-097 `benchmarks/harness/scale.py:163-164`, `ab_external.py:747-761`, `cli/commands/bench.py:428-437` | C-3 consolidate/keep/defer: three callers build the injected trust-graph mapping differently and `metrics._trust_graph_block` re-normalises them | **candidate — not consolidated** | Maintenance duplication (same class as TD-066/TD-069); consolidating is a harness/CLI refactor and `bench.py` is `src/`. |
| TD-098 `tests/unit/test_d56_routine_tick.py:478-491` | C-4 cleanup/keep/defer: `_FakeRoles.closed` write-only test-double attribute | **candidate — not removed** | Test-only dead attribute (same class as TD-086/TD-087); not asserted by any test. |
| TD-099 `tests/unit/test_d56_ab_scale.py:307-314` | C-4 cleanup/keep/defer: `inspect.getsource`/regex source-text assertions for the scale scheduler wiring/default | **candidate — not changed** | Test-only brittleness; replacing with behavioural/parsed-default assertions needs approval. |
| TD-100 `src/socius_engine/cli/commands/bench.py:119-140` | C-5 simplify/keep/defer: untested `except ImportError` `sys.path` fallback in `_society_block` | **candidate — not changed** | Dead-in-repo fallback (same class as TD-091); simplifying is a `src/` edit that needs a companion test. |
| TD-101, TD-102 | (recorded, not asked) audit A10 #4 stale `scale.py` `--real-provider` docstring and A10 #3 `TraceWriter` append-mode pitfall | **candidate — not changed** | A10 records observations only; both are pre-existing and behavioural/docstring changes outside a docs-only cleanup. |
| TD-005, TD-035, TD-038, TD-039, TD-043, TD-048, TD-051, TD-053, TD-054, TD-059, TD-060, TD-062, TD-065, TD-066, TD-067, TD-068, TD-069, TD-074, TD-081, TD-083, TD-089, TD-090, TD-093, TD-094 | (line references only) | **refreshed** | D56 shifted `tick_engine.py` (+23 net), `benchmarks/harness/metrics.py` (+272), `benchmarks/harness/ab_external.py` (+246), `api/engine.py` (+2), `graph/repository.py` (+12), `domain/decision.py` (+5); the current line references are recorded in each row with the D56 shift note. |
| TD-008, TD-010, TD-014, TD-015, TD-016, TD-022, TD-030, TD-031, TD-032, TD-033, TD-034, TD-036, TD-037, TD-040, TD-041, TD-042, TD-044, TD-045, TD-046, TD-047, TD-049, TD-050, TD-052, TD-056, TD-057, TD-058, TD-061, TD-063, TD-064, TD-070, TD-071, TD-072, TD-073, TD-075, TD-076, TD-077, TD-078, TD-079, TD-080, TD-082, TD-084, TD-085, TD-086, TD-087, TD-088, TD-091, TD-092 | — | **unchanged** | Prior decisions stand; D56 did not shift their referenced lines (or the referenced file is outside the D56 diff). |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-095..TD-102 (`candidate` rows); refreshed
  D56-shifted line references for TD-005, TD-035, TD-038, TD-039, TD-043, TD-048, TD-051, TD-053,
  TD-054, TD-059, TD-060, TD-062, TD-065, TD-066, TD-067, TD-068, TD-069, TD-074, TD-081, TD-083,
  TD-089, TD-090, TD-093 and TD-094; added the cleanup-D56 last-review section.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D55 handoff with this cleanup-D56
  review and READY evidence.
- **No source, test, benchmark, harness, generated artefact, scenario fixture, thesis/DOCX, contract
  (`TASKS.md`, `BACKLOG.md`), `README.md` or audit file changed.** The cleanup delta is
  register/evidence-only.

## Why safe

The cleanup delta is documentation-only: it changes no Python statement, runtime behaviour, test
expectation, schema, public API, dependency, Cypher query, scenario fixture or benchmark artefact.
`tools/audit_repo.py` reports both bench rows at
`INFO bench stamped 1f928d6f4fab953b8f26f41a929df0d7ee1684c7; only docs/artefacts changed since`
(mock stamp stays valid; no re-stamp or waiver). TD-095..TD-102 are recorded without touching code;
the D56 tests continue to pin the off-stage routine, society metrics, scale fixture and provider
probe flag behaviour they describe. `docs/engineering/TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`
and `AUDIT_ANSWERS.md` were not edited by the cleaner.

## Tests / audit

Run in `.worktrees/chore-d56` on the cleanup tree. `.venv/bin` provides Python 3.11, ruff and mypy.

| Command | Output |
|---|---|
| `automation/workflow/gate-root.sh --status` | `Gate: D56`, `Lifecycle: cleanup`, `Branch: chore/d56`, worktree matches, `Contains main: yes`, `Clean: yes` |
| `git merge main` | `Already up to date.` (`rc=0`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `260 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d56-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 93 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1266 passed in 6.32s` (`rc=0`) |
| `make audit` (`tools/audit_repo.py`) | `audit: 0 fail, 1 warn, 9 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped 1f928d6f4fab953b8f26f41a929df0d7ee1684c7; only docs/artefacts changed since ...` |
| `git diff --check` | clean (`rc=0`) |

Environment notes: without clearing the env vars, `pytest` fails only
`tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key` because the sandbox/dev
environment exports `LLM_API_KEY`/`LLM_SYSTEM2_API_KEY`; clearing them gives `1266 passed`.
`vulture`, `deptry` and `pip-audit` are not installed in `.venv` and the sandbox blocks pypi (same as
cleanup-D53/D54/D55), so they were not run; `rg` plus AST unused-import/local/symbol inspection
found every new D56 production symbol/helper referenced and no dead imports or unused new test
helpers beyond TD-098/TD-099. No Python statement changed relative to the audited D56 tree, so
integration and concurrency were not re-run; the Round-118 feature audit ran the same tree's
integration suite green (`173 passed`) and `6 passed` concurrency, and CI remains verifier.

## Remaining candidates

- TD-008 — `pytest` advisory, dev-only; needs a dependency gate.
- TD-010 — DOCX freshness WARN is an mtime check-design limitation, not a repo finding.
- TD-014 — `ScriptedAdapter.world_fixture_payload` (`scripted.py:265-270`) has no production
  caller/stale docstring; keep pending architect decision.
- TD-015 — `ScriptedAdapter._seed` / `_event_cursor` (`scripted.py:158,161,167,169`) write-only.
- TD-022 — `gate-watch.ts:178` always-true `action !== "wait"` condition.
- TD-030 — `gatekeeper.py:352-353` incomplete `_current_location` docstring.
- TD-031 — `synthesizer.py:484-485` unreachable guard in private `_commit_outcome`.
- TD-032 — `tests/unit/test_d41_decision_contract.py:1-13` incomplete module header.
- TD-033 — `gatekeeper.py:349` unreachable final `E_UNSUPPORTED_KIND` fallback.
- TD-034 — `context_builder.py:243-249` `_authorised` now test-only.
- TD-036 — `context_builder.py:271-273` missing-`learned_tick` default differs from Cypher.
- TD-037 — `validators.py:81-86` unreachable secondary kind guard.
- TD-038 — `synthesizer.py:645` unreachable final `E_UNSUPPORTED_KIND` fallback.
- TD-040 — `synthesizer.py:501-538` / `writer.py:354-410` duplicated relationship-delta validation.
- TD-041 — `tests/integration/test_d39_character.py:199,314` unused `repo` local + tautological
  assert.
- TD-042 — `tests/integration/test_d39_character.py:1-7` incomplete module header.
- TD-043 — `graph/repository.py:240-251` + `read/neighbours_s2.cypher` dead reader.
- TD-044 — inline Cypher in `migrations.py`, `maintenance.py`, `seed.py` (`:185-461`),
  `orchestrator/conflict_suite.py` (`:93,103,109,119,148,201`).
- TD-045 — `gatekeeper.py:100,104,121-122` optional `dropped` sink silently discards drops.
- TD-046 — `validators.py:60-119,713-735` stale `E_PREDICATE_NOT_ALLOWED` hint / unused hint data.
- TD-047 — `writer.py:679` unused `"task_id"` optional binding in `_params`.
- TD-048 — `tick_engine.py:99,1542` / `day_clock.py:51,267` same-name `_OPEN_TASK_STATUSES`.
- TD-049 — `activation.py:235-247` unnamed need-gate/reason-threshold literals.
- TD-050 — `tests/integration/test_d46_ambient.py:141,154` unused `_repo2` + weak assert.
- TD-051 — `tick_engine.py:1160-1161` unreachable `gatekeeper is None` guard in `_ambient_beat`.
- TD-052 — `ontology.py:316-326` / `writer.py:412-439` duplicated `AmbientBeat` validation.
- TD-053 — `synthesizer.py:393-394` unreachable-false `fresh is not None` guard.
- TD-054 — `synthesizer.py:340-366` / `tick_engine.py:1536-1554` duplicated `open_tasks` reader.
- TD-056 — `validators.py:639-640` stale D41-T7 comment.
- TD-057 — `validators.py:681-710` / `gatekeeper.py:294-324` duplicated `PAY_GOLD` preconditions.
- TD-058 — `executor.py:44,50-58,93-95` `ActionExecutor._move_routes` never cleared.
- TD-059 — `tick_engine.py:853-854` unreachable `gatekeeper is None` guard in `_arrival_pass`.
- TD-060 — `tick_engine.py:957-964,1217-1224,1380-1387,1556-1563` four duplicated `_*_gatekeeper`
  helpers.
- TD-061 — `writer.py:684-687` unreferenced `arrival_tick`/`from_key` optional bindings.
- TD-062 — `tick_engine.py:922-933` / `writer.py:649` arrival Event `source` defaults to `"llm"`.
- TD-063 — `validators.py:338-355,585-596` / `gatekeeper.py:148-156` duplicated in-transit
  precheck.
- TD-064 — `tools/prompt_manifest.py:60` `DEFAULT_CONTEXT_BUDGET` duplicates `S1_BUDGET`.
- TD-065 — `benchmarks/harness/ab_external.py:277-354` `_UsageMeter` extra pass-throughs.
- TD-066 — `ab_external.py:1188-1190` / `metrics.py:2153-2155` `_logical_arm_group` duplicates
  `_arm_group`.
- TD-067 — `metrics.py:2234-2236` `_merge_counts` duplicates `_merge_histogram` (`:308-310`).
- TD-068 — `ab_external.py:1477-1494` `assemble_matrix` unused `retry_attempts`.
- TD-069 — `metrics.py:1057-1105,1535-1611` duplicated CONNECTS/`travel_ticks` parsing.
- TD-070 — `tests/unit/test_d50_dialogue.py:136-137` `_ctx` dead non-`barris` branch.
- TD-071 — `src/socius_engine/simulation/scripted_inference.py:23-24` stale repeat-threshold
  comment (`turn.py:87`).
- TD-072 — `writer.py:660` unused `"what"` optional binding in `_params`.
- TD-073 — `conditions.py:202` unreachable final `return None` in `evaluate_condition`.
- TD-074 — `validators.py:258-305` `_cypher_leak_pointer` dialogue-field mismatch.
- TD-075 — `read/T21_delivery_guard.cypher` test-only, retained by the D51 contract.
- TD-076 — `validators.py:309-316,431-437` unused `IntentDecisionResolution.decision`/`.raw_intent`
  fields.
- TD-077 — `validators.py:266-275,289-296` unreachable `IntentAction` branches in
  `_decision_text`/`_cypher_leak_pointer` after pre-resolution.
- TD-078 — `domain/intent.py:100-102,206-210,213-219,236-238` unreachable/duplicated defensive
  resolver guards.
- TD-079 — `turn.py:904-1011` `_commit_recorded` duplicates commit/report path and drops replay
  diagnostics.
- TD-080 — `api/adapter_loading.py:96-98` dead private helper `_registered_adapter_names`.
- TD-081 — `api/engine.py:230-240` dead private helper `_close_all`.
- TD-082 — `cli/commands/common.py:32` public `WORLD_DIR` export now unused.
- TD-083 — `api/adapter_loading.py`/`api/engine.py:675-683` duplicated capabilities read and
  resolution branches.
- TD-084 — `graph/provisioning.py:1-12,79-90` duplicated Community RBAC docstring.
- TD-085 — `tests/unit/test_d53_packaging.py:141-142` single-iteration loop.
- TD-086 — `api/mock.py:30-33` `AgentMockInference._agents` retained, read only in `__init__`.
- TD-087 — `testing/skeleton.py:39,43,65` `AdapterSkeleton._last_tick_end` write-only private state.
- TD-088 — `testing/conformance.py:248,263-265,282-284,323` repeated `ConformanceReport` returns.
- TD-089 — `tests/unit/test_d54_recorded_ingress.py:202-224` `_expected_id` duplicates canonical
  payload composition in `tick_engine._external_row` (`:778-832`).
- TD-090 — `api/engine.py:623` always-true `isinstance(self._tick_engine, TickEngine)` guard in
  `SociusEngine.rewind`.
- TD-091 — `benchmarks/harness/latency_probe.py:85-88` now-dead `ImportError` fallback for
  `INTERACTIVE_MAX_ATTEMPTS`.
- TD-092 — `api/session.py:62-65` unused public `SESSION_*_FILE` aliases.
- TD-093 — `api/engine.py:180-197` / `tick_engine.py:196-214` duplicated target-id normalisation.
- TD-094 — `api/engine.py:778-783` / `tick_engine.py:240-245` duplicated
  `interactive_system2_every` validation.
- TD-095 — `tick_engine.py:1235-1243` always-true `if agent_key not in active` filter in
  `_routine_records`.
- TD-096 — `simulation/worldgen.py:74,128-130` facts loop recomputes the `LOCATED_IN` location
  derivation.
- TD-097 — `benchmarks/harness/scale.py:163-164`, `ab_external.py:747-761`,
  `cli/commands/bench.py:428-437` trust-graph mapping built three ways / re-normalised in
  `metrics._trust_graph_block`.
- TD-098 — `tests/unit/test_d56_routine_tick.py:478-491` `_FakeRoles.closed` write-only test-double
  attribute.
- TD-099 — `tests/unit/test_d56_ab_scale.py:307-314` source-text `inspect.getsource`/regex
  assertions for the scale scheduler wiring/default.
- TD-100 — `cli/commands/bench.py:119-140` untested `except ImportError` `sys.path` fallback in
  `_society_block`.
- TD-101 — `benchmarks/harness/scale.py:6,220-225` stale `--real-provider` docstring (audit A10 #4).
- TD-102 — `src/socius_engine/telemetry/tracing.py:24-28` + `cli/commands/bench.py:345-395`
  `TraceWriter` append-mode pitfall for repeated `socius bench` runs (audit A10 #3).

Audit A10 #1 (initial routine-only window), #2 (sparse generated trust graph), #5 (probe budget
headroom) and #6 (probe traces gitignored) are behaviour/fixture/content/policy observations, not
cleanup edits; left to the feature/architect gates.

## Handoff

CLEANUP READY — commit 8fb014e6af0daaa5b51bd2743d261eb89b555a36 (evidence SHA recorded in the follow-up commit); audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.

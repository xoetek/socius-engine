# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D54
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d54
Branch: chore/d54
Branch base: ecbe091 (D54 merge 042891a + merge record ecbe091)
Cleanup commit: 5c560f049aaeb474f971a1399d5c07d752dad2c1
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D54** (after the Round-111 feature PASS at `0562ada`, implementation
`10367e1` + remediation `8c4f407`, merge `042891a`). Worktree `.worktrees/chore-d54`, branch
`chore/d54`, based on current `main` (`ecbe091`, which carries the D54 merge record and opens
cleanup-D54). `automation/workflow/gate-root.sh --status` reports `Gate: D54`, `Lifecycle: cleanup`,
`Branch: chore/d54`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d54`,
`Contains main: yes`, `Clean: yes`; `git merge main` reports `Already up to date.`

The merged D54 diff (`f1a0815..042891a`, feature audited Round-111 PASS at `fac50f6`/`0562ada`)
implements recorded ingress, adapter failures and tick budget (integration roadmap #2) with the
P3-slice conformance kit:

- T1/R1 recorded external ingress fields (`ExternalEventRecord`, `TickReport.external_events`,
  `external_events_skipped`) with deterministic `event_id`/`occurred_at` and bounded/redacted
  payload summaries (`domain/decision.py`, `orchestrator/tick_engine.py`).
- T2/R2 digest exclusions for `external_events`, `external_events_skipped`, `adapter_failures`
  (`domain/decision.py`).
- T3/R3 typed bounded `AdapterFailure` records per call phase (`AdapterCallPhase`), including the
  previously uncalled `on_tick_end`, never aborting the tick (`domain/decision.py`,
  `tick_engine.py`) and adapter-failure metrics (`benchmarks/harness/metrics.py`).
- T4/R4 `deadline_ms` validation/enforcement via `asyncio.wait_for` with typed timeout records
  (`tick_engine.py`).
- T5/R5 recorded-ingress replay without calling `drain_external_events`, with live/replay payload
  parity (`tick_engine.py`, `api/engine.py`).
- R6 P3-slice `socius_engine.testing` conformance runner, `AdapterSkeleton`, `QUICKSTART_SNIPPET`
  (`testing/{__init__,conformance,skeleton,quickstart}.py`, `docs/engineering/API.md`).
- New D54 unit/contract tests, manifest pair, re-stamped mock summaries.

## Clarification / architect decisions

The cleaner attempted to ask the architect before deleting or refactoring anything ambiguous, using
the blocking approval queue:

```bash
node automation/workflow/approvals.mjs request --role cleaner --blocking --gate cleanup-D54 \
  --question "TD-087: AdapterSkeleton._last_tick_end ... Delete the write-only private attribute, keep it, or defer?" \
  --options "delete,keep,defer" --default "defer"
```

The sandbox denied the write to `.runtime/approvals/cleanup-D54.jsonl` (`EPERM`, the same constraint
recorded in TD-043/TD-053 for cleanup-D37/D47/D53), so **no answer is recorded** and, per cleaner
policy, **no source or test deletion/refactor is applied**. Every candidate stays `candidate` in
`TECH_DEBT.md`.

| Candidate | Question asked (queue write denied) | Decision | Rationale |
|---|---|---|---|
| TD-087 `src/socius_engine/testing/skeleton.py:39,43,65` | delete/keep/defer: remove write-only private attribute `AdapterSkeleton._last_tick_end` | **candidate — not deleted** | No reader anywhere (`rg -n '_last_tick_end' src tests` finds only the three writes); private dead state in the public reference skeleton. Deletion would be benchmark-neutral, but no decision could be recorded. |
| TD-088 `src/socius_engine/testing/conformance.py:248,263-265,282-284,323` | (recorded, not asked) repeated `ConformanceReport(...)` return construction across four paths | **candidate — not refactored** | Maintenance duplication; consolidating is a source refactor beyond the docs-only cleanup scope. |
| TD-089 `tests/unit/test_d54_recorded_ingress.py:202-224` | (recorded, not asked) `_expected_id` duplicates canonical payload JSON composition in `tick_engine._external_row` | **candidate — not deduplicated** | Independent test oracle is deliberate for the deterministic-id assertion; keep or share only in a future code/test gate. |
| TD-005, TD-035 | (resolved by merged D54, no deletion needed) | **done** | D54 validates/enforces `deadline_ms` (`tick_engine.py:283-284,287,531-556`) and ingests adapter rows with deterministic `record.event_id` (`:573-575`, `:631-638`), so the parked tick-budget and random-UUID observation-key findings are resolved. |
| TD-038, TD-039, TD-048, TD-051, TD-054, TD-059, TD-060, TD-062, TD-066, TD-067, TD-069, TD-081, TD-083 | (line references only) | **refreshed** | D54 shifted `tick_engine.py` (+194 lines), `domain/decision.py` (+51), `api/engine.py` (+12) and `benchmarks/harness/metrics.py` (+17); current line references recorded in each row. |
| TD-008, TD-010, TD-014, TD-015, TD-016, TD-022, TD-030–TD-034, TD-036, TD-037, TD-040–TD-047, TD-049, TD-050, TD-052, TD-053, TD-056–TD-058, TD-061, TD-063–TD-065, TD-068, TD-070–TD-080, TD-082, TD-084–TD-086 | — | **unchanged** | Prior decisions stand; D54 did not shift their referenced lines. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-087..TD-089 (`candidate` rows); marked TD-005 and
  TD-035 `done` via merged D54; refreshed D54-shifted line references for TD-005, TD-038, TD-039,
  TD-048, TD-051, TD-054, TD-059, TD-060, TD-062, TD-066, TD-067, TD-069, TD-081 and TD-083; added
  the cleanup-D54 last-review section.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D53 handoff with this cleanup-D54
  review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract (`TASKS.md`,
  `BACKLOG.md`), `README.md` or audit file changed.** The cleanup delta is register/evidence-only.

## Why safe

The cleanup delta is documentation-only: it changes no Python statement, runtime behaviour, test
expectation, schema, public API, dependency, Cypher query or benchmark artefact. `make audit`
reports both bench rows at `INFO bench stamped 8c4f407ffa7fd8bab9a2e0c5d53bf028b574ac86; only
docs/artefacts changed since` (mock stamp stays valid; no re-stamp or waiver). TD-087..TD-089 are
recorded without touching code; existing D54 tests continue to pin the recorded-ingress, adapter
failure, tick budget and conformance-kit behaviour they describe.

## Tests / audit

Run in `.worktrees/chore-d54` on the cleanup tree. `.venv/bin` provides Python 3.11, ruff and mypy.

| Command | Output |
|---|---|
| `automation/workflow/gate-root.sh --status` | `Gate: D54`, `Lifecycle: cleanup`, `Branch: chore/d54`, worktree matches, `Contains main: yes`, `Clean: yes` |
| `git merge main` | `Already up to date.` (`rc=0`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `247 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d54c-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 91 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1206 passed in 5.96s` (`rc=0`) |
| `make audit` | `audit: 0 fail, 1 warn, 9 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped 8c4f407ffa7fd8bab9a2e0c5d53bf028b574ac86; only docs/artefacts changed since ...` |
| `git diff --check` | clean (`rc=0`) |

Environment notes: `vulture`, `deptry` and `pip-audit` are not installed in `.venv` and the sandbox
blocks pypi (same as cleanup-D53), so they were not run; `rg` plus AST unused-import/local and
symbol-reference inspection found every new D54 production symbol/helper referenced and no dead
imports or unused new test helpers beyond TD-087..TD-089. No Python statement changed relative to
the audited D54 tree, so integration and concurrency were not re-run; the Round-111 feature audit
ran the same tree's `169 passed` integration and `6 passed` concurrency suites green and CI remains
verifier.

## Remaining candidates

- TD-008 — `pytest` advisory, dev-only; needs a dependency gate.
- TD-010 — DOCX freshness WARN is an mtime check-design limitation, not a repo finding.
- TD-014 — `ScriptedAdapter.world_fixture_payload` (`scripted.py:265-270`) has no production
  caller/stale docstring; keep pending architect decision.
- TD-015 — `ScriptedAdapter._seed` / `_event_cursor` (`scripted.py:158,161,167,169`) write-only.
- TD-022 — `gate-watch.ts:178` always-true `action !== "wait"` condition.
- TD-030 — `gatekeeper.py:352-353` incomplete `_current_location` docstring.
- TD-031 — `synthesizer.py:453-454` unreachable guard in private `_commit_outcome`.
- TD-032 — `tests/unit/test_d41_decision_contract.py:1-13` incomplete module header.
- TD-033 — `gatekeeper.py:349` unreachable final `E_UNSUPPORTED_KIND` fallback.
- TD-034 — `context_builder.py:243-249` `_authorised` now test-only.
- TD-036 — `context_builder.py:271-273` missing-`learned_tick` default differs from Cypher.
- TD-037 — `validators.py:81-86` unreachable secondary kind guard.
- TD-038 — `synthesizer.py:614` unreachable final `E_UNSUPPORTED_KIND` fallback.
- TD-040 — `synthesizer.py:470-509` / `writer.py:354-410` duplicated relationship-delta validation.
- TD-041 — `tests/integration/test_d39_character.py:199,314` unused `repo` local + tautological
  assert.
- TD-042 — `tests/integration/test_d39_character.py:1-7` incomplete module header.
- TD-043 — `graph/repository.py:228-239` + `read/neighbours_s2.cypher` dead reader.
- TD-044 — inline Cypher in `migrations.py`, `maintenance.py`, `seed.py` (`:185-461`),
  `orchestrator/conflict_suite.py` (`:93,103,109,119,148,201`).
- TD-045 — `gatekeeper.py:100,104,121-122` optional `dropped` sink silently discards drops.
- TD-046 — `validators.py:60-119,713-735` stale `E_PREDICATE_NOT_ALLOWED` hint / unused hint data.
- TD-047 — `writer.py:679` unused `"task_id"` optional binding in `_params`.
- TD-048 — `tick_engine.py:97,1322` / `day_clock.py:51,267` same-name `_OPEN_TASK_STATUSES`.
- TD-049 — `activation.py:235-247` unnamed need-gate/reason-threshold literals.
- TD-050 — `tests/integration/test_d46_ambient.py:141,154` unused `_repo2` + weak assert.
- TD-051 — `tick_engine.py:971-972` unreachable `gatekeeper is None` guard in `_ambient_beat`.
- TD-052 — `ontology.py:316-326` / `writer.py:412-439` duplicated `AmbientBeat` validation.
- TD-053 — `synthesizer.py:362-363` unreachable-false `fresh is not None` guard.
- TD-054 — `synthesizer.py:309-335` / `tick_engine.py:1316-1334` duplicated `open_tasks` reader.
- TD-056 — `validators.py:639-640` stale D41-T7 comment.
- TD-057 — `validators.py:681-710` / `gatekeeper.py:294-324` duplicated `PAY_GOLD` preconditions.
- TD-058 — `executor.py:44,54,87-92` `ActionExecutor._move_routes` never cleared.
- TD-059 — `tick_engine.py:669-670` unreachable `gatekeeper is None` guard in `_arrival_pass`.
- TD-060 — `tick_engine.py:773-780,1028-1035,1171-1178,1336-1343` four duplicated `_*_gatekeeper`
  helpers.
- TD-061 — `writer.py:684-687` unreferenced `arrival_tick`/`from_key` optional bindings.
- TD-062 — `tick_engine.py:738-749` / `writer.py:649` arrival Event `source` defaults to `"llm"`.
- TD-063 — `validators.py:338-355,585-596` / `gatekeeper.py:148-156` duplicated in-transit
  precheck.
- TD-064 — `tools/prompt_manifest.py:60` `DEFAULT_CONTEXT_BUDGET` duplicates `S1_BUDGET`.
- TD-065 — `benchmarks/harness/ab_external.py:226-285` `_UsageMeter` extra pass-throughs.
- TD-066 — `ab_external.py:1019-1021` / `metrics.py:1898-1900` `_logical_arm_group` duplicates
  `_arm_group`.
- TD-067 — `metrics.py:1979-1981` `_merge_counts` duplicates `_merge_histogram` (`:300-302`).
- TD-068 — `ab_external.py:1308-1325` `assemble_matrix` unused `retry_attempts`.
- TD-069 — `metrics.py:1049-1096,1527-1602` duplicated CONNECTS/`travel_ticks` parsing.
- TD-070 — `tests/unit/test_d50_dialogue.py:136-137` `_ctx` dead non-`barris` branch.
- TD-071 — `src/socius_engine/simulation/scripted_inference.py:23-24` stale repeat-threshold
  comment.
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
- TD-079 — `turn.py:885-992` `_commit_recorded` duplicates commit/report path and drops replay
  diagnostics.
- TD-080 — `api/adapter_loading.py:96-98` dead private helper `_registered_adapter_names`.
- TD-081 — `api/engine.py:174-184` dead private helper `_close_all`.
- TD-082 — `cli/commands/common.py:32` public `WORLD_DIR` export now unused.
- TD-083 — `api/adapter_loading.py`/`api/engine.py` duplicated capabilities read and resolution
  branches.
- TD-084 — `graph/provisioning.py:1-12,79-90` duplicated Community RBAC docstring.
- TD-085 — `tests/unit/test_d53_packaging.py:141-142` single-iteration loop.
- TD-086 — `api/mock.py:30-33` `AgentMockInference._agents` retained, read only in `__init__`.
- TD-087 — `testing/skeleton.py:39,43,65` `AdapterSkeleton._last_tick_end` write-only private state.
- TD-088 — `testing/conformance.py:248,263-265,282-284,323` repeated `ConformanceReport` returns.
- TD-089 — `tests/unit/test_d54_recorded_ingress.py:202-224` `_expected_id` duplicates canonical
  payload composition in `tick_engine._external_row`.

## Handoff

CLEANUP READY — commit 5c560f049aaeb474f971a1399d5c07d752dad2c1 (evidence SHA recorded in the follow-up commit); audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.

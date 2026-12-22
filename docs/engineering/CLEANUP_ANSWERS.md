# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D55
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d55
Branch: chore/d55
Branch base: aab8dcf (D55 merge aa9a805 + merge record aab8dcf)
Cleanup commit: a109b058f5b47b1c8045413d67d9a803139464fd (remediation of audit Round 116)
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D55** (after the Round-113 feature PASS at `a4158f4`, implementation
`3902983` + evidence `a4158f4`, merge `aa9a805`). Worktree `.worktrees/chore-d55`, branch
`chore/d55`, based on current `main` (`aab8dcf`, which carries the D55 merge record and opens
cleanup-D55). `automation/workflow/gate-root.sh --status` reports `Gate: D55`, `Lifecycle: cleanup`,
`Branch: chore/d55`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d55`,
`Contains main: yes`, `Clean: yes`; `git merge main` reports `Already up to date.`

The merged D55 diff (`aa9a805^1..aa9a805^2`, feature audited Round-113 PASS at `a4158f4`) implements
the interactive driver profile (integration roadmap #3):

- T1/A1 host-paced driver (`SociusEngine.step`) + `submit_external_event` delivered through the D54
  recorded ingress (`api/engine.py`, `orchestrator/tick_engine.py`).
- T1/A2 interactive profile (`Settings.interactive`, `interactive_system2_every`,
  `INTERACTIVE_MAX_ATTEMPTS = 2`, S2 off the interactive tick barrier by default,
  `turn.py`/`tick_engine.py`/`settings.py`/`api/engine.py`).
- T2/A3 median/p95 tick metric (`tick_duration_ms_p50`/`_p95` beside unchanged mean/max,
  `benchmarks/harness/metrics.py`).
- T3/A4 session save/rewind bundle (`api/session.py`, `SociusEngine.save_session`/`rewind`,
  per-component `reset_for_replay`, `api/__init__.py` exports, `docs/engineering/API.md`).
- T4/A5 recorded-provider latency probe (`benchmarks/harness/latency_probe.py`, committed
  `benchmarks/results/external/d55-latency-probe/summary.json`).
- T5/A6 manifest pair (`benchmarks/results/external/ab-d55-manifests/**`) and re-stamped mock
  summaries.
- New D55 unit/integration tests.

## Clarification / architect decisions

The cleaner attempted to ask the architect before deleting or refactoring anything ambiguous, using
the blocking approval queue:

```bash
node automation/workflow/approvals.mjs request --role cleaner --blocking --gate cleanup-D55 \
  --id C-1 \
  --question "TD-090: src/socius_engine/api/engine.py:622 guards self._tick_engine with isinstance(self._tick_engine, TickEngine), but __init__ requires tick_engine: TickEngine and the attribute is never reassigned, so the false branch is dead. Delete the always-true guard, keep it as a defensive guard, or defer?" \
  --options "delete,keep,defer" --default "defer"
```

The sandbox denied the write to `.runtime/approvals/cleanup-D55.jsonl` (`EPERM`, the same constraint
recorded in TD-043/TD-053/TD-080/TD-087 for cleanup-D37/D47/D53/D54), so **no answer is recorded**
and, per cleaner policy, **no source or test deletion/refactor is applied**. Every candidate stays
`candidate` in `TECH_DEBT.md`.

| Candidate | Question asked (queue write denied) | Decision | Rationale |
|---|---|---|---|
| TD-090 `src/socius_engine/api/engine.py:622` | delete/keep/defer: remove always-true `isinstance(self._tick_engine, TickEngine)` guard in `SociusEngine.rewind` | **candidate — not deleted** | `__init__` requires `tick_engine: TickEngine` (`:260`), the attribute is assigned once (`:288`) and never reassigned; same defensive-guard class as TD-033/TD-037/TD-038/TD-051/TD-053/TD-059. Deletion would be benchmark-neutral, but no decision could be recorded. |
| TD-091 `benchmarks/harness/latency_probe.py:85-88` | (recorded, not asked) now-dead `except ImportError` fallback for `INTERACTIVE_MAX_ATTEMPTS` after the D55 merge | **candidate — not changed** | `turn.py:76` defines the constant, so the import always succeeds in-repo; simplifying is a `benchmarks/harness` edit that needs a companion `tests/` change to stay benchmark-neutral (TD-013) and the queue write was denied. |
| TD-092 `src/socius_engine/api/session.py:62-65` | (recorded, not asked) unused public `SESSION_*_FILE` aliases exported in `__all__` | **candidate — not deleted** | Public module export (`session.__all__`) needs a recorded architect/human decision, same class as TD-082; short constants are used everywhere else. |
| TD-093 `src/socius_engine/api/engine.py:179-196` / `orchestrator/tick_engine.py:194-212` | (recorded, not asked) `_normalise_external_target_ids` duplicates `_normalise_target_ids` | **candidate — not deduplicated** | Identical branching/strip/drop-empty logic differing only in `list[str]` vs `tuple[str, ...]`; sharing one helper crosses the API→orchestrator module boundary (refactor). |
| TD-094 `src/socius_engine/api/engine.py:777-782` / `orchestrator/tick_engine.py:238-243` | (recorded, not asked) duplicated `interactive_system2_every` positive-int validation | **candidate — not deduplicated** | Two-layer validation (factory + constructor) is intentional hardening consistent with TD-040/TD-052/TD-057; sharing it is a refactor. |
| TD-005, TD-011, TD-031, TD-035, TD-038, TD-039, TD-040, TD-048, TD-051, TD-053, TD-054, TD-058, TD-059, TD-060, TD-062, TD-071, TD-076, TD-079, TD-081, TD-083, TD-089 | (line references only) | **refreshed** | D55 shifted `api/engine.py` (+408 net), `orchestrator/tick_engine.py` (+197 net), `orchestrator/turn.py` (+27 net), `orchestrator/synthesizer.py` (+31), `orchestrator/executor.py` (+4); current line references recorded in each row. TD-076 was refreshed in remediation of audit Round 115: `turn.py:1275-1281` → `turn.py:1295-1301` (reads at `:1298-1300`, +20-line shift). `benchmarks/harness/metrics.py` gained 4 lines at `:2285-2294` (after TD-066/067/069 regions), so those rows are unchanged. |
| TD-008, TD-010, TD-014, TD-015, TD-016, TD-022, TD-030, TD-032, TD-033, TD-034, TD-036, TD-037, TD-041, TD-042, TD-043, TD-044, TD-045, TD-046, TD-047, TD-049, TD-050, TD-052, TD-056, TD-057, TD-061, TD-063, TD-064, TD-065, TD-066, TD-067, TD-068, TD-069, TD-070, TD-072, TD-073, TD-074, TD-075, TD-077, TD-078, TD-080, TD-082, TD-084, TD-085, TD-086, TD-087, TD-088 | — | **unchanged** | Prior decisions stand; D55 did not shift their referenced lines. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-090..TD-094 (`candidate` rows); refreshed D55-shifted
  line references for TD-005, TD-011, TD-031, TD-035, TD-038, TD-039, TD-040, TD-048, TD-051,
  TD-053, TD-054, TD-058, TD-059, TD-060, TD-062, TD-071, TD-076, TD-079, TD-081, TD-083 and TD-089; added the
  cleanup-D55 last-review section. TD-076 (`turn.py:1275-1281` → `:1295-1301`, reads `:1298-1300`)
  was corrected in the audit Round-115 remediation (docs-only).
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D54 handoff with this cleanup-D55
  review and READY evidence; removed the erroneous TD-079 duplicate from the unchanged row in the
  audit Round-116 remediation (TD-079 stays in the refreshed row and `TECH_DEBT.md` already records
  its D55 shift).
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract (`TASKS.md`,
  `BACKLOG.md`), `README.md` or audit file changed.** The cleanup delta is register/evidence-only.

## Why safe

The cleanup delta is documentation-only: it changes no Python statement, runtime behaviour, test
expectation, schema, public API, dependency, Cypher query or benchmark artefact. `tools/audit_repo.py`
reports both bench rows at `INFO bench stamped 3902983d2bbc60423aed4c1ca5289daff2998c04; only
docs/artefacts changed since` (mock stamp stays valid; no re-stamp or waiver). TD-090..TD-094 are
recorded without touching code; the D55 tests continue to pin the interactive-profile, latency-probe
and session save/rewind behaviour they describe.

## Tests / audit

Run in `.worktrees/chore-d55` on the cleanup tree. `.venv/bin` provides Python 3.11, ruff and mypy.

| Command | Output |
|---|---|
| `automation/workflow/gate-root.sh --status` | `Gate: D55`, `Lifecycle: cleanup`, `Branch: chore/d55`, worktree matches, `Contains main: yes`, `Clean: yes` |
| `git merge main` | `Already up to date.` (`rc=0`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `252 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d55-r115-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 92 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1222 passed in 4.62s` (`rc=0`) |
| `make audit` (`tools/audit_repo.py`) | `audit: 0 fail, 1 warn, 9 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped 3902983d2bbc60423aed4c1ca5289daff2998c04; only docs/artefacts changed since ...` |
| `git diff --check` | clean (`rc=0`) |

Environment notes: without the env vars, `pytest` fails only
`tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key` because the sandbox/dev
environment exports `LLM_API_KEY`/`LLM_SYSTEM2_API_KEY`; clearing them gives `1222 passed`.
`vulture`, `deptry` and `pip-audit` are not installed in `.venv` and the sandbox blocks pypi (same as
cleanup-D53/D54), so they were not run; `rg` plus AST unused-import/local and symbol-reference
inspection found every new D55 production symbol/helper referenced and no dead imports or unused new
test helpers beyond TD-090..TD-094. No Python statement changed relative to the audited D55 tree, so
integration and concurrency were not re-run; the Round-113 feature audit ran the same tree's
integration suite green (`171 passed` + `1 passed` packaging = 172) and `6 passed` concurrency, and
CI remains verifier.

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
- TD-043 — `graph/repository.py:228-239` + `read/neighbours_s2.cypher` dead reader.
- TD-044 — inline Cypher in `migrations.py`, `maintenance.py`, `seed.py` (`:185-461`),
  `orchestrator/conflict_suite.py` (`:93,103,109,119,148,201`).
- TD-045 — `gatekeeper.py:100,104,121-122` optional `dropped` sink silently discards drops.
- TD-046 — `validators.py:60-119,713-735` stale `E_PREDICATE_NOT_ALLOWED` hint / unused hint data.
- TD-047 — `writer.py:679` unused `"task_id"` optional binding in `_params`.
- TD-048 — `tick_engine.py:97,1519` / `day_clock.py:51,267` same-name `_OPEN_TASK_STATUSES`.
- TD-049 — `activation.py:235-247` unnamed need-gate/reason-threshold literals.
- TD-050 — `tests/integration/test_d46_ambient.py:141,154` unused `_repo2` + weak assert.
- TD-051 — `tick_engine.py:1157-1158` unreachable `gatekeeper is None` guard in `_ambient_beat`.
- TD-052 — `ontology.py:316-326` / `writer.py:412-439` duplicated `AmbientBeat` validation.
- TD-053 — `synthesizer.py:393-394` unreachable-false `fresh is not None` guard.
- TD-054 — `synthesizer.py:340-366` / `tick_engine.py:1513-1531` duplicated `open_tasks` reader.
- TD-056 — `validators.py:639-640` stale D41-T7 comment.
- TD-057 — `validators.py:681-710` / `gatekeeper.py:294-324` duplicated `PAY_GOLD` preconditions.
- TD-058 — `executor.py:44,50-58,93-95` `ActionExecutor._move_routes` never cleared.
- TD-059 — `tick_engine.py:849-850` unreachable `gatekeeper is None` guard in `_arrival_pass`.
- TD-060 — `tick_engine.py:954-961,1214-1221,1357-1364,1533-1540` four duplicated `_*_gatekeeper`
  helpers.
- TD-061 — `writer.py:684-687` unreferenced `arrival_tick`/`from_key` optional bindings.
- TD-062 — `tick_engine.py:919-930` / `writer.py:649` arrival Event `source` defaults to `"llm"`.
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
- TD-081 — `api/engine.py:229-239` dead private helper `_close_all`.
- TD-082 — `cli/commands/common.py:32` public `WORLD_DIR` export now unused.
- TD-083 — `api/adapter_loading.py`/`api/engine.py:674-682` duplicated capabilities read and
  resolution branches.
- TD-084 — `graph/provisioning.py:1-12,79-90` duplicated Community RBAC docstring.
- TD-085 — `tests/unit/test_d53_packaging.py:141-142` single-iteration loop.
- TD-086 — `api/mock.py:30-33` `AgentMockInference._agents` retained, read only in `__init__`.
- TD-087 — `testing/skeleton.py:39,43,65` `AdapterSkeleton._last_tick_end` write-only private state.
- TD-088 — `testing/conformance.py:248,263-265,282-284,323` repeated `ConformanceReport` returns.
- TD-089 — `tests/unit/test_d54_recorded_ingress.py:202-224` `_expected_id` duplicates canonical
  payload composition in `tick_engine._external_row` (`:775-829`).
- TD-090 — `api/engine.py:622` always-true `isinstance(self._tick_engine, TickEngine)` guard in
  `SociusEngine.rewind`.
- TD-091 — `benchmarks/harness/latency_probe.py:85-88` now-dead `ImportError` fallback for
  `INTERACTIVE_MAX_ATTEMPTS`.
- TD-092 — `api/session.py:62-65` unused public `SESSION_*_FILE` aliases.
- TD-093 — `api/engine.py:179-196` / `tick_engine.py:194-212` duplicated target-id normalisation.
- TD-094 — `api/engine.py:777-782` / `tick_engine.py:238-243` duplicated
  `interactive_system2_every` validation.

## Handoff

CLEANUP READY — commit a109b058f5b47b1c8045413d67d9a803139464fd (audit Round-116 remediation: docs-only removal of the erroneous TD-079 unchanged-row entry; evidence SHA recorded in the follow-up commit); audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.

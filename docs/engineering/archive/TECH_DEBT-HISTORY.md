# TECH_DEBT history (archived)

Historical records moved verbatim out of `docs/engineering/TECH_DEBT.md` in cleanup-D67; historical records, do not edit; the authoritative verdict log is `AUDIT_REPORT.md` / `archive/TASKS-HISTORY.md`.

Back-link: [`../TECH_DEBT.md`](../TECH_DEBT.md) (live register).

## Closed rows (moved verbatim from the live register)

| ID | Path / area | Finding | Evidence | Risk | Status |
|---|---|---|---|---|---|
| TD-001 | `src/socius_engine/orchestrator/synthesizer.py` (old 292–309) | `build_turn`/`_turn_id`/`_unused` never called; `build_turn` is a superseded duplicate of the live `validated_actions_for` commit path | `vulture` 100% on `_unused`; `rg -w` no callers in `src/`, `tests/`, `bench/`, docs; the archived M9 gate (`archive/TASKS-HISTORY.md`) calls it unused and records `validated_actions_for` as the accepted fix | low | **done** — removed; no future-task reference |
| TD-002 | `src/socius_engine/orchestrator/turn.py` (old 569–589) | `fallback_decision`, `build_messages`, `context_tokens_of` never called; `build_messages` duplicates `_prepare` inline and `context_tokens_of` returns `len(ctx.nodes)`, not tokens | `vulture` 60%; `rg -w` no callers; live degradation returns an `AgentTurnReport` (`turn.py:506–518`, `tick_engine.py:247–255`); inline messages at `turn.py:188–190` | low | **done** — removed; no future-task reference |
| TD-003 | `benchmarks/harness/ab_external.py:1844-1851` | `_assemble` iterated `("ab-armB-final", "ab-armB-s2-final", ARM_B_DIR, ARM_B_S2_DIR)`; the last two are the same strings, so each summary was recomputed and rewritten twice | merged X2 diff; constants at `benchmarks/harness/ab_external.py:118–119` (D50-shifted from `:1414`/`:104-105`); identity test `tests/unit/test_ab_external.py::test_assemble_preserves_output_after_the_loop_dedupe` (old 4-entry sequence vs `_assemble`, byte-identical arm and A/B summaries) | low | **done** — loop deduped to `(ARM_B_DIR, ARM_B_S2_DIR)`; output proven unchanged (cleanup audit round-1 B2) |
| TD-004 | `benchmarks/harness/ab_external.py::_restamp_trace` | Checksum-only rewrite had no test, although its docstring promises that no other field changes | `rg` no test reference; added `tests/unit/test_ab_external.py` | low | **done** — test asserts only `recorded_digest` changes, diagnostics survive, second pass is a no-op |
| TD-005 | `src/socius_engine/orchestrator/tick_engine.py:350` | `run_tick(..., deadline_ms=5000)` was never read before D54 (parked tick-budget work) | `vulture` 100%; architecture part 2 (`docs/engineering/architecture/part2-orchestrator.md:84,93,95,103`) specifies the signature; the D36 brief in `BACKLOG.md` (slide-truth roadmap) explicitly leaves tick-budget enforcement unscheduled; D39 shifted `run_tick` to `:121`, D44 to `:140`, D45 to `:141`, D46 to `:223`, D49 to `:230`, D51 to `:231` and D52 left `run_tick` at `:231` with `deadline_ms` at `:235` (was `:96` on `de43e37`); D54 shifted `run_tick` to `:275` and `deadline_ms` to `:279`; D55 shifted `run_tick` to `:327` and `deadline_ms` to `:331`; D56 shifted `run_tick` to `:329` and `deadline_ms` to `:333`; D57 shifted `run_tick` to `:333` and `deadline_ms` to `:337`; D58 shifted `run_tick` to `:334` and `deadline_ms` to `:338`; D59 shifted `run_tick` to `:350` and `deadline_ms` to `:354` | n/a | **done** — resolved by merged D54 (`042891a`): `deadline_ms` is validated/read (`tick_engine.py:364-365`; D59-shifted from `:344-345`; D57-shifted from `:340-341`), enforced by `_adapter_call` (`:1190-1215`, `asyncio.wait_for` at `:1208`; D59-shifted from `:720-745`/`:738`; D55-shifted from `:283-284,287` and `:531-556`/`:549`; D56-shifted from `:338-339`, `:712-737`/`:730`; D57-shifted from `:715-740`/`:733`), and pinned by `tests/unit/test_d54_recorded_ingress.py::test_deadline_ms_rejects_non_positive_values` plus the four hanging-adapter timeout tests |
| TD-006 | `pyproject.toml:26` | `deptry` DEP002: `python-dotenv` declared but “not used” | `config/settings.py:104` uses `SettingsConfigDict(env_file=".env")` (D57-shifted from `:17`), which `pydantic-settings` serves through `python-dotenv` | none | **rejected** — tool false positive; removing it would break `.env` loading |
| TD-007 | `bench/**` | `deptry` DEP003 (`socius_engine` transitive), DEP004 (`testcontainers` dev dependency) and DEP001 (`from metrics import …` in `benchmarks/harness/ab_external.py:60`, D50-shifted from `:50`) in bench scripts | `bench/*.py` are repo-run scripts importing the project package and sibling script modules; `testcontainers` is used by bench/scale and integration tooling | none | **rejected** — tool false positive for scripts/dev-only imports and sibling modules |
| TD-009 | `benchmarks/harness/ab_external.py::_run` | `TraceWriter` was closed only on the happy path; the `finally` closed the driver/models, so an exception mid-run could leave the trace writer unflushed | merged X2 diff; fixed by merged D70 (`450f920`, implementation `e1998c2`/`4e9d3e9`): `trace` is initialised before the `try` (`ab_external.py:573`, D50-shifted from `:508`) and closed in the `finally` alongside the driver/models (`:619-629`, D50-shifted from `:593-603`), so a mid-run failure closes the trace before an arm-level retry cleans partial artefacts; exercised by `tests/unit/test_ab_external.py::test_matrix_retry_recovers_from_real_run_mid_run_429` | low | **done** — resolved by merged D70 (`450f920`); no cleanup edit needed |
| TD-010 | `docs/thesis/README.md` links; DOCX freshness | Fresh worktree/checkout: `make audit` reported 2 link FAILs because the gitignored `.pages`/PDF are absent, and a DOCX freshness WARN because checkout order stamps the sources newer than the DOCX | `audit_repo.py` link/freshness checks; `main` has the files and no WARN | none | **done** — link half resolved 2026-10-25 (both rows now name the untracked archival files as code spans, so `audit_repo.py` reports `0 fail` in a fresh clone; the `.pages`/PDF stay gitignored by policy); DOCX half resolved by merged D61 (merge `5f369ca`, implementation `32706d3`, D61-T3/TD-010b): `check_docx_freshness` now compares a content digest (`docx_source_digest` over `tools/pages_to_docx.py` + `docs/thesis/ch*.md`, `tools/audit_repo.py:139-169`) with `DOCX_SOURCE_SHA256` in `docs/thesis/DOCX_NOTES.md:63` (`5ff7f0f4…`); the mtime comparison is removed; pinned by `tests/unit/test_audit_repo.py` (4 tests: mtime-only no WARN, changed source WARN, missing digest WARN, missing DOCX WARN); `make audit` is `0 fail, 0 warn, 9 info`. Residual limitation (the digest covers DOCX sources, not the DOCX bytes) recorded as TD-142 |
| TD-011 | `src/socius_engine/orchestrator/turn.py:929-955,1560-1589` | The P1-5 “exact repeat within 5 ticks → `E_REPEATED_DIALOGUE`” gate was recorded as unwired after X2; it is now wired into the turn path before commit | merged D20 (`dd95c2e`, ancestor of `main`): `turn.py:1036` calls `self._repeated_dialogue(...)`, records `E_REPEATED_DIALOGUE` and increments `repetitions_blocked`; `domain/errors.py:99` defines the code; covered by `tests/unit/test_d20_repair.py:403-426` (`test_exact_repeat_within_window_is_rejected`) and `tests/unit/test_prompt_fixes.py:144-160` | medium (behavioural gap) | **done** — resolved by merged D20 (`dd95c2e`); cleanup-D43 `rg -n '_repeated_dialogue' src` confirms the live call at `turn.py:1036` (D48-shifted; D49-shifted to `:1036`; D70-shifted the helper to `:632-655` and the call/record block to `:1075-1102`; D50-shifted the helper to `:636-663` and the call/record block to `:1079-1109`; D51 shifted the helper to `:649-675` and the call/record block to `:1104-1135`; D52 shifted the helper to `:665-691` and the call/record block to `:1295-1324`; D55 shifted the helper to `:684-710` and the call/record block to `:1312-1344`; D59 shifted the helper to `:929-955` and the call/record block to `:1560-1589`), no cleanup edit needed |
| TD-012 | `src/socius_engine/orchestrator/synthesizer.py:127` | `MemorySynthesizer._validator` (`GrammarValidator()`) was constructed and never used; S2 validation goes through the module-level `validate_system2_proposal` | `vulture` 60%; `rg` no `_validator` reader; no docs/task reference | low | **done** — approved by the human and removed together with the then-unused `GrammarValidator` import |
| TD-013 | `tools/audit_repo.py::check_bench_artifacts` vs. any cleanup commit | The bench gate fails (`artefacts predate code changes since 8172211`) for **any** `src/`/`tests/`/`bench/` change after the artefact stamp, including a non-behavioural dead-code removal; the checker cannot distinguish behavioural from non-behavioural diffs, and the cleaner may not re-stamp `benchmarks/results/**` | `make audit` on cleanup commit `ead0adb` → `2 fail` (`summary.csv`, `ablations/summary.csv`); `git diff --name-only 8172211..HEAD -- src tests bench` = 2 removals + 1 new test; the Round-39 waiver lapses only for *behavioural* `src/**` changes | medium (process, not code) | **done** — resolved by policy (`WORKFLOW.md`): a benchmark-neutral cleanup (tests/imports/deletions) does not require a waiver or re-stamp; `make audit` now reports the two rows as INFO, not FAIL |
| TD-014 | `src/socius_engine/simulation/scripted.py:265-270` | `ScriptedAdapter.world_fixture_payload` still has no production caller, and its docstring claims it feeds `graph/seed.py` for tests and the CLI (the CLI actually loads `world/demo_v1.json` via `load_world_fixture`, and `load_fixture` takes a `WorldFixture`); D37 added one test call only | `vulture` 60%; `rg` repo-wide finds the definition plus `tests/unit/test_scripted_adapter.py::test_world_fixture_payload_stays_compatible` (D37); `graph/seed.py`, `cli/commands/common.py:37-74` (D53-shifted from `:31-68`); line refreshed after D37 (`:188` → `:265`) | low | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`, architect decision D61-D2): deleted the dead `ScriptedAdapter.world_fixture_payload` and its obsolete compatibility test `test_world_fixture_payload_stays_compatible`; revert tests `tests/unit/test_d61_tech_debt.py::test_td_014_world_fixture_payload_is_gone` and `::test_removed_dead_test_items_stay_removed[TD-014-test]` |
| TD-015 | `src/socius_engine/simulation/scripted.py:158,161,167,169` | `ScriptedAdapter._seed` / `_event_cursor` are write-only; `drain_external_events` uses `_events_for(tick)`, so no cursor is consumed | `vulture` 60%; `rg` repo-wide finds only the assignments; line numbers refreshed after D37 (`:82,85,91,93` → `:158,161,167,169`) | low | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`, architect decision D61-D2): deleted the write-only `_seed`/`_event_cursor` fields and assignments in `ScriptedAdapter`; revert tests `tests/unit/test_d61_tech_debt.py::test_td_015_scripted_adapter_has_no_write_only_seed_or_cursor_fields`, `::test_removed_dead_guards_and_fields_stay_deleted[TD-015-cursor]`, `[TD-015-seed]` |
| TD-016 | `src/socius_engine/simulation/adapter.py`, `src/socius_engine/inference/{client,mock}.py`, `src/socius_engine/simulation/scripted_inference.py` | `vulture` flags protocol/interface members: `AdapterCapabilities` flags, `get_observations`/`get_world_snapshot`/`on_tick_end`, `warmup`, Pydantic `model_config`, and `ScriptedInference.generate(**kwargs)` | `vulture` 60–100%; architecture parts 3/4 specify these interfaces; `tests/unit/test_inference.py:284,292` calls `warmup`; `**kwargs` absorbs ignored inference kwargs | none | **rejected** — interface/protocol implementations and deliberate duck-typing, not dead code |
| TD-017 | `src/socius_engine/simulation/scripted.py:198` (old `:121`) | `_get_observations` unpacked `summary for actor, summary in upcoming` although `_events_for(tick)` returns 3-tuples `(tick, agent, summary)`, raising `ValueError` at a scripted event tick and failing strict `mypy` | fixed by merged D37 (`9ba5de9`): `scripted.py:198` now unpacks `for _t, actor, summary in upcoming`; `tests/unit/test_scripted_adapter.py::test_scripted_events_fire_on_their_tick` now calls `get_observations(10, agent_ids=["marta"])` and asserts the event percept; strict `mypy` clean (49 source files) | medium (latent adapter bug; no benchmark re-stamp needed) | **done** — fixed by merged D37 (`9ba5de9`); event-tick observation test added in `tests/unit/test_scripted_adapter.py`, no cleanup edit needed |
| TD-020 | `.pi/extensions/gate-watch.ts:222-229,263-268,300-318` | Busy-time `pi.sendMessage(..., {deliverAs: "followUp"})` still queues a follow-up turn for each attention event; events already handled by the architect via `gate_control status/resume` can still arrive after the turn (`approval_needed` + `merge_ready` burst) | D28 merged diff; `archive/TASKS-HISTORY.md` D28 merge record “Known residual (notification UX, queued for D29)”; `gate-watch.ts` busy branch; fixed in D29 merged `da80ce7` | low (duplicate UX work, not lost events) | **done** — fixed by merged D29 (`da80ce7`): `markCurrentEventsSeen()` on every `gate_control` action clears buffered attention, busy-time events buffer in `pendingAttention` and flush as one combined `triggerTurn` message when idle; regression tests `test-sandbox.ts:1061` (seen-marking) and `test-sandbox.ts:1148` (coalescing) pass; D29 audit Round 56 PASS |
| TD-021 | `automation/tests/test-sandbox.ts:174-194` | `expand("sub/file", "/tmp/base")` returns `D:\tmp\base\sub\file` on Windows while the assertion expects `join("/tmp/base", ...)`; pre-existing path-assertion defect exposed once D28 installed `typebox` and the Windows `workflow-scripts` job reached this test | `archive/TASKS-HISTORY.md` D28 merge record A8; GitHub Actions run `50480439778` (`workflow-scripts (windows-latest)` 9/10); `test-sandbox.ts:176`; fixed in D29 merged `da80ce7` | medium (CI red on Windows; D28 A8 outstanding) | **done** — fixed by merged D29 (`da80ce7`): relative-path assertion uses a native `join(tmpdir(), "base")` plus explicit win32/posix branches; cross-platform policy test passes locally. Post-merge 10/10 CI confirmation was the architect's A7 check and is recorded in `archive/TASKS-HISTORY.md` (D29 merge record) |
| TD-024 | `.pi/agents/impl-tooling.md:11` | the subagent scope list still names `tools/docker_tcp_relay.py`, which D31 deleted; it is the only active non-history reference left after the architect's `4d6243e` stale-relay fixes | merged D31 diff deletes `tools/docker_tcp_relay.py`; `rg -n "docker_tcp_relay"` finds this prompt line plus historical records only (TASKS/BACKLOG/AUDIT_ANSWERS/archive and the README status row) | low | **done** — fixed by the architect's housekeeping commit `52ac7cc` when D32 opened: `.pi/agents/impl-tooling.md:11` now lists only `tools/audit_repo.py`, `tools/watch_trace.py`; cleanup-D32 `rg -n "docker_tcp_relay"` confirms remaining hits are historical/register references only |
| TD-025 | `automation/workflow/sandbox-config.mjs:104-114` | `unixSockets()` `add()` passes `PI_SANDBOX_ALLOW_UNIX_SOCKETS` entries directly to `expandUnixSocketPath()` without stripping a leading `unix://`, while `prepare-worktree-sandbox.py:203-208` strips it (and `resolveDockerSocket` at `sandbox-config.mjs:84` does too); a `unix:///tmp/a.sock` env value would become a cwd-relative bogus path | merged D31 diff; `test-workflow.sh:343-346` exercises only a plain path for `sandbox-config.mjs`, whereas `test-workflow.sh:218` passes a `unix://` entry to `prepare-worktree-sandbox.py` | low (latent config bug, not exercised by current tests) | **done** — fixed by merged D32 (`fd5535e`): `automation/workflow/sandbox-config.mjs:106-112` trims and strips a leading `unix://` in `unixSockets()` `add()`; `automation/tests/test-workflow.sh:358-369` asserts plain and `unix://` forms normalize identically with no `unix:` residue and passes locally; cleanup-D32 marks done per D32 A3 |
| TD-028 | `.pi/agents/impl-docs.md:19`, `.pi/roles/auditor.md:67-68`, `automation/workflow/merge-gate.sh:114` | Stale references left or exposed by D33-T5 and the TD-010 link fix: the impl-docs agent prompt still calls the README status row auditor-owned; the auditor role prompt still claims `make audit` reports two `FAIL link` entries in `docs/thesis/README.md`; the `merge-gate` post-audit comment still says the auditor commits report/README | merged D33 diff (`f5dbe87`) makes README architect-owned in WORKFLOW/roles/prompts/`check-role-scope.sh`; `make audit` on cleanup-D33 is `0 fail, 1 warn` (DOCX checkout-mtime WARN only); `rg -n 'README.*auditor|report/README|FAIL link' .pi automation docs/engineering/WORKFLOW.md` | none | **done** — stale text corrected in cleanup-D33 (comment/doc-only, no behavioural change); `BACKLOG.md:552` still says "auditor-owned" but is architect-owned and left for housekeeping |
| TD-030 | `src/socius_engine/orchestrator/gatekeeper.py:429-430` | `_current_location` docstring says "used by the speak template" but D30 also calls it from `_give_recipient` (`:446`) | merged D30 diff (`65791a0`) adds `_give_recipient`; D43 refreshed the line numbers from `:207-208` → `:220-221`; D48 shifted them to `:293-294` (`_give_recipient` call `:310`); D49 shifted them to `:334-335` (`_give_recipient` call `:351`); D51 shifted them to `:347-348` (`_give_recipient` call `:364`); D52 shifted them to `:352-353` (`_give_recipient` call `:369`); D59 shifted them to `:362-363` (`_give_recipient` call `:379`); D61 shifted them to `:359-360` (`_give_recipient` call `:376`); D73 shifted them to `:398-399` (`_give_recipient` call `:415`); `rg -n '_current_location' src/socius_engine/orchestrator/gatekeeper.py` finds both call sites | none | **done** — resolved by merged D82 (merge `c395239`, implementation `f2abae1`, audit Round 170 PASS at `7483a7c`): `_current_location` docstring now names the speak template and `_give_recipient` (`gatekeeper.py:429-433`); comment-only, no behaviour change |
| TD-031 | `src/socius_engine/orchestrator/synthesizer.py:514-515` | The second guard in private helper `_commit_outcome` (`if outcome is None and isinstance(result, WriteOutcome): outcome = result`) is unreachable: when `result` is a `WriteOutcome`, `getattr(result, "outcome", None)` is `None` (`WriteOutcome` has no `outcome` field), so `candidate = result` at `:450-451` and `outcome` is already set at `:452`. | merged D34 diff (`6c296ad`); D38 shifted the helper to `:324-339`; D47 shifted it to `:441-455` (barrier restructure); D55 shifted the helper to `:472-487` (`None` handling `:478-479`, `candidate = result` `:481-482`, `outcome` assignment `:483`, unreachable guard `:484-485`); D57 shifted the helper to `:502-517` (`None` handling `:508-509`, `candidate = result` `:510-512`, `outcome` assignment `:513`, unreachable guard `:514-515`); `nl -ba src/socius_engine/orchestrator/synthesizer.py | sed -n '502,517p'`; `src/socius_engine/domain/writes.py:68-74`; D34 unit tests exercise the `TurnResult` path and `None` is handled at `:508-509` | low | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): deleted the unreachable second guard in `_commit_outcome` (`src/socius_engine/orchestrator/synthesizer.py:501-512`); revert test `tests/unit/test_d61_tech_debt.py::test_removed_dead_guards_and_fields_stay_deleted[TD-031]` |
| TD-032 | `tests/unit/test_d41_decision_contract.py:1-13` | The new D41 test module header lists only the A1–A4 recovery classes (alias rename, type inference, wrapper unwrap, tone) and omits the T7 unsupported-verb guard and A8 turn-pipeline tests later in the same file; section comments at `:577,706` do name them, so the header is incomplete rather than false | merged D41 diff (`e3b646e`); `tests/unit/test_d41_decision_contract.py:1-13,577,706`; `rg -n '^# --' tests/unit/test_d41_decision_contract.py` | low (test docstring only, no runtime effect) | **done** — resolved by merged D82 (merge `c395239`, implementation `f2abae1`, audit Round 170 PASS at `7483a7c`): `tests/unit/test_d41_decision_contract.py:1-12` module header now lists the existing T7 and A8 sections; test-docstring-only |
| TD-033 | `src/socius_engine/orchestrator/gatekeeper.py:359` | The final `raise TurnRejected(E_UNSUPPORTED_KIND)` fallback in private `_base_actions` (used by `to_validated_actions`) is unreachable for a validated decision: all nine `AgentDecision.action` union members are handled (`MoveTo`, `SpeakTo`, `BeginTask`, `CompleteTask`, `WaitAction`, `PayGold` and `Improvise` return, `IntentAction` raises `TurnRejected(E_INTENT_UNSUPPORTED)` at `:353-356`), and `InteractWith` raises `TurnRejected(E_VERB_UNSUPPORTED)` for every verb outside `SUPPORTED_INTERACT_VERBS` (`{TAKE, GIVE, USE, DROP}`) and returns for every supported verb | merged D41 diff (`e3b646e`) introduced the fallback; D43 refreshed the line numbers from `:202-204` → `:215-217`; D48 shifted them to `:288-290`; D49 shifted them to `:329-331`, D51 shifted the fallback to `:344` and D52 added the `IntentAction` branch at `:343-346` and shifted the final fallback to `:349`; D59 shifted the `IntentAction` branch to `:353-356` and the final fallback to `:359`; D35 replaced the `NotImplementedError` with a typed `TurnRejected` and added `tests/unit/test_d35_memory.py::test_unmapped_action_falls_back_to_typed_unsupported_kind` (constructed `SimpleNamespace(type="FLY")`); `gatekeeper.py:139-359`; `domain/actions.py:63-66,167-178`; audit Round 75 records the residual `make audit` `stub` INFO as textual docstring/comment mentions only | low (defensive fallback for a closed union; deleting it is a source/type change) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`, architect decision D61-D2): deleted the final `E_UNSUPPORTED_KIND` fallback in `_base_actions` (`# type: ignore[return]` keeps strict mypy honest) and the obsolete `test_unmapped_action_falls_back_to_typed_unsupported_kind`; revert test `tests/unit/test_d61_tech_debt.py::test_td_033_gatekeeper_has_no_unsupported_kind_fallback`; the residual `# type: ignore[return]` is recorded as TD-139 |
| TD-034 | `src/socius_engine/orchestrator/context_builder.py:257-263` | `ContextBuilder._authorised` is now only called by `tests/unit/test_context_builder.py:351` (plus docs mentions); `build()` computes admission through `_admission_map` directly, so the static helper is a test-only thin wrapper around `_admission_map` | `rg -n '_authorised' src tests` finds the definition and one test call; merged D36 diff (`4e96f3f`) replaced the `build()` call with `_admission_map`; D43 refreshed the test call line `:241` → `:278`; D44 refreshed to `:195-201` and test call `:282`; D45 left the helper at `:195-201` and shifted the test call to `:351`; D46 shifted the helper to `:205-211`; D49 shifted it to `:215-221`; D51 left the helper at `:215-222` and the test call at `:351`; D52 shifted the helper to `:243-249` (test call still `:351`); D57 shifted the helper to `:257-263` (test call still `:351`) | low | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`, architect decision D61-D2): deleted `ContextBuilder._authorised`, dropped its direct test pin, kept the public `build()` fail-closed test; revert tests `tests/unit/test_d61_tech_debt.py::test_td_034_context_builder_authorised_helper_is_gone`, `::test_td_034_direct_pin_removed_but_public_fail_closed_test_kept` |
| TD-035 | `src/socius_engine/orchestrator/turn.py:642` (adapter ingress ids now deterministic) | Injected adapter observations are keyed `obs:{event.event_id}` while `event_id` is `uuid4()`, and `_event_lines` breaks same-tick ties on that key, so two same-tick adapter rows for one agent can order by random UUID between live runs (fixed-snapshot e2e determinism is green) | audit Round 73 non-blocking observation; `turn.py:568-578` (D48-shifted to `:538`; D49-shifted to `:542`; D70-shifted the key to `:570`; D50-shifted the key to `:574`; D51-shifted the key to `:587`; D52-shifted the key to `:603`; D55 shifted the key to `:622`); `tick_engine.py:260-262` (D49-shifted from `:249-251`; D47-shifted from `:242-244`; D46-shifted from `:160-162`; D45-shifted from `:159-161`; D44-shifted from `:140-142`; D39-shifted from `:115`; D51 shifted the `uuid4()` injection to `:263`; D52 shifted the `uuid4()` injection to `:269`); `tests/e2e/test_determinism.py`; the D47 test fixture `tests/integration/test_d39_character.py:89-92` uses a deterministic `uuid5` input id (test-only, production unchanged); D54 removed the `uuid4()` injection from `tick_engine.py` (old `:269`); D55 shifted the ingest to `:739-773` (`event_id=record.event_id` at `:756`) and `_external_row` to `:775-829`; D56 shifted the ingest to `:742-776` (`event_id=record.event_id` at `:759`) and `_external_row` to `:778-832`; D57 shifted the ingest to `:747-781` (`event_id=record.event_id` at `:764`) and `_external_row` to `:783-837`; D58 shifted the ingest to `:756-790` (`event_id=record.event_id` at `:773`) and `_external_row` to `:792-859`; D59 shifted the ingest to `:1217-1251` (`event_id=record.event_id` at `:1234`), `_external_row` to `:1253-1320`, and the `obs:` key to `turn.py:642` | low–medium (prompt ordering/determinism, not isolation) | **done** — resolved by merged D54 (`042891a`): adapter rows are ingested with the deterministic `record.event_id` (`tick_engine.py:747-781`, `_external_row` `:783-837`; D55-shifted from `:573-575`/`:631-638`; D56-shifted from `:739-773`/`:775-829`; D57-shifted from `:742-776`/`:778-832`), so `obs:{event.event_id}` at `turn.py:622` (D55-shifted from `:603`) no longer breaks same-tick ties on a random UUID; pinned by `tests/unit/test_d54_recorded_ingress.py::test_recorded_ingress_ids_and_occurred_at_are_deterministic` and both replay-equality tests |
| TD-036 | `src/socius_engine/orchestrator/context_builder.py:359-360` | The renderer treats a missing `learned_tick` on a belief edge as `0`, while the Cypher filter requires `b.learned_tick <= $tick` (NULL fails), so a manually supplied slice can admit a belief the product retrieval path excludes | audit Round 73 non-blocking observation; `context_builder.py:243-245` (D49-shifted from `:233-235`; D46-shifted from `:223-225`; D44-shifted from `:220-222`; D38-shifted from `:209-210`; D51-shifted to `:244-246`; D52-shifted to `:271-273`; D57-shifted to `:285-286`; D61-shifted to `:276-277`; D73-shifted to `:284-285`; D74-shifted to `:315-316`; D76-shifted to `:339-340`; D80-shifted to `:359-360`); `ego_vis_d1.cypher` belief branch; `tests/unit/test_context_builder.py::test_missing_learned_tick_is_zero_and_edge_choice_is_deterministic` pins `0` | low (defence-in-depth only; product retrieval path authoritative) | **done** — resolved by merged D82 (merge `c395239`, implementation `f2abae1`, audit Round 170 PASS at `7483a7c`): `context_builder.py:359-361` comment documents the intentional test-pinned missing-`learned_tick` -> 0 fallback and its difference from the product Cypher `b.learned_tick <= $tick` filter; comment-only (runtime fallback and `tests/unit/test_context_builder.py::test_missing_learned_tick_is_zero_and_edge_choice_is_deterministic` unchanged) |
| TD-037 | `src/socius_engine/orchestrator/validators.py:81-86` | The second kind guard in `memory_proposal_rejection` (`if proposal.kind not in {BELIEF, OBSERVATION}: return E_UNSUPPORTED_KIND`) is unreachable for a validated `MemoryProposal`: `MemoryProposalKind` has exactly `BELIEF`, `OBSERVATION`, `TRUTH_FACT` (`domain/actions.py:181-184`), Pydantic validates the field, and the `TRUTH_FACT` branch returns first; it remains reachable only for a `model_construct`-bypassed value or a future enum member | merged D35 diff (`cf39936`); D43 refreshed the line numbers to `validators.py:59-70`; D48 shifted them to `validators.py:66-71` and the enum/predicate refs to `domain/actions.py:117-120,128-130`; D49 shifted them to `validators.py:69-74`; D51 shifted the secondary guard to `validators.py:73-78` and the enum/predicate refs to `domain/actions.py:132-135,143`; D52 shifted the secondary guard to `validators.py:81-86` and the enum/predicate refs to `domain/actions.py:181-184,192`; audit Round 83 (D43) non-blocking observation still records `E_UNSUPPORTED_KIND` as unreachable through the pydantic enum while the shared helper returns the typed code and the mapper drops any non-`TRUTH_FACT` rejection it returns | low (defensive guard; deletion is a pure source deletion but changes malformed-constructed-model behaviour and the documented refusal mapping) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): deleted the unreachable secondary kind guard in `memory_proposal_rejection` (`validators.py:60-80`); revert test `tests/unit/test_d61_tech_debt.py::test_td_037_memory_proposal_rejection_has_no_unreachable_kind_guard` |
| TD-038 | `src/socius_engine/orchestrator/synthesizer.py:686` | Final `raise TurnRejected(E_UNSUPPORTED_KIND)` in `validated_actions_for` is unreachable for a validated `System2Proposal`: `kind` is `Literal["REFLECTION", "GLOBAL_EVENT", "TASK_CREATION", "RELATIONSHIP_DELTA", "TRUTH_FACT"]` (`domain/decision.py:531`, D54-shifted from `:397`; D56-shifted from `:474`; D57-shifted from `:479`; D58-shifted from `:484`) and all five members are handled before it; it remains reachable only for a `model_construct`-bypassed value or a future enum member | merged D38 diff (`ff357ee`, feature `21382ca`); D47 added the `TASK_CREATION` branch and shifted the final fallback to `synthesizer.py:569-614` (`:614`); D55 shifted the fallback to `:645`; D57 shifted it to `:686`; `decision.py:531` (D54-shifted from `:397`; D56-shifted from `:474`; D57-shifted from `:479`; D58-shifted from `:484`); `tests/unit/test_d38_s2.py` exercises the handled kinds but not this final branch | low (defensive fallback for a closed literal) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): deleted the final `E_UNSUPPORTED_KIND` fallback in `validated_actions_for` (`synthesizer.py:629-683`), earlier WORLD/GLOBAL_EVENT refusals kept; revert tests `tests/unit/test_d61_tech_debt.py::test_td_038_synthesizer_has_no_final_unsupported_kind_fallback`, `::test_td_038_validated_actions_still_refuses_global_event` |
| TD-039 | `src/socius_engine/orchestrator/synthesizer.py:343-344` | Comment above `AgentDecision` said “Commit through the gatekeeper using the S2 reflection action — never a direct write”, but after D38 `actions` can be a `change_relation` action for `RELATIONSHIP_DELTA` (only `decision.action` itself remains `_reflection_action(proposal.summary)`) | merged D38 diff (`ff357ee`); D47-T2 replaced the comment at `synthesizer.py:288-289` (D55-shifted to `:319-320`; D57-shifted to `:343-344`) with the staging/barrier wording (“stage the decision identity + validated actions; the commit happens at the next tick's barrier (MemorySynthesizer.commit_staged)”), so no stale “never a direct write” text remains in `synthesizer.py` (`rg -n 'never a direct write' src` hits only the unrelated ambient/world comment at `tick_engine.py:600`, D55-shifted from `:420`/`:351`; D56-shifted from `:594`; D57-shifted from `:596`) | none (comment wording only) | **done** — resolved by merged D47; the comment now describes the barrier staging accurately, no cleanup edit needed |
| TD-040 | `src/socius_engine/orchestrator/synthesizer.py:528-565`, `src/socius_engine/graph/writer.py:465-493` | Relationship-delta validation rules (finite number in `[-1,1]`, bool rejection, 400-char reason) are duplicated in the S2 payload helpers (`_delta_from_payload`/`_reason_from_payload`) and the writer-level `_change_relation_params`; the two layers must stay in sync | merged D38 diff (`ff357ee`); D47 shifted the payload helpers to `synthesizer.py:470-509` (`_delta_from_payload` at `:470`, `_reason_from_payload` at `:501`); D55 shifted them to `synthesizer.py:501-538` (`_delta_from_payload` at `:501`, `_reason_from_payload` at `:532`); D57 shifted them to `:531-568` (`_delta_from_payload` at `:531`, `_reason_from_payload` at `:562`); D61 shifted them to `:528-565` (`_delta_from_payload` at `:528`, `_reason_from_payload` at `:559`); `writer.py:340-368` (D70-shifted from `:305-333`; D49-shifted from `:299-327`; D48-shifted from `:248-277`; D46-shifted from `:243-272`; D44-shifted from `:236-265`, refreshed after D37 `:243-271` → `:236-265`; D51-shifted to `:354-410`; D58-shifted to `:357-385`; D59-shifted to `:465-493`); both layers pinned by `tests/unit/test_d38_s2.py` and `tests/unit/test_d38_graph.py` | low (maintenance; two-layer validation is intentional R7 hardening, and `conflict_suite` calls the writer directly) | **rejected** — documented two-layer hardening (intentional duplication; a shared helper would cross the S2/writer boundary), reclassified in cleanup-D61 per D61-D2/A2; same rationale as TD-052/TD-054/TD-057 |
| TD-041 | `tests/integration/test_d39_character.py:199,314` | `test_t14_writes_expected_character_values_and_is_version_guarded` assigns `repo = GraphRepository(seeded)` but never uses it except for the tautological `assert repo is not None`; both add no coverage | merged D39 diff (`692998b`, implementation `6c8de06`); `rg -n 'repo' tests/integration/test_d39_character.py`; `ruff` F841 does not flag it because the assert reads `repo`; D47 shifted the local to `:199` and the assert to `:314` (`_event` uuid5 fixture change) | none (test-only dead local/assert) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): removed the unused `repo` local and tautological `assert repo is not None` in `tests/integration/test_d39_character.py`; revert test `tests/unit/test_d61_tech_debt.py::test_removed_dead_test_items_stay_removed[TD-041]` |
| TD-042 | `tests/integration/test_d39_character.py:1-7` | The D39 integration test-module header lists only the T2–T4 coverage and omits the T1 seeded-prompt test later in the same file (`:181`); the inline section comment at `:178` does name T1, so the header is incomplete rather than false | merged D39 diff (`692998b`, implementation `6c8de06`); `tests/integration/test_d39_character.py:1-7,178,181` (D47 shifted the section from `:175,178`) | none (test docstring only, no runtime effect) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): the D39 integration module header now lists T1 coverage (`tests/integration/test_d39_character.py:1-8`); revert test `tests/unit/test_d61_tech_debt.py::test_td_042_d39_test_header_lists_t1_coverage` |
| TD-043 | `src/socius_engine/graph/repository.py:240-251`, `src/socius_engine/graph/cypher/read/neighbours_s2.cypher` | `GraphRepository.neighbours_s2` has no caller in `src/` or `tests/`; only the query registry assertion names the Cypher key | merged D37 diff (`9ba5de9`) T5/T6 handover (`TASKS.md` D37-T5 leaves it for `TECH_DEBT.md`); `SRC_SURVEY.md:69,201,411,539`; `rg -n 'neighbours_s2' src tests` finds the definition, `read_query("neighbours_s2")`, and `tests/unit/test_queries.py:22`; D46 shifted the method to `:204-215` (`event_participants` inserted at `:194-202`); D49 shifted it to `:225-236` (`routes`/`due_arrivals` inserted above); D53 shifted it to `:228-239` (module docstring +3 lines); D56 shifted it to `:240-251` (`graph_shape` added above) | low (public repository method + registered query/test coupling) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`, architect decision D61-D2): deleted `GraphRepository.neighbours_s2`, `cypher/read/neighbours_s2.cypher` and the `READ_QUERIES` assertion entry (`tests/unit/test_queries.py:20`); revert test `tests/unit/test_d61_tech_debt.py::test_td_043_neighbours_s2_reader_and_cypher_file_are_gone` |
| TD-044 | `src/socius_engine/graph/migrations.py:62,93`, `src/socius_engine/graph/maintenance.py:20,27`, `src/socius_engine/graph/seed.py:184-461`, `src/socius_engine/orchestrator/conflict_suite.py:93,103,119,148,201` | Inline Cypher remains in these four modules; D37 moved only `repository.py` and `writer.py` into static templates and documented these as exceptions | merged D37 diff (`9ba5de9`); `TASKS.md` D37 Q6/out-of-scope; `rg -n 'MATCH \|MERGE ' src/socius_engine/graph/{migrations,maintenance,seed}.py src/socius_engine/orchestrator/conflict_suite.py`; `tests/unit/test_d37_graph_units.py:52` scan covered only `repository.py`/`writer.py` (D61-T4 replaced it with the repo-wide AST scan and explicit 27-literal/4-file allow-list; measured 2026-12-22: `graph/migrations.py` 2 at `:62,93`, `graph/maintenance.py` 2 at `:20,27`, `graph/seed.py` 18 at `:184-459`, `orchestrator/conflict_suite.py` 5 at `:93,103,119,148,201`); D48 shifted the `seed.py` inline block to `:178-428`; D49 shifted it to `:177-455`; D51 shifted the `seed.py` inline block to `:185-461`; corrected in cleanup-D61: the stale `conflict_suite.py:109` ref is gone (current literals `:93,103,119,148,201`) and the `seed.py` range starts at `:184` | low–medium (maintenance/refactor; no behaviour change intended) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`, D61-T4): the 27 inline Cypher literals in the four files are now a repo-wide AST-scanned, exact-count allow-list in `tests/unit/test_d37_graph_units.py:34-56` (each entry with a one-line reason); moving them to `cypher/**` templates remains a documented out-of-scope exception; revert tests `tests/unit/test_d37_graph_units.py::test_inline_cypher_literals_match_repo_allowlist`, `::test_inline_cypher_allowlist_rejects_new_offender_file`, `::test_inline_cypher_allowlist_rejects_count_above_allowance` |
| TD-047 | `src/socius_engine/graph/writer.py:789` | `_params` optional-binding tuple gained `"task_id"` in D44, but no write template references `$task_id` (`rg -n '\$task_id\b' src/socius_engine/graph/cypher` is empty), while every other optional name in the tuple is used by at least one template | merged D44 diff (`15a9653`, feature `0b6ac81`); D45 shifted the tuple to `writer.py:400-425` and `task_id` to `:424`; D46 shifted the tuple to `:436-461` and `task_id` to `:458` (added `ambient_key` at `:459`); D48 shifted the tuple to `:529-555` and `task_id` to `:551` (added `to_expected_version` at `:553`, `amount` at `:554`); D49 shifted the tuple to `:610-638` and `task_id` to `:628` (added `travel_ticks` at `:632`, `path` at `:633`, `arrival_tick` at `:634`, `arrive_event_key` at `:635`, `from_key` at `:636`); D70 shifted the tuple to `:641-672` and `task_id` to `:663` (`travel_ticks` `:667`, `path` `:668`, `arrival_tick` `:669`, `arrive_event_key` `:670`, `from_key` `:671`); D51 shifted the tuple to `:656-688` and `task_id` to `:679` (inserted `what` at `:660`; `travel_ticks` `:683`, `path` `:684`, `arrival_tick` `:685`, `arrive_event_key` `:686`, `from_key` `:687`); all optional names checked against every `*.cypher` placeholder show `task_id` unreferenced plus D49's `arrival_tick`/`from_key` (TD-061); `travel_ticks`/`path` are used by `T18_move` and `arrive_event_key` by `T19_arrive`; D58 shifted the tuple to `:658-690` and `task_id` to `:681` (`what` `:662`; `travel_ticks` `:685`, `path` `:686`, `arrival_tick` `:687`, `arrive_event_key` `:688`, `from_key` `:689`); D59 shifted the tuple to `:766-805` and `task_id` to `:789` (`what` `:770`; `travel_ticks` `:793`, `path` `:794`, `arrival_tick` `:795`, `arrive_event_key` `:796`, `from_key` `:797`; new D59 bindings `private`/`visibility`/`owner_id`/`player_key`/`player_name`/`bound_agent_key`/`player_id` at `:798-804`) | none (harmless unused binding) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): removed the unused `"task_id"` optional binding from `Writer._params`; revert test `tests/unit/test_d61_tech_debt.py::test_removed_dead_guards_and_fields_stay_deleted[TD-047]` |
| TD-049 | `src/socius_engine/orchestrator/activation.py:263-276` | D45 need-pressure scoring uses unnamed literals: the `0.3` satisfaction gate is repeated three times in `need_pressure`, the `0.1` reason threshold is inline, and `round(..., 6)` is a magic precision, while the other activation weights/thresholds are named constants (`DEFAULT_THRESHOLD`, `SIGNAL_WEIGHTS`, `NEED_WEIGHT`) | merged D45 diff (`742cd2f`, feature `d9ef0c8`); `activation.py:263-276` (D49-shifted; D75-shifted from `:235-248`; D81-shifted from `:251-264`); `tests/unit/test_activation_signals.py:223-257` pins the current boundary behaviour | low (readability/maintenance; no behaviour change intended) | **done** — resolved by merged D82 (merge `c395239`, implementation `f2abae1`, audit Round 170 PASS at `7483a7c`): `activation.py:49-52,273-279` names private `_NEED_GATE` (0.3), `_NEED_REASON_THRESHOLD` (0.1) and `_NEED_SCORE_DECIMALS` (6) with identical values/arithmetic; pinned by `tests/unit/test_activation_signals.py::test_partial_deficit_boundaries_and_needs_reason` |
| TD-050 | `tests/integration/test_d46_ambient.py:141,154` | In `test_ambient_commits_on_cadence_with_deterministic_pick_no_actor_and_no_wake`, the replay engine helper returns a second repository bound to `_repo2` and never used, while the original `repo` is only read by the weak `assert await repo.world_state() is not None`; neither adds coverage for the ambient replay assertion | merged D46 diff (`f992262`, feature `3bfe072`/`2bd1684`), audit Round 89 PASS; `nl -ba tests/integration/test_d46_ambient.py | sed -n '115,155p'`; `rg -n '_repo2|world_state' tests/integration/test_d46_ambient.py` | none (test-only dead binding / weak assert) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): removed the unused `_repo2` binding and the weak `assert await repo.world_state() is not None` in `tests/integration/test_d46_ambient.py`; revert tests `tests/unit/test_d61_tech_debt.py::test_removed_dead_test_items_stay_removed[TD-050-repo2]`, `[TD-050-repo]` |
| TD-051 | `src/socius_engine/orchestrator/tick_engine.py:1652-1653` | `if gatekeeper is None: return` in private `_ambient_beat` is unreachable: `_ambient_gatekeeper` always returns either the runner gatekeeper or a newly constructed `TransactionGatekeeper`, and `_ambient_beat` already returns early when repository/writer are `None` (`:1186-1187`, D54-shifted from `:966-967`/`:789-790`; D56-shifted from `:1152-1153`; D57-shifted from `:1155-1156`; D58-shifted from `:1164-1165`; D59-shifted from `:1186-1187`) | merged D46 diff (`f992262`, feature `3bfe072`), audit Round 89 PASS; D47 shifted the guard from `:530-532` to `:557-558` (`_commit_system2_barrier` inserted in `run_tick`); D49 shifted it to `:700-701`; D51 shifted it to `:745-746`; D52 shifted it to `:794-795` (early return `:789-790`); D54 shifted it to `:971-972` (early return `:966-967`); D55 shifted it to `:1157-1158` (early return `:1152-1153`); D56 shifted it to `:1160-1161` (early return `:1155-1156`); D57 shifted it to `:1169-1170` (early return `:1164-1165`); D58 shifted it to `:1191-1192` (early return `:1186-1187`); D59 shifted it to `:1652-1653` (early return `:1647-1648`); `nl -ba src/socius_engine/orchestrator/tick_engine.py | sed -n '1642,1656p'` | low (defensive guard; deletion is a source change) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): deleted the unreachable `if gatekeeper is None: return` guard in `_ambient_beat` (`tick_engine.py:1644-1656`); revert test `tests/unit/test_d61_tech_debt.py::test_td_051_ambient_beat_has_no_dead_gatekeeper_none_guard` |
| TD-052 | `src/socius_engine/domain/ontology.py:337-347`, `src/socius_engine/graph/writer.py:523-548` | Ambient beat validation rules are duplicated in the `AmbientBeat` model (1–120 char text, key-grammar location) and `Writer._ambient_beat_params` (non-blank `summary`, `len <= 120`, `validate_key(location_key)`); the two layers can drift (the model accepts whitespace-only text while the writer rejects it) | merged D46 diff (`f992262`, feature `3bfe072`), audit Round 89 PASS; `ontology.py:337-347` (D59-shifted from `:316-326`; D52-shifted from `:314-324`); `writer.py:523-548` (D59-shifted from `:415-442`; D70-shifted from `:363-389`; D48-shifted; D49-shifted; D51-shifted; D58-shifted from `:412-439`); `tests/unit/test_d46_ambient.py:105-119,190-226` pin both layers | low (maintenance; writer-level hardening is intentional before any query runs) | **rejected** — documented two-layer hardening (intentional duplication; a shared helper would cross the domain/writer boundary), reclassified in cleanup-D61 per D61-D2/A2; same rationale as TD-040/TD-054/TD-057 |
| TD-053 | `src/socius_engine/orchestrator/synthesizer.py:417-418` | `if fresh is not None: ctx = fresh` in `MemorySynthesizer.commit_staged` guards a return value that cannot be `None`: `GraphRepository.ego_subgraph` is typed `-> GraphContext` (`repository.py:144-153`, D53-shifted from `:129-138`; D56-shifted from `:132-141`) and always returns a context, so the `is not None` check never takes the false branch (the surrounding `except Exception: ctx = staged.ctx` fallback stays live) | merged D47 diff (`4b95ba7`, feature `3e48d3d`/`d334426`, audit Round 91 PASS); D55 shifted the guard to `:393-394` (method region `:381-397`); D57 shifted the guard to `:417-418` (method starts `:392`); `nl -ba src/socius_engine/orchestrator/synthesizer.py | sed -n '392,420p'`; `rg -n 'async def ego_subgraph' -A 10 src/socius_engine/graph/repository.py`; same defensive-guard class as TD-051/TD-033/TD-037/TD-038 | low (defensive guard; deletion is a one-line source change) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): deleted the unreachable `if fresh is not None:` guard; `ctx = fresh` is now unconditional inside the existing try/except fallback (`synthesizer.py:392-420`); revert test `tests/unit/test_d61_tech_debt.py::test_td_053_commit_staged_has_no_unreachable_fresh_none_guard` |
| TD-054 | `src/socius_engine/orchestrator/synthesizer.py:364-390`, `src/socius_engine/orchestrator/tick_engine.py:2027-2045` | The aggregate `open_tasks` reader adaptation is duplicated: `MemorySynthesizer._open_tasks_for_task_creation` (D47) and `TickEngine._planner_task_rows` (D44) both do `getattr(repository, "open_tasks", None)` + `callable` check, a `TypeError` retry without kwargs for legacy `agent_key`-only stubs, and an `if rows is None` fallback (unreachable for `GraphRepository.open_tasks`, which returns `list[dict[str, Any]]`), differing only in error sink (`_reject` vs `planner_errors`) and return type (`tuple | None` vs `list | None`) | merged D47 diff (`4b95ba7`, feature `3e48d3d`/`d334426`, audit Round 91 PASS); D55 shifted the synthesizer reader to `:340-366` and the tick-engine reader to `:1513-1531`; D56 shifted the tick-engine reader to `:1536-1554`; D57 shifted the synthesizer reader to `:364-390` and the tick-engine reader to `:1546-1564`; D58 shifted the tick-engine reader to `:1568-1586`; D59 shifted the tick-engine reader to `:2029-2047`; D61 shifted the tick-engine reader to `:2027-2045`; `nl -ba src/socius_engine/orchestrator/synthesizer.py | sed -n '364,390p'`; `nl -ba src/socius_engine/orchestrator/tick_engine.py | sed -n '2027,2045p'` (D49-shifted; D51-shifted; D52-shifted; D54-shifted; D55-shifted; D56-shifted; D57-shifted; D58-shifted; D59-shifted; D61-shifted); `repository.py:204-215` (D53-shifted from `:189-200`; D56-shifted from `:192-203`); legacy stubs `tests/unit/test_d36_tick.py:286,372`; the `TypeError` retry is reachable only for such stubs | low (maintenance; the divergence can drift) | **rejected** — documented two-layer hardening (intentional duplication; a shared reader helper would cross the synthesizer/tick_engine boundary and change error reporting), reclassified in cleanup-D61 per D61-D2/A2; same rationale as TD-040/TD-052/TD-057 |
| TD-055 | `src/socius_engine/orchestrator/validators.py:322-325` | `E_UNKNOWN_ACTION` repair hint still lists only the pre-D48 six action types (`MOVE_TO, SPEAK_TO, INTERACT_WITH, BEGIN_TASK, COMPLETE_TASK, WAIT`) and omits `PAY_GOLD`, although `KNOWN_ACTION_TYPES` (`:134-144`) and the S1 prompt/structured hint include it | merged D48 diff (`0d0af67`), audit Round 94 §4 non-blocking observation; `validators.py:322-325,150-158`; `turn.py` prompt/hint are correct and pinned by `tests/unit/test_d48_world_effects.py:152-170` | low (stale model-facing repair hint, no runtime/contract failure) | **done** — resolved by merged D51 (`15078dc`): the `E_UNKNOWN_ACTION` repair hint at `validators.py:322-325` now lists `MOVE_TO, SPEAK_TO, INTERACT_WITH, BEGIN_TASK, COMPLETE_TASK, WAIT, PAY_GOLD, IMPROVISE` (both D48 and D51 additions), matching `KNOWN_ACTION_TYPES`; no cleanup edit needed |
| TD-056 | `src/socius_engine/orchestrator/validators.py:644-645` | D41-T7 comment above the `SUPPORTED_INTERACT_VERBS` guard still says "the schema/prompt still allow OPEN\|READ\|USE\|DESTROY, but only TAKE/GIVE have a write mapping"; after D48 the schema allows `OPEN\|READ\|USE\|DROP\|DESTROY` and supported verbs are `TAKE\|GIVE\|USE\|DROP` (the adjacent comment at `:157-160` is already updated) | merged D48 diff (`0d0af67`), audit Round 94 §4 non-blocking observation; `validators.py:158-161,644-655` (D51-shifted; D52-shifted; D59-shifted; D61-shifted; D73-shifted to `:643-654`, stale comment `:643-644`); | none (comment wording only) | **done** — resolved by merged D82 (merge `c395239`, implementation `f2abae1`, audit Round 170 PASS at `7483a7c`): `validators.py:644-646` stale schema/verb comment corrected (schema `OPEN\|READ\|USE\|DROP\|DESTROY`, supported `TAKE\|GIVE\|USE\|DROP`); comment-only, no repair string changed |
| TD-061 | `src/socius_engine/graph/writer.py:842-845` | D49 added optional bindings `arrival_tick` (`:843`) and `from_key` (`:845`) to `_params`, but no Cypher template references `$arrival_tick` or `$from_key` (`rg -n '\$(arrival_tick|from_key)\b' src/socius_engine/graph/cypher` is empty); for `arrive`, `_arrive_params` (`:720`) returns `arrival_tick` only to embed it in `arrive_event_key`, and `path` (`:842`) is referenced only by `T18_move`, not `T19_arrive` (lines D51-shifted; D58-shifted from `:684-687`, `_arrive_params` from `:572`; D59-shifted to `:793-797`, `_arrive_params` `:682`; D61-shifted to `:792-796`, `_arrive_params` `:682`; D73-shifted to `:806-810`, `_arrive_params` `:692`; D62-shifted to `:830-834`, `_arrive_params` `:716`) | merged D49 diff (`adb4834`), same harmless-unused-binding class as TD-047; `rg` placeholder scan over `src/socius_engine/graph/cypher`; `tests/unit/test_d49_movement.py::test_writer_move_and_arrive_templates_and_params` | none (harmless unused binding) | **done** — resolved by merged D82 (merge `c395239`, implementation `f2abae1`, audit Round 170 PASS at `7483a7c`): unused optional `$arrival_tick`/`$from_key` bindings deleted from `Writer._params` (`writer.py:815-850`); no Cypher template referenced them; pinned by `tests/unit/test_d49_movement.py::test_writer_move_and_arrive_templates_and_params` |
| TD-067 | `benchmarks/harness/metrics.py:2836-2838` vs `:440-442` | New `_merge_counts` duplicates the existing `_merge_histogram`: identical `target[key] = target.get(key, 0) + value` loop; `_merge_counts` is used only by new `_pool_degradation`, while `_merge_histogram` already serves the metrics builder | merged D50 diff (`8c6950d`); `rg -n 'def _merge_(counts|histogram)' benchmarks/harness/metrics.py`; uses at `metrics.py:2859-2862` and `:3023-3024` (D74-shifted from `:2878-2881`/`:3042-3043`; D51-shifted; D52-shifted; D54-shifted; D56-shifted from `:2002-2005`/`:2159-2160`; D57-shifted from `:2257-2260`/`:2421-2422`; D71-shifted from `:2247-2249`/`:308-310`/`:2270-2273`/`:2434-2435`, and the histogram is at `:440-442`, D74-shifted from `:458-460`) | none (pure helper duplicate) | **done** — resolved by merged D82 (merge `c395239`, implementation `f2abae1`, audit Round 170 PASS at `7483a7c`): duplicate `_merge_counts` deleted from `benchmarks/harness/metrics.py`; `_pool_degradation` now uses existing `_merge_histogram` (identical addition loop); pinned by `tests/unit/test_d50_evaluation.py::test_degradation_split_pooling_order_and_baseline_report` |
| TD-070 | `tests/unit/test_d50_dialogue.py:136-137` | Test helper `_ctx(root: str = "barris")` contains `other = "kael" if root == "barris" else "barris"`, but every call is `_ctx()` with the default, so the non-`barris` branch is unexercised test-only code | merged D50 diff (`8c6950d`); `rg -n '_ctx\(' tests/unit/test_d50_dialogue.py` finds only `_ctx()` (the runner default); no behavioural effect | none (test-only dead branch) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): simplified the dead `_ctx(root=...)` branch to the fixed `barris`/`kael` helper in `tests/unit/test_d50_dialogue.py:136-149`; revert test `tests/unit/test_d61_tech_debt.py::test_removed_dead_test_items_stay_removed[TD-070]` |
| TD-071 | `src/socius_engine/simulation/scripted_inference.py:23-24` | Stale comment says the dialogue cycles stay below `DIALOGUE_SIMILARITY_THRESHOLD` `(0.85)`; D50/D21-a set the live `DIALOGUE_SIMILARITY_THRESHOLD = 0.65` (`turn.py:96`, D74-shifted from `:95`; earlier row cited `:87`; D55-shifted from `:73`) | merged D50 diff (`8c6950d`, feature `7dfd6a2`); `turn.py:96`; D74-shifted from `:95` (earlier row cited `:87`); D55 added `INTERACTIVE_MAX_ATTEMPTS = 2` below `MAX_ATTEMPTS` (`:74-76`), shifting the threshold from `:73` to `:87`; `tests/unit/test_scripted_inference.py:62` uses the imported threshold; cleanup-D50 Round 102 audit flagged the direct comment-only edit as unapproved (no TD entry) | none (comment wording only) | **done** — resolved by merged D82 (merge `c395239`, implementation `f2abae1`, audit Round 170 PASS at `7483a7c`): `scripted_inference.py:23` comment now names the live `DIALOGUE_SIMILARITY_THRESHOLD` (0.65); comment-only |
| TD-072 | `src/socius_engine/graph/writer.py:819` | D51 added the optional `"what"` binding to `_params`, but no Cypher template references `$what` (`rg -n '\$what\b' src/socius_engine/graph/cypher` is empty); `T17_improv_event` uses `$summary`, and `_params` already copies `what` from `action.params` via `params.update` (the gatekeeper always supplies it for `improv`) | merged D51 diff (`15078dc`); `writer.py:815-853` (`what` at `:819`; D73-shifted from `:766-805`/`:770`; D59-shifted from `:662`; D58-shifted from `:660`; D62-shifted to `:804-843`/`:808`); `rg` placeholder scan over `src/socius_engine/graph/cypher`; `T17_improv_event.cypher:1-34`; same harmless-unused-binding class as TD-047/TD-061 | none (harmless unused binding) | **done** — resolved by merged D82 (merge `c395239`, implementation `f2abae1`, audit Round 170 PASS at `7483a7c`): unused optional `$what` binding deleted from `Writer._params` (`writer.py:815-850`); `T17_improv_event` uses `$summary` and `params.update(action.params)` still carries `what`; pinned by `tests/unit/test_d51_improv_conditions.py::test_improvise_maps_to_one_event_only_write_and_executor_command` |
| TD-080 | `src/socius_engine/api/adapter_loading.py:96-98` | Private helper `_registered_adapter_names()` has no caller anywhere and is not exported in `__all__` | merged D53 diff (`0b1a2f6`, feature audited Round 108 PASS at `b103bf3`); `rg -n '_registered_adapter_names' src tests benchmarks tools docs` finds only the definition; `git log -S '_registered_adapter_names'` shows `0b1a2f6` introduced it | none (private dead helper; a deletion is benchmark-neutral per TD-013) | **done** — resolved by merged D82 (merge `c395239`, implementation `f2abae1`, audit Round 170 PASS at `7483a7c`): unreferenced private `_registered_adapter_names()` deleted from `api/adapter_loading.py`; no reference in `src`/`tests`/`benchmarks`/`tools`, not in `__all__`; covered by adapter unit tests in the full Docker-free suite |
| TD-081 | `src/socius_engine/api/engine.py:258-268` | Private helper `_close_all()` has no caller anywhere and is not exported in `__all__`; `SociusEngine.close` inlines its own error-collecting close loop (`:1380-1396`, D59-shifted from `:931-948`; D54-shifted from `:301-322`/`:289-309`; D56-shifted from `:684-705`; D57-shifted from `:685-706`; D58-shifted from `:698-719`) and `_cleanup_setup` (`:1631-1650`, D59-shifted from `:1183-1202`; D54-shifted from `:499-518`/`:487-506`; D56-shifted from `:907-926`; D57-shifted from `:909-928`; D58-shifted from `:934-953`) calls `_close_resource` per resource, so the helper is unreachable dead code | merged D53 diff (`0b1a2f6`); `rg -n '_close_all' src tests benchmarks tools docs` finds only the definition; `git log -S 'async def _close_all'` shows `0b1a2f6` introduced it; D54 shifted the helper to `:174-184`; D55 shifted it to `:229-239`; D56 shifted it to `:230-240`; D57 shifted it to `:231-241`; D58 shifted it to `:250-260`; D59 shifted it to `:258-268` | none (private dead helper; a deletion is benchmark-neutral per TD-013) | **done** — resolved by merged D82 (merge `c395239`, implementation `f2abae1`, audit Round 170 PASS at `7483a7c`): unreferenced private `_close_all()` deleted from `api/engine.py`; no reference anywhere, not exported; `_close_resource` and `SociusEngine.close` paths unchanged; covered by engine unit tests in the full Docker-free suite |
| TD-084 | `src/socius_engine/graph/provisioning.py:1-12,79-90` | The module docstring and `provision_role_users` docstring repeat the same Neo4j 5.26 Community RBAC/`READ_ACCESS` disclosure nearly verbatim | merged D53 diff (`0b1a2f6`); `sed -n '1,12p;79,90p' src/socius_engine/graph/provisioning.py` | none (docstring duplication only) | **done** — resolved by merged D82 (merge `c395239`, implementation `f2abae1`, audit Round 170 PASS at `7483a7c`): `graph/provisioning.py` function docstring shortened to point at the module RBAC disclosure instead of repeating it; docstring-only |
| TD-085 | `tests/unit/test_d53_packaging.py:141-142` | `for name in ("worker",):` iterates a one-element tuple in `test_p4_compose_app_profile_is_worker_only_with_healthcheck_and_shutdown`; the loop adds nothing over a direct assertion | merged D53 diff (`0b1a2f6`); `nl -ba tests/unit/test_d53_packaging.py | sed -n '139,144p'` | none (test-only redundancy; tests are outside the bench-stamp diff) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): replaced the one-element `for name in ("worker",)` loop with a direct assertion (`tests/unit/test_d53_packaging.py:138-143`); revert test `tests/unit/test_d61_tech_debt.py::test_removed_dead_test_items_stay_removed[TD-085]` |
| TD-087 | `src/socius_engine/testing/skeleton.py:39,43,65` | `AdapterSkeleton._last_tick_end` is assigned in `__init__`, reset in `_initialize` and written in `on_tick_end`, but no method or test reads it (write-only private state) | merged D54 diff (`10367e1`, feature audited Round 111 PASS at `fac50f6`); `rg -n '_last_tick_end' src tests` finds only the three writes | none (private write-only state in the public reference skeleton) | **done** — resolved by merged D82 (merge `c395239`, implementation `f2abae1`, audit Round 170 PASS at `7483a7c`): write-only private `_last_tick_end` attribute removed from `AdapterSkeleton` (`__init__`, `_initialize`, `on_tick_end`); no reader in `src`/`tests`; covered by `tests/unit/test_d54_testing_kit.py` in the full Docker-free suite |
| TD-096 | `src/socius_engine/simulation/worldgen.py:347,401-403` | The D56 facts loop recomputes `loc = locs[i % len(locs)]`, duplicating the `LOCATED_IN` location derivation `loc = locs[i % len(locs)]["key"]` (`:74`); a change to agent-location selection in one loop can silently desync the `PRACUJE_W` fact from the agent's real location | merged D56 diff (`d02ff11`); `rg -n 'loc = locs' src/socius_engine/simulation/worldgen.py` finds both `:347` and `:403` (D73-shifted from `:74` and `:130`); `tests/unit/test_d56_worldgen.py::test_scale_20_file_matches_generator_exactly` pins the generated fixture byte-for-byte (`scenarios/scale-20.json`) | low (maintenance duplication in a deterministic generator; a value-preserving refactor is src-only and benchmark-neutral per TD-013) | **done** — resolved by merged D82 (merge `c395239`, implementation `f2abae1`, audit Round 170 PASS at `7483a7c`): `worldgen.generate_fixture` collects `agent_locations` once and reuses it for `LOCATED_IN` and `PRACUJE_W`; byte-identical fixture pinned by `tests/unit/test_d56_worldgen.py::test_scale_20_file_matches_generator_exactly` |
| TD-098 | `tests/unit/test_d56_routine_tick.py:478-491` | `_FakeRoles.closed` is set `False` in `__init__` and `True` in `close()`, but no test reads the attribute (the wiring test only asserts `engine._tick_engine.scheduler.cognitive_budget == 7` and closes the engine), so the write-only attribute adds no coverage | merged D56 diff (`d02ff11`); `rg -n 'closed' tests/unit/test_d56_routine_tick.py` finds only `:482,491`; same write-only-state class as TD-086/TD-087 | none (test-only dead attribute) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): removed the write-only `_FakeRoles.closed` writes (`tests/unit/test_d56_routine_tick.py:478-491`); revert test `tests/unit/test_d61_tech_debt.py::test_removed_dead_test_items_stay_removed[TD-098]` |
| TD-101 | `benchmarks/harness/scale.py:6,220-225` | The module docstring says "Pass ``--real-provider`` to run against ``LLM_BASE_URL`` instead", but `--real-provider` raises `SystemExit("--real-provider is not wired yet (M8 benchmarks)")` (its argparse help already says "(future)"); recorded as A10 observation 4 of the D56 audit, pre-existing | merged D56 diff (file touched for D56 but the docstring/flag are pre-existing); `nl -ba benchmarks/harness/scale.py | sed -n '1,10p;218,226p'`; `docs/engineering/AUDIT_ANSWERS.md` A10 #4 | none (docstring wording only; a `benchmarks/harness` edit needs a companion `tests/` change to stay benchmark-neutral per TD-013) | **done** — resolved by merged D82 (merge `c395239`, implementation `f2abae1`, audit Round 170 PASS at `7483a7c`): `benchmarks/harness/scale.py` module docstring now states `--real-provider` is a future placeholder that exits with an error; docstring-only |
| TD-104 | `tests/unit/test_d57_clock_granularity.py:276,285` | `_FakeRoles.closed` is set `False` in `__init__` and `True` in `close()`, but no test reads the attribute (the create_engine/CLI tests only monkeypatch the factory and never assert the close flag), so the write-only test-double attribute adds no coverage | merged D57 diff (`d59f8f5`); `nl -ba tests/unit/test_d57_clock_granularity.py | sed -n '272,287p;340,415p'`; `rg -n 'closed' tests/unit/test_d57_clock_granularity.py` finds only the writes; same write-only-state class as TD-086/TD-087/TD-098 | none (test-only dead attribute) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): removed the write-only `_FakeRoles.closed` writes (`tests/unit/test_d57_clock_granularity.py:272-285`); revert test `tests/unit/test_d61_tech_debt.py::test_removed_dead_test_items_stay_removed[TD-104]` |
| TD-114 | `src/socius_engine/api/driver_lock.py:112-141` | `_lock_is_stale` repeats the same `time.time() - lock_path.stat().st_mtime` / `OSError -> missing` / `>= MALFORMED_LOCK_STALE_SECONDS` block three times (malformed info, missing/invalid host, invalid pid); a helper would keep the stale-threshold rule in one place | merged D58 diff (`644654f`); `nl -ba src/socius_engine/api/driver_lock.py | sed -n '112,141p'`; stale-rule tests `tests/unit/test_d58_multi_client.py::test_driver_lock_file_contention_and_stale_recovery` | low (maintenance duplication inside a private helper; extraction is behaviour-preserving) | **done** — resolved by merged D82 (merge `c395239`, implementation `f2abae1`, audit Round 170 PASS at `7483a7c`): repeated stale-age blocks in `api/driver_lock.py` extracted into private `_malformed_lock_age_stale` with identical mtime/OSError/threshold logic and holder strings; pinned by `tests/unit/test_d58_multi_client.py::test_driver_lock_file_contention_and_stale_recovery` |
| TD-131 | `src/socius_engine/orchestrator/tick_player.py:98` | `_process_player_dialogues` docstring says "commit validated human dialogue dialogue turns through gatekeeper -> Writer" (duplicated word) | merged D59 diff (`d0a4224`); `nl -ba src/socius_engine/orchestrator/tick_player.py | sed -n '93,99p'` (D62-shifted from `878,884p`) | none (comment/docstring wording only; a `src/` docstring edit is not benchmark-neutral per TD-013/TD-030) | **done** — resolved by merged D82 (merge `c395239`, implementation `f2abae1`, audit Round 170 PASS at `7483a7c`): duplicated word fixed in the `_process_player_dialogues` docstring (`tick_player.py:98`); docstring-only |
| TD-135 | `tests/integration/test_d60_world_geometry.py:124-128` | Private async helper `_scalar(driver, query, **params)` is defined but never called anywhere; `rg -n '_scalar' tests/integration/test_d60_world_geometry.py` finds only the definition | merged D60 diff (`71ed5ed`, feature audited Round 127 PASS at `c2e1845`); `nl -ba tests/integration/test_d60_world_geometry.py | sed -n '118,132p'`; same dead test-helper/local class as TD-041/TD-050/TD-070/TD-098/TD-104 | none (test-only dead helper; no runtime effect) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): removed the dead `_scalar` helper from `tests/integration/test_d60_world_geometry.py`; revert test `tests/unit/test_d61_tech_debt.py::test_removed_dead_test_items_stay_removed[TD-135]` |
| TD-143 | `benchmarks/harness/metrics.py` (old `2075-2082`) | D71 renamed the old `_social_threads` helper to `_social_thread_details` and added a `_social_threads` tuple wrapper described as a "D50 compatible tuple wrapper", but nothing calls the wrapper: `evaluation_from_reports` calls `_social_thread_details` directly and no test or doc references the wrapper | merged D71 diff (`ae24bef`, feature `b58261c`); `rg -n '_social_threads\b' --hidden --glob '!.git' --glob '!.venv' .` found only the definition at `metrics.py:2075` (pre-removal); `evaluation_from_reports` call at `metrics.py:2339` (pre-removal) | none (unused private helper; deletion is benchmark-neutral per TD-013) | **done** — removed in cleanup-D71; revert test `tests/unit/test_d71_measurement_truth.py::test_td_143_dead_social_threads_wrapper_is_gone` |
| TD-147 | `tools/prompt_manifest.py:1-19,139-145,650` | The module docstring's list of fingerprinted surfaces predates D72 (it does not mention the `behaviour_sha256` activation/S2/think-clock knobs or the Event/KRAW mock-context coverage), and `_signature_default`'s docstring says "keyword-only constructor default" although it reads any named parameter default | merged D72 diff (`f262671`, merge `1b5bbf9`); `nl -ba tools/prompt_manifest.py | sed -n '1,22p;139,145p;650p'` (D74-shifted from `'135,141p;601p'`; D80-shifted from `'1,22p;139,145p;636p'`); `git show 620fe18:tools/prompt_manifest.py | sed -n '1,20p'` | none (docstring wording only; a `tools/` edit is benchmark-neutral) | **done** — resolved by merged D82 (merge `c395239`, implementation `f2abae1`, audit Round 170 PASS at `7483a7c`): `tools/prompt_manifest.py` module docstring now documents the `behaviour_sha256` knobs and Event/KRAW mock contexts, `_signature_default` says named parameter default; manifest output byte-identical |
| TD-157 | `src/socius_engine/orchestrator/validators.py:619-626` | D73 added an agent-specific `E_REF_UNKNOWN_AGENT` repair hint ("use the agent id (a:<key>), not the display name") with no test pinning the hint text | merged D73 diff (`7cce90d`, merge `2ebebc0`); `nl -ba src/socius_engine/orchestrator/validators.py | sed -n '616,630p'`; `rg -n 'not the display name' tests` found no hits before cleanup-D73 | none (missing test coverage for existing D73 behaviour) | **done** — added `tests/unit/test_d73_identity_naming.py::test_unknown_agent_repair_hint_keeps_id_as_identifier` in cleanup-D73; revert by deleting that test |
| TD-158 | `tests/unit/test_d74_question_followthrough.py` | D74-D2 added two untested existing behaviours: the Event-node/caller-row merge that preserves visibility/owner metadata when a caller row overrides the summary, and the `_row_targets` `target`/`targets` fallbacks plus LOCATION-visibility eligibility | merged D74 diff (`6935980`, implementation `12e4358`); added tests `test_private_event_node_metadata_survives_caller_row_override`, `test_targets_sequence_and_single_target_alias_render`, `test_location_visibility_is_eligible_for_pytania` in cleanup-D74 | none (additive tests only) | **done** — added the three tests in cleanup-D74; revert by deleting them |
| TD-160 | `src/socius_engine/graph/repository.py:230-260`, `src/socius_engine/orchestrator/context_builder.py:1069-1087,1129-1179` | D74-A9 #2: the prompt-path `recent_events` graph row had no `target_key`/`targets` metadata, so an unanswered question re-surfaced in `PYTANIA` only on the addressee's immediate next turn via the `AGENT_SPEECH` stimulus row; later turns depended on visible rows retaining target metadata | merged D74 diff (`6935980`), audit `docs/engineering/AUDIT_ANSWERS.md` A9 #2; `nl -ba src/socius_engine/graph/repository.py | sed -n '217,254p'`; `nl -ba src/socius_engine/orchestrator/context_builder.py | sed -n '868,886p'` (D76-shifted from `'799,817p'`; D80-shifted from `'835,853p'`) | low (prompt/read-path coverage; graph/read-path change needed) | **done** — resolved by merged D93 (`de03b2b`, audit Round D93-R2 PASS at `d195513`): `recent_events.cypher` now returns `targets` (PARTICIPATED_IN roles `listener`/`target`) plus `visibility`/`owner_id` (`src/socius_engine/graph/cypher/read/recent_events.cypher:1-12`), `GraphRepository.recent_events` normalises `targets`/`target`/`private` (`repository.py:230-260`), and `ContextBuilder._question_lines` builds `PYTANIA` from those graph rows on every turn (`context_builder.py:1129-1179`); pinned by `tests/unit/test_d93_speech_truth.py::test_pytania_from_graph_rows_witness_scope_and_private_hidden`, `::test_graph_only_recent_event_row_renders_directed_addressee_and_no_addressee_marker`, and `tests/unit/test_queries.py::test_recent_events_query_carries_listener_targets_and_visibility` |
| TD-165 | `tests/unit/test_d75_ab_pacing.py` | D75's `_resolved_cognitive_budget` ignores invalid (bool/non-int) CLI request values and falls back to `settings.cognitive_budget` (then the Settings default), but only the negative-request branch had a test; the bool/non-int branch had none | merged D75 diff (`b538825`, implementation `7557b40`); `rg -n '_resolved_cognitive_budget' tests/unit/test_d75_ab_pacing.py` before cleanup-D75 covered only positive/zero/negative requests | none (missing test coverage for existing D75 behaviour) | **done** — added `test_resolved_cognitive_budget_ignores_non_int_request_and_falls_back` (parametrized `True`, `False`, `8.0`, `"8"`, `None`) in cleanup-D75; revert by deleting that test |
| TD-169 | `benchmarks/harness/ab_external.py:554-565 (D79-shifted from :554-564)` | `_summary_result`'s docstring lists D70 V5 and D56-T3 additive fields but omits D75's `cognitive_budget` parameter and additive `activation_scheduler` summary block | merged D75 diff (`b538825`); `nl -ba benchmarks/harness/ab_external.py | sed -n '552,567p'` (D79-shifted from `'552,566p'`; D76-shifted from `'552,562p'`) | low (docstring only) | **done** — resolved by merged D82 (merge `c395239`, implementation `f2abae1`, audit Round 170 PASS at `7483a7c`): `benchmarks/harness/ab_external.py` `_summary_result` docstring adds the D75 `cognitive_budget` parameter and additive `activation_scheduler` block; docstring-only |
| TD-171 | `benchmarks/harness/ab_external.py:608-625` | Ten post-wake ticks in the D75 recorded pair stayed below the cap (3–7 active) because of existing cooldown/transit/asleep state; the cap only bounds the upper end and is not a second scheduler (audit Round 140 A9 #3) | `benchmarks/results/external/ab-armB-d75/summary.json`; `docs/engineering/AUDIT_REPORT.md` A4/A9 | none (expected pacing behaviour) | **rejected** — expected deterministic pacing, not a defect; no cleanup edit |
| TD-175 | `benchmarks/results/external/ab-armB-d75/summary.json` | D76-A9 #4: the reused D75 baseline summary has no `committed_by_kind`/`committed_count`/`rejected_count`; A5 derives its per-kind count from `s2.committed` and leaves the historical artefact untouched | merged D76 diff (`32ec76b`); `docs/engineering/AUDIT_ANSWERS.md` A5/A9 #4; policy: generated artefacts are not cleanup targets | none (historical artefact; derived value recorded) | **rejected** — historical benchmark artefact is intentionally not edited or re-run by policy; not a defect |
| TD-178 | `tests/unit/test_d76_ab_s2_diagnostics.py` | `_summary_result`'s D76 `committed_by_kind` fallback assigns `"UNKNOWN"` to entries with a missing/empty `kind` (`benchmarks/harness/ab_external.py:601-606`), but the D76 unit tests exercised only well-formed `kind` values (the non-`Mapping` arm of the same ternary is defensive-only: `s2_texts` at `:585` already assumes mappings) | merged D76 diff (`32ec76b`); `benchmarks/harness/ab_external.py:585,601-606`; `tests/unit/test_d76_ab_s2_diagnostics.py` | none (tests only) | **done** — added additive test `tests/unit/test_d76_ab_s2_diagnostics.py::test_summary_s2_unknown_kind_fallback_for_missing_or_empty_kind_entries` (missing kind, empty kind -> `UNKNOWN`, sorted with `REFLECTION`); revert by deleting that test |
| TD-190 | `src/socius_engine/orchestrator/tick_player.py:23`, `src/socius_engine/orchestrator/tick_turns.py:18`, `src/socius_engine/domain/prompts_pl.py:314 (D79-shifted from :305)`, `src/socius_engine/orchestrator/synthesizer.py:55-56` | D63-split leftovers: `tick_player.py:23` imports `utc_now` and `tick_turns.py:18` imports `player_key_for` but neither module uses the name (both hidden behind `# noqa: F401`; `deterministic_uuid` in `tick_player.py:23` is used); `prompts_pl.DEFAULT_MOVE_ORIGIN` is exported in `__all__` with no reference in `src/`, `tests/`, `benchmarks/` or `tools/`; `synthesizer._S2_TICKS_PER_DAY_SENTINEL` and `_S2_CONTRACT_HINT_TEMPLATE` are compatibility aliases with no reader after D63 (the comment says callers/tests inspect the prompt surface) | merged D63 diff (`370d191`); AST unused-import scan (ruff clean only because of `noqa: F401`); `rg -n 'utc_now' src/socius_engine/orchestrator/tick_player.py`; `rg -n 'player_key_for' src/socius_engine/orchestrator/tick_turns.py`; `rg -n 'DEFAULT_MOVE_ORIGIN' src tests benchmarks tools` finds only the definition and `__all__`, same for `_S2_TICKS_PER_DAY_SENTINEL` and `_S2_CONTRACT_HINT_TEMPLATE` | low (dead imports/constants/aliases only; removal is benchmark-neutral per TD-013) | **done** — resolved by merged D82 (merge `c395239`, implementation `f2abae1`, audit Round 170 PASS at `7483a7c`): removed unused `utc_now`/`player_key_for` imports and unread private S2 aliases (`tick_player.py:23`, `tick_turns.py:15-19`, `synthesizer.py:37-49`); public `DEFAULT_MOVE_ORIGIN` kept; AST/ruff-clean, full Docker-free suite green |
| TD-198 | `src/socius_engine/orchestrator/activation.py:113,141-174,209-228` | D64-OBS-1: `ActivationScheduler.activate` does not deduplicate duplicate agent keys — `for agent in sorted(agents)` (`:113`) and `_default_plan` (`:209-214`) iterate the raw sequence, so `activate(["a", "a"], None, [event], 0, {"a": AgentSignals()})` returns `active == ("a", "a")` (and duplicate `state`/`reasons`/`stats.total`), while callers treat agent keys as a distinct set; the D64 property test pins the expected dedup as a strict xfail | merged D64 diff (`72886b0`, merge `4d82709`); `tests/unit/test_d64_properties_orchestrator.py:773-798` (`test_activation_duplicate_agent_keys_are_deduplicated`, strict xfail citing D64-OBS-1); `nl -ba src/socius_engine/orchestrator/activation.py | sed -n '108,176p;202,229p'`; `AUDIT_REPORT.md` Round 154 follow-up / `AUDIT_ANSWERS.md` A9 | low–medium (behavioural input-validation edge; may change activation output and benchmark digests, so it needs a src decision + gate/re-stamp) | **done** — resolved by merged D81 (merge `563ebb2`, implementation `e0b6c08`): `ActivationScheduler.activate`, `fail_closed_plan` and `_default_plan` deduplicate sorted-then-unique (`ordered = sorted(set(agents))`), so `active`/`deferred`/`state`/`reasons` carry one entry per distinct key and `stats.total`/`ratio_ppm` count distinct keys; pinned by un-xfailed `tests/unit/test_d64_properties_orchestrator.py::test_activation_duplicate_agent_keys_are_deduplicated` (INV-ACT-6) |
| TD-199 | `src/socius_engine/domain/decision.py:588,604-663`, `src/socius_engine/orchestrator/tick_engine.py:389,446,511-522,648` | D64-OBS-2: `TickReport.batch_ids` is covered by the deterministic digest (`decision.py` exclude set `:615-655` does not exclude `batch_ids`), so the serial (batch-size 1) and batched (batch-size 16) paths differ at tick 10 — serial digest `c9f1e6a1…`, batched `e8f65dbb…` — even though decisions and commands are identical; `batch_ids` is batch-scheduling observability like `stage_ms`, not replay state | merged D64 diff (`72886b0`); `tests/fixtures/d64/golden_trace_demo.json`; `tests/integration/test_d64_golden_trace.py:231-248` (`test_golden_trace_serial_and_batched_digests_are_identical`, strict xfail citing D64-OBS-2); `rg -n 'batch_ids' src/socius_engine`; Round 154 follow-up / `AUDIT_ANSWERS.md` A9 | medium (digest-contract/pinned-digest change; affects `TickReport.deterministic_digest()` and recorded digests, so needs a digest decision + gate/re-stamp) | **done** — resolved by merged D81 (merge `563ebb2`, implementation `e0b6c08`, audit Round 168 PASS): `TickReport.deterministic_digest()` excludes `batch_ids` (`decision.py:655-656`) so serial and batched digests are identical on all 11 golden ticks; pinned by un-xfailed `tests/integration/test_d64_golden_trace.py::test_golden_trace_serial_and_batched_digests_are_identical`, `tests/unit/test_d64_properties_domain.py::test_digest_ignores_wall_clock_trace_and_tick_observability`, and the recomputed D54 pin `tests/unit/test_d54_recorded_ingress.py::test_existing_tick_digest_is_unchanged` (`21fdb41d… -> 103dc460…`); mock re-stamp `13b0c4a`, V6 `mock_restamp` |
| TD-200 | `tests/unit/test_d64_gatekeeper_model.py:41`; `tests/unit/test_d64_properties_orchestrator.py:776-777`; `tests/integration/test_d64_golden_trace.py:234-236` | D64 test-only leftovers: module-level `SESSION = "d64"` in `test_d64_gatekeeper_model.py:41` has no reader (every `_decision(...)` call passes a session literal and `_ctx` does not use it); the two strict xfail reasons cite only `AUDIT_ANSWERS` A9 and not the new tracked rows TD-198/TD-199 | merged D64 diff (`72886b0`); AST/rg scan of all nine D64 Python files (`SESSION` refs=1: its definition only); `rg -n 'AUDIT_ANSWERS|SESSION' tests/unit/test_d64_gatekeeper_model.py tests/unit/test_d64_properties_orchestrator.py tests/integration/test_d64_golden_trace.py`; `ruff check`/`ruff format --check` clean | none (dead test constant + test-docstring wording only; deletion/edit is benchmark-neutral per TD-013) | **done** — resolved by merged D81 (merge `563ebb2`, implementation `e0b6c08`): `SESSION = "d64"` deleted from `tests/unit/test_d64_gatekeeper_model.py`, both strict xfail markers/reasons removed, `xfail=0`/`D64-OBS=0` across the nine D64 Python files (the integration `SESSION` stays and is used); no revert test needed for test-only leftovers |
| TD-204 | `README.md:19-28` | D67-A9 #1: the root README milestone/status row is stale — it still says "planned (M6–M8) — batching, activation heuristics, consistency checker, CLI/adapter, benchmarks", lists `bench` as M8 and the scripted/procedural adapters as planned, although those gates shipped and were archived | D67 audit `docs/engineering/AUDIT_ANSWERS.md` A9 #1; `sed -n '19,28p' README.md`; root `README.md` is architect-owned | low (stale public status wording only; no runtime effect) | **done** — resolved at main `fd3cb14` (architect README housekeeping): `README.md:18-27` now reads `implemented (M6–M8)`, `bench`/ablations implemented (M8) and adapters implemented (M7); verified by D78-T6 and marked `done` in cleanup-D78 (no cleaner edit to `README.md`) |
| TD-205 | `docs/guides/RUN_GUIDE.md:5` | D67-A9 #2: the working-tree note still says the DeepSeek/remote-provider wiring (`X1`) is "currently **uncommitted**" and contrasts with the `v1.0-thesis` tag, although X1 is long archived | D67 audit `docs/engineering/AUDIT_ANSWERS.md` A9 #2; `sed -n '1,8p' docs/guides/RUN_GUIDE.md` | low (stale guide note; no runtime effect) | **done** — resolved by merged D78 (merge `6175754`, implementation `446d857`, audit Round 161 PASS at `27bd241`; D78-D4): `docs/guides/RUN_GUIDE.md:5` now states X1 shipped and is archived in the gate history, `--mock` selects the local/mock path and a real provider runs when configured in `.env` (see §3/§6); no cleaner edit needed |
| TD-210 | `tools/gate_status.py:326-328` | D67-introduced dead public helper: `derive_rows_from_root(root)` has no caller anywhere in `tools/`, `tests/`, `automation/` or docs (the CLI uses `derive_rows(_read(tasks_path))` directly) | D67 diff adds `tools/gate_status.py:326`; `rg -n 'derive_rows_from_root' .` finds only the definition; `tools/gate_status.py:337-352` CLI path | low (unused 3-line tooling helper; benchmark-neutral) | **done** — resolved by merged D78 (merge `6175754`, implementation `446d857`, D78-D2): the helper is **wired** into the CLI (`tools/gate_status.py:345` calls `derive_rows_from_root(root)` and keeps the `OSError` -> rc=2 handler naming `tasks_path`) rather than removed; pinned by `tests/unit/test_audit_repo.py::test_derive_rows_from_root_reads_tasks_index` and the existing gate-status CLI tests |
| TD-211 | `docs/CONTRIBUTING.md:77`, `docs/SECURITY.md:57`, `docs/engineering/DECISIONS.md:237` | D67-introduced doc line-anchor drift: both guides cite `tools/audit_repo.py::check_secrets` (`:816`), actual definition is `:809`; `DECISIONS.md` cites `tools/audit_repo.py:555` for `_benchmark_neutral`, actual definition is `:548` | D67 diff adds the anchors; `rg -n 'def check_secrets|def _benchmark_neutral' tools/audit_repo.py` -> `:809`/`:548`; `nl -ba tools/audit_repo.py | sed -n '806,820p;545,560p'` | none (line-reference drift only; links/dead-ref check still green) | **done** — resolved by merged D78 (merge `6175754`, implementation `446d857`, D78-D3): anchors refreshed to the measured definitions `tools/audit_repo.py:872` (`check_secrets`) and `:611` (`_benchmark_neutral`) at `docs/CONTRIBUTING.md:77`, `docs/SECURITY.md:57`, `docs/engineering/DECISIONS.md:237`; `make audit` remains 0 fail |
| TD-212 | `docs/SECURITY.md:10` | D67-introduced public security page carries the visible placeholder `Maintainer contact: **[maintainer contact — placeholder]** — replace before publishing`; the tree has no owner contact value to substitute | D67 diff adds `docs/SECURITY.md`; `sed -n '6,12p' docs/SECURITY.md` | low (publishing-readiness only; page says it is a placeholder) | **done** — resolved by merged D78 (merge `6175754`, implementation `446d857`, D78-D5/architect decision): `docs/SECURITY.md:10` no longer carries the placeholder and names the private GitHub security advisory on `xoetek/socius-engine` (sole maintainer) as the contact route; the `:57` anchor did not drift |
| TD-213 | `tools/audit_repo.py:118-143` | Post-split `DEAD_REF_ALLOWLIST` cleanup (D67-A6 #5): `docs/engineering/archive/TECH_DEBT-HISTORY.md` now exists so its allowlist entry is obsolete, and the two deleted-path entries (archived verbatim in `archive/TECH_DEBT-HISTORY.md`; still cited by historical docs, `AUDIT_ANSWERS.md`, `README.md` and `BACKLOG.md`) keep pre-split `TECH_DEBT.md` reasons | cleanup-D67 split; `tools/audit_repo.py:118-143`; `rg -n 'TECH_DEBT-HISTORY|DEAD_REF_ALLOWLIST' README.md docs tools` | none (allowlist maintenance; audit currently green) | **done** — resolved by merged D78 (merge `6175754`, implementation `446d857`, D78-D6): `tools/audit_repo.py:179-204` `DEAD_REF_ALLOWLIST` dropped the obsolete `docs/engineering/archive/TECH_DEBT-HISTORY.md` entry (archive is in `DEAD_REF_SKIP_PREFIXES`) and reworded the two deleted-path entries to their post-split live-doc reasons; dead-ref check 0 fail |
| TD-214 | `tools/audit_repo.py:94-108` | `check_links` matches markdown-link syntax on raw docs text without skipping inline code spans or fenced code blocks, so a quoted link in an inline code span (e.g. the archive back-link quoted in `docs/engineering/AUDIT_REPORT.md:72`) was treated as a live relative link and failed as broken | cleanup-D67 blocked-handoff triage (`docs/engineering/TASKS.md`, architect 2026-12-23); `nl -ba tools/audit_repo.py | sed -n '94,108p'`; `docs/engineering/AUDIT_REPORT.md:72` (quoted back-link de-linked by the architect) | low (tooling check false positive; no runtime effect; current tree is green) | **done** — resolved by merged D78 (merge `6175754`, implementation `446d857`, D78-D1): `tools/audit_repo.py:94-160` strips fenced code blocks (`_strip_fenced_code`) and inline code spans (`_strip_inline_code`, incl. multi-backtick) via `_strip_markdown_code` before the link regex in `check_links`; pinned by `tests/unit/test_audit_repo.py::test_check_links_ignores_quoted_inline_code_link`, `::test_check_links_ignores_fenced_block_link`, `::test_check_links_bare_broken_relative_link_fails`; the dead-reference scan still reads raw text |
| TD-222 | `src/socius_engine/orchestrator/tick_engine.py:521` | The replay fallback comment says "replay runs no inference, but the digest covers ``batch_ids``"; after D81-D2 `batch_ids` is digest-excluded, so replay still supplies recorded batch ids for observability but the deterministic digest no longer covers them (stale comment only; no code/digest effect) | merged D81 audit Round 168 non-blocking observation and `docs/engineering/AUDIT_ANSWERS.md` A7 #1; `nl -ba src/socius_engine/orchestrator/tick_engine.py \| sed -n '511,523p'`; `src/socius_engine/domain/decision.py:655-656` | none (comment wording only) | **done** — resolved by merged D82 (merge `c395239`, implementation `f2abae1`, audit Round 170 PASS at `7483a7c`): `tick_engine.py:520-522` replay comment now states `batch_ids` are observability-only and excluded from `deterministic_digest` (D81-D2); executable line `:523` unchanged; pinned by the D64 digest tests |
| TD-249 | `src/socius_engine/graph/cypher/write/T19_arrive.cypher` (`ON MATCH SET`) | D88 audit finding: `T19_arrive` does not refresh `valid_from_tick` on a revisited `LOCATED_IN` edge (only bumps `version` and clears `valid_to_tick`), so a graph-at-tick query for a revisited location can see the old `valid_from_tick` and overlapping edges | `AUDIT_REPORT.md` D88 Round 178 (`Required remediation` note); `T19_arrive.cypher:9-14` | medium (temporal graph read correctness; pre-existing `src/` quirk outside D88's examples-only boundary) | **done** — resolved by merged D91 (`ec79cbd`, implementation `babc9d7`, audit Round D91-R1 PASS at `bafa4d3`): `T19_arrive.cypher:11-18` now closes every open `LOCATED_IN` stay and `CREATE`s a fresh stay edge at the destination (`valid_from_tick = $tick`, `valid_to_tick = NULL`, `version = 1`); pinned by `tests/integration/test_d91_graph.py::test_return_trip_keeps_three_temporal_stays_and_stale_arrival_conflicts`, `tests/unit/test_d91_graph.py`, and `tests/unit/test_d88_playback.py::test_d91_return_trip_history_reconstruction_finds_t28_to_t30_window` |
| TD-265 | `src/socius_engine/orchestrator/tick_player.py:197-205`, `orchestrator/tick_engine.py:397,611-621`, `simulation/scripted.py:210-213` | **Live-run 2026-12-27 (HIGH): every player-dialogue tick is degraded and silently drops the whole tick's adapter dispatch.** `tick_player` builds a `SPEAK_TO` `DispatchCommand` whose `agent_id` is the player key (`player:alice`); `tick_engine` puts talk commands first and dispatches the batch to `adapter.apply_actions`; `ScriptedAdapter` raises `ValueError: unknown agent 'player:alice'` on the first command, so the tick is marked degraded and every world command of that tick is skipped (`dispatch_failures = len(world_commands)`) | live trace `/tmp/socius-demo/scale-20-42/sessions/demo-42-e0c87deb/trace.jsonl` ticks 15,20,25,30,62: `adapter_failures` 5 × `{phase: apply_actions, error_type: ValueError, reason: unknown agent 'player:alice'}`; `dispatch_failures` 45 (10+9+7+9+10); `commands[0].agent_id == 'player:alice'` on all five ticks; 5 of 13 degraded ticks (actor_0000 = bound agent; graph SSoT means the graph writes still landed) | **high** (engine-contract violation: an adapter call is handed a non-Agent actor; inflates the degraded rate; one bad command voids the batch) | **done** — resolved by merged D94 (D94-D7, merge `23f82b9`, feature AUDIT Round D94-R1 PASS at `91bd7d8`): `TickEngine.run_tick` filters non-Agent (`player:*`) actor commands out of `adapter.apply_actions` dispatch while keeping them in `TickReport.commands` (`src/socius_engine/orchestrator/tick_engine.py:644-661`, D94-shifted), and `AbstractEnvironmentAdapter.apply_actions` now dispatches one fresh command at a time with `AdapterCommandFailures` partial-failure typing (`src/socius_engine/simulation/adapter.py:139-155,241-279`); pinned by `tests/unit/test_d94_adapter_isolation.py`, `tests/unit/test_d94_player_speaker.py::test_tick_engine_isolates_one_bad_adapter_command_and_keeps_good_ones` and `tests/integration/test_d94_player_speaker_graph.py::test_engine_player_question_reply_same_tick_attribution_and_dispatch_health` (`status == "COMMIT"`, `dispatch_failures == 0`, `adapter_failures == ()`, `degraded is False`, player command present in `report.commands`) |
| TD-266 | `src/socius_engine/orchestrator/turn.py` (repair path), `domain/actions.py` | **Live-run 2026-12-27 (MEDIUM): systematic S1 schema failure class** — the model returns a `dialogue` field together with a non-`SPEAK_TO` action (`PAY_GOLD`), fails `E_SCHEMA_TYPE: dialogue requires action SPEAK_TO` on all 3 attempts (varying payload, same error), falls back to `WAIT`, and burns 3× provider latency | live trace ticks 22,23,29,42,58,67,73,86 (`degraded:true`, `dispatch_failures:0`): 9 agent rows with `attempts: 3`, `attempted_action_type: PAY_GOLD`, `action_type: WAIT`, `structured_mode: json_schema`, `hoisted_keys: 3`; 4 further `PAY_GOLD` attempts (ticks 22,58,67,73) died here before the semantic gate; ticks 22/23 ran 11.7 s / 22.2 s | medium (8 of 13 degraded ticks; wasted retry budget; `last_attempt` payload excerpts are `null` so the intended target is unrecoverable) | **done** — resolved by merged D95 (D95-D2/D3.1/D3.2, merge `45a9a67`, feature AUDIT Round D95-R2 PASS at `95c5824`): `AgentDecision._consistency` no longer rejects decision-level `dialogue` on a non-`SPEAK_TO` action (`src/socius_engine/domain/decision.py:388-399`), the dialogue is committed as one appended public/neutral/trust-free `speak` write via `T2_speak` (`src/socius_engine/orchestrator/gatekeeper.py:180-233`), the residual schema shapes have the deterministic R3/R4/R5 repair table (`src/socius_engine/orchestrator/turn_envelope.py:344-383`), and the demo bridge records bounded `payload_excerpt`s via `--capture-rejections` (`examples/bridge/server.py:1081-1102,1923-1937,2126-2142`); the recorded 80-tick pair shows degraded turns 3.28 % → 0.19 % and the `E_SCHEMA_TYPE` dialogue class 96/15 → 0/0 (`docs/engineering/AUDIT_REPORT.md` A5); pinned by `tests/unit/test_d95_dialogue_any_action.py:273,412` and `tests/unit/test_d95_bridge_rejections.py:31,137` |
| TD-270 | `src/socius_engine/orchestrator/tick_player.py:172`, `gatekeeper.py:248-278` | **Live-run 2026-12-27 (MEDIUM): player-bridged `SPEAK_TO` writes no `relation_note`** — `tick_player` commits only `ValidatedAction(kind="player_speak")`, bypassing the D91-D5.2 acquaintance write; 5 player speaks (4 co-located) left `agent_0000→agent_0008` at `version=1, trust=0.05`; the player path also has no `PAY_GOLD`, so `E_DISTRUST` is unreachable for the player | live trace player_outcomes ticks 15,20,25,30,62 + graph KNOWS edge `agent_0000→agent_0008`; `tick_player.py:172` | medium (design gap: should the human's own agent be trust-neutral when the player speaks? and `E_DISTRUST` unreachable for player actions) | **done** — resolved as a recorded design decision by merged D94 (D94-D5, merge `23f82b9`, feature AUDIT Round D94-R1 PASS at `91bd7d8`): human speech is trust-neutral — the player speech path writes only `player_speak` plus optional `player_introduce`, never `relation_note` (`src/socius_engine/orchestrator/tick_player.py:170-180`), an Agent `SPEAK_TO` with a Player listener returns only the `speak` action (`src/socius_engine/orchestrator/gatekeeper.py:248-257`), and `PAY_GOLD` stays Agent-only (`src/socius_engine/orchestrator/validators.py:886-888`); documented in `docs/engineering/API.md` § "Human speech is trust-neutral (D94-D5, closes TD-270)"; pinned by `tests/unit/test_d94_player_speaker.py::test_gatekeeper_player_speak_is_trust_neutral_and_keeps_agent_behaviour` and `tests/integration/test_d94_player_speaker_graph.py::test_player_speech_is_trust_neutral_public_and_private` (every Agent `KNOWS` edge/version unchanged, zero `KNOWS` to `:Player`) |
| TD-273 | `examples/bridge/server.py:1366-1370,985-989`; `examples/society/index.html:1626` | **Live-run 2026-12-27 (LOW, examples/): the society speech chart counts `player:alice` as a speaker** — `by_speaker` aggregates `report.commands` via `_strip_handle`, which strips only `a:/l:/i:/t:`; the society view renders one bar per key → 21 speakers (20 agents + raw `player:alice`, 5 utterances), no `you (alice)` labelling | live trace (`commands` 5 × `player:alice` SPEAK_TO) + `server.py:1366-1370`; the D92-D3 phantom-square guards cover the agent lists but not this chart | low (residue of the phantom-player-key class; D92-D3's literal requirement holds) | **done** — resolved by merged D94 (D94-D6, merge `23f82b9`, feature AUDIT Round D94-R1 PASS at `91bd7d8`): the bridge maps a human speaker to `you (<id>)` via `_speaker_label` (`examples/bridge/server.py:991-998`, used at `:1372`), the society speech chart labels speakers through `playerActorLabel` (`examples/society/index.html:478-487`, used at `:1668`) and town2d `actionTargetDisplay` routes a player target to `actorName` (`examples/town2d/index.html:672-673`); pinned by `tests/unit/test_d92_demo_truth.py::test_d94_player_speaker_labels_you_alice_in_society_and_town2d` (`by_speaker == {"agent_0000":1,"you (alice)":1}`, chart texts contain `you (alice)` not `player:alice`, `actionTargetDisplay("player:alice") == "you (alice)"`) |
| TD-287 | `examples/bridge/server.py:136-160` (DemoBridge `capture_rejections`), `examples/bridge/server.py` CLI | Live run 2026-12-28 (47 ticks, `/tmp/socius-demo/scale-20-42/sessions/demo-42-e0c87deb/trace.jsonl`): 16 `E_REF_UNKNOWN_NODE [/action/target_agent_id]` on `SPEAK_TO` (agent_0004 ×9, agent_0000 t18, agent_0001 t28) and 91 `E_SCHEMA_TYPE: dialogue requires action SPEAK_TO` all carry `payload_excerpt: null` in the trace because the demo bridge builds `DemoBridge(capture_rejections=False)` and exposes no CLI flag — the attempted target/action is undiagnosable from a live trace (the D93 `(nieznajomy)` placeholder makes key mix-ups plausible; the pattern correlates with the player's lines at t17/t27, likely NPCs trying to answer `player:alice`, which D94 makes addressable) | trace ticks 17–33/44; `examples/bridge/server.py:136-160`; merged D94 (`23f82b9`) fixed the addressability half (`SPEAK_TO` may target `player:*`, `tests/unit/test_d94_player_speaker.py::test_semantic_speak_to_player_uses_bound_agent_location_and_typed_refusals`), but `rg -n capture_rejections examples/bridge/server.py` still shows no CLI flag (`DemoBridge(capture_rejections=False)`) | low-medium (diagnosis gap only; no behaviour change) | **done** — resolved by merged D95 (D95-D3.2, merge `45a9a67`, feature AUDIT Round D95-R2 PASS at `95c5824`): `DemoBridge` gains `capture_rejections` (default off) and `rejection_excerpt_chars` (default 2048, bounded 0..8192) (`examples/bridge/server.py:1081-1102`), `/api/health` reports both (`:1269-1270`), CLI exposes `--capture-rejections` and `--rejection-excerpt-chars` (`:1923-1937`), and both live and replay resolve them through `_apply_capture_settings` (`:1966,2126-2142,2147`) with replay preserving an explicit `0`; pinned by `tests/unit/test_d95_bridge_rejections.py:31,45,80,137,185` |

## Cleanup review history (archived verbatim)

---

Last review: **cleanup of merged X2** on `chore/x2-s2-contract` (post-merge PASS, Round 42),
re-verified after the benchmark-neutral policy update (`make audit`: `0 fail, 1 warn, 8 info`).

Decisions taken in this review (human-approved): keep and commit TD-001–TD-004; remove TD-012;
record TD-011 (unwired P1-5 repeat-dialogue gate) for the architect; record TD-005/TD-009/TD-008 as
unchanged. New in the re-verification: TD-014/TD-015 are **not** removed — they are recorded as
architect propositions to expand/wire (or remove in an owning feature change); TD-016 records the
remaining `vulture` interface noise as rejected. Full file list, commands and commit SHA:
`docs/engineering/CLEANUP_ANSWERS.md`.

- TD-013 resolved by policy: benchmark-neutral cleanup does not require a waiver or re-stamp.
- Cleanup audit round 1 (`eef651a`, PARTIAL) remediation: B1 main sync, B2 `bench/**` identity test and
  B4 evidence corrected; B3 (`TASKS.md` gate status/commit record) is architect-owned and outstanding.

---

Last review: **cleanup of merged D27** on `chore/d27` (post-merge PASS, Round 52), re-verified after
merging current `main` (`7eef65b`). The merged D27 diff (`8610093`, feature audited at `bfa48f8`)
adds the shared async driver factory, migrates the seven driver sites, removes the four global
`logging.disable(WARNING)` lines, adds `tests/unit/test_d27_driver_factory.py`, and re-stamps the
benchmark summaries. Deterministic review: `ruff check`/`ruff format --check` clean; unit/contract/e2e
(350 passed, 1 skipped), integration (46 passed) and concurrency (6 passed) green; `make audit`
equivalent `0 fail, 1 warn, 8 info` (DOCX mtime WARN only, same on `main`); no dead imports, unused
private helpers or stale comments introduced by D27. No cleanup deletion or refactor was approved or
applied. TD-014 and TD-015 remain `candidate` under their prior human decision (no cleanup edit).
TD-017 records one pre-existing adapter defect found by fresh strict mypy / direct call; it is not
fixed here because it is behavioural. Note for architect housekeeping: the D27-boundary
`BACKLOG.md` entries named TD-014/TD-015 (worktree venv provisioning, `check-role-scope.sh`) reuse
IDs already assigned in this register; `BACKLOG.md` was not edited by the cleaner.

---

Last review: **cleanup of merged D28** on `chore/d28` (post-merge PASS, Round 54), after syncing
current `main` (`f2890c7`) into the branch (`befa731`, docs-only incoming changes). The merged D28
diff (`96f0d29`, feature audited at `3cb27fd`/`603e0cb`)
is CI/notification tooling only: `.python-version` and CI Python 3.11 pin, executable `100755` modes
for 12 automation shell scripts, extension-test dependency order in `workflow-scripts`,
`role-notify.ts` architect/conductor suppression, `gate-loop.sh` one-notification-per-transition
logic, `gate-watch.ts` target-change baselining, regression tests in `test-sandbox.ts` and
`test-workflow.sh`, and the `WORKFLOW.md` notification note. Deterministic review: `ruff check` /
`ruff format --check` clean (166 files), strict mypy clean (47 files), unit/contract/e2e 350 passed
+ 1 skipped, integration 46 passed, concurrency 6 passed, workflow-script suite (23 cases),
prompt-consistency, extension `tsc` and sandbox tests (19/19) green; `tools/audit_repo.py`
`0 fail, 1 warn, 8 info` (DOCX mtime WARN identical on `main`); `git diff --check` clean. No dead
imports, unused private helpers or stale comments were introduced
by D28; no cleanup deletion or refactor was approved or applied. TD-014/TD-015 remain `candidate`
under their prior human decisions; TD-017 remains `candidate` for the architect. New in this review:
TD-020 records the D28 known residual busy-time notification follow-up (queued D29) and TD-021
records the pre-existing Windows `test-sandbox.ts:176` path assertion exposed by CI run
`50480439778` (queued D29). `TASKS.md`/`BACKLOG.md` were not edited by the cleaner.

---

Last review: **cleanup of merged D29** on `chore/d29` (post-merge PASS, Round 56), branch based on
merge `da80ce7` and synced with current `main` (`02f5c81`) via merge commits `388fc45`/`9fd0c0d`
(`git merge-base --is-ancestor main HEAD` rc=0). The earlier `BLOCKED` handoff (`c03d6aa`, cleaner
sandbox denyWrite on `TASKS.md`/`BACKLOG.md`) was triaged and resolved by the architect; this
re-verification on the synced tree rewrites `CLEANUP_ANSWERS.md` with `Verdict: READY` and
`contains main=yes`. The merged D29 diff (`da80ce7`, code commit `9bf884f`, audited at `6448279`)
is tooling/test only: `.pi/extensions/gate-watch.ts` (`markCurrentEventsSeen()` on every `gate_control`
action, `pendingAttention` busy-time buffer flushed as one combined `triggerTurn` message when idle,
target-change/truncation resets preserved) and `automation/tests/test-sandbox.ts` (platform-neutral
plus win32/posix `expand` assertions; seen-marking and busy-coalescing regression tests), plus the
evidence files. Deterministic review: `ruff check`/`ruff format --check` clean (166 files), strict
mypy clean (47 files), unit/contract/e2e 350 passed with the one pre-existing D25 tracked-table
generator-string failure reproduced identically on `main`/D29 audit (excluding it: 350 passed,
1 deselected), integration environment-blocked (Docker relay unavailable: 1 passed, 45 errors, same
as D29 audit), workflow-script suite (23 cases), prompt-consistency, `bash -n`, and filtered sandbox
suite (10/10: 4 policy + 4 gate-watch + 2 role-notify; npm/registry and Seatbelt-bound cases skipped
locally, CI is the verifier) green; `make audit` `0 fail, 1 warn, 8 info` (DOCX mtime WARN only);
`git diff --check` clean. No dead imports, unused private helpers or stale comments were introduced
by D29; no cleanup deletion or refactor was approved or applied. TD-020 and TD-021 are **done** via
merged D29; TD-022 records the pre-existing always-true `action !== "wait"` condition as `candidate`;
TD-014/TD-015/TD-017 remain `candidate` under their prior decisions. `TASKS.md`/`BACKLOG.md` were not
edited by the cleaner.

---

Last review: **cleanup of merged D31** on `chore/d31` (post-merge PASS, Round 58), based on the D31
merge `05e2ed8` and synced with current `main` (`9262d0b`) via merge commit `95820e6`
(`git merge-base --is-ancestor main HEAD` rc=0; `contains main=yes`). The earlier `BLOCKED` handoff
(`102e896`/`da92e67`, cleaner sandbox `denyWrite` on `docs/engineering/TASKS.md` — known TD-023 in
`BACKLOG.md`) was triaged and resolved by the architect; `105307e` cleared the stale blocked file so
this re-verification on the synced tree rewrites `CLEANUP_ANSWERS.md` with `Verdict: READY`. The
merged D31 diff deletes `tools/docker_tcp_relay.py` and changes sandbox/workflow tooling only
(`.pi/extensions/local-sandbox/**`, `automation/workflow/**`, `automation/tests/**`, docs, evidence;
no `src/**`/`tests/**`/`benchmarks/**` change). Deterministic review on the synced tree:
`ruff check`/`ruff format --check` clean (166 files), strict mypy clean (47 files), unit/contract/e2e
350 passed with the one pre-existing D25 tracked-table generator-string failure reproduced
identically on `main`/D31 audit, `test-workflow.sh` all pass, prompt-consistency pass,
`bash -n`/`node --check` rc=0, the two D31 pure sandbox tests pass and the macOS kernel probe reports
the expected nested-Seatbelt environment-blocked SKIP (the pre-existing proxy suite hits the
outer-Seatbelt `listen EPERM`, same as the Round-58 audit), `make audit` `0 fail, 1 warn, 8 info`
(DOCX mtime WARN only; both bench rows `only docs/artefacts changed since`), `git diff --check` clean.
No dead imports, unused private helpers or stale comments were introduced by D31; **no cleanup
deletion or refactor was approved or applied**. New in this review: TD-024 (stale `impl-tooling.md`
reference to the deleted relay) and TD-025 (`sandbox-config.mjs` missing `unix://` strip for
`PI_SANDBOX_ALLOW_UNIX_SOCKETS`), both recorded as `candidate` pending architect decision;
TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022 remain unchanged.
`TASKS.md`/`BACKLOG.md` were not edited by the cleaner. D31's A8 CI run `50521434284` is red on
Windows `test-workflow.sh`; the queued D32 remediation is separate, and this docs-only cleanup does
not touch it.

---

Last review: **cleanup of merged D32** on `chore/d32` (post-merge PASS, Round 61), branch based on
D32 merge `fd5535e` and current `main` (`dd80564`, the D32 merge record; `contains main=yes`). The
merged D32 diff (`fd5535e^1..fd5535e`) changes only `automation/tests/test-workflow.sh`
(separator-portable D31 socket assertions via `norm`, node-only cross-platform predicate case,
D32/TD-025 plain-vs-`unix://` parity assertion) and `automation/workflow/sandbox-config.mjs`
(`unixSockets()` `add()` trims and strips leading `unix://`), plus feature evidence. Deterministic
review: `ruff check`/`ruff format --check` clean (166 files), strict mypy clean (47 files),
unit/contract/e2e 350 passed with the one pre-existing D25 tracked-table generator-string failure
reproduced identically on `main`/D32 audit, `test-workflow.sh` all pass including the D32 predicate
and D32/TD-025 cases, prompt-consistency and `bash -n`/`node --check` rc=0, `make audit`
`0 fail, 1 warn, 8 info` (DOCX mtime WARN only; both bench rows `only docs/artefacts changed since`),
`git diff --check` clean. `vulture`/`deptry`/`pip-audit` are not installed in `.venv`; manual `rg`
inspection found no dead imports, unused private helpers or stale comments in the changed code. No
cleanup deletion or refactor was approved or applied. New in this review: TD-025 is **done** via
merged D32 and TD-024 is **done** via the architect's D32-opening `52ac7cc`; TD-005/TD-008/TD-009/
TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022 remain unchanged. `TASKS.md`/`BACKLOG.md` were not
edited by the cleaner. D32's A6 CI run `50524046958` is still 9/10 (Windows `test-workflow.sh` step
8); that remaining failure is queued as D33 T0 and this docs-only cleanup does not touch it.

---

Last review: **cleanup of merged D33** on `chore/d33` (post-merge PASS, Round 65), branch based on
D33 merge `f5dbe87` and its merge record `3334bf4` (current `main`; `contains main=yes`). The merged
D33 diff (`f5dbe87^1..f5dbe87`) is workflow/test-tooling and evidence only, with no `src/**`,
`tests/**`, `benchmarks/**`, `world/**`, thesis/DOCX, CI or contract change: Windows-portable TD-025
assertion in `test-workflow.sh`, conductor-side `main` sync in `gate-loop.sh`, main-side blob
exclusion in `check-role-scope.sh`, `cleanup-<gate>` naming in `merge-gate.sh`, offline caches and
node-toolchain warm in `Makefile`/`worktree.sh`, README ownership alignment in roles/WORKFLOW/sandbox
policy, `acknowledge|deny` headless approval options, and per-branch loop state in
`gate-loop.sh`/`gate-state.mjs`/`gate-supervisor.mjs`. Deterministic review: `ruff check`/`ruff format
--check` clean (166 files), strict mypy clean (47 files), unit/contract/e2e 350 passed with the one
pre-existing D25 tracked-table generator-string failure reproduced identically on `main`/D33 audit,
`test-workflow.sh` all pass (incl. D33-T1–T3/T5 and per-branch state), prompt-consistency, `bash -n`,
`node --check` and strip-types parse rc=0, `make audit` `0 fail, 1 warn, 8 info` (DOCX mtime WARN
only; both bench rows `only docs/artefacts changed since`), `git diff --check` clean. `vulture`,
`deptry`, `pip-audit` and `shellcheck` are not installed in `.venv`; `rg` and function-use inspection
found no dead imports, unused private helpers or dead functions in the changed code. No deletion,
refactor or behavioural change was applied. New in this review: TD-028 corrects three stale
documentation references (`impl-docs.md`, `auditor.md`, `merge-gate.sh` comment);
TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022 remain unchanged.
`TASKS.md`/`BACKLOG.md`/`README.md` were not edited by the cleaner.

---

Last review: **cleanup of merged D30** on `chore/d30` (post-merge PASS, Round 67), branch based on
D30 merge `65791a0` and its merge record `2d489df` (current `main`; `contains main=yes`). The merged
D30 diff (`65791a0^1..65791a0`) ships the D23 agency capability: pure settlement predicate
(`domain/settlement.py`), `T10_transfer_item`/`T11_settle_debt`/`T12_task_settled_guard` plus the T5
comment, seed `OWNS`/`DEPENDS_ON` handling, writer/gatekeeper wiring (`transfer_item`, `settle_debt`,
`requires_settled`, `_give_recipient`), value-preserving `i:`/`t:` handle parity, the one-line
`SYSTEM_PROMPT` change, settlement-aware instrument with the D25 legacy path pinned, world fixture
and tests, plus mock summary re-stamps and feature evidence. Deterministic review: `ruff check` /
`ruff format --check` clean (170 files), strict mypy clean (48 files), unit/contract/e2e 375 passed
with the single pre-existing D25 tracked-table generator-string failure reproduced identically on
`main`/D30 audit (D30 unit files: 42 passed, 1 deselected), integration environment-blocked
(testcontainers reaper loopback `PermissionError: [Errno 1] Operation not permitted`; the Round-67
audit ran the same tree's 60 integration tests green), `make audit` `0 fail, 1 warn, 8 info` (DOCX
mtime WARN only; both bench rows `only docs/artefacts changed since`), `git diff --check` clean.
`vulture`/`deptry`/`pip-audit` are not installed in `.venv`; `rg` and function-use inspection found no
dead imports, unused private helpers or stale comments in the merged D30 code (new settlement
symbols are all referenced or deliberately public, new test helpers are used). No cleanup deletion,
refactor or behavioural change was approved or applied. New in this review: TD-030 records the
incomplete `_current_location` docstring parenthetical; TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/
TD-015/TD-016/TD-017/TD-022 remain unchanged. `TASKS.md`/`BACKLOG.md`/`README.md` were not edited by
the cleaner.

---

Last review: **cleanup of merged D34** on `chore/d34` (post-merge PASS, Round 69), branch based on
D34 merge `749f5ee` and its merge record `b335c18` (current `main`; `contains main=yes`). The merged
D34 diff (`749f5ee^1..749f5ee`, feature audited at `56d1250`) makes S2 commits real and honestly
counted: distinct S2 turn namespace and lease owner (`gatekeeper.py`), `system2_replayed` plus
`system2_*` counter exclusion from `deterministic_digest()` (`decision.py`, `tick_engine.py`),
replay-aware S2 commit accounting (`synthesizer.py`), CLI wiring (`run.py`), two new D34 test files,
four re-stamped mock summary artefacts and feature evidence; no prompt/world/migration/thesis/DOCX/
automation/`README.md`/`TASKS.md`/`BACKLOG.md` change. Deterministic review: `ruff check` /
`ruff format --check` clean (172 files), strict mypy clean (48 files), unit/contract/e2e 381 passed
with the single pre-existing D25 tracked-table generator-string failure reproduced identically on
`main`/D34 audit; D34 unit files green (38 passed); integration environment-blocked (testcontainers
reaper loopback `PermissionError: [Errno 1] Operation not permitted`; the Round-69 audit ran the
same tree's 68 integration+concurrency tests green against real Neo4j, CI verifier); `make audit`
`0 fail, 1 warn, 8 info` (DOCX mtime WARN only; both bench rows `only docs/artefacts changed since`),
`git diff --check` clean. `vulture`/`deptry`/`pip-audit` are not installed in `.venv`; `rg` and
source inspection found no dead imports, unused private helpers or stale comments in the merged D34
code; one unreachable guard in private `_commit_outcome` is recorded as TD-031 `candidate`. No
cleanup deletion, refactor or behavioural change was approved or applied.
TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022/TD-030 remain unchanged.
`TASKS.md`/`BACKLOG.md`/`README.md` were not edited by the cleaner.

---

Last review: **cleanup of merged D41** on `chore/d41` (post-merge PASS, Round 71), branch based on
D41 merge `e3b646e` and current `main` (`7f0938f`, which carries the D41 merge record `598917d` and
the cleanup worktree header; `contains main=yes`). The merged D41 diff (`e3b646e^1..e3b646e`,
feature audited at `1d7d59d`/`eb12b23`, Round 71 PASS) adds decision-contract normalisers in
`orchestrator/turn.py` (alias rename, unambiguous type inference, bounded single-key wrapper
unwrap, unknown-`tone` coercion with diagnostics-only telemetry), the shared
`SUPPORTED_INTERACT_VERBS` / `E_VERB_UNSUPPORTED` guard in `validators.py` + `gatekeeper.py`,
diagnostics-only `AgentTurnReport`/`TickReport` fields in `domain/decision.py`, `domain/errors.py`,
`tests/unit/test_d41_decision_contract.py` (26 tests) plus the updated D23 unsupported-verb test,
the two tracked provider-pair summaries, the mock summary re-stamp, and feature evidence.
Deterministic review: `ruff check` / `ruff format --check` clean (173 files), strict mypy clean (48
source files), unit/contract/e2e `407 passed, 1 failed` with the single pre-existing D25
tracked-table generator-string failure reproduced identically on `main`/D41 audit (D41+D23 unit
files `40 passed`), `make audit` `0 fail, 1 warn, 9 info` (DOCX mtime WARN only; both bench rows
`only docs/artefacts changed since`), `git diff --check` clean. `vulture`/`deptry`/`pip-audit` are
not installed in `.venv`; `rg` and source inspection found no dead imports, unused private helpers,
or stale comments introduced by D41 (all new constants/helpers and test helpers are referenced). No
cleanup deletion, refactor or behavioural change was approved or applied. New in this review:
TD-032 records the incomplete D41 test-module header (`candidate`, test-only docstring) and TD-033
records the now-unreachable final `NotImplementedError` fallback in
`gatekeeper.to_validated_actions` (`candidate`, source/type change for a future code gate).
TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022/TD-030/TD-031 remain
unchanged. `TASKS.md`/`BACKLOG.md`/`README.md` were not edited by the cleaner.

---

Last review: **cleanup of merged D36** on `chore/d36` (post-merge PASS, Round 73), branch based on
the D36 merge `6832a01` (feature commit `4e96f3f`, evidence/stamp `687fa06`, audited at `687fa06`;
current `main` is the merge record `2b67374`; `contains main=yes`). The merged D36 diff
(`6832a01^1..6832a01`) implements knowledge isolation and tick correctness: fail-closed context
admission and edge filtering plus belief-`via` provenance (`context_builder.py`), exclusive
`LOCATION` branches in all three ego Cypher queries, S2's snapshot narrowed to `allowed_visibility=("PUBLIC",)`
and `group_keys=()` with no evidence backfill (`synthesizer.py`), fail-closed signal reads and real
persisted activation state (`activation.py`, `tick_engine.py`), adapter stimulus/target/location
plumbing with malformed-row guards, involved-only observation rows in `TurnRunner.prepare`
(`turn.py`), four new/updated test modules, mock summary re-stamps and feature evidence.
Deterministic review: `ruff check` / `ruff format --check` clean (176 files), strict mypy clean (48
source files), unit/contract/e2e `426 passed, 1 failed` with only the pre-existing D25
tracked-table generator-string failure reproduced identically on `main`/D36 audit; targeted D36
integration files environment-blocked locally by the testcontainers reaper loopback
`PermissionError` (the Round-73 feature audit ran the same tree's 74 integration+concurrency
tests green against real Neo4j 5.26); `make audit` `0 fail, 1 warn, 9 info` (DOCX checkout-mtime
WARN only; both bench rows `only docs/artefacts changed since`); `git diff --check` clean.
`vulture`/`deptry`/`pip-audit` are not installed in `.venv`; `rg` and AST/source inspection found no
dead imports, unused new helpers, or stale comments introduced by D36. No cleanup deletion, refactor
or behavioural change was applied. New in this review: TD-034 (`_authorised` is now test-only),
TD-035 (random-UUID observation tie-break in prompt event ordering) and TD-036 (missing-`learned_tick`
default differs from Cypher), all `candidate` pending a code gate. TD-005/TD-008/TD-009/TD-010/
TD-011/TD-014/TD-015/TD-016/TD-017/TD-022/TD-030/TD-031/TD-032/TD-033 remain unchanged.
`TASKS.md`/`BACKLOG.md`/`README.md` were not edited by the cleaner.

---

Last review: **cleanup of merged D35** on `chore/d35` (post-merge PASS, Round 75), branch based on
the D35 merge `cf39936` (feature audited at `7d7497c`, Round 75 PASS) and its merge record `1620a7f`
(current `main`; `contains main=yes`; `git merge main` → `Already up to date`). The merged D35 diff
(`cf39936^1..cf39936`) implements subjective memory: `memory_proposals` map to `knows_about` belief
writes (`gatekeeper.py`, `T13_knows_about.cypher`), graph-key `evidence_event_id` validation and typed
refusals shared by `SemanticValidator` and `to_validated_actions` (`validators.py`,
`domain/actions.py`, `domain/errors.py`), witness-scoped speech with `OCCURRED_AT` and tightened Event
gates in `ego_vis_d{1,2,3}.cypher` (`T2_speak.cypher`), `assert_fact` removed from templates and
refused `E_UNSUPPORTED_KIND` (`writer.py`, deleted `T3_assert_fact.cypher`, reconciled invariants), the
`json_object` prompt hint (`turn.py`), `tests/**` (4 new D35 files + 2 updates), mock summary re-stamps
and feature evidence; no `world/**`, `automation/**`, `benchmarks/harness/**`, thesis/DOCX,
`README.md`, `TASKS.md` or `BACKLOG.md` change. Deterministic review: `ruff check` /
`ruff format --check` clean (180 files), strict mypy clean (48 source files), unit/contract/e2e
`450 passed, 1 failed` with only the pre-existing D25 tracked-table generator-string failure
reproduced identically on `main`/D35 audit (D35+queries+decision unit files `40 passed`), targeted D35
integration environment-blocked by the testcontainers reaper loopback `PermissionError` (the Round-75
feature audit ran the same tree's 12 D35 integration tests green inside its `86 passed`
integration+concurrency run; CI is verifier), `make audit` `0 fail, 1 warn, 8 info` (DOCX
checkout-mtime WARN only; both bench rows `only docs/artefacts changed since`), `git diff --check`
clean. `vulture`/`deptry`/`pip-audit` are not installed in `.venv`; `rg` and AST/source inspection
found no dead imports, unused new helpers, or stale comments introduced by D35. No cleanup deletion,
refactor or behavioural change was applied. New in this review: TD-037 records the unreachable
secondary kind guard in `memory_proposal_rejection` as `candidate`; TD-030 and TD-033 were refreshed
to D35 line numbers/typed fallback (both remain `candidate`).
TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022/TD-031/TD-032/TD-034/
TD-035/TD-036 remain unchanged. `TASKS.md`/`BACKLOG.md`/`README.md` were not edited by the cleaner.

---

Last review: **cleanup of merged D38** on `chore/d38` (post-merge PASS, Round 77), branch based on
the D38 merge `ff357ee` (feature audited at `2272eb5`, implementation `21382ca`; Round 77 PASS) and
its merge record `4f48cd7` (current `main`; `contains main=yes`; `git merge main` → `Already up to
date`). The merged D38 diff (`ff357ee^1..ff357ee`) implements relationship dynamics and S2 long-term
memory: context-aware `validated_actions_for` dispatch by proposal kind (`REFLECTION` unchanged,
`RELATIONSHIP_DELTA → change_relation`, typed refusals for `TASK_CREATION`/`GLOBAL_EVENT`/`TRUTH_FACT`/
scope/mismatched agent), relationship-delta payload validation and self/unknown-target guards
(`synthesizer.py`), `affinity_delta` on `RelationshipDelta` (`domain/decision.py`), `T8` hardening
with clamped commutable `SET`, `last_reason`, `version+1`, no Event and self-loop refusal before
write (`writer.py`, `T8_change_relation.cypher`), outgoing-only `KNOWS` `trust`/`aff` rendering in the
S1 prompt (`context_builder.py`), four new D38 test files, the reconciled architecture note, and
four re-stamped mock summary artefacts. Deterministic review: `ruff check`/`ruff format --check`
clean (184 files), strict mypy clean (48 source files), D38 unit files `107 passed`, full
unit/contract/e2e `557 passed, 1 failed` with the single pre-existing D25 tracked-table
generator-string failure reproduced identically on `main`/D38 audit; `make audit` in the worktree
`0 fail, 1 warn, 8 info` (DOCX checkout-mtime WARN only; both bench rows `only docs/artefacts
changed since`), `git diff --check` clean. `vulture`/`deptry`/`pip-audit` are not installed in
`.venv`; `rg` and source inspection found no dead imports, unused new helpers, or stale comments
introduced by D38. No cleanup deletion, refactor or behavioural change was applied. New in this
review: TD-038 records the unreachable final `E_UNSUPPORTED_KIND` fallback in
`validated_actions_for` (`candidate`), TD-039 records the slightly stale S2 commit comment
(`candidate`, `src/` comment-only), and TD-040 records the duplicated S2/writer delta validation
(`candidate`, intentional R7 two-layer hardening); TD-031/TD-034/TD-036 were refreshed to the
D38-shifted line numbers. TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022/
TD-030/TD-032/TD-033/TD-035/TD-037 remain unchanged. `TASKS.md`/`BACKLOG.md`/`README.md` were not
edited by the cleaner.

---

Last review: **cleanup of merged D39** on `chore/d39` (post-merge PASS, Round 79), branch based on
the D39 merge `692998b` (feature audited at `cfb003c`/`6c8de06`, Round 79 PASS) and its merge record
`6f18319` (current `main` `7039ff7`; `contains main=yes`; `git merge main` → `Already up to date`).
The merged D39 diff (`692998b^1..692998b`) implements traits in the S1 prompt and deterministic
character dynamics: pure `domain/character.py` model, `T14_character_tick.cypher` plus writer
template/version-guard/typed-param hook, `context_builder` traits rendering, engine per-tick
character commits through the gatekeeper (`tick_engine.py`), four new test modules plus updated
expectations, and four re-stamped mock summary artefacts. Deterministic review: `ruff check` /
`ruff format --check` clean (189 files), strict mypy clean (49 source files), D39 focused unit
`86 passed`, unit/contract/e2e `614 passed, 1 failed` with the single pre-existing D25
`test_tracked_table_is_reproducible_and_labels_indistinguishable` generator-string failure
reproduced identically on `main`/D39 audit; `make audit` (tools/audit_repo.py) in the worktree
`0 fail, 1 warn, 8 info` (DOCX checkout-mtime WARN only; both bench rows `only docs/artefacts changed
since`), `0 fail, 0 warn, 8 info` on `main`; `git diff --check` clean. `vulture`/`deptry`/`pip-audit`
are not installed in `.venv`; `rg` and AST/source inspection found no dead imports, unused new
helpers, or stale comments in the merged D39 source. No cleanup deletion, refactor or behavioural
change was applied. New in this review: TD-041 records the test-only unused `repo` local and
tautological assert in `tests/integration/test_d39_character.py` (`candidate`), and TD-042 records
the incomplete D39 integration test-module header (`candidate`); TD-005 and TD-035 were refreshed to
the D39-shifted `tick_engine.py` line numbers (`:121`, `:142`), with statuses unchanged.
TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022/TD-030/TD-031/TD-032/
TD-033/TD-034/TD-036/TD-037/TD-038/TD-039/TD-040 remain unchanged. `TASKS.md`/`BACKLOG.md`/`README.md`
were not edited by the cleaner.

---

Last review: **cleanup of merged D37** on `chore/d37` (post-merge PASS, Round 81), branch based on
the D37 merge `9ba5de9` (feature audited at `6fb0c7a`/`d7c4671`, Round 81 PASS) and its merge record
`4c66cb3`/`61118dc` (current `main`; `contains main=yes`; `git merge main` → `Already up to date`).
The merged D37 diff (`9ba5de9^1..9ba5de9`) implements product-CLI parity, batching, loadable
`gen-world`, honest `bench`, the D25 generator-label fix, test-gap closure and query parity for
`repository.py`/`writer.py`, plus re-stamped mock summaries and the D25 label artefact. Deterministic
review: `ruff check` / `ruff format --check` clean (195 files), strict mypy clean (49 source files),
unit/contract/e2e `671 passed` (D25 now green, no failures or skips), `make audit` in the worktree
`0 fail, 1 warn, 8 info` (DOCX checkout-mtime WARN only; both bench rows `only docs/artefacts changed
since`). `vulture`/`deptry`/`pip-audit` are not installed in `.venv`; `rg`/AST inspection confirmed
every new D37 helper, symbol and query template is referenced and no dead import or unused new
helper was introduced. No cleanup deletion, refactor or behavioural change was applied. New in this
review: TD-043 records the unwired `GraphRepository.neighbours_s2` reader plus
`read/neighbours_s2.cypher` (`candidate`; public method/registry decision deferred) and TD-044
records the inline-Cypher documented exceptions (`migrations.py`, `maintenance.py`, `seed.py`,
`orchestrator/conflict_suite.py`, `candidate`); TD-017 is **done** (fixed by merged D37
`scripted.py:198` and covered by `test_scripted_events_fire_on_their_tick`); TD-014/TD-015/TD-040
line references were refreshed for D37-shifted lines. TD-005/TD-008/TD-009/TD-010/TD-011/TD-016/
TD-022/TD-030/TD-031/TD-032/TD-033/TD-034/TD-035/TD-036/TD-037/TD-038/TD-039/TD-041/TD-042 remain
unchanged. `TASKS.md`/`BACKLOG.md`/`README.md` were not edited by the cleaner.

---

Last review: **cleanup of merged D43** on `chore/d43` (post-merge PASS, Round 83), branch based on
the D43 merge `6c1faee` (feature audited at `97c32b5`/`b8bae56`, implementation `6d4ac90`) and its
merge record `420bd64` plus the architect's `main` update `8016eaf` (current `main`; `contains
main=yes`; `git merge main` → `Already up to date`). The merged D43 diff (`6c1faee^1..6c1faee`)
makes invalid `memory_proposals` drop+record at mapping time (`orchestrator/validators.py`,
`orchestrator/gatekeeper.py`), keeps `TRUTH_FACT` whole-turn fatal, makes the predicate schema
permissive/truthful (`domain/actions.py`), adds digest-neutral drop telemetry (`domain/decision.py`,
`orchestrator/turn.py`), completes the commit-time `TurnRejected` report, rewrites the D35 memory
tests and adds `tests/unit/test_d43_memory_proposals.py`, plus re-stamped mock summaries and the
recorded `ab-armB-d43*` provider pair. Deterministic review: `ruff check` / `ruff format --check`
clean (196 files), strict mypy clean (49 source files), unit/contract/e2e `680 passed`,
`make audit` in the worktree `0 fail, 1 warn, 8 info` (DOCX checkout-mtime WARN only; both bench rows
`only docs/artefacts changed since`), `git -c core.whitespace=cr-at-eol diff --check` clean.
`vulture`/`deptry`/`pip-audit` are not installed in `.venv`; `rg` and source inspection found no dead
imports, unused helpers or stale comments introduced by D43. No cleanup deletion, refactor or
behavioural change was applied. New in this review: TD-011 is **done** (the P1-5 repeat-dialogue gate
was wired by merged D20 `dd95c2e` at `turn.py:1000-1013`, covered by `test_d20_repair.py:403-426`);
TD-045 records the optional `dropped` sink in `to_validated_actions` and TD-046 records the stale
`E_PREDICATE_NOT_ALLOWED` repair-hint wording/return-shape after D43, both `candidate`; TD-030,
TD-033, TD-034 and TD-037 line references were refreshed for D43/current lines. TD-005/TD-008/
TD-009/TD-010/TD-014/TD-015/TD-016/TD-022/TD-031/TD-032/TD-035/TD-036/TD-038/TD-039/TD-040/TD-041/
TD-042/TD-043/TD-044 remain unchanged. `TASKS.md`/`BACKLOG.md`/`README.md` were not edited by the
cleaner.

---

Last review: **cleanup of merged D44** on `chore/d44` (post-merge PASS, Round 85), branch based on
the D44 merge `15a9653` (feature audited at `26b67c5`/`2b046b7`, implementation `0b6ac81`; Round-85
PASS) and its merge record `64f0704` plus the worktree commit `e16f54c` (current `main`;
`contains main=yes`; `git merge main` → `Already up to date`). The merged D44 diff
(`15a9653^1..15a9653`) implements the day clock and deterministic daily plans: pure
`domain/day_clock.py` (`day_for`/`phase_for`/`phase_window`, `plan_daily_task`, `FixtureRefs`,
`DailyPlan`, `is_open_planner_task`), the mandatory `DZIEN` prompt line in `context_builder.py`,
`T15_create_task.cypher` plus `Writer._create_task_params`/typed guard and unknown-assignee refusal
(`writer.py`), the day-boundary planner hook in `tick_engine.py` (`planner`/`planner-worker`,
`strict_graph_version`, `planner_errors`), D44 unit/storage/tick tests and real-Neo4j planner
integration tests, re-stamped mock summaries and the recorded `ab-armB-d44-base`/`ab-armB-d44`
provider pair. Deterministic review: `ruff check` / `ruff format --check` clean (201 files), strict
`mypy` clean (50 source files), unit/contract/e2e `815 passed`, `make audit` `0 fail, 1 warn,
8 info` (DOCX checkout-mtime WARN only; both bench rows `only docs/artefacts changed since`),
`git diff --check` clean. `vulture`/`deptry`/`pip-audit` are not installed in `.venv`; `rg` and
source/AST inspection found no dead imports or unused private helpers introduced by D44
(`phase_window` is test-only but explicitly required by D44-T1). No cleanup deletion, refactor or
behavioural change was applied. New in this review: TD-047 records the unused `task_id` optional
binding in `writer._params` and TD-048 records the misleading same-name `_OPEN_TASK_STATUSES`
constants in `tick_engine.py` and `day_clock.py`, both `candidate`; TD-005, TD-034, TD-035, TD-036
and TD-040 line references were refreshed for D44-shifted lines. TD-008/TD-009/TD-010/TD-014/
TD-015/TD-016/TD-022/TD-030/TD-031/TD-032/TD-033/TD-037/TD-038/TD-039/TD-041/TD-042/TD-043/
TD-044/TD-045/TD-046 remain unchanged. `TASKS.md`/`BACKLOG.md`/`README.md` were not edited by the
cleaner.

---

Last review: **cleanup of merged D45** on `chore/d45` (post-merge PASS, Round 87), branch based on
the D45 merge `742cd2f` (feature audited at `08ff892`/`dc5aa01`, implementation `d9ef0c8`; Round-87
PASS) and its merge record `7e4f8a3` (current `main`; `contains main=yes`; `git merge main` →
`Already up to date`). The merged D45 diff (`742cd2f^1..742cd2f`) implements the needs drive
behaviour: pure `domain/character.py` needs tick (`character_needs_tick` beside the
unchanged D39 `character_tick`), `T14_character_tick.cypher` plus `Writer._character_tick_params`
typed `social`/`purpose` validation, AGENT-line needs rendering in `context_builder.py`,
`activation_signals.cypher`/`activation.py`/`tick_engine.py` need-pressure activation and per-tick
needs commits, D45 unit/integration tests, re-stamped mock summaries and the recorded
`ab-armB-d45-base`/`ab-armB-d45` provider pair. Deterministic review: `ruff check` / `ruff format
--check` clean (206 files), strict `mypy` clean (50 source files), unit/contract/e2e `876 passed`,
`make audit` `0 fail, 1 warn, 8 info` (DOCX checkout-mtime WARN only; both bench rows `only
docs/artefacts changed since`), `git diff --check` clean. `vulture`/`deptry`/`pip-audit` are not
installed in `.venv`; `rg` and source/AST inspection found no dead imports, unused new helpers or
stale comments introduced by D45. No cleanup deletion, refactor or behavioural change was applied
and no approval question was needed (the cleanup delta is register/evidence-only). New in this
review: TD-049 records the unnamed `0.3` need-gate/`0.1` reason-threshold literals in
`activation.py` as `candidate`; TD-005, TD-034, TD-035, TD-041, TD-047 and TD-048 line references
were refreshed for D45-shifted lines. TD-008/TD-009/TD-010/TD-014/TD-015/TD-016/TD-022/TD-030/
TD-031/TD-032/TD-033/TD-036/TD-037/TD-038/TD-039/TD-040/TD-042/TD-043/TD-044/TD-045/TD-046 remain
unchanged. `TASKS.md`/`BACKLOG.md`/`README.md` were not edited by the cleaner.

---

Last review: **cleanup of merged D46** on `chore/d46` (post-merge PASS, Round 89), branch based on
the D46 merge `f992262` (feature audited at `d1476a4`/`c3b4969`, implementation `3bfe072`, Round-89
PASS) and its merge record `78157e2` plus the worktree-header commit `2c5c10f` (current `main`;
`contains main=yes`; `git merge main` → `Already up to date`). The merged D46 diff
(`f992262^1..f992262`) implements the stimulus loop and ambient world: T1 committed `SPEAK_TO`
stimulus ingestion (`orchestrator/tick_engine.py` `_ingest_speech_stimuli`) with
`graph/cypher/read/event_participants.cypher` and `GraphRepository.event_participants`; T2
`AmbientBeat`/`EventKind.AMBIENT`/`WorldFixture.ambient_beats` (`domain/{ontology,enums}.py`),
`world/demo_v1.json` beats, `T16_ambient_beat.cypher` plus writer validation and tick-cadence
world-namespace commits (`graph/writer.py`, `orchestrator/tick_engine.py`); T3 location-scoped
ambient visibility in `ego_vis_d{1,2,3}.cypher` and world-voice `swiat:` rendering with raw KRAW
suppression (`orchestrator/context_builder.py`); T4 re-stamped mock summaries and the recorded
`ab-armB-d46-base`/`ab-armB-d46` provider pair; new D46 unit/integration tests and query/turn
pipeline test updates. Deterministic review: `ruff check` / `ruff format --check` clean (212
files), strict `mypy` clean (50 source files), unit/contract/e2e `913 passed`, `make audit`
`0 fail, 1 warn, 8 info` (DOCX checkout-mtime WARN only; both bench rows `only docs/artefacts
changed since`), `git diff --check` clean. `vulture`/`deptry`/`pip-audit` are not installed in
`.venv`; `rg`, AST/source inspection and reading of the merged D46 diff found no dead imports,
unused new helpers or stale comments introduced by D46. No cleanup deletion, refactor or
behavioural change was applied and no approval question was needed (the cleanup delta is
register/evidence-only). New in this review: TD-050 (`tests/integration/test_d46_ambient.py`
unused `_repo2` binding and weak `repo.world_state()` assert), TD-051 (unreachable
`gatekeeper is None` guard in `tick_engine._ambient_beat`) and TD-052 (duplicated `AmbientBeat`
model / writer validation), all `candidate`; D46-shifted line references were refreshed for
TD-005, TD-034, TD-035, TD-036, TD-040, TD-043, TD-047 and TD-048. TD-008/TD-009/TD-010/TD-014/
TD-015/TD-016/TD-022/TD-030/TD-031/TD-032/TD-033/TD-037/TD-038/TD-039/TD-041/TD-042/TD-044/
TD-045/TD-046/TD-049 remain unchanged. `TASKS.md`/`BACKLOG.md`/`README.md` were not edited by
the cleaner.

---

Last review: **cleanup of merged D47** on `chore/d47` (post-merge PASS, Round 91), branch based on
the D47 merge `4b95ba7` (feature audited at `3e48d3d`/`d334426`, Round-91 PASS) and its merge
record `5beba9a` plus the worktree-header commit `1fe4c88` (current `main`; `contains main=yes`;
`git merge main` → `Already up to date`). The merged D47 diff (`4b95ba7^1..4b95ba7`) implements
narrator-authored plans and the D11/D15/CI riders: `TASK_CREATION` payload validation/mapping and
the per-agent narrator cap (`orchestrator/synthesizer.py`, `domain/day_clock.py`,
`domain/errors.py` `E_TASK_CAP_EXCEEDED`, `tasks.cypher` returning `created_by`), the S2 tick
barrier (`_StagedS2`, `run` stages / `commit_staged` commits at `TickEngine.run_tick` barrier with
counted `barrier_skipped`, `_commit_system2_barrier`), truthful `S2_CONTRACT_HINT`, summary
`errors` merging `degraded_reasons` per-code max (`benchmarks/harness/ab_external.py`
`_summary_metrics`), CI `workflow_dispatch` + concurrency, the D11 wording sites
(`src/socius_engine/__init__.py`, architecture parts 2/3/4), new D47 unit/integration tests and
updated D34/D38/X2 tests, re-stamped mock summaries and the recorded `ab-armB-d47-base`/
`ab-armB-d47` provider pair. Deterministic review: `ruff check` / `ruff format --check` clean (214
files), strict `mypy` clean (50 source files), unit/contract/e2e `963 passed`, `make audit`
`0 fail, 1 warn, 8 info` (DOCX checkout-mtime WARN only, TD-010; both bench rows report `only
docs/artefacts changed since` → benchmark-neutral, no re-stamp or waiver), `git diff --check`
clean. `vulture`/`deptry`/`pip-audit` are not installed in `.venv`; `rg` and source/AST inspection
found every new D47 symbol/constant referenced (`has_staged`, `barrier_skipped`,
`_strip_agent_handle`, `_task_key`, `is_open_narrator_task`, `NARRATOR_CREATED_BY`,
`NARRATOR_MAX_OPEN`, `E_TASK_CAP_EXCEEDED`, `_summary_metrics`, `commit_staged`, `_StagedS2`,
`_open_tasks_for_task_creation`, `_commit_system2_barrier`) and no dead imports or unused new
helpers. Cleanup-D47 attempted a blocking approval-queue question about TD-053/TD-054 but the
sandbox denied the queue write (`.runtime/approvals/D47.jsonl`, `EPERM`), so no deletion or
refactor was applied and the cleanup delta is register/evidence-only. New in this review: TD-039
is **done** (D47-T2 replaced the stale `AgentDecision` comment at `synthesizer.py:288-289` with
the barrier-staging wording), TD-053 records the unreachable-false `fresh is not None` guard in
`commit_staged`, and TD-054 records the duplicated `open_tasks` reader adaptation between
`synthesizer.py` and `tick_engine.py`; TD-031, TD-035, TD-038, TD-040, TD-041, TD-042, TD-048 and
TD-051 line references were refreshed for D47-shifted lines. TD-005/TD-008/TD-009/TD-010/
TD-014/TD-015/TD-016/TD-022/TD-030/TD-032/TD-033/TD-034/TD-036/TD-037/TD-043/TD-044/TD-045/
TD-046/TD-047/TD-049/TD-050/TD-052 remain unchanged. `TASKS.md`/`BACKLOG.md`/`README.md` were not
edited by the cleaner.

---

Last review: **cleanup of merged D48** on `chore/d48` (post-merge PASS, Round 94), branch based on
the D48 merge `b61f5b0` (feature audited at `142f332`/`e072d48`, Round 94 PASS) and its merge
record `291919f` plus the worktree-header commit `d3ac840` (current `main`; `contains main=yes`;
`git merge main` -> `Already up to date`). The merged D48 diff (`b61f5b0^1..b61f5b0`) implements
typed world effects: `DROP`/`USE`/`PAY_GOLD` in the action contract, semantic and gatekeeper
preconditions (`E_ITEM_NOT_OWNED`, `E_NOT_CO_LOCATED`, `E_REF_UNKNOWN_AGENT`, `E_GOLD_INSUFFICIENT`),
static templates `T18_drop_item`/`T19_use_item`/`T20_transfer_gold` plus read-only
`T21_delivery_guard`, co-location-aware `T7_item_claim`, delivery-requirement fixture validation
and render, `world/demo_v1.json` scenario fix, new D48 unit/integration tests, re-stamped mock
summaries and the recorded `ab-armB-d48-base`/`ab-armB-d48` provider pair. Deterministic review:
`ruff check` / `ruff format --check` clean (216 files), strict `mypy` clean (50 source files),
unit/contract/e2e `979 passed`, `make audit` `0 fail, 1 warn, 8 info` (DOCX checkout-mtime WARN
only, TD-010; both bench rows `only docs/artefacts changed since` -> benchmark-neutral, no re-stamp
or waiver), `git diff --check` clean. `vulture`/`deptry`/`pip-audit` are not installed in `.venv`;
`rg` and AST/source inspection found every new D48 helper referenced (`_active_edge`, `_location_of`,
`_item_placement`, `_bump_keys`, `_transfer_gold_params`) and no dead imports, unused private
helpers or unused new tests. No cleanup deletion, refactor or behavioural change was applied and no
approval question was needed (the cleanup delta is register/evidence-only). New in this review:
TD-055 records the stale `E_UNKNOWN_ACTION` repair hint (`candidate`, source string deferred to the
next code gate), TD-056 records the stale D41-T7 comment above the supported-verb guard
(`candidate`, comment-only deferred with TD-055), and TD-057 records the duplicated `PAY_GOLD`
precondition checks between `SemanticValidator` and `gatekeeper._base_actions` (`candidate`,
two-layer duplication). D48-shifted line references were refreshed for TD-011, TD-030, TD-032,
TD-033, TD-035, TD-037, TD-040, TD-044, TD-045, TD-046, TD-047 and TD-052; TD-033's closed-union
wording was updated for the seventh `PayGold` member and the four-verb supported set.
TD-005/TD-008/TD-009/TD-010/TD-014/TD-015/TD-016/TD-022/TD-031/TD-034/TD-036/TD-038/TD-041/
TD-042/TD-043/TD-049/TD-050/TD-051/TD-053/TD-054 remain unchanged. `TASKS.md`/`BACKLOG.md`/`README.md`
were not edited by the cleaner.

---

Last review: **cleanup of merged D49** on `chore/d49` (post-merge PASS, Round 96), branch based on
the D49 merge `93a2338` (feature audited at `b4af883`/`e24f5de`, implementation `adb4834`, Round 96
PASS) and its merge record `626afb0` (current `main`; `contains main=yes`; `git merge main` ->
`Already up to date`). The merged D49 diff (`93a2338^1..93a2338`) implements movement realism
(autonomy roadmap #6): `CONNECTS` route fixtures/validation/seed/read (`domain/ontology.py`,
`graph/{seed,repository,writer}.py`, `routes.cypher`, `T18_move.cypher` replacing `T1_move.cypher`),
pure `find_route`/`Route`/`RouteEdge`, `MOVE_TO` journey validation and mapping
(`orchestrator/{validators,gatekeeper,turn,executor}.py`, `E_ALREADY_THERE`/`E_IN_TRANSIT`), the
deterministic arrival pass and template (`tick_engine.py`, `arrivals.cypher`, `T19_arrive.cypher`),
transit-state C05/activation exclusion, context exit rendering and prompt/hint updates,
`world/demo_v1.json` `CONNECTS` edge, new D49 unit/integration tests, re-stamped mock summaries and
the recorded `ab-armB-d49-base`/`ab-armB-d49` provider pair. Deterministic review: `ruff check` /
`ruff format --check` clean (218 files), strict `mypy` clean (50 source files), unit/contract/e2e
`1014 passed`, `make audit` `0 fail, 1 warn, 8 info` (DOCX checkout-mtime WARN only, TD-010; both
bench rows `only docs/artefacts changed since` -> benchmark-neutral, no re-stamp or waiver),
`git diff --check` clean. `vulture`/`deptry`/`pip-audit` are not installed in `.venv`; `rg` and
source/AST inspection found every new D49 symbol/helper referenced (`Route`, `RouteEdge`,
`find_route`, `route_edges_from_graph_edges`, `_resolve_routes`, `_in_transit`, `_current_location`,
`_exits_by_location`, `_move_params`, `_arrive_params`, `register_move_route`, `_due_arrivals`,
`_move_gatekeeper`, `MOVE_LEASE_OWNER`, `MOVE_TURN_NAMESPACE`) and no dead imports or unused new
helpers. No cleanup deletion, refactor or behavioural change was applied and no approval question
was needed (the cleanup delta is register/evidence-only). New in this review: TD-058
(`ActionExecutor._move_routes` never cleared), TD-059 (unreachable `gatekeeper is None` guard in
`tick_engine._arrival_pass`), TD-060 (four duplicated `_*_gatekeeper` helpers in `tick_engine.py`),
TD-061 (D49-added unreferenced `_params` optional bindings `arrival_tick`/`from_key`; `path` unused
by `T19_arrive`), TD-062 (engine-driven arrival Event `source` defaults to `"llm"`) and TD-063
(duplicated in-transit precheck in `SemanticValidator` and `gatekeeper._base_actions`), all
`candidate`. D49-shifted line references were refreshed for TD-005, TD-011, TD-030, TD-032,
TD-033, TD-034, TD-035, TD-036, TD-037, TD-039, TD-040, TD-043, TD-044, TD-045, TD-046, TD-047,
TD-048, TD-049, TD-051, TD-052, TD-053, TD-054, TD-055, TD-056 and TD-057; TD-037's stale enum
reference was corrected to `domain/actions.py:117-120`. TD-008/TD-009/TD-010/TD-014/TD-015/TD-016/
TD-022/TD-031/TD-038/TD-041/TD-042/TD-050 remain unchanged. `TASKS.md`/`BACKLOG.md`/`README.md`
were not edited by the cleaner.

---

Last review: **cleanup of merged D70** on `chore/d70` (post-merge PASS, Round 99), branch based on
the D70 merge `450f920` (feature audited at `fefbb82`/`d1dca16`, implementation `e1998c2`/`4e9d3e9`,
Round 99 PASS) and its merge record `e4ba654` (current `main`; `contains main=yes`; `git merge main`
-> `Already up to date`). The merged D70 diff (`450f920^1..450f920`) implements provider-run
efficiency: `tools/prompt_manifest.py` (V1 deterministic prompt manifest + V6 eligibility helper),
`benchmarks/harness/ab_external.py` (V4 bounded matrix workers with per-arm databases, transient
429/5xx backoff and partial-attempt cleanup, V5 usage meter/summary fields), `benchmarks/harness/
metrics.py` (`degraded_rate`/`conflict_retry`), `orchestrator/turn.py` (R-a one-shot REGENERATE
conflict retry + R-b rejection detail), `domain/errors.py`, `graph/writer.py` + new
`G6_read_node_version.cypher` (R-b guard/node/expected/actual detail), `inference/capabilities.py`
and `inference/client.py` (provider-reported token fields), `orchestrator/gatekeeper.py` (R-b detail
propagation), new D70 unit/integration tests, the manifest pair and re-stamped mock summaries, the
recorded `ab-armB-d70-base`/`ab-armB-d70` provider pair and the `WORKFLOW.md` V6/V3 section.
Deterministic review: `ruff check` / `ruff format --check` clean (221 files), strict `mypy` clean
(50 source files), unit/contract/e2e `1055 passed`, `make audit` `0 fail, 1 warn, 8 info` (DOCX
checkout-mtime WARN only, TD-010; both bench rows `only docs/artefacts changed since` ->
benchmark-neutral, no re-stamp or waiver), `git diff --check` clean. `vulture`/`deptry`/`pip-audit`
are not installed in `.venv`; `rg` and AST/source inspection found every new D70 production
symbol/helper referenced (`arm_database`, `_UsageMeter`, `_usage_block`, `_summary_shaping`,
`_summary_result`, `_validate_workers`, `_is_transient_error`, `_retry_transient`,
`_validate_matrix_specs`, `_load_matrix`, `_matrix_entries`, `_bounded_reason`, `_execute_arm`,
`run_matrix`, `_matrix_block`, `_run_matrix_cli`, `_conflict_detail`, `_conflict_repair_note`,
`build_manifest`, `manifest_hashes`, `evaluate_eligibility`) and no dead imports, unused private
helpers or unused new tests. No cleanup deletion, refactor or behavioural change was applied and no
approval question was needed (the cleanup delta is register/evidence-only). TD-009 is **done** via
merged D70 (`450f920`): `trace` is closed in `finally` beside the driver/models (`ab_external.py:508,593-603`),
removing the error-path unflushed-trace risk; indirect coverage is the real-path mid-run 429 retry
test. D70-shifted line references were refreshed for TD-003, TD-004, TD-007, TD-011, TD-035,
TD-040, TD-047, TD-052, TD-061 and TD-062. New in this review: TD-064 (`DEFAULT_CONTEXT_BUDGET`
duplicates `ContextBuilder.S1_BUDGET`) and TD-065 (`_UsageMeter` explicit pass-through methods
beyond production-used `probe`), both `candidate` with no source edit. TD-008/TD-010/TD-014/
TD-015/TD-016/TD-022/TD-031/TD-032/TD-033/TD-034/TD-036/TD-037/TD-038/TD-041/TD-042/TD-043/
TD-044/TD-045/TD-046/TD-048/TD-049/TD-050/TD-051/TD-053/TD-054/TD-055/TD-056/TD-057/TD-058/
TD-059/TD-060/TD-063 remain unchanged. `TASKS.md`/`BACKLOG.md`/`README.md` were not edited by the
cleaner.

---

Last review: **cleanup of merged D50** on `chore/d50` (post-merge PASS, Round 101), branch based on
the D50 merge `8c6950d` (feature audited at `686a110`/`7dfd6a2`, Round 101 PASS) and its merge
records `ee9c997`/`458b9d2` (current `main`; `contains main=yes`; `git merge main` -> `Already up to
date`). The merged D50 diff (`8c6950d^1..8c6950d`) implements living-simulation evaluation and
dialogue quality: `benchmarks/harness/metrics.py` (additive `evaluation` block, movement/speech/
thread/followup metrics, `scenario_movement`, `degradation_from_summaries`,
`assert_deterministic_zero`), `benchmarks/harness/ab_external.py` (`planner` matrix/CLI switch,
`--assemble-matrix`, deterministic matrix evaluation/degradation aggregates, summary keys and
`_arm_block` forward), `orchestrator/turn.py` (D22 one-sentence Polish prompt clause and D21-a
18-tick/0.65 repeat gate), the D50 unit tests and updated repeat-policy tests, the mock summary
re-stamp and the 12-arm provider/base evidence and manifests. Deterministic review: `ruff check` /
`ruff format --check` clean (223 files), strict `mypy` clean (50 source files), unit/contract/e2e
`1075 passed`, `make audit` `0 fail, 1 warn, 8 info` (DOCX checkout-mtime WARN only, TD-010; both
bench rows `only docs/artefacts changed since` -> benchmark-neutral, no re-stamp or waiver),
`git diff --check` clean. `vulture`/`deptry`/`pip-audit` are not installed in `.venv`; `rg` and
source/AST inspection found every new D50 production symbol/helper referenced and no dead imports
or unused new test helpers beyond the recorded TD-070. No source, test or benchmark file was
changed in this cleanup (the delta is register/evidence-only): cleanup-D50 Round 102 flagged the
earlier comment-only edit to `src/socius_engine/simulation/scripted_inference.py:23-24` as
unapproved, so it was reverted and the stale ``DIALOGUE_SIMILARITY_THRESHOLD`` `(0.85)` comment
was recorded as TD-071 `candidate` for the next code gate (same treatment as TD-039/TD-056). No
deletion or refactor of an ambiguous candidate was applied. New in this review:
TD-066 (`_logical_arm_group` duplicates `_arm_group`), TD-067 (`_merge_counts` duplicates
`_merge_histogram`), TD-068 (`assemble_matrix` unused `retry_attempts` parameter), TD-069
(`scenario_movement`/`_transit_at_horizon` duplicated CONNECTS parsing), TD-070
(`test_d50_dialogue.py::_ctx` dead non-`barris` branch) and TD-071 (stale repeat-threshold comment),
all `candidate`. D50-shifted line references were refreshed for TD-003, TD-007, TD-009, TD-011,
TD-035 and TD-065.
TD-008/TD-010/TD-014/TD-015/TD-016/TD-022/TD-031/TD-032/TD-033/TD-034/TD-036/TD-037/TD-038/
TD-040/TD-041/TD-042/TD-043/TD-044/TD-045/TD-046/TD-047/TD-048/TD-049/TD-050/TD-051/TD-052/
TD-053/TD-054/TD-055/TD-056/TD-057/TD-058/TD-059/TD-060/TD-061/TD-062/TD-063/TD-064/TD-065
remain unchanged. `TASKS.md`/`BACKLOG.md`/`README.md` were not edited by the cleaner.

---

Last review: **cleanup of merged D51** on `chore/d51` (post-merge PASS, Round 104), branch based on
the D51 merge `15078dc` (feature audited at `3137bbe`/`9a25311`, implementation `092690a`, Round 104
PASS) and its merge record `69bdf27` (current `main`; `contains main=yes`; `git merge main` ->
`Already up to date`). The merged D51 diff (`15078dc^1..15078dc`) implements improvised acts and
declarative task conditions: `Improvise` action + `EventKind.ACTION` + `T17_improv_event`
Event-only write and witness stimulus (`domain/{actions,enums,writes}.py`,
`orchestrator/{turn,validators,gatekeeper,executor,tick_engine}.py`, `graph/writer.py`), the closed
`TaskCondition` DSL/evaluator/formatter and fixture-load reference validation
(`domain/conditions.py`, `domain/ontology.py`), seeded `condition_*` props and static T22..T25 read
guards dispatched canonically from the writer (`graph/seed.py`, `graph/cypher/read/T22..T25`,
`writer.py`), `warunek:` rendering and the repairable `E_TASK_REQUIREMENT_UNMET` precheck + commit
backstop (`context_builder.py`, `validators.py`, `writer.py`), `attempted_action_type` diagnostics
and the `improv_*`/`condition_refusal` metrics (`domain/decision.py`, `turn.py`,
`benchmarks/harness/{metrics,ab_external}.py`), new D51 unit/integration tests, the re-stamped mock
summaries and the recorded `ab-armB-d51-base`/`ab-armB-d51` provider pair plus manifest/eligibility
pair. Deterministic review: `ruff check` / `ruff format --check` clean (226 files), strict `mypy`
clean (51 source files), unit/contract/e2e `1114 passed`, `make audit` `0 fail, 1 warn, 8 info`
(DOCX checkout-mtime WARN only, TD-010; both bench rows `only docs/artefacts changed since` ->
benchmark-neutral, no re-stamp or waiver), `git diff --check` clean. `vulture`/`deptry`/`pip-audit`
are not installed in `.venv`; `rg` and AST/source inspection found every new D51 production
symbol/helper referenced (`TaskCondition`, `format_condition`, `condition_from_props`,
`evaluate_condition`, `effective_condition`, `CONDITION_TEMPLATE_BY_KIND`, `_contains_cypher_token`,
`_cypher_leak_pointer`, `_condition_refusal_split`, `_improv_commits`, `_improv_degraded`,
`_cypher_leak_on_what`, `_what_not_blank`) and no unused new test helpers. No cleanup deletion,
refactor or behavioural change was applied and no approval question was needed (the cleanup delta
is register/evidence-only). TD-055 is **done** via merged D51 (`15078dc`): `validators.py:322-325`
now lists `PAY_GOLD, IMPROVISE` in the `E_UNKNOWN_ACTION` repair hint. D51-shifted line references
were refreshed for TD-003, TD-005, TD-011, TD-030, TD-033, TD-034, TD-035, TD-036, TD-037, TD-039,
TD-040, TD-044, TD-045, TD-046, TD-047, TD-048, TD-051, TD-052, TD-054, TD-056, TD-057, TD-058,
TD-059, TD-060, TD-061, TD-062, TD-063, TD-066, TD-067, TD-068 and TD-069. New in this review:
TD-072 (unused `"what"` optional `_params` binding), TD-073 (unreachable final `return None` in
`evaluate_condition`), TD-074 (`_cypher_leak_pointer` dialogue-field mismatch) and TD-075
(`T21_delivery_guard` now test-only, retained by the D51 contract), all `candidate`.
TD-008/TD-010/TD-014/TD-015/TD-016/TD-022/TD-031/TD-032/TD-038/TD-041/TD-042/TD-043/TD-049/
TD-050/TD-053/TD-064/TD-065/TD-070/TD-071 remain unchanged. `TASKS.md`/`BACKLOG.md`/`README.md`
were not edited by the cleaner.

---

Last review: **cleanup of merged D52** on `chore/d52` (post-merge PASS, Round 106), branch based on
the D52 merge `735e0f0` (feature audited at `3b350e9`/`5891b80`, implementation `67175fa`, Round 106
PASS) and its merge record `3037fa1` (current `main`; `contains main=yes`; `git merge main` ->
`Already up to date.`). The merged D52 diff (`735e0f0^1..735e0f0`) implements affordances and intent
resolution: `DOSTĘPNE` affordance rendering from the authorised snapshot (`orchestrator/context_builder.py`),
the structured `Intent`/`IntentAction` action model (`domain/actions.py`, `domain/decision.py`,
`domain/errors.py` new `E_INTENT_UNSUPPORTED`), fixture synonym table + validation
(`domain/ontology.py`, `world/demo_v1.json`), the pure resolver (`domain/intent.py`), fallback
table loading (`orchestrator/intent_rules.py`), pre-resolution/leak guards and normal-path
delegation (`orchestrator/validators.py`, `orchestrator/gatekeeper.py`), prompt/hint and replay
diagnostics (`orchestrator/turn.py`, `orchestrator/tick_engine.py`), `intent_*` metrics
(`benchmarks/harness/metrics.py`, `benchmarks/harness/ab_external.py`), new D52 unit/integration
tests, the re-stamped mock summaries and the recorded `ab-armB-d52-base`/`ab-armB-d52` provider
pair plus manifest/eligibility pair. Deterministic review: `ruff check` / `ruff format --check`
clean (230 files), strict `mypy` clean (53 source files), unit/contract/e2e `1157 passed`,
`make audit` `0 fail, 1 warn, 8 info` (DOCX checkout-mtime WARN only, TD-010; both bench rows
`stamped 67175fa...; only docs/artefacts changed since` -> benchmark-neutral, no re-stamp or
waiver), `git diff --check` clean. `vulture`/`deptry`/`pip-audit` are not installed in `.venv`; `rg`
and AST/source inspection found every new D52 production symbol/helper referenced except the
candidates below, and no dead imports or unused new test helpers. No cleanup deletion, refactor or
behavioural change was applied and no approval question was needed (the cleanup delta is
register/evidence-only). New in this review: TD-076 (`IntentDecisionResolution.decision` /
`.raw_intent` never read; `ResolvedIntent.raw_intent` is test-pinned), TD-077 (`IntentAction`
branches in `_decision_text` / `_cypher_leak_pointer` unreachable after pre-resolution), TD-078
(unreachable/duplicated defensive guards in `domain/intent.py`) and TD-079 (`_commit_recorded`
duplicates the commit/report path and leaves replay diagnostics empty), all `candidate`.
D52-shifted line references were refreshed for TD-005, TD-011, TD-030, TD-033, TD-034, TD-035,
TD-036, TD-037, TD-045, TD-046, TD-048, TD-051, TD-052, TD-054, TD-056, TD-057, TD-059, TD-060,
TD-062, TD-063, TD-066, TD-067, TD-068, TD-069 and TD-074; TD-033's closed-union wording was
updated for `Improvise` + `IntentAction` (nine members) and TD-063's duplicated predicate note for
`IntentAction`. TD-008/TD-010/TD-014/TD-015/TD-016/TD-022/TD-031/TD-032/TD-038/TD-041/TD-042/
TD-043/TD-049/TD-050/TD-053/TD-064/TD-065/TD-070/TD-071/TD-072/TD-073/TD-075 remain unchanged.
`TASKS.md`/`BACKLOG.md`/`README.md` were not edited by the cleaner.

---

Last review: **cleanup of merged D53** on `chore/d53` (post-merge PASS, Round 108), branch based on
the D53 merge `0869471` (feature audited at `b103bf3`, implementation `0b1a2f6`, Round 108 PASS)
and its merge record `2a0034f` (current `main`; `contains main=yes`; `git merge main` ->
`Already up to date.`). The merged D53 diff (`db9a756..0869471`) adds the public embedding API
(`src/socius_engine/api/{__init__,adapter_loading,engine,mock,worker}.py`), the adapter protocol
handshake (`simulation/adapter.py`), packaging/resources (`LICENSE`, `py.typed`, `pyproject.toml`,
`uv.lock`, `graph/resources.py`, `graph/provisioning.py`), the role-connection split
(`graph/connection.py`, `cli/commands/{run,common,consistency,bench}.py`, `api/engine.py`), worker
compose profile (`docker-compose.yml`, `Makefile`, `.env.example`), new D53 unit/integration tests,
the D53 manifest pair and re-stamped mock summaries, and `docs/engineering/API.md`. Deterministic
review: `ruff check` / `ruff format --check` clean (241 files), strict `mypy` clean (87 source
files), unit/contract/e2e `1172 passed`, `make audit` `0 fail, 1 warn, 9 info` (DOCX
checkout-mtime WARN only, TD-010; both bench rows `stamped 0b1a2f6...; only docs/artefacts changed
since` -> benchmark-neutral, no re-stamp or waiver), `git diff --check` clean.
`vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi, so they
were not run; `rg` over `src`/`tests`/`benchmarks`/`tools`/`docs` plus AST unused-local inspection
found every new D53 production symbol/helper referenced except TD-080 and TD-081, and no dead
imports or unused new test helpers (the `api/worker.py` `NotImplementedError` audit INFO entries
are the worker's `AbstractEnvironmentAdapter` placeholders, not stubs). **No deletion or refactor
was applied**: the cleaner attempted blocking approval-queue requests for TD-080/TD-081/TD-082, but
the sandbox denied the write to `.runtime/approvals/D53.jsonl` (`EPERM`, same constraint as
cleanup-D37/D47), so the delete/keep decisions are unrecorded and the items stay `candidate`; the
cleanup delta is register/evidence-only. New in this review: TD-080 (`_registered_adapter_names`
dead private helper), TD-081 (`_close_all` dead private helper), TD-082 (`WORLD_DIR` public export
now unused), TD-083 (duplicated capabilities read / repeated resolution branches and
`inspect_adapter` rebuild), TD-084 (provisioning docstring duplication), TD-085 (test-only
single-element loop in `test_d53_packaging.py`), TD-086 (`AgentMockInference._agents` retained but
read only in `__init__`), all `candidate`. D53-shifted line references were refreshed for TD-014
(`cli/commands/common.py:37-74`), TD-043 (`repository.py:228-239`), TD-053 (`repository.py:132-141`)
and TD-054 (`repository.py:192-203`). TD-005, TD-011, TD-016, TD-030, TD-031, TD-032, TD-033,
TD-034, TD-035, TD-036, TD-037, TD-038, TD-040, TD-041, TD-042, TD-044, TD-045, TD-046, TD-047,
TD-048, TD-049, TD-050, TD-051, TD-052, TD-056, TD-057, TD-058, TD-059, TD-060, TD-061, TD-062,
TD-063, TD-064, TD-065, TD-066, TD-067, TD-068, TD-069, TD-070, TD-071, TD-072, TD-073, TD-074,
TD-075, TD-076, TD-077, TD-078 and TD-079 remain unchanged (`tick_engine.py` line numbers did not
shift: D53 replaced one import line and added one, net 0). `TASKS.md`/`BACKLOG.md`/`README.md` were
not edited by the cleaner.

---

Last review: **cleanup of merged D54** on `chore/d54` (post-merge PASS, Round 111), branch based on
the D54 merge `042891a` (feature audited at `fac50f6`/`0562ada`, implementation `10367e1` +
remediation `8c4f407`, Round 111 PASS after Round 110 FAIL) and its merge record `ecbe091` (current
`main`; `contains main=yes`; `git merge main` -> `Already up to date.`). The merged D54 diff adds
recorded external ingress with deterministic ids/timestamps and bounded/redacted payload summaries
(`domain/decision.py`, `orchestrator/tick_engine.py`), typed adapter-call failures and the tick
`deadline_ms` budget (`tick_engine.py`), the P3-slice conformance kit
(`src/socius_engine/testing/{__init__,conformance,skeleton,quickstart}.py`), the adapter-failure
metrics (`benchmarks/harness/metrics.py`), new unit/contract tests, the D54 manifest pair and
re-stamped mock summaries, and `docs/engineering/API.md`. Deterministic review: `ruff check` /
`ruff format --check` clean (247 files), strict `mypy` clean (91 source files), unit/contract/e2e
`1206 passed`, `make audit` `0 fail, 1 warn, 9 info` (DOCX checkout-mtime WARN only, TD-010; both
bench rows `stamped 8c4f407...; only docs/artefacts changed since` -> benchmark-neutral, no
re-stamp or waiver), `git diff --check` clean. `vulture`/`deptry`/`pip-audit` are not installed in
`.venv` and the sandbox blocks pypi, so they were not run; `rg` plus AST unused-import/local and
symbol-reference inspection found every new D54 production symbol/helper referenced and no dead
imports or unused new test helpers. **No deletion or refactor was applied**: the cleaner attempted
a blocking approval-queue request for TD-087 but the sandbox denied the write to
`.runtime/approvals/cleanup-D54.jsonl` (`EPERM`, same constraint as cleanup-D37/D47/D53), so the
delete/keep decision is unrecorded and the item stays `candidate`; the cleanup delta is
register/evidence-only. TD-005 is **done** via merged D54 (`042891a`): `deadline_ms` is now
validated, read and enforced. TD-035 is **done** via merged D54 (`042891a`): adapter rows use the
deterministic `record.event_id` instead of `uuid4()`. New in this review: TD-087 (`_last_tick_end`
write-only in `AdapterSkeleton`), TD-088 (repeated `ConformanceReport` return construction in
`testing/conformance.py`) and TD-089 (test `_expected_id` duplicates the canonical payload
composition in `tick_engine._external_row`), all `candidate`. D54-shifted line references were
refreshed for TD-005, TD-038, TD-039, TD-048, TD-051, TD-054, TD-059, TD-060, TD-062, TD-066,
TD-067, TD-069, TD-081 and TD-083. TD-008/TD-010/TD-014/TD-015/TD-016/TD-022/TD-030/TD-031/
TD-032/TD-033/TD-034/TD-036/TD-037/TD-040/TD-041/TD-042/TD-043/TD-044/TD-045/TD-046/TD-047/
TD-049/TD-050/TD-052/TD-053/TD-056/TD-057/TD-058/TD-061/TD-063/TD-064/TD-065/TD-068/TD-070/
TD-071/TD-072/TD-073/TD-074/TD-075/TD-076/TD-077/TD-078/TD-079/TD-080/TD-082/TD-084/TD-085/
TD-086 remain unchanged. `TASKS.md`/`BACKLOG.md`/`README.md` were not edited by the cleaner.

---

Last review: **cleanup of merged D55** on `chore/d55` (post-merge PASS, Round 113), branch based on
the D55 merge `aa9a805` (feature audited at `a4158f4`, implementation `3902983` + evidence `a4158f4`)
and its merge record `aab8dcf` (current `main`; `contains main=yes`; `git merge main` ->
`Already up to date.`). The merged D55 diff adds the host-paced interactive driver profile
(`SociusEngine.step`/`submit_external_event`, `interactive`/`interactive_system2_every` settings and
`TickEngine` wiring, `INTERACTIVE_MAX_ATTEMPTS = 2`), the median/p95 tick metric
(`benchmarks/harness/metrics.py`), the recorded-provider latency probe
(`benchmarks/harness/latency_probe.py`), the JSON/JSONL session save/rewind bundle
(`src/socius_engine/api/session.py`, `SociusEngine.save_session`/`rewind`, per-component
`reset_for_replay`), new D55 unit/integration tests, the D55 manifest pair + latency-probe summary,
re-stamped mock summaries, and `docs/engineering/API.md`. Deterministic review: `ruff check` /
`ruff format --check` clean (252 files), strict `mypy` clean (92 source files), unit/contract/e2e
`1221 passed` plus `test_provider_keys.py::test_settings_defaults_to_no_key`, which fails only
because the sandbox/dev environment exports `LLM_API_KEY`/`LLM_SYSTEM2_API_KEY` and passes when
those env vars are unset (environment-only artefact, not a repo finding); `make audit` (`tools/audit_repo.py`
run from the worktree) `0 fail, 1 warn, 9 info` (DOCX checkout-mtime WARN only, TD-010; both bench
rows `stamped 3902983d...; only docs/artefacts changed since` -> benchmark-neutral, no re-stamp or
waiver), `git diff --check` clean. `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and
the sandbox blocks pypi, so they were not run; `rg` plus AST unused-import/local/symbol inspection
found every new D55 production symbol/helper referenced and no dead imports or unused new test
helpers. **No deletion or refactor was applied**: the cleaner attempted a blocking approval-queue
request for TD-090 but the sandbox denied the write to `.runtime/approvals/cleanup-D55.jsonl`
(`EPERM`, same constraint as cleanup-D37/D47/D53/D54), so the delete/keep decisions for TD-090..TD-094
are unrecorded and the items stay `candidate`; the cleanup delta is register/evidence-only. New in
this review: TD-090 (`SociusEngine.rewind` always-true `isinstance(self._tick_engine, TickEngine)`
guard), TD-091 (`latency_probe.py` now-dead `ImportError` fallback for `INTERACTIVE_MAX_ATTEMPTS`),
TD-092 (`session.py` unused public `SESSION_*_FILE` aliases), TD-093 (`_normalise_external_target_ids`
duplicates `tick_engine._normalise_target_ids`), TD-094 (duplicated `interactive_system2_every`
validation in `create_engine`/`TickEngine`), all `candidate`. D55-shifted line references were
refreshed for TD-005, TD-011, TD-031, TD-035, TD-038, TD-039, TD-040, TD-048, TD-051, TD-053,
TD-054, TD-058, TD-059, TD-060, TD-062, TD-071, TD-076, TD-079, TD-081, TD-083 and TD-089. TD-008, TD-010, TD-014,
TD-015, TD-016, TD-022, TD-030, TD-032, TD-033, TD-034, TD-036, TD-037, TD-041, TD-042, TD-043,
TD-044, TD-045, TD-046, TD-047, TD-049, TD-050, TD-052, TD-056, TD-057, TD-061, TD-063, TD-064,
TD-065, TD-066, TD-067, TD-068, TD-069, TD-070, TD-072, TD-073, TD-074, TD-075, TD-077,
TD-078, TD-080, TD-082, TD-084, TD-085, TD-086, TD-087 and TD-088 remain unchanged (TD-076 was
refreshed in remediation of audit Round 115).
`TASKS.md`/`BACKLOG.md`/`README.md` were not edited by the cleaner.

---

Last review: **cleanup of merged D56** on `chore/d56` (post-merge PASS, Round 118), branch based on
the D56 merge `d02ff11` (feature audited at `c3706ca`/`11e034f`, implementation `4377942` + test
`1f928d6` + evidence `11e034f`, Round 118 PASS) and its merge record `783a2b9` (current `main`;
`contains main=yes`; `git merge main` -> `Already up to date.`). The merged D56 diff adds the
deterministic off-stage routine (`domain/routine.py`, `TickReport.routine` at `decision.py:360-362`,
`TickEngine._routine_records`), the additive `society` metrics block
(`benchmarks/harness/metrics.py::society_from_reports`/`trust_graph_shape`/`metrics_from_reports`,
`benchmarks/harness/scale.py`, `benchmarks/harness/ab_external.py` and the `socius bench` rows),
`GraphRepository.graph_shape()` + `read/graph_shape.cypher`, the `Settings.cognitive_budget` wirings
(`api/engine.py`, `cli/commands/run.py`, `cli/commands/bench.py`), the scale-world generator
(`simulation/worldgen.py`), `scenarios/scale-20.json`, the D56 manifest pair + eligibility, the
recorded 20-agent provider scale probe summaries/spec, re-stamped mock summaries, new D56
unit/integration tests and `docs/engineering/API.md`. Deterministic review: `ruff check` /
`ruff format --check` clean (260 files), strict `mypy` clean (93 source files), unit/contract/e2e
`1266 passed` (`env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY`), `make audit` (`tools/audit_repo.py`
run from the worktree) `0 fail, 1 warn, 9 info` (DOCX checkout-mtime WARN only, TD-010; both bench
rows `stamped 1f928d6f...; only docs/artefacts changed since` -> benchmark-neutral, no re-stamp or
waiver), `git diff --check` clean. `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and
the sandbox blocks pypi, so they were not run; `rg` plus AST unused-import/local/symbol inspection
found every new D56 production symbol/helper referenced and no dead imports or unused new test
helpers beyond TD-098/TD-099. **No deletion or refactor was applied**: the cleaner attempted
blocking approval-queue requests for TD-095..TD-100 (C-1..C-5) but the sandbox denied the write to
`.runtime/approvals/cleanup-D56.jsonl` (`EPERM`, same constraint as cleanup-D37/D47/D53/D54/D55), so
the delete/keep/refactor decisions are unrecorded and the items stay `candidate`; the cleanup delta
is register/evidence-only. New in this review: TD-095 (`tick_engine._routine_records` always-true
`active` filter), TD-096 (`worldgen` facts loop recomputes the `LOCATED_IN` location derivation),
TD-097 (trust-graph mapping built differently by `scale.py`/`ab_external.py`/`bench.py` and
re-normalised in `metrics._trust_graph_block`), TD-098 (`_FakeRoles.closed` write-only test double
state), TD-099 (source-text `inspect.getsource`/regex assertions in `test_d56_ab_scale.py`), TD-100
(`_society_block` untested `ImportError` `sys.path` fallback in `cli/commands/bench.py`), TD-101
(`scale.py` docstring claims `--real-provider` runs against `LLM_BASE_URL` while the flag raises
"not wired yet"; audit A10 #4) and TD-102 (`TraceWriter` append-mode pitfall for repeated
`socius bench` runs; audit A10 #3), all `candidate`. Audit A10 #1 (initial routine-only window),
#2 (sparse generated trust graph), #5 (probe budget headroom) and #6 (probe traces gitignored) are
behaviour/fixture/content/policy observations rather than cleanup edits and are left to the
feature/architect gates. D56-shifted line references were refreshed for TD-005, TD-035, TD-038,
TD-039, TD-043, TD-048, TD-051, TD-053, TD-054, TD-059, TD-060, TD-062, TD-065, TD-066, TD-067,
TD-068, TD-069, TD-074, TD-081, TD-083, TD-089, TD-090, TD-093 and TD-094. TD-008, TD-010, TD-014,
TD-015, TD-016, TD-022, TD-030, TD-031, TD-032, TD-033, TD-034, TD-036, TD-037, TD-040, TD-041,
TD-042, TD-044, TD-045, TD-046, TD-047, TD-049, TD-050, TD-052, TD-056, TD-057, TD-058, TD-061,
TD-063, TD-064, TD-070, TD-071, TD-072, TD-073, TD-075, TD-076, TD-077, TD-078, TD-079, TD-080,
TD-082, TD-084, TD-085, TD-086, TD-087, TD-088, TD-091 and TD-092 remain unchanged.
`TASKS.md`/`BACKLOG.md`/`README.md` were not edited by the cleaner.

---

Last review: **cleanup of merged D57** on `chore/d57` (post-merge PASS, Round 120), branch based on
the D57 merge `617e030` (feature audited at `a24afc2`/`30d0976`, implementation `d59f8f5` + evidence
`a24afc2`, Round 120 PASS) and its merge record `cd43582` (current `main`; `contains main=yes`;
`git merge main` -> `Already up to date.`). The merged D57 diff implements the configurable day
clock: `Settings.ticks_per_day = 20`/`TICKS_PER_DAY` env decoding (`config/settings.py`), one
validator `validate_ticks_per_day` and parameterised derived clock helpers (`domain/day_clock.py`),
`create_engine(ticks_per_day=None)`/`socius run --ticks-per-day`, wired `DZIEN` render, planner
boundary/due tick, S2 horizon + rendered contract hint, derived ambient cadence and D56 society
throughput, digest-excluded `TickReport.ticks_per_day`, session `profile.ticks_per_day` with
pre-reset `rewind` refusal, a default-20 manifest pair/eligibility + re-stamped mock summaries, new
D57 unit/integration tests and `docs/engineering/API.md`. Deterministic review: `ruff check` /
`ruff format --check` clean (262 files), strict `mypy` clean (93 source files), unit/contract/e2e
`1312 passed` (`env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY`), `make audit` (`tools/audit_repo.py`
run from the worktree) `0 fail, 1 warn, 9 info` (DOCX checkout-mtime WARN only, TD-010; both bench
rows `stamped d59f8f5...; only docs/artefacts changed since` -> benchmark-neutral, no re-stamp or
waiver), `git diff --check` clean. `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and
the sandbox blocks pypi, so they were not run; `rg` plus AST unused-import/local/symbol inspection
found every new D57 production symbol/helper referenced except `AMBIENT_CADENCE` (TD-103), and no
dead imports or unused new test helpers beyond `_FakeRoles.closed` (TD-104). **No deletion or
refactor was applied**: the cleaner attempted blocking approval-queue requests for TD-103..TD-109
(C-1..C-7) but the sandbox denied the write to `.runtime/approvals/cleanup-D57.jsonl` (`EPERM`, same
constraint as cleanup-D37/D47/D53/D54/D55/D56), so the delete/keep/refactor decisions are unrecorded
and the items stay `candidate`; the cleanup delta is register/evidence-only. New in this review:
TD-103 (`AMBIENT_CADENCE` dead constant), TD-104 (`_FakeRoles.closed` write-only test-double
state), TD-105 (duplicated pydantic env/`.env` source subclasses and private `_init_state`
forwarding; audit A10 #2), TD-106 (fixed ambient offset suppresses beats at `ticks_per_day` 4/8;
audit A10 #1), TD-107 (keyword-parameter threading vs a `Clock` object; audit A10 #3), TD-108
(1-tick manifest blindness to non-default `DZIEN`; audit A7/A10 #4) and TD-109 (bench CSV CRLF
line endings; audit A10 #5), all `candidate`. D57-shifted line references were refreshed for
TD-005, TD-006, TD-031, TD-034, TD-035, TD-036, TD-038, TD-039, TD-040, TD-048, TD-051, TD-053,
TD-054, TD-059, TD-060, TD-062, TD-064, TD-066, TD-067, TD-081, TD-083, TD-089, TD-090, TD-093,
TD-094 and TD-095. TD-008, TD-010, TD-014, TD-015, TD-016, TD-022, TD-030, TD-032, TD-033, TD-037,
TD-041, TD-042, TD-043, TD-044, TD-045, TD-046, TD-047, TD-049, TD-050, TD-052, TD-056, TD-057,
TD-058, TD-061, TD-063, TD-065, TD-068, TD-069, TD-070, TD-071, TD-072, TD-073, TD-074, TD-075,
TD-076, TD-077, TD-078, TD-079, TD-080, TD-082, TD-084, TD-085, TD-086, TD-087, TD-088, TD-091,
TD-092, TD-096, TD-097, TD-098, TD-099, TD-100, TD-101 and TD-102 remain unchanged.
`TASKS.md`/`BACKLOG.md`/`README.md` were not edited by the cleaner.

---

Last review: **cleanup of merged D58** on `chore/d58` (post-merge PASS, Round 122), branch based on
the D58 merge `644654f` (feature audited at `d2e2147`/`9008f64`, implementation `9e542c9` + mock
re-stamp `0546de1` + evidence `d2e2147`, Round 122 PASS) and its merge record `acda716` (current
`main`; `contains main=yes`; `git merge main` -> `Already up to date.`). The merged D58 diff adds the
multi-client frontend surface: `api/driver_lock.py` (in-process + advisory file driver lock and
stale rule), session-scoped trace paths (`api/session.py`, `cli/commands/run.py`), the `INV-04`
`L5_seal_tick` tick-cursor guard (`domain/invariants.py`, `graph/writer.py`), `api/view.py`
(`TraceView`/`TraceCursor`/`TraceViewPage`/`WorldStateSnapshot` + `iter_trace_reports`),
streaming `socius view` (`cli/commands/view.py`), ingress identity/idempotency/receipts and bounds
(`api/engine.py`, `domain/decision.py`, `orchestrator/tick_engine.py`), `api/binding.py`
(`ClientBindingRegistry`/`ClientBinding` and pre-reset rewind validation), atomic per-file session
bundles (`api/session.py`), `docs/engineering/API.md`, new D58 unit/integration tests, the
identical manifest pair/eligibility and re-stamped mock summaries. Deterministic review: `ruff
check` / `ruff format --check` clean (267 files), strict `mypy` clean (96 source files),
unit/contract/e2e `1329 passed` (`env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY`), `make audit`
(`tools/audit_repo.py` run from the worktree) `0 fail, 1 warn, 9 info` (DOCX checkout-mtime WARN
only, TD-010; both bench rows `stamped 9e542c98...; only docs/artefacts changed since` ->
benchmark-neutral, no re-stamp or waiver), `git diff --check` clean. `vulture`/`deptry`/`pip-audit`
are not installed in `.venv` and the sandbox blocks pypi, so they were not run; `rg` plus AST
unused-import/local/symbol inspection found no dead imports or unused test helpers introduced by
D58, and the only new dormant production surfaces are recorded as TD-111/TD-112. **No deletion or
refactor was applied**: the cleaner attempted a blocking approval-queue request
(`cleanup-D58` C-1) but the sandbox denied the write to `.runtime/approvals/cleanup-D58.jsonl`
(`EPERM`, same constraint as cleanup-D37/D47/D53..D57), so the decisions for TD-110..TD-114 stay
unrecorded; the approval queue is empty and the cleanup delta is register/evidence-only. New in
this review: TD-110 (duplicated `max_pending_external_events` validation in `SociusEngine.__init__`
and `create_engine`), TD-111 (unreachable duplicate session check in `TraceView.read_after`),
TD-112 (unreferenced D58 public convenience surfaces: `ClientBindingRegistry.__len__`,
`TraceView.path`/`session_id`, `DriverLock.trace_path`/`session_id`), TD-113 (`render_overview`
now production-uncalled and duplicated by `_render_overview_stream`), TD-114 (repeated stale-mtime
block in `_lock_is_stale`), plus audit A10 observations as TD-115..TD-123 (`EventQueue._seen`
unbounded, `replay_trace` whole-file read, per-file-only bundle atomicity, O(n) `world_state`,
`DriverLock` O_CREAT|O_EXCL/PID race, pending-ingress durability/restart `next_tick=0`, Windows
rewind/unlink reader hazard, unpinned worker session trace-path relocation, dual `socius view
--limit` meaning), all `candidate`. D58-shifted line references were refreshed for TD-005, TD-035,
TD-038, TD-040, TD-047, TD-048, TD-051, TD-052, TD-054, TD-059, TD-060, TD-061, TD-062, TD-072,
TD-074, TD-081, TD-083, TD-089, TD-090, TD-092, TD-093, TD-094, TD-095, TD-103, TD-106 and TD-107.
TD-008, TD-010, TD-014, TD-015, TD-016, TD-022, TD-030, TD-031, TD-032, TD-033, TD-034, TD-036,
TD-037, TD-041, TD-042, TD-043, TD-044, TD-045, TD-046, TD-049, TD-050, TD-053, TD-056, TD-057,
TD-058, TD-063, TD-064, TD-065, TD-066, TD-067, TD-068, TD-069, TD-070, TD-071, TD-073, TD-075,
TD-076, TD-077, TD-078, TD-079, TD-080, TD-082, TD-084, TD-085, TD-086, TD-087, TD-088, TD-091,
TD-096, TD-097, TD-098, TD-099, TD-100, TD-101, TD-102, TD-104, TD-105, TD-108 and TD-109 remain
unchanged. `TASKS.md`/`BACKLOG.md`/`README.md` were not edited by the cleaner.

---

Last review: **cleanup of merged D59** on `chore/d59` (post-merge PASS, Round 125 after Round 124
FAIL), branch based on the D59 merge `d0a4224` (feature audited at `f6876ca`/`ce5b83d`, implementation
`aab4312` + mock re-stamp `fc642f7`, Round 125 PASS) and its merge record `f216277` (current `main`;
`contains main=yes`; `git merge main` -> `Already up to date.`). The merged D59 diff adds participant
mode: `Player` binding identity (`api/binding.py`), `player_key_for` (`domain/ontology.py`), talk and
possession submission plus atomic admission (`api/engine.py`), `PlayerReceipt`/`PlayerTurn` and
`Visibility.PRIVATE` (`domain/decision.py`, `domain/enums.py`, `domain/models.py`), the player
validator paths (`orchestrator/turn.py`), player dialogue/possession commits
(`orchestrator/tick_engine.py`), `_speak_params`/`_player_speak_params` and T23 write template
(`graph/writer.py`, `graph/cypher/write/T23_player_speak.cypher`), session `player_turns`
(`api/session.py`), private-visibility retrieval/admission (`graph/cypher/read/ego_vis_*.cypher`,
`C12_visibility_null.cypher`, `orchestrator/context_builder.py`), `docs/engineering/API.md`, new D59
unit/integration tests, the identical manifest pair/eligibility and re-stamped mock summaries.
Deterministic review: `ruff check` / `ruff format --check` clean (269 files), strict `mypy` clean (96
source files), unit/contract/e2e `1334 passed` (`env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY`), `make
audit` (`tools/audit_repo.py` run from the worktree) `0 fail, 1 warn, 9 info` (DOCX checkout-mtime
WARN only, TD-010; both bench rows `stamped aab43129...; only docs/artefacts changed since` ->
benchmark-neutral, no re-stamp or waiver), `git diff --check` clean. `vulture`/`deptry`/`pip-audit`
are not installed in `.venv` and the sandbox blocks pypi, so they were not run; `rg` plus AST
unused-import/local/new-symbol inspection found no dead imports, unused new helpers or unused test
locals introduced by D59. **No deletion or refactor was applied**: the cleaner attempted the
required blocking approval-queue request (`cleanup-D59` C-1) before any source/test edit, but the
sandbox denied the write to `.runtime/approvals/cleanup-D59.jsonl` (`EPERM`, same constraint as
cleanup-D37/D47/D53..D58), so the decisions for TD-124..TD-134 stay unrecorded; the approval queue
is empty and the cleanup delta is register/evidence-only. New in this review: TD-124 (unused
`PlayerReceiptStatus` `"duplicate"` literal + API status-list mismatch), TD-125 (`_player_binding`
duplicates `binding._validate_ids` client-id rules), TD-126 (talk/action admission duplication),
TD-127 (duplicate `ValidationError` mapping and private-`SPEAK_TO` guard at submission + boundary),
TD-128 (redundant `_tick_in_flight`/`_in_flight_tick` reset in `run_tick` except before finally),
TD-129 (`_player_location` duplicates `validators._active_edge`/`_location_of` with different
malformed-props handling), TD-130 (unused `replay` parameter on `_run_player_action_turn`), TD-131
(`"dialogue dialogue"` docstring typo), TD-132 (pending player input not crash-durable, audit A10
#1; extends TD-120), TD-133 (two-phase submission/boundary receipt shape, audit A10 #3), TD-134
(minimal `:Entity:Player` node metadata, audit A10 #2), all `candidate`. TD-060 was extended to the
fifth `_player_gatekeeper` helper. D59-shifted line references were refreshed for TD-005, TD-011,
TD-030, TD-033, TD-035, TD-040, TD-045, TD-046, TD-047, TD-048, TD-051, TD-052, TD-054, TD-056,
TD-057, TD-059, TD-060, TD-061, TD-062, TD-063, TD-072, TD-074, TD-077, TD-079, TD-081, TD-083,
TD-090, TD-092, TD-093, TD-094, TD-095, TD-103, TD-106, TD-107, TD-110, TD-112, TD-117, TD-120,
TD-121 and TD-122. `TASKS.md`/`BACKLOG.md`/`README.md`/`API.md`/`AUDIT_REPORT.md` were not edited by
the cleaner.

---

Last review: **cleanup of merged D60** on `chore/d60` (post-merge PASS, Round 127), branch based on
the D60 merge `71ed5ed` (feature audited at `c2e1845`, implementation `509417e` + mock re-stamp
`83abb8b`, Round 127 PASS) and its merge record `0e3519e` (current `main`; `contains main=yes`;
`git merge main` -> `Already up to date.`). The merged D60 diff adds the adapter-owned geometry seam:
`AdapterCapabilities.supports_coordinates: bool = False` (`simulation/adapter.py`),
`simulation/coordinates.py` (`CoordinateReferenceAdapter`, `DEMO_COORDINATES`) exported from
`simulation/__init__.py`, the conformance `coordinates` check (`testing/conformance.py`), D60
unit/integration tests, `docs/engineering/API.md` coordinate contract, the identical manifest
pair/eligibility (`ab-d60-manifests`) and mock-re-stamped summaries moving only `commit`/`wall_s`.
Deterministic review: `ruff check` / `ruff format --check` clean (272 files), strict `mypy` clean
(97 source files), unit/contract/e2e `1348 passed` (`env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY`),
`make audit` (`tools/audit_repo.py` run from the worktree) `0 fail, 1 warn, 9 info` (DOCX
checkout-mtime WARN only, TD-010; both bench rows `stamped 509417e7...; only docs/artefacts changed
since` -> benchmark-neutral, no re-stamp or waiver), `git diff --check` clean. `vulture`/`deptry`/
`pip-audit` are not installed in `.venv` and the sandbox blocks pypi, so they were not run; `rg`
plus AST unused-import/local/symbol inspection of the D60 source and tests found no dead imports,
no unused new production helpers, and one unused private integration-test helper `_scalar`
(TD-135). **No deletion or refactor was applied**: the cleaner attempted the blocking
approval-queue request (`cleanup-D60` C-1) before any source/test edit, but the sandbox denied the
write to `.runtime/approvals/cleanup-D60.jsonl` (`EPERM`, same constraint as cleanup-D37/D47/
D53..D59), so the decisions for TD-135..TD-138 stay unrecorded; the approval queue is empty and the
cleanup delta is register/evidence-only. New in this review: TD-135 (unused `_scalar` test helper),
TD-136 (duplicated `_coerce_point` validation in conformance and reference adapter), TD-137
(duplicated `_apply_commands` plus `ScriptedAdapter` `MOVE` `l:`-prefix mismatch noted in D60 A10),
TD-138 (conformance checker does not verify the documented unknown-point `None` contract), all
`candidate`. D60-shifted line references were refreshed for TD-088 only (other D60 edits are
additive new files/end-of-module lines); TD-008, TD-010, TD-014, TD-015, TD-016, TD-022, TD-030,
TD-031, TD-032, TD-033, TD-034, TD-036, TD-037, TD-038, TD-040, TD-041, TD-042, TD-043, TD-044,
TD-045, TD-046, TD-047, TD-048, TD-049, TD-050, TD-051, TD-052, TD-053, TD-054, TD-056, TD-057,
TD-058, TD-059, TD-060, TD-061, TD-062, TD-063, TD-064, TD-065, TD-066, TD-067, TD-068, TD-069,
TD-070, TD-071, TD-072, TD-073, TD-074, TD-075, TD-076, TD-077, TD-078, TD-079, TD-080, TD-081,
TD-082, TD-083, TD-084, TD-085, TD-086, TD-087, TD-089, TD-090, TD-091, TD-092, TD-093, TD-094,
TD-095, TD-096, TD-097, TD-098, TD-099, TD-100, TD-101, TD-102, TD-103, TD-104, TD-105, TD-106,
TD-107, TD-108, TD-109, TD-110, TD-111, TD-112, TD-113, TD-114, TD-115, TD-116, TD-117, TD-118,
TD-119, TD-120, TD-121, TD-122, TD-123, TD-124, TD-125, TD-126, TD-127, TD-128, TD-129, TD-130,
TD-131, TD-132, TD-133 and TD-134 remain unchanged. `TASKS.md`/`BACKLOG.md`/`README.md`/`API.md`/
`AUDIT_REPORT.md` were not edited by the cleaner.

---

Last review: **cleanup of merged D61** on `chore/d61` (post-merge cleanup after the Round-129 feature
PASS at `d82f7a2`, implementation `32706d3` + mock re-stamp `7464883`, branch tip `a0cddf3`, merge
`5f369ca`), branch based on the D61 merge `5f369ca` and its merge record `0a2d276` (current `main`;
`contains main=yes`; `git merge main` -> `Already up to date.`). The merged D61 diff
(`5f369ca^1..5f369ca`) is the tech-debt wave + cleanup-inside-the-gate policy: `CleanupAllowance:`
parsing/enforcement in `automation/workflow/check-role-scope.sh` (+ the four pass/fail cases in
`automation/tests/test-workflow.sh`), the 7 dead-code deletions + 8 dead-test cleanups + 4 architect
decisions (TD-034/043/014/015) each with a revert test in `tests/unit/test_d61_tech_debt.py`,
TD-010b content-hash DOCX freshness in `tools/audit_repo.py` (+ the `docs/thesis/DOCX_NOTES.md`
digest + `tests/unit/test_audit_repo.py`), the repo-wide inline-Cypher AST allow-list in
`tests/unit/test_d37_graph_units.py`, the activation-evidence sentence in `WORKFLOW.md`, and the
identical manifest pair + mock re-stamp moving only `commit`/`wall_s`.

Deterministic review in this chore worktree: `ruff check .` -> `All checks passed!`; `ruff format
--check .` -> `274 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d61-mypy .venv/bin/mypy
--strict src/socius_engine` -> `Success: no issues found in 97 source files`; `env -u LLM_API_KEY -u
LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts=""
-p no:cacheprovider` -> `1378 passed`; `make audit` -> `audit: 0 fail, 0 warn, 9 info` (both bench
rows `stamped 32706d3...; only docs/artefacts changed since`). `vulture`/`deptry`/`pip-audit` are not
installed in `.venv` and the sandbox blocks pypi, so they were not run; `rg` plus AST inspection of
the D61 diff found no dead imports, no unused new production helpers (the two added `src/` lines are
the `# type: ignore[return]` comment on `_base_actions` and the semantically equivalent `ctx =
fresh`), and no leftover live references to the deleted `neighbours_s2` / `world_fixture_payload` /
`_authorised` / `_seed` / `_event_cursor` outside historical records, `SRC_SURVEY.md` and the D61
revert tests. **No source, test, benchmark, harness, generated artefact, scenario fixture,
thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `API.md` or audit file changed**: the
cleanup delta is register/evidence-only (this file + `CLEANUP_ANSWERS.md`), so the bench stamp stays
valid and no re-stamp or waiver is needed.

Register work done in this review (all pre-approved by the architect's D61-D2, the D61 merge record
and the `AUDIT_ANSWERS.md` A2 table; no new approval-queue question was needed because nothing was
deleted or refactored):

- flipped to `done` (D61 implementation `32706d3`, each with its revert test in
  `tests/unit/test_d61_tech_debt.py`): TD-014, TD-015, TD-031, TD-033, TD-034, TD-037, TD-038,
  TD-041, TD-042, TD-043, TD-044 (D61-T4 allow-list; the stale `conflict_suite.py:109` ref was
  corrected and the `seed.py` range refreshed to `:184-461`), TD-047, TD-050, TD-051, TD-053,
  TD-070, TD-085, TD-098, TD-104, TD-135;
- TD-010 status cell made conforming and flipped to `done` (link half resolved earlier, DOCX half by
  D61-T3/TD-010b);
- TD-008 kept `candidate` and marked **deferred to D69** (dependency work, not cleanup work);
- TD-040, TD-052, TD-054 reclassified `rejected` — documented two-layer hardening (intentional
  duplication; a shared helper would cross the module boundary), per D61-D2/A2;
- TD-009 and TD-035 were already `done` (merged D70 / D54) — noted, no flip needed.

New in this review (all `candidate`, not changed): TD-139 `# type: ignore[return]` on
`gatekeeper._base_actions` left by the TD-033 deletion (audit A10 #1); TD-140 `cleanup_paths_only`
header split and per-file `git diff` recompute in `check-role-scope.sh` (A10 #2); TD-141 admin DDL
excluded from the repo-wide inline-Cypher scan (A10 #3); TD-142 TD-010b digests the DOCX sources,
not the DOCX bytes (A10 #4). D61's deletions shifted line references in eight source files;
those refs were refreshed with a `D61-shifted` note for TD-030, TD-036, TD-046, TD-048, TD-054,
TD-056, TD-057, TD-060, TD-061, TD-063, TD-074, TD-076, TD-077, TD-095 and TD-137, plus the
reclassified TD-040; historical refs in the already-`done` rows TD-017/TD-055 were left as
recorded. Existing candidates were not otherwise changed; cleanup-D61 provides no new approval for
any prior candidate. `TASKS.md`/`BACKLOG.md`/`README.md`/`API.md`/`AUDIT_REPORT.md` were not
edited by the cleaner.

---

Last review: **cleanup of merged D71** on `chore/d71` (post-merge cleanup after the Round-131 feature
PASS at `ffa7f1d`, implementation `b58261c` + probe/restamp/evidence `a19a819`, merge `ae24bef`),
branch based on the D71 merge `ae24bef` and its merge record `8f11d97` (current `main`;
`contains main=yes`; `git merge main` -> `Already up to date.`). The merged D71 diff
(`ae24bef^1..ae24bef`) is measurement truth + probe protocol v2: `id_leakage`, `answerhood` v2,
honest dialogue sample via harness-only `recent_events_targets.cypher` + `recent_events_with_targets`,
`society.fairness`, evaluation extras, `--system2-every`/S2 counters, matrix pooling, the recorded
2-seed baseline probe, and the identical manifest pair (`mock_restamp`).

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` ->
`Gate: D71`, `Lifecycle: cleanup`, `Branch: chore/d71`, worktree matches, `Contains main: yes`,
`Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` ->
`275 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d71-mypy .venv/bin/mypy --strict
src/socius_engine` -> `Success: no issues found in 97 source files`; `env -u LLM_API_KEY -u
LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts=""
-p no:cacheprovider` -> `1388 passed`; `make audit` -> `audit: 0 fail, 0 warn, 9 info` (both bench rows
`stamped b58261c...; only docs/artefacts changed since` before the cleanup commit).
`vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi, so they were
not run; `rg` plus AST diff inspection of every new D71 symbol was used instead. That inspection
found one genuinely dead private helper introduced by D71: `_social_threads`
(`benchmarks/harness/metrics.py:2075-2082`, pre-removal), a tuple wrapper around
`_social_thread_details` with zero callers (no test, doc, `src/`, `bench/` or benchmark caller; the
only production caller, `evaluation_from_reports`, calls `_social_thread_details` directly). The
approval queue is not writable in this worktree (`.runtime/approvals` -> `not-writable`), so no queue
request could be recorded; the deletion is within the cleaner's explicitly allowed
`unused private helpers` scope, introduces no behaviour change, and was made with an additive revert
test (`tests/unit/test_d71_measurement_truth.py::test_td_143_dead_social_threads_wrapper_is_gone`).
No ambiguous deletion or refactor was performed: all behavioural/instrument-consistency findings
were recorded as `candidate` only.

Register work done in this review:

- TD-143 **done** — removed the dead `_social_threads` wrapper; revert test added.
- TD-144/TD-145 **candidate** (new, not changed): dual `distinct_first_content_token_ratio` vocative
  rules (degeneracy ignores roster stems while evaluation uses them), and `society_from_reports`
  always building unavailable fairness before `metrics_from_reports` overwrites it with the roster
  block. Both are D71 instrument/refactor questions for a future code/instrument gate.
- D71-shifted line references refreshed for active candidate rows TD-065 (`_UsageMeter` and `_run`
  probe/finally refs), TD-066 (`_logical_arm_group`/`_arm_group`), TD-067 (`_merge_counts` vs
  `_merge_histogram` and uses), TD-068 (`assemble_matrix` docstring/call), TD-069
  (`scenario_movement`/`_transit_at_horizon`) and TD-097 (`ab_external.py` trust-graph block and
  `_trust_graph_block`); historical refs in already-`done` rows were left as recorded.
- Existing candidates were not otherwise changed; cleanup-D71 provides no new approval for any
  prior candidate. The D71 auditor's non-blocking observations (serial probe fallback, 2.6 M/arm
  budget stop, lexical-overlap proxy, mixed speech-only sample, bench no-roster fairness, narrow
  regex) are recorded in `AUDIT_ANSWERS.md` A10 / the D71 merge record, not cleanup edits.
  `TASKS.md`/`BACKLOG.md`/`README.md`/`API.md`/`AUDIT_REPORT.md`/`AUDIT_ANSWERS.md` were not edited
  by the cleaner.

---

Last review: **cleanup of merged D72** on `chore/d72` (post-merge cleanup after the Round-133 feature
PASS at `c31ade4`/`f262671`, merge `1b5bbf9`), branch based on the D72 merge `1b5bbf9` and its merge
record `a47452a`/`bb8d4b0` (current `main`; `contains main=yes`; `git merge main` -> `Already up to
date.`). The merged D72 diff (`620fe18..f262671`) is tooling + tests only: `tools/prompt_manifest.py`
(`MANIFEST_VERSION = 2`, `behaviour_sha256` over the activation/S2/think-clock knobs read from their
defining modules, an Event node + matching `recent_events` row + `KNOWS` edge in `_mock_context`),
`tests/unit/test_prompt_manifest.py` (new behaviour-hash and Event/KRAW tests; 34 passed in the file), the identical manifest pair
`benchmarks/results/external/ab-d72-manifests/{base,new,eligibility}.json` and
`docs/engineering/AUDIT_ANSWERS.md`; no `src/`, prompt-text, fixture or schema change.

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` ->
`Gate: D72`, `Lifecycle: cleanup`, `Branch: chore/d72`, worktree matches, `Contains main: yes`,
`Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` ->
`275 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d72-mypy .venv/bin/mypy --strict
src/socius_engine` -> `Success: no issues found in 97 source files`;
`tests/unit/test_prompt_manifest.py` -> `34 passed`; unit/contract/e2e -> 1406 passed in 6.95s; `make audit`
-> `audit: 0 fail, 0 warn, 9 info` (both bench rows `stamped b58261c...; benchmark-neutral cleanup since (tests/imports/deletions)`). `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks
pypi, so they were not run; `rg` plus AST/source inspection of every new D72 symbol was used
instead. Every new D72 symbol/helper is referenced (`_signature_default`, `_int_literal`,
`_ifexp_tests_speak`, `_gatekeeper_think_every`, `_behaviour_payload`, `_behaviour_hash`,
`_mock_agent_location`, `_mock_event_row`, `MOCK_EVENT_KEY`, `MOCK_EVENT_SUMMARY`,
`MOCK_EVENT_TARGET`; test helpers `_signature_with_default`, `_assert_only_behaviour_hash_moved`,
`_prepare_mock_turn`), and both `ast`/`inspect` imports are used. No dead imports, unused private
helpers, stale comments or dead tests were found, so the cleanup delta is register/evidence-only; no
approval question was needed because nothing was deleted or refactored. The D72 manifest artefacts
were re-verified read-only: `base.json` and `new.json` share sha256 `afc77448f7588fe64ce2569eff923d2a1893c04c863fe6f45a8cf55f38edd6d7`,
`eligibility.json` is `mock_restamp` with `activation_count: 2`, and a fresh
`tools/prompt_manifest.py manifest --s2 --ticks 1 --context-budget 1200 --fixture world/demo_v1.json`
run is byte-identical to `new.json`; no generated artefact was edited.

Register work done in this review:

- New `candidate` rows (not changed): TD-146 `_behaviour_payload` hashes the `cognitive_budget` knob
  twice (activation ctor default and `Settings.model_fields`; audit Round 133 non-blocking obs #3,
  within D72-D1 and deduping would change `behaviour_sha256`/manifest bytes); TD-147 the tool's
  module/helper docstrings omit the D72 `behaviour_sha256` behaviour knobs and Event/KRAW mock
  coverage, and `_signature_default` says "keyword-only" though it reads any named default (docs
  wording only; future tooling gate).
- D72-shifted line references refreshed for active candidate rows TD-064
  (`tools/prompt_manifest.py:65,599,742`; `tests/unit/test_prompt_manifest.py:150`) and TD-108
  (`tools/prompt_manifest.py:64,74`); historical refs in already-`done` rows were left as recorded.
- Existing candidates were not otherwise changed; cleanup-D72 provides no new approval for any prior
  candidate. The D72 auditor's non-blocking observations (sandbox approval `A-sbx-mxz8of0r-8f48`
  deny; `AUDIT_ANSWERS.md` A3 line-ref nit; duplicate settings `cognitive_budget` knob) are
  operational/architect/implementer items or TD-146, not cleanup edits.
  `TASKS.md`/`BACKLOG.md`/`README.md`/`API.md`/`AUDIT_REPORT.md`/`AUDIT_ANSWERS.md` were not edited
  by the cleaner.

---

Last review: **cleanup of merged D73** on `chore/d73` (post-merge cleanup after the Round-135 feature
PASS at `3da590e`/`8ce22af`, implementation `7cce90d`, merge `2ebebc0`, gate HEAD `a5a3c36`; `main`
was already contained and `git merge main` reported `Already up to date.`). The merged D73 diff
(`2161c00..2ebebc0`) is identity/naming hygiene: six context render sites with display names beside
keys, Polish name-based engine summaries (gatekeeper/writer/arrival), worldgen unique first names and
Polish location names with regenerated `scenarios/scale-20.json`, recorded 80-tick pair + manifest
pair, and updated/additive tests (41 files; no docs/engineering contract edits).

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` ->
`Gate: D73`, `Lifecycle: cleanup`, `Branch: chore/d73`, worktree matches, `Contains main: yes`,
`Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` ->
`276 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d73-mypy .venv/bin/mypy --strict
src/socius_engine` -> `Success: no issues found in 97 source files`; `pytest tests/unit
tests/contract tests/e2e` -> `1422 passed in 6.97s`; `make audit` -> `audit: 0 fail, 0 warn, 9 info`
(both bench rows `only docs/artefacts changed since` before the cleanup commit; tests-only change
keeps them benchmark-neutral). `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the
sandbox blocks pypi, so they were not run; `rg` plus AST/source inspection of every D73-added symbol
was used instead. No dead imports, unused D73 private helpers, stale D73-introduced comments or dead
tests were found. One missing test was added for existing D73 behaviour: the new agent-specific
`E_REF_UNKNOWN_AGENT` repair hint (`validators.py:619-626`) now has
`tests/unit/test_d73_identity_naming.py::test_unknown_agent_repair_hint_keeps_id_as_identifier`
(TD-157 done). The approval-queue write is unavailable in this worktree (`.runtime` is a symlink
outside the sandbox write allowlist; `test -w .runtime/approvals` -> not writable), so no ambiguous
deletion/refactor was made; all judgement calls are recorded as `candidate`.

Register work done in this review:

- TD-157 **done** — added the missing repair-hint test.
- New `candidate` rows (not changed): TD-148 (D73-A10 #1 improvisation stimulus still uses raw actor
  key), TD-149 (D73-A10 #2 planner task titles interpolate raw refs), TD-150 (D73-A10 #3 manual
  name pool / `do <name>` case declension polish), TD-151 (D73-A10 #4 `id_leakage` instrument does
  not scan engine event summaries), TD-152 (D73-A10 #5 model speech still leaks ids in the recorded
  treatment sample), TD-153 (unused `location_key` copied into merged Event rows), TD-154
  (unreachable `outcome_labels` default `"zakończone"`), TD-155 (redundant single-case
  `test_wait_fallback_uses_context_name` and its only `pytest` use), TD-156 (`test_arrival_pass_summary_uses_graph_names`
  unused `tmp_path` fixture parameter / name overstates the query-field assertion).
- D73-shifted line references refreshed for active candidate rows TD-030, TD-036, TD-045, TD-046,
  TD-048, TD-056, TD-057, TD-060, TD-061, TD-062, TD-063, TD-072, TD-074, TD-076, TD-077, TD-079,
  TD-086, TD-095, TD-096, TD-103, TD-106, TD-108, TD-139; historical refs in already-`done` rows
  were left as recorded.
- Existing candidates were not otherwise changed; cleanup-D73 provides no new approval for any
  prior candidate. `TASKS.md`/`BACKLOG.md`/`README.md`/`API.md`/`AUDIT_REPORT.md`/`AUDIT_ANSWERS.md`
  and all source/benchmark artefacts were not edited by the cleaner.

---

Last review: **cleanup of merged D74** on `chore/d74` (post-merge cleanup after the Round-138 feature
PASS at `e39e4f3`/`ed56d0c`, implementation `12e4358`, merge `6935980`; current `main` `ffc6569`,
`git merge main` reported `Already up to date.`). The merged D74 diff (`944036c..6935980`, 21 files)
adds the shared question predicate (`domain/questions.py` + `domain/__init__.py` re-exports), the
bounded `PYTANIA` section and Event-node/caller-row merge in `context_builder.py`, the pinned
`QUESTION_ANSWER_CLAUSE` in `turn.py`, the metrics delegation to the shared predicate, the mock
question row in `tools/prompt_manifest.py`, three D74 test files plus manifest/context pins, and the
recorded 80-tick pair/manifests/mock re-stamp evidence (no contract, thesis, world, scenario or
dependency edits).

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` ->
`Gate: D74`, `Lifecycle: cleanup`, `Branch: chore/d74`, worktree matches, `Contains main: yes`,
`Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` ->
`280 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d74-mypy .venv/bin/mypy --strict
src/socius_engine` -> `Success: no issues found in 98 source files`; `pytest tests/unit tests/contract
tests/e2e` -> `1530 passed`; `make audit` -> `audit: 0 fail, 0 warn, 9 info` (both bench rows still
`only docs/artefacts changed since` the D74 stamp). `vulture`/`deptry`/`pip-audit` are not installed
in `.venv` and the sandbox blocks pypi, so they were not run; `rg` plus AST/source inspection of
every D74-added symbol/helper was used instead. Every new production symbol/helper is referenced
(`QUESTION_PREDICATE_RULE`, `QUESTION_TOKENS`, `is_question`, `normalise_question_tokens`,
`question_marker`, `QUESTION_ANSWER_CLAUSE`, `QUESTION_WINDOW_TICKS`, `QUESTION_MAX_ITEMS`,
`QUESTION_MAX_TEXT_CHARS`, `_strip_agent_handle`, `_row_targets`, `_speech_row`, `_question_lines`,
`MOCK_QUESTION_KEY`, `MOCK_QUESTION_SUMMARY`, `MOCK_QUESTION_ASKER`, `MOCK_QUESTION_TARGET`,
`_mock_question_row`), metrics has no local token copy, and the new test helpers are used. No dead
imports, unused D74 private helpers, stale D74-introduced comments or dead tests were found. The
approval-queue write is unavailable in this worktree (`.runtime/approvals` -> `not-writable`), so no
ambiguous deletion or refactor was made; all judgement calls are recorded as `candidate`.

Register work done in this review:

- TD-158 **done** — added three additive tests in `tests/unit/test_d74_question_followthrough.py`
  for existing D74-D2 behaviour: Event-node visibility/owner metadata surviving a caller-row
  summary override (`test_private_event_node_metadata_survives_caller_row_override`), the
  `_row_targets` `target`/`targets` fallbacks (`test_targets_sequence_and_single_target_alias_render`),
  and LOCATION-visibility eligibility (`test_location_visibility_is_eligible_for_pytania`); revert by
  deleting those tests.
- New `candidate` rows (not changed): TD-159 (D74-A9 #1 witness addressing approximation),
  TD-160 (D74-A9 #2 prompt-path persistence depends on missing graph target metadata), TD-161
  (D74-A9 #3 lexical proxy ceiling / questions denominator fell 43 %), TD-162 (D74-A9 #4 prompt
  clause breadth / `E_SCHEMA_TYPE` 37 -> 60 drift), TD-163 (duplicate `_strip_agent_handle` in
  `context_builder.py`/`synthesizer.py` with a bare-`a:` edge divergence), TD-164 (redundant
  `targets` field in `_question_lines` speech/candidate tuples).
- D74-shifted line references refreshed for active candidate rows TD-036, TD-064, TD-066, TD-067,
  TD-069, TD-071, TD-076, TD-079, TD-091, TD-097, TD-108, TD-144, TD-145, TD-146, TD-147, TD-151,
  TD-152, TD-153; historical refs in already-`done` rows were left as recorded.
- Existing candidates were not otherwise changed; cleanup-D74 provides no new approval for any
  prior candidate. `TASKS.md`/`BACKLOG.md`/`README.md`/`API.md`/`AUDIT_REPORT.md`/`AUDIT_ANSWERS.md`
  and all source/benchmark artefacts were not edited by the cleaner.

---

Last review: **cleanup of merged D75** on `chore/d75` (post-merge cleanup after the Round-140 feature
PASS at `42a84f0`/`b085fea`, implementation `7557b40`, merge `b538825`; current `main` `80760e9`,
`git merge main` reported `Already up to date.`). The merged D75 diff (`1879c81..b538825`, 17 files)
adds the per-tick active-agent cap default 8 in `Settings.cognitive_budget` and
`ActivationScheduler` (with validation), `ab_external.py` `--cognitive-budget`/matrix/summary
`activation_scheduler` wiring, updated `API.md` and D56/D75 tests, plus the recorded 80-tick pair,
manifest eligibility and mock re-stamp evidence (no contract, thesis, world, scenario or dependency
edits).

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` ->
`Gate: D75`, `Lifecycle: cleanup`, `Branch: chore/d75`, worktree matches, `Contains main: yes`,
`Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` ->
`282 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d75-mypy .venv/bin/mypy --strict
src/socius_engine` -> `Success: no issues found in 98 source files`; `pytest tests/unit tests/contract
tests/e2e` -> `1570 passed in 6.35s`; `make audit` -> `audit: 0 fail, 0 warn, 9 info` (both bench
rows `stamped 7557b40...; only docs/artefacts changed since`). `vulture`/`deptry`/`pip-audit` are not
installed in `.venv` and the sandbox blocks pypi, so they were not run; `rg` plus source inspection
of every D75-added symbol was used instead. Every new D75 symbol/helper is referenced
(`_resolved_cognitive_budget`, `_summary_result`'s `cognitive_budget` parameter and
`activation_scheduler` block, the matrix/CLI `cognitive_budget` paths, and all new test helpers); no
dead imports, unused D75 private helpers, stale D75-introduced comments or dead tests were found. The
approval-queue write is unavailable in this worktree (`test -w .runtime/approvals` -> not writable),
so no ambiguous deletion or refactor was made; all judgement calls are recorded as `candidate` or
`rejected`.

Register work done in this review:

- TD-165 **done** — added `tests/unit/test_d75_ab_pacing.py::test_resolved_cognitive_budget_ignores_non_int_request_and_falls_back`
  (parametrized `True`, `False`, `8.0`, `"8"`, `None`) for the previously untested D75 bool/non-int
  request fallback branch; revert by deleting that test.
- New `candidate` rows (not changed): TD-166 (stale `COGNITIVE_BUDGET=160` in `.env.example`,
  `docs/guides/RUN_GUIDE.md` and architecture part 4 vs D75 default 8; update-example vs rename-knob
  with manifest migration), TD-167 (matrix arm records resolve budget without runtime `Settings`),
  TD-168 (per-tick active histogram summary-only vs shared `society.activation_routine`), TD-169
  (`_summary_result` docstring omits D75 additive fields), TD-170 (single cap value 8 not swept;
  disclosed negatives). TD-171 **rejected** — sub-cap post-wake ticks are expected cooldown/transit/
  asleep pacing, not a defect.
- D75-shifted line references refreshed for active candidate rows TD-049, TD-065, TD-066, TD-068,
  TD-095, TD-097, TD-105, TD-117, TD-119, TD-122, TD-123, TD-124, TD-133, TD-138; historical refs in
  already-`done` rows were left as recorded.
- Existing candidates were not otherwise changed; cleanup-D75 provides no new approval for any
  prior candidate. `TASKS.md`/`BACKLOG.md`/`README.md`/`API.md`/`AUDIT_REPORT.md`/`AUDIT_ANSWERS.md`
  and all source/benchmark artefacts were not edited by the cleaner.

---

Last review: **cleanup of merged D76** on `chore/d76` (post-merge cleanup after the Round-142 feature
PASS at `82b2287`/`cdb07cb`, implementation `6daf7cc`, merge `32ec76b`; current `main` `06d6fbd`,
`git merge main` reported `Already up to date.`). The merged D76 diff (`8fe8eae..32ec76b`, 16 files)
adds the S2 payload/scope/evidence contract block to the S2 context (`_s2_contract_lines`,
`S2_CONTRACT_KEY_CAP`, `_S2_KEY_GROUPS`, S2-only event `key=` lines), the scope/evidence clauses in
`S2_SYSTEM_PROMPT` and `_S2_CONTRACT_HINT_TEMPLATE`, additive `s2.committed_by_kind` /
`committed_count` / `rejected_count` summary diagnostics, D76/D57 tests, and the recorded 80-tick
pair, manifest pair and mock re-stamp evidence (no contract, thesis, world, scenario, dependency or
`docs/engineering` contract edits).

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` ->
`Gate: D76`, `Lifecycle: cleanup`, `Branch: chore/d76`, worktree matches, `Contains main: yes`,
`Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` ->
`284 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d76-mypy .venv/bin/mypy --strict
src/socius_engine` -> `Success: no issues found in 98 source files`; `pytest tests/unit tests/contract
tests/e2e` -> `1587 passed` (with `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY`, see below); `make audit`
-> `audit: 0 fail, 0 warn, 9 info` (both bench rows `stamped 6daf7cc...; only docs/artefacts changed
since`). `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi,
so they were not run; `rg` plus AST/source inspection of every D76-added symbol/helper was used
instead. Every new production symbol/helper is referenced (`S2_CONTRACT_KEY_CAP`, `_S2_KEY_GROUPS`,
`_s2_contract_lines`, `_event_lines(include_key=...)`, `s2_mode`, `committed_by_kind`,
`committed_count`, `rejected_count`, `s2_rejected`) and every new test helper is used; no dead D76
imports, unused D76 private helpers, stale D76-introduced comments or dead D76 tests were found.
The approval-queue write is unavailable in this worktree (`test -w .runtime/approvals` ->
not writable), so no ambiguous deletion or refactor was made; all judgement calls are recorded as
`candidate` or `rejected`.

Register work done in this review:

- TD-178 **done** — added `tests/unit/test_d76_ab_s2_diagnostics.py::test_summary_s2_unknown_kind_fallback_for_missing_or_empty_kind_entries`
  (missing/empty kind -> `UNKNOWN` with sorted keys) for the previously untested D76
  `committed_by_kind` fallback branch; revert by deleting that test.
- New `candidate` rows (not changed): TD-172 (D76-A9 #1 `a:` handle vs exact-key validation
  asymmetry), TD-173 (D76-A9 #2 free-form `payload` not schema-enforced), TD-174 (D76-A9 #3 S2
  summary id leakage 9/14, disclosed negative), TD-176 (S2 contract prose duplicated across context
  block, system prompt and non-schema hint; concrete `a:kael` assignee example and `agent_id`
  optionality divergence), TD-177 (`_S2_KEY_GROUPS` duplicates `_LABEL_RANK` label order).
  TD-175 **rejected** — the reused D75 baseline artefact predates the additive counters and is
  intentionally untouched by policy (A5 derives the count).
- D76-shifted line references refreshed for active candidate rows TD-036, TD-064, TD-065, TD-066,
  TD-068, TD-097, TD-108, TD-153, TD-159, TD-160, TD-163, TD-164, TD-167, TD-168, TD-169; historical
  refs in already-`done` rows were left as recorded.
- Existing candidates were not otherwise changed; cleanup-D76 provides no new approval for any
  prior candidate. `TASKS.md`/`BACKLOG.md`/`README.md`/`API.md`/`AUDIT_REPORT.md`/`AUDIT_ANSWERS.md`
  and all source/benchmark artefacts were not edited by the cleaner.

---

Last review: **cleanup of merged D77** on `chore/d77` (post-merge cleanup after the Round-146
feature PASS at `7a829c6`/`6a067df`, merge `9355b9e`; current `main` `96262d1`, `git merge main`
reported `Already up to date.`). The merged D77 diff (`b44019f..9355b9e`, 7 files) is
measurement-only: it adds the committed 40-tick protocol-v2 post arms and matrix evidence under
`benchmarks/results/external/d77-scale-probe/**`, the artefact-shape test module
`tests/unit/test_d77_probe_artifacts.py`, and the D77 `AUDIT_ANSWERS.md`/`AUDIT_REPORT.md` records.
No `src/`, harness, world, scenario, thesis, contract, dependency, `README.md`, `TASKS.md`,
`BACKLOG.md` or `AUDIT_ANSWERS.md` change was made by the cleaner.

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` ->
`Gate: D77`, `Lifecycle: cleanup`, `Branch: chore/d77`, worktree matches, `Contains main: yes`,
`Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` ->
`285 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d77-mypy .venv/bin/mypy --strict
src/socius_engine` -> `Success: no issues found in 98 source files`; `pytest tests/unit tests/contract
tests/e2e` -> `1591 passed` (with `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY`); `make audit` ->
`audit: 0 fail, 0 warn, 9 info` (both bench rows still `stamped 6daf7cc...; benchmark-neutral
cleanup since (tests/imports/deletions)`). `vulture`/`deptry`/`pip-audit` are not installed in
`.venv` and the sandbox blocks pypi, so they were not run; `rg` plus source inspection of the D77
test module and A8 observations was used instead. Every helper/constant in
`tests/unit/test_d77_probe_artifacts.py` (`_load`, `_sha256`, `D71_SHA256`) is used, no dead D77
imports, private helpers, stale comments or dead D77 tests were found, and the D77 diff adds no
production symbol. The approval-queue write is unavailable in this worktree (`test -w
.runtime/approvals` -> not writable), but no ambiguous deletion/refactor was identified, so no
question was needed; all judgement calls are recorded as `candidate` or mapped to existing rows.

Register work done in this review:

- New `candidate` rows (not changed): TD-179 (D77-A8 #1 prompt-capture gap for rendered-name
  firing; `capture_prompts=false` on protocol-v2 arms), TD-180 (D77-A8 #2 arm-total-only token
  usage; per-tick accumulator would make prefix-matched totals exact), TD-181 (D77-A8 #3
  `s2.committed[].tick` is `produced_at_tick`, so the S2 commit horizon needs to be explicit in
  future instruments). All three are harness/instrument changes that belong to a future
  measurement/code gate.
- D77-A8 #4 (historical D71 baseline lacks additive counters) is already covered by policy
  TD-175 (`rejected`, historical artefact untouched) and the stale `COGNITIVE_BUDGET=160`
  examples remain TD-166 (`candidate`, no D77 fix).
- No D77-shifted source/harness line references needed refreshing (D77 changed no `src/` or
  harness file). Existing candidates were not otherwise changed; cleanup-D77 provides no new
  approval for any prior candidate.

---

Last review: **cleanup of merged D62** on `chore/d62` (post-merge cleanup after the Round-148
feature PASS at `4b9e61a`/`3e2c6ee`, implementation `66cf7ae`, mock re-stamp `cc1b5a6`, merge
`d3d2440`; current `main` `e040295`, `git merge main` reported `Already up to date.`). The merged
D62 diff (`d3d2440^1..d3d2440`, 23 files) adds tick plumbing truth (`TickReport.stage_ms`,
`.conflicts`, `.commit_tx_id`), structured `(guard,node,expected,actual[,holder])` conflict
diagnostics with `G7_read_lease`, live `E_CONTEXT_STALE`, T7 ownership consistency, removal of the
duplicate flat `utterance` fallback, two new D62 test modules, re-stamped mock summaries and the
D62/D62-manifest evidence. No contract, thesis, world, scenario, dependency, `README.md`,
`TASKS.md`, `BACKLOG.md` or `AUDIT_ANSWERS.md` change was made by the cleaner.

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` ->
`Gate: D62`, `Lifecycle: cleanup`, `Branch: chore/d62`, worktree matches, `Contains main: yes`;
`.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` -> `287 files
already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d62-mypy .venv/bin/mypy --strict src/socius_engine`
-> `Success: no issues found in 98 source files`; `pytest tests/unit tests/contract tests/e2e` ->
`1612 passed` (with `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY`, see below); `make audit` ->
`audit: 0 fail, 0 warn, 9 info` (both bench rows `stamped 66cf7ae...; only docs/artefacts changed
since`). `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi,
so they were not run; `rg` plus AST/source inspection of every D62-added symbol/helper was used
instead. Every new D62 production helper is referenced (`_mark_stage`, `_note_conflict`,
`TurnRejected.describe`, `conflict_counts`) and every new D62 test helper/import is used; no dead
D62 imports, unused D62 private helpers, stale D62 comments requiring a source edit or dead D62
tests were found. The approval-queue write is unavailable in this worktree (`test -w
.runtime/approvals` -> not writable; write attempt -> `PermissionError [Errno 1] Operation not
permitted`), so no blocking queue request could be recorded. The one deletion clarification
(C-1/TD-182) was put to the architect and no answer was recorded, so the default (`defer`) applies:
TD-182 stays `candidate` and no test/source edit was made; all judgement calls are recorded as
`candidate` or mapped to existing rows.

Register work done in this review:

- Refreshed D62-shifted line references for active candidate rows TD-048, TD-059, TD-060, TD-061,
  TD-062, TD-072, TD-075, TD-076, TD-079, TD-089 (also stale since D59), TD-093, TD-094, TD-095,
  TD-103, TD-106, TD-127, TD-129, TD-130, TD-131, TD-133, TD-148, TD-152, TD-159, TD-163, TD-172,
  TD-173, TD-176. Historical refs in already-`done` rows were left as recorded.
- New `candidate` rows (not changed): TD-182 (dead `repo` local/tautological assert in
  `tests/unit/test_d62_tick_truth.py`; same class as TD-041/TD-050; C-1 deferred), TD-183
  (unreachable `PreparedTurn.expected_graph_version is None` fallback in
  `src/socius_engine/orchestrator/turn.py:1583-1587`), TD-184 (one-line live `_conflict_detail`
  pass-through wrapper in `turn.py:491-498`), TD-185..TD-189 (D62-A10 #1–#5: `commit_tx_id`
  semantics, `conflicts` taxonomy without precheck refusals, `expected`/`actual` type bound,
  `G7_read_lease` extra in-tx read on lease failure, `stage_ms` stage boundaries). All except TD-182
  are source/design changes that belong to a future code/diagnostics/telemetry gate.
- D62-A10 #6 (the contract wording "the two new excluded fields change no digest" is literally
  inaccurate because the exclude-set change moved the canonical digest once) is historical and
  architect-owned (pin updated with rationale in `tests/unit/test_d54_recorded_ingress.py:379-382`);
  mapped to no new row.
- Existing candidates were not otherwise changed; cleanup-D62 provides no new approval for any
  prior candidate. `TASKS.md`/`BACKLOG.md`/`README.md`/`API.md`/`AUDIT_REPORT.md`/`AUDIT_ANSWERS.md`
  and all source/benchmark artefacts were not edited by the cleaner.

---

Last review: **cleanup of merged D63** on `chore/d63` (post-merge cleanup after the Round-151 feature
PASS at `563c422`/`dac0c3a`, implementation `33ddb0f`, mock re-stamp `f6726d1`, merge `370d191`;
current `main` `758b0dc` — `git merge main` reported `Already up to date.`). The merged D63 diff
(`370d191^1..370d191`, 52 files) is the behaviour-neutral contract/telemetry compression + module
split: `turn.py`/`tick_engine.py` split behind unchanged facades, the `TurnDiagnostics` sub-model
with digest exclusion by construction, `domain/prompts_pl.py` with byte-identical prompts, the
bare-ticket comment guard, strict mypy on `tests/conftest.py`/`tests/helpers.py`, the ratcheted
`C901` ceiling, and the identical-manifest `mock_restamp` summaries plus D63 evidence. No contract,
thesis, world, scenario, dependency, `README.md`, `TASKS.md`, `BACKLOG.md` or `AUDIT_ANSWERS.md`
change was made by the cleaner.

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` ->
`Gate: D63`, `Lifecycle: cleanup`, `Branch: chore/d63`, worktree matches, `Contains main: yes`,
`Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` ->
`307 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d63-mypy .venv/bin/mypy --strict
src/socius_engine` -> `Success: no issues found in 115 source files`; `pytest tests/unit tests/contract
tests/e2e` -> `1641 passed` (with `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY`, see below);
`make audit` -> `audit: 0 fail, 0 warn, 9 info` (both bench rows `stamped 33ddb0f...; only
docs/artefacts changed since`). `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the
sandbox blocks pypi, so they were not run; `rg` plus AST/source inspection of every D63-added
symbol/helper was used instead. Every D63-added production helper is referenced except the items
recorded as TD-190 (two split-introduced unused imports hidden behind `noqa: F401`, the unreferenced
`prompts_pl.DEFAULT_MOVE_ORIGIN`, and the two unread `synthesizer` compatibility aliases); every new
test helper/constant in `tests/helpers.py`, `tests/unit/test_d63_contract_split.py` and
`tests/unit/test_d63_static_gates.py` is used. The approval-queue write is unavailable in this
worktree (`node automation/workflow/approvals.mjs request --role cleaner ...` -> `EPERM` opening
`.runtime/approvals/D63.jsonl`), so no source deletion or refactor was made; all judgement calls are
recorded as `candidate`.

Register work done in this review:

- Refreshed D63-shifted line references for active candidate rows TD-030, TD-036, TD-045, TD-046,
  TD-048, TD-056, TD-057, TD-059, TD-060, TD-061, TD-062, TD-063, TD-064, TD-072, TD-074, TD-076,
  TD-077, TD-079, TD-086, TD-089, TD-091, TD-093, TD-094, TD-095, TD-097, TD-100, TD-102, TD-103,
  TD-106, TD-107, TD-108, TD-124, TD-127, TD-129, TD-130, TD-131, TD-133, TD-134, TD-139, TD-148,
  TD-149, TD-152, TD-153, TD-154, TD-155, TD-159, TD-160, TD-161, TD-162, TD-163, TD-164, TD-172,
  TD-173, TD-176, TD-177, TD-183, TD-184, TD-185, TD-186, TD-187, TD-188, TD-189, including moved
  targets in the new `tick_*`, `turn_*` and `domain/prompts_pl.py` modules. Historical refs in
  already-`done` rows were left as recorded; TD-156 kept its unchanged `343-351` range.
- New `candidate` rows (not changed): TD-190 (dead D63-split imports/constants/aliases), TD-191
  (D63-A10 #1 `run_tick` complexity ceiling 75), TD-192 (D63-A10 #2 remaining inline prompt line
  formats/ASCII labels in `context_builder.py`), TD-193 (D63-A10 #4 `tools/` scripts outside strict
  mypy), TD-194 (D63-A10 #5 + audit non-blocking #3 `AgentTurnReport` kwargs compatibility and
  nested schema view), TD-195 (audit non-blocking #1 `_default_ambient_beats` default fixture
  argument semantics), TD-196 (audit non-blocking #2 `render_s2_contract_hint` direct-call
  validation gap), TD-197 (`_TRANSPORT_CAUSE_CHARS` compatibility alias not read by
  `turn_repair.transport_cause_text`). All are source/tooling/design changes for a future code gate.
- D63-A10 #3 (the static Cypher literal `MA_DŁUG` in `graph/seed.py`) is already covered by TD-044
  (inline-Cypher allow-list and documented exceptions); mapped to no new row.
- Existing candidates were not otherwise changed; cleanup-D63 provides no new approval for any
  prior candidate. `TASKS.md`/`BACKLOG.md`/`README.md`/`API.md`/`AUDIT_REPORT.md`/`AUDIT_ANSWERS.md`
  and all source/benchmark artefacts were not edited by the cleaner.

---

Last review: **cleanup of merged D64** on `chore/d64` (post-merge cleanup after the Round-154 feature
PASS at `86c3ae1`/`72886b0`, merge `4d82709`; current `main` `688a7ad` — `git merge main` reported
`Already up to date.`). The merged D64 diff (`4d82709^1..4d82709`, 28 files) is the behaviour-neutral
testing-depth gate: six D64 unit test modules + two integration modules, `tests/coverage_ratchet.py`
with `tests/coverage_baseline.json`, 14 client cassettes + one golden-trace fixture under
`tests/fixtures/d64/`, an additive `coverage-ratchet` Makefile target, and the D64 evidence in
`AUDIT_ANSWERS.md`/`AUDIT_REPORT.md`. No `src/`, benchmark, dependency, world, thesis/DOCX or
contract (`TASKS.md`/`BACKLOG.md`/`README.md`) change was made by the cleaner.

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` ->
`Gate: D64`, `Lifecycle: cleanup`, `Branch: chore/d64`, worktree matches, `Contains main: yes`,
`Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` ->
`316 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d64-mypy .venv/bin/mypy --strict
src/socius_engine` -> `Success: no issues found in 115 source files`; `pytest tests/unit tests/contract
tests/e2e -q -o addopts=""` -> `1702 passed, 1 xfailed` (with `env -u LLM_API_KEY -u
LLM_SYSTEM2_API_KEY`, see below); `make coverage-ratchet` (same env) -> `PASS: all 5 modules at or
above recorded baseline`; `make audit` -> `audit: 0 fail, 0 warn, 9 info` (both bench rows
`stamped 33ddb0f...; benchmark-neutral cleanup since`). `vulture`/`deptry`/`pip-audit` are not
installed in `.venv` and the sandbox blocks pypi, so they were not run; `rg` plus AST/source
inspection of every D64-added symbol/helper was used instead.

D64-added symbol scan: every top-level function/class/constant in the eight D64 test modules and
`tests/coverage_ratchet.py` is referenced (the only single-reference top-level non-test name is the
autouse fixture `_close_stray_event_loop`, which pytest consumes); Hypothesis `@rule`/`@invariant`
methods are registered by decorator and not dead; every cassette JSON is referenced by
`test_d64_client_cassettes.py` and the golden fixture by `test_d64_golden_trace.py`. The only dead
D64 addition found is the unreferenced `SESSION = "d64"` test constant (TD-200). The two D64
findings routed by the Round-154 audit (D64-OBS-1, D64-OBS-2) are registered as TD-198/TD-199
(`candidate`, source/digest decisions). The approval-queue write is unavailable in this worktree
(`node automation/workflow/approvals.mjs request --role cleaner --blocking ...` -> `EPERM` opening
`.runtime/approvals/D64.jsonl`), so the default (`keep-defer`) applies: TD-200 stays `candidate`
and no test/source edit was made.

Register work done in this review:

- New `candidate` rows (not changed): TD-198 (D64-OBS-1 duplicate agent keys in
  `ActivationScheduler.activate`/`_default_plan`), TD-199 (D64-OBS-2 `TickReport.batch_ids` covered
  by the deterministic digest, serial/batched tick-10 divergence), TD-200 (dead `SESSION = "d64"`
  in `tests/unit/test_d64_gatekeeper_model.py:41` plus citing TD-198/TD-199 in the two strict xfail
  reasons). All are `candidate`; the latter two are test-only, the observations need src/digest
  decisions and a gate/re-stamp.
- Refreshed D64-shifted refs for active candidates: TD-193 `Makefile:46` -> `Makefile:60` (the
  additive `coverage-ratchet` target inserted lines above `typecheck`); TD-113's D58
  `AUDIT_ANSWERS.md:47` evidence now marks the line as historical (the file is rewritten per gate).
  No `src/` line numbers moved (D64 changed no source file), so other candidate refs are unchanged;
  historical refs in already-`done` rows were left as recorded.
- Existing candidates were not otherwise changed; cleanup-D64 provides no new approval for any
  prior candidate. `TASKS.md`/`BACKLOG.md`/`README.md`/`API.md`/`AUDIT_REPORT.md`/`AUDIT_ANSWERS.md`
  and all source/benchmark artefacts were not edited by the cleaner.

---

Last review: **cleanup of merged D68** on `chore/d68` (post-merge cleanup after the Round-156 feature
PASS at `72366f1`/`c483f29`, implementation `8fb9de7`, merge `52497df`; current `main` `31c1fe0` —
`git merge main` reported `Already up to date.`). The merged D68 diff (`52497df^1..52497df`, 8 files)
is the human-first local loop: `Makefile` `bootstrap`/`doctor`/`test-fast`/`test-full` plus complete
`.PHONY`, new `tools/doctor.py` (OK/MISSING prerequisite lines with fixes, exit non-zero only on
required misses, no secrets), new `check_makefile_phony` in `tools/audit_repo.py`, new
`tests/unit/test_d68_local_loop.py` plus `.PHONY` tests in `tests/unit/test_audit_repo.py`, the
`WORKFLOW.md` optional-for-contributors banner and the D68 evidence. No `src/`, prompt, schema,
migration, world, benchmark, dependency, thesis/DOCX or contract (`TASKS.md`/`BACKLOG.md`/`README.md`)
change was made by the cleaner.

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` ->
`Gate: D68`, `Lifecycle: cleanup`, `Branch: chore/d68`, worktree matches, `Contains main: yes`,
`Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` ->
`317 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d68-mypy .venv/bin/mypy --strict
src/socius_engine` -> `Success: no issues found in 115 source files`; `env -u LLM_API_KEY -u
LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts=""
-p no:cacheprovider` -> `1719 passed, 1 xfailed` (the xfail is pre-existing D64-OBS-1); `make audit` ->
`audit: 0 fail, 0 warn, 10 info` (both bench rows `stamped 33ddb0f...; benchmark-neutral cleanup
since (tests/imports/deletions)`). `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the
sandbox blocks pypi, so they were not run; `rg` plus AST/source inspection of every D68-added
symbol/helper was used instead. All D68-added production helpers are referenced (`tools/doctor.py`
constants/classes/functions via `run_checks`/`main` and `tests/unit/test_d68_local_loop.py`;
`makefile_targets`/`makefile_phony_targets`/`check_makefile_phony`/`_VARIABLE_ASSIGNMENT`/
`_TARGET_NAME` in `tools/audit_repo.py`), and every new test helper is used. No dead D68 imports,
unused D68 private helpers, stale D68-introduced comments or dead D68 tests were found, so no
deletion or refactor was made. The approval-queue write is unavailable in this worktree (`test -w
.runtime/approvals` -> not writable; write attempt -> `Operation not permitted`), and no ambiguous
deletion/refactor was identified; all judgement calls are recorded as `candidate`.

Register work done in this review:

- Added eight additive tests in `tests/unit/test_d68_local_loop.py` for previously untested existing
  D68 `tools/doctor.py` behaviour (env-file parsing edge cases; Neo4j URI/loopback helpers and
  optional branches including non-local probe skip and socket close; Docker endpoint resolution,
  presence checks and `check_docker`; `check_uv`/`check_venv`; `check_node`; `check_git` clean/dirty/
  detached/symbolic-ref/status-failure branches; `run_checks` assembly) — revert by deleting those
  tests; benchmark-neutral (tests only).
- New `candidate` rows (not changed): TD-201 (D68-A9 #1 `check-role-scope.sh` ignores
  `ImplementerWrite: README.md`), TD-202 (D68-A9 #2 optional-key `.env` drift invisible to
  `doctor`), TD-203 (D68-A9 #4 inherited `LLM_API_KEY`/`LLM_SYSTEM2_API_KEY` breaks
  `test_settings_defaults_to_no_key`). D68-A9 #3 (historical brief pointer `README.md:128-135`) is
  a brief/archive reference already resolved by anchor links, and #5 (Seatbelt loopback restriction)
  is environment-only, so neither is a repo cleanup candidate.
- Refreshed the D68-shifted ref in active candidate row TD-193 (`Makefile:60` -> `Makefile:102`) and
  added `tools/doctor.py` to its `tools/` typing-scope finding. Historical refs in already-`done`
  rows were left as recorded.
- Existing candidates were not otherwise changed; cleanup-D68 provides no new approval for any prior
  candidate. `TASKS.md`/`BACKLOG.md`/`README.md`/`API.md`/`AUDIT_REPORT.md`/`AUDIT_ANSWERS.md`,
  `tools/` and all source/benchmark artefacts were not edited by the cleaner.

---

Last review: **cleanup of merged D67** on `chore/d67` (post-merge cleanup after the Round-158 feature PASS at `2946e93`/`d6d2651`; current `main` `31cd07c`). The merged D67 diff (`bca9352..d6d2651`, 16 files) is docs/tooling only: onboarding/contributing/security docs, three cookbooks, refreshed `REPO_MAP.md`, `DECISIONS.md`, `tools/audit_repo.py` dead-ref + gate-status checks, new `tools/gate_status.py`, 13 additive `tests/unit/test_audit_repo.py` tests, and the D67 evidence; no `src/`, prompt, schema, migration, world, benchmark, dependency or DOCX change.

Register work done in this review:

- Per D67-D7/A6 split the live table: moved all 52 closed rows (44 `done`, 8 `rejected`) verbatim, in existing ID order, to `docs/engineering/archive/TECH_DEBT-HISTORY.md` and moved the historical cleanup-review log there verbatim; live `TECH_DEBT.md` keeps the 145 open `candidate` rows, the header/owner/status-values block, a pointer to the archive, the Rules, and this review.
- Refreshed D67-shifted refs in active candidate rows: TD-142 `tools/audit_repo.py:139-213` -> `:259-333` (and `sed` range `135,215p` -> `255,335p`); TD-193 now names `tools/gate_status.py` in the standalone test-loaded typing-surface finding. Historical refs in archived rows were left verbatim.
- New `candidate` rows (not changed): TD-204 stale root `README.md` milestone/status row (D67-A9 #1), TD-205 stale `docs/guides/RUN_GUIDE.md:5` X1 working-tree note (A9 #2), TD-206 plan-of-record paths in `ARCHITECTURE.md` (A9 #3), TD-207 pre-V migration names in design appendices (A9 #4), TD-208 `AUTONOMY_PLAN.md` `gate_loop.py` reference (A9 #5), TD-209 `_load_gate_status_module` sibling import path (A9 #10), TD-210 dead `tools/gate_status.py::derive_rows_from_root`, TD-211 D67 doc line-anchor drift (`tools/audit_repo.py` `:816`/`:555` -> `:809`/`:548`), TD-212 `SECURITY.md` maintainer-contact placeholder, TD-213 post-split `DEAD_REF_ALLOWLIST` cleanup, TD-214 `check_links` inline-code/fenced-block false positive (cleanup-D67 blocked-handoff triage). D67-A9 #6 (BACKLOG allowlisted provenance) and #9 (pre-submission gates have no merge commits) are provenance/history notes, not cleanup edits; #7/#8 are resolved by this split.
- No `src/`, prompt, schema, benchmark, generated artefact, dependency, `TASKS.md`, `BACKLOG.md`, `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md` change was made by the cleaner; the only executable-tree change is docs/register/archive. Cleanup-D67 provides no new approval for any prior candidate.

---

Last review: **cleanup of merged D78** on `chore/d78` (post-merge cleanup after the Round-161 feature
PASS at `27bd241`/`446d857`, merge `6175754`; current `main` `5431ffb`, `git merge main` reported
`Already up to date.`). The merged D78 diff (`446d857^..446d857`, 10 files) is offline
tools/docs/tests/automation only: `tools/audit_repo.py` `check_links` code-span/fenced-block stripping
plus `DEAD_REF_ALLOWLIST` prune/reword, `tools/gate_status.py` CLI wiring of
`derive_rows_from_root` and `is_closed` docstring, doc anchor/`SECURITY.md`/`RUN_GUIDE.md` updates,
`automation/workflow/gate-loop.sh` `report_is_current` allowlist, `automation/tests/test-workflow.sh`
+ `tests/unit/test_audit_repo.py` additive tests and the D78 evidence; no `src/`, prompt, schema,
world, benchmark, dependency, manifest, thesis or DOCX change.

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` ->
`Gate: D78`, `Lifecycle: cleanup`, `Branch: chore/d78`, worktree matches, `Contains main: yes`,
`Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` ->
`317 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d78-mypy .venv/bin/mypy --strict
src/socius_engine` -> `Success: no issues found in 115 source files`; `env -u LLM_API_KEY -u
LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts=""
-p no:cacheprovider` -> `1738 passed, 1 xfailed in 10.52s` (pre-existing strict D64-OBS-1/TD-198);
`make audit` -> `audit: 0 fail, 0 warn, 12 info` (dead-ref `1636 path-like tokens checked in 33 docs;
44 allowlisted/historical` at the audited HEAD `8415ef3`; the dead-ref count is text-sensitive and
re-measures as live docs change, e.g. `1631 path-like tokens checked in 33 docs; 41
allowlisted/historical` at `2007f89`, which adds the Round-162 report text; both bench rows
`benchmark-neutral cleanup since (tests/imports/deletions)`). `vulture`/`deptry`/`pip-audit` are not
installed in `.venv` and the sandbox blocks pypi, so they were not run; `rg` plus source inspection of every D78-added symbol was
used instead. All three new `tools/audit_repo.py` helpers (`_strip_fenced_code`, `_strip_inline_code`,
`_strip_markdown_code`) are referenced, `derive_rows_from_root` is wired into the CLI, and the new
tests' helpers are shared fixtures already in the module; no dead D78 imports, unused D78 private
helpers, stale D78-introduced comments or dead D78 tests were found. The approval-queue write is
unavailable in this worktree (`test -w .runtime/approvals` -> not writable; request ->
`Operation not permitted`), so no ambiguous deletion/refactor was made and all judgement calls are
recorded as `candidate` or mapped to existing rows.

Register work done in this review:

- Closed seven rows resolved by merged D78 (each marked `**done**` with commit/test evidence, then
  moved verbatim in ID order to `docs/engineering/archive/TECH_DEBT-HISTORY.md` closed rows per the
  live-register split): **TD-204** resolved at main `fd3cb14` (architect README housekeeping,
  verified by D78-T6), **TD-205** (`RUN_GUIDE.md:5` X1 note, D78-D4), **TD-210**
  (`derive_rows_from_root` wired into the CLI, D78-D2; test
  `tests/unit/test_audit_repo.py::test_derive_rows_from_root_reads_tasks_index`), **TD-211** (doc
  anchors refreshed to `:872`/`:611`, D78-D3), **TD-212** (`SECURITY.md:10` contact placeholder
  replaced by the private advisory mechanism, D78-D5), **TD-213** (`DEAD_REF_ALLOWLIST` prune/reword
  at `:179-204`, D78-D6), **TD-214** (`check_links` code-span/fenced-block fix at `:94-160`, D78-D1;
  three new `tests/unit/test_audit_repo.py` tests). The live table now keeps only open rows
  (150 `candidate` rows after TD-215) and the D67 review block was moved verbatim to the archive's
  cleanup review history.
- Refreshed D78-shifted refs in active candidate rows: **TD-142** `tools/audit_repo.py:259-333` ->
  `:322-395` (`sed` range `255,335p` -> `320,398p`), **TD-206** `tools/audit_repo.py:118-143` ->
  `:179-204`, **TD-209** `tools/audit_repo.py:683-700` -> `:746-759` (`sed` range `683,700p` ->
  `746,760p`). No other active candidate references a D78-shifted line (`RUN_GUIDE.md:72` in TD-166
  did not move; the other changed docs are only cited by the closed rows above).
- New `candidate` row (not changed): **TD-215** `docs/guides/RUN_GUIDE.md:197` stale X1
  "until the X1 changes are committed" sentence (Round 161 non-blocking observation #1). Docs-only
  wording fix left for a docs/housekeeping pass or explicit architect approval (approval queue not
  writable).
- No `src/`, test, tooling, benchmark, generated artefact, dependency, `TASKS.md`, `BACKLOG.md`,
  `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md` change was made by the cleaner. Cleanup-D78
  provides no new approval for any prior candidate.

---

Last review: **cleanup of merged D79** on `chore/d79` (post-merge cleanup after the Round-164
feature PASS at `7a4c02b`/`2759021`, merge `2759021`; current `main` at gate HEAD `8c14404`, `git
merge main` reported `Already up to date.`). The merged D79 diff (`2759021^1..2759021`, 17 files) is
the S2 social-update contract: per-kind semantics and evidence-key wording in
`src/socius_engine/domain/prompts_pl.py` (`S2_SYSTEM_PROMPT`, `S2_CONTEXT_*_RULE`/templates),
per-kind `rejected_by_kind` diagnostics in `src/socius_engine/orchestrator/synthesizer.py`
(`_kind_label`, `MemorySynthesizer.rejected_by_kind`, `_reject(..., kind=...)`) and the additive
`ab_external._summary_result` `s2.rejected_by_kind` map, plus the S2-hash pin update, the two new
D79 test modules, the D79 manifest pair/base/treatment summaries and the D79 evidence. No `world/`,
migration, dependency/lockfile, thesis or DOCX change.

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` ->
`Gate: D79`, `Lifecycle: cleanup`, `Branch: chore/d79`, worktree matches, `Contains main: yes`,
`Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` ->
`319 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d79-mypy .venv/bin/mypy --strict
src/socius_engine` -> `Success: no issues found in 115 source files`; `env -u LLM_API_KEY -u
LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts=""
-p no:cacheprovider` -> `1756 passed, 1 xfailed in 10.53s` (pre-existing strict D64-OBS-1/TD-198);
`make audit` -> `audit: 0 fail, 0 warn, 12 info` (dead-ref `1623 path-like tokens checked in 33 docs;
26 allowlisted/historical` at the cleanup-D79 register tree — text-sensitive as live docs change; both
bench rows `stamped 139e1dbd...; only docs/artefacts changed since`).
`vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi, so they were
not run; `rg` plus source inspection of every D79-added symbol was used instead. All D79 production
additions are live (`_kind_label` fails from `_reject`; `rejected_by_kind` is written in `_reject`
and reset in `reset_for_replay`, read by `ab_external._summary_result`, and pinned by the D79 tests),
and every D79 test helper/import is used; no dead D79 imports, unused private helpers, stale
D79-introduced comments or dead D79 tests were found. The approval-queue write is unavailable in this
worktree (`test -w .runtime/approvals` -> not writable; `approvals.mjs pending` -> none pending for
D79), so no ambiguous deletion/refactor was made; the two new judgements are recorded as `candidate`.

Register work done in this review:

- No new closure: merged D79 resolved no existing TD row. The live table stays open-only and now has
  **152 `candidate` rows** (unique IDs; the archive keeps its 59 closed rows).
- New `candidate` rows (not changed): **TD-216** `synthesizer.py:297-308` — `MemorySynthesizer.run`
  calls `.get` on `raw = json.loads(outcome.content)` without checking `raw` is a JSON object, so a
  valid non-object JSON reply raises `AttributeError`, escapes `run()` and records no rejection or
  `rejected_by_kind` count (pre-existing on the evidence line; D79 adds the `raw_kind` call);
  **TD-217** `synthesizer.py:72-79,81-90,303` — D79 `raw_kind = raw.get("kind") or raw.get("type")`
  duplicates `_normalise_aliases`'s `type` -> `kind` alias handling, so rejection labels and
  validated proposals can drift. Both are source/behaviour changes for the next code gate or explicit
  architect approval.
- Refreshed D79-shifted refs in active candidate rows (the only active candidates whose cited line
  numbers moved): **TD-065** `ab_external.py:760-768,954-961` -> `:769-777,963-970`; **TD-066**
  `ab_external.py:1431-1433` -> `:1440-1442` (use `:1769` -> `:1778`); **TD-068**
  `ab_external.py:1939-1956` -> `:1948-1965` (docstring `:1947-1956` -> `:1956-1965`, call `:3043` ->
  `:3052`); **TD-097** `ab_external.py:889-904` -> `:898-913`; **TD-154**
  `prompts_pl.py:298-303` -> `:307-312`; **TD-161** `prompts_pl.py:270-288` -> `:279-297`;
  **TD-163** `synthesizer.py:525-527` -> `:564-566`; **TD-167** `ab_external.py:1271,1970` ->
  `:1280,1979`; **TD-168** `ab_external.py:617-634` -> `:625-642`; **TD-169**
  `ab_external.py:554-564` -> `:554-565`; **TD-172** `prompts_pl.py:188-198` -> `:195-206`,
  `synthesizer.py:497-500,525-527,543-558,598,646` ->
  `:536-539,564-566,582-597,637,685` (`_strip_agent_handle` `:598` -> `:637`); **TD-173**
  `synthesizer.py:570-628,668-684` -> `:609-667,707-723`; **TD-176** `prompts_pl.py:99-107,110-129`
  -> `:99-111,114-133` (`a:kael` example `:126` -> `:130`) and noted that D79 widens the
  hand-maintained prompt/context surface; **TD-177** `prompts_pl.py:172-179` -> `:176-183`;
  **TD-179** `ab_external.py:534,684-685,778,3017` -> `:534,693-694,787,3026`; **TD-180**
  `ab_external.py:387-458,718-720` -> `:387-458,727-729`; **TD-181** `ab_external.py:967` ->
  `:976`; **TD-190** `prompts_pl.py:305` -> `:314`; **TD-196** `prompts_pl.py:132-134` ->
  `:136-138`, `synthesizer.py:140` -> `:149`. TD-152's top-level prompt refs (`:25-28,67-70`) and
  TD-162's `:15-19,42` did not move (both before the first D79 insertion at old `:103`).
- Moved the cleanup-D78 review block verbatim from the live register to
  `docs/engineering/archive/TECH_DEBT-HISTORY.md` and appended this cleanup-D79 review section.
- No `src/`, test, tooling, benchmark, generated artefact, dependency, `TASKS.md`, `BACKLOG.md`,
  `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md` change was made by the cleaner. Cleanup-D79
  provides no new approval for any prior candidate.

---

Last review: **cleanup of merged D80** on `chore/d80` (post-merge cleanup after the Round-166
feature PASS at `1adc2c8`, merge `b940f79`; current `main` at gate HEAD `16207a1`, `git merge main`
reported up to date). The merged D80 diff (`b940f79^1..b940f79`, 22 files) is the speech id-leakage
root-cause fix: display-name planner refs/titles in `src/socius_engine/domain/day_clock.py`
(`FixtureRefs.agent_names`/`location_names`, `coerce_fixture_refs`, name-based `DailyPlan.title`,
raw-key `DailyPlan.target`), snapshot display names in
`src/socius_engine/orchestrator/tick_world.py` (`_snapshot_entry_name`, `_planner_ref`,
`_daily_fixture_refs`), authorised FAKT subject/object names in
`src/socius_engine/orchestrator/context_builder.py` (`display_names`, `_display_ref`), the
`tools/prompt_manifest.py` public Fact mock node, 7 updated/new test files, the D80 manifest
pair/base/treatment summaries and the D80 evidence. No dependency/lockfile, migration, `world/`,
thesis/DOCX, prompt-template/S2-contract/Cypher or contract (`TASKS.md`/`BACKLOG.md`/`README.md`)
change.

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` ->
`Gate: D80`, `Lifecycle: cleanup`, `Branch: chore/d80`, worktree matches, `Contains main: yes`,
`Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` ->
`320 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d80-mypy .venv/bin/mypy --strict
src/socius_engine` -> `Success: no issues found in 115 source files`; `env -u LLM_API_KEY -u
LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts=""
-p no:cacheprovider` -> `1765 passed, 1 xfailed in 10.45s` (pre-existing strict D64-OBS-1/TD-198);
`make audit` -> `audit: 0 fail, 0 warn, 12 info` (dead-ref `1632 path-like tokens checked in 33 docs;
26 allowlisted/historical` at this register tree — text-sensitive as live docs change; both bench
rows `stamped c1c13f1e...; only docs/artefacts changed since`). `vulture`/`deptry`/`pip-audit` are
not installed in `.venv` and the sandbox blocks pypi, so they were not run; `rg` plus source
inspection of every D80-added symbol was used instead. All D80 production additions are live
(`_clean_name`/`_extract_ref`/`_normalise_names` feed `coerce_fixture_refs` and `plan_daily_task`;
`_snapshot_entry_name`/`_planner_ref` feed `_daily_fixture_refs`; `display_names`/`_display_ref`
feed the FAKT `s=`/`o=` rendering; the manifest Fact node is exercised by two new tests), and every
D80 test helper/import is used; no dead D80 imports, unused private helpers, stale D80-introduced
comments or dead D80 tests were found. The approval-queue write is unavailable in this worktree
(`test -w .runtime/approvals` -> not writable; a blocking `request` failed `EPERM` on
`.runtime/approvals/D80.jsonl`; `approvals.mjs pending` -> none pending for D80), so no ambiguous
deletion/refactor was made; the four new judgements are recorded as `candidate`.

Register work done in this review:

- No new closure: merged D80 resolved no existing TD row (it narrows TD-149 to the unnamed-ref
  fallback). The live table stays open-only and now has **156 `candidate` rows** (unique IDs; the
  archive keeps its 59 closed rows).
- New `candidate` rows (not changed): **TD-218** `conditions.py:89-97` /
  `context_builder.py:838-855` — D80-A5/A8 residual condition-DSL raw keys
  (`item_owned(item_0000, agent_0000)`) embedded in `ZADANIE` lines; **TD-219**
  `benchmarks/harness/metrics.py:210-221` — `ID_LEAKAGE_RE` counts structured `daily:...agent_...`
  keys and handles if copied into speech (D80-A8 residual #2); **TD-220** `day_clock.py:202-238` —
  D80 `_normalise_refs` / `_normalise_names` duplicate the key -> set-of-names collapse loop;
  **TD-221** `context_builder.py:189-200,660-675` — D80 `display_names` duplicates the D73
  `agent_names` extraction, and `_display_ref` adds a third handle/key normaliser beside
  `_agent_ref` / `_strip_agent_handle`. All are source/measurement changes for a future code gate
  or explicit architect approval.
- Refreshed D80-shifted refs in active candidate rows (the only active candidates whose cited line
  numbers moved): **TD-036** `context_builder.py:348-349` -> `:359-360`; **TD-048**
  `tick_world.py:40,433` -> `:40,474`, `day_clock.py:70,333` -> `:70,387`; **TD-060**
  `tick_world.py:447-454` -> `:488-495` (`sed` `'123,130p;268,275p;447,454p'` ->
  `'123,130p;268,275p;488,495p'`); **TD-064** `tools/prompt_manifest.py:65,634,777` ->
  `:65,648,791`; **TD-108** `context_builder.py:205-211` -> `:214-220`; **TD-147**
  `tools/prompt_manifest.py:636` -> `:650` (`sed` `636p` -> `650p`); **TD-149**
  `day_clock.py:298,303` -> `:351,357` (`sed` `'292,306p'` -> `'345,360p'`) and noted the D80
  named-title fix leaving only the unnamed-ref fallback; **TD-153** `context_builder.py:275` ->
  `:286` (`sed` `'263,282p;944,983p'` -> `'274,293p;974,1013p'`); **TD-159**
  `context_builder.py:905` -> `:935` (`sed` `'903,907p'` -> `'933,937p'`); **TD-160**
  `context_builder.py:835-853` -> `:865-883` (`sed` same); **TD-163** `context_builder.py:829-832`
  -> `:859-862` (`sed` same); **TD-164** `context_builder.py:901-930` -> `:931-960` (`sed`
  `'893,942p'` -> `'923,972p'`, `_targets` `:922,:930` -> `:952,:960`); **TD-172**
  `context_builder.py:492-500` -> `:503-511`; **TD-176** `context_builder.py:985-1033` ->
  `:1015-1063`; **TD-192** `context_builder.py:944-983` -> `:974-1013` (`sed` same); **TD-197**
  `tests/unit/test_prompt_manifest.py:586` -> `:624`. Unchanged D80-file refs (before the
  insertions): TD-048 `day_clock.py:70` / `test_d44_tick.py:342`, TD-064 `context_builder.py:69,
  168-171` / `test_prompt_manifest.py:150`, TD-103/TD-106 `tick_world.py:57-60`, TD-108
  `prompt_manifest.py:64,78`, TD-146 `prompt_manifest.py:204-235` / test `:190-192,226-238`,
  TD-177 `context_builder.py:85,88`.
- Moved the cleanup-D79 review block verbatim from the live register to
  `docs/engineering/archive/TECH_DEBT-HISTORY.md` and appended this cleanup-D80 review section.
- No `src/`, test, tooling, benchmark, generated artefact, dependency, `TASKS.md`, `BACKLOG.md`,
  `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md` change was made by the cleaner. Cleanup-D80
  provides no new approval for any prior candidate.

---

Last review: **cleanup of merged D81** on `chore/d81` (post-merge cleanup after the Round-168
feature PASS at `0d31f69`, merge `563ebb2`; current `main` at gate HEAD `08a3148`, `git merge main`
reported `Already up to date.`). The merged D81 diff (`563ebb2^1..563ebb2`, 17 files) is the
determinism-truth fix: sorted-then-unique activation dedupe in
`src/socius_engine/orchestrator/activation.py` (`ActivationScheduler.activate`,
`fail_closed_plan`, `_default_plan`; TD-198), `batch_ids` added to the `TickReport.deterministic_digest()`
exclude set in `src/socius_engine/domain/decision.py:655-656` so serial == batched on all 11 golden
ticks (TD-199), the TD-200 leftovers (`SESSION = "d64"` deleted, both strict xfails un-xfailed, xfail
reasons cleared), the golden fixture/D54 digest pins moved once, the D81 manifest pair/base plus mock
summaries (`13b0c4a`, V6 `mock_restamp`) and the D81 evidence. No dependency/lockfile, migration,
`world/`, thesis/DOCX, prompt-template/S2-contract/Cypher or contract (`TASKS.md`/`BACKLOG.md`/`README.md`)
change.

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` ->
`Gate: D81`, `Lifecycle: cleanup`, `Branch: chore/d81`, worktree matches, `Contains main: yes`,
`Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` ->
`320 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d81-mypy .venv/bin/mypy --strict
src/socius_engine` -> `Success: no issues found in 115 source files`; `env -u LLM_API_KEY -u
LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts=""
-p no:cacheprovider` -> `1766 passed in 10.64s` (0 xfailed). `vulture`/`deptry`/`pip-audit` are not
installed in `.venv` and the sandbox blocks pypi, so they were not run; `rg` plus source inspection
of every D81-added/changed symbol was used instead. All D81 source changes are live (the dedupe drives
`active`/`deferred`/`state`/`reasons`/`stats`, the `batch_ids` exclusion feeds `deterministic_digest()`);
every D81 test/import change is used; the only D81-introduced test residual is the audit-recorded stale
replay comment in unchanged `tick_engine.py` (TD-222), and the property-strategy unique-agent generator
is recorded as TD-223. The approval-queue write is unavailable in this worktree (`test -w
.runtime/approvals` -> not writable; a blocking `request` failed `EPERM` on
`.runtime/approvals/D81.jsonl`; `approvals.mjs pending` -> none pending for D81), so no ambiguous
deletion/refactor/source edit was made; both new judgements are recorded as `candidate`.

Register work done in this review:

- Closed three rows resolved by merged D81 (each marked `**done**` with commit/test evidence, then
  moved verbatim in ID order to `docs/engineering/archive/TECH_DEBT-HISTORY.md` closed rows per the
  live-register split): **TD-198** (activation sorted-then-unique dedupe at D81 `e0b6c08`; INV-ACT-6
  regression), **TD-199** (`batch_ids` digest exclusion at D81 `e0b6c08`; golden-trace + property +
  D54 digest pins), **TD-200** (`SESSION = "d64"` deletion and xfail cleanup at D81 `e0b6c08`). The
  live table now stays open-only at **155 `candidate` rows** (unique IDs; prior 156 - 3 closed + 2
  new), and the archive keeps **62 closed rows** (prior 59 + 3).
- New `candidate` rows (not changed): **TD-222** `tick_engine.py:521` — stale replay fallback comment
  still says "the digest covers ``batch_ids``" after D81-D2 digest-excluded it; **TD-223**
  `tests/unit/test_d64_properties_orchestrator.py:38,160,191,240,291,345` — `_AGENTS` strategy keeps
  `unique=True`, so duplicate-key behaviour is pinned only by the dedicated INV-ACT-6 regression.
  Both are left for the next code/test gate or explicit architect approval.
- Refreshed D81-shifted refs in active candidate rows: **TD-049** `activation.py:251-263` ->
  `:263-276` (evidence `:251-264` -> `:263-276`); **TD-095** `activation.py:142-167` -> `:150-176`,
  `_default_plan` `:214-221` -> `:226-233`, `sed` `'141,168p;176,198p;212,226p'` ->
  `'150,176p;187,207p;221,241p'`; **TD-173** `decision.py:683` -> `:685`; **TD-176** `decision.py:678`
  -> `:680`. No other active candidate references a D81-shifted line (D81 changed only
  `src/socius_engine/orchestrator/activation.py`, `src/socius_engine/domain/decision.py` and tests).
- Moved the cleanup-D80 review block verbatim from the live register to
  `docs/engineering/archive/TECH_DEBT-HISTORY.md` and appended this cleanup-D81 review section.
- No `src/`, test, tooling, benchmark, generated artefact, dependency, `TASKS.md`, `BACKLOG.md`,
  `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md` change was made by the cleaner. Cleanup-D81
  provides no new approval for any prior candidate.

---

Last review: **cleanup of merged D82** on `chore/d82` (post-merge cleanup after the Round-170
feature PASS at `7483a7c`, implementation `f2abae1`, audit commit `2efdf43`, merge `c395239`;
current `main` at gate HEAD `9ef1924`, `git merge main` reported `Already up to date.`). The merged
D82 diff (`77e92bf..7483a7c`, 29 files incl. `.vscode`/docs/TASKS, +707/-540 at audit) is the
source-hygiene sweep of the deferred-to-code-gate register: 100 rows triaged **21 fix-now / 40 keep /
39 needs-behaviour-gate** (`AUDIT_ANSWERS.md` A1), applying only behaviour-identical comment/docstring
corrections (11), unpinned private deletions (7) and three mechanically equivalent local refactors;
manifest byte-identical at V6 `mock_restamp` (`f4e839e`), zero provider arms; no dependency/lockfile,
migration, `world/`, thesis/DOCX, prompt-template/S2-contract/Cypher, schema or contract
(`TASKS.md`/`BACKLOG.md`/`README.md`) change.

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` ->
`Gate: D82`, `Lifecycle: cleanup`, `Branch: chore/d82`, worktree matches, `Contains main: yes`,
`Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` ->
`320 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d82-mypy .venv/bin/mypy --strict
src/socius_engine` -> `Success: no issues found in 115 source files`; `env -u LLM_API_KEY -u
LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts=""
-p no:cacheprovider` -> `1766 passed in 10.34s` (0 xfailed); `make audit` -> `audit: 0 fail, 0 warn,
12 info` (bench rows `stamped f2abae18fafcfbd6e56c732921fa407bd3252024; only docs/artefacts changed
since`; dead-ref `1627 path-like tokens checked in 33 docs; 29 allowlisted/historical`; gate-status
README block matches 115 closed gates). `vulture`/`deptry`/`pip-audit` are not installed in `.venv`
and the sandbox blocks pypi, so they were not run; `rg` plus source inspection of every
D82-added/changed symbol was used instead. All D82 changes are live: the named activation constants
drive the same `need_pressure`/`need_contribution` arithmetic, `_malformed_lock_age_stale` feeds all
three `_lock_is_stale` branches, `agent_locations` feeds both `LOCATED_IN` and `PRACUJE_W` loops,
and the deleted private symbols/bindings/imports have zero references (audit A3); no D82-introduced
dead imports, unused private helpers, stale D82-introduced comments or dead D82 tests were found. The
approval-queue write is unavailable in this worktree (`test -w .runtime/approvals` -> not writable; a
blocking `request` failed `EPERM` on `.runtime/approvals/D82.jsonl`; `approvals.mjs pending` -> none
pending for D82), so no ambiguous deletion/refactor/source edit was made; the only changes in this
cleanup are docs/register/archive updates.

Register work done in this review:

- Closed the 21 audited D82 fix-now rows (each marked `**done**` with the D82 commit/evidence, then
  moved verbatim in ID order to `docs/engineering/archive/TECH_DEBT-HISTORY.md` closed rows):
  **TD-030** (gatekeeper `_current_location` docstring), **TD-032** (D41 test-module header),
  **TD-036** (`context_builder` missing-`learned_tick` comment), **TD-049** (activation need-pressure
  constants), **TD-056** (validators schema/verb comment), **TD-061** (writer `$arrival_tick`/
  `$from_key` bindings), **TD-067** (metrics `_merge_counts`), **TD-071** (scripted threshold comment),
  **TD-072** (writer `$what` binding), **TD-080** (`_registered_adapter_names`), **TD-081**
  (`_close_all`), **TD-084** (provisioning docstring), **TD-087** (`_last_tick_end`), **TD-096**
  (worldgen `agent_locations`), **TD-101** (scale `--real-provider` docstring), **TD-114**
  (driver_lock stale-age helper), **TD-131** (tick_player docstring typo), **TD-147**
  (`prompt_manifest` docstring), **TD-169** (`_summary_result` docstring), **TD-190** (unused
  imports/S2 aliases), **TD-222** (tick_engine replay comment). The live table stays open-only at
  **134 `candidate` rows** (unique IDs; prior 155 - 21 closed), and the archive keeps **83 closed
  rows** (prior 62 + 21).
- Recorded the D82 triage decision on every remaining triaged row (`AUDIT_ANSWERS.md` A1): the **40
  `keep`** rows carry `D82 triage: keep (D82-D3) — <reason>` and the **39 `needs-behaviour-gate`**
  rows stay `candidate` with `D82 triage: needs-behaviour-gate (D82-D3) — <reason>`; no row was
  silently dropped or promoted.
- New `candidate` rows: none required (D82 audit A7 confirms no new TD candidate; the only
  public-export nuance `AMBIENT_CADENCE` is covered by kept TD-103).
- Refreshed D82-shifted line references in active candidate rows (mechanical delta refresh; exact
  old -> new recorded here): **TD-045** gatekeeper sink refs `:518-525,538,553` -> `:521-528,541,556`
  and `:487-494,507,522` -> `:490-497,510,525`; **TD-046** `validators.py:718-743` -> `:719-744`;
  **TD-057** `validators.py:686-716` -> `:687-717`, evidence `:679-709` -> `:680-710`; **TD-064**
  `prompt_manifest.py:65` -> `:74`, evidence `:65,648,791` -> `:74,657,800`; **TD-065**
  `ab_external.py:769-777,963-970` -> `:771-779,965-972`; **TD-066** `ab_external.py:1440-1442` ->
  `:1442-1444` and stale leading `ab_external.py:1188` (used at `:1311`) corrected to
  `:1442-1444` (used at `:1780`); **TD-068** `ab_external.py:1948-1965` -> `:1950-1967`, docstring
  `:1956-1965` -> `:1958-1967`, call `:3052` -> `:3054`; **TD-074** `validators.py:775-784` ->
  `:776-785`; **TD-077** `validators.py:775,778` -> `:776,779`; **TD-083**
  `adapter_loading.py:287-297,315-323,333-345,351-359` -> `:282-292,310-318,328-340,346-354`,
  `engine.py:1364-1372` -> `:1351-1359`, `(:194)` -> `(:189)`, `sed` `'287,360p'` -> `'282,355p'`
  and `'1364,1372p'` -> `'1351,1359p'`; **TD-090** `engine.py:1311` -> `:1298`, stale leading
  `(:281)`/`(:326)` corrected to the live `tick_engine: TickEngine` parameter `:276` and
  `self._tick_engine` assignment `:321`, `sed` `'1307,1320p'` -> `'1294,1307p'`; **TD-094**
  `engine.py:1474-1479` -> `:1461-1466`, `sed` `'1470,1480p'` -> `'1457,1467p'`; **TD-095**
  `tick_turns.py:192-210` -> `:191-209`, `activation.py:150-176` -> `:154-180`, `_default_plan`
  `:226-233` -> `:230-237`, `sed` `'192,210p'` -> `'191,209p'` and
  `'150,176p;187,207p;221,241p'` -> `'154,180p;191,211p;225,245p'`; **TD-097** `scale.py:163-164` ->
  `:164-165`, `ab_external.py:898-913` -> `:900-915` (two cites); **TD-107**
  `engine.py:373-376,1191-1196,1444-1457,1553-1591` -> `:360-363,1178-1183,1431-1444,1540-1578`;
  **TD-108** `prompt_manifest.py:64,78` -> `:73,87`; **TD-110** `engine.py:306-311,1484-1489` ->
  `:293-298,1471-1476`, `sed` `'303,312p;1482,1490p'` -> `'290,299p;1469,1477p'`; **TD-112**
  `driver_lock.py:155-157` -> `:161-163`; **TD-119** `driver_lock.py:144-232` -> `:150-238`;
  **TD-120** `engine.py:343-352,941-1009` -> `:330-339,928-996`, `sed` `'343,352p;941,1009p'` ->
  `'330,339p;928,996p'`; **TD-121** `engine.py:1265-1272` -> `:1252-1259`; **TD-122**
  `engine.py:1490-1499` -> `:1477-1486`; **TD-124** `api/engine.py:543,742` -> `:530,729` and
  `:969` -> `:956`; **TD-125** `engine.py:434-485` -> `:421-472`, `sed` `'434,486p'` -> `'421,473p'`;
  **TD-126** `engine.py:487-621,623-819` -> `:474-608,610-806`, `sed` `'487,819p'` -> `'474,806p'`;
  **TD-127** `engine.py:654-701` -> `:641-688`, `:655-672` -> `:642-659`, `:673-691` -> `:660-678`,
  `:692-701` -> `:679-688`, `sed` `'654,702p'` -> `'641,689p'`; **TD-128** `engine.py:1075-1088` ->
  `:1062-1075`, `sed` `'1058,1092p'` -> `'1045,1079p'`; **TD-132** `engine.py:346-352,1049-1059` ->
  `:333-339,1036-1046`, `sed` `'343,353p;1048,1060p'` -> `'330,340p;1035,1047p'`; **TD-133**
  `engine.py:487-819` -> `:474-806`; **TD-145** `metrics.py:2695,3035-3046` -> `:2695,3030-3041`,
  `sed` `'2695p;3035,3046p'` -> `'2695p;3030,3041p'`; **TD-146** `prompt_manifest.py:204-235` ->
  `:213-244`, `sed` `'204,235p'` -> `'213,244p'`; **TD-148** `tick_turns.py:188` -> `:187`, `sed`
  `'183,191p'` -> `'182,190p'`; **TD-153** `sed` `'274,293p;974,1013p'` -> `'274,293p;977,1016p'`;
  **TD-159** `context_builder.py:935` -> `:938`, `sed` `'933,937p'` -> `'936,940p'`; **TD-160**
  `context_builder.py:865-883` -> `:868-886`, `sed` `'865,883p'` -> `'868,886p'`; **TD-163**
  `context_builder.py:859-862` -> `:862-865`, `synthesizer.py:564-566` -> `:556-558`, `sed`
  `'859,862p'` -> `'862,865p'` and `'564,566p'` -> `'556,558p'`; **TD-164**
  `context_builder.py:931-960` -> `:934-963`, `_targets` `:952,:960` -> `:955,:963`, `sed`
  `'923,972p'` -> `'926,975p'`; **TD-167** `ab_external.py:1280,1979` -> `:1282,1981`, `sed`
  `'1274,1284p;1974,1984p'` -> `'1276,1286p;1976,1986p'`; **TD-168** `ab_external.py:625-642` ->
  `:627-644`; **TD-172** `context_builder.py:503-511` -> `:506-514`, `synthesizer.py:536-539,564-566,
  582-597,637,685` -> `:528-531,556-558,574-589,629,677`, `_strip_agent_handle` `:637` -> `:629`
  (plus D82 shift note on the `rg` cite); **TD-173** `synthesizer.py:609-667,707-723` ->
  `:601-659,699-715`; **TD-176** `context_builder.py:1015-1063` -> `:1018-1066` (plus D82 shift
  note); **TD-179** `ab_external.py:534,693-694,787,3026` -> `:534,695-696,789,3028`; **TD-180**
  `ab_external.py:387-458,727-729` -> `:387-458,729-731`; **TD-181** `ab_external.py:976` -> `:978`,
  `sed` `'969,981p'` -> `'971,983p'`; **TD-185** `tick_engine.py:660` -> `:661`, `sed` `'657,663p'`
  -> `'658,664p'`; **TD-186** `tick_engine.py:567-572,641-642` -> `:568-573,642-643`, `sed`
  `'565,572p;641,643p'` -> `'566,573p;642,644p'`; **TD-189**
  `tick_engine.py:218-240,334,357,580,592,627` -> `:218-240,334,357,581,593,628`; **TD-192**
  `context_builder.py:974-1013` -> `:977-1016`, `sed` `'974,1013p'` -> `'977,1016p'`; **TD-196**
  `synthesizer.py:140` -> `:132` and `:149` -> `:141`; **TD-216** `synthesizer.py:297-308` ->
  `:289-300`, `raw_kind` `:303` -> `:295`, `evidence_keys` `:308` -> `:300`, `sed` `'295,315p'` ->
  `'287,307p'`; **TD-217** `synthesizer.py:72-79,81-90,303` -> `:64-71,73-82,295`, `sed`
  `'72,90p;297,315p'` -> `'64,82p;289,307p'`; **TD-218** `context_builder.py:838-855` -> `:841-858`,
  `sed` `'838,855p'` -> `'841,858p'`; **TD-221** `context_builder.py:189-200,660-675` ->
  `:189-200,663-678`, `_agent_ref` `:503-511` -> `:506-514`, `_strip_agent_handle` `:860-862` ->
  `:863-865`, `sed` `'187,201p;503,512p;659,676p;859,863p'` ->
  `'187,201p;506,515p;662,679p;862,866p'`. TD-048 cited only historical D45/D46 refs; no active
  current ref moved.
- Moved the cleanup-D81 review block verbatim from the live register to
  `docs/engineering/archive/TECH_DEBT-HISTORY.md` and appended this cleanup-D82 review section.
- No `src/`, test, tooling, benchmark, generated artefact, dependency, `TASKS.md`, `BACKLOG.md`,
  `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md` change was made by the cleaner. Cleanup-D82
  provides no new approval for any prior candidate.

---

Last review: **cleanup of merged D83** on `chore/d83` (post-merge cleanup after the Round-172
feature PASS at `f3ffa89`, audit `fadd75b`, merge `282ea6b`; current `main` at gate HEAD `7798c93`,
`git merge main` reported `Already up to date.`). The merged D83 diff (`6a2168c..282ea6b`, 6 files)
is the tests-only test-depth ratchet: two new behavioural test modules
(`tests/unit/test_d83_writer_depth.py`, `tests/unit/test_d83_serializer_depth.py`), the ratchet
baseline (`tests/coverage_baseline.json`), the expected-value update in
`tests/unit/test_d64_coverage_ratchet.py`, and the implementer/auditor evidence. It raises
`graph/writer.py` branch coverage **53.23741007194245 -> 100.0** and `graph/serializer.py`
**72.68518518518519 -> 99.53703703703704** (baselines updated to the measured values, none lowered);
no `src/`, prompt, schema, dependency/lockfile, benchmark, world, migration, thesis/DOCX or contract
(`TASKS.md`/`BACKLOG.md`/`README.md`) change; zero provider arms (tests-only gate).

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` ->
`Gate: D83`, `Lifecycle: cleanup`, `Branch: chore/d83`, worktree matches, `Contains main: yes`,
`Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` ->
`322 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d83-mypy .venv/bin/mypy --strict
src/socius_engine` -> `Success: no issues found in 115 source files`; `env -u LLM_API_KEY -u
LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts=""
-p no:cacheprovider` -> `1946 passed in 11.23s` (0 xfailed); `make audit` -> `audit: 0 fail, 0 warn,
12 info` (both bench rows `benchmark-neutral cleanup since`; dead-ref `1542 path-like tokens checked
in 33 docs; 26 allowlisted/historical`; gate-status README block matches 117 closed gates);
`bash automation/workflow/check-role-scope.sh cleaner main` -> `OK`; `git diff --check` clean.
`vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi, so they
were not run; `rg`/AST inspection of both D83-added test modules was used instead. The two new
modules contain 49 writer test functions (167 parametrised cases) and 11 serializer test functions
(13 parametrised cases), 0 assertion-free tests, only used imports (ruff) and no dead helper
fixtures; the serializer module's three private-helper imports (`_clean`, `_fmt`, `_handle`) are the
audit-noted acceptable depth-ratchet choice (no correctness issue), not a new cleanup candidate.
D83 introduced no source symbols, so no D83-introduced dead source code exists.

Register work done in this review:

- No TD rows closed (D83 fixed no TD row) and no new `candidate` row required (audit A7 confirms
  none). Live table stays open-only at **134 `candidate` rows** (unique IDs); archive closed rows
  stay at **83**.
- Recorded the D83 outcome on the two D83-named open rows: **TD-122** (worker default trace-path
  regression pin) and **TD-223** (`_AGENTS` duplicate-key Hypothesis strategy) were not addressed by
  this writer/serializer-focused depth gate and remain `candidate` for a future test/code gate.
- Shifted refs: none. D83 changed no `src/` file and only the expected-value lines in
  `tests/unit/test_d64_coverage_ratchet.py`; no active candidate cites the new D83 test files or any
  moved line.
- Moved the cleanup-D82 review block verbatim from the live register to
  `docs/engineering/archive/TECH_DEBT-HISTORY.md` and appended this cleanup-D83 review section.
- No `src/`, test, tooling, benchmark, generated artefact, dependency, `TASKS.md`, `BACKLOG.md`,
  `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md` change was made by the cleaner. Cleanup-D83
  provides no new approval for any prior candidate.

## D84 review (architect fold — cleanup skipped per D84-D1, 2026-12-23)

D84 is the first docs/tooling-only gate closed without a cleanup cycle: the merged diff touches
`docs/engineering/WORKFLOW.md`, `tools/audit_repo.py`, `tests/unit/test_audit_repo.py` and the
evidence — 0 files under `src/`, `benchmarks/`, `world/`, `migrations/`, `scenarios/`. The
architect folded the register work into the housekeeping commit instead of opening a cleanup
worktree/loop:

- **New candidates (2):** **TD-224** (`tools/` excluded from ruff; `tools/audit_repo.py` carries
  pre-existing findings/format drift — D84-C1) and **TD-225** (`check_dead_references` skips the
  two evidence registers as whole documents — D84-C2, accepted, optional refinement recorded).
- **Closed rows:** none (D84 fixed no TD row); live table is open-only at **136 `candidate`
  rows**; closed archive unchanged.
- **Shifted refs:** none (`src/` untouched).
- No `src/`, test-other-than-D84, benchmark, dependency, thesis or DOCX change; D84 provides no
  new approval for any prior candidate.

---

## D91 review (cleanup of merged D91 — archived by cleanup-D93)

Last review: **cleanup of merged D91** on `chore/d91` (post-merge cleanup after the Round D91-R1
feature PASS at `bafa4d3`, merge `ec79cbd`; current `main` at gate HEAD `5a4fbae`, `git merge main`
reported `Already up to date.`). The merged D91 diff (`ec79cbd^1..ec79cbd`, 46 files, +45,895/−649)
is the engine-truth gate: deterministic S2 rotation over located agents
(`orchestrator/tick_engine.py`, `orchestrator/synthesizer.py`), one `S2_SUMMARY_MAX_CHARS = 400`
bound with an explicit `…` cut (`domain/prompts_pl.py` + synthesizer commit/observability), temporal
`LOCATED_IN` history via a fresh-stay `CREATE` (`graph/cypher/write/T19_arrive.cypher`), and trust
semantics — pinned S1 prompt clause, `T24_relation_note` acquaintance write
(`domain/trust.py`, `domain/writes.py`, `graph/writer.py`, `orchestrator/gatekeeper.py`),
repairable `E_DISTRUST` deal gate (`domain/errors.py`, `orchestrator/validators.py`,
gatekeeper backstop), and `trusted_company` activation modulation + manifest knob
(`graph/cypher/read/activation_signals.cypher`, `orchestrator/activation.py`,
`orchestrator/tick_turns.py`, `tools/prompt_manifest.py`), plus additive S2 evidence rows in
`benchmarks/harness/ab_external.py`, 15 test files, the D91 manifest/pair/mock-restamp artefacts,
and `AUDIT_ANSWERS.md`/`AUDIT_REPORT.md`; no dependency/lockfile, migration, `world/`, `scenarios/`,
`examples/`, thesis/DOCX or contract (`TASKS.md`/`BACKLOG.md`/`README.md`) change in the feature diff.

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` ->
`Gate: D91`, `Lifecycle: cleanup`, `Branch: chore/d91`, worktree matches, `Contains main: yes`,
`Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` ->
`335 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d91-mypy .venv/bin/mypy --strict
src/socius_engine` -> `Success: no issues found in 116 source files`; `env -u LLM_API_KEY -u
LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts=""
-p no:cacheprovider` -> `2099 passed, 1 skipped in 21.86s` (the named loopback-bind skip); `make audit`
-> `audit: 0 fail, 0 warn, 12 info` (dead-ref `1615 path-like tokens checked in 33 docs; 26 allowlisted/historical`; both bench rows `stamped
9fdd67a978c8a10f85fc4e6cbc45df5454712298; benchmark-neutral cleanup since (tests/imports/deletions)`; gate-status README block
matches 127 closed gates); `bash automation/workflow/check-role-scope.sh cleaner main` -> `OK`;
`git diff --check` clean. `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox
blocks pypi, so they were not run; `rg`/AST inspection of every D91-added or changed symbol was used
instead. All D91 production additions are live or test-pinned (`bound_s2_summary` /
`S2_SUMMARY_MAX_CHARS` feed prompt, staging, commit and harness rows; `domain/trust.py` helpers feed
gatekeeper and activation; `_active_knows_trust` feeds validator + gatekeeper; `_s2_located_agents`
feeds the engine spawn; `_s2_committed_rows` feeds the harness summary; every new constant is
referenced or test-pinned); no dead D91 imports, unused private helpers, stale D91-introduced
comments or dead D91 tests were found. The approval-queue write is unavailable in this worktree
(`test -w .runtime/approvals` -> not writable), so no ambiguous deletion/refactor was made; the D91
judgement calls are recorded as `candidate` (TD-261/262/264) or `closed-by-note` (TD-263).

Register work done in this review:

- Closed **TD-249** (`T19_arrive` revisited-stay `valid_from_tick`) as **done** (D91-D4 replaced
  `MERGE`/`ON MATCH` with close-open-stays + fresh `CREATE`; see the archived row and D91 tests),
  removing it from the live table and moving it verbatim to
  `docs/engineering/archive/TECH_DEBT-HISTORY.md` closed rows. Live table now has **169 `candidate`
  rows** plus the four kept explanatory rows (TD-228 `closed-by-note`, TD-236/TD-238 `done`,
  TD-253 `closed-by-note`) and new TD-263 `closed-by-note`; archive closed rows **84** (`76 done`,
  `8 rejected`).
- Registered D91-A8 handoff candidates: **TD-261** `System2Proposal.agent_id` optional
  observability gap (harness `agent_id: null` on omitted field), **TD-262** `T9_idle` reflection-kind
  ambiguity (S1 `WAIT` and S2 `reflect` share `kind='reflection'`), **TD-263**
  `closed-by-note` D91-D6 budget-line reconciliation (fixed on main `38e0c17`), **TD-264** pair
  trust-graph out-of-chain edge list captured only by post-run query. TD-261/262/264 are
  `candidate` behaviour/harness changes for a future code gate or explicit architect approval.
- Refreshed D91-shifted refs in active candidate rows (mechanical delta refresh; exact old -> new
  recorded here): **TD-045** gatekeeper `:137,141,153-161` -> `:139,143,155-163`, `:521-528,541,556`
  -> `:560-567,580,595`, `:130,134,146-154` -> `:132,136,148-156`, `:490-497,510,525` ->
  `:529-536,549,564`; **TD-046** validators `:61-114,719-744` -> `:62-115,748-773`, `:82-87` ->
  `:83-88`, gatekeeper `:115-122` -> `:117-124`, `:137-144` -> `:139-146`; **TD-057** validators
  `:687-717` -> `:704-746`, `:680-710` -> `:697-739`, gatekeeper `:366-386` -> `:391-415`,
  `:304-324` -> `:329-349`, test_d48 `:393-423` -> `:399-429`; **TD-062** writer `:808` -> `:837`,
  sed `'801,811p'` -> `'830,840p'`; **TD-063** validators `:333-350,581-592` ->
  `:350-367,598-609`, gatekeeper `:177-196` -> `:179-198` (both sed ranges likewise); **TD-064**
  prompt_manifest `:74` -> `:75`, `:74,657,800` -> `:75,659,802`; **TD-065** ab_external
  `:297-373` -> `:298-374`, `:343-356` -> `:344-357`, `:771-779,965-972` -> `:794-802,988-995`;
  **TD-066** ab_external `:1442-1444` -> `:1457-1459` and use `:1780` -> `:1795`; **TD-068**
  ab_external `:1950-1967` -> `:1965-1982`, docstring `:1958-1967` -> `:1973-1982`, call `:3054` ->
  `:3069`; **TD-074** validators `:253-300` -> `:270-317`, evidence
  `:253-300,351-384,776-785` -> `:270-317,368-401,805-814`, pointer/scan refs `:298-299` ->
  `:315-316`, `:253-272` -> `:270-289`, `:256-257` -> `:273-274`, `:261-270,284-291` ->
  `:278-287,301-308`, `:351-384` -> `:368-401`; **TD-075** writer `:281-296` -> `:282-297`, loop
  `:288` -> `:289`, test_d48 `:498-499,517` -> `:504-505,523`; **TD-076** validators
  `:304-311,426-432` -> `:321-328,443-449`, `:425-431,331` -> `:442-448,348`, `:566` -> `:583`;
  **TD-077** validators `:261-270,284-291` -> `:278-287,301-308`, calls `:776,779` -> `:805,808`,
  `:557-576` -> `:574-593`, `:351-384` -> `:368-401`; **TD-094** tick_engine `:123-128` ->
  `:132-137`; **TD-095** activation `:154-180` -> `:157-183`, `_default_plan` `:230-237` ->
  `:233-240`, sed `'154,180p;191,211p;225,245p'` -> `'157,183p;194,214p;228,248p'`; **TD-097**
  ab_external `:900-915` -> `:923-938`; **TD-108** prompt_manifest `:73,87` -> `:74,88`;
  **TD-129** validators sed `'203,242p'` -> `'204,259p'`; **TD-130** tick_engine `:395` -> `:404`;
  **TD-133** tick_engine `:303-332` -> `:312-341`; **TD-139** gatekeeper `:177` -> `:179`, sed
  `'175,181p'` -> `'177,183p'`; **TD-146** prompt_manifest `:213-244` -> `:214-246`, test
  `:190-192,226-238` -> `:191-193,227-239`; **TD-152** prompts_pl `:25-28,67-70` ->
  `:25-28,70-73`; **TD-154** gatekeeper `:402-405` -> `:441-444`, prompts_pl `:307-312` ->
  `:323-328` (sed ranges likewise); **TD-161** prompts_pl `:279-297` -> `:295-313`; **TD-162**
  prompts_pl `:15-19,42` -> `:15-19,42-45`; **TD-163** synthesizer `:556-558` -> `:594-596`;
  **TD-167** ab_external `:1282,1981` -> `:1297,1996`; **TD-168** ab_external `:627-644` ->
  `:650-667`; **TD-172** prompts_pl `:195-206` -> `:210-221`, synthesizer
  `:528-531,556-558,574-589,629,677` -> `:565-568,594-596,612-627,667,715`, `_strip_agent_handle`
  `:629` -> `:667`; **TD-173** synthesizer `:601-659,699-715` -> `:639-697,739-755`; **TD-176**
  prompts_pl `:99-111,114-133` -> `:112-125,128-148`, `a:kael` example `:130` -> `:145`; **TD-177**
  prompts_pl `:176-183` -> `:191-198`; **TD-179** ab_external `:534,695-696,789,3028` ->
  `:557,718-719,812,3043`; **TD-180** ab_external `:387-458,729-731` -> `:388-459,752-754`;
  **TD-181** ab_external `:978` -> `:533` (row builder moved into `_s2_committed_rows`), sed
  `'971,983p'` -> `'522,541p'`; **TD-185** tick_engine `:661` -> `:670`; **TD-186** tick_engine
  `:568-573,642-643` -> `:577-582,651-652`; **TD-187** errors `:189-199` -> `:191-201`; **TD-188**
  writer `:200-214` -> `:201-215`; **TD-189** tick_engine `:218-240,334,357,581,593,628` ->
  `:227-249,343,366,590,602,637`, stage comment `:218-225` -> `:227-234`; **TD-191** tick_engine
  `:186` -> `:195`; **TD-196** prompts_pl `:136-138` -> `:151-153`; **TD-197** test
  `:624` -> `:646`; **TD-216** synthesizer `:289-300` -> `:319-330`, `raw_kind` `:295` -> `:325`,
  `evidence_keys` `:300` -> `:330`; **TD-217** synthesizer `:64-71,73-82,295` ->
  `:64-71,73-82,325`, `_normalise_aliases` `:81-90` -> `:73-82`, `_kind_label` `:72-79` ->
  `:64-71`; **TD-233** synthesizer `:662` -> `:700`; **TD-237** prompts_pl `:344-345` ->
  `:360-361`; **TD-240** tick_engine `:190,633` -> `:199,642`, ab_external `:886` -> `:909` (sed
  range likewise); **TD-251** tick_engine `:172-175,574-576` -> `:181-184,583-585`. TD-048 cited
  only historical D45/D46 refs; no active current ref moved.
- Moved the cleanup-D83 review block and the D84 architect-fold review block verbatim from the live
  register to `docs/engineering/archive/TECH_DEBT-HISTORY.md` and appended this cleanup-D91 review
  section.
- No `src/`, test, tooling, benchmark, generated artefact, dependency, `TASKS.md`, `BACKLOG.md`,
  `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md` change was made by the cleaner. Cleanup-D91
  provides no new approval for any prior candidate.

---

## D93 review (cleanup of merged D93)

Last review: **cleanup of merged D93** on `chore/d93` (post-merge cleanup after the Round D93-R2 feature PASS at `d195513`, merge `de03b2b`; current `main` at gate HEAD `bbd7aeb`, `git merge main` reported `Already up to date.`). The merged D93 diff (`de03b2b^1..de03b2b`, 76 files, +43,706/−1,008) is the speech-truth gate: addressee on the S1 prompt path with D74 `PYTANIA` from graph rows (`graph/cypher/read/recent_events.cypher`, `graph/repository.py`, `orchestrator/context_builder.py`), repairable `E_TARGET_LEFT` semantic refusal + commit-time `T26_speak_target_present` guard (`domain/errors.py`, `orchestrator/validators.py`, `graph/writer.py`), identity via `SPEAK_TO.introduces_as` + per-observer `CALLS` claims (`domain/actions.py`, `graph/cypher/write/T25_introduce.cypher`, `orchestrator/gatekeeper.py`), observer-scoped names/`nieznajomy` + world-wide name-directory redaction (`context_builder._observer_name_map`/`_redactor`, `graph/repository.agent_names`, `orchestrator/turn.py`, `orchestrator/synthesizer.py`), name-free engine summaries/titles (`domain/prompts_pl.py`, `domain/day_clock.py`, `graph/writer.py`, `orchestrator/tick_prompts.py`, `orchestrator/tick_arrivals.py`), C15/INV-16 (`domain/invariants.py`, `graph/cypher/checks/C15_calls_integrity.cypher`), plus 28 test files, the D93 manifest/pair/mock-restamp artefacts (`benchmarks/results/**`) and `AUDIT_ANSWERS.md`/`AUDIT_REPORT.md`; no dependency/lockfile, migration, `world/`, `scenarios/`, `examples/`, thesis/DOCX, `benchmarks/harness/` or contract (`TASKS.md`/`BACKLOG.md`/`README.md`) change in the feature diff.

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` -> `Gate: D93`, `Lifecycle: cleanup`, `Branch: chore/d93`, worktree matches, `Contains main: yes`, `Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` -> `339 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d93-mypy .venv/bin/mypy --strict src/socius_engine` -> `Success: no issues found in 116 source files`; `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` -> `2133 passed, 1 skipped in 18.29s` (the named loopback-bind skip); `make audit` -> `audit: 0 fail, 0 warn, 12 info` (dead-ref `1659 path-like tokens checked in 33 docs; 26 allowlisted/historical`; both bench rows `stamped e76348461f19985268d9a00d43cacd1db78b6339; benchmark-neutral cleanup since (tests/imports/deletions)`; gate-status README block matches 131 closed gates); `bash automation/workflow/check-role-scope.sh cleaner main` -> `OK`; `git diff --check` clean. `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi, so they were not run; `rg`/AST inspection of every D93-added or changed symbol was used instead. All D93 production additions are live or test-pinned (`T26`/`T25`/`C15` wired through `read_query`/`write_query` and `TEMPLATE_BY_KIND`; `REPAIR_HINTS`/`TARGET_LEFT_REPAIR_HINT` feed validator + tests; `PLACEHOLDER_UNKNOWN_AGENT`/`_MISSING_AGENT_NAME` feed the observer map and `_agent_ref`; `GraphRepository.agent_names` feeds `turn.py`/`synthesizer.py`; `_observer_name_map`/`_redactor`/`_normalise_agent_key`/`_directory_names` feed every render site; every new constant is referenced or test-pinned). No dead D93 imports, unused private helper or dead D93 test was found; the D93 judgement calls are recorded as `candidate` (TD-278..TD-286). The approval-queue write is unavailable in this worktree (`test -w .runtime/approvals` -> not writable; request -> `EPERM: operation not permitted, open '/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D93.jsonl'`), so no ambiguous deletion/refactor was made.

Register work done in this review:

- Closed **TD-160** (`recent_events` graph row lacked `targets`/`target_key`, so later-turn `PYTANIA` depended on the immediate `AGENT_SPEECH` stimulus row) as **done** (D93-D2 added `targets`/`visibility`/`owner_id` to `recent_events.cypher`, normalises them in `GraphRepository.recent_events`, and builds `PYTANIA` from graph rows on every turn; pinned by `tests/unit/test_d93_speech_truth.py::test_pytania_from_graph_rows_witness_scope_and_private_hidden`, `::test_graph_only_recent_event_row_renders_directed_addressee_and_no_addressee_marker`, `tests/unit/test_queries.py::test_recent_events_query_carries_listener_targets_and_visibility`), removed from the live table and moved to `docs/engineering/archive/TECH_DEBT-HISTORY.md` closed rows in ID order. Live table keeps only open rows plus the kept explanatory rows: **195 rows** = 190 `candidate` + 3 `closed-by-note` (TD-228, TD-253, TD-263) + 2 `done` (TD-236, TD-238); archive closed rows **85** (`77 done`, `8 rejected`).
- Registered D93 cleanup candidates (all `candidate`, not changed; approval-queue write denied): **TD-278** `DEFAULT_TASK_TITLE` dead public constant, **TD-279** unused `gatekeeper._display_name(..., fallback=)` keyword, **TD-280** write-only `FixtureRefs.agent_names` + stale docstring, **TD-281** unconsumed `arrivals.cypher` `agent_name` projection and stale query pin, **TD-282** stale harness `dialogue_sample` `recent_events_targets` metadata, **TD-283** unreachable `a:` fallback in `_redactor`, **TD-284** `_normalise_agent_key`/`_strip_agent_handle` duplication, **TD-285** stale `test_d22_..._schema_is_unchanged` name/comment, **TD-286** stale writer-fallback test name/`agent_name` payload keys.
- Updated D93-affected candidate evidence: **TD-149** (talk title now name-free; residual visit-title unnamed-ref fallback + condition DSL), **TD-156** (D93 made the `agent_name` pin stale; cross-ref TD-281), **TD-159** (D93-D2 made graph Event rows exact; residual host/observation `AGENT_SPEECH` rows in `turn.py:185-195`), **TD-176** (`a:kael` example renamed `a:agent_0001`), **TD-218** (observer-scoped agent label in the condition agent slot; item/location keys still raw), **TD-221** (display_names now Location/Item only; `_normalise_agent_key` added), **TD-057** (stale gatekeeper evidence ref corrected).
- Moved the appended live-run rows **TD-265..TD-277** (registered by the architect in `6d79c33` after the D91 review block) into the live table and refreshed D93-shifted refs there (TD-266/267/269/270/274/276).
- Refreshed D93-shifted refs in active candidate rows (mechanical delta refresh from `de03b2b^1..de03b2b`; exact old -> new recorded here): **TD-045** gatekeeper `:139,143,155-163` -> `:138,142,154-162` (path), `:560-567,580,595` -> `:544-551,564,579`; **TD-046** validators `:62-115,748-773` -> `:64-117,774-799`, `:83-88` -> `:85-90`, gatekeeper `:117-124` -> `:116-123`; **TD-057** validators `:704-746` -> `:730-772`, `:697-739` -> `:723-765`, gatekeeper `:391-415` -> `:381-405` (evidence `:329-349` already stale, corrected manually); **TD-059** tick_arrivals `:177-184` -> `:171-178`; **TD-060** tick_arrivals `:177-184` -> `:171-178` + sed `'177,184p'` -> `'171,178p'`; **TD-062** tick_arrivals `:140-151` -> `:134-145` + sed `'138,153p'` -> `'132,147p'`, writer `:837` -> `:870` + sed `'830,840p'` -> `'863,873p'`; **TD-063** validators `:350-367,598-609` -> `:356-373,604-615`, gatekeeper `:179-198` -> `:178,196` (both sed ranges likewise); **TD-064** context_builder `:69` -> `:71`, `:69,168-171` -> `:71,174-177`, `:31` -> `:33`; **TD-073** conditions `:202` -> `:207`, `:169-202` -> `:174-207`; **TD-074** validators `:270-317` -> `:272-323`, `:270-317,368-401,805-814` -> `:272-323,374-407,831-840`, `:315-316` -> `:319-322`, `:270-289` -> `:272-293`, `:273-274` -> `:275-276`, `:278-287,301-308` -> `:280-291,305-312`, `:368-401` -> `:374-407`; **TD-075** test_d51_improv_conditions `:456,490` -> `:455,489`, writer `:282-297` -> `:310-325`, `:289` -> `:317`; **TD-076** validators `:321-328,443-449` -> `:327-334,449-455`, `:583` -> `:589`, `:442-448` -> `:448-454`, `:348` -> `:354`; test_d52_affordances_intent `:638` -> `:657`; turn `:763-767` -> `:772-776`, `:764-766` -> `:773-775`; **TD-077** validators `:278-287,301-308` -> `:280-291,305-312`, `:805,808` -> `:831,834`, `:574-593` -> `:580-599`, `:368-401` -> `:374-407`; **TD-078** actions `:136,152-159` -> `:146,162-169`, `:145-150` -> `:155-160`, `:128-160` -> `:138-170`, `:168-169` -> `:178-179`; **TD-079** turn `:363-477` -> `:372-486`, `:403-404` -> `:412-413`, `:462-463` -> `:471-472`, `:889-1034` -> `:898-1043`; **TD-108** context_builder `:214-220` -> `:224-230`; **TD-129** validators sed `'204,259p'` -> `'206,261p'`; **TD-139** gatekeeper `:179` -> `:178` + sed `'177,183p'` -> `'176,182p'`; **TD-153** context_builder `:286` -> `:303` + sed `'274,293p;977,1016p'` -> `'291,312p;1181,1226p'`; **TD-154** gatekeeper `:441-444` -> `:426-428` + sed `'439,446p'` -> `'426,445p'` (manual), prompts_pl `:323-328` -> `:330-335` + sed `'323,329p'` -> `'330,336p'`, actions `:104` -> `:114` + sed `'101,106p'` -> `'111,116p'`; **TD-155** test_d73 `:400-408` -> `:422-430` + sed `'202,228p;400,408p'` -> `'223,249p;422,430p'`; **TD-156** test_d73 `:343-351` -> `:365-373`; **TD-159** context_builder `:938` -> `:1141` + sed `'936,940p'` -> `'1139,1143p'`; **TD-160** (closed) context_builder `:868-886` -> `:1069-1087`, repository sed `'217,254p'` -> `'230,254p'`; **TD-161** prompts_pl `:295-313` -> `:301-319`; **TD-163** context_builder `:862-865` -> `:1063-1066`, synthesizer `:594-596` -> `:600-602`; **TD-164** context_builder `:934-963` -> `:1137-1166` + sed `'926,975p'` -> `'1129,1179p'`, `:955` -> `:1158`, `:963` -> `:1166`; **TD-172** context_builder `:506-514` -> `:668-679`, prompts_pl `:210-221` -> `:214-225`, synthesizer `:565-568,594-596,612-627,667,715` -> `:571-574,600-602,618-633,673,721`, test_d76_s2_contract `:362-377` -> `:370-385`; **TD-173** synthesizer `:639-697,739-755` -> `:645-703,745-761`; **TD-176** context_builder `:1018-1066` -> `:1228-1276`, prompts_pl `:112-125,128-148` -> `:116-129,132-152`, example `:145` -> `:149` (manual); **TD-177** context_builder `:85,88` -> `:87,94`, prompts_pl `:191-198` -> `:195-202`; **TD-183** turn `:776-780` -> `:785-789` + sed `'212,226p;774,782p'` -> `'221,235p;783,791p'`, `:212-226` -> `:221-235`; **TD-184** turn `:382` -> `:391`, `:897` -> `:906`; **TD-187** errors `:191-201` -> `:205-215`; **TD-188** writer `:201-215` -> `:202-216` + sed `'198,217p'` -> `'199,218p'`; **TD-192** context_builder `:977-1016` -> `:1181-1226`; **TD-196** prompts_pl `:151-153` -> `:155-157`; **TD-197** test_prompt_manifest `:646` -> `:648`; **TD-216** synthesizer `:319-330` -> `:325-336` + sed `'317,337p'` -> `'323,343p'`, `:325` -> `:331`, `:330` -> `:336`; **TD-217** synthesizer `:64-71,73-82,325` -> `:64-71,73-82,331` + sed `'64,82p;319,337p'` -> `'64,82p;325,343p'`; **TD-218** context_builder `:841-858` -> `:1033-1059`, conditions `:89-97` -> `:89-102` (manual); **TD-221** context_builder `:189-200,663-678` -> manual `:208-217,527-533,667-679,828-852,1063-1066`; **TD-223** test_d64_properties_orchestrator `:38,772-815` -> `:38,783-826`; **TD-233** synthesizer `:700` -> `:706`; **TD-235** context_builder `:340-393` -> `:361-414`; **TD-237** prompts_pl `:360-361` -> `:365-366`; **TD-261** synthesizer `:389,715` -> `:395,721`; **TD-262** writer `:43-44` -> `:44-45`; **TD-267** validators `:240-253,704-730` -> `:242-255,730-756`, gatekeeper `:403-406` -> `:393-396`; **TD-269** synthesizer `:744` -> `:750`; **TD-270** gatekeeper `:254-276` -> `:248-278`; **TD-274** context_builder `:136-146` -> `:142-152`, prompts_pl `:43-47` -> `:43-50` (manual); **TD-276** synthesizer `:392,505-508` -> `:398,511-514`. Pre-D93 refs already beyond the old file length (e.g. TD-059/TD-060/TD-079 pre-D63 `tick_engine`/`turn` numbers) were left untouched as pre-existing stale refs; TD-149 `:351,357` maps to itself (talk line content changed, visit line unchanged).
- Moved the cleanup-D91 review block verbatim from the live register to `docs/engineering/archive/TECH_DEBT-HISTORY.md` and appended this cleanup-D93 review section.
- No `src/`, test, tooling, benchmark, generated artefact, dependency, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md` change was made by the cleaner, and no source deletion/refactor. Cleanup-D93 provides no new approval for any prior candidate.

---

## D94 review (cleanup of merged D94 — archived by cleanup-D95)

Last review: **cleanup of merged D94** on `chore/d94` (post-merge cleanup after the Round D94-R1 feature PASS at `91bd7d8`, merge `23f82b9`, merge record `1855eaf`; current `main` at gate HEAD `37d8a90`, `git merge main` reported `Already up to date.`). The merged D94 diff (`23f82b9^1..23f82b9`, 46 files, +41,246/−919) is the player-as-distinct-speaker gate (owner option B): observer-scoped `:Player` refs (`player:<id> (<claim|nieznajomy>)`, `GRACZ` node line, no true-name leak) with per-observer `CALLS` claims (`submit_player_message(..., introduces_as=...)`, `T27_player_introduce`, writer `player_introduce`), `SPEAK_TO` may target an existing `:Player` with bound-agent co-location (`validators._reference_fields`/`_location_of`, `T2_speak` MATCH, `T26_speak_target_present`, `T23_player_speak.bound_agent_key`), `PYTANIA`/answer closure both ways (`recent_events.cypher`, `context_builder._question_lines`), trust-neutral human speech (`gatekeeper._base_actions`, no `relation_note`), same-tick attribution and `you (alice)` labels (`examples/bridge/server.py`, `examples/society/index.html`, `examples/town2d/index.html`), player commands excluded from adapter dispatch with per-command fault isolation (`tick_engine._dispatch_actions`, `simulation/adapter.AdapterCommandFailures`), plus 5 test files, the D94 manifest/pair/mock-restamp artefacts (`benchmarks/results/**`) and `AUDIT_ANSWERS.md`/`AUDIT_REPORT.md`; no dependency/lockfile, migration, `world/`, `scenarios/`, thesis/DOCX, `benchmarks/harness/`, `tools/` or contract (`TASKS.md`/`BACKLOG.md`/`README.md`) change in the feature diff.

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` -> `Gate: D94`, `Lifecycle: cleanup`, `Branch: chore/d94`, worktree matches, `Contains main: yes`, `Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` -> `343 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d94-mypy .venv/bin/mypy --strict src/socius_engine` -> `Success: no issues found in 116 source files`; clean-env `.venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` -> `2173 passed, 1 skipped in 21.66s` (named loopback skip); `make audit` -> `audit: 0 fail, 0 warn, 12 info` (bench rows `stamped 3067aaf1544166df7c3790f5d7d8070d617a4a6c; only docs/artefacts changed since benchmarks/results/summary.csv`; dead-ref `1709 path-like tokens checked in 33 docs; 26 allowlisted/historical`); `rg`/AST inspection of every D94-added or changed symbol (all live or test-pinned); `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi, so they were not run.

Register work done in this review:

- Closed **TD-265** (player-dialogue ticks degraded, whole-tick adapter dispatch dropped) as **done**: D94-D7 excludes `player:*` actor commands from `adapter.apply_actions` dispatch while keeping them in `TickReport.commands` (`tick_engine.py:644-661`) and makes `AbstractEnvironmentAdapter.apply_actions` per-command fault-isolated with `AdapterCommandFailures` (`simulation/adapter.py:139-155,241-279`); pinned by `tests/unit/test_d94_adapter_isolation.py`, `tests/unit/test_d94_player_speaker.py::test_tick_engine_isolates_one_bad_adapter_command_and_keeps_good_ones` and `tests/integration/test_d94_player_speaker_graph.py::test_engine_player_question_reply_same_tick_attribution_and_dispatch_health`. Row moved verbatim-plus-evidence to the archive closed rows.
- Closed **TD-270** (player-bridged `SPEAK_TO` writes no `relation_note`) as **done** (recorded design decision): D94-D5 made human speech trust-neutral — player speech writes only `player_speak` + optional `player_introduce` (`tick_player.py:170-180`), an Agent `SPEAK_TO` with a Player listener returns only `speak` (`gatekeeper.py:248-257`), `PAY_GOLD` stays Agent-only (`validators.py:886-888`), documented in `API.md` § "Human speech is trust-neutral (D94-D5, closes TD-270)"; pinned by `tests/unit/test_d94_player_speaker.py::test_gatekeeper_player_speak_is_trust_neutral_and_keeps_agent_behaviour` and `tests/integration/test_d94_player_speaker_graph.py::test_player_speech_is_trust_neutral_public_and_private`. Row moved to the archive closed rows.
- Closed **TD-273** (society speech chart counts `player:alice` as a speaker) as **done**: D94-D6 labels a human speaker `you (alice)` in the bridge (`examples/bridge/server.py:991-998,1372`), the society chart (`examples/society/index.html:478-487,1668`) and town2d (`examples/town2d/index.html:672-673`); pinned by `tests/unit/test_d92_demo_truth.py::test_d94_player_speaker_labels_you_alice_in_society_and_town2d`. Row moved to the archive closed rows.
- Moved the architect-appended live-run row **TD-287** into the live table and updated its evidence: the D94 addressability half landed (`SPEAK_TO` may target `player:*`), the bridge still builds `DemoBridge(capture_rejections=False)` with no CLI flag, so it remains `candidate`.
- Registered D94 cleanup candidates (all `candidate`, not changed; approval-queue write denied `EPERM` on `.runtime/approvals/D94.jsonl`): **TD-288** `Writer._player_introduce_params` duplicates `_introduce_params` name/evidence validation; **TD-289** `turn_player._player_keys_in_row` scans row fields (`actor`, comma-split `target`) the actual row shapes never carry; **TD-290** Player-listener early return in `gatekeeper._base_actions` duplicates the `player:` key rule with a `ctx.nodes` label scan; **TD-291** two prompt-ref helpers each combine the `{Agent, Player}` label set with `is_player_key`; **TD-292** `tick_engine._dispatch_actions` copies `tick_ingress._adapter_call` deadline/failure semantics; **TD-293** `examples/society/index.html` `playerActorLabel` maps any `isPlayerActorKey` prefix (`narrator:`/`system:`/…) to `you (...)`; **TD-294** `turn_player._with_player_nodes` untested fail-open/defensive branches; **TD-295** `tick_player` reads `introduces_as` twice (pre- and post-validation).
- Updated D94-affected candidate evidence: **TD-134** (`T23_player_speak` now stamps `bound_agent_key`, `T27_player_introduce` added; `:Player` nodes still minimal), **TD-240** (dispatch call + deadline check moved into `TickEngine._dispatch_actions`), **TD-287** (addressability half landed).
- Refreshed D94-shifted refs in active candidate rows (mechanical delta refresh from `23f82b9^1..23f82b9`; exact old -> new recorded here): **TD-046** validators.py `:64-117,774-799` -> `:64-117,785-810`; **TD-048** tick_engine.py `:68,641` -> `:72,681`; **TD-057** validators.py `:730-772` -> `:741-783`; gatekeeper.py `:381-405` -> `:391-415`; validators.py `:723-765` -> `:734-776`; **TD-062** writer.py `:870` -> `:900`; **TD-063** validators.py `:356-373,604-615` -> `:364-381,612-623`; **TD-074** validators.py `:272-323` -> `:280-331`; validators.py `:272-323,374-407,831-840` -> `:280-331,382-415,842-851`; **TD-075** writer.py `:310-325` -> `:311-326`; **TD-076** validators.py `:327-334,449-455` -> `:335-342,457-463`; turn.py `:772-776` -> `:775-779`; validators.py `:589` -> `:597`; turn.py `:1295-1301` -> `:1298-1304`; turn.py `:1300-1306` -> `:1303-1309`; **TD-077** validators.py `:280-291,305-312` -> `:288-299,313-320`; validators.py `:831,834` -> `:842,845`; **TD-079** turn.py `:372-486` -> `:375-489`; turn.py `:904-1011` -> `:907-1014`; **TD-083** engine.py `:1351-1359` -> `:1363-1371`; **TD-090** engine.py `:1298` -> `:1310`; **TD-094** engine.py `:1461-1466` -> `:1473-1478`; tick_engine.py `:132-137` -> `:136-141`; **TD-107** engine.py `:360-363,1178-1183,1431-1444,1540-1578` -> `:360-363,1190-1195,1443-1456,1552-1590`; **TD-110** engine.py `:293-298,1471-1476` -> `:293-298,1483-1488`; **TD-120** engine.py `:330-339,928-996` -> `:330-339,940-1008`; **TD-121** engine.py `:1252-1259` -> `:1264-1271`; **TD-122** engine.py `:1477-1486` -> `:1489-1498`; **TD-124** engine.py `:530,729` -> `:541,741`; engine.py `:956` -> `:968`; **TD-126** engine.py `:474-608,610-806` -> `:474-620,622-818`; **TD-127** engine.py `:641-688` -> `:653-700`; tick_player.py `:294-319` -> `:310-335`; engine.py `:642-659` -> `:654-671`; tick_engine.py `:1138-1163` -> `:1178-1203`; **TD-128** engine.py `:1062-1075` -> `:1074-1087`; **TD-130** tick_player.py `:221-229` -> `:237-245`; tick_engine.py `:404` -> `:443`; **TD-132** engine.py `:333-339,1036-1046` -> `:333-339,1048-1058`; **TD-133** engine.py `:474-806` -> `:474-818`; tick_engine.py `:312-341` -> `:351-380`; tick_player.py `:93-219,221-420` -> `:93-235,237-436`; **TD-134** ontology.py `:78-92` -> `:79-93`; **TD-152** prompts_pl.py `:25-28,70-73` -> `:25-28,73-76`; **TD-154** gatekeeper.py `:426-428` -> `:436-438`; prompts_pl.py `:330-335` -> `:335-340`; **TD-159** context_builder.py `:1141` -> `:1162`; **TD-161** prompts_pl.py `:301-319` -> `:306-324`; **TD-162** prompts_pl.py `:15-19,42-50` -> `:15-19,42-53`; **TD-163** context_builder.py `:1063-1066` -> `:1084-1087`; **TD-164** context_builder.py `:1137-1166` -> `:1158-1187`; **TD-172** context_builder.py `:668-679` -> `:670-690`; prompts_pl.py `:214-225` -> `:219-230`; **TD-176** context_builder.py `:1228-1276` -> `:1249-1297`; prompts_pl.py `:116-129,132-152` -> `:121-134,137-157`; prompts_pl.py `:149` -> `:154`; context_builder.py `:985-1033` -> `:1006-1054`; **TD-177** prompts_pl.py `:195-202` -> `:200-207`; **TD-183** turn.py `:785-789` -> `:788-792`; turn.py `:221-235` -> `:224-238`; turn.py `:221` -> `:224`; **TD-184** turn.py `:391` -> `:394`; **TD-185** tick_engine.py `:670` -> `:710`; **TD-186** tick_engine.py `:577-582,651-652` -> `:616-621,691-692`; **TD-188** writer.py `:202-216` -> `:203-217`; **TD-189** tick_engine.py `:227-249,343,366,590,602,637` -> `:266-288,382,405,629,641,677`; tick_engine.py `:227-234` -> `:266-273`; **TD-191** tick_engine.py `:195` -> `:234`; **TD-192** context_builder.py `:1181-1226` -> `:1202-1247`; **TD-196** prompts_pl.py `:155-157` -> `:160-162`; **TD-218** context_builder.py `:1033-1059` -> `:1054-1080`; **TD-221** context_builder.py `:208-217,527-533,667-679,828-852,1063-1066` -> `:208-217,527-533,669-690,841-866,1084-1087`; **TD-229** engine.py `:1294-1326` -> `:1306-1338`; **TD-233** ontology.py `:70` -> `:71`; **TD-235** ontology.py `:272` -> `:278`; **TD-237** prompts_pl.py `:365-366` -> `:370-371`; **TD-240** engine.py `:998-1006` -> `:1010-1018`; tick_engine.py `:199` -> `:238`; tick_engine.py `:642` -> `:682`; **TD-251** engine.py `:328,1077` -> `:328,1089`; tick_engine.py `:181-184,583-585` -> `:185-188,622-624`; **TD-254** engine.py `:1150` -> `:1162`; **TD-262** writer.py `:44-45` -> `:45-46`; **TD-267** validators.py `:242-255,730-756` -> `:250-263,741-767`; gatekeeper.py `:393-396` -> `:403-406`; **TD-271** tick_engine.py `:601,749` -> `:640,789`; **TD-274** prompts_pl.py `:43-50` -> `:43-53`; **TD-277** tick_engine.py `:264,682` -> `:303,722`; **TD-278** prompts_pl.py `:336` -> `:341`; prompts_pl.py `:351` -> `:356`; **TD-282** repository.py `:256-260` -> `:267-271`; **TD-283** context_builder.py `:620-623` -> `:622-625`; **TD-284** context_builder.py `:527-533,1063-1066` -> `:527-533,1084-1087`. **TD-134** `T23_player_speak.cypher` `:7-10` -> `:9-14` (range spans the inserted `bound_agent_key` lines; fixed by hand). Rows whose citations were already stale before D94: **TD-076** and **TD-127** were mechanically shifted with the D94 delta (`turn.py:1295-1301` -> `:1298-1304`, `turn.py:1300-1306` -> `:1303-1309`; `tick_engine.py:1138-1163` -> `:1178-1203`) and remain pre-existing stale debt beyond EOF (`turn.py` is 1046 lines, `tick_engine.py` is 761 lines); **TD-274**'s `context_builder.py:142-152` was genuinely unchanged (D94 shifted only `prompts_pl.py:43-50` -> `:43-53`). All are pre-existing debt left unrepaired in this cleanup.
- Removed the cleanup-D93 review block from the live register (already archived verbatim at `docs/engineering/archive/TECH_DEBT-HISTORY.md:2340-2352`) and appended this cleanup-D94 review section.
- No `src/`, test, tooling, benchmark, generated artefact, dependency, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md` change was made by the cleaner, and no source deletion/refactor. Cleanup-D94 provides no new approval for any prior candidate.

---

## D95 review (cleanup of merged D95 — archived by cleanup-D96)

Last review: **cleanup of merged D95** on `chore/d95` (post-merge cleanup after the Round D95-R2 feature PASS at `95c5824`, merge `45a9a67`, merge record `ab0654c`; current `main` at gate HEAD `bb69866`, `git merge main` reported `Already up to date.`). The merged D95 diff (`45a9a67^1..45a9a67`, 43 files, +64,415/−651) is the lower-degradation + dialogue-on-any-action gate: `AgentDecision.dialogue` is legal on any action and commits as one appended public/neutral/trust-free `speak` write via `T2_speak` before the action for `MOVE_TO` (listener = `PAY_GOLD` target or broadcast; next-tick `AGENT_SPEECH` stimulus wakes listener/witnesses), the residual R3/R4/R5 shape repair table, the TD-287 demo-bridge `--capture-rejections`/`--rejection-excerpt-chars` rider with replay-zero preservation, and unambiguous display-name -> key target repair; plus the prompt clause/`API.md`, 10 test files, the D95 manifest/pair/mock-restamp artefacts (`benchmarks/results/**`) and `AUDIT_ANSWERS.md`/`AUDIT_REPORT.md`. No dependency/lockfile, migration, `world/`, `scenarios/`, thesis/DOCX, `benchmarks/harness/`, `tools/` or contract (`TASKS.md`/`BACKLOG.md`/`README.md`) change in the feature diff.

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` -> `Gate: D95`, `Lifecycle: cleanup`, `Branch: chore/d95`, worktree matches, `Contains main: yes`, `Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` -> `346 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d95-mypy .venv/bin/mypy --strict src/socius_engine` -> `Success: no issues found in 116 source files`; clean-env `.venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` -> `2194 passed, 1 skipped in 21.57s` (the named loopback-bind skip); `make audit` -> `audit: 0 fail, 0 warn, 12 info` (bench rows `stamped 60f97af37ed2e4366cac2cb7ea8d55dd16a6ff4d; only docs/artefacts changed since benchmarks/results/summary.csv`; dead-ref `1724 path-like tokens checked in 33 docs; 26 allowlisted/historical`); `bash automation/workflow/check-role-scope.sh cleaner main` -> `check-role-scope: OK`; `git diff --check` clean. `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi, so they were not run; `rg`/AST inspection of every D95-added or changed symbol was used instead. All D95 production additions are live or test-pinned (`AgentTurnReport` properties / `TurnDiagnostics` fields feed reports/tests; `resolve_display_target`/`_repair_target_display_name`/`_with_visible_agent_keys` feed the target repair and tests; `_base_actions`/`_dialogue_speech_write`/`_action_writes` and `TurnResult.appended_speech` feed the commit/stimulus/report paths; `repair_residual_shapes` feeds the turn loop; `_apply_capture_settings` and the bridge fields feed health/CLI/replay). No dead D95 import, unused private helper or dead D95 test was found beyond the recorded candidates. The approval-queue write is unavailable in this worktree (`test -w .runtime/approvals` -> not writable; `node automation/workflow/approvals.mjs request --role cleaner --blocking ...` -> `Error: EPERM: operation not permitted, open '/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D95.jsonl'`), so no ambiguous deletion/refactor was made.

Register work done in this review:

- Closed **TD-266** (systematic S1 `dialogue requires action SPEAK_TO` schema failure class; `payload_excerpt: null` on schema rejections) as **done**: D95-D2 legalises decision-level `dialogue` on any action and commits it as the appended `speak` write (`gatekeeper.py:180-233`), D95-D3.1 adds the residual R3/R4/R5 repairs (`turn_envelope.py:344-383`) and D95-D3.2 exposes bridge rejection capture; the recorded pair degraded turns 3.28 % -> 0.19 % and the `E_SCHEMA_TYPE` dialogue class 96/15 -> 0/0 (`AUDIT_REPORT.md` A5), pinned by `tests/unit/test_d95_dialogue_any_action.py:273,412` and `tests/unit/test_d95_bridge_rejections.py:31,137`. Row removed from the live table and moved to `docs/engineering/archive/TECH_DEBT-HISTORY.md` closed rows in ID order.
- Closed **TD-287** (demo bridge exposed no `--capture-rejections` flag so live traces kept `payload_excerpt: null`) as **done**: D95-D3.2 adds `capture_rejections`/`rejection_excerpt_chars` to `DemoBridge` and `/api/health`, CLI `--capture-rejections` (default off) and `--rejection-excerpt-chars` (0..8192), shared `_apply_capture_settings` on live and replay with explicit-zero preservation; pinned by `tests/unit/test_d95_bridge_rejections.py:31,45,80,137,185`. Row moved to the archive closed rows in ID order.
- Registered D95 cleanup candidates (all `candidate`, not changed; approval-queue write denied `EPERM` on `.runtime/approvals/D95.jsonl`): **TD-296** unreachable `names.get(f"a:{norm}")` lookup in D95 `ContextBuilder.resolve_display_target` (same pattern as TD-283); **TD-297** third near-identical participant-read/stimulus block in `_ingest_speech_stimuli`; **TD-298** duplicated `appended_speech` comprehension in `turn.py`'s two report builders; **TD-299** duplicated `0..8192` excerpt bounds check + defensive `getattr` in `examples/bridge/server.py`; **TD-300** D95's inline `a:/l:/i:/t:` prefix strip and `"decyzja"` rationale fallback duplicate existing normalisers/fallbacks.
- Updated D95-affected candidate evidence: **TD-063** and **TD-139** now point at `gatekeeper._action_writes` (D95 split the old `_base_actions` body into `_action_writes` with `_base_actions` as the dialogue-appending wrapper); **TD-074** notes D95-D2.4 added the `/dialogue` pointer branch (`validators.py:344-346`), so the residual is the `action.dialogue` scan gap only; **TD-283** cross-references its new `resolve_display_target` twin (TD-296); **TD-278** `__all__` entry corrected from the pre-existing off-by-5 `:380` to `:390`; **TD-079** `raw_intent`/`resolved_action` pair refs corrected to the current `turn.py:459-460,518-519`; **TD-192**/**TD-218** stale sed ranges corrected to the current `context_builder.py` blocks.
- Refreshed D95-shifted refs in active candidate rows (mechanical delta refresh from `45a9a67^1..45a9a67`; exact old -> new recorded here): **TD-045** gatekeeper.py `:138,142,154-162` -> `:140,144,156-164`, `:544-551,564,579` -> `:602-609,622,649`; **TD-046** validators.py `:64-117,785-810` -> `:64-117,803-828`, gatekeeper.py `:116-123` -> `:118-125`; **TD-057** validators.py `:741-783` -> `:759-801`, `:734-776` -> `:752-794`, gatekeeper.py `:391-415` -> `:449-473`; **TD-062** writer.py `:900` -> `:903` + sed `'863,873p'` -> `'866,876p'`; **TD-063** validators.py `:364-381,612-623` -> `:380-397,628-639`, gatekeeper.py `:178-196` -> `:236-254` + sed validators `'356,373p;604,615p'` -> `'372,389p;620,631p'`, gatekeeper `'178,196p'` -> `'236,254p'`; **TD-074** validators.py `:280-331` -> `:280-347`, `:319-322` -> `:340-342`, `:280-331,382-415,842-851` -> `:280-347,398-431,860-869`, `_decision_text` `:272-293` -> `:280-301`, `decision.dialogue` `:275-276` -> `:284`, intent `:280-291,305-312` -> `:288-299,326-333`, pre-check `:374-407` -> `:390-423`; **TD-076** validators.py `:335-342,457-463` -> `:351-358,473-479`, `:448-454` -> `:464-470`, `:354` -> `:370`, turn.py `:775-779` -> `:843-847`, `:773-775` -> `:841-843`, validators.py `:597` -> `:613`; **TD-077** validators.py `:288-299,313-320` -> `:288-299,326-333`, `:842,845` -> `:860,863`, `:580-599` -> `:596-615`, `:374-407` -> `:390-423`; **TD-079** turn.py `:375-489` -> `:419-537`, `:412-413,471-472` -> `:459-460,518-519`, `:898-1043` -> `:968-1121`; **TD-095** tick_turns.py `:191-209` -> `:242-260` + sed `'191,209p'` -> `'242,260p'`; **TD-124** decision.py `:484` -> `:498` + sed `'480,505p'` -> `'494,519p'`; **TD-139** gatekeeper.py `:178` -> `:236` + sed `'176,182p'` -> `'236,242p'`; **TD-148** tick_turns.py `:187` -> `:195` + sed `'182,190p'` -> `'190,198p'`; **TD-152** prompts_pl.py `:25-28,73-76` -> `:25-28,76-79`; **TD-154** gatekeeper.py `:436-438` -> `:494-496` + sed `'426,445p'` -> `'484,503p'`, prompts_pl.py `:335-340` -> `:340-345` + sed `'330,336p'` -> `'335,341p'`; **TD-159** context_builder.py `:1162` -> `:1213` + sed `'1139,1143p'` -> `'1211,1216p'`, turn.py `:185-195` -> `:187-197` + sed `'183,195p'` -> `'185,197p'`; **TD-161** prompts_pl.py `:306-324` -> `:311-329`; **TD-162** prompts_pl.py `:15-19,42-53` -> `:15-19,44-55`; **TD-163** context_builder.py `:1084-1087` -> `:1135-1138` + sed `'1063,1066p'` -> `'1135,1138p'`; **TD-164** context_builder.py `:1158-1187` -> `:1209-1238`, `:1158,:1166` -> `:1209,:1217`, sed `'1129,1179p'` -> `'1180,1230p'`; **TD-172** context_builder.py `:670-690` -> `:721-741`, prompts_pl.py `:219-230` -> `:224-235`; **TD-173** decision.py `:685` -> `:699`; **TD-176** context_builder.py `:1249-1297` -> `:1300-1348`, prompts_pl.py `:121-134,137-157` -> `:126-139,142-162`, `:154` -> `:159`, decision.py `:680` -> `:694`; **TD-177** prompts_pl.py `:200-207` -> `:205-212` + sed `'189,200p'` -> `'205,212p'`; **TD-183** turn.py `:788-792` -> `:856-860`, `:224-238` -> `:226-241`, `:224` -> `:226` + sed `'221,235p;783,791p'` -> `'223,237p;851,859p'`; **TD-185** decision.py `:591-595` -> `:605-609`, tick_engine.py `:710` -> `:711` + sed `'667,673p'` -> `'668,674p'`; **TD-186** tick_engine.py `:616-621,691-692` -> `:616-621,692-693` + sed `'575,582p;651,653p'` -> `'575,582p;652,654p'`; **TD-189** tick_engine.py `:266-288,382,405,629,641,677` -> `:266-288,382,405,630,642,678`; **TD-192** context_builder.py `:1202-1247` -> `:1253-1298` + sed `'977,1016p'` -> `'1253,1298p'`; **TD-196** prompts_pl.py `:160-162` -> `:165-167` + sed `'149,154p'` -> `'165,167p'`; **TD-197** turn.py `:113-117` -> `:115-119` + sed `'113,118p'` -> `'115,120p'`; **TD-218** context_builder.py `:1054-1080` -> `:1105-1131` + sed `'841,858p'` -> `'1105,1131p'`; **TD-221** context_builder.py `:208-217,527-533,669-690,841-866,1084-1087` -> `:208-217,527-533,720-741,892-917,1135-1138`, `_agent_ref` `:667-679` -> `:721-741`, `_strip_agent_handle` `:1063-1066` -> `:1136-1138`, sed `'208,217p;527,533p;667,679p;828,852p;1063,1066p'` -> `'208,217p;527,533p;721,741p;879,903p;1136,1138p'`; **TD-223** test_d64_properties_orchestrator.py `:38,783-826` -> `:38,818-861`; **TD-240** tick_engine.py `:682` -> `:683` + sed `639,649p` -> `640,650p`; **TD-250** bridge/server.py `:155-175,1904-1918` -> `:155-175,1914-1943`; **TD-267** validators.py `:250-263,741-767` -> `:250-263,759-785`, gatekeeper.py `:403-406` -> `:461-464`; **TD-271** tick_engine.py `:640,789` -> `:641,790`, corrected to `:641,761` after the audit (`:790` was already beyond EOF at 762 lines; `:641` is the commit-stage seal and `:761` is the end-of-tick trace-report write); **TD-274** prompts_pl.py `:43-53` -> `:45-55`; **TD-278** prompts_pl.py `:341` -> `:346`, `__all__` `:380` -> `:390` (corrected stale pre-D95 off-by-5), `:356` -> `:361`, sed `'334,338p;374,384p'` -> `'340,346p;380,390p'`; **TD-279** gatekeeper.py `:116-135` -> `:118-137`, callers `:218-220,320,358,377` -> `:276-278,378,416,435` + sed `'116,136p'` -> `'118,138p'`; **TD-283** context_builder.py `:622-625` -> `:673-676` + sed `'560-600p;610-626p'` -> `'560-600p;661-677p'`; **TD-284** context_builder.py `:527-533,1084-1087` -> `:527-533,1135-1138`; **TD-288** writer.py `:579-595,598-625` -> `:582-598,601-628` + sed `579,625p` -> `582,628p`; **TD-289** turn.py `:190-197` -> `:192-199` + sed `186,197p` -> `188,199p`; **TD-290** gatekeeper.py `:248-257` -> `:306-315` + sed `245,258p` -> `303,316p`; **TD-291** context_builder.py `:738-740,841-866` -> `:789-791,892-917` + sed `730,745p;841,866p` -> `781,796p;892,917p`. Historical `Dxx-shifted from` chains were left as recorded; pre-existing stale beyond-EOF refs in TD-076/TD-127 remain unrepaired as noted by cleanup-D94 (now `turn.py` is 1124 lines, `tick_engine.py` is 762 lines).
- Live table: **204 rows** = **199 `candidate`** + 3 `closed-by-note` + 2 `done`; archive closed rows **90** (was 88; TD-266/TD-287 added). Moved the cleanup-D94 review block verbatim from the live register to `docs/engineering/archive/TECH_DEBT-HISTORY.md` and appended this cleanup-D95 review section.
- No `src/`, test, tooling, benchmark, generated artefact, dependency, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md` change was made by the cleaner, and no source deletion/refactor. Cleanup-D95 provides no new approval for any prior candidate.

---

## D96 review (cleanup of merged D96 — archived by cleanup-D97)

Last review: **cleanup of merged D96** on `chore/d96` (post-merge cleanup after the Round D96-R2 feature PASS at `11264e8`, merge `bd41147`, merge record `b91918e`; current `main` at gate HEAD `524c9ed`, `git merge main` reported `Already up to date.`). The merged D96 diff (`bd41147^1..bd41147`, 25 files, +2183/−659) is the calendar/clock/day-night-cycle gate: pure derived helpers and `ClockConfig`/`ClockView`/`clock_for` in `domain/day_clock.py`, validated `days_per_year`/`night_start_hour`/`night_end_hour` settings/env/`.env`/CLI/factory/session/rewind plumbing (`config/settings.py`, `api/engine.py`, `cli/commands/run.py`, `orchestrator/tick_engine.py`), digest-excluded `TickReport` clock fields and `WorldStateSnapshot` clock fields (`domain/decision.py`, `api/view.py`), 13 `api.__all__` exports and `API.md` docs, plus 6 test files (new `tests/unit/test_d96_calendar.py`), the manifest pair and mock-restamp artefacts (`benchmarks/results/**`), and `AUDIT_ANSWERS.md`/`AUDIT_REPORT.md`. No dependency/lockfile, migration, `world/`, `scenarios/`, thesis/DOCX, `benchmarks/harness/`, `tools/` or contract (`TASKS.md`/`BACKLOG.md`/`README.md`) change in the feature diff.

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` -> `Gate: D96`, `Lifecycle: cleanup`, `Branch: chore/d96`, worktree `.worktrees/chore-d96`, `Contains main: yes`, `Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` -> `347 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d96-mypy .venv/bin/mypy --strict src/socius_engine` -> `Success: no issues found in 116 source files`; clean-env `.venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` -> `2306 passed, 1 skipped in 22.28s` (the named loopback-bind skip); `make audit` -> `audit: 0 fail, 0 warn, 12 info` (bench rows `stamped 08bc4f52b6e81cb4059f335029df3704c02c78df; benchmark-neutral cleanup since (tests/imports/deletions) benchmarks/results/{summary,ablations/summary}.csv`; dead-ref `1761 path-like tokens checked in 33 docs; 26 allowlisted/historical`; gate-status `137 closed gates`); `bash automation/workflow/check-role-scope.sh cleaner main` -> `check-role-scope: OK (cleaner, base=main)`; `git diff --check` clean. `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi, so they were not run; `rg`/AST inspection of every D96-added or changed symbol was used instead. All D96 production additions are live or test-pinned (helpers/`ClockConfig`/`ClockView`/`clock_for` feed `TickEngine`/`WorldStateSnapshot`/exports/tests; settings env decoding and validators feed setup; `create_engine`/CLI/session/rewind validation is pinned; all eight clock fields are populated in reports/snapshots and pinned by `test_d96_calendar.py` and the digest test). No dead D96 import, unused private helper or dead D96 test was found beyond the recorded candidates. The approval-queue write is unavailable in this worktree (`test -w .runtime/approvals` -> not writable; `node automation/workflow/approvals.mjs request --role cleaner --blocking ...` -> `Error: EPERM: operation not permitted, open '/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D96.jsonl'`), so no ambiguous deletion/refactor was made.

Register work done in this review:

- Registered D96 cleanup candidates (all `candidate`, not changed; approval-queue write denied `EPERM` on `.runtime/approvals/D96.jsonl`): **TD-301** `Settings` literal clock defaults duplicate `day_clock` constants; **TD-302** three-layer calendar/night validation across Settings/factory/CLI/`TickEngine`; **TD-303** `WorldStateSnapshot` clock defaults + `TraceView.world_state()` default-calendar fallback when `clock_config` is omitted; **TD-304** `clock_for` re-validates/recomputes per helper instead of a single pass over the validated `ClockConfig`; **TD-305** the eight clock fields and comments mirrored across `ClockView`/`TickReport`/`WorldStateSnapshot` and mapping sites.
- Updated D96-affected candidate evidence: **TD-105** now documents the D96 rename/generalisation to `_IntEnvSource`/`_IntDotEnvSource` for all four integer clock fields (duplicated `prepare_field_value` and private `_init_state` forwarding remain); **TD-107** notes the D96 `ClockConfig`/`ClockView`/`clock_for` partial centralisation; **TD-048**, **TD-149**, **TD-220**, **TD-280** `day_clock.py` line refs refreshed (including bare clause refs `:70`/`:351`/`:357`/`:255,264,269`/`:170-171`); **TD-240** deadline-check bare ref `:213-216` -> `:234-237` and its stale `sed` evidence refs corrected to current `step`/`run_tick` and commit/dispatch blocks (`1039-1050`, `661-671`).
- Refreshed D96-shifted refs in active candidate rows (mechanical delta refresh from `bd41147^1..bd41147`; exact old -> new recorded here): **TD-048** `day_clock.py` `:70,387` -> `:104,627`; **TD-083** engine.py `:1363-1371` -> `:1408-1416` + sed `'1351,1359p'` -> `'1396,1404p'`; **TD-090** engine.py `:1310` -> `:1355`, sed `'1294,1307p'` -> corrected `'1342,1359p'` (covers the rewind guard), bare `:276`/`:321` -> `:285`/`:330`; **TD-093** engine.py `:208-225` -> `:217-234` + sed; **TD-094** engine.py `:1473-1478` -> `:1534-1539` + sed `'1457,1467p'` -> `'1518,1528p'`, tick_engine.py `:136-141` -> `:157-162` + sed `'130,138p'` -> `'137,159p'`; **TD-105** settings.py `:26-101,180-204` -> `:38-114,214-238` + sed, test ref corrected to `:314-334`; **TD-107** day_clock.py `:102-152,261` -> `:179-392,501`, engine.py `:360-363,1190-1195,1443-1456,1552-1590` -> `:369-372,1222-1240,1488-1517,1613-1651`, run.py `:79-99,162-195` -> `:83-120,198-231`; **TD-110** engine.py `:293-298,1483-1488` -> `:302-307,1544-1549` + sed; **TD-111** view.py `:256-262` -> `:273-279` + sed `'227,263p'` -> `'244,280p'`; **TD-112** view.py `:164-170` -> `:181-187`; **TD-117** API.md `:401-411` -> `:476-486`; **TD-118** view.py `:275-305` -> `:292-336` + sed; **TD-119** API.md `:265-284` -> `:267-286`; **TD-120** engine.py `:330-339,940-1008` -> `:339-348,969-1037` + sed `'330,339p;928,996p'` -> `'339,348p;957,1025p'`; **TD-121** engine.py `:1264-1271` -> `:1309-1316`, view.py `:181-207` -> `:198-224`; **TD-122** engine.py `:1489-1498` -> `:1550-1559`, API.md `:287-289` -> `:289-291`; **TD-123** API.md `:329-335` -> `:401-407`; **TD-124** engine.py `:541,741` -> `:570,770`, `:968` -> `:997`, API.md `:503-506` -> `:578-581` + sed `'501,510p'` -> `'576,585p'`; **TD-125** engine.py `:421-472` -> `:450-501` + sed `'421,473p'` -> `'450,502p'`; **TD-126** engine.py `:474-620,622-818` -> `:503-649,651-847` + sed `'474,806p'` -> `'503,835p'`; **TD-127** engine.py `:653-700` -> `:682-729`, bare `:660-678`/`:679-688` -> `:689-707`/`:708-717`, sed `'641,689p'` -> `'670,718p'`; **TD-128** engine.py `:1074-1087` -> `:1103-1116` + sed `'1045,1079p'` -> `'1074,1108p'`; **TD-130** tick_engine.py `:443` -> `:464`; **TD-132** engine.py `:333-339,1048-1058` -> `:342-348,1077-1087` + sed `'330,340p;1035,1047p'` -> `'339,349p;1064,1076p'`; **TD-133** engine.py `:474-818` -> `:503-847`, tick_engine.py `:351-380` -> `:372-401`, API.md `:507-510` -> `:582-585`; **TD-138** API.md `:579-581` -> `:654-656` + sed `'569,585p'` -> `'644,660p'`; **TD-149** day_clock.py `:351,357` -> `:591,597` + sed `'345,360p'` -> `'585,600p'`; **TD-166**/**TD-170** settings.py `:158` -> `:171`; **TD-173** decision.py `:699` -> `:726`; **TD-176** decision.py `:694` -> `:721`; **TD-185** decision.py `:605-609` -> `:623-627`, tick_engine.py `:711` -> `:741` + sed `'668,674p'` -> `'689,695p'`; **TD-186** tick_engine.py `:616-621,692-693` -> `:637-642,722-723` + sed `'575,582p;652,654p'` -> `'596,603p;673,675p'`; **TD-189** tick_engine.py `:266-288,382,405,630,642,678` -> `:287-309,403,426,651,663,699`, `:266-273` -> `:287-294`, sed `'227,249p'` -> `'248,270p'`; **TD-191** tick_engine.py `:234` -> `:255` + sed `'195,209p'` -> `'216,230p'`; **TD-220** day_clock.py `:202-238` -> `:442-478` + sed; **TD-229** engine.py `:1306-1338` -> `:1351-1383`; **TD-233** decision.py `:130,688` -> `:130,715`; **TD-234** settings.py `:152,159,181-183` -> `:165,172,215-217`; **TD-240** engine.py `:1010-1018` -> `:1039-1047`, tick_engine.py `:238` -> `:259`, `:683` -> `:705`, `:199-232` -> `:220-253`; **TD-251** engine.py `:328,1089` -> `:337,1118`, tick_engine.py `:185-188,622-624` -> `:206-209,643-645`; **TD-254** engine.py `:1162` -> `:1194`; **TD-261** decision.py `:680` -> `:707`; **TD-271** tick_engine.py `:641,761` -> `:662,791`; **TD-277** tick_engine.py `:303,722` -> `:324,752`; **TD-280** day_clock.py `:165-177,251-271` -> `:405-417,491-511`, bare `:351`/`:255,264,269`/`:170-171` -> `:591`/`:495,504,509`/`:410-411`; **TD-292** tick_engine.py `:199-232` -> `:220-253` + sed `'199,232p'` -> `'220,253p'`; **TD-299** settings.py `:163` -> `:176`. Historical `Dxx-shifted from` chains were left as recorded; the pre-existing stale beyond-EOF refs in TD-127 (`tick_engine.py:1178-1203`) remain unrepaired (`tick_engine.py` is now 792 lines).
- Live table: **209 rows** = **204 `candidate`** + 3 `closed-by-note` + 2 `done`; archive closed rows **90**. Moved the cleanup-D95 review block verbatim from the live register to `docs/engineering/archive/TECH_DEBT-HISTORY.md` and appended this cleanup-D96 review section.
- No `src/`, test, tooling, benchmark, generated artefact, dependency, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md` change was made by the cleaner, and no source deletion/refactor. Cleanup-D96 provides no new approval for any prior candidate.

---

## D97 review (cleanup of merged D97)

Last review: **cleanup of merged D97** on `chore/d97` (post-merge cleanup after the Round D97-R2 feature PASS at `b0ac82e`, merge `e29cfa2`, merge record `0099b44`; current `main` at gate HEAD `4bd2243`, `git merge main` reported `Already up to date.`). The merged D97 diff (`e29cfa2^1..e29cfa2`, 52 files, +9915/−757) is the age, gender and life-stage gate: closed `Gender` enum + required `birth_tick` on `AgentSeed`/`Agent`/seed template, worldgen third RNG stream + regenerated `scenarios/scale-20.json`, demo fixture lifecycle values, derived age/stage rendering in the day header (`godzina`/`noc`) and `AGENT` line (`plec`/`wiek`/`etap`), pure circadian energy rule, `C16_agent_lifecycle`/`INV-17`, the manifest `pair_required` pair + mock re-stamp (`benchmarks/results/**`), tests, and `AUDIT_ANSWERS.md`/`AUDIT_REPORT.md`. No dependency/lockfile, migration, `examples/`, thesis/DOCX, `benchmarks/harness/`, `tools/` or contract (`TASKS.md`/`BACKLOG.md`/`README.md`) change in the feature diff.

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` -> `Gate: D97`, `Lifecycle: cleanup`, `Branch: chore/d97`, worktree `.worktrees/chore-d97`, `Contains main: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` -> `350 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d97-mypy .venv/bin/mypy --strict src/socius_engine` -> `Success: no issues found in 116 source files`; clean-env `.venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` -> `2338 passed, 1 skipped in 29.45s` (the named loopback-bind skip); `make audit` -> `audit: 0 fail, 0 warn, 12 info` (both bench rows `stamped f47806b5d3134c741ff6a99b1b92fc5d0fbb6ada; only docs/artefacts changed since benchmarks/results/{summary,ablations/summary}.csv`; dead-ref `1819 path-like tokens checked in 33 docs; 26 allowlisted/historical`; gate-status `README gate-status block matches 140 closed gates`); `bash automation/workflow/check-role-scope.sh cleaner main` -> `check-role-scope: OK (cleaner, base=main)`; `git diff --check` clean after trimming the archive EOF newline. `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi, so they were not run; `rg`/AST inspection of every D97-added or changed symbol was used instead. All D97 production additions are live or test-pinned (the `Gender` enum/model fields/seed template feed seeding, C16 and prompt rendering; `age_days` negative-birth support, `life_stage_for`, `hour_of_day`/`is_night` feed header/AGENT rendering; `is_night` feeds `character_tick`; `_LIFECYCLE_STREAM_SALT` and lifecycle draws feed worldgen/fixture pins; C16 registration feeds `CHECK_QUERIES`/`RULES`/`CHECKS`). No dead D97 import, unused private helper or dead D97 test was found beyond the recorded candidates. The approval-queue write is unavailable in this worktree (`test -w .runtime/approvals` -> not writable; `node automation/workflow/approvals.mjs request --role cleaner --blocking ...` -> `Error: EPERM: operation not permitted, open '/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D97.jsonl'`), so no ambiguous deletion/refactor was made.

Register work done in this review:

- Registered D97 cleanup candidates (all `candidate`, not changed; approval-queue write denied `EPERM` on `.runtime/approvals/D97.jsonl`): **TD-307** duplicated `birth_tick` bool/int validator in `models.py`/`ontology.py`/`day_clock.age_days`; **TD-308** worldgen generates `birth_tick` against the default 20/20 clock while rendering uses configured clock values; **TD-309** new `ContextBuilder.days_per_year`/`night_start_hour`/`night_end_hour` properties are test-pinned only; **TD-310** D97 unit tests pin `_NODE_TEMPLATES` / C16 query source text rather than behaviour.
- Updated D97-affected candidate evidence/prose: **TD-107** notes D97 threads the calendar/night-window values through `ContextBuilder` too and refreshes the clock refs; **TD-302** adds the D97 `ContextBuilder.__init__` validation layer and refs; **TD-105** test range refreshed; **TD-048**/**TD-060**/**TD-064**/**TD-103**/**TD-106**/**TD-108**/**TD-125**/**TD-127**/**TD-134**/**TD-149**/**TD-150**/**TD-153**/**TD-159**/**TD-163**/**TD-164**/**TD-172**/**TD-176**/**TD-177**/**TD-192**/**TD-218**/**TD-220**/**TD-221**/**TD-233**/**TD-235**/**TD-274**/**TD-280**/**TD-283**/**TD-284**/**TD-291**/**TD-296**/**TD-300**/**TD-304**/**TD-305** shifted refs refreshed from `e29cfa2^1..e29cfa2` (exact old -> new in the diff/commit). Also refreshed the stale D96-missed bare TD-280 refs (`:351` -> `:597`, docstring `:410-411` -> `:416-417`, copies `:495,504,509` -> `:501,510,515`).
- Corrected pre-existing stale `API.md` line refs in **TD-117**/**TD-119**/**TD-122**/**TD-123**/**TD-124**/**TD-133**/**TD-138** to the current post-edit sections (earlier citations pointed at unrelated lines after D58/D59/D94/D95/D96 doc growth; see the diff for exact old -> new).
- `docs/engineering/API.md:364-366`: replaced the stale D96 sentence "No prompt text changed (the rendered `DZIEN` line stays day + phase only)" with the D97-accurate note that D97 later extended `DZIEN` with `godzina`/`noc` and the `AGENT` line with `plec`/`wiek`/`etap` (explicitly assigned to cleanup by the D97-R2 audit).
- Moved the cleanup-D96 review block verbatim from the live register to `docs/engineering/archive/TECH_DEBT-HISTORY.md` and appended this cleanup-D97 review section.
- Live table: **214 rows** = **209 `candidate`** + 3 `closed-by-note` + 2 `done`; archive closed rows **90** (unchanged).
- No `src/` or test deletion/refactor, no generated-artefact, dependency, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md` change was made by the cleaner. Cleanup-D97 provides no new approval for any prior candidate.

---

## D98 review (cleanup of merged D98)

Last review: **cleanup of merged D98** on `chore/d98` (post-merge cleanup after the Round D98-R1 feature PASS at `f99e3e4`, merge `f559a6d`, merge record `60f022b`; current `main` at gate HEAD `c3707f4`, `git merge main` reported `Already up to date.`). The merged D98 diff (`f559a6d^1..f559a6d`, 37 files, +2536/−660) is the old-age death and memory gate: pure `domain/mortality.py::old_age_death` (monotonic `HAZARD_TABLE`, elder-only, day-boundary, keyed on `(seed, day, agent_key)`), `Agent.died_tick`, `EventKind.DEATH`, `E_AGENT_DEAD`, `WriteActionKind` `"death"`, the single engine-driven `T28_death.cypher` commit (`status='dead'`/`died_tick`/`gold=0`, location resolution, closed `LOCATED_IN`, five journey props cleared, witnessed `death` Event `source='system'`, `OWNS` closed + items relocated PUBLIC, co-located living-adult heir else task failed, `KNOWS`/`CALLS` kept), `orchestrator/tick_deaths.py` pass in the arrival-pass slot, static-roster `_living_agents()` exclusions (scheduler/routine/character/planner/S2/player wake/activation signals), validator actor+target refusals + writer backstop + bound-player receipt, `C17_agent_death`/`C18_agent_dead_tasks`, mock re-stamp (`benchmarks/results/**`), tests, and `AUDIT_ANSWERS.md`/`AUDIT_REPORT.md`. No dependency/lockfile, migration, `examples/`, thesis/DOCX, `benchmarks/harness/`, `tools/` or contract (`TASKS.md`/`BACKLOG.md`/`README.md`) change in the feature diff.

Deterministic review in this chore worktree: `bash automation/workflow/gate-root.sh --status` -> `Gate: D98`, `Lifecycle: cleanup`, `Branch: chore/d98`, worktree `.worktrees/chore-d98`, `Contains main: yes`, `Clean: yes`; `.venv/bin/ruff check .` -> `All checks passed!`; `.venv/bin/ruff format --check .` -> `354 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d98-mypy .venv/bin/mypy --strict src/socius_engine` -> `Success: no issues found in 118 source files`; clean-env `.venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` -> `2354 passed, 1 skipped in 29.99s` (the named loopback-bind skip); `make audit` -> `audit: 0 fail, 0 warn, 12 info` (both bench rows `stamped 75572f83870756902475a7c04897949f7946b391; only docs/artefacts changed since benchmarks/results/{summary,ablations/summary}.csv`; dead-ref `1842 path-like tokens checked in 33 docs; 26 allowlisted/historical`; gate-status `README gate-status block matches 142 closed gates`); `git diff --check` clean. `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi, so they were not run; `rg`/AST inspection of every D98-added or changed symbol was used instead. All D98 production additions are live or test-pinned (`old_age_death`/`HAZARD_TABLE` feed `tick_deaths` and tests; `died_tick`/`EventKind.DEATH`/`E_AGENT_DEAD`/`WriteActionKind` `"death"` feed models/errors/writer/validator/receipts; `T28_death` + `_death_params` + `_guard_agent_alive` feed the death commit/backstop; `C17`/`C18` feed `CHECK_QUERIES`/`CHECKS`/`RULES`; `DEATH_TURN_NAMESPACE`/`DEATH_LEASE_OWNER` feed the death pass and public re-exports; `_living_agents`/`_dead_agents` feed exclusions). No dead D98 import, unused private helper or dead D98 test was found beyond the recorded candidates. The approval-queue write is unavailable in this worktree (`test -w .runtime/approvals` -> not writable; `node automation/workflow/approvals.mjs request --role cleaner --blocking ...` -> `Error: EPERM: operation not permitted, open '/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D98.jsonl'`), so no ambiguous deletion/refactor was made.

Register work done in this review:

- Registered D98 cleanup candidates (all `candidate`, not changed; approval-queue write denied `EPERM` on `.runtime/approvals/D98.jsonl`): **TD-311** tautological self-comparison assertion in `tests/unit/test_d98_old_age_death.py:147`; **TD-312** C17/C18 Cypher source-text assertions in `test_d98_old_age_death.py:522-537` (same class as TD-099/TD-310); **TD-313** `Writer._death_params` duplicate death-summary default and untested default/validation branches; **TD-314** defensive dead-status skip inside `_character_tick` after `_living_agents()`.
- Updated D98-affected candidate evidence: **TD-060** now records the D98 sixth `_death_gatekeeper` helper (`tick_deaths.py:152-159`) and refreshed five helpers' refs; **TD-307** now records the D98 `Agent._died_tick` bool/int validator duplicate (`models.py:110-117`).
- Refreshed D98-shifted refs in active candidate rows (mechanical delta refresh from `f559a6d^1..f559a6d`; exact old -> new recorded here): **TD-046** validators `:803-828` -> `:838-863`; **TD-048** tick_constants `:41` -> `:47`, tick_world `:483` -> `:486`; **TD-057** validators `:759-801` -> `:794-836`, evidence `:752-794` -> `:787-829`; **TD-060** tick_player `:81-91` -> `:82-92`, tick_world `:277-284,497-504` -> `:280-287,500-507` (first helper `:124-131` and tick_arrivals `:171-178` unchanged), sixth helper `tick_deaths.py:152-159` added; **TD-062** writer `:903` -> `:1006` + sed `'999,1009p'`; **TD-063** validators `:380-397,628-639` -> `:395-412,654-665` + sed; **TD-074** validators `:280-347` -> `:295-362` (`_decision_text` `:295-316`, `decision.dialogue` `:299`, pointer `:355-357`, `/dialogue` `:359-361`, intent branches `:303-314,341-348`, pre-check `:405-438`), combined `:280-347,398-431,860-869` -> `:295-362,413-446,895-904`; **TD-075** writer `:311-326`/loop `:317` -> `:358-366`/loop `:362`; **TD-076** validators `:351-358,473-479` -> `:366-373,488-494`, populated `:464-470` -> `:488-494`, `raw_dict` `:370` -> `:385`, `:613` -> `:628`; **TD-077** validators `:288-299,326-333` -> `:303-314,341-348`, calls `:860,863` -> `:895,898`, pre-resolution `:596-615` -> `:611-630`, leak check `:390-423` -> `:405-438`; **TD-094** tick_engine `:157-162` -> `:164-169` + sed `'157,169p'`; **TD-103** tick_constants `:34` -> `:40` + sed `'38,42p'`; **TD-106** tick_constants `:35` -> `:41` + sed `'37,42p'`; **TD-127** tick_player `:310-335` -> `:311-336` + sed `'294,321p'`; **TD-129** tick_player `:68-79` -> `:69-80`, import use `:379` -> `:380` + sed `'69,80p;28,32p;376,382p'`, validators sed `'206,261p'` -> `'200,276p'`; **TD-130** tick_player `:237-245` -> `:238-246` + sed `'222,231p'`, tick_engine call `:464` -> `:477`; **TD-133** tick_engine `:372-401` -> `:386-415`, tick_player `:93-235,237-436` -> `:94-236,238-437`; **TD-185** tick_engine `:741` -> `:754` + sed `'748,756p'`; **TD-186** tick_engine `:637-642,722-723` -> `:650-655,735-736` + sed `'648,656p;733,737p'`; **TD-187** errors `:205-215` -> `:210-220`; **TD-188** writer `:203-217` -> `:213-227` + sed `'209,228p'`; **TD-189** tick_engine `:287-309,403,426,651,663,699` -> `:297-319,417,439,664,676,712`, doc `:287-294` -> `:297-304`, sed `'297,319p'`; **TD-191** tick_engine `:255` -> `:265` + sed `'265,280p'`; **TD-240** tick_engine `:259,705` -> `:269,691-696`, dispatch sed `'678,696p'`, `_dispatch_actions` `:220-253`/deadline `:234-237` -> `:230-263`/`:244-247`; **TD-251** tick_engine `:206-209,643-645` -> `:216-219,656-658`; **TD-262** writer `:45-46` -> `:51-52`; **TD-267** validators `:250-263,759-785` -> `:265-278,794-820`; **TD-271** tick_engine `:662,791` -> `:675,805`; **TD-277** tick_engine `:324,752` -> `:334,765`; **TD-288** writer `:582-598,601-628` -> `:685-701,704-730` + sed `'685,730p'`; **TD-292** tick_engine `:220-253` -> `:230-263` + sed; **TD-295** tick_player `:123,173` -> `:124,174` + sed `'120,136p;171,185p'`; **TD-302** tick_engine `:146-150` -> `:153-157` + sed `'151,157p'`; **TD-305** tick_engine `:710-717` -> `:723-730`; **TD-307** models `:101-106` -> `:103-108` + sed `'103,117p'`. Historical `Dxx-shifted from` chains were left as recorded.
- Moved the cleanup-D97 review block verbatim from the live register to `docs/engineering/archive/TECH_DEBT-HISTORY.md` and appended this cleanup-D98 review section.
- Live table: **218 rows** = **213 `candidate`** + 3 `closed-by-note` + 2 `done`; archive closed rows **90** (unchanged).
- No `src/`, test, tooling, benchmark, generated artefact, dependency, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or `AUDIT_ANSWERS.md` change was made by the cleaner, and no source deletion/refactor. Cleanup-D98 provides no new approval for any prior candidate.

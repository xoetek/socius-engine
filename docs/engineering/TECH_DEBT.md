# Tech debt register

Owner: **Cleaner** (`.pi/roles/cleaner.md`). Readers: Architect, Auditor. This is not a feature
backlog and it is not authorization to refactor. `docs/engineering/BACKLOG.md` is for product ideas; this file is
for cleanup candidates that need a human decision.

Status values: `candidate`, `approved`, `in-progress`, `done`, `rejected` (with reason).

| ID | Path / area | Finding | Evidence | Risk | Status |
|---|---|---|---|---|---|
| TD-001 | `src/socius_engine/orchestrator/synthesizer.py` (old 292–309) | `build_turn`/`_turn_id`/`_unused` never called; `build_turn` is a superseded duplicate of the live `validated_actions_for` commit path | `vulture` 100% on `_unused`; `rg -w` no callers in `src/`, `tests/`, `bench/`, docs; the archived M9 gate (`archive/TASKS-HISTORY.md`) calls it unused and records `validated_actions_for` as the accepted fix | low | **done** — removed; no future-task reference |
| TD-002 | `src/socius_engine/orchestrator/turn.py` (old 569–589) | `fallback_decision`, `build_messages`, `context_tokens_of` never called; `build_messages` duplicates `_prepare` inline and `context_tokens_of` returns `len(ctx.nodes)`, not tokens | `vulture` 60%; `rg -w` no callers; live degradation returns an `AgentTurnReport` (`turn.py:506–518`, `tick_engine.py:247–255`); inline messages at `turn.py:188–190` | low | **done** — removed; no future-task reference |
| TD-003 | `benchmarks/harness/ab_external.py:1844-1851` | `_assemble` iterated `("ab-armB-final", "ab-armB-s2-final", ARM_B_DIR, ARM_B_S2_DIR)`; the last two are the same strings, so each summary was recomputed and rewritten twice | merged X2 diff; constants at `benchmarks/harness/ab_external.py:118–119` (D50-shifted from `:1414`/`:104-105`); identity test `tests/unit/test_ab_external.py::test_assemble_preserves_output_after_the_loop_dedupe` (old 4-entry sequence vs `_assemble`, byte-identical arm and A/B summaries) | low | **done** — loop deduped to `(ARM_B_DIR, ARM_B_S2_DIR)`; output proven unchanged (cleanup audit round-1 B2) |
| TD-004 | `benchmarks/harness/ab_external.py::_restamp_trace` | Checksum-only rewrite had no test, although its docstring promises that no other field changes | `rg` no test reference; added `tests/unit/test_ab_external.py` | low | **done** — test asserts only `recorded_digest` changes, diagnostics survive, second pass is a no-op |
| TD-005 | `src/socius_engine/orchestrator/tick_engine.py:350` | `run_tick(..., deadline_ms=5000)` was never read before D54 (parked tick-budget work) | `vulture` 100%; architecture part 2 (`docs/engineering/architecture/part2-orchestrator.md:84,93,95,103`) specifies the signature; the D36 brief in `BACKLOG.md` (slide-truth roadmap) explicitly leaves tick-budget enforcement unscheduled; D39 shifted `run_tick` to `:121`, D44 to `:140`, D45 to `:141`, D46 to `:223`, D49 to `:230`, D51 to `:231` and D52 left `run_tick` at `:231` with `deadline_ms` at `:235` (was `:96` on `de43e37`); D54 shifted `run_tick` to `:275` and `deadline_ms` to `:279`; D55 shifted `run_tick` to `:327` and `deadline_ms` to `:331`; D56 shifted `run_tick` to `:329` and `deadline_ms` to `:333`; D57 shifted `run_tick` to `:333` and `deadline_ms` to `:337`; D58 shifted `run_tick` to `:334` and `deadline_ms` to `:338`; D59 shifted `run_tick` to `:350` and `deadline_ms` to `:354` | n/a | **done** — resolved by merged D54 (`042891a`): `deadline_ms` is validated/read (`tick_engine.py:364-365`; D59-shifted from `:344-345`; D57-shifted from `:340-341`), enforced by `_adapter_call` (`:1190-1215`, `asyncio.wait_for` at `:1208`; D59-shifted from `:720-745`/`:738`; D55-shifted from `:283-284,287` and `:531-556`/`:549`; D56-shifted from `:338-339`, `:712-737`/`:730`; D57-shifted from `:715-740`/`:733`), and pinned by `tests/unit/test_d54_recorded_ingress.py::test_deadline_ms_rejects_non_positive_values` plus the four hanging-adapter timeout tests |
| TD-006 | `pyproject.toml:26` | `deptry` DEP002: `python-dotenv` declared but “not used” | `config/settings.py:104` uses `SettingsConfigDict(env_file=".env")` (D57-shifted from `:17`), which `pydantic-settings` serves through `python-dotenv` | none | **rejected** — tool false positive; removing it would break `.env` loading |
| TD-007 | `bench/**` | `deptry` DEP003 (`socius_engine` transitive), DEP004 (`testcontainers` dev dependency) and DEP001 (`from metrics import …` in `benchmarks/harness/ab_external.py:60`, D50-shifted from `:50`) in bench scripts | `bench/*.py` are repo-run scripts importing the project package and sibling script modules; `testcontainers` is used by bench/scale and integration tooling | none | **rejected** — tool false positive for scripts/dev-only imports and sibling modules |
| TD-008 | `pyproject.toml` dev dependencies | `pip-audit`: `pytest 8.4.2` → `PYSEC-2026-1845`, fixed in `9.0.3` | `pip-audit --progress-spinner off` (2026-10-23, re-confirmed in the chore worktree) | medium (dev only) | **candidate** — deferred to D69 (dependency work, not cleanup work; recorded in cleanup-D61 per D61-D2/A2): the `pytest` 8.4.2 → 9.0.3 bump needs its own dependency gate |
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
| TD-022 | `.pi/extensions/gate-watch.ts:178` | `failed = Boolean(result.error) || (result.status !== null && result.status !== 0 && action !== "wait")`: `"wait"` is not in `GATE_ACTIONS` (`:128`) and `runGateSupervisor` rejects unknown actions before this line (`:141-149`), so `action !== "wait"` is always true in the tool path; `gate-supervisor.mjs:416` still supports a CLI `wait` command | D29 cleanup inspection of `gate-watch.ts`; `rg -n 'GATE_ACTIONS|action !== "wait"|command === "wait"' .pi/extensions/gate-watch.ts automation/workflow/gate-supervisor.mjs` | low | **candidate** — not removed: pre-existing outside the merged D29 diff and may relate to a future `gate_control(wait)` action; needs architect decision |
| TD-024 | `.pi/agents/impl-tooling.md:11` | the subagent scope list still names `tools/docker_tcp_relay.py`, which D31 deleted; it is the only active non-history reference left after the architect's `4d6243e` stale-relay fixes | merged D31 diff deletes `tools/docker_tcp_relay.py`; `rg -n "docker_tcp_relay"` finds this prompt line plus historical records only (TASKS/BACKLOG/AUDIT_ANSWERS/archive and the README status row) | low | **done** — fixed by the architect's housekeeping commit `52ac7cc` when D32 opened: `.pi/agents/impl-tooling.md:11` now lists only `tools/audit_repo.py`, `tools/watch_trace.py`; cleanup-D32 `rg -n "docker_tcp_relay"` confirms remaining hits are historical/register references only |
| TD-025 | `automation/workflow/sandbox-config.mjs:104-114` | `unixSockets()` `add()` passes `PI_SANDBOX_ALLOW_UNIX_SOCKETS` entries directly to `expandUnixSocketPath()` without stripping a leading `unix://`, while `prepare-worktree-sandbox.py:203-208` strips it (and `resolveDockerSocket` at `sandbox-config.mjs:84` does too); a `unix:///tmp/a.sock` env value would become a cwd-relative bogus path | merged D31 diff; `test-workflow.sh:343-346` exercises only a plain path for `sandbox-config.mjs`, whereas `test-workflow.sh:218` passes a `unix://` entry to `prepare-worktree-sandbox.py` | low (latent config bug, not exercised by current tests) | **done** — fixed by merged D32 (`fd5535e`): `automation/workflow/sandbox-config.mjs:106-112` trims and strips a leading `unix://` in `unixSockets()` `add()`; `automation/tests/test-workflow.sh:358-369` asserts plain and `unix://` forms normalize identically with no `unix:` residue and passes locally; cleanup-D32 marks done per D32 A3 |
| TD-028 | `.pi/agents/impl-docs.md:19`, `.pi/roles/auditor.md:67-68`, `automation/workflow/merge-gate.sh:114` | Stale references left or exposed by D33-T5 and the TD-010 link fix: the impl-docs agent prompt still calls the README status row auditor-owned; the auditor role prompt still claims `make audit` reports two `FAIL link` entries in `docs/thesis/README.md`; the `merge-gate` post-audit comment still says the auditor commits report/README | merged D33 diff (`f5dbe87`) makes README architect-owned in WORKFLOW/roles/prompts/`check-role-scope.sh`; `make audit` on cleanup-D33 is `0 fail, 1 warn` (DOCX checkout-mtime WARN only); `rg -n 'README.*auditor|report/README|FAIL link' .pi automation docs/engineering/WORKFLOW.md` | none | **done** — stale text corrected in cleanup-D33 (comment/doc-only, no behavioural change); `BACKLOG.md:552` still says "auditor-owned" but is architect-owned and left for housekeeping |
| TD-030 | `src/socius_engine/orchestrator/gatekeeper.py:429-430` | `_current_location` docstring says "used by the speak template" but D30 also calls it from `_give_recipient` (`:446`) | merged D30 diff (`65791a0`) adds `_give_recipient`; D43 refreshed the line numbers from `:207-208` → `:220-221`; D48 shifted them to `:293-294` (`_give_recipient` call `:310`); D49 shifted them to `:334-335` (`_give_recipient` call `:351`); D51 shifted them to `:347-348` (`_give_recipient` call `:364`); D52 shifted them to `:352-353` (`_give_recipient` call `:369`); D59 shifted them to `:362-363` (`_give_recipient` call `:379`); D61 shifted them to `:359-360` (`_give_recipient` call `:376`); D73 shifted them to `:398-399` (`_give_recipient` call `:415`); `rg -n '_current_location' src/socius_engine/orchestrator/gatekeeper.py` finds both call sites | none | **candidate** — not changed: the parenthetical is incomplete rather than false, and a docstring edit in `src/` adds a non-comment diff line that trips `tools/audit_repo.py::_benchmark_neutral` (bench-stamp FAIL); defer the docstring touch to the next code gate |
| TD-031 | `src/socius_engine/orchestrator/synthesizer.py:514-515` | The second guard in private helper `_commit_outcome` (`if outcome is None and isinstance(result, WriteOutcome): outcome = result`) is unreachable: when `result` is a `WriteOutcome`, `getattr(result, "outcome", None)` is `None` (`WriteOutcome` has no `outcome` field), so `candidate = result` at `:450-451` and `outcome` is already set at `:452`. | merged D34 diff (`6c296ad`); D38 shifted the helper to `:324-339`; D47 shifted it to `:441-455` (barrier restructure); D55 shifted the helper to `:472-487` (`None` handling `:478-479`, `candidate = result` `:481-482`, `outcome` assignment `:483`, unreachable guard `:484-485`); D57 shifted the helper to `:502-517` (`None` handling `:508-509`, `candidate = result` `:510-512`, `outcome` assignment `:513`, unreachable guard `:514-515`); `nl -ba src/socius_engine/orchestrator/synthesizer.py | sed -n '502,517p'`; `src/socius_engine/domain/writes.py:68-74`; D34 unit tests exercise the `TurnResult` path and `None` is handled at `:508-509` | low | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): deleted the unreachable second guard in `_commit_outcome` (`src/socius_engine/orchestrator/synthesizer.py:501-512`); revert test `tests/unit/test_d61_tech_debt.py::test_removed_dead_guards_and_fields_stay_deleted[TD-031]` |
| TD-032 | `tests/unit/test_d41_decision_contract.py:1-13` | The new D41 test module header lists only the A1–A4 recovery classes (alias rename, type inference, wrapper unwrap, tone) and omits the T7 unsupported-verb guard and A8 turn-pipeline tests later in the same file; section comments at `:577,706` do name them, so the header is incomplete rather than false | merged D41 diff (`e3b646e`); `tests/unit/test_d41_decision_contract.py:1-13,577,706`; `rg -n '^# --' tests/unit/test_d41_decision_contract.py` | low (test docstring only, no runtime effect) | **candidate** — not changed: test-docstring-only edit would add a `tests/` diff to an otherwise docs-only cleanup; hand to the next code gate or an explicit cleanup approval |
| TD-033 | `src/socius_engine/orchestrator/gatekeeper.py:359` | The final `raise TurnRejected(E_UNSUPPORTED_KIND)` fallback in private `_base_actions` (used by `to_validated_actions`) is unreachable for a validated decision: all nine `AgentDecision.action` union members are handled (`MoveTo`, `SpeakTo`, `BeginTask`, `CompleteTask`, `WaitAction`, `PayGold` and `Improvise` return, `IntentAction` raises `TurnRejected(E_INTENT_UNSUPPORTED)` at `:353-356`), and `InteractWith` raises `TurnRejected(E_VERB_UNSUPPORTED)` for every verb outside `SUPPORTED_INTERACT_VERBS` (`{TAKE, GIVE, USE, DROP}`) and returns for every supported verb | merged D41 diff (`e3b646e`) introduced the fallback; D43 refreshed the line numbers from `:202-204` → `:215-217`; D48 shifted them to `:288-290`; D49 shifted them to `:329-331`, D51 shifted the fallback to `:344` and D52 added the `IntentAction` branch at `:343-346` and shifted the final fallback to `:349`; D59 shifted the `IntentAction` branch to `:353-356` and the final fallback to `:359`; D35 replaced the `NotImplementedError` with a typed `TurnRejected` and added `tests/unit/test_d35_memory.py::test_unmapped_action_falls_back_to_typed_unsupported_kind` (constructed `SimpleNamespace(type="FLY")`); `gatekeeper.py:139-359`; `domain/actions.py:63-66,167-178`; audit Round 75 records the residual `make audit` `stub` INFO as textual docstring/comment mentions only | low (defensive fallback for a closed union; deleting it is a source/type change) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`, architect decision D61-D2): deleted the final `E_UNSUPPORTED_KIND` fallback in `_base_actions` (`# type: ignore[return]` keeps strict mypy honest) and the obsolete `test_unmapped_action_falls_back_to_typed_unsupported_kind`; revert test `tests/unit/test_d61_tech_debt.py::test_td_033_gatekeeper_has_no_unsupported_kind_fallback`; the residual `# type: ignore[return]` is recorded as TD-139 |
| TD-034 | `src/socius_engine/orchestrator/context_builder.py:257-263` | `ContextBuilder._authorised` is now only called by `tests/unit/test_context_builder.py:351` (plus docs mentions); `build()` computes admission through `_admission_map` directly, so the static helper is a test-only thin wrapper around `_admission_map` | `rg -n '_authorised' src tests` finds the definition and one test call; merged D36 diff (`4e96f3f`) replaced the `build()` call with `_admission_map`; D43 refreshed the test call line `:241` → `:278`; D44 refreshed to `:195-201` and test call `:282`; D45 left the helper at `:195-201` and shifted the test call to `:351`; D46 shifted the helper to `:205-211`; D49 shifted it to `:215-221`; D51 left the helper at `:215-222` and the test call at `:351`; D52 shifted the helper to `:243-249` (test call still `:351`); D57 shifted the helper to `:257-263` (test call still `:351`) | low | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`, architect decision D61-D2): deleted `ContextBuilder._authorised`, dropped its direct test pin, kept the public `build()` fail-closed test; revert tests `tests/unit/test_d61_tech_debt.py::test_td_034_context_builder_authorised_helper_is_gone`, `::test_td_034_direct_pin_removed_but_public_fail_closed_test_kept` |
| TD-035 | `src/socius_engine/orchestrator/turn.py:642` (adapter ingress ids now deterministic) | Injected adapter observations are keyed `obs:{event.event_id}` while `event_id` is `uuid4()`, and `_event_lines` breaks same-tick ties on that key, so two same-tick adapter rows for one agent can order by random UUID between live runs (fixed-snapshot e2e determinism is green) | audit Round 73 non-blocking observation; `turn.py:568-578` (D48-shifted to `:538`; D49-shifted to `:542`; D70-shifted the key to `:570`; D50-shifted the key to `:574`; D51-shifted the key to `:587`; D52-shifted the key to `:603`; D55 shifted the key to `:622`); `tick_engine.py:260-262` (D49-shifted from `:249-251`; D47-shifted from `:242-244`; D46-shifted from `:160-162`; D45-shifted from `:159-161`; D44-shifted from `:140-142`; D39-shifted from `:115`; D51 shifted the `uuid4()` injection to `:263`; D52 shifted the `uuid4()` injection to `:269`); `tests/e2e/test_determinism.py`; the D47 test fixture `tests/integration/test_d39_character.py:89-92` uses a deterministic `uuid5` input id (test-only, production unchanged); D54 removed the `uuid4()` injection from `tick_engine.py` (old `:269`); D55 shifted the ingest to `:739-773` (`event_id=record.event_id` at `:756`) and `_external_row` to `:775-829`; D56 shifted the ingest to `:742-776` (`event_id=record.event_id` at `:759`) and `_external_row` to `:778-832`; D57 shifted the ingest to `:747-781` (`event_id=record.event_id` at `:764`) and `_external_row` to `:783-837`; D58 shifted the ingest to `:756-790` (`event_id=record.event_id` at `:773`) and `_external_row` to `:792-859`; D59 shifted the ingest to `:1217-1251` (`event_id=record.event_id` at `:1234`), `_external_row` to `:1253-1320`, and the `obs:` key to `turn.py:642` | low–medium (prompt ordering/determinism, not isolation) | **done** — resolved by merged D54 (`042891a`): adapter rows are ingested with the deterministic `record.event_id` (`tick_engine.py:747-781`, `_external_row` `:783-837`; D55-shifted from `:573-575`/`:631-638`; D56-shifted from `:739-773`/`:775-829`; D57-shifted from `:742-776`/`:778-832`), so `obs:{event.event_id}` at `turn.py:622` (D55-shifted from `:603`) no longer breaks same-tick ties on a random UUID; pinned by `tests/unit/test_d54_recorded_ingress.py::test_recorded_ingress_ids_and_occurred_at_are_deterministic` and both replay-equality tests |
| TD-036 | `src/socius_engine/orchestrator/context_builder.py:348-349` | The renderer treats a missing `learned_tick` on a belief edge as `0`, while the Cypher filter requires `b.learned_tick <= $tick` (NULL fails), so a manually supplied slice can admit a belief the product retrieval path excludes | audit Round 73 non-blocking observation; `context_builder.py:243-245` (D49-shifted from `:233-235`; D46-shifted from `:223-225`; D44-shifted from `:220-222`; D38-shifted from `:209-210`; D51-shifted to `:244-246`; D52-shifted to `:271-273`; D57-shifted to `:285-286`; D61-shifted to `:276-277`; D73-shifted to `:284-285`; D74-shifted to `:315-316`; D76-shifted to `:339-340`); `ego_vis_d1.cypher` belief branch; `tests/unit/test_context_builder.py::test_missing_learned_tick_is_zero_and_edge_choice_is_deterministic` pins `0` | low (defence-in-depth only; product retrieval path authoritative) | **candidate** — not changed: the fallback is intentional and pinned by a D36 test; aligning with the Cypher rule or documenting it needs a code gate |
| TD-037 | `src/socius_engine/orchestrator/validators.py:81-86` | The second kind guard in `memory_proposal_rejection` (`if proposal.kind not in {BELIEF, OBSERVATION}: return E_UNSUPPORTED_KIND`) is unreachable for a validated `MemoryProposal`: `MemoryProposalKind` has exactly `BELIEF`, `OBSERVATION`, `TRUTH_FACT` (`domain/actions.py:181-184`), Pydantic validates the field, and the `TRUTH_FACT` branch returns first; it remains reachable only for a `model_construct`-bypassed value or a future enum member | merged D35 diff (`cf39936`); D43 refreshed the line numbers to `validators.py:59-70`; D48 shifted them to `validators.py:66-71` and the enum/predicate refs to `domain/actions.py:117-120,128-130`; D49 shifted them to `validators.py:69-74`; D51 shifted the secondary guard to `validators.py:73-78` and the enum/predicate refs to `domain/actions.py:132-135,143`; D52 shifted the secondary guard to `validators.py:81-86` and the enum/predicate refs to `domain/actions.py:181-184,192`; audit Round 83 (D43) non-blocking observation still records `E_UNSUPPORTED_KIND` as unreachable through the pydantic enum while the shared helper returns the typed code and the mapper drops any non-`TRUTH_FACT` rejection it returns | low (defensive guard; deletion is a pure source deletion but changes malformed-constructed-model behaviour and the documented refusal mapping) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): deleted the unreachable secondary kind guard in `memory_proposal_rejection` (`validators.py:60-80`); revert test `tests/unit/test_d61_tech_debt.py::test_td_037_memory_proposal_rejection_has_no_unreachable_kind_guard` |
| TD-038 | `src/socius_engine/orchestrator/synthesizer.py:686` | Final `raise TurnRejected(E_UNSUPPORTED_KIND)` in `validated_actions_for` is unreachable for a validated `System2Proposal`: `kind` is `Literal["REFLECTION", "GLOBAL_EVENT", "TASK_CREATION", "RELATIONSHIP_DELTA", "TRUTH_FACT"]` (`domain/decision.py:531`, D54-shifted from `:397`; D56-shifted from `:474`; D57-shifted from `:479`; D58-shifted from `:484`) and all five members are handled before it; it remains reachable only for a `model_construct`-bypassed value or a future enum member | merged D38 diff (`ff357ee`, feature `21382ca`); D47 added the `TASK_CREATION` branch and shifted the final fallback to `synthesizer.py:569-614` (`:614`); D55 shifted the fallback to `:645`; D57 shifted it to `:686`; `decision.py:531` (D54-shifted from `:397`; D56-shifted from `:474`; D57-shifted from `:479`; D58-shifted from `:484`); `tests/unit/test_d38_s2.py` exercises the handled kinds but not this final branch | low (defensive fallback for a closed literal) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): deleted the final `E_UNSUPPORTED_KIND` fallback in `validated_actions_for` (`synthesizer.py:629-683`), earlier WORLD/GLOBAL_EVENT refusals kept; revert tests `tests/unit/test_d61_tech_debt.py::test_td_038_synthesizer_has_no_final_unsupported_kind_fallback`, `::test_td_038_validated_actions_still_refuses_global_event` |
| TD-039 | `src/socius_engine/orchestrator/synthesizer.py:343-344` | Comment above `AgentDecision` said “Commit through the gatekeeper using the S2 reflection action — never a direct write”, but after D38 `actions` can be a `change_relation` action for `RELATIONSHIP_DELTA` (only `decision.action` itself remains `_reflection_action(proposal.summary)`) | merged D38 diff (`ff357ee`); D47-T2 replaced the comment at `synthesizer.py:288-289` (D55-shifted to `:319-320`; D57-shifted to `:343-344`) with the staging/barrier wording (“stage the decision identity + validated actions; the commit happens at the next tick's barrier (MemorySynthesizer.commit_staged)”), so no stale “never a direct write” text remains in `synthesizer.py` (`rg -n 'never a direct write' src` hits only the unrelated ambient/world comment at `tick_engine.py:600`, D55-shifted from `:420`/`:351`; D56-shifted from `:594`; D57-shifted from `:596`) | none (comment wording only) | **done** — resolved by merged D47; the comment now describes the barrier staging accurately, no cleanup edit needed |
| TD-040 | `src/socius_engine/orchestrator/synthesizer.py:528-565`, `src/socius_engine/graph/writer.py:465-493` | Relationship-delta validation rules (finite number in `[-1,1]`, bool rejection, 400-char reason) are duplicated in the S2 payload helpers (`_delta_from_payload`/`_reason_from_payload`) and the writer-level `_change_relation_params`; the two layers must stay in sync | merged D38 diff (`ff357ee`); D47 shifted the payload helpers to `synthesizer.py:470-509` (`_delta_from_payload` at `:470`, `_reason_from_payload` at `:501`); D55 shifted them to `synthesizer.py:501-538` (`_delta_from_payload` at `:501`, `_reason_from_payload` at `:532`); D57 shifted them to `:531-568` (`_delta_from_payload` at `:531`, `_reason_from_payload` at `:562`); D61 shifted them to `:528-565` (`_delta_from_payload` at `:528`, `_reason_from_payload` at `:559`); `writer.py:340-368` (D70-shifted from `:305-333`; D49-shifted from `:299-327`; D48-shifted from `:248-277`; D46-shifted from `:243-272`; D44-shifted from `:236-265`, refreshed after D37 `:243-271` → `:236-265`; D51-shifted to `:354-410`; D58-shifted to `:357-385`; D59-shifted to `:465-493`); both layers pinned by `tests/unit/test_d38_s2.py` and `tests/unit/test_d38_graph.py` | low (maintenance; two-layer validation is intentional R7 hardening, and `conflict_suite` calls the writer directly) | **rejected** — documented two-layer hardening (intentional duplication; a shared helper would cross the S2/writer boundary), reclassified in cleanup-D61 per D61-D2/A2; same rationale as TD-052/TD-054/TD-057 |
| TD-041 | `tests/integration/test_d39_character.py:199,314` | `test_t14_writes_expected_character_values_and_is_version_guarded` assigns `repo = GraphRepository(seeded)` but never uses it except for the tautological `assert repo is not None`; both add no coverage | merged D39 diff (`692998b`, implementation `6c8de06`); `rg -n 'repo' tests/integration/test_d39_character.py`; `ruff` F841 does not flag it because the assert reads `repo`; D47 shifted the local to `:199` and the assert to `:314` (`_event` uuid5 fixture change) | none (test-only dead local/assert) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): removed the unused `repo` local and tautological `assert repo is not None` in `tests/integration/test_d39_character.py`; revert test `tests/unit/test_d61_tech_debt.py::test_removed_dead_test_items_stay_removed[TD-041]` |
| TD-042 | `tests/integration/test_d39_character.py:1-7` | The D39 integration test-module header lists only the T2–T4 coverage and omits the T1 seeded-prompt test later in the same file (`:181`); the inline section comment at `:178` does name T1, so the header is incomplete rather than false | merged D39 diff (`692998b`, implementation `6c8de06`); `tests/integration/test_d39_character.py:1-7,178,181` (D47 shifted the section from `:175,178`) | none (test docstring only, no runtime effect) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): the D39 integration module header now lists T1 coverage (`tests/integration/test_d39_character.py:1-8`); revert test `tests/unit/test_d61_tech_debt.py::test_td_042_d39_test_header_lists_t1_coverage` |
| TD-043 | `src/socius_engine/graph/repository.py:240-251`, `src/socius_engine/graph/cypher/read/neighbours_s2.cypher` | `GraphRepository.neighbours_s2` has no caller in `src/` or `tests/`; only the query registry assertion names the Cypher key | merged D37 diff (`9ba5de9`) T5/T6 handover (`TASKS.md` D37-T5 leaves it for `TECH_DEBT.md`); `SRC_SURVEY.md:69,201,411,539`; `rg -n 'neighbours_s2' src tests` finds the definition, `read_query("neighbours_s2")`, and `tests/unit/test_queries.py:22`; D46 shifted the method to `:204-215` (`event_participants` inserted at `:194-202`); D49 shifted it to `:225-236` (`routes`/`due_arrivals` inserted above); D53 shifted it to `:228-239` (module docstring +3 lines); D56 shifted it to `:240-251` (`graph_shape` added above) | low (public repository method + registered query/test coupling) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`, architect decision D61-D2): deleted `GraphRepository.neighbours_s2`, `cypher/read/neighbours_s2.cypher` and the `READ_QUERIES` assertion entry (`tests/unit/test_queries.py:20`); revert test `tests/unit/test_d61_tech_debt.py::test_td_043_neighbours_s2_reader_and_cypher_file_are_gone` |
| TD-044 | `src/socius_engine/graph/migrations.py:62,93`, `src/socius_engine/graph/maintenance.py:20,27`, `src/socius_engine/graph/seed.py:184-461`, `src/socius_engine/orchestrator/conflict_suite.py:93,103,119,148,201` | Inline Cypher remains in these four modules; D37 moved only `repository.py` and `writer.py` into static templates and documented these as exceptions | merged D37 diff (`9ba5de9`); `TASKS.md` D37 Q6/out-of-scope; `rg -n 'MATCH \|MERGE ' src/socius_engine/graph/{migrations,maintenance,seed}.py src/socius_engine/orchestrator/conflict_suite.py`; `tests/unit/test_d37_graph_units.py:52` scan covered only `repository.py`/`writer.py` (D61-T4 replaced it with the repo-wide AST scan and explicit 27-literal/4-file allow-list; measured 2026-12-22: `graph/migrations.py` 2 at `:62,93`, `graph/maintenance.py` 2 at `:20,27`, `graph/seed.py` 18 at `:184-459`, `orchestrator/conflict_suite.py` 5 at `:93,103,119,148,201`); D48 shifted the `seed.py` inline block to `:178-428`; D49 shifted it to `:177-455`; D51 shifted the `seed.py` inline block to `:185-461`; corrected in cleanup-D61: the stale `conflict_suite.py:109` ref is gone (current literals `:93,103,119,148,201`) and the `seed.py` range starts at `:184` | low–medium (maintenance/refactor; no behaviour change intended) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`, D61-T4): the 27 inline Cypher literals in the four files are now a repo-wide AST-scanned, exact-count allow-list in `tests/unit/test_d37_graph_units.py:34-56` (each entry with a one-line reason); moving them to `cypher/**` templates remains a documented out-of-scope exception; revert tests `tests/unit/test_d37_graph_units.py::test_inline_cypher_literals_match_repo_allowlist`, `::test_inline_cypher_allowlist_rejects_new_offender_file`, `::test_inline_cypher_allowlist_rejects_count_above_allowance` |
| TD-045 | `src/socius_engine/orchestrator/gatekeeper.py:137,141,153-161` | `to_validated_actions(..., dropped=None)` silently discards drop-eligible proposals when no sink list is passed; only `TransactionGatekeeper.commit_turn` supplies `dropped` (`:518-525,538,553`; D73-shifted from `:452-461,480-489`; D59-shifted from `:440-459,467-474`; D52-shifted), so direct callers can lose the rejection record | merged D43 diff (`6c1faee`/`6d4ac90`); docstring says "appended to `dropped` when supplied"; tests needing the record pass `dropped=` (`tests/unit/test_d43_memory_proposals.py:262`, `tests/unit/test_d35_memory.py:143,172,253`); D73 shifted the signature/mapping to `gatekeeper.py:130,134,146-154` and the `commit_turn` sink to `:487-494,507,522` | low (API/telemetry edge case; no production caller without the sink) | **candidate** — not changed: making the sink mandatory or returning drops changes the public helper signature/behaviour; needs a future code gate/architect decision |
| TD-046 | `src/socius_engine/orchestrator/validators.py:61-114,718-743` | D43 made non-`TRUTH_FACT` proposals drop-eligible, but the `E_PREDICATE_NOT_ALLOWED` repair hint still says other predicates "are refused", and `memory_proposal_rejection`'s `(code, pointer, hint)` tuple is now used only for its `code` in `to_validated_actions` and only for `TRUTH_FACT` in `SemanticValidator` | merged D43 diff (`6c1faee`); `validators.py:82-87` (D61-shifted from `:87-92`); `gatekeeper.py:115-122` (D48-shifted; D49-shifted; D51-shifted; D52-shifted; D73-shifted to `:137-144`) | low (stale repair-hint wording / unused hint data on the drop path; no runtime effect when dropped) | **candidate** — not changed: the hint is a source string and the helper return shape is a mapper contract; wording/API refinement belongs in a future code gate |
| TD-047 | `src/socius_engine/graph/writer.py:789` | `_params` optional-binding tuple gained `"task_id"` in D44, but no write template references `$task_id` (`rg -n '\$task_id\b' src/socius_engine/graph/cypher` is empty), while every other optional name in the tuple is used by at least one template | merged D44 diff (`15a9653`, feature `0b6ac81`); D45 shifted the tuple to `writer.py:400-425` and `task_id` to `:424`; D46 shifted the tuple to `:436-461` and `task_id` to `:458` (added `ambient_key` at `:459`); D48 shifted the tuple to `:529-555` and `task_id` to `:551` (added `to_expected_version` at `:553`, `amount` at `:554`); D49 shifted the tuple to `:610-638` and `task_id` to `:628` (added `travel_ticks` at `:632`, `path` at `:633`, `arrival_tick` at `:634`, `arrive_event_key` at `:635`, `from_key` at `:636`); D70 shifted the tuple to `:641-672` and `task_id` to `:663` (`travel_ticks` `:667`, `path` `:668`, `arrival_tick` `:669`, `arrive_event_key` `:670`, `from_key` `:671`); D51 shifted the tuple to `:656-688` and `task_id` to `:679` (inserted `what` at `:660`; `travel_ticks` `:683`, `path` `:684`, `arrival_tick` `:685`, `arrive_event_key` `:686`, `from_key` `:687`); all optional names checked against every `*.cypher` placeholder show `task_id` unreferenced plus D49's `arrival_tick`/`from_key` (TD-061); `travel_ticks`/`path` are used by `T18_move` and `arrive_event_key` by `T19_arrive`; D58 shifted the tuple to `:658-690` and `task_id` to `:681` (`what` `:662`; `travel_ticks` `:685`, `path` `:686`, `arrival_tick` `:687`, `arrive_event_key` `:688`, `from_key` `:689`); D59 shifted the tuple to `:766-805` and `task_id` to `:789` (`what` `:770`; `travel_ticks` `:793`, `path` `:794`, `arrival_tick` `:795`, `arrive_event_key` `:796`, `from_key` `:797`; new D59 bindings `private`/`visibility`/`owner_id`/`player_key`/`player_name`/`bound_agent_key`/`player_id` at `:798-804`) | none (harmless unused binding) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): removed the unused `"task_id"` optional binding from `Writer._params`; revert test `tests/unit/test_d61_tech_debt.py::test_removed_dead_guards_and_fields_stay_deleted[TD-047]` |
| TD-048 | `src/socius_engine/orchestrator/tick_constants.py:41`, `src/socius_engine/orchestrator/tick_world.py:40,433`, `src/socius_engine/domain/day_clock.py:70,333` | `tick_world._OPEN_TASK_STATUSES` (alias of `tick_constants.OPEN_TASK_STATUSES`) names a six-status tuple (`open`, `in_progress`, `blocked`, `done`, `failed`, `cancelled`) used to fetch all tasks for existing-key counting, while `day_clock._OPEN_TASK_STATUSES` is a three-status frozenset of actually-open planner tasks; same private name, different membership and role | merged D44 diff (`15a9653`, feature `0b6ac81`); D45 shifted the tuple use to `tick_engine.py:68,641`; D46 shifted it to `:82,865`; D47 shifted the tuple use to `:891`; D49 shifted it to `:88,1035`; D51 shifted it to `:89,1079`; D52 shifted the tuple use to `:89,1128`; D54 shifted it to `:97,1322`; D55 shifted the tuple use to `:97,1519`; D56 shifted the tuple use to `:99,1542`; after adding the `NARRATOR_CREATED_BY`/`NARRATOR_MAX_OPEN` constants, the frozenset is at `day_clock.py:51,267`; D57 shifted the tuple use to `:100,1552` and the frozenset to `day_clock.py:64,327`; D58 shifted the tuple use to `:101,1574` (frozenset unchanged at `day_clock.py:64,327`); D59 shifted the tuple/use to `:114,2035` (`_planner_task_rows` at `:2029-2047`); D61 shifted the tuple use to `:114,2033` (`_planner_task_rows` at `:2027-2045`); D73 shifted the tuple use to `:114,2061` (`_planner_task_rows` at `:2055-2073`); D62 shifted the tuple use to `:115,2145` (`_planner_task_rows` at `:2139-2157`); `tests/unit/test_d44_tick.py:342` pins seeded-task/cap behaviour | low (naming/maintenance ambiguity, no runtime bug) | **candidate** — not renamed: a source-only rename/refactor outside the docs-only cleanup scope; keep as documented naming ambiguity or revisit in the next code gate |
| TD-049 | `src/socius_engine/orchestrator/activation.py:251-263` | D45 need-pressure scoring uses unnamed literals: the `0.3` satisfaction gate is repeated three times in `need_pressure`, the `0.1` reason threshold is inline, and `round(..., 6)` is a magic precision, while the other activation weights/thresholds are named constants (`DEFAULT_THRESHOLD`, `SIGNAL_WEIGHTS`, `NEED_WEIGHT`) | merged D45 diff (`742cd2f`, feature `d9ef0c8`); `activation.py:251-264` (D49-shifted; D75-shifted from `:235-248`); `tests/unit/test_activation_signals.py:223-257` pins the current boundary behaviour | low (readability/maintenance; no behaviour change intended) | **candidate** — not refactored: extracting named need-gate/reason-threshold constants is a source-only cleanup outside the docs-only D45 cleanup scope; hand to the next code gate |
| TD-050 | `tests/integration/test_d46_ambient.py:141,154` | In `test_ambient_commits_on_cadence_with_deterministic_pick_no_actor_and_no_wake`, the replay engine helper returns a second repository bound to `_repo2` and never used, while the original `repo` is only read by the weak `assert await repo.world_state() is not None`; neither adds coverage for the ambient replay assertion | merged D46 diff (`f992262`, feature `3bfe072`/`2bd1684`), audit Round 89 PASS; `nl -ba tests/integration/test_d46_ambient.py | sed -n '115,155p'`; `rg -n '_repo2|world_state' tests/integration/test_d46_ambient.py` | none (test-only dead binding / weak assert) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): removed the unused `_repo2` binding and the weak `assert await repo.world_state() is not None` in `tests/integration/test_d46_ambient.py`; revert tests `tests/unit/test_d61_tech_debt.py::test_removed_dead_test_items_stay_removed[TD-050-repo2]`, `[TD-050-repo]` |
| TD-051 | `src/socius_engine/orchestrator/tick_engine.py:1652-1653` | `if gatekeeper is None: return` in private `_ambient_beat` is unreachable: `_ambient_gatekeeper` always returns either the runner gatekeeper or a newly constructed `TransactionGatekeeper`, and `_ambient_beat` already returns early when repository/writer are `None` (`:1186-1187`, D54-shifted from `:966-967`/`:789-790`; D56-shifted from `:1152-1153`; D57-shifted from `:1155-1156`; D58-shifted from `:1164-1165`; D59-shifted from `:1186-1187`) | merged D46 diff (`f992262`, feature `3bfe072`), audit Round 89 PASS; D47 shifted the guard from `:530-532` to `:557-558` (`_commit_system2_barrier` inserted in `run_tick`); D49 shifted it to `:700-701`; D51 shifted it to `:745-746`; D52 shifted it to `:794-795` (early return `:789-790`); D54 shifted it to `:971-972` (early return `:966-967`); D55 shifted it to `:1157-1158` (early return `:1152-1153`); D56 shifted it to `:1160-1161` (early return `:1155-1156`); D57 shifted it to `:1169-1170` (early return `:1164-1165`); D58 shifted it to `:1191-1192` (early return `:1186-1187`); D59 shifted it to `:1652-1653` (early return `:1647-1648`); `nl -ba src/socius_engine/orchestrator/tick_engine.py | sed -n '1642,1656p'` | low (defensive guard; deletion is a source change) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): deleted the unreachable `if gatekeeper is None: return` guard in `_ambient_beat` (`tick_engine.py:1644-1656`); revert test `tests/unit/test_d61_tech_debt.py::test_td_051_ambient_beat_has_no_dead_gatekeeper_none_guard` |
| TD-052 | `src/socius_engine/domain/ontology.py:337-347`, `src/socius_engine/graph/writer.py:523-548` | Ambient beat validation rules are duplicated in the `AmbientBeat` model (1–120 char text, key-grammar location) and `Writer._ambient_beat_params` (non-blank `summary`, `len <= 120`, `validate_key(location_key)`); the two layers can drift (the model accepts whitespace-only text while the writer rejects it) | merged D46 diff (`f992262`, feature `3bfe072`), audit Round 89 PASS; `ontology.py:337-347` (D59-shifted from `:316-326`; D52-shifted from `:314-324`); `writer.py:523-548` (D59-shifted from `:415-442`; D70-shifted from `:363-389`; D48-shifted; D49-shifted; D51-shifted; D58-shifted from `:412-439`); `tests/unit/test_d46_ambient.py:105-119,190-226` pin both layers | low (maintenance; writer-level hardening is intentional before any query runs) | **rejected** — documented two-layer hardening (intentional duplication; a shared helper would cross the domain/writer boundary), reclassified in cleanup-D61 per D61-D2/A2; same rationale as TD-040/TD-054/TD-057 |
| TD-053 | `src/socius_engine/orchestrator/synthesizer.py:417-418` | `if fresh is not None: ctx = fresh` in `MemorySynthesizer.commit_staged` guards a return value that cannot be `None`: `GraphRepository.ego_subgraph` is typed `-> GraphContext` (`repository.py:144-153`, D53-shifted from `:129-138`; D56-shifted from `:132-141`) and always returns a context, so the `is not None` check never takes the false branch (the surrounding `except Exception: ctx = staged.ctx` fallback stays live) | merged D47 diff (`4b95ba7`, feature `3e48d3d`/`d334426`, audit Round 91 PASS); D55 shifted the guard to `:393-394` (method region `:381-397`); D57 shifted the guard to `:417-418` (method starts `:392`); `nl -ba src/socius_engine/orchestrator/synthesizer.py | sed -n '392,420p'`; `rg -n 'async def ego_subgraph' -A 10 src/socius_engine/graph/repository.py`; same defensive-guard class as TD-051/TD-033/TD-037/TD-038 | low (defensive guard; deletion is a one-line source change) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): deleted the unreachable `if fresh is not None:` guard; `ctx = fresh` is now unconditional inside the existing try/except fallback (`synthesizer.py:392-420`); revert test `tests/unit/test_d61_tech_debt.py::test_td_053_commit_staged_has_no_unreachable_fresh_none_guard` |
| TD-054 | `src/socius_engine/orchestrator/synthesizer.py:364-390`, `src/socius_engine/orchestrator/tick_engine.py:2027-2045` | The aggregate `open_tasks` reader adaptation is duplicated: `MemorySynthesizer._open_tasks_for_task_creation` (D47) and `TickEngine._planner_task_rows` (D44) both do `getattr(repository, "open_tasks", None)` + `callable` check, a `TypeError` retry without kwargs for legacy `agent_key`-only stubs, and an `if rows is None` fallback (unreachable for `GraphRepository.open_tasks`, which returns `list[dict[str, Any]]`), differing only in error sink (`_reject` vs `planner_errors`) and return type (`tuple | None` vs `list | None`) | merged D47 diff (`4b95ba7`, feature `3e48d3d`/`d334426`, audit Round 91 PASS); D55 shifted the synthesizer reader to `:340-366` and the tick-engine reader to `:1513-1531`; D56 shifted the tick-engine reader to `:1536-1554`; D57 shifted the synthesizer reader to `:364-390` and the tick-engine reader to `:1546-1564`; D58 shifted the tick-engine reader to `:1568-1586`; D59 shifted the tick-engine reader to `:2029-2047`; D61 shifted the tick-engine reader to `:2027-2045`; `nl -ba src/socius_engine/orchestrator/synthesizer.py | sed -n '364,390p'`; `nl -ba src/socius_engine/orchestrator/tick_engine.py | sed -n '2027,2045p'` (D49-shifted; D51-shifted; D52-shifted; D54-shifted; D55-shifted; D56-shifted; D57-shifted; D58-shifted; D59-shifted; D61-shifted); `repository.py:204-215` (D53-shifted from `:189-200`; D56-shifted from `:192-203`); legacy stubs `tests/unit/test_d36_tick.py:286,372`; the `TypeError` retry is reachable only for such stubs | low (maintenance; the divergence can drift) | **rejected** — documented two-layer hardening (intentional duplication; a shared reader helper would cross the synthesizer/tick_engine boundary and change error reporting), reclassified in cleanup-D61 per D61-D2/A2; same rationale as TD-040/TD-052/TD-057 |
| TD-055 | `src/socius_engine/orchestrator/validators.py:322-325` | `E_UNKNOWN_ACTION` repair hint still lists only the pre-D48 six action types (`MOVE_TO, SPEAK_TO, INTERACT_WITH, BEGIN_TASK, COMPLETE_TASK, WAIT`) and omits `PAY_GOLD`, although `KNOWN_ACTION_TYPES` (`:134-144`) and the S1 prompt/structured hint include it | merged D48 diff (`0d0af67`), audit Round 94 §4 non-blocking observation; `validators.py:322-325,150-158`; `turn.py` prompt/hint are correct and pinned by `tests/unit/test_d48_world_effects.py:152-170` | low (stale model-facing repair hint, no runtime/contract failure) | **done** — resolved by merged D51 (`15078dc`): the `E_UNKNOWN_ACTION` repair hint at `validators.py:322-325` now lists `MOVE_TO, SPEAK_TO, INTERACT_WITH, BEGIN_TASK, COMPLETE_TASK, WAIT, PAY_GOLD, IMPROVISE` (both D48 and D51 additions), matching `KNOWN_ACTION_TYPES`; no cleanup edit needed |
| TD-056 | `src/socius_engine/orchestrator/validators.py:644-645` | D41-T7 comment above the `SUPPORTED_INTERACT_VERBS` guard still says "the schema/prompt still allow OPEN\|READ\|USE\|DESTROY, but only TAKE/GIVE have a write mapping"; after D48 the schema allows `OPEN\|READ\|USE\|DROP\|DESTROY` and supported verbs are `TAKE\|GIVE\|USE\|DROP` (the adjacent comment at `:157-160` is already updated) | merged D48 diff (`0d0af67`), audit Round 94 §4 non-blocking observation; `validators.py:158-161,644-655` (D51-shifted; D52-shifted; D59-shifted; D61-shifted; D73-shifted to `:643-654`, stale comment `:643-644`); | none (comment wording only) | **candidate** — not changed in cleanup-D48: comment-only `src/` edit would be benchmark-neutral, but it is deferred to the next code gate together with TD-055 so the model-facing hint and comment are fixed in one source change; no source edit applied |
| TD-057 | `src/socius_engine/orchestrator/validators.py:686-716`, `src/socius_engine/orchestrator/gatekeeper.py:366-386` | `PAY_GOLD` snapshot preconditions (self-target, unknown-agent, co-location, gold balance) are implemented twice: `SemanticValidator.validate` and `gatekeeper._base_actions` each read `ctx` independently, so the two copies can drift | merged D48 diff (`0d0af67`); `validators.py:679-709` (D61-shifted from `:685-715`; D73-shifted to `:685-715`); `gatekeeper.py:304-324` (D49-shifted; D51-shifted; D52-shifted; D59-shifted; D73-shifted to `:334-354`); semantic layer pinned by `tests/unit/test_d48_world_effects.py:393-423`, mapping success by `:271-307` | low (maintenance; two-layer hardening consistent with TD-040/TD-052) | **candidate** — not deduplicated: crossing the validator→mapper boundary is a refactor and direct `to_validated_actions(..., ctx=...)` callers rely on the gatekeeper copy; keep as documented duplication or revisit in a future code gate |
| TD-058 | `src/socius_engine/orchestrator/executor.py:44,50-58,93-95` | `ActionExecutor._move_routes` maps `decision_id` → `(travel_ticks, path)` via `register_move_route` and is never cleared or pruned, so it grows for the lifetime of the executor (one entry per committed departure) | audit Round 96 §4 non-blocking observation; `TASKS.md` D49 merge record names it a cleanup-D49 candidate; `nl -ba src/socius_engine/orchestrator/executor.py | sed -n '42,100p'` (D51-shifted; D55 shifted the route lookup to `:93-95` and inserted `reset_for_replay` at `:46-48`); `tests/unit/test_d49_movement.py::test_executor_move_payload_carries_travel_ticks_and_path_at_departure` | low (unbounded in-memory map, bounded in practice by turns per session) | **candidate** — not changed: clearing/popping on `to_world_command` changes executor reuse semantics (a command may be mapped more than once) and is a source/behaviour change outside the docs-only cleanup; defer to the next code gate or explicit approval |
| TD-059 | `src/socius_engine/orchestrator/tick_arrivals.py:43-44` | `if gatekeeper is None: return` in private `_arrival_pass` is unreachable: `_arrival_pass` already returns when repository/writer are `None` (`:870-871`, D54-shifted from `:659-660`/`:482-483`; D56-shifted from `:840-841`; D57-shifted from `:843-844`; D58-shifted from `:848-849`; D59-shifted from `:870-871`), and `_move_gatekeeper` always returns either the runner gatekeeper or a newly constructed `TransactionGatekeeper` (`:1445-1452`, D59-shifted from `:984-991`; D54-shifted from `:773-780`/`:596-603`; D56-shifted from `:954-961`; D57-shifted from `:957-964`; D58-shifted from `:962-969`) (D51-shifted; D52-shifted; D54-shifted; D55 shifted the guard to `:849-850`, the early return to `:840-841` and `_move_gatekeeper` to `:954-961`; D56 shifted the guard to `:853-854`, the early return to `:843-844` and `_move_gatekeeper` to `:957-964`; D57 shifted the guard to `:858-859`, the early return to `:848-849` and `_move_gatekeeper` to `:962-969`; D58 shifted the guard to `:880-881`, the early return to `:870-871` and `_move_gatekeeper` to `:984-991`; D59 shifted the guard to `:1341-1342`, the early return to `:1331-1332` and `_move_gatekeeper` to `:1445-1452`; D62 shifted the guard to `:1417-1418`, the early return to `:1407-1408` and `_move_gatekeeper` to `:1551-1558`) | merged D49 diff (`adb4834`), audit Round 96 PASS; D63 moved `_arrival_pass` to `tick_arrivals.py:24-44` (early return `:33-34`, guard `:43-44`, `_move_gatekeeper` `:177-184`); same defensive-guard class as TD-051/TD-033/TD-037/TD-038; `rg -n 'def _move_gatekeeper|gatekeeper is None' src/socius_engine/orchestrator/tick_arrivals.py` | low (defensive guard; deletion is a source change) | **candidate** — not deleted: source edit outside the docs-only cleanup scope; hand to a future code/type gate or explicit approval |
| TD-060 | `src/socius_engine/orchestrator/tick_player.py:81-91`, `src/socius_engine/orchestrator/tick_arrivals.py:177-184`, `src/socius_engine/orchestrator/tick_world.py:123-130,268-275,447-454` | Five near-identical private `_*_gatekeeper()` helpers (`_move_gatekeeper` added by D49, `_ambient_`/`_character_`/`_planner_`, plus D59 `_player_gatekeeper`) each repeat the same `getattr(turn_runner, "gatekeeper", None)` + `hasattr(..., "commit_turn")` fallback to `TransactionGatekeeper(repository, writer)`; `_player_gatekeeper` additionally returns `None` when repository/writer are missing | merged D49 diff (`adb4834`), D59 diff (`d0a4224`); D63 split the five helpers across `tick_player.py:81-91`, `tick_arrivals.py:177-184` and `tick_world.py:123-130,268-275,447-454`; D55 shifted the four helpers to `:954-961`, `:1214-1221`, `:1357-1364`, `:1533-1540`; D56 shifted them to `:957-964`, `:1217-1224`, `:1380-1387`, `:1556-1563`; D57 shifted them to `:962-969`, `:1226-1233`, `:1389-1396`, `:1566-1573`; D58 shifted them to `:984-991`, `:1248-1255`, `:1411-1418`, `:1588-1595`; D59 added `_player_gatekeeper` at `:866-876` and shifted the existing four to `:1445-1452`, `:1709-1716`, `:1872-1879`, `:2049-2056`; D61 shifted the last three to `:1707-1714`, `:1870-1877`, `:2047-2054`; D73 shifted the last four to `:1473-1480`, `:1735-1742`, `:1898-1905`, `:2075-2082`; D62 shifted the five helpers to `:925-935`, `:1551-1558`, `:1815-1822`, `:1980-1987`, `:2159-2166`; `nl -ba src/socius_engine/orchestrator/tick_player.py | sed -n '81,91p'; nl -ba src/socius_engine/orchestrator/tick_arrivals.py | sed -n '177,184p'; nl -ba src/socius_engine/orchestrator/tick_world.py | sed -n '123,130p;268,275p;447,454p'` (D51-shifted; D52-shifted; D54-shifted; D55-shifted; D56-shifted; D57-shifted; D58-shifted; D59-shifted; D61-shifted; D73-shifted; D62-shifted); all call sites guarded by repository/writer `None` checks | low (maintenance duplication; helper consolidation is a refactor) | **candidate** — not consolidated: extracting one shared resolver is a source refactor outside cleanup scope; keep as documented duplication or revisit in a future code gate |
| TD-061 | `src/socius_engine/graph/writer.py:842-845` | D49 added optional bindings `arrival_tick` (`:843`) and `from_key` (`:845`) to `_params`, but no Cypher template references `$arrival_tick` or `$from_key` (`rg -n '\$(arrival_tick|from_key)\b' src/socius_engine/graph/cypher` is empty); for `arrive`, `_arrive_params` (`:720`) returns `arrival_tick` only to embed it in `arrive_event_key`, and `path` (`:842`) is referenced only by `T18_move`, not `T19_arrive` (lines D51-shifted; D58-shifted from `:684-687`, `_arrive_params` from `:572`; D59-shifted to `:793-797`, `_arrive_params` `:682`; D61-shifted to `:792-796`, `_arrive_params` `:682`; D73-shifted to `:806-810`, `_arrive_params` `:692`; D62-shifted to `:830-834`, `_arrive_params` `:716`) | merged D49 diff (`adb4834`), same harmless-unused-binding class as TD-047; `rg` placeholder scan over `src/socius_engine/graph/cypher`; `tests/unit/test_d49_movement.py::test_writer_move_and_arrive_templates_and_params` | none (harmless unused binding) | **candidate** — not deleted: source deletion outside the docs-only cleanup scope; removal is benchmark-neutral and needs an explicit architect decision or the next code gate |
| TD-062 | `src/socius_engine/orchestrator/tick_arrivals.py:140-151`, `src/socius_engine/graph/writer.py:808` | The engine-driven arrival commit builds the `arrive` action without `source`, so `Writer._params` defaults `$source` to `"llm"` and `T19_arrive` writes the arrival Event with `e.source = 'llm'` even though the step is engine-driven (the new `LOCATED_IN` edge correctly uses `'system'`) | merged D49 diff (`adb4834`); audit Round 96 §4 non-blocking observation ("cosmetic"); `TASKS.md` D49 merge record; D55 shifted the `arrive` action to `:919-930`; D56 shifted it to `:922-933`; D57 shifted it to `:927-938`; D58 shifted it to `:949-960`; D59 shifted it to `:1410-1421`; D73 shifted it to `:1438-1449` and the writer default to `:773`; D62 shifted it to `:1514-1525` and the writer default to `:797`; `nl -ba src/socius_engine/orchestrator/tick_arrivals.py | sed -n '138,153p'` (D54-shifted from D52 `:561-572`; originally `:531-542`; D56-shifted from `:916-932`; D57-shifted from `:919,935` (previous `nl` range); D58-shifted from `:927-938`; D73-shifted from `:1408,1422p`); `nl -ba src/socius_engine/graph/writer.py | sed -n '801,811p'` (D70-shifted `$source` default to `:634`; D51-shifted to `:649`; D58-shifted to `:651`; D59-shifted to `:759`; D73-shifted to `:773`; D62-shifted to `:797`) | low (observability/semantics of `Event.source`; nothing pinned on it) | **candidate** — not changed: setting `source="system"` changes stored Event data (behavioural/observability change) and is a source edit outside the docs-only cleanup; hand to the next code gate or explicit approval |
| TD-063 | `src/socius_engine/orchestrator/validators.py:333-350,581-592`, `src/socius_engine/orchestrator/gatekeeper.py:177-196` | The D49 in-transit refusal predicate (`_in_transit` + the same `MoveTo`/`PayGold`/`Improvise`/`IntentAction`/`InteractWith` verb set) is duplicated in `resolve_intent_decision`/`SemanticValidator.validate` and `gatekeeper._base_actions`; the copies must stay in sync | merged D49 diff (`adb4834`); D52 extended the duplicated predicate with `IntentAction` in both layers; `nl -ba src/socius_engine/orchestrator/validators.py | sed -n '333,350p;581,592p'`; `nl -ba src/socius_engine/orchestrator/gatekeeper.py | sed -n '177,196p'` (D51-shifted; D52-shifted; D59-shifted; D61-shifted; D73-shifted from `:148-166`); both layers pinned by `tests/unit/test_d49_movement.py::test_validator_in_transit_refusals_are_typed_and_repairable` and `::test_gatekeeper_in_transit_refuses_co_location_dependent_mapping` | low (maintenance; two-layer hardening consistent with TD-057) | **candidate** — not deduplicated: crossing the validator→mapper boundary is a refactor and direct `to_validated_actions(..., ctx=...)` callers rely on the gatekeeper copy; keep as documented duplication or revisit in a future code gate |
| TD-064 | `tools/prompt_manifest.py:65` | `DEFAULT_CONTEXT_BUDGET = 1200` duplicates the production default `ContextBuilder`/`S1_BUDGET = 1200` (`src/socius_engine/orchestrator/context_builder.py:69`; D76-shifted from `:40`; D74-shifted from `:31`; D57-shifted from `:23`; D72-shifted from `:60`); if `S1_BUDGET` changes and the tool constant is not updated, the manifest's default mock run would keep hashing 1200 while the production default moved | merged D70 diff (`450f920`, implementation `e1998c2`/`4e9d3e9`); `tools/prompt_manifest.py:65,634,777` (D74-shifted from `:65,599,742`; D72-shifted from `:60,449,591`); `context_builder.py:69,168-171` (D76-shifted from `:40,147-150`; D74-shifted from `:31,130-133`; D57-shifted `budget_for`; `S1_BUDGET` was already at `:31`); `tests/unit/test_prompt_manifest.py:150` (D72-shifted from `:110-116`) pins `max_context_tokens == 1200` | low (maintenance; manifest default could drift from the production default) | **candidate** — not changed: a `tools/` change is outside the docs-only cleanup scope; align the default with `S1_BUDGET` (value-preserving today) or document the deliberate fixed baseline in the next tooling/code gate |
| TD-065 | `benchmarks/harness/ab_external.py:297-373` | `_UsageMeter` explicitly defines pass-through `probe`/`warmup`/`resolve_model_id`/`close` methods. `probe` is production-used (TurnRunner/MemorySynthesizer capability probe through the meter), but `warmup`, `resolve_model_id` and `close` are only exercised by `tests/unit/test_ab_external.py::test_usage_meter_forwards_client_attributes`: `_run` calls probe/resolve/close on the unwrapped client before wrapping or in `finally`, and `__getattr__` already forwards unknown attributes | merged D70 diff (`450f920`, implementation `e1998c2`/`4e9d3e9`); `ab_external.py:297-373` (pass-through methods `:343-356`; D50-shifted from `:249-269`; D56-shifted from `:226-285`; D71-shifted; D75-shifted from `:291-367`/`:337-350`); `ab_external.py:760-768,954-961` (D76-shifted from `:750-758,944-951`; probe/resolve head and finally close; D50-shifted from `:461-506,598-603`; D56-shifted from `:471-496,619-629`; D71-shifted; D75-shifted from `:695-703,888-895`); `tests/unit/test_ab_external.py:1603-1611` | none (explicit wrapper interface; not dead) | **candidate** — not removed: `probe` is live and the explicit wrapper methods keep the client interface/type surface clear; removing the test-pinned pass-throughs is an interface simplification for a future code gate or explicit approval |

| TD-066 | `benchmarks/harness/ab_external.py:1431-1433`, `benchmarks/harness/metrics.py:2755-2757` | `_logical_arm_group` duplicates `_arm_group`: both apply `re.sub(r"_s\d+$", "", arm)` to strip a `_s<digits>` seed suffix for matrix/degradation grouping; its own docstring says it mirrors `degradation_from_summaries`, so the two copies can drift | merged D50 diff (`8c6950d`, feature `7dfd6a2`); `rg -n 'def _logical_arm_group|def _arm_group' benchmarks` finds both definitions; `ab_external.py:1188` (used at `:1311`); D51-shifted; D52-shifted to `ab_external.py:1019-1021` and `metrics.py:1894-1896`; D54-shifted `metrics.py` to `:1898-1900`; D56 shifted them to `ab_external.py:1188-1190` (used at `:1311`) and `metrics.py:2153-2155`; D57 shifted the metrics `_arm_group` to `:2166-2168` (used at `:2311`); D71 shifted them to `ab_external.py:1347-1349` (used at `:1685`); D75 shifted the `ab_external.py` definition to `:1421-1423` (used at `:1759`) and `metrics.py:2755-2757` (used at `:2900`; D74-shifted from `:2774-2776`); D76 shifted the `ab_external.py` definition to `:1431-1433` (used at `:1769`); grouping pinned by `tests/unit/test_d50_evaluation.py::test_degradation_split_pooling_order_and_baseline_report` and `::test_run_matrix_evaluation_and_degradation_aggregate_deterministic` | low (maintenance duplication) | **candidate** — not deduplicated: sharing one helper crosses the metrics/ab_external module boundary (same class as TD-054); keep as documented duplication or revisit in a future code gate |
| TD-067 | `benchmarks/harness/metrics.py:2836-2838` vs `:440-442` | New `_merge_counts` duplicates the existing `_merge_histogram`: identical `target[key] = target.get(key, 0) + value` loop; `_merge_counts` is used only by new `_pool_degradation`, while `_merge_histogram` already serves the metrics builder | merged D50 diff (`8c6950d`); `rg -n 'def _merge_(counts|histogram)' benchmarks/harness/metrics.py`; uses at `metrics.py:2859-2862` and `:3023-3024` (D74-shifted from `:2878-2881`/`:3042-3043`; D51-shifted; D52-shifted; D54-shifted; D56-shifted from `:2002-2005`/`:2159-2160`; D57-shifted from `:2257-2260`/`:2421-2422`; D71-shifted from `:2247-2249`/`:308-310`/`:2270-2273`/`:2434-2435`, and the histogram is at `:440-442`, D74-shifted from `:458-460`) | none (pure helper duplicate) | **candidate** — not removed: a `benchmarks/harness` edit is not docs-only and needs a companion `tests/` change to stay benchmark-neutral (`tools/audit_repo.py::_benchmark_neutral`, TD-013); defer to the next code gate or explicit approval |
| TD-068 | `benchmarks/harness/ab_external.py:1939-1956` | `assemble_matrix(..., retry_attempts: int = 3)` accepts an unused parameter and immediately does `del retry_attempts` "accepted for signature parity"; no caller passes it (CLI and tests call without), while `run_matrix`/`_execute_arm` use their own `retry_attempts` | merged D50 diff (`8c6950d`); `rg -n 'retry_attempts' benchmarks/harness/ab_external.py tests/unit/test_d50_evaluation.py`; `assemble_matrix` docstring `:1947-1956`; calls at `:3043` and `tests/unit/test_d50_evaluation.py:673,698,716` (D51-shifted; D52-shifted; D56-shifted from `:1308-1325`/`:1316-1323`/`:2368`; D71-shifted from `:1477-1494`/`:1485-1492`/`:2558`; D75-shifted the definition/docstring/call from `:1855-1872`/`:1863-1871`/`:2946`; D76-shifted the definition/docstring/call from `:1929-1946`/`:1937-1945`/`:3033`) | low (public helper API) | **candidate** — not removed: dropping the unused parameter is an interface simplification that needs explicit approval or a future code gate |
| TD-069 | `benchmarks/harness/metrics.py:1376-1423,1854-1929` | `scenario_movement` and `_transit_at_horizon` both parse/validate `from`/`to`/`travel_ticks` (bool rejection, int coercion, malformed-entry skip) with duplicated logic, differing only in input shape (`CONNECTS` fixture edges vs the movement descriptor's `connections`) | merged D50 diff (`8c6950d`); `nl -ba benchmarks/harness/metrics.py | sed -n '1039,1087p;1516,1592p'` (D74-shifted from `'1057,1105p;1535,1611p'`; D51-shifted; D52-shifted; D54-shifted; D56-shifted from `:1049-1096`/`:1527-1602`; D71-shifted to `:1376-1423`/`:1854-1929`); both paths pinned by `tests/unit/test_d50_evaluation.py::test_scenario_movement_reads_fixture_without_touching_scenario_effects` and `::test_evaluation_movement_replay_transit_and_cumulative_arrival_errors` | low (maintenance duplication) | **candidate** — not deduplicated: a shared parser would couple fixture and descriptor shapes; keep as documented duplication or revisit in a future code gate |
| TD-070 | `tests/unit/test_d50_dialogue.py:136-137` | Test helper `_ctx(root: str = "barris")` contains `other = "kael" if root == "barris" else "barris"`, but every call is `_ctx()` with the default, so the non-`barris` branch is unexercised test-only code | merged D50 diff (`8c6950d`); `rg -n '_ctx\(' tests/unit/test_d50_dialogue.py` finds only `_ctx()` (the runner default); no behavioural effect | none (test-only dead branch) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): simplified the dead `_ctx(root=...)` branch to the fixed `barris`/`kael` helper in `tests/unit/test_d50_dialogue.py:136-149`; revert test `tests/unit/test_d61_tech_debt.py::test_removed_dead_test_items_stay_removed[TD-070]` |
| TD-071 | `src/socius_engine/simulation/scripted_inference.py:23-24` | Stale comment says the dialogue cycles stay below `DIALOGUE_SIMILARITY_THRESHOLD` `(0.85)`; D50/D21-a set the live `DIALOGUE_SIMILARITY_THRESHOLD = 0.65` (`turn.py:96`, D74-shifted from `:95`; earlier row cited `:87`; D55-shifted from `:73`) | merged D50 diff (`8c6950d`, feature `7dfd6a2`); `turn.py:96`; D74-shifted from `:95` (earlier row cited `:87`); D55 added `INTERACTIVE_MAX_ATTEMPTS = 2` below `MAX_ATTEMPTS` (`:74-76`), shifting the threshold from `:73` to `:87`; `tests/unit/test_scripted_inference.py:62` uses the imported threshold; cleanup-D50 Round 102 audit flagged the direct comment-only edit as unapproved (no TD entry) | none (comment wording only) | **candidate** — not changed in cleanup-D50: reverted the unauthorised comment-only `src/` edit (Round 102 blocker 1); deferred to the next code gate with TD-056 so stale source comments are fixed in one source change |
| TD-072 | `src/socius_engine/graph/writer.py:819` | D51 added the optional `"what"` binding to `_params`, but no Cypher template references `$what` (`rg -n '\$what\b' src/socius_engine/graph/cypher` is empty); `T17_improv_event` uses `$summary`, and `_params` already copies `what` from `action.params` via `params.update` (the gatekeeper always supplies it for `improv`) | merged D51 diff (`15078dc`); `writer.py:815-853` (`what` at `:819`; D73-shifted from `:766-805`/`:770`; D59-shifted from `:662`; D58-shifted from `:660`; D62-shifted to `:804-843`/`:808`); `rg` placeholder scan over `src/socius_engine/graph/cypher`; `T17_improv_event.cypher:1-34`; same harmless-unused-binding class as TD-047/TD-061 | none (harmless unused binding) | **candidate** — not deleted: source deletion outside the docs-only cleanup scope; removal is benchmark-neutral and needs an explicit architect decision or the next code gate |
| TD-073 | `src/socius_engine/domain/conditions.py:202` | The final `return None` in `evaluate_condition` is unreachable for a validated `TaskCondition`: `kind` is a closed four-member literal (`at`, `item_at`, `item_owned`, `debt_amount`) and every branch returns earlier | merged D51 diff (`15078dc`); `conditions.py:169-202`; `TaskCondition.kind` literal `:38`; same defensive-fallback class as TD-033/TD-038 | low (defensive fallback) | **candidate** — not deleted: source/type change outside the docs-only cleanup scope; hand to a future code/type gate or explicit approval |
| TD-074 | `src/socius_engine/orchestrator/validators.py:253-300` | `_cypher_leak_pointer` (`:298-299`) tests `getattr(action, "dialogue", "")` for the `/action/dialogue` pointer while the leak scan `_decision_text` (`:253-272`) scans `decision.dialogue` (`:256-257`) and not `action.dialogue`; a leak only in `decision.dialogue` falls through to the `/rationale` default, and one only in `action.dialogue` is not scanned (pre-existing D41 scan scope); D52 added intent branches at `:261-270,284-291` and a pre-resolution leak check at `:351-384` (see TD-077) | merged D51 diff (`15078dc`); `validators.py:253-300,351-384,775-784` (D59-shifted; D61-shifted; D73-shifted from `:768-777`); `domain/decision.py:362,368-373` (D56-shifted from `:252,258-263`; D58-shifted from `:254,260-265`); `domain/actions.py:56-59`; `tests/unit/test_d51_improv_conditions.py::test_cypher_leak_scan_covers_improvise_what_and_points_at_it` covers only `/action/what` | low (diagnostic pointer accuracy; no prompt/commit effect) | **candidate** — not changed: aligning the pointer with the scan is a behavioural refinement for a future code gate |
| TD-075 | `src/socius_engine/graph/cypher/read/T21_delivery_guard.cypher` | After D51 the writer's canonical closure guard is `CONDITION_TEMPLATE_BY_KIND` (T22..T25), so `T21_delivery_guard` has no production caller in `src/`; it is referenced only by tests (`tests/integration/test_d51_improv_conditions.py:456,490`, `tests/unit/test_d48_world_effects.py:498-499,517`, `tests/unit/test_d51_improv_conditions.py:710`) and the query registry, and the D51 contract explicitly retains it as the T21↔T23 equivalence reference (`TASKS.md:250`) | merged D51 diff (`15078dc`); `rg -n 'T21_delivery_guard' src tests`; `writer.py:281-296` (`CONDITION_TEMPLATE_BY_KIND` loop at `:288`; D62-shifted from `:271-286`) | low (test-only template, intentionally retained) | **candidate** — not deleted: the D51 contract deliberately keeps it for the equivalence proof; removal needs an architect decision in a future code gate |
| TD-076 | `src/socius_engine/orchestrator/validators.py:304-311,426-432` | The D52 `IntentDecisionResolution` fields `decision` and `raw_intent` are populated (`:425-431`, `raw_dict` at `:331`) but never read in `src/`, `tests/` or `benchmarks/`; `turn.py:763-767` reads only `action_type`/`rule_id`/`bound_params` (`:764-766`; D62-shifted from `:1557-1561`/`:1558-1560`, D74-refreshed from stale `:1300-1306`/`:1303-1305`, D73-shifted from `:1295-1301`/`:1298-1300`; D55-shifted from `:1275-1281`) and `validators.py:566` discards the whole object (`_resolution`) | merged D52 diff (`735e0f0`, feature `3b350e9`); D55 shifted the `resolved_action_diag` block to `turn.py:1295-1301` (reads `:1298-1300`); D73 shifted it to `turn.py:1300-1306` (reads `:1303-1305`); `rg -n '\bresolution\.\|IntentDecisionResolution\(\|\.raw_intent\b' src tests benchmarks` finds only `action_type`/`rule_id`/`bound_params` reads, plus `ResolvedIntent.raw_intent` (`domain/intent.py:152,249`), which is test-pinned at `tests/unit/test_d52_affordances_intent.py:638` | none (unused internal dataclass fields; exported in `validators.__all__`) | **candidate** — not removed: source/API cleanup outside docs-only scope; `ResolvedIntent.raw_intent` stays (test-pinned), only the resolution fields are candidates; hand to the next code gate or explicit approval |
| TD-077 | `src/socius_engine/orchestrator/validators.py:261-270,284-291` | D52 added `IntentAction` branches to private `_decision_text` and `_cypher_leak_pointer`, but both helpers are only called at `validators.py:775,778` (D59-shifted from `:770,773`; D61-shifted from `:774,777`; D73-shifted from `:768,771`) after `SemanticValidator.validate` pre-resolves any `IntentAction` through `resolve_intent_decision` (`:557-576`), which already leak-checks the intent fields at `:351-384` and returns a non-`IntentAction` decision (or a failure); no test calls either helper directly | merged D52 diff (`735e0f0`); `rg -n '_decision_text\|_cypher_leak_pointer' src tests` finds only the definitions and the two post-resolution calls; `resolve_intent_decision` always maps to a typed action from `_TARGET_ACTION_MODELS` (`domain/intent.py:52-61`), never `INTENT` | low (defensive/dead branch; removal is a source change) | **candidate** — not deleted: could be retained as defence-in-depth; needs explicit approval or a future code gate |
| TD-078 | `src/socius_engine/domain/intent.py:100-102,206-210,213-219,236-238` | Defensive/duplicated guards in the D52 resolver are unreachable for validated inputs: `IntentRule.action: IntentActionType` covers every `_TARGET_ACTION_MODELS` key so `if model is None` at `:101`/`:237` cannot fire; `resolve_intent` re-checks `slot in INTENT_SLOT_TOKENS` at `:214`/`:218` after `IntentRule._validate_binding` already enforces it (`:115-120`); the quantity bool/range check at `:208` mirrors the validated `Intent.quantity` field (`domain/actions.py:136,152-159`); `_resolve_reference`'s blank check at `:168-169` mirrors `Intent._ref_not_blank` (`domain/actions.py:145-150`) | merged D52 diff (`735e0f0`); `domain/intent.py:79-135,147-180,184-242`; `domain/actions.py:128-160`; same defensive-guard class as TD-033/TD-073 | low (defensive guard; public `resolve_intent` may still receive hand-built `IntentRule` models) | **candidate** — not deleted: a source change outside the docs-only cleanup; hand to a future code/type gate or explicit approval |
| TD-079 | `src/socius_engine/orchestrator/turn.py:363-477` | D52 `_commit_recorded` duplicates the commit/report path from `run_prepared` (gatekeeper `commit_turn` + `TurnRejected` degraded report, `MoveTo` `register_move_route`, `executor.to_command`, `AgentTurnReport` + `dropped_proposal_reasons` assembly) and always writes `raw_intent=None`/`resolved_action=None` (`:403-404`, `:462-463`), so replay drops the D52 diagnostics recorded on the original turn (disclosed in audit Round 106) and the copies can drift | merged D52 diff (`735e0f0`); D55 shifted `_commit_recorded` to `turn.py:904-1011` (the two `raw_intent=None`/`resolved_action=None` pairs at `:937-938` and `:996-997`) and the normal commit/report path in `run_prepared` to `:1420-1563`; D59 shifted `_commit_recorded` to `:1149-1256` (pairs at `:1182-1183` and `:1241-1242`) and the normal commit/report path to `:1665-1773`/`:1775-1800`; D73 shifted `_commit_recorded` to `:1154-1261` (pairs at `:1187-1188` and `:1246-1247`) and the normal commit/report path to `:1670-1778`/`:1780-1805`; D74 shifted `_commit_recorded` to `:1164-1271` (pairs at `:1197-1198` and `:1256-1257`) and the normal commit/report path to `:1680-1788`/`:1790-1815`; D62 shifted `_commit_recorded` to `:1170-1284` (pairs at `:1210-1211` and `:1269-1270`) and the normal commit/report path to `:1698-1811`/`:1813-1838`; `turn.py:363-477` vs `:889-1034`; `tests/unit/test_d52_affordances_intent.py::test_replay_commits_recorded_decision_without_calling_resolver`; audit Round 106 non-blocking observation on replay diagnostics | low–medium (maintenance duplication + diagnostics fidelity, no behaviour change pinned on the empty replay diagnostics) | **candidate** — not refactored: unifying the commit path or preserving replay diagnostics is a code-gate change; keep as documented duplication until then |
| TD-080 | `src/socius_engine/api/adapter_loading.py:96-98` | Private helper `_registered_adapter_names()` has no caller anywhere and is not exported in `__all__` | merged D53 diff (`0b1a2f6`, feature audited Round 108 PASS at `b103bf3`); `rg -n '_registered_adapter_names' src tests benchmarks tools docs` finds only the definition; `git log -S '_registered_adapter_names'` shows `0b1a2f6` introduced it | none (private dead helper; a deletion is benchmark-neutral per TD-013) | **candidate** — not deleted in cleanup-D53: the cleaner's approval-queue write was denied by the sandbox (`.runtime/approvals/D53.jsonl`, `EPERM`), so the delete/keep decision is unrecorded; 3-line private-helper removal for the next code gate or explicit architect approval |
| TD-081 | `src/socius_engine/api/engine.py:258-268` | Private helper `_close_all()` has no caller anywhere and is not exported in `__all__`; `SociusEngine.close` inlines its own error-collecting close loop (`:1380-1396`, D59-shifted from `:931-948`; D54-shifted from `:301-322`/`:289-309`; D56-shifted from `:684-705`; D57-shifted from `:685-706`; D58-shifted from `:698-719`) and `_cleanup_setup` (`:1631-1650`, D59-shifted from `:1183-1202`; D54-shifted from `:499-518`/`:487-506`; D56-shifted from `:907-926`; D57-shifted from `:909-928`; D58-shifted from `:934-953`) calls `_close_resource` per resource, so the helper is unreachable dead code | merged D53 diff (`0b1a2f6`); `rg -n '_close_all' src tests benchmarks tools docs` finds only the definition; `git log -S 'async def _close_all'` shows `0b1a2f6` introduced it; D54 shifted the helper to `:174-184`; D55 shifted it to `:229-239`; D56 shifted it to `:230-240`; D57 shifted it to `:231-241`; D58 shifted it to `:250-260`; D59 shifted it to `:258-268` | none (private dead helper; a deletion is benchmark-neutral per TD-013) | **candidate** — not deleted in cleanup-D53: the cleaner's approval-queue write was denied by the sandbox (`.runtime/approvals/D53.jsonl`, `EPERM`), so the delete/keep decision is unrecorded; private-helper removal for the next code gate or explicit architect approval |
| TD-082 | `src/socius_engine/cli/commands/common.py:32` (`__all__` entry `:24`) | `WORLD_DIR` is now unused: D53 switched `scenario_path('demo')` (`:46`) to `graph.resources.demo_fixture_path()`, and `rg -n 'WORLD_DIR'` (excluding `.venv`/lockfiles) finds only the definition and its `__all__` entry; the constant existed since M0-M3 (`81f347b`) | merged D53 diff (`0b1a2f6`); `git log -S 'WORLD_DIR' -- src/socius_engine/cli/commands/common.py`; `cli/commands/common.py:24,32,46` | low (public module export: removing it changes `socius_engine.cli.commands.common.__all__`) | **candidate** — not deleted in cleanup-D53: public export and no recorded decision (approval-queue write denied, `EPERM`); delete/keep for the architect or the next code gate |
| TD-083 | `src/socius_engine/api/adapter_loading.py:287-297,315-323,333-345,351-359`, `src/socius_engine/api/engine.py:1364-1372` | `validate_adapter` already reads capabilities (`:194`), then every resolution branch immediately calls `_read_capabilities(adapter, name=...)` a second time, and the four branches repeat the same `_instantiate`/`validate_adapter`/`_read_capabilities`/`AdapterInfo` sequence; `SociusEngine.inspect_adapter` re-reads `self.adapter.capabilities` and rebuilds `AdapterInfo` instead of reusing the stored `_adapter_info` | merged D53 diff (`0b1a2f6`); `nl -ba src/socius_engine/api/adapter_loading.py | sed -n '287,360p'`; `nl -ba src/socius_engine/api/engine.py | sed -n '1364,1372p'` (D55-shifted from `:291-299`/`:279,288p`; D56-shifted from `:674-682`; D57-shifted from `:675-683`; D58-shifted from `:688-696`; D59-shifted from `:916-924`) | low (maintenance duplication; capabilities could drift between construction and inspection) | **candidate** — not refactored: consolidating the resolution branches is a source refactor that adds executable `src/` lines (not benchmark-neutral, TD-013), so it belongs to a future code gate |
| TD-084 | `src/socius_engine/graph/provisioning.py:1-12,79-90` | The module docstring and `provision_role_users` docstring repeat the same Neo4j 5.26 Community RBAC/`READ_ACCESS` disclosure nearly verbatim | merged D53 diff (`0b1a2f6`); `sed -n '1,12p;79,90p' src/socius_engine/graph/provisioning.py` | none (docstring duplication only) | **candidate** — not changed: a `src/` docstring edit adds non-`#` lines that trip `tools/audit_repo.py::_benchmark_neutral` (bench-stamp FAIL, same class as TD-030); defer to the next code gate |
| TD-085 | `tests/unit/test_d53_packaging.py:141-142` | `for name in ("worker",):` iterates a one-element tuple in `test_p4_compose_app_profile_is_worker_only_with_healthcheck_and_shutdown`; the loop adds nothing over a direct assertion | merged D53 diff (`0b1a2f6`); `nl -ba tests/unit/test_d53_packaging.py | sed -n '139,144p'` | none (test-only redundancy; tests are outside the bench-stamp diff) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): replaced the one-element `for name in ("worker",)` loop with a direct assertion (`tests/unit/test_d53_packaging.py:138-143`); revert test `tests/unit/test_d61_tech_debt.py::test_removed_dead_test_items_stay_removed[TD-085]` |
| TD-086 | `src/socius_engine/api/mock.py:32-35` | `AgentMockInference` stores `self._agents = list(agents)` but only reads the attribute inside `__init__` (`first = self._agents[0] ...` and the decision loop); no later method or test reads `self._agents`, so it is a retained attribute that carries no state needed after construction (moved verbatim from `cli/commands/run.py` by D53) | merged D53 diff (`0b1a2f6`); `rg -n '_agents\b' src/socius_engine/api/mock.py src/socius_engine/inference/mock.py src/socius_engine/simulation/scripted_inference.py` finds only the three `__init__` uses; pre-D53 source `git show db9a756:src/socius_engine/cli/commands/run.py` has the same three lines; D73 shifted the attribute lines to `:31-34` (docstring +1 line) | none (write-only-after-init attribute; local variable would suffice) | **candidate** — not changed: source edit outside the docs-only cleanup scope (and it touches the mock backend's object shape); hand to the next code gate or explicit approval |

| TD-087 | `src/socius_engine/testing/skeleton.py:39,43,65` | `AdapterSkeleton._last_tick_end` is assigned in `__init__`, reset in `_initialize` and written in `on_tick_end`, but no method or test reads it (write-only private state) | merged D54 diff (`10367e1`, feature audited Round 111 PASS at `fac50f6`); `rg -n '_last_tick_end' src tests` finds only the three writes | none (private write-only state in the public reference skeleton) | **candidate** — not deleted: cleaner attempted a blocking approval-queue request for `cleanup-D54` but the sandbox denied the write to `.runtime/approvals/cleanup-D54.jsonl` (`EPERM`, same constraint as cleanup-D37/D47/D53), so the keep/delete decision is unrecorded; private-attribute removal for a future code gate or explicit architect approval |
| TD-088 | `src/socius_engine/testing/conformance.py:303,318-320,338-340,386` | `run_adapter_conformance` repeats the same `ConformanceReport(adapter=..., checks=tuple(checks), failures=tuple(failures))` construction on the construction, protocol, capabilities and final return paths; the four copies can drift in field/ordering choices | merged D54 diff (`10367e1`); D60 added `_coerce_point`/`_check_coordinates` above the runner and shifted the returns from `:248,263-265,282-284,323` to `:303,318-320,338-340,386`; `nl -ba src/socius_engine/testing/conformance.py | sed -n '295,390p'`; `tests/unit/test_d54_testing_kit.py` pins the report fields | low (maintenance duplication; no behaviour change intended) | **candidate** — not refactored: consolidating the returns is a source refactor beyond the docs-only cleanup scope and the approval queue write was denied; next code gate or explicit architect approval |
| TD-089 | `tests/unit/test_d54_recorded_ingress.py:202-224` | The test oracle `_expected_id` re-implements the canonical payload JSON composition used by `TickEngine._external_row` (`src/socius_engine/orchestrator/tick_ingress.py:96-163`, D62-refreshed from stale `:792-859`; D59-shifted it to `:1253-1320`; D58-shifted from `:783-837`; D57-shifted from `:778-832`; D56-shifted from `:775-829`; D55-shifted from `:612-633`) to compute deterministic event ids; the test intentionally computes ids independently, but the two copies can drift if the payload shape changes | merged D54 diff (`10367e1`); `rg -n 'def _expected_id|canonical_payload = json.dumps' tests/unit/test_d54_recorded_ingress.py src/socius_engine/orchestrator/tick_ingress.py` | low (test-oracle maintenance; no production code effect) | **candidate** — not deduplicated: keeping an independent test oracle is deliberate; share only the canonical-payload helper in a future code/test gate if desired |
| TD-090 | `src/socius_engine/api/engine.py:1311` | `if isinstance(self._tick_engine, TickEngine):` in `SociusEngine.rewind` always takes the true branch: `SociusEngine.__init__` requires `tick_engine: TickEngine` (`:281`) and `self._tick_engine` is assigned once (`:326`, no other assignment in `src/` or `tests/`) (D56-shifted from `:260`/`:288`; D57-shifted from `:261`/`:289`; D58-shifted from `:262`/`:290`; D59-shifted from `:864`), so the false branch is dead | merged D55 diff (`aa9a805`, feature audited Round 113 PASS at `a4158f4`); `nl -ba src/socius_engine/api/engine.py | sed -n '1307,1320p'` (D59-shifted from `:856,872p`; D58-shifted from `:628,642p`); `rg -n '_tick_engine\s*=' src tests`; same defensive-guard class as TD-033/TD-037/TD-038/TD-051/TD-053/TD-059 | low (always-true defensive guard; deletion is a source-only, benchmark-neutral change) | **candidate** — not deleted in cleanup-D55: the cleaner attempted a blocking approval-queue request for cleanup-D55 but the sandbox denied the write to `.runtime/approvals/cleanup-D55.jsonl` (`EPERM`, same constraint as cleanup-D37/D47/D53/D54), so the delete/keep decision is unrecorded; one-line guard removal for the next code gate or explicit architect approval |
| TD-091 | `benchmarks/harness/latency_probe.py:85-88` | `try: from socius_engine.orchestrator.turn import INTERACTIVE_MAX_ATTEMPTS / except ImportError: INTERACTIVE_MAX_ATTEMPTS = 2` was written while D55 was landing ("independent of the orchestrator landing order"); after the D55 merge the import always succeeds, so the `except ImportError` fallback is dead in-repo | merged D55 diff (`aa9a805`); `nl -ba benchmarks/harness/latency_probe.py | sed -n '82,90p'`; `rg -n 'INTERACTIVE_MAX_ATTEMPTS' src/socius_engine tests benchmarks`; `src/socius_engine/orchestrator/turn_constants.py:16` defines the constant (D74-refreshed from stale `:76`) | low (dead fallback branch; simplifying the import is a `benchmarks/harness` edit, which needs a companion `tests/` change to stay benchmark-neutral per `tools/audit_repo.py::_benchmark_neutral`, TD-013) | **candidate** — not changed: the approval-queue write for cleanup-D55 was denied (`EPERM`), and a `benchmarks/harness` edit is not a docs-only change; simplify the import in the next code/test gate or with explicit architect approval |
| TD-092 | `src/socius_engine/api/session.py:70-73` (`__all__` entries `:43-46`) | `SESSION_MANIFEST_FILE`/`SESSION_TRACE_FILE`/`SESSION_DECISIONS_FILE`/`SESSION_EXTERNAL_EVENTS_FILE` are exported aliases of `MANIFEST_FILE`/`TRACE_FILE`/`DECISIONS_FILE`/`EXTERNAL_EVENTS_FILE`, but nothing in `src/`, `tests/`, `benchmarks/`, `tools/` or `docs/` references the prefixed names (the module and tests use the short constants) | merged D55 diff (`aa9a805`); `rg -n 'SESSION_(MANIFEST|TRACE|DECISIONS|EXTERNAL_EVENTS)_FILE' src tests benchmarks tools docs` finds only the definitions and `__all__` entries in `session.py`; the comment calls them "Explicit aliases for hosts that prefer the prefixed names"; D58 shifted the definitions to `:69-72` and `__all__` entries to `:42-45`; D59 shifted the definitions to `:70-73` and `__all__` entries to `:43-46` | low (public module export: removing them changes `socius_engine.api.session.__all__`) | **candidate** — not deleted in cleanup-D55: public exports need a recorded architect/human decision (same class as TD-082), and the approval-queue write was denied (`EPERM`); keep or drop in the next code/API gate |
| TD-093 | `src/socius_engine/api/engine.py:208-225`, `src/socius_engine/orchestrator/tick_helpers.py:125-143` | `_normalise_external_target_ids` duplicates `_normalise_target_ids`: identical string/iterable/other branching, `None` skip and strip/drop-empty loop, differing only in return type (`list[str]` vs `tuple[str, ...]`); the tick-engine copy already exists for D36-T6 and `submit_external_event` re-implements it in the API layer, so the two can drift | merged D55 diff (`aa9a805`); `nl -ba src/socius_engine/api/engine.py | sed -n '208,225p'`; `nl -ba src/socius_engine/orchestrator/tick_helpers.py | sed -n '125,143p'` (D56-shifted from `:179-196`/`:194-212`; D57-shifted from `:180-197`/`:196-214`; D58-shifted from `:181-198`/`:197-215`; D59-shifted from `:200-217`/`:198-216`; D62-shifted to `:212-230`); `rg -n 'def _normalise_(external_)?target_ids' src` finds both definitions; `submit_external_event` pins the API-layer behaviour via `tests/unit/test_d55_interactive_profile.py` | low (maintenance duplication, same class as TD-040/TD-054/TD-066); note `tick_engine` also has a separate `_normalise_target_ids` for `Event` targets | **candidate** — not deduplicated: sharing one helper crosses the `api/engine.py` → `orchestrator/tick_engine.py` module boundary (a refactor), and the approval-queue write was denied (`EPERM`); keep as documented duplication or revisit in a future code gate |
| TD-094 | `src/socius_engine/api/engine.py:1474-1479`, `src/socius_engine/orchestrator/tick_engine.py:123-128` | The `interactive_system2_every` positive-int/`None` validation (bool rejection, non-int rejection, `< 1` rejection, same `ValueError` message) is implemented twice: `create_engine` validates the resolved throttle and `TickEngine.__init__` validates it again; the two copies can drift (e.g. one accepting a bool) | merged D55 diff (`aa9a805`); `nl -ba src/socius_engine/api/engine.py | sed -n '1470,1480p'`; `nl -ba src/socius_engine/orchestrator/tick_engine.py | sed -n '121,129p'` (D56-shifted from `:777-782`/`:238-243`; D57-shifted from `:778-783`/`:240-245`; D58-shifted from `:796-801`/`:244-249`; D59-shifted from `:1026-1031`/`:245-250`; D62-shifted to `:259-264`); `rg -n 'interactive_system2_every must be a positive int or None' src` finds both raises; `tests/unit/test_d55_interactive_profile.py` pins both rejection paths | low (maintenance; two-layer validation is intentional hardening consistent with TD-040/TD-052/TD-057) | **candidate** — not deduplicated: sharing validation across the API factory and the orchestrator constructor is a refactor, and the approval-queue write was denied (`EPERM`); keep as documented duplication or revisit in a future code gate |
| TD-095 | `src/socius_engine/orchestrator/tick_turns.py:192-210` | `_routine_records` filters deferred agents with `if agent_key not in active` (and builds `active = set(plan.active)`), but `ActivationPlan.active`/`.deferred` are disjoint by construction in all three scheduler paths (`ActivationScheduler.activate` `activation.py:142-167`, `_default_plan` `:214-221`, `fail_closed_plan` `active=()`) (D75-shifted from `:127-151`/`:198-205`), so the filter is an always-true defensive guard (reachable only for a custom plan subclass) | merged D56 diff (`d02ff11`, feature audited Round 118 PASS at `c3706ca`/`11e034f`); `nl -ba src/socius_engine/orchestrator/tick_turns.py | sed -n '192,210p'` (D57-shifted from `:1226,1244p`; D58-shifted from `:1235-1253`; D59-shifted from `:1257-1275`; D61-shifted from `:1718-1736`; D73-shifted from `:1716-1734`; D62-shifted to `:1824-1842`); `nl -ba src/socius_engine/orchestrator/activation.py | sed -n '141,168p;176,198p;212,226p'` (D75-shifted from `:126-152`/`:160-182`/`:196-210`); same defensive-guard class as TD-033/TD-037/TD-038/TD-051/TD-053/TD-059/TD-090 | low (always-true defensive filter; deletion is src-only and benchmark-neutral per TD-013) | **candidate** — not deleted in cleanup-D56: the cleaner attempted a blocking approval-queue request (`cleanup-D56` C-1) but the sandbox denied the write to `.runtime/approvals/cleanup-D56.jsonl` (`EPERM`, same constraint as cleanup-D37/D47/D53/D54/D55), so the delete/keep decision is unrecorded; filter/local removal for the next code gate or explicit architect approval; D57 shifted the method to `:1235-1253`, D58 shifted it to `:1257-1275`, and cleanup-D57/D58 approval-queue writes were also denied (`EPERM`) |
| TD-096 | `src/socius_engine/simulation/worldgen.py:347,401-403` | The D56 facts loop recomputes `loc = locs[i % len(locs)]`, duplicating the `LOCATED_IN` location derivation `loc = locs[i % len(locs)]["key"]` (`:74`); a change to agent-location selection in one loop can silently desync the `PRACUJE_W` fact from the agent's real location | merged D56 diff (`d02ff11`); `rg -n 'loc = locs' src/socius_engine/simulation/worldgen.py` finds both `:347` and `:403` (D73-shifted from `:74` and `:130`); `tests/unit/test_d56_worldgen.py::test_scale_20_file_matches_generator_exactly` pins the generated fixture byte-for-byte (`scenarios/scale-20.json`) | low (maintenance duplication in a deterministic generator; a value-preserving refactor is src-only and benchmark-neutral per TD-013) | **candidate** — not refactored in cleanup-D56: the cleaner attempted a blocking approval-queue request (`cleanup-D56` C-2) but the sandbox denied the queue write (`EPERM`); share one location derivation in a future code gate or with explicit architect approval |
| TD-097 | `benchmarks/harness/scale.py:163-164`, `benchmarks/harness/ab_external.py:889-904`, `src/socius_engine/cli/commands/bench.py:429-438` | Three callers build the injected trust-graph mapping differently: `scale.py` and `ab_external.py` call `trust_graph_shape(...)` (only `ab_external.py` passes `relationship_deltas`), while `bench.py` builds a partial `{nodes, edges, source}` dict inline (always reporting `relationship_deltas: 0`); `metrics._trust_graph_block` (`benchmarks/harness/metrics.py:2454-2494`, D74-shifted from `:2473-2513`; D71-shifted from `:1944-1978`); `ab_external.py:889-904` (D76-shifted from `:879-894`; D71-shifted from `:747-761`; D75-shifted from `:823-838`) then re-normalises and recomputes `mean_degree`/`density` for all three, and each caller wraps `repo.graph_shape()` in its own `try/except` with a different fallback | merged D56 diff (`d02ff11`); `rg -n 'trust_graph_shape|trust_graph=' benchmarks src`; `nl -ba src/socius_engine/cli/commands/bench.py | sed -n '425,445p'`; `tests/unit/test_d56_bench_society.py:30,63` and `tests/unit/test_d56_society_metrics.py:351` pin the shapes | low (maintenance duplication; consolidating is a harness/CLI refactor and `bench.py` is `src/`, so it needs a companion test to stay benchmark-neutral per TD-013) | **candidate** — not consolidated in cleanup-D56: the cleaner attempted a blocking approval-queue request (`cleanup-D56` C-3) but the sandbox denied the queue write (`EPERM`); keep as documented duplication or revisit in a future code gate |
| TD-098 | `tests/unit/test_d56_routine_tick.py:478-491` | `_FakeRoles.closed` is set `False` in `__init__` and `True` in `close()`, but no test reads the attribute (the wiring test only asserts `engine._tick_engine.scheduler.cognitive_budget == 7` and closes the engine), so the write-only attribute adds no coverage | merged D56 diff (`d02ff11`); `rg -n 'closed' tests/unit/test_d56_routine_tick.py` finds only `:482,491`; same write-only-state class as TD-086/TD-087 | none (test-only dead attribute) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): removed the write-only `_FakeRoles.closed` writes (`tests/unit/test_d56_routine_tick.py:478-491`); revert test `tests/unit/test_d61_tech_debt.py::test_removed_dead_test_items_stay_removed[TD-098]` |
| TD-099 | `tests/unit/test_d56_ab_scale.py:307-314` | `test_scale_scheduler_uses_cognitive_budget_and_default_stays_160` pins the `scale.py` scheduler wiring and `--cognitive-budget` default with `inspect.getsource(scale)` / `re.search(r'"--cognitive-budget"[^)]*default=160', source, re.DOTALL)` source-text assertions rather than parsing the argparse default or testing behaviour, so a formatting/refactor of the call site false-fails without a behaviour change | merged D56 diff (`d02ff11`); `nl -ba tests/unit/test_d56_ab_scale.py | sed -n '307,314p'` | none (test-only brittleness; no production effect) | **candidate** — not changed in cleanup-D56: the cleaner attempted a blocking approval-queue request (`cleanup-D56` C-4) but the sandbox denied the queue write (`EPERM`); replace with a behavioural/parsed-default assertion in a future test gate or with explicit approval |
| TD-100 | `src/socius_engine/cli/commands/bench.py:120-141` | `_society_block` lazily imports `benchmarks.harness.metrics` and carries an `except ImportError:` `sys.path.insert(Path(__file__).resolve().parents[4])` fallback; in-repo runs (CLI from the repo root, unit tests) import the harness module on the first try, so the fallback branch is not exercised by any test (same class as TD-091), and it couples the `src/` CLI to the repo layout | merged D56 diff (`d02ff11`); `nl -ba src/socius_engine/cli/commands/bench.py | sed -n '120,142p'`; `rg -n '_society_block|benchmarks.harness.metrics' src tests`; `tests/unit/test_d56_bench_society.py` exercises only `_summary_row` | low (dead-in-repo fallback in `src/`; simplifying it is a `src/` edit that needs a test to stay benchmark-neutral per TD-013) | **candidate** — not changed in cleanup-D56: the cleaner attempted a blocking approval-queue request (`cleanup-D56` C-5) but the sandbox denied the queue write (`EPERM`); simplify or keep in a future code gate or with explicit architect approval |
| TD-101 | `benchmarks/harness/scale.py:6,220-225` | The module docstring says "Pass ``--real-provider`` to run against ``LLM_BASE_URL`` instead", but `--real-provider` raises `SystemExit("--real-provider is not wired yet (M8 benchmarks)")` (its argparse help already says "(future)"); recorded as A10 observation 4 of the D56 audit, pre-existing | merged D56 diff (file touched for D56 but the docstring/flag are pre-existing); `nl -ba benchmarks/harness/scale.py | sed -n '1,10p;218,226p'`; `docs/engineering/AUDIT_ANSWERS.md` A10 #4 | none (docstring wording only; a `benchmarks/harness` edit needs a companion `tests/` change to stay benchmark-neutral per TD-013) | **candidate** — not changed in cleanup-D56: pre-existing and a `benchmarks/harness` docstring edit is not docs-only; correct the docstring or wire the flag in a future code gate |
| TD-102 | `src/socius_engine/telemetry/tracing.py:24-28`, `src/socius_engine/cli/commands/bench.py:346-396` | `TraceWriter` opens its file in append mode (`self.path.open("a", ...)`) while `socius bench` reuses an existing per-run output directory (`trace_path` under `out`), so re-running bench into an existing output directory appends to the previous trace (duplicate tick lines, slower consistency checks) instead of truncating/archiving; recorded as A10 observation 3 of the D56 audit (the re-stamp cleared the traces directory) | merged D56 diff (`d02ff11`); `rg -n 'self._file = self.path.open' src/socius_engine/telemetry/tracing.py`; `nl -ba src/socius_engine/cli/commands/bench.py | sed -n '341,401p'`; `docs/engineering/AUDIT_ANSWERS.md` A10 #3 | low–medium (observability/benchmark hygiene; changing the mode or archiving is a behavioural code-gate change, not a cleanup edit) | **candidate** — not changed in cleanup-D56: behavioural change outside docs-only cleanup scope; hand to a future code gate |

| TD-103 | `src/socius_engine/orchestrator/tick_constants.py:34` | `AMBIENT_CADENCE = 5` is now unreferenced after D57 derives the cadence from `ticks_per_day` (`max(1, self.ticks_per_day // 4)`); `rg -n 'AMBIENT_CADENCE' src tests benchmarks tools` finds only the definition, and the remaining `docs/` hits are historical/describe the pre-D57 constant | merged D57 diff (`d59f8f5`); `nl -ba src/socius_engine/orchestrator/tick_constants.py | sed -n '30,36p'; nl -ba src/socius_engine/orchestrator/tick_world.py | sed -n '57,60p'`; `_ambient_beat` still uses `AMBIENT_OFFSET` (`tick_world.py:59`, D62-shifted from `:1673`; D73-shifted from `:1645`; D59-shifted from `:1184`; D58-shifted from `:1162`); no test imports `AMBIENT_CADENCE`; D58 shifted the constant to `:93`; D59 shifted the constant to `:106`; D62 shifted the constant to `:107` | none (dead module constant; removal is src-only and benchmark-neutral per TD-013) | **candidate** — not deleted in cleanup-D57: the cleaner attempted a blocking approval-queue request (`cleanup-D57` C-1) but the sandbox denied the write to `.runtime/approvals/cleanup-D57.jsonl` (`EPERM`, same constraint as cleanup-D37/D47/D53/D54/D55/D56), so the delete/keep decision is unrecorded; delete the constant in the next code gate or with explicit architect approval |
| TD-104 | `tests/unit/test_d57_clock_granularity.py:276,285` | `_FakeRoles.closed` is set `False` in `__init__` and `True` in `close()`, but no test reads the attribute (the create_engine/CLI tests only monkeypatch the factory and never assert the close flag), so the write-only test-double attribute adds no coverage | merged D57 diff (`d59f8f5`); `nl -ba tests/unit/test_d57_clock_granularity.py | sed -n '272,287p;340,415p'`; `rg -n 'closed' tests/unit/test_d57_clock_granularity.py` finds only the writes; same write-only-state class as TD-086/TD-087/TD-098 | none (test-only dead attribute) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): removed the write-only `_FakeRoles.closed` writes (`tests/unit/test_d57_clock_granularity.py:272-285`); revert test `tests/unit/test_d61_tech_debt.py::test_removed_dead_test_items_stay_removed[TD-104]` |
| TD-105 | `src/socius_engine/config/settings.py:26-101,180-204` | `_TicksPerDayEnvSource` and `_TicksPerDayDotEnvSource` duplicate `prepare_field_value` and both forward pydantic-settings' private `_init_state` (plus the full constructor argument list) solely to decode env/`.env` text for `ticks_per_day`; audit A10 #2 notes a future `pydantic-settings` upgrade may require revisiting the private hook | merged D57 diff (`d59f8f5`), audit A10 #2; `nl -ba src/socius_engine/config/settings.py | sed -n '26,101p;180,204p'` (D75-shifted from `:177-201`); `tests/unit/test_d57_clock_granularity.py:316-326` pins env/`.env` decoding and programmatic `"20"` refusal | low (maintenance/private-hook coupling; consolidating or avoiding the private forwarding is a source refactor) | **candidate** — not refactored in cleanup-D57: queue write denied (`EPERM`, C-3); revisit in a future config code gate or explicit approval |
| TD-106 | `src/socius_engine/orchestrator/tick_constants.py:35`, `src/socius_engine/orchestrator/tick_world.py:58-59` | With the fixed `AMBIENT_OFFSET = 2`, derived cadences of 1 (`ticks_per_day = 4`) or 2 (`ticks_per_day = 8`) make `tick_id % cadence != 2` always true, so no ambient beat ever fires at those valid clock lengths; audit A10 #1 records the observation (the gate's recorded rule kept the existing offset) | merged D57 diff (`d59f8f5`), audit A10 #1; `nl -ba src/socius_engine/orchestrator/tick_constants.py | sed -n '31,36p'; nl -ba src/socius_engine/orchestrator/tick_world.py | sed -n '57,60p'` (D58-shifted from `:89,94p;1159,1164p`; D59-shifted from `:94,1183-1184`; D73-shifted from `:1642,1646p`; D62-shifted to `:108,1750-1751`); `tests/unit/test_d57_clock_granularity.py::test_ambient_cadence_is_derived_from_ticks_per_day` covers 20/40/12 | low–medium (behavioural edge at small valid clocks; changing it is a code-gate decision, not a cleanup edit) | **candidate** — not changed in cleanup-D57: queue write denied (`EPERM`, C-4); decide `min(2, cadence - 1)` or day-relative offset in a future code gate or explicit approval |
| TD-107 | `src/socius_engine/domain/day_clock.py:102-152,261`, `src/socius_engine/orchestrator/{context_builder,synthesizer,tick_engine}.py`, `src/socius_engine/api/engine.py:373-376,1191-1196,1444-1457,1553-1591`, `src/socius_engine/cli/commands/run.py:79-99,162-195` | The clock is threaded as a keyword-only `ticks_per_day` parameter through every derived helper and constructor rather than a central `Clock` value object; one source of truth is preserved at wiring (`SociusEngine.ticks_per_day` delegates to `TickEngine.ticks_per_day`), but parameter duplication can drift | merged D57 diff (`d59f8f5`), audit A10 #3; `rg -n 'ticks_per_day' src/socius_engine`; D58 shifted the engine refs from `:777-779,855-897` to `:359-361,746-750,1007-1143` and the run refs from `:86-90,132-169` to `:79-99,162-195`; D59 shifted the engine refs to `:373-376,1191-1196,1444-1457,1553-1591` | low (maintenance/style; a `Clock` object would be a cross-module refactor) | **candidate** — not refactored in cleanup-D57: queue write denied (`EPERM`, C-5); consider a central clock value object in a future code gate or explicit approval |
| TD-108 | `tools/prompt_manifest.py:64,78` (default 1-tick mock run; D74-shifted from `:64,74`; D72-shifted from `:60`), `src/socius_engine/orchestrator/context_builder.py:205-211` | The V1 prompt manifest runs a default 1-tick mock context, so a non-default `ticks_per_day` that changes the rendered `DZIEN` text only at later ticks is invisible to the 1-tick manifest; audit A7/A10 #4 discloses this blind spot and D57 deliberately left `CONFIG_FIELDS` unchanged | merged D57 diff (`d59f8f5`), audit A7/A10 #4; `rg -n 'CONFIG_FIELDS|mock_context_sha256|ticks' tools/prompt_manifest.py`; `docs/engineering/AUDIT_ANSWERS.md` A7/A10; D73 shifted the context_builder core lines to `:163-169`; D74 shifted `tools/prompt_manifest.py:74` to `:78` and the context builder core lines to `:180-186`; D76 shifted the context builder core lines to `:196-202` | low (prompt-manifest coverage gap; fixes are a tooling/code-gate change) | **candidate** — not changed in cleanup-D57: queue write denied (`EPERM`, C-6); parameterise a non-default mock tick in a future prompt-manifest/tooling gate if wanted |
| TD-109 | `src/socius_engine/cli/commands/bench.py` (bench CSV writer), `benchmarks/results/ablations/summary.csv`, `benchmarks/results/summary.csv` | The existing `socius bench` writer emits CRLF rows, so regenerated `benchmarks/results/**` CSVs trip `git diff --check` on trailing whitespace; audit A10 #5 records this as pre-existing artefact behaviour, deliberately not changed in D57 to keep the re-stamp diff to `commit`/`wall_s` only | merged D57 diff (`d59f8f5`), audit A10 #5; `git diff --check 617e030^1..617e030^2` on the re-stamped summaries; `docs/engineering/AUDIT_ANSWERS.md` A10 #5 | none (generated-artefact formatting; the cleaner may not edit `benchmarks/results/**` or generated artefacts) | **candidate** — not changed in cleanup-D57: queue write denied (`EPERM`, C-7); normalise the bench CSV writer in a future code gate (requires a re-stamp) |
| TD-110 | `src/socius_engine/api/engine.py:306-311,1484-1489` | The `max_pending_external_events` positive-int validation (bool rejection, non-int rejection, `< 1` rejection, same `ValueError` message) is duplicated in `SociusEngine.__init__` and `create_engine` | merged D58 diff (`644654f`); `nl -ba src/socius_engine/api/engine.py | sed -n '303,312p;1482,1490p'` (D59-shifted from `:295,304p;1033,1042p`); `tests/unit/test_d58_multi_client.py` pins both rejection paths; same two-layer validation class as TD-094 | low (maintenance; two-layer hardening is intentional) | **candidate** — not deduplicated in cleanup-D58: the approval-queue write to `.runtime/approvals/cleanup-D58.jsonl` was denied (`EPERM`, same constraint as cleanup-D37/D47/D53..D57), so the refactor/keep decision is unrecorded; share one validator helper in a future code gate or with explicit architect approval |
| TD-111 | `src/socius_engine/api/view.py:256-262` | In `TraceView.read_after`, the second `if report.session_id != resolved.session_id` guard is unreachable after `self._check_session(report)`: `self._session_id` is set to `resolved.session_id` (or already proven equal) before the loop, so `_check_session` has already raised for any mismatch | merged D58 diff (`644654f`); `nl -ba src/socius_engine/api/view.py | sed -n '227,263p'`; `tests/unit/test_d58_multi_client.py::test_trace_view_cursor_bounded_reads_visibility_and_identical_readers` pins mismatch refusal | low (redundant defensive guard; deletion is a source-only change) | **candidate** — not deleted in cleanup-D58: approval-queue write denied (`EPERM`); remove or keep as defence-in-depth in a future code gate or with explicit approval |
| TD-112 | `src/socius_engine/api/binding.py:185-186`, `src/socius_engine/api/view.py:164-170`, `src/socius_engine/api/driver_lock.py:155-157` | D58 introduced public convenience surfaces with no reference in `src/`, `tests/`, `benchmarks/`, `tools/` or `docs/`: `ClientBindingRegistry.__len__`, `TraceView.path`/`session_id` properties, and `DriverLock.trace_path`/`session_id` attributes (`DriverLockError.session_id` and lock metadata are separate) | merged D58 diff (`644654f`); `rg -n '__len__|view\.(path|session_id)|lock\.(trace_path|session_id)' src tests benchmarks tools docs` finds only the definitions; `docs/engineering/API.md` documents `TraceView.reopen_count`/`reopened` but not these properties | none (unreferenced public convenience surface; removal changes public attributes) | **candidate** — not removed in cleanup-D58: public API change needs a recorded decision and the approval-queue write was denied (`EPERM`); keep as documented convenience API or trim in a future API/code gate |
| TD-113 | `src/socius_engine/cli/commands/view.py:65-83,97-123` | `render_overview` is no longer called by production `socius view` (which uses `_render_overview_stream`); it remains exported in `__all__` and called only by `tests/unit/test_replay_view.py:82`, and the two renderers duplicate the table columns, row formatting (`_overview_cells` vs inline tuple) and summary counters and can drift | merged D58 diff (`644654f`); `rg -n '\brender_overview\b|_render_overview_stream' src tests docs`; `tests/unit/test_replay_view.py:12,82`; the D58 audit's `docs/engineering/AUDIT_ANSWERS.md:47` (historical line, the file is rewritten each gate) says `load_trace`/`render_overview`/`render_tick` stay compatible | low (test-pinned public compatibility helper; duplication maintenance) | **candidate** — not consolidated in cleanup-D58: approval-queue write denied (`EPERM`); either keep the legacy public renderer documented as a compatibility surface or have `render_overview` reuse `_overview_cells` in a future test/code gate |
| TD-114 | `src/socius_engine/api/driver_lock.py:112-141` | `_lock_is_stale` repeats the same `time.time() - lock_path.stat().st_mtime` / `OSError -> missing` / `>= MALFORMED_LOCK_STALE_SECONDS` block three times (malformed info, missing/invalid host, invalid pid); a helper would keep the stale-threshold rule in one place | merged D58 diff (`644654f`); `nl -ba src/socius_engine/api/driver_lock.py | sed -n '112,141p'`; stale-rule tests `tests/unit/test_d58_multi_client.py::test_driver_lock_file_contention_and_stale_recovery` | low (maintenance duplication inside a private helper; extraction is behaviour-preserving) | **candidate** — not refactored in cleanup-D58: approval-queue write denied (`EPERM`); consolidate in a future code gate or with explicit approval |
| TD-115 | `src/socius_engine/orchestrator/event_queue.py:21,29-34` | `EventQueue._seen` grows unbounded for the lifetime of an engine: every ingested event id is retained for dedup and never pruned (pre-existing hazard re-noted in the D58 survey/A10 #1) | merged D58 diff (`644654f`), audit A10 #1; `nl -ba src/socius_engine/orchestrator/event_queue.py | sed -n '18,40p'` | low–medium (unbounded in-memory set; bounded in practice by session length) | **candidate** — not changed in cleanup-D58: eviction/window semantics are a behavioural code-gate change; approval-queue write denied (`EPERM`) |
| TD-116 | `src/socius_engine/cli/commands/replay.py:23-60` | `replay_trace` still reads the entire trace via `path.read_text(...).splitlines()`; D58 streamed `socius view`/`TraceView` but left replay as a whole-file digest check (audit A10 #2) | merged D58 diff (`644654f`), audit A10 #2; `nl -ba src/socius_engine/cli/commands/replay.py | sed -n '32,61p'`; `docs/engineering/AUDIT_ANSWERS.md` A10 #2 | low (bounded-memory/streaming parity; replay stays read-only verification) | **candidate** — not changed in cleanup-D58: switching replay to `iter_trace_reports` changes parse/error semantics and needs a test/code gate; approval-queue write denied (`EPERM`) |
| TD-117 | `src/socius_engine/api/session.py:276-291,298-358` | `write_session_bundle` writes each bundle file atomically (temp + fsync + replace) with the manifest last, so no individual file is partial, but it is not a whole-bundle snapshot: a concurrent multi-file reader can observe files from different saves and must use `read_session_bundle` validation (audit A10 #3, documented in `API.md`) | merged D58 diff (`644654f`), audit A10 #3; `nl -ba src/socius_engine/api/session.py | sed -n '276,292p;298,358p'` (D59-shifted); `docs/engineering/API.md:401-411` (D75-shifted from `:384-394`) | low–medium (concurrent multi-file reader consistency; documented limitation) | **candidate** — not changed in cleanup-D58: whole-bundle atomicity/versioning is a behavioural/format change; approval-queue write denied (`EPERM`) |
| TD-118 | `src/socius_engine/api/view.py:275-305` | `TraceView.world_state()` streams the trace to the last complete row on every call (O(n) time, O(1) memory); there is no offset/index cache (audit A10 #4) | merged D58 diff (`644654f`), audit A10 #4; `nl -ba src/socius_engine/api/view.py | sed -n '275,305p'`; `tests/unit/test_d58_multi_client.py::test_trace_view_world_state_snapshot_and_rewrite_reopen` | low (performance only; snapshot semantics are correct) | **candidate** — not changed in cleanup-D58: caching/indexing is a behavioural/stateful view change; approval-queue write denied (`EPERM`) |
| TD-119 | `src/socius_engine/api/driver_lock.py:144-232` | `DriverLock` uses `O_CREAT|O_EXCL` + PID liveness rather than OS `flock`; two processes racing a stale takeover rely on the bounded retry and token-check release (audit A10 #5; local-filesystem trust boundary) | merged D58 diff (`644654f`), audit A10 #5; `docs/engineering/API.md:265-284` (D75-shifted from `:248-267`); `tests/unit/test_d58_multi_client.py::test_driver_lock_real_second_process_contention` | low (documented local-filesystem race window, not exercised by tests) | **candidate** — not changed in cleanup-D58: lock mechanism change is a behavioural/platform code gate; approval-queue write denied (`EPERM`) |
| TD-120 | `src/socius_engine/api/engine.py:343-352,941-1009` | Accepted-but-not-yet-ticked host submissions live only in the bounded in-memory pending queue (lost on process crash), while accepted-and-ticked keys rebuild from trace/bundle; a fresh engine on an existing trace rebuilds the idempotency ledger but still starts at `next_tick=0` (audit A10 #6) | merged D58 diff (`644654f`), audit A10 #6; `nl -ba src/socius_engine/api/engine.py | sed -n '343,352p;941,1009p'` (D59-shifted from `:335,350p;516,592p`); `docs/engineering/AUDIT_ANSWERS.md` A10 #6; D59 extends the same in-memory durability limitation to pending player inputs (TD-132) | low–medium (durability/restart UX; pending queue loss is crash-only) | **candidate** — not changed in cleanup-D58: queue durability and resume semantics are behavioural/API gate work; approval-queue write denied (`EPERM`) |
| TD-121 | `src/socius_engine/api/engine.py:1265-1272`, `src/socius_engine/api/view.py:181-207` | Rewind unlinks and recreates the trace; an open `TraceView` detects the inode change on POSIX (tested), while on Windows an open reader handle could make unlink fail — a temp+`os.replace` trace swap or generation token would harden it (audit A10 #7) | merged D58 diff (`644654f`), audit A10 #7; `docs/engineering/AUDIT_ANSWERS.md` A10 #7; `tests/integration/test_d58_multi_client.py:188` exercises POSIX reopen | low (Windows latch; POSIX covered) | **candidate** — not changed in cleanup-D58: platform behavior change outside docs-only cleanup; approval-queue write denied (`EPERM`) |
| TD-122 | `src/socius_engine/api/engine.py:1490-1499`, `src/socius_engine/api/worker.py:1-10` | The worker default trace path moved from `<base>/<scenario>-<seed>/trace.jsonl` to the session-scoped `worker:<seed>` path; it is documented in `API.md` but no pinned test referenced or pins the worker path (audit A10 #8) | merged D58 diff (`644654f`), audit A10 #8; `docs/engineering/API.md:287-289` (D75-shifted from `:270-272`); `docs/engineering/AUDIT_ANSWERS.md` A10 #8 | low (documented behaviour without a regression pin) | **candidate** — not changed in cleanup-D58: adding a worker path pin is a test addition for a future test/code gate; approval-queue write denied (`EPERM`) |
| TD-123 | `src/socius_engine/cli/commands/view.py:130-181` | `socius view --limit` has two meanings: without `--from-tick` it is the historical last-N tail (streaming ring), with `--from-tick` it is a bounded cursor read (stops after M rows); an explicit `--tail N` would remove the dual meaning (audit A10 #9) | merged D58 diff (`644654f`), audit A10 #9; `docs/engineering/API.md:329-335` (D75-shifted from `:312-318`); `tests/unit/test_d58_multi_client.py::test_iter_trace_reports_is_bounded_and_cli_view_streams_from_cursor` | low (CLI UX ambiguity, pinned by tests) | **candidate** — not changed in cleanup-D58: CLI flag semantics are a user-facing code gate; approval-queue write denied (`EPERM`) |
| TD-124 | `src/socius_engine/domain/decision.py:484`, `docs/engineering/API.md:503-506` | `PlayerReceiptStatus` includes the literal `"duplicate"`, but no player receiver/producer emits `status="duplicate"`: duplicate submissions return `rejected` with `duplicate_pending`/`pending_conflict` (`api/engine.py:543,742`), and `"duplicate"` is used only by the D58 `ExternalEventReceipt` path (`api/engine.py:969`); `API.md` enumerates only `accepted`/`queued`/`rejected`/`deferred` for `PlayerReceipt.status` | merged D59 diff (`d0a4224`); `rg -n 'PlayerReceiptStatus' src tests` finds only the definition/export; `rg -n 'status="duplicate"' src/socius_engine` finds only the D58 external-ingress receipt; `nl -ba src/socius_engine/domain/decision.py | sed -n '480,505p'; nl -ba docs/engineering/API.md | sed -n '501,510p'` (D75-shifted from `:484-493`; header from `:486-489`) | low (unused schema literal and doc mismatch; public exported type) | **candidate** — not removed in cleanup-D59: public type/`API.md` alignment needs an explicit decision; approval-queue write denied (`EPERM`) |
| TD-125 | `src/socius_engine/api/engine.py:434-485`, `src/socius_engine/api/binding.py:71-87` | `SociusEngine._player_binding` duplicates the client-id validity rules already centralized in `binding._validate_ids` (string, non-blank, no surrounding whitespace, `<= 128`), hard-coding `128` and mapping failures to typed receipts instead of sharing a predicate/constant | merged D59 diff (`d0a4224`); `nl -ba src/socius_engine/api/engine.py | sed -n '434,486p'`; `nl -ba src/socius_engine/api/binding.py | sed -n '71,88p'`; `tests/unit/test_d59_participant.py:253` pins invalid/unbound/wrong-agent receipts | low (maintenance duplication; a shared validator must keep the receipt-vs-exception split) | **candidate** — not refactored in cleanup-D59: source change needs approval; queue write denied (`EPERM`) |
| TD-126 | `src/socius_engine/api/engine.py:487-621,623-819` | `submit_player_message` and `submit_player_action` duplicate deterministic-id construction, duplicate/pending-conflict plus capacity checks, validator lookup/`validator_unavailable` receipt, reservation append/try-finally, and pending-append receipt assembly; the two admission paths can drift | merged D59 diff (`d0a4224`); `nl -ba src/socius_engine/api/engine.py | sed -n '487,819p'`; atomic admission pinned by `tests/integration/test_d59_participant.py::test_concurrent_player_admission_is_atomic_and_never_drops_turns` and `tests/unit/test_d59_participant.py::test_unbound_and_wrong_agent_player_submissions_are_typed_rejections` | low–medium (maintenance duplication; shared helper must preserve distinct duplicate/conflict rules) | **candidate** — not consolidated in cleanup-D59: source refactor needs approval; queue write denied (`EPERM`) |
| TD-127 | `src/socius_engine/api/engine.py:654-701`, `src/socius_engine/orchestrator/tick_player.py:294-319` | `submit_player_action` repeats the same `ValidationError -> PlayerReceipt` mapping in its Mapping and model branches (`api/engine.py:655-672` vs `:673-691`), and the `private=True` requires-`SpeakTo` guard is applied both at submission (`:692-701`) and again at the tick boundary (`tick_player.py:294-319`, D63-split from `tick_engine.py:1138-1163`, reachable only from a hand-edited/replayed `PlayerTurn` because accepted turns already passed submission validation) | merged D59 diff (`d0a4224`); `nl -ba src/socius_engine/api/engine.py | sed -n '654,702p'`; `nl -ba src/socius_engine/orchestrator/tick_player.py | sed -n '293,320p'` (D62-shifted from `1076,1103p`); tests `tests/unit/test_d59_participant.py:253` and `tests/integration/test_d59_participant.py:907` | low (maintenance/defensive duplication; consolidation is behavior-preserving) | **candidate** — not deduplicated in cleanup-D59: source refactor needs approval; boundary copy is defense-in-depth; queue write denied (`EPERM`) |
| TD-128 | `src/socius_engine/api/engine.py:1075-1088` | In `SociusEngine.run_tick`, the `except BaseException` block resets `_tick_in_flight = False` and `_in_flight_tick = None` before re-raising, then the `finally` block performs the same two assignments; the `except` assignments are redundant | merged D59 diff (`d0a4224`); `nl -ba src/socius_engine/api/engine.py | sed -n '1058,1092p'`; `tests/integration/test_d59_participant.py:411` exercises in-flight queueing | none (redundant private-state cleanup; no behaviour change) | **candidate** — not removed in cleanup-D59: source deletion needs approval; queue write denied (`EPERM`) |
| TD-129 | `src/socius_engine/orchestrator/tick_player.py:68-79` | `TickEngine._player_location` reimplements the active `LOCATED_IN` lookup already provided by `validators._active_edge`/`_location_of` (which `tick_player.py` imports at `:32` and uses at `:379`), but with direct `int(...)` coercion that can raise on malformed timestamps where `_active_edge` falls back to defaults | merged D59 diff (`d0a4224`); `nl -ba src/socius_engine/orchestrator/tick_player.py | sed -n '68,79p;28,32p;375,381p'` (D62-shifted from `853,864p;79,81p;1142,1150p`); `nl -ba src/socius_engine/orchestrator/validators.py | sed -n '203,242p'`; player dialogue tests in `tests/integration/test_d59_participant.py:238,1084` | low (maintenance duplication with a malformed-props difference) | **candidate** — not consolidated in cleanup-D59: source refactor needs approval; queue write denied (`EPERM`) |
| TD-130 | `src/socius_engine/orchestrator/tick_player.py:221-229` | `_run_player_action_turn(..., replay: bool)` accepts `replay` only to immediately `del replay`; live and replay use the same deterministic validation/commit path, so the parameter is unused by the implementation (same class as TD-068) | merged D59 diff (`d0a4224`); `nl -ba src/socius_engine/orchestrator/tick_player.py | sed -n '221,230p'` (D62-shifted from `1004,1013p`); call at `tick_engine.py:395` (D62-shifted from `:521`); `tests/integration/test_d59_participant.py::test_possession_replay_reproduces_live_ticks` pins replay behaviour | low (private helper signature simplification) | **candidate** — not changed in cleanup-D59: source edit needs approval; queue write denied (`EPERM`) |
| TD-131 | `src/socius_engine/orchestrator/tick_player.py:98` | `_process_player_dialogues` docstring says "commit validated human dialogue dialogue turns through gatekeeper -> Writer" (duplicated word) | merged D59 diff (`d0a4224`); `nl -ba src/socius_engine/orchestrator/tick_player.py | sed -n '93,99p'` (D62-shifted from `878,884p`) | none (comment/docstring wording only; a `src/` docstring edit is not benchmark-neutral per TD-013/TD-030) | **candidate** — not changed in cleanup-D59: defer to the next code gate with other source-comment fixes (TD-056, TD-071, TD-084) |
| TD-132 | `src/socius_engine/api/engine.py:346-352,1049-1059` | Pending player inputs (`_pending_player`) and `_player_reservations` live only in the bounded in-memory queue until the next tick boundary, so a process crash before the tick loses accepted-but-not-ticked talk/possession (audit A10 #1; same durability class as TD-120 host ingress) | merged D59 diff (`d0a4224`), `docs/engineering/AUDIT_ANSWERS.md` A10 #1; `nl -ba src/socius_engine/api/engine.py | sed -n '343,353p;1048,1060p'`; accepted/ticked turns are durable via trace/session `player_turns` | low–medium (durability/restart UX; crash-only pending loss) | **candidate** — not changed in cleanup-D59: queue durability is behavioural/API gate work; queue write denied (`EPERM`) |
| TD-133 | `src/socius_engine/api/engine.py:487-819`, `src/socius_engine/orchestrator/tick_engine.py:303-332`, `src/socius_engine/orchestrator/tick_player.py:93-219,221-420` | Two-phase receipt shape: submission validates against the current snapshot and returns `accepted`/`queued`, then the tick boundary revalidates against the fresh snapshot and may refuse; the final typed outcome is only on `TickReport.player_outcomes` (audit A10 #3, documented in `API.md`) | merged D59 diff (`d0a4224`), `docs/engineering/AUDIT_ANSWERS.md` A10 #3; `docs/engineering/API.md:507-510` (D75-shifted from `:490-493`); `tests/integration/test_d59_participant.py:411,661` | low (documented API semantics; no silent loss) | **candidate** — not changed in cleanup-D59: receipt semantics belong to a future API/code gate; queue write denied (`EPERM`) |
| TD-134 | `src/socius_engine/graph/cypher/write/T23_player_speak.cypher:7-10`, `src/socius_engine/domain/ontology.py:78-92` | `Player` graph nodes are minimal `:Entity:Player` records (key/id/label/name/visibility/source/confidence/version/tick) with no dedicated retrieval relation or richer presence/contact metadata; only `T23_player_speak` creates them (audit A10 #2) | merged D59 diff (`d0a4224`), `docs/engineering/AUDIT_ANSWERS.md` A10 #2; `T23_player_speak.cypher:7-10`; `tests/integration/test_d59_participant.py:238,1084` assert `:Entity:Player` labels and no `:Agent` surfacing | low (future feature/metadata surface, not a cleanup deletion) | **candidate** — not changed in cleanup-D59: presence/contact model is future feature work, not cleanup; queue write denied (`EPERM`) |
| TD-135 | `tests/integration/test_d60_world_geometry.py:124-128` | Private async helper `_scalar(driver, query, **params)` is defined but never called anywhere; `rg -n '_scalar' tests/integration/test_d60_world_geometry.py` finds only the definition | merged D60 diff (`71ed5ed`, feature audited Round 127 PASS at `c2e1845`); `nl -ba tests/integration/test_d60_world_geometry.py | sed -n '118,132p'`; same dead test-helper/local class as TD-041/TD-050/TD-070/TD-098/TD-104 | none (test-only dead helper; no runtime effect) | **done** — resolved by merged D61 (merge `5f369ca`, implementation `32706d3`): removed the dead `_scalar` helper from `tests/integration/test_d60_world_geometry.py`; revert test `tests/unit/test_d61_tech_debt.py::test_removed_dead_test_items_stay_removed[TD-135]` |
| TD-136 | `src/socius_engine/testing/conformance.py:215-228`, `src/socius_engine/simulation/coordinates.py:41-59` | `_coerce_point` is implemented twice to validate a sequence of exactly three finite non-bool numbers; the conformance copy accepts only `int`/`float` and raises `_CheckFailure`, while the reference-adapter copy accepts `numbers.Real` and raises `ValueError`, so the accepted inputs and error surfaces can drift | merged D60 diff (`71ed5ed`); `rg -n 'def _coerce_point' src/socius_engine` finds both; `nl -ba src/socius_engine/testing/conformance.py | sed -n '215,228p'`; `nl -ba src/socius_engine/simulation/coordinates.py | sed -n '41,59p'`; reference adapter validates constructor and payload args, conformance validates returned points | low (maintenance duplication across testing/simulation; no current test failure) | **candidate** — not deduplicated in cleanup-D60: sharing one point validator crosses the `testing` → `simulation` layer and must preserve `_CheckFailure` vs `ValueError` semantics; approval-queue write denied (`EPERM`); future code gate or explicit approval |
| TD-137 | `src/socius_engine/simulation/coordinates.py:130-154`, `src/socius_engine/simulation/scripted.py:208-220` | `CoordinateReferenceAdapter._apply_commands` duplicates `ScriptedAdapter._apply_commands` (unknown-agent `ValueError`, `TRADE` gold decrement, applied-id assembly) while diverging on `MOVE`: `ScriptedAdapter` matches `command.target_id` directly to bare location keys and silently ignores the executor's `l:<location>` target, whereas the reference coordinate adapter strips the optional `l:` prefix and tolerates both | merged D60 diff (`71ed5ed`), `docs/engineering/AUDIT_ANSWERS.md` A10 (existing `ScriptedAdapter` `MOVE` prefix mismatch); `nl -ba src/socius_engine/simulation/scripted.py | sed -n '208,220p'`; `nl -ba src/socius_engine/simulation/coordinates.py | sed -n '130,154p'`; `ActionExecutor._map_action` emits `target_id = destination` (`orchestrator/executor.py:113-128`, e.g. `l:rynek`) | low–medium (duplicated command handling plus a latent reference-adapter `MOVE` semantics difference; fixing `ScriptedAdapter` is behavioural) | **candidate** — not changed in cleanup-D60: aligning `ScriptedAdapter` with `l:` targets and consolidating the command loop alter public reference-adapter behaviour and need a future code/contract gate or explicit approval; approval-queue write denied (`EPERM`) |
| TD-138 | `src/socius_engine/testing/conformance.py:251-265`, `docs/engineering/API.md:579-581` | The D60 coordinate contract says both `location_coordinates` and `location_key_for_position` must return `None` for unknown keys/points, but `_check_coordinates` only probes the unknown key (`location_coordinates("__d60_unmapped_location__")`) and never checks that `location_key_for_position` returns `None` for an unknown point; no D60 test pins that rejection path | merged D60 diff (`71ed5ed`); `nl -ba src/socius_engine/testing/conformance.py | sed -n '231,268p'`; `nl -ba docs/engineering/API.md | sed -n '569,585p'` (D75-shifted from `:552-568`; header from `:562-564`); `rg -n 'location_key_for_position' tests/unit/test_d60_world_geometry.py` checks only the reference adapter | low (contract-conformance coverage gap; docs claim more than the checker verifies) | **candidate** — not added in cleanup-D60: adding a conformance expectation changes executable `src/` behaviour and needs a future code/test gate or explicit approval; approval-queue write denied (`EPERM`) |
| TD-139 | `src/socius_engine/orchestrator/gatekeeper.py:177` | `_base_actions` now carries `# type: ignore[return]` because deleting the unreachable `E_UNSUPPORTED_KIND` fallback (D61/TD-033) leaves the closed-union implementation without an explicit return to strict mypy; a typed exhaustiveness refactor (e.g. `assert_never` or a narrower action helper) could remove the ignore | merged D61 diff (`5f369ca`); audit `docs/engineering/AUDIT_ANSWERS.md` A10 #1; `nl -ba src/socius_engine/orchestrator/gatekeeper.py | sed -n '175,181p'` (D73-shifted from `:146,152p`); `MYPY_CACHE_DIR=/tmp/chore-d61-mypy .venv/bin/mypy --strict src/socius_engine` → `Success: no issues found in 97 source files` | low (type-ignore maintenance) | **candidate** — not changed in cleanup-D61: a `src/` refactor needs a future code/type gate |
| TD-140 | `automation/workflow/check-role-scope.sh:53-72,95-110` | `cleanup_paths_only` splits the `CleanupAllowance:` header at the first `—`/`--`/`;`, so a future declared path containing `--` would truncate the path list; `rename_source_of` recomputes `git diff --name-status -M` once per cleanup file (O(files²) for a large cleanup delta) | merged D61 diff (`5f369ca`, D61-T1); audit `docs/engineering/AUDIT_ANSWERS.md` A10 #2; `nl -ba automation/workflow/check-role-scope.sh | sed -n '50,115p'`; `bash automation/tests/test-workflow.sh` green incl. the four D61-T1 cases | low (tooling maintenance/performance; fine for ≤40-line cleanup deltas) | **candidate** — not changed in cleanup-D61: tooling needs a future workflow/tooling gate |
| TD-141 | `tests/unit/test_d37_graph_units.py:34-56,127-130` | The D61-T4 repo-wide inline-Cypher AST scanner intentionally excludes admin DDL fragments (`CREATE CONSTRAINT/INDEX/USER`, e.g. `graph/provisioning.py`) via `_ADMIN_DDL_RE`; those statements are neither counted nor allow-listed, so a future gate wanting admin DDL covered must add it to the explicit allow-list | merged D61 diff (`5f369ca`, D61-T4); audit `docs/engineering/AUDIT_ANSWERS.md` A10 #3; `nl -ba tests/unit/test_d37_graph_units.py | sed -n '30,60p;120,132p'` | low (documented scanner boundary; no runtime/behaviour effect) | **candidate** — not changed in cleanup-D61: a test/tooling design decision for a future code/test gate |
| TD-142 | `tools/audit_repo.py:139-213` | TD-010b hashes the DOCX *sources* (`tools/pages_to_docx.py` + `docs/thesis/ch*.md`) against the recorded `DOCX_SOURCE_SHA256`, not the DOCX bytes themselves, so a stale DOCX with unchanged sources would not be detected | merged D61 diff (`5f369ca`, D61-T3); audit `docs/engineering/AUDIT_ANSWERS.md` A10 #4; `nl -ba tools/audit_repo.py | sed -n '135,215p'`; `tests/unit/test_audit_repo.py` (4 passed) | low (freshness-check blind spot for byte-level DOCX drift) | **candidate** — not changed in cleanup-D61: extending the digest to the DOCX bytes is a `tools/` change for a future tooling/code gate |
| TD-143 | `benchmarks/harness/metrics.py` (old `2075-2082`) | D71 renamed the old `_social_threads` helper to `_social_thread_details` and added a `_social_threads` tuple wrapper described as a "D50 compatible tuple wrapper", but nothing calls the wrapper: `evaluation_from_reports` calls `_social_thread_details` directly and no test or doc references the wrapper | merged D71 diff (`ae24bef`, feature `b58261c`); `rg -n '_social_threads\b' --hidden --glob '!.git' --glob '!.venv' .` found only the definition at `metrics.py:2075` (pre-removal); `evaluation_from_reports` call at `metrics.py:2339` (pre-removal) | none (unused private helper; deletion is benchmark-neutral per TD-013) | **done** — removed in cleanup-D71; revert test `tests/unit/test_d71_measurement_truth.py::test_td_143_dead_social_threads_wrapper_is_gone` |
| TD-144 | `benchmarks/harness/metrics.py:824,2327-2328` | D71's `distinct_first_content_token_ratio` is computed with two different vocative rules: degeneracy `_group_stats` calls `_first_content_token(utterance_obj)` with no roster stems (skips only a comma-leading vocative), while `evaluation_from_reports` passes the sorted roster stems (also skips a roster-name vocative without a comma); the two ratios can disagree for the same utterance set | merged D71 diff (`ae24bef`, feature `b58261c`); `nl -ba benchmarks/harness/metrics.py | sed -n '822,825p;2327,2332p'`; `_first_content_token` `:701-717` (D74-shifted from `'840,843p;2346,2351p'` / `:719-735`); `tests/unit/test_d71_measurement_truth.py::test_evaluation_extras_thread_claim_address_and_opener` pins the roster-aware evaluation value; the degeneracy block is tested with comma vocatives only | low (instrument consistency; aligning the rule may change recorded degeneracy values) | **candidate** — not changed in cleanup-D71: changing either rule changes metric values and needs a future instrument/code gate |
| TD-145 | `benchmarks/harness/metrics.py:2695,3035-3046` | `society_from_reports` always computes an unavailable fairness block (`_fairness_block(by_speaker, None)`) and `metrics_from_reports` then recomputes and overwrites it when the effects descriptor carries a roster; a direct `society_from_reports` caller cannot obtain roster fairness, and fairness is built twice on the `metrics_from_reports` path | merged D71 diff (`ae24bef`, feature `b58261c`); `nl -ba benchmarks/harness/metrics.py | sed -n '2695p;3035,3046p'` (D74-shifted from `'2714p;3054,3065p'`); `tests/unit/test_d71_measurement_truth.py::test_society_fairness_with_20_key_roster_and_without_roster` pins both the direct no-roster and `metrics_from_reports` roster outputs | low (maintenance duplication; adding a roster parameter changes the public harness helper signature) | **candidate** — not refactored in cleanup-D71: the two-step override is behaviour-preserving today and changes a public harness helper signature; defer to a future instrument/code gate |
| TD-146 | `tools/prompt_manifest.py:204-235` | `_behaviour_payload` hashes the same named knob `cognitive_budget` twice: once from the `ActivationScheduler.__init__` signature default (`activation.cognitive_budget`) and once from `Settings.model_fields["cognitive_budget"].default` (`settings.cognitive_budget`) | merged D72 diff (`f262671`, merge `1b5bbf9`), audit Round 133 non-blocking observation #3; `nl -ba tools/prompt_manifest.py | sed -n '204,235p'` (D74-shifted from `'200,231p'`); `tests/unit/test_prompt_manifest.py:190-192,226-238` pin both movement paths | low (maintenance duplication inside the hash payload; both are disclosed D72-D1 knobs and deduping changes `behaviour_sha256`/manifest bytes) | **candidate** — not changed in cleanup-D72: deduping changes the manifest hash payload and would require regenerating the D72 manifest pair, so keep as documented duplication or revisit in a future tooling/code gate |
| TD-147 | `tools/prompt_manifest.py:1-19,139-145,636` | The module docstring's list of fingerprinted surfaces predates D72 (it does not mention the `behaviour_sha256` activation/S2/think-clock knobs or the Event/KRAW mock-context coverage), and `_signature_default`'s docstring says "keyword-only constructor default" although it reads any named parameter default | merged D72 diff (`f262671`, merge `1b5bbf9`); `nl -ba tools/prompt_manifest.py | sed -n '1,22p;139,145p;636p'` (D74-shifted from `'135,141p;601p'`); `git show 620fe18:tools/prompt_manifest.py | sed -n '1,20p'` | none (docstring wording only; a `tools/` edit is benchmark-neutral) | **candidate** — not changed in cleanup-D72: docs-only wording in a tool, deferred to a future tooling/code gate or explicit approval |
| TD-148 | `src/socius_engine/orchestrator/tick_turns.py:188` | The D73-A10 #1 improvisation stimulus payload still formats its summary as `f"{actor}: {action.what}"` using the internal actor key, unlike the D73-T2 engine narrative summaries (outside the enumerated D73-D2 sites; the recorded pair had 0 IMPROVISE commits in treatment) | merged D73 diff (`7cce90d`, merge `2ebebc0`), audit `docs/engineering/AUDIT_ANSWERS.md` A10 #1; `nl -ba src/socius_engine/orchestrator/tick_turns.py | sed -n '183,191p'` (D62-shifted from `1652,1660p`); `rg -n 'OBJECT_INTERACTION' src/socius_engine/orchestrator/tick_turns.py` | low (stimulus payload observability; changing it is a source behaviour edit) | **candidate** — not changed in cleanup-D73: resolving the actor display name in the stimulus changes stored payload data and belongs to a future code/behaviour gate or explicit approval |
| TD-149 | `src/socius_engine/domain/day_clock.py:298,303` | The D73-A10 #2 planner task titles interpolate raw fixture target keys (`Porozmawiaj z agent_0011`, `Odwiedź loc_0003`) and can surface raw keys in `ZADANIE` lines; not a D73 narrative-summary site | merged D73 diff (`7cce90d`, merge `2ebebc0`), audit `docs/engineering/AUDIT_ANSWERS.md` A10 #2; `nl -ba src/socius_engine/domain/day_clock.py | sed -n '292,306p'` | low (naming follow-up without moving planner RNG order) | **candidate** — not changed in cleanup-D73: a source/title-format behaviour change belongs to a future naming/code gate |
| TD-150 | `src/socius_engine/simulation/worldgen.py:26-287`, `src/socius_engine/orchestrator/gatekeeper.py`, `src/socius_engine/graph/writer.py` | The D73-A10 #3 worldgen name handling now carries a manually maintained 200-name pool and simple `do <name>` summary phrasing without Polish case declension (`do Rynek`); comprehensible/name-based, but a future linguistic polish could add locative forms and a generated pool strategy | merged D73 diff (`7cce90d`, merge `2ebebc0`), audit `docs/engineering/AUDIT_ANSWERS.md` A10 #3; `nl -ba src/socius_engine/simulation/worldgen.py | sed -n '26,30p;285,300p'`; `rg -n 'wyrusza do|przybywa do|grzywien' src/socius_engine/orchestrator/gatekeeper.py src/socius_engine/graph/writer.py` | low (linguistic polish; no runtime bug) | **candidate** — not changed in cleanup-D73: wording/pool design is a content/source change for a future code/content gate |
| TD-151 | `benchmarks/harness/metrics.py:651,907` | The D71 `id_leakage` instrument scans verbatim dialogue utterances and committed S2 summaries only, not engine event summaries (`ZDARZ` text is in the context, not dialogue), so it cannot show the D73-T2 engine-summary fix; adding a separate instrument key would be a later measurement-gate change | merged D73 diff (`7cce90d`, merge `2ebebc0`), audit `docs/engineering/AUDIT_ANSWERS.md` A10 #4/A7; `nl -ba benchmarks/harness/metrics.py | sed -n '651,692p;900,912p'` (D74-shifted from `'669,710p;918,930p'`) | low (instrument scope/definition; changing it moves measured values) | **candidate** — not changed in cleanup-D73: a metric-definition change needs a measurement/code gate |
| TD-152 | `src/socius_engine/domain/prompts_pl.py:25-28,67-70` | The D73-A10 #5 recorded treatment sample still leaks ids in model speech (negative result: `id_leakage` up 0.1233 -> 0.1603); the prompt asks for names in prose but does not forbid ids, so prompt/hint iteration must be based on its own recorded pair | merged D73 pair summaries `benchmarks/results/external/ab-armB-d73{,-base}/summary.json`; audit `docs/engineering/AUDIT_ANSWERS.md` A10 #5/A7; D74 shifted the prompt lines to `:231-234` and the schema rules to `:1129-1132`; D62 shifted the schema rules to `:1135-1138` | low-medium (model-facing behaviour; not a cleanup edit) | **candidate** — not changed in cleanup-D73: prompt/hint behaviour changes move manifest hashes and need a future prompt/behaviour gate with its own pair |
| TD-153 | `src/socius_engine/orchestrator/context_builder.py:275` | D73 copies `"location_key"` into merged Event rows alongside `actor_key`/`target_key`, but `_event_lines` only reads `actor_key`/`target_key`/`kind`/`tick`/`summary`; the copied `location_key` has no consumer in `src/` or tests (harmless extra data; may be intended for future event-location rendering) | merged D73 diff (`7cce90d`, merge `2ebebc0`); `nl -ba src/socius_engine/orchestrator/context_builder.py | sed -n '263,282p;944,983p'` (D76-shifted from `'235,260p;908,931p'`; D74-shifted from `'218,230p;751,782p'`); `rg -n 'location_key' src/socius_engine/orchestrator/context_builder.py` | none (unused internal row field; deletion would be benchmark-neutral) | **candidate** — not removed in cleanup-D73: intent is ambiguous (future event-location display) and the approval queue write is unavailable/denied; keep or remove in the next code gate |
| TD-154 | `src/socius_engine/orchestrator/gatekeeper.py:402-405`, `src/socius_engine/domain/prompts_pl.py:298-303` | `outcome_labels.get(str(action.outcome), "zakończone")` default is unreachable for a validated `CompleteTask` whose `outcome` literal is `SUCCESS`/`PARTIAL`/`FAILED` (`domain/actions.py:104`); defensive fallback of the same class as TD-073 | merged D73 diff (`7cce90d`, merge `2ebebc0`); `nl -ba src/socius_engine/orchestrator/gatekeeper.py | sed -n '400,407p'; nl -ba src/socius_engine/domain/prompts_pl.py | sed -n '298,304p'`; `nl -ba src/socius_engine/domain/actions.py | sed -n '101,106p'` | low (defensive fallback; source change) | **candidate** — not deleted in cleanup-D73: deletion changes malformed/constructed-action behaviour and needs explicit approval or a future code/type gate |
| TD-155 | `tests/unit/test_d73_identity_naming.py:400-408` | `test_wait_fallback_uses_context_name` wraps a single `WaitAction` case in `pytest.mark.parametrize` and repeats the WAIT assertion already in `test_gatekeeper_summaries_are_polish_and_name_based`; it is the module's only use of `pytest` | merged D73 diff (`7cce90d`, merge `2ebebc0`); `nl -ba tests/unit/test_d73_identity_naming.py | sed -n '202,228p;400,408p'`; `rg -n 'pytest' tests/unit/test_d73_identity_naming.py`; refs refreshed in audit Round 136 remediation for the 13-line TD-157 insertion above the test | none (test-only redundancy) | **candidate** — not removed in cleanup-D73: deleting a test is a judgement call needing an architect decision; approval-queue write unavailable/denied |
| TD-156 | `tests/unit/test_d73_identity_naming.py:343-351` | `test_arrival_pass_summary_uses_graph_names(tmp_path: Path)` takes an unused `tmp_path` fixture argument and asserts only the read-query additive fields (`agent_name`/`to_name`/`path_names`), not the arrival-summary rendering its name/docstring describe | merged D73 diff (`7cce90d`, merge `2ebebc0`); `nl -ba tests/unit/test_d73_identity_naming.py | sed -n '343,351p'`; `rg -n 'tmp_path' tests/unit/test_d73_identity_naming.py`; refs refreshed in audit Round 136 remediation for the 13-line TD-157 insertion above the test | none (test-only dead fixture parameter; test name overstates the query-only assertion) | **candidate** — not changed in cleanup-D73: test-only cleanup/strengthening is a judgement call needing an architect decision |
| TD-157 | `src/socius_engine/orchestrator/validators.py:619-626` | D73 added an agent-specific `E_REF_UNKNOWN_AGENT` repair hint ("use the agent id (a:<key>), not the display name") with no test pinning the hint text | merged D73 diff (`7cce90d`, merge `2ebebc0`); `nl -ba src/socius_engine/orchestrator/validators.py | sed -n '616,630p'`; `rg -n 'not the display name' tests` found no hits before cleanup-D73 | none (missing test coverage for existing D73 behaviour) | **done** — added `tests/unit/test_d73_identity_naming.py::test_unknown_agent_repair_hint_keeps_id_as_identifier` in cleanup-D73; revert by deleting that test |
| TD-158 | `tests/unit/test_d74_question_followthrough.py` | D74-D2 added two untested existing behaviours: the Event-node/caller-row merge that preserves visibility/owner metadata when a caller row overrides the summary, and the `_row_targets` `target`/`targets` fallbacks plus LOCATION-visibility eligibility | merged D74 diff (`6935980`, implementation `12e4358`); added tests `test_private_event_node_metadata_survives_caller_row_override`, `test_targets_sequence_and_single_target_alias_render`, `test_location_visibility_is_eligible_for_pytania` in cleanup-D74 | none (additive tests only) | **done** — added the three tests in cleanup-D74; revert by deleting them |
| TD-159 | `src/socius_engine/orchestrator/context_builder.py:905`, `src/socius_engine/orchestrator/turn.py:185-195` | D74-A9 #1: the prompt path feeds `AGENT_SPEECH` rows whose `target_ids` collapse listener+witness while `_question_lines` accepts any row with `me in targets`, so a co-located witness can see a `PYTANIE` for a question nominally addressed to another agent; committed Event rows with explicit `target_key` are exact | merged D74 diff (`6935980`), audit `docs/engineering/AUDIT_ANSWERS.md` A9 #1; `nl -ba src/socius_engine/orchestrator/context_builder.py | sed -n '903,907p'` (D76-shifted from `'867,871p'`); `nl -ba src/socius_engine/orchestrator/turn.py | sed -n '183,195p'` (D62-shifted from `649,661p`) | low–medium (stimulus/participant addressing; fixing needs a D46 stimulus/read change) | **candidate** — not changed in cleanup-D74: behaviour/read-path change outside cleanup scope; needs a future code gate |
| TD-160 | `src/socius_engine/graph/repository.py:217-228`, `src/socius_engine/orchestrator/context_builder.py:835-853` | D74-A9 #2: the prompt-path `recent_events` graph row has no `target_key`/`targets` metadata, so an unanswered question re-surfaces in `PYTANIA` only on the addressee's immediate next turn via the `AGENT_SPEECH` stimulus row; later turns depend on visible rows retaining target metadata | merged D74 diff (`6935980`), audit `docs/engineering/AUDIT_ANSWERS.md` A9 #2; `nl -ba src/socius_engine/graph/repository.py | sed -n '217,254p'`; `nl -ba src/socius_engine/orchestrator/context_builder.py | sed -n '835,853p'` (D76-shifted from `'799,817p'`) | low (prompt/read-path coverage; graph/read-path change needed) | **candidate** — not changed in cleanup-D74: a graph/read-path change belongs to a future code gate |
| TD-161 | `src/socius_engine/domain/prompts_pl.py:270-288`, `src/socius_engine/domain/questions.py:41-56`, `benchmarks/harness/metrics.py:1105-1111,1233` | D74-A9 #3: `question_marker` is a disclosed lexical proxy (`?` or a fixed token list, not comprehension) and `answered_lexical` is token/bigram overlap; the recorded pair's `questions` denominator fell 335 -> 190 (-43 %), so future analyses must keep reporting the denominator beside ratios and D25-T7 blind review remains the relevance instrument | merged D74 diff (`6935980`), audit `docs/engineering/AUDIT_ANSWERS.md` A9 #3; `benchmarks/results/external/ab-armB-d74/summary.json` | low (instrument interpretation caveat; no cleanup edit) | **candidate** — not changed in cleanup-D74: a metric/analysis definition change needs a measurement/code gate |
| TD-162 | `src/socius_engine/domain/prompts_pl.py:15-19,42` | D74-A9 #4: `QUESTION_ANSWER_CLAUSE` asks for a `SPEAK_TO` answer to `PYTANIA` but does not force it; the recorded pair also raised `E_SCHEMA_TYPE` degradation 37 -> 60, so a future prompt/behaviour gate should check whether the added clause/longer context drives the drift before adding thresholds | merged D74 diff (`6935980`), audit `docs/engineering/AUDIT_ANSWERS.md` A9 #4; `benchmarks/results/external/ab-armB-d74/summary.json` | low–medium (model-facing prompt behaviour; manifest-moving change) | **candidate** — not changed in cleanup-D74: prompt changes move manifest hashes and need their own recorded pair |
| TD-163 | `src/socius_engine/orchestrator/context_builder.py:829-832`, `src/socius_engine/orchestrator/synthesizer.py:525-527` | D74 added a second private `_strip_agent_handle` normaliser in `ContextBuilder` that duplicates the existing `synthesizer._strip_agent_handle`; both strip whitespace and a leading `a:`, but they diverge on the bare `a:` edge (context builder returns `""`, synthesizer keeps `"a:"` because of `len(raw) > 2`) | merged D74 diff (`6935980`); `rg -n '_strip_agent_handle' src/socius_engine/orchestrator/context_builder.py src/socius_engine/orchestrator/synthesizer.py`; `nl -ba src/socius_engine/orchestrator/context_builder.py | sed -n '829,832p'` (D76-shifted from `'793,796p'`); `nl -ba src/socius_engine/orchestrator/synthesizer.py | sed -n '525,527p'` (D76-shifted from `'523,525p'`; D62-shifted to `555,557p`) | low (duplication + tiny edge divergence; dedupe crosses module boundary) | **candidate** — not refactored in cleanup-D74: sharing one helper across modules is a source refactor outside cleanup scope |
| TD-164 | `src/socius_engine/orchestrator/context_builder.py:901-930` | `_question_lines` stores the parsed `targets` in the `speech`/`candidates` tuples after the `me in targets` check, but neither the sort key, dedupe loop nor render loop reads it again (unpacked as `_targets` at `:922,:930`); a redundant internal tuple field | merged D74 diff (`6935980`); `nl -ba src/socius_engine/orchestrator/context_builder.py | sed -n '893,942p'` (D76-shifted from `'857,906p'`) | none (internal only; source edit) | **candidate** — not changed in cleanup-D74: source-only simplification outside docs/tests-only cleanup scope |
| TD-165 | `tests/unit/test_d75_ab_pacing.py` | D75's `_resolved_cognitive_budget` ignores invalid (bool/non-int) CLI request values and falls back to `settings.cognitive_budget` (then the Settings default), but only the negative-request branch had a test; the bool/non-int branch had none | merged D75 diff (`b538825`, implementation `7557b40`); `rg -n '_resolved_cognitive_budget' tests/unit/test_d75_ab_pacing.py` before cleanup-D75 covered only positive/zero/negative requests | none (missing test coverage for existing D75 behaviour) | **done** — added `test_resolved_cognitive_budget_ignores_non_int_request_and_falls_back` (parametrized `True`, `False`, `8.0`, `"8"`, `None`) in cleanup-D75; revert by deleting that test |
| TD-166 | `.env.example:30`, `docs/guides/RUN_GUIDE.md:72`, `docs/engineering/architecture/part4-sim-eval.md:541` | Stale `COGNITIVE_BUDGET=160` in the example env and run guide while D75's Settings/scheduler default is now 8; copying `.env.example` overwrites the pacing default back to 160. Audit Round 140 A9 #1 notes the example is outside the D75 implementer scope and suggests updating the example value and/or renaming the knob (`max_active_per_tick`) with a manifest migration | `rg -n 'COGNITIVE_BUDGET' .env.example docs/guides/RUN_GUIDE.md docs/engineering/architecture/part4-sim-eval.md`; `src/socius_engine/config/settings.py:158` default 8; `docs/engineering/AUDIT_ANSWERS.md` A9 #1 | low–medium (documentation/example drift; renaming changes Settings and the D72 manifest `behaviour_sha256`) | **candidate** — not changed in cleanup-D75: update-example vs rename-knob is an architect/manifest decision (future docs/tooling or config gate); the approval queue is not writable in this worktree (`.runtime/approvals` -> `not-writable`) |
| TD-167 | `benchmarks/harness/ab_external.py:1271,1970` | Matrix arm records resolve `cognitive_budget` via `_resolved_cognitive_budget(namespace)` without runtime `Settings`, so an arm relying solely on a non-default `COGNITIVE_BUDGET` env override can record the default 8 while its per-arm `summary.json` (which reads `Settings`) records the env value (audit Round 140 non-blocking observation) | merged D75 diff (`b538825`, implementation `7557b40`); `nl -ba benchmarks/harness/ab_external.py | sed -n '1265,1275p;1965,1975p'` (D76-shifted from `'1255,1265p;1955,1965p'`); `tests/unit/test_d75_ab_pacing.py::test_matrix_record_carries_cognitive_budget_and_matches_assemble` pins the spec/CLI/default path only | low (harness record inconsistency only when an env-only override is used; no recorded arm relied on that path) | **candidate** — not changed in cleanup-D75: resolving Settings inside arm records/assembly is a harness behaviour change that belongs to a future code gate |
| TD-168 | `benchmarks/harness/ab_external.py:617-634` | Per-tick active counts/histogram are recorded only in the `ab_external` summary's additive `activation_scheduler` block; shared `metrics.society.activation_routine` still exposes only `routine_per_tick`, so the old baseline active histogram is derivable only as `20 - routine_per_tick` (audit Round 140 A9 #2) | merged D75 diff (`b538825`); `rg -n 'activation_routine|per_tick_active|active_histogram' src/socius_engine benchmarks/harness`; `benchmarks/results/external/ab-armB-d74/summary.json` | low (instrument consistency; centralizing moves existing `society` golden pins) | **candidate** — not changed in cleanup-D75: adding the shared metrics block would move existing metric pins and is a measurement/code gate change |
| TD-169 | `benchmarks/harness/ab_external.py:554-564` | `_summary_result`'s docstring lists D70 V5 and D56-T3 additive fields but omits D75's `cognitive_budget` parameter and additive `activation_scheduler` summary block | merged D75 diff (`b538825`); `nl -ba benchmarks/harness/ab_external.py | sed -n '552,566p'` (D76-shifted from `'552,562p'`) | low (docstring only) | **candidate** — not changed in cleanup-D75: a source-file docstring edit adds a non-comment line and trips the benchmark-neutral classifier (same class as TD-030); batch into the next code gate |
| TD-170 | `src/socius_engine/config/settings.py:158` | The D75 recorded pair fixes a single cap value (8) and does not sweep 6/7/8; the disclosed negatives (fewer turns/closures, lower `answered_lexical@5`/`answered_any@5`, higher `id_leakage`) should be read against the lower turn/token budget before choosing any future default (audit Round 140 A9 #4) | `benchmarks/results/external/ab-armB-d75/summary.json`; `docs/engineering/AUDIT_REPORT.md` A4/A9 | low–medium (measurement/default choice, not code defect) | **candidate** — not changed in cleanup-D75: cap-value sweep/default selection is a future run-quality measurement gate |
| TD-171 | `benchmarks/harness/ab_external.py:608-625` | Ten post-wake ticks in the D75 recorded pair stayed below the cap (3–7 active) because of existing cooldown/transit/asleep state; the cap only bounds the upper end and is not a second scheduler (audit Round 140 A9 #3) | `benchmarks/results/external/ab-armB-d75/summary.json`; `docs/engineering/AUDIT_REPORT.md` A4/A9 | none (expected pacing behaviour) | **rejected** — expected deterministic pacing, not a defect; no cleanup edit |
| TD-172 | `src/socius_engine/orchestrator/context_builder.py:492-500`, `src/socius_engine/domain/prompts_pl.py:188-198`, `src/socius_engine/orchestrator/synthesizer.py:497-500,525-527,543-558,598,646` | D76-A9 #1: the S2 context renders agents as `a:kael (Kael)` and items/locations with display prefixes, while `_evidence_resolves`, `_target_from_payload` and `validated_actions_for`'s `agent_id` check accept only exact node keys (no `a:` stripping); only `TASK_CREATION.assignee` strips the handle via `_strip_agent_handle` (`:598`, D62-shifted from `:607`). D76 documented the bare-key form in the context/prompt/hint and pinned the boundary without changing validation | merged D76 diff (`32ec76b`, implementation `6daf7cc`); `docs/engineering/AUDIT_ANSWERS.md` A9 #1; `tests/unit/test_d76_s2_contract.py:362-377`; `rg -n '_strip_agent_handle\|_evidence_resolves\|_target_from_payload' src/socius_engine/orchestrator/{context_builder,synthesizer}.py` | low–medium (contract/prompt asymmetry; normalising handles or adding a typed hint changes validator behaviour) | **candidate** — not changed: normalising handles or changing the evidence/target validation is a behaviour/code-gate change, not cleanup |
| TD-173 | `src/socius_engine/domain/decision.py:683`, `src/socius_engine/orchestrator/synthesizer.py:570-628,668-684` | D76-A9 #2: `System2Proposal.payload` is a free-form dict (`max_length=16`), so the JSON schema sent to `json_schema` providers still does not constrain `RELATIONSHIP_DELTA`/`TASK_CREATION` fields; the context block is prose, not schema, and a malformed payload fails only at `validated_actions_for` | merged D76 diff (`32ec76b`, implementation `6daf7cc`); `docs/engineering/AUDIT_ANSWERS.md` A9 #2; `rg -n 'payload: dict\[str, JsonValue\]' src/socius_engine/domain/decision.py` | low–medium (model-visible schema gap; a discriminated payload schema moves `s2_proposal_schema_sha256` and the manifest) | **candidate** — not changed: adding a per-kind payload schema is a contract/schema change for a future code gate |
| TD-174 | `benchmarks/results/external/ab-armB-d76/summary.json` (S2 naming behaviour), `src/socius_engine/orchestrator/synthesizer.py` | D76-A9 #3: 9/14 treatment S2 summaries still matched the agent-id regex (`agenta_0015`, inflected names beside keys); D73's naming change did not eliminate inflected id leakage in S2 summaries (recorded negative, same family as TD-152) | merged D76 diff (`32ec76b`, implementation `6daf7cc`); `docs/engineering/AUDIT_ANSWERS.md` A5/A9 #3; `benchmarks/results/external/ab-armB-d76/summary.json` (`s2.id_leakage`) | low (disclosed negative; naming/prompt hygiene, not cleanup) | **candidate** — not changed: an S2 naming-prompt/context change is a future run-quality/code gate, and the recorded artefact is never a cleanup target |
| TD-175 | `benchmarks/results/external/ab-armB-d75/summary.json` | D76-A9 #4: the reused D75 baseline summary has no `committed_by_kind`/`committed_count`/`rejected_count`; A5 derives its per-kind count from `s2.committed` and leaves the historical artefact untouched | merged D76 diff (`32ec76b`); `docs/engineering/AUDIT_ANSWERS.md` A5/A9 #4; policy: generated artefacts are not cleanup targets | none (historical artefact; derived value recorded) | **rejected** — historical benchmark artefact is intentionally not edited or re-run by policy; not a defect |
| TD-176 | `src/socius_engine/orchestrator/context_builder.py:985-1033`, `src/socius_engine/domain/prompts_pl.py:99-107,110-129` | D76 renders the S2 payload/scope/evidence contract in three hand-maintained places (`_s2_contract_lines` context block, `S2_SYSTEM_PROMPT`, `_S2_CONTRACT_HINT_TEMPLATE`), so edits can drift: the hint's `TASK_CREATION.assignee` example still says `a:kael` (`prompts_pl.py:126`) while the context block says bare `<klucz wezla Agent>`, and the context states `agent_id` must be the current key while the model allows `None` (`decision.py:678`, D62-shifted from `:591`) | merged D76 diff (`32ec76b`, implementation `6daf7cc`); `docs/engineering/AUDIT_ANSWERS.md` A1/A9 #1; `rg -n 'KONTRAKT S2\|S2_SYSTEM_PROMPT\|_S2_CONTRACT_HINT_TEMPLATE' src/socius_engine/orchestrator/{context_builder,synthesizer}.py` | low (prompt-text drift risk; any unification changes `mock_context_sha256.s2_turn_0`, `s2_contract_hint_sha256` and the manifest) | **candidate** — not refactored: prompt/context text changes move manifest hashes and recorded arms, so they belong to a future code gate |
| TD-177 | `src/socius_engine/orchestrator/context_builder.py:85,88`, `src/socius_engine/domain/prompts_pl.py:172-179` | `_S2_KEY_GROUPS` repeats the label set and order of `_LABEL_RANK` (`Agent, Location, Item, Fact, Task, Event`) as two separate literals, so adding or reordering a node label requires editing both; a mismatch would silently drop that label from the S2 contract key listing | merged D76 diff (`32ec76b`); `nl -ba src/socius_engine/orchestrator/context_builder.py \| sed -n '83,90p'; nl -ba src/socius_engine/domain/prompts_pl.py \| sed -n '170,181p'` | low (internal duplication; a shared ordered constant is a source edit in prompt-adjacent code) | **candidate** — not refactored: source-only simplification in prompt-adjacent code belongs to a future code gate |
| TD-178 | `tests/unit/test_d76_ab_s2_diagnostics.py` | `_summary_result`'s D76 `committed_by_kind` fallback assigns `"UNKNOWN"` to entries with a missing/empty `kind` (`benchmarks/harness/ab_external.py:601-606`), but the D76 unit tests exercised only well-formed `kind` values (the non-`Mapping` arm of the same ternary is defensive-only: `s2_texts` at `:585` already assumes mappings) | merged D76 diff (`32ec76b`); `benchmarks/harness/ab_external.py:585,601-606`; `tests/unit/test_d76_ab_s2_diagnostics.py` | none (tests only) | **done** — added additive test `tests/unit/test_d76_ab_s2_diagnostics.py::test_summary_s2_unknown_kind_fallback_for_missing_or_empty_kind_entries` (missing kind, empty kind -> `UNKNOWN`, sorted with `REFLECTION`); revert by deleting that test |
| TD-179 | `benchmarks/harness/ab_external.py:534,684-685,778,3017`, `benchmarks/results/external/d77-scale-probe/matrix-spec.json` | D77-A8 #1: `capture_prompts` is false on the protocol-v2 arms, so D73's "names rendered" cannot be counted directly from committed artefacts; A3 uses the recorded `named_matches/addresses_checked` address-validity instrument as the firing proxy | merged D77 diff (`9355b9e`, implementation `7a829c6`), `docs/engineering/AUDIT_ANSWERS.md` A8 #1; `rg -n 'capture_prompts' benchmarks/harness/ab_external.py` | low (instrument observability; enabling the prompt sidecar or adding a rendered-name counter changes harness/run setup) | **candidate** — not changed: harness/instrument change needs a future measurement/code gate and its own recorded run; committed artefacts are never cleanup targets |
| TD-180 | `benchmarks/harness/ab_external.py:387-458,718-720` | D77-A8 #2: `usage` is arm-total only (no per-tick usage series in trace/summary), so the 36-tick-matched token comparison uses per-tick rates (`73,689` vs `43,437` tokens/tick); a per-tick usage accumulator would make prefix-matched token totals exact | merged D77 diff (`9355b9e`), `docs/engineering/AUDIT_ANSWERS.md` A8 #2; `rg -n 'def _usage_block|"usage": usage' benchmarks/harness/ab_external.py` | low (measurement precision; adding a per-tick series changes harness/summary format) | **candidate** — not changed: a new summary field/instrument belongs to a future measurement/code gate |
| TD-181 | `benchmarks/harness/ab_external.py:967` | D77-A8 #3: `s2.committed[].tick` is `produced_at_tick`, so a tick-35 proposal committed after the tick boundary makes the trace's cumulative `system2_committed` at tick 35 read 4/5 while produced-tick entries are 5/6; prefix slicing by stored tick includes that proposal and future instruments should make the S2 commit horizon explicit | merged D77 diff (`9355b9e`), `docs/engineering/AUDIT_ANSWERS.md` A8 #3; `nl -ba benchmarks/harness/ab_external.py | sed -n '960,972p'` | low (instrument semantics/observability; harness change) | **candidate** — not changed: making the S2 commit horizon explicit is a harness/instrument change for a future measurement/code gate |
| TD-182 | `tests/unit/test_d62_tick_truth.py:623,642-643` | `test_semantic_validator_refuses_stale_context_version` creates `repo = _Repo(graph_version=2)` and reads it only in the tautological `assert repo.graph_version == 2` (with the comment "The repository fixture is only used to keep the test independent of live storage"); the local and assert add no coverage, same class as TD-041/TD-050 | merged D62 diff (`d3d2440`, implementation `66cf7ae`); `nl -ba tests/unit/test_d62_tick_truth.py | sed -n '613,645p'`; `rg -n 'repo.graph_version == 2|_Repo\(graph_version=2\)' tests/unit/test_d62_tick_truth.py` | none (test-only dead local + tautological assert) | **candidate** — not removed in cleanup-D62: deleting test code is a judgement call needing an explicit architect decision (`cleanup-D62` C-1; approval-queue write denied `EPERM` on `.runtime/approvals/D62.jsonl`) |
| TD-183 | `src/socius_engine/orchestrator/turn.py:776-780` | `expected_graph_version=(prepared.expected_graph_version if prepared.expected_graph_version is not None else ctx.graph_version)` keeps a `None` fallback, but `PreparedTurn` is only constructed at `turn.py:212-226` where the field is always set to `ctx.graph_version`; the fallback is unreachable unless a `PreparedTurn` is built externally with the dataclass default (`turn_models.py:35`) | merged D62 diff (`d3d2440`); `rg -n 'PreparedTurn\(' src tests` finds only `turn.py:212`; `nl -ba src/socius_engine/orchestrator/turn.py | sed -n '212,226p;774,782p'; nl -ba src/socius_engine/orchestrator/turn_models.py | sed -n '31,35p'`; same defensive-guard class as TD-053 (done in D61) | low (defensive fallback; deletion is a source change) | **candidate** — not removed in cleanup-D62: source edit outside docs/register-only cleanup scope; hand to the next code/type gate or explicit architect approval |
| TD-184 | `src/socius_engine/orchestrator/turn_repair.py:81-88` | `_conflict_detail(exc)` is now a one-line pass-through to `TurnRejected.describe()` (live callers at `turn.py:382` and `:897`); the wrapper could be inlined, but it is not dead | merged D62 diff (`d3d2440`); `rg -n '_conflict_detail' src`; `nl -ba src/socius_engine/orchestrator/turn_repair.py | sed -n '81,89p'` | none (trivial live wrapper) | **candidate** — not inlined in cleanup-D62: a private-helper refactor in `src/` is outside docs/register-only cleanup scope; hand to the next code gate |
| TD-185 | `src/socius_engine/domain/decision.py:591-595`, `src/socius_engine/orchestrator/tick_engine.py:660` | D62-A10 #1: `TickReport.commit_tx_id` is a deterministic tick commit-group/barrier identity (`<session_id>:tick:<tick_id>:commit`), not a database-assigned Neo4j transaction id; the driver path exposes no per-transaction token, so a future consumer needing a true tx id needs an explicit DB-side token/ledger | merged D62 diff (`d3d2440`), `docs/engineering/AUDIT_ANSWERS.md` A10 #1; `nl -ba src/socius_engine/orchestrator/tick_engine.py | sed -n '657,663p'` | low (field semantics/observability; new DB token is a design change) | **candidate** — not changed in cleanup-D62: documented disclosure; a true transaction id needs a future DB/telemetry code gate |
| TD-186 | `src/socius_engine/orchestrator/tick_engine.py:567-572,641-642` | D62-A10 #2: `TickReport.conflicts` counts commit-path guard refusals (writer `Conflict` -> `TurnRejected` -> structured `RejectedAttempt`, engine/S2 caught conflicts) and the commit-time condition backstop, while semantic precheck refusals that never reach commit (e.g. `COMPLETE_TASK` unmet condition before the backstop) remain guard-less repairable rejection diagnostics and are not counted; a unified conflict/refusal taxonomy belongs to D63's diagnostics consolidation | merged D62 diff (`d3d2440`), `docs/engineering/AUDIT_ANSWERS.md` A10 #2; `nl -ba src/socius_engine/orchestrator/tick_engine.py | sed -n '565,572p;641,643p'` | low (diagnostics taxonomy; no silent loss) | **candidate** — not changed in cleanup-D62: unified taxonomy is a future code gate (D63 diagnostics consolidation) |
| TD-187 | `src/socius_engine/domain/diagnostics.py:111-115`, `src/socius_engine/domain/errors.py:189-199` | D62-A10 #3: `RejectedAttempt.expected`/`actual` (and the underlying `Conflict`/`TurnRejected` fields) are bounded to `int/str/None`, so a future guard reporting floats or structured values would need the type widened | merged D62 diff (`d3d2440`), `docs/engineering/AUDIT_ANSWERS.md` A10 #3; `nl -ba src/socius_engine/domain/diagnostics.py | sed -n '107,119p'` | low (deliberately minimal type; no current guard needs wider values) | **candidate** — not changed in cleanup-D62: type widening is a schema/code-gate change |
| TD-188 | `src/socius_engine/graph/cypher/write/G7_read_lease.cypher:1-3`, `src/socius_engine/graph/writer.py:200-214` | D62-A10 #4: `G7_read_lease` adds one extra in-tx read only on the lease-failure path; extending `L1_guard_lease` itself to return the blocking holder would avoid the extra template but would change the write guard's semantics, so it was left separate | merged D62 diff (`d3d2440`), `docs/engineering/AUDIT_ANSWERS.md` A10 #4; `nl -ba src/socius_engine/graph/writer.py | sed -n '197,216p'` | none (one in-tx read on failure only) | **candidate** — not changed in cleanup-D62: changing the write guard semantics is a source/code-gate change |
| TD-189 | `src/socius_engine/orchestrator/tick_engine.py:218-240,334,357,580,592,627` | D62-A10 #5: `stage_ms` boundaries place the S2 barrier/arrival/player-dialogue commits in `observe` and the day planner/player actions in `turns` (documented in `tick_engine.py:218-225`); finer per-phase timing can ride the D63 telemetry compression | merged D62 diff (`d3d2440`), `docs/engineering/AUDIT_ANSWERS.md` A10 #5; `nl -ba src/socius_engine/orchestrator/tick_engine.py | sed -n '218,240p'` | none (documented stage boundaries) | **candidate** — not changed in cleanup-D62: more granular timing is a future code/telemetry gate |
| TD-190 | `src/socius_engine/orchestrator/tick_player.py:23`, `src/socius_engine/orchestrator/tick_turns.py:18`, `src/socius_engine/domain/prompts_pl.py:305`, `src/socius_engine/orchestrator/synthesizer.py:55-56` | D63-split leftovers: `tick_player.py:23` imports `utc_now` and `tick_turns.py:18` imports `player_key_for` but neither module uses the name (both hidden behind `# noqa: F401`; `deterministic_uuid` in `tick_player.py:23` is used); `prompts_pl.DEFAULT_MOVE_ORIGIN` is exported in `__all__` with no reference in `src/`, `tests/`, `benchmarks/` or `tools/`; `synthesizer._S2_TICKS_PER_DAY_SENTINEL` and `_S2_CONTRACT_HINT_TEMPLATE` are compatibility aliases with no reader after D63 (the comment says callers/tests inspect the prompt surface) | merged D63 diff (`370d191`); AST unused-import scan (ruff clean only because of `noqa: F401`); `rg -n 'utc_now' src/socius_engine/orchestrator/tick_player.py`; `rg -n 'player_key_for' src/socius_engine/orchestrator/tick_turns.py`; `rg -n 'DEFAULT_MOVE_ORIGIN' src tests benchmarks tools` finds only the definition and `__all__`, same for `_S2_TICKS_PER_DAY_SENTINEL` and `_S2_CONTRACT_HINT_TEMPLATE` | low (dead imports/constants/aliases only; removal is benchmark-neutral per TD-013) | **candidate** — not removed in cleanup-D63: approval-queue write denied (`EPERM` on `.runtime/approvals/D63.jsonl`), so the delete/keep decision is unrecorded; remove in the next code gate or with explicit architect approval |
| TD-191 | `src/socius_engine/orchestrator/tick_engine.py:186`, `pyproject.toml:102-105` | D63-A10 #1: `TickEngine.run_tick` is at McCabe complexity 75, so the ratcheted `max-complexity = 75` ceiling is set by that method (next highest `turn.py:TurnRunner.run_prepared` 36); a future refactor could extract the batch/serial dispatch and player-assembly blocks and lower the ratchet | D63 audit `docs/engineering/AUDIT_ANSWERS.md` A10 #1; `docs/engineering/AUDIT_REPORT.md` T4/A5; `nl -ba src/socius_engine/orchestrator/tick_engine.py \| sed -n '186,200p'` | low (complexity/maintainability; behaviour-neutral extraction needs a code gate) | **candidate** — not refactored: source restructuring belongs to a future code gate |
| TD-192 | `src/socius_engine/orchestrator/context_builder.py:944-983` | D63-A10 #2: `context_builder.py` still builds its prompt line formats and ASCII Polish labels (`AGENT`, `ZDARZ`, `MIEJSCE`, ...) inline; D63 externalised only Polish-character strings and the named prompt/domain vocabulary/templates to `domain/prompts_pl.py`, so moving every line-format template remains a follow-up | D63 audit `docs/engineering/AUDIT_ANSWERS.md` A10 #2; `nl -ba src/socius_engine/orchestrator/context_builder.py \| sed -n '944,983p'` | low (remaining externalisation/refactor; prompt-adjacent source change) | **candidate** — not changed: moving line formats is a prompt-adjacent refactor for a future code gate (manifest hashes must stay pinned) |
| TD-193 | `tools/prompt_manifest.py`, `tools/audit_repo.py`, `tools/doctor.py` | D63-A10 #4: `tests/conftest.py` and `tests/helpers.py` are now strictly type-checked by `make typecheck`, but the standalone test-loaded scripts `tools/prompt_manifest.py` and `tools/audit_repo.py` remain outside the mypy strict surface; D68 adds `tools/doctor.py` (513 lines, stdlib only) to the same untracked script surface | D63 audit `docs/engineering/AUDIT_ANSWERS.md` A10 #4; D68 diff adds `tools/doctor.py`; `Makefile:102` (D68-shifted from `:60`; D64-shifted from `:46`; `mypy --strict --follow-imports=silent tests/conftest.py tests/helpers.py`) | low (typing coverage gap; tooling change in a future code/type gate) | **candidate** — not changed: `tools/` typing scope is a future tooling/code gate |
| TD-194 | `src/socius_engine/domain/decision.py:177-230` | D63-A10 #5 + audit non-blocking #3: `AgentTurnReport.__init__(**data: Any)` compatibility keeps legacy flat kwargs legal but weakens mypy's required-field checking for direct report constructors, and `AgentTurnReport.model_json_schema()` now shows the nested `diagnostics` sub-model while `model_dump()`/`model_dump_json()` stay flat; no in-tree consumer reads the report schema | D63 audit `docs/engineering/AUDIT_ANSWERS.md` A10 #5 and `docs/engineering/AUDIT_REPORT.md` non-blocking observation #3; `nl -ba src/socius_engine/domain/decision.py \| sed -n '174,232p'` | low (typing/schema ergonomics; call-site migration is a code/schema gate) | **candidate** — not changed: migrating call sites to nested `TurnDiagnostics(...)` construction or adding a schema alias is a future code gate |
| TD-195 | `src/socius_engine/orchestrator/tick_helpers.py:104` | D63 audit non-blocking #1: `_default_ambient_beats` moved to `tick_helpers.py:104` with an explicit `fixture_path` argument; `TickEngine.__init__` always passes `_DEMO_FIXTURE_PATH`, so engine behaviour is identical, but a direct call with no `fixture_path` now returns `()` instead of reading the demo fixture (private helper, no production caller) | D63 audit `docs/engineering/AUDIT_REPORT.md` non-blocking observation #1; `nl -ba src/socius_engine/orchestrator/tick_helpers.py \| sed -n '100,125p'` | low (private helper default semantics; no current caller) | **candidate** — not changed: restoring the implicit fixture default or documenting it is a source decision for a future code gate |
| TD-196 | `src/socius_engine/domain/prompts_pl.py:132-134` | D63 audit non-blocking #2: `render_s2_contract_hint` performs only sentinel substitution; the pre-split private wrapper validated `ticks_per_day` and `MemorySynthesizer.__init__` still calls `validate_ticks_per_day` before rendering (`synthesizer.py:140`), so reachable production paths are unchanged, but a direct call with an invalid integer no longer raises | D63 audit `docs/engineering/AUDIT_REPORT.md` non-blocking observation #2; `nl -ba src/socius_engine/domain/prompts_pl.py \| sed -n '130,135p'`; `src/socius_engine/orchestrator/synthesizer.py:140` | low (direct-call validation edge; no production path) | **candidate** — not changed: adding validation back to the leaf renderer is a source/behaviour refinement for a future code gate |
| TD-197 | `src/socius_engine/orchestrator/turn.py:113-117`, `src/socius_engine/orchestrator/turn_repair.py:23,49` | D63 split left `turn._TRANSPORT_CAUSE_CHARS` as a compatibility module global, but `turn_repair.transport_cause_text` reads the `turn_constants.TRANSPORT_CAUSE_CHARS` import directly, so patching `turn._TRANSPORT_CAUSE_CHARS` (as `tests/unit/test_prompt_manifest.py:586` does for a neutrality check) no longer affects the repaired text; unlike `_REPEAT_WINDOW_TICKS`/`_REPEAT_REPAIR_HINT`, which the turn loop still reads | merged D63 diff (`370d191`); `rg -n '_TRANSPORT_CAUSE_CHARS' src tests`; `nl -ba src/socius_engine/orchestrator/turn.py \| sed -n '113,118p'; nl -ba src/socius_engine/orchestrator/turn_repair.py \| sed -n '20,50p'` | low (private patch seam consistency; no current behavioural assertion) | **candidate** — not rewired in cleanup-D63: whether to route the seam through the facade or drop the alias is a private-helper/source decision for a future code gate |
| TD-198 | `src/socius_engine/orchestrator/activation.py:113,141-174,209-228` | D64-OBS-1: `ActivationScheduler.activate` does not deduplicate duplicate agent keys — `for agent in sorted(agents)` (`:113`) and `_default_plan` (`:209-214`) iterate the raw sequence, so `activate(["a", "a"], None, [event], 0, {"a": AgentSignals()})` returns `active == ("a", "a")` (and duplicate `state`/`reasons`/`stats.total`), while callers treat agent keys as a distinct set; the D64 property test pins the expected dedup as a strict xfail | merged D64 diff (`72886b0`, merge `4d82709`); `tests/unit/test_d64_properties_orchestrator.py:773-798` (`test_activation_duplicate_agent_keys_are_deduplicated`, strict xfail citing D64-OBS-1); `nl -ba src/socius_engine/orchestrator/activation.py | sed -n '108,176p;202,229p'`; `AUDIT_REPORT.md` Round 154 follow-up / `AUDIT_ANSWERS.md` A9 | low–medium (behavioural input-validation edge; may change activation output and benchmark digests, so it needs a src decision + gate/re-stamp) | **candidate** — not changed in cleanup-D64: behavioural fix requires an architect decision/code gate; approval-queue write denied (`EPERM` on `.runtime/approvals/D64.jsonl`) |
| TD-199 | `src/socius_engine/domain/decision.py:588,604-663`, `src/socius_engine/orchestrator/tick_engine.py:389,446,511-522,648` | D64-OBS-2: `TickReport.batch_ids` is covered by the deterministic digest (`decision.py` exclude set `:615-655` does not exclude `batch_ids`), so the serial (batch-size 1) and batched (batch-size 16) paths differ at tick 10 — serial digest `c9f1e6a1…`, batched `e8f65dbb…` — even though decisions and commands are identical; `batch_ids` is batch-scheduling observability like `stage_ms`, not replay state | merged D64 diff (`72886b0`); `tests/fixtures/d64/golden_trace_demo.json`; `tests/integration/test_d64_golden_trace.py:231-248` (`test_golden_trace_serial_and_batched_digests_are_identical`, strict xfail citing D64-OBS-2); `rg -n 'batch_ids' src/socius_engine`; Round 154 follow-up / `AUDIT_ANSWERS.md` A9 | medium (digest-contract/pinned-digest change; affects `TickReport.deterministic_digest()` and recorded digests, so needs a digest decision + gate/re-stamp) | **candidate** — not changed in cleanup-D64: digest-contract change requires an architect decision/code gate and re-stamp; approval-queue write denied (`EPERM` on `.runtime/approvals/D64.jsonl`) |
| TD-200 | `tests/unit/test_d64_gatekeeper_model.py:41`; `tests/unit/test_d64_properties_orchestrator.py:776-777`; `tests/integration/test_d64_golden_trace.py:234-236` | D64 test-only leftovers: module-level `SESSION = "d64"` in `test_d64_gatekeeper_model.py:41` has no reader (every `_decision(...)` call passes a session literal and `_ctx` does not use it); the two strict xfail reasons cite only `AUDIT_ANSWERS` A9 and not the new tracked rows TD-198/TD-199 | merged D64 diff (`72886b0`); AST/rg scan of all nine D64 Python files (`SESSION` refs=1: its definition only); `rg -n 'AUDIT_ANSWERS|SESSION' tests/unit/test_d64_gatekeeper_model.py tests/unit/test_d64_properties_orchestrator.py tests/integration/test_d64_golden_trace.py`; `ruff check`/`ruff format --check` clean | none (dead test constant + test-docstring wording only; deletion/edit is benchmark-neutral per TD-013) | **candidate** — not removed in cleanup-D64: approval-queue write denied (`EPERM` on `.runtime/approvals/D64.jsonl`), so the test-only delete/edit decision is unrecorded; safe for the next code gate or explicit approval |
| TD-201 | `automation/workflow/check-role-scope.sh:216-222` | D68-A9 #1: the implementer case hard-codes `README.md` as denied and consults `implementer_path_allowed` only for `benchmarks/results/*`, `benchmarks/evidence/*` and `world/*`, so `ImplementerWrite: README.md` in the D68 gate header was ignored (the scope checker reported README as out-of-scope while the generated sandbox policy honoured the header; D68 merged after the architect adopted the README block on `main`) | D68 audit `docs/engineering/AUDIT_ANSWERS.md` A8/A9 #1; `sed -n '210,225p' automation/workflow/check-role-scope.sh`; D68 `AUDIT_ANSWERS.md` A8 output `check-role-scope: implementer has out-of-scope changes since main: README.md` | low (workflow-tooling mismatch; no runtime effect; must preserve the D33-T5 deny when the header does not include README) | **candidate** — not changed in cleanup-D68: workflow-script behaviour change belongs to a future tooling/workflow gate (or explicit architect approval) with a `test-workflow.sh` case |
| TD-202 | `tools/doctor.py:24-33,185-203` | D68-A9 #2: `doctor.check_env` validates only the 8 core required keys, and `make bootstrap` deliberately preserves an existing `.env`; newly added optional keys in `.env.example` (`CAPTURE_REJECTIONS`, `REJECTION_EXCERPT_CHARS`, `INTERACTIVE*`, `TICKS_PER_DAY`, `NEO4J_READ_*`, `NEO4J_WRITE_*`) can be absent from an older worktree `.env` without any diagnostic | D68 audit `docs/engineering/AUDIT_ANSWERS.md` A9 #2; `sed -n '24,33p;185,203p' tools/doctor.py`; `.env.example:7-10,34-37`; the D68 worktree `.env` lacked those keys | low (optional-key drift stays silent until a feature uses the key; a future `doctor` informational check) | **candidate** — not changed in cleanup-D68: new observable `doctor` output is a tooling/behaviour change for a future tooling gate or explicit architect approval |
| TD-203 | `Makefile:62-81`, `tests/unit/test_provider_keys.py:34-36` | D68-A9 #4: `make test-fast`/`make test-full` inherit the developer environment; when `LLM_API_KEY`/`LLM_SYSTEM2_API_KEY` are exported the pre-existing `test_settings_defaults_to_no_key` fails because `Settings(_env_file=None)` still reads process env (not a D68 regression; surfaced in every D68 run) | D68 audit `docs/engineering/AUDIT_ANSWERS.md` A9 #4 and environment note; `.env.example:22`; `tests/unit/test_provider_keys.py:34-36`; deterministic runs used `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` (`1719 passed, 1 xfailed` after cleanup-D68 tests) | low (test-env isolation; green in a clean env and CI) | **candidate** — not changed in cleanup-D68: changing the test/Make target environment is a test/tooling behaviour change for a future code/test gate |

Rules:

- A finding must name the file/line and the tool or diff that suggested it.
- “Unused” from `vulture`/`ruff` is a candidate, not a deletion order.
- Never list generated artefacts (`benchmarks/results/**`, `traces/**`, `docs/*.docx`, `world/**`) as
  cleanup targets; they are regenerated, not refactored.
- Behaviour changes belong in `docs/engineering/TASKS.md`, not here.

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

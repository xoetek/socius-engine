# AUDIT_ANSWERS

Gate: D51
Round: D51-R1
Status: READY_FOR_AUDIT

Worktree: `.worktrees/d51-improv-conditions`
Branch: `feature/d51-improv-conditions`
Implementation commit: `092690a64f5a2852405620fbfd9bd247cc5dce45` (`D51-T1..T4: IMPROVISE action event, witness stimulus, declarative task conditions and repairable unmet precheck`)
Branch base / `main` at gate open: `84caeb5af39d2b7ef553621cfd0cb83c3c82ccb7` (contract code baseline and V3 base pre-run commit); worktree `main` merged before final runs: `main` = `8cb8289a30978c3355949afec227d56bdc7a1fd4`, `git merge main` -> `Already up to date.` (code baseline unchanged since `84caeb5`)
Evidence commit: the branch tip containing this file, the manifest pair/eligibility, the copied base summary, the treatment summary and the mock re-stamp CSVs

Subagents used (routing table, `agentScope="both"`, `confirmProjectAgents=false`):
- **impl-graph** — `src/socius_engine/domain/*`, `src/socius_engine/graph/*` (Improvise action/EventKind, condition DSL/evaluator, fixture validation, T17 + T22..T25 templates, seed props, writer mapping/guard dispatch).
- **impl-orchestrator** — `src/socius_engine/orchestrator/*` (gatekeeper mapping/in-transit, validator precheck/cypher scan, context condition rendering, executor mapping, prompt/hint + attempted-action diagnostic, stimulus loop extension).
- **impl-bench** — `benchmarks/harness/{metrics,ab_external}.py` (improv/condition/leak metrics and aggregation keys).
The lead implemented the tests, integration/DB verification, manifest pair/eligibility, mock re-stamp, provider pair bookkeeping and this evidence file. No built-in `worker` or `tester` was used.

Environment notes (transparent):
- Runtime: worktree `.venv` (CPython 3.11.17); lint/mypy/pytest/make audit run from the worktree.
- Provider probe before the treatment measurement: `curl -sS -m 8 -o /dev/null -w '%{http_code}\n' https://api.deepseek.com/v1/models` -> `401` (reachable).
- V3 base pre-run was produced by the **architect** at `84caeb5` in `/private/tmp/d51-base` with `arm=B_d51_base` (80/80 ticks, seed 42, `--s2`, `--capture-rejections`, `dirty=false`, `reset_verified=true`, resolved `DeepSeek-V4.1-Flash`, database `neo4j` on the local `7687` container). The lead copied only its `summary.json` into `benchmarks/results/external/ab-armB-d51-base/summary.json`; the base trace is not committed (gitignored policy).
- Treatment arm ran at clean implementation commit `092690a` on the local `7687` container, database `neo4j`, after the base run finished (no concurrent provider arms). The first invocation of `uv run` failed before starting any measurement with `error: Could not acquire lock` / `Could not create temporary file ... .runtime/cache`; re-run with the worktree-local `UV_CACHE_DIR=.venv/.cache/uv` succeeded (`rc=0`). Only the successful run's summary is committed; its recorded command is `uv run python benchmarks/harness/ab_external.py --arm B_d51 --ticks 80 --seed 42 --s2 --capture-rejections --out benchmarks/results/external/ab-armB-d51 --database neo4j`.
- Integration/concurrency tests used the repo's standard `seeded` fixture with the environment-only `/private/tmp/d70-shim/testcontainers/neo4j.py` shim pointing at the allowed loopback test container `bolt://127.0.0.1:7688` (random testcontainers ports are blocked by the role sandbox); no test/repo file was changed for it. The `7688` container was cleared once after the mock benchmark (`MATCH (n) DETACH DELETE n`), then all 159 integration and 6 concurrency tests passed on the final tree.
- Worktree `make audit` reports the documented TD-010 DOCX checkout-mtime `WARN`; the same `tools/audit_repo.py` on `main` reports `0 fail, 0 warn, 8 info` (no thesis link FAILs; DOCX warn is the checkout artefact).

---

## A1 — `IMPROVISE` action schema + hint + `T17_improv_event.cypher` (I1–I2)

**Claim.** `IMPROVISE` is in the S1 action union with exactly `type`, `what` (1..200 chars, non-blank) and inherited `rationale`; the prompt/contract hint explicitly opens the "an act no typed verb covers" door. `T17_improv_event.cypher` writes only one PUBLIC `Event {kind: 'action', key: e_<turn_id>:improv}`, the actor `PARTICIPATED_IN`, `OCCURRED_AT` the actor's location, co-located witnesses via the D35-T2 rule, and the Agent version CAS. No Fact, Item, relation, task or belief is written; summary is derived (`"<actor>: <what>"`, bounded) and replay is a ledger/key no-op. `EventKind.ACTION = "action"` is the only new EventKind.

**Where.**
- `src/socius_engine/domain/actions.py:112` (`Improvise`), `:126` (`AgentAction` union); `src/socius_engine/domain/enums.py:105-107` (`EventKind.ACTION = "action"`).
- `src/socius_engine/orchestrator/turn.py:209-211` (`SYSTEM_PROMPT` door sentence), `:826` and `:835` (`_structured_hint` shape + rule); `:92`, `:133`, `:152`, `:760` (`_ACTION_FIELDS`, alias, shape inference, coercion).
- `src/socius_engine/orchestrator/gatekeeper.py:201-215` maps `Improvise` to exactly one `ValidatedAction(kind="improv", params={what, summary, location_key})`.
- `src/socius_engine/domain/writes.py:27` (`"improv"` kind); `src/socius_engine/graph/writer.py:38`, `:57`, `:69`, `:90`, `:105` (template map, condition map, version/lease/CAS guards).
- `src/socius_engine/graph/cypher/write/T17_improv_event.cypher:1-40` (Event-only write, version CAS, actor/witness `PARTICIPATED_IN`, `OCCURRED_AT`, no other entity write).
- `src/socius_engine/orchestrator/executor.py:162-168` maps the committed action to adapter command type `OBSERVE` with payload `what`/`rationale` (no simulation change).

**Tests.** `tests/unit/test_d51_improv_conditions.py::test_improvise_schema_bounds_and_no_new_fields`, `::test_event_kind_action_is_the_only_new_event_kind`, `::test_prompt_and_hint_open_the_improvise_door_explicitly`, `::test_t17_template_is_an_event_only_write_with_version_guard_and_witnesses`, `::test_improvise_maps_to_one_event_only_write_and_executor_command`; `tests/integration/test_d51_improv_conditions.py::test_improvise_writes_only_action_event_with_witnesses_and_visibility`.

**Command + output.**
```
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1114 passed in 4.11s
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration -q -o addopts="" -p no:cacheprovider
159 passed in 15.55s
```
The integration test reads the committed graph: `e_d51:it:1:kael:improv` has `kind='action'`, `visibility='PUBLIC'`, `summary='kael: tańczy w środku bójki'`, `OCCURRED_AT` `karczma`, roles `{kael: actor, barris: witness, marta: witness}` (no dorian), Fact/Item/Task counts unchanged, Event count +1, replay leaves count at 1.

---

## A2 — Validation: length, `E_CYPHER_LEAK`, `E_IN_TRANSIT`, counters (I3)

**Claim.** `what` is non-empty and ≤200; the D41 cypher/vocab scan covers `what` and reports `/action/what`; an in-transit actor is refused with existing `E_IN_TRANSIT` in both SemanticValidator and gatekeeper mapping; committed improv is counted (`improv_commits`), failed improv is counted (`improv_degraded`), and `cypher_leak_on_what` counts leaks attributed to `what`. No LLM judge or prose score exists.

**Where.** `src/socius_engine/domain/actions.py:112-121`; `src/socius_engine/orchestrator/validators.py:150` (`KNOWN_ACTION_TYPES`), `:266-279` (`_cypher_leak_pointer`), `:400` (in-transit includes `Improvise`), `:585-595` (scan + pointer); `src/socius_engine/orchestrator/gatekeeper.py:148-156` (in-transit mapping refusal); `src/socius_engine/domain/decision.py:140-142`, `:374-378` (`attempted_action_type` diagnostic, digest-excluded); `src/socius_engine/orchestrator/turn.py:1090`, `:1110`, `:956/991/1184/1250/1322` (per-reported diagnostic); `benchmarks/harness/metrics.py:373-409` (`_improv_commits`, `_improv_degraded`, `_cypher_leak_on_what`), `:2157-2159` (top-level metrics); `benchmarks/harness/ab_external.py:973-975`, `:1001-1003` (matrix aggregation keys).

**Tests.** `tests/unit/test_d51_improv_conditions.py::test_grammar_and_semantic_accept_valid_improvise_and_reject_bad_shape`, `::test_cypher_leak_scan_covers_improvise_what_and_points_at_it`, `::test_in_transit_improvise_is_refused_with_existing_code_in_both_layers`, `::test_turn_runner_records_improvise_commit_and_failed_attempt_diagnostic`, `::test_metrics_count_improv_commits_degraded_and_cypher_leak_on_what`.

**Command + output.** Covered by the unit command above (`39 passed` for the D51 unit file alone: `.venv/bin/python -m pytest tests/unit/test_d51_improv_conditions.py -q` -> `39 passed`). The metrics test builds one committed IMPROVISE command + one degraded turn with an `E_CYPHER_LEAK [ /action/what ]` rejection and asserts `improv_commits == 1`, `improv_degraded == 1`, `cypher_leak_on_what == 1` in both `metrics_from_reports` and `evaluation_from_reports`.

---

## A3 — Stimulus + visibility (I4)

**Claim.** A committed `IMPROVISE` action Event is visible only to its actor/witnesses through the existing `ego_vis_d*` Event gate and renders in `ZDARZENIA` like any Event. Its co-located witnesses receive one next-tick stimulus (actor excluded), with deterministic id `derive_seed(session_seed, tick, "improv:" + event_key)` and summary `"<actor>: <what>"` truncated to the existing 200-char stimulus limit; replay enqueues once via deterministic id + `EventQueue` dedupe. Non-speech typed effects (`MOVE_TO`, `GIVE`, etc.) enqueue nothing and activation is otherwise unchanged.

**Where.** `src/socius_engine/graph/cypher/write/T17_improv_event.cypher:1-40` (Event + witnesses/OCCURRED_AT); `src/socius_engine/orchestrator/tick_engine.py:633-735` (speech unchanged; `Improvise` branch uses `e_<tx>:improv`, `event_participants`, `OBJECT_INTERACTION`, `derive_seed(..., f"improv:{event_key}")`, `summary = f"{actor}: {action.what}"[:200]`, `tick_id+1`); `src/socius_engine/orchestrator/context_builder.py` event rendering (`_event_lines`); existing `graph/cypher/read/ego_vis_d{1,2,3}.cypher` Event gate (unchanged).

**Tests.** Unit: `tests/unit/test_d51_improv_conditions.py::test_improvise_enqueues_one_next_tick_witness_stimulus_actor_excluded`, `::test_improvise_stimulus_id_is_event_key_derived_and_replay_once`, `::test_improvise_participant_read_failure_records_error_and_still_stimulates_nobody`, `::test_non_speech_typed_effect_enqueues_no_stimulus`. Integration: `tests/integration/test_d51_improv_conditions.py::test_improvise_writes_only_action_event_with_witnesses_and_visibility`, `::test_committed_improvise_stimulates_co_located_witnesses_next_tick`, `::test_replaying_improvise_tick_enqueues_one_stimulus`.

**Command + output.** Integration command above (`159 passed`). The stimulus test observes tick 1 with exactly one stimulus for kael's tick-0 improv: `actor_id='kael'`, `kind='OBJECT_INTERACTION'`, `target_ids=('barris','marta')`, `payload={'summary':'kael: tańczy w środku bójki'}`; barris/marta activate with reason containing `event` and prompts contain the summary; dorian (rynek) is not stimulated and does not see the Event. Replay: `depth_after_first == 1`, `engine.event_queue.depth == 1`, one event after `freeze(1)`.

---

## A4 — Declarative task conditions: DSL, validation, four guards, `deliver_item` equivalence (I5)

**Claim.** `TaskSeed.condition` is a closed structured object with exactly four predicates (`at(agent, loc)`, `item_at(item, loc)`, `item_owned(item, agent)`, `debt_amount(fact, amount)`), validated at fixture load (unknown kind, unknown/missing param, wrong type, dangling refs -> `ValueError`). Four static read-only guard templates `T22_condition_at` / `T23_condition_item_at` / `T24_condition_item_owned` / `T25_condition_debt_amount` are dispatched by the writer; `COMPLETE_TASK SUCCESS` runs the task's condition guard. Legacy `deliver_item` + `location` compiles to `item_at(deliver_item, location)` at seed time and uses the same T23 guard path; existing `T12_task_settled_guard` and `T21_delivery_guard` remain semantically equivalent. `world/demo_v1.json` is unchanged.

**Where.** `src/socius_engine/domain/conditions.py:33-220` (`TaskCondition`, `format_condition`, `condition_from_props`, `evaluate_condition`); `src/socius_engine/domain/ontology.py:298-312` (`condition`, `effective_condition`), `:416-451` (fixture-load dangling-ref validation); `src/socius_engine/graph/seed.py:117-145`, `:221-228` (condition props persisted); `src/socius_engine/graph/cypher/read/tasks.cypher` (condition fields in task rows); `src/socius_engine/graph/cypher/read/T22_condition_at.cypher`, `T23_condition_item_at.cypher`, `T24_condition_item_owned.cypher`, `T25_condition_debt_amount.cypher`; `src/socius_engine/graph/writer.py:57-62`, `:268-289` (canonical guard dispatch; T12 kept); `src/socius_engine/orchestrator/gatekeeper.py` (COMPLETE_TASK SUCCESS sets `requires_settled=True`); existing `T12_task_settled_guard.cypher`, `T21_delivery_guard.cypher`.

**Tests.** Unit: `tests/unit/test_d51_improv_conditions.py::test_demo_legacy_deliver_item_compiles_to_item_at`, `::test_four_condition_predicates_validate_and_format`, `::test_condition_schema_rejects_unknown_kind_param_or_type`, `::test_world_fixture_rejects_dangling_condition_references`, `::test_condition_templates_are_four_read_only_guards_not_specializations`, `::test_pure_condition_evaluator_covers_all_four_predicates_and_unknown`. Integration: `tests/integration/test_d51_improv_conditions.py::test_legacy_deliver_item_precheck_commit_backstop_and_t21_equivalence`, `::test_at_condition_precheck_and_commit_guard`, `::test_item_owned_condition_precheck_and_commit_guard`, `::test_debt_amount_condition_precheck_and_commit_guard`; existing D48 suite (`tests/integration/test_d48_world_effects.py` 11 passed; precheck now repairable so the two wrong-delivery tests repeat the refusal 3 times).

**Command + output.** See A1 commands. Equivalence is asserted on the seeded graph: for `t_seed_herbs`, `T21_delivery_guard` and `T23_condition_item_at` both return a row while `i_ziola` is carried and both return no row after `DROP` places it at `rynek`; the task then closes to `done`. `world/demo_v1.json` sha256 is identical on `main` and branch (`19c65886…c0019`).

---

## A5 — Unmet-condition visibility + repairable precheck + commit backstop (I6)

**Claim.** The task line renders the effective condition and snapshot status (`|warunek: item_at(i_ziola, rynek) — NIESPEŁNIONY`; `SPEŁNIONY` when met; `NIEZNANY` when not snapshot-derivable), and tasks without a condition are byte-identical to pre-D51. `SemanticValidator` prechecks snapshot-derivable conditions for `COMPLETE_TASK SUCCESS` and refuses with repairable `E_TASK_REQUIREMENT_UNMET` (`retryable=True`, pointer `/action/task_id`); `PARTIAL`/`FAILED` are never prechecked. The commit-time guard (T22..T25 in the writer) stays as the race-safe backstop and raises `Conflict(E_TASK_REQUIREMENT_UNMET, policy=REJECT, guard=condition_<kind>)`; `metrics`/`evaluation` reports the split (`condition_refusal`: `repairable`, `recovered`, `degraded`, `commit_guard_degraded`).

**Where.** `src/socius_engine/orchestrator/context_builder.py:502-548` (`_task_lines` condition + status segment); `src/socius_engine/orchestrator/validators.py:561-582` (repairable precheck); `src/socius_engine/graph/writer.py:268-289` (commit guard); `benchmarks/harness/metrics.py:325-370` (`_condition_refusal_split`), `:1718-1760` (evaluation wiring), `:2150-2160` (top-level metrics).

**Tests.** Unit: `tests/unit/test_d51_improv_conditions.py::test_semantic_validator_prechecks_unmet_condition_repairably_and_skips_non_success`, `::test_context_task_line_renders_condition_status_and_keeps_plain_tasks_unchanged`, `::test_condition_refusal_split_counts_repairable_recovered_degraded_and_backstop`. Integration: four condition tests above (each asserts precheck rejection detail has `/action/task_id` and **no** `guard=`, then direct-writer backstop `guard=condition_<kind>`, then met closure) and `::test_legacy_deliver_item_precheck_commit_backstop_and_t21_equivalence` (also asserts the rendered line flips to `— SPEŁNIONY`).

**Recorded-pair split before→after (honest, single seed):**
- **Base (`84caeb5`, 80 ticks, seed 42, `--s2`)**: `repair_outcomes.E_TASK_REQUIREMENT_UNMET = {recovered: 0, recovered_on_attempt_2: 0, degraded: 8}`; all 8 `error_details` entries are `guard=delivery_guard node=t_seed_herbs expected=none actual=unknown`; `degraded_reasons.E_TASK_REQUIREMENT_UNMET = 8`. The old base code has no `condition_refusal` object, so from its recorded diagnostics the split is repairable 0 / recovered 0 / degraded 8 / commit-guard degraded 8. (D50's 15-of-19 figure was a different sampled arm; this D51 base pre-run measured 8.)
- **Treatment (`092690a`, 80 ticks, seed 42, `--s2`)**: `evaluation.condition_refusal = {repairable: 0, recovered: 0, degraded: 0, commit_guard_degraded: 0}`; `E_TASK_REQUIREMENT_UNMET` does not appear in `degraded_reasons`, `errors` or `repair_outcomes` (`COMPLETE_TASK` claims = 5, verified closures = 1). In this sample the class did not occur at all; this is **not** evidence that the precheck reduced the rate (see A8).

---

## A6 — V1 manifest pair + eligibility (`pair_required: true`) + V3 base pre-run record (I7)

**Claim.** The prompt-affecting surface moved: base vs new manifest differs on `system_prompt_sha256`, `structured_hint_sha256.json_object`, `action_schema_sha256`, and five `mock_context_sha256` entries; fixture/S2/repair hashes did not move. Eligibility with activation count 0 and `--measurement-gate` is `pair_required`/`pair_required: true` (`reasons = manifest_hash_changed, measurement_gate, no_prior_activation`); activation count 0 is explicitly a negative result (no prior recorded activation of this feature). V3 base pre-run is recorded at `84caeb5` (architect run), 80/80 ticks, seed 42, `--s2`, `--capture-rejections`, `dirty=false`, `reset_verified=true`, both model ids `deepseek-flash` -> resolved `DeepSeek-V4.1-Flash`.

**Where / artefacts.**
- `benchmarks/results/external/ab-d51-manifests/base.json` (`sha256 1bafb3d9…2ebe`), `new.json` (`sha256 2b9aa8aa…dfff`), `eligibility.json` (`sha256 45f5e37d…8ffd`).
- Eligibility content: `verdict: "pair_required"`, `pair_required: true`, `reasons: ["manifest_hash_changed","measurement_gate","no_prior_activation"]`, `changed_fields: []`, `digest_changed: false`, `dispatch_changed: false`, `manifest_pair.hashes_equal: false`, base content hash `9929721bfca2d4c164550d0c8835415b82938f0eb3800b02f601830c5d346a65`, new content hash `22af387ebdd014891db1d148cc93100fba1f57f2ba5435c69d752606e9e71604`; changed hashes: `action_schema_sha256`, `mock_context_sha256.{repeat_turn_0,repeat_turn_1,repeat_turn_1_repair,turn_0,turn_0_repair}`, `structured_hint_sha256.json_object`, `system_prompt_sha256`.
- Copied base summary: `benchmarks/results/external/ab-armB-d51-base/summary.json` (`sha256 8e45d43d…b08b`), `arm=B_d51_base`, `commit=84caeb5af39d2b7ef553621cfd0cb83c3c82ccb7`, `dirty=False`, `reset_verified=True`, `ticks_completed=80`, `seed=42`, `s2.enabled=True`, `incomplete=False`, model resolved `DeepSeek-V4.1-Flash`.

**Commands + output.**
```
$ .venv/bin/python tools/prompt_manifest.py manifest --s2 --out benchmarks/results/external/ab-d51-manifests/new.json
$ .venv/bin/python tools/prompt_manifest.py eligibility --base .../base.json --new .../new.json \
    --activation-count 0 --measurement-gate --out .../eligibility.json
# eligibility.json: "verdict": "pair_required", "pair_required": true, reasons as above
```

---

## A7 — Recorded provider pair with D50 evaluation metrics (I7)

**Claim.** The recorded pair is base `benchmarks/results/external/ab-armB-d51-base/summary.json` (`B_d51_base`, `84caeb5`, `dirty=false`, `reset_verified=true`, 80/80 ticks, seed 42, `--s2`, `DeepSeek-V4.1-Flash`) vs treatment `benchmarks/results/external/ab-armB-d51/summary.json` (`B_d51`, `092690a`, `dirty=false`, `reset_verified=true`, 80/80 ticks, seed 42, `--s2`, `--capture-rejections`, `DeepSeek-V4.1-Flash`, `--database neo4j`, `sha256 01a8b9ab…15eb5`). Both are single-seed, single-provider samples.

| Metric | Base `B_d51_base` (`84caeb5`) | Treatment `B_d51` (`092690a`) |
|---|---|---|
| turns | 107 | 124 |
| degraded / rate | 56 / 0.5234 | 49 / 0.3952 |
| degraded_reasons | `E_SCHEMA_TYPE 32`, `E_STALE_SNAPSHOT 9`, `E_TASK_ILLEGAL_TRANSITION 5`, `E_TASK_REQUIREMENT_UNMET 8`, `E_TRUNCATED 2` | `E_SCHEMA_TYPE 47`, `E_CYPHER_LEAK 2` |
| transport degraded/failures | 0 / 0 (`RetryableError: empty response` 2 causes) | 0 / 0 |
| non-WAIT rate | 0.6542 (70/107) | 0.5806 (72/124) |
| verified_task_closures / claims / precision | 0 / 19 / 0.0 | 1 / 5 / 0.2 |
| effect_changes | 0 | 0 |
| `improv_commits` / `improv_degraded` | not emitted by base commit | 0 / 0 |
| `cypher_leak_on_what` | not emitted by base commit | 0 (total `E_CYPHER_LEAK` 2, both `/rationale`) |
| `condition_refusal` | not emitted by base commit; from `repair_outcomes`: recovered 0, degraded 8 (all commit guard `delivery_guard`) | `{repairable: 0, recovered: 0, degraded: 0, commit_guard_degraded: 0}` |
| usage calls/attempts/tokens | 244 / 281 / 1,325,444 | 263 / 287 / 1,448,038 |
| S2 committed | 0 | 0 |

**Command + output.** Recorded commands:
```
base:       uv run python benchmarks/harness/ab_external.py --arm B_d51_base --ticks 80 --seed 42 --s2 --capture-rejections --out benchmarks/results/external/ab-armB-d51-base
treatment:  uv run python benchmarks/harness/ab_external.py --arm B_d51 --ticks 80 --seed 42 --s2 --capture-rejections --out benchmarks/results/external/ab-armB-d51 --database neo4j
```
Both summaries record `"ticks_completed": 80`, `"ticks_requested": 80`, `"incomplete": false`, `"dirty": false`, `"reset_verified": true`, `"s2": {"enabled": true, ...}`, resolved model `{"id":"deepseek-flash","name":"DeepSeek-V4.1-Flash"}`.

---

## A8 — Honest reading (what the pair does and does not show)

- **Negative activation result (explicit).** In the treatment sample the model emitted **zero** `IMPROVISE` actions (`improv_commits = 0`, `improv_degraded = 0`; actions were `BEGIN_TASK 6, COMPLETE_TASK 5, INTERACT_WITH 4, MOVE_TO 3, SPEAK_TO 54, WAIT 52`). The prompt/contract hint opens the door, but this 80-tick seed-42 sample does **not** show the model walking through it. No numeric improv cap is claimed or needed from this pair.
- **Condition split is a zero-observation, not a measured reduction.** Base had 8 degraded `E_TASK_REQUIREMENT_UNMET` turns (all commit-time `delivery_guard`, 0 recovered); treatment had 0 occurrences of `E_TASK_REQUIREMENT_UNMET` in any attempt/degraded reason (`condition_refusal` all zeros). Thus this pair cannot attribute the lower degraded count in the treatment to the D51 precheck: the class simply was not sampled, and the provider/sampling drift also moved `E_SCHEMA_TYPE` counts (32 -> 47), turns (107 -> 124), non-WAIT rate (0.6542 -> 0.5806) and closures (0 -> 1). The mechanism proof is the deterministic unit/integration suite, not this pair.
- **`E_CYPHER_LEAK` on `what`**: treatment recorded 2 `E_CYPHER_LEAK` rejections, both `[/rationale]`; `cypher_leak_on_what = 0`. The D41 scan covering `what` is proven by the unit test (`/action/what` pointer), not by a sampled provider leak.
- **Single-seed, single-provider caveat.** One seed (`42`), one provider (`deepseek-flash` -> `DeepSeek-V4.1-Flash`), one 80-tick run per arm; no distribution or statistical claim is made. The pair is observability and eligibility evidence only; the deterministic tests remain the acceptance proof.

---

## A9 — No regression + mock re-stamp (I7)

**Claim.** On the final tree (after `git merge main` -> already up to date): `ruff check` and `ruff format --check` pass, `mypy --strict` passes over the four packages, unit/contract/e2e `1114 passed`, integration `159 passed`, concurrency `6 passed`, `make audit` `0 fail, 1 warn, 6 info` (the warn is the documented TD-010 DOCX checkout-mtime artefact; the two thesis link FAILs do not occur in this worktree, and `main` audit is `0 fail, 0 warn, 8 info`). Mock scripted benchmark summaries were regenerated at clean implementation commit `092690a` (`dirty=False`).

**Commands + output.**
```
$ .venv/bin/ruff check .
All checks passed!
$ .venv/bin/ruff format --check .
226 files already formatted
$ .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference
Success: no issues found in 51 source files
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1114 passed in 4.11s
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration -q -o addopts="" -p no:cacheprovider
159 passed in 15.55s
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/concurrency -q -o addopts="" -p no:cacheprovider
6 passed in 3.26s
$ make audit
audit: 0 fail, 1 warn, 6 info
WARN thesis             DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
```
(After this evidence commit, the two bench rows report `INFO bench stamped 092690a…; only docs/artefacts changed since` -> expected `0 fail, 1 warn, 8 info`; the WARN is the same checkout-mtime artefact confirmed on `main`.)

**Mock re-stamp at the implementation commit (`092690a`, clean tree, container `7688` via `PYTHONPATH=/private/tmp/d70-shim`, `NEO4J_DATABASE=neo4j`):**
```
$ .venv/bin/socius bench --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 --out benchmarks/results
bench complete 30 runs → benchmarks/results/summary.csv
$ .venv/bin/socius bench --scenarios demo --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 --ablations activation,batching,grammar --out benchmarks/results/ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv
```
All 30/30 and 40/40 rows are stamped `commit=092690a64f5a2852405620fbfd9bd247cc5dce45`, `dirty=False`; degraded totals remain 0 (main matrix) and 10 (the pre-existing `activation` ablation rows; unchanged). Non-stamp diff vs `main` is limited to `context_tokens_mean` on all rows (e.g. `1048.0 -> 1048.7`) because the new `|warunek: …` task segment is part of the prompt; active turns, agent ticks, activation ratios, degraded flags, consistency flags and every other row column are unchanged.

---

## A10 — Scope boundary

**Claim.** Only the active gate's declared `ImplementerWrite` areas plus necessary companion test edits were changed: `src/socius_engine/domain`, `src/socius_engine/orchestrator`, `src/socius_engine/graph`, `benchmarks/harness/{metrics,ab_external}.py`, `benchmarks/results/**` (mock re-stamp, manifest pair/eligibility, copied base summary, treatment summary), `tests/unit/test_d51_improv_conditions.py`, `tests/integration/test_d51_improv_conditions.py`, and the two existing D48 test files whose expectations D51 intentionally changes (T17 now registered; wrong-delivery precheck is repairable so the refusal repeats 3 attempts). No `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `README.md`, `docs/thesis/**`, DOCX, `world/**`, `tools/**`, `automation/**`, `simulation/**` or `cli/**` edit; no D52 affordance/intent work; no digest-contract or dispatch-contract change (`attempted_action_type` is digest-excluded; existing digest tests pass); no new EventKind beyond `EventKind.ACTION`.

**Where.** `git diff --name-status main...HEAD` (before this evidence commit) lists only those paths; `git diff main...HEAD -- world docs/thesis '*.docx' docs/engineering/TASKS.md docs/engineering/BACKLOG.md README.md` is empty; fixture sha256 equal on both sides (`19c65886fc6c6d145b9ef3aeb43bd8f260c8966376cd6c9085b7dc26c09c0019`).

---

## Open questions / residual limitations

- The snapshot precheck only refuses conditions it can derive from the actor's snapshot; a condition whose referenced entity is hidden from that actor (for example another agent's secret item) passes the precheck and is decided by the commit-time guard (degraded rather than repairable). This is deliberate fail-safe behaviour, not a silent skip; the visible-state cases (all four predicates) are covered by the integration tests.
- The recorded treatment pair did not activate `IMPROVISE` or `E_TASK_REQUIREMENT_UNMET` (negative activation evidence above). Deterministic tests are the mechanism proof; a future measurement gate can use `improv_commits`/`condition_refusal` to detect drift/activation.

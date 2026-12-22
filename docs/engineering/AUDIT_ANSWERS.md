# AUDIT_ANSWERS

Gate: D52
Round: D52-R1
Status: READY_FOR_AUDIT

Worktree: `.worktrees/d52-affordances-intent`
Branch: `feature/d52-affordances-intent`
Implementation commit: `67175fa5adc6d9944bdd85d8a903263035ac7600` (`D52-T1..T3: DOSTĘPNE affordances, structured INTENT resolution/replay and intent metrics`)
Branch base / `main` at gate open: `08ad95ae2f8449db6e615fcea906a5f04dbcee84` (cleanup-D51; V3 base pre-run commit); `git merge main` before final runs -> `Already up to date.` (`main` = `1d01373603192681575c531b024f302de0910573`, code baseline unchanged since `08ad95a`)
Evidence commit: the branch tip containing this file, the manifest pair/eligibility, the copied base summary, the treatment summary and the re-stamped mock summaries

Subagents used (routing table, `agentScope="both"`, `confirmProjectAgents=false`):
- **impl-graph** — `src/socius_engine/domain/*`, `world/demo_v1.json` (`Intent`/`IntentAction`, `IntentRule`/pure resolver, fixture validation, demo synonym table, digest-excluded report fields, `E_INTENT_UNSUPPORTED`).
- **impl-orchestrator** — `src/socius_engine/orchestrator/*` (`DOSTĘPNE` rendering/legend, prompt/hint truthfulness, intent resolution through the normal validator/gatekeeper path, replay seam, diagnostics, tick replay hook).
- **impl-bench** — `benchmarks/harness/{metrics,ab_external}.py` (`intent_*` counters/histograms and matrix aggregation key).
The lead wrote the D52 unit/integration tests, ran the final validation/DB suites, manifest pair/eligibility, mock re-stamp, provider pair bookkeeping and this evidence file. No built-in `worker` or `tester` was used.

Environment notes (transparent):
- Runtime: worktree `.venv` (CPython 3.11.17); ruff/mypy/pytest/make audit run from the worktree; `UV_CACHE_DIR=.venv/.cache/uv` on `make audit`.
- Provider probe before the pair: `curl -sS -m 8 -o /dev/null -w '%{http_code}\n' https://api.deepseek.com/v1/models` -> `401` (reachable).
- V3 base pre-run was produced by the **architect** at `08ad95a` in `/private/tmp/d52-base` (`B_d52_base`, 80/80 ticks, seed 42, `--s2`, `--capture-rejections`, `dirty=false`, `reset_verified=true`, resolved `DeepSeek-V4.1-Flash`, database `neo4j`). The lead copied only its `summary.json` into `benchmarks/results/external/ab-armB-d52-base/summary.json` and copied the architect's base manifest into `ab-d52-manifests/base.json`; the base trace is not committed (gitignored policy).
- Treatment arm ran at clean implementation commit `67175fa` on the local `7687` container, database `neo4j`, after the base run finished (no concurrent provider arms), with:
  `UV_CACHE_DIR=$PWD/.venv/.cache/uv env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python benchmarks/harness/ab_external.py --arm B_d52 --ticks 80 --seed 42 --s2 --capture-rejections --out benchmarks/results/external/ab-armB-d52 --database neo4j`
  (the harness records the canonical command string `uv run python benchmarks/harness/ab_external.py ...` in `summary.json`).
- Integration/concurrency tests used the repo's `seeded` fixture with the environment-only `/private/tmp/d70-shim/testcontainers/neo4j.py` shim pointing at the allowed loopback test container `bolt://127.0.0.1:7688` (random testcontainers ports are blocked by the role sandbox); no test/repo file was changed for it. After the mock benchmark wrote to `7688`, the container was cleared once (`MATCH (n) DETACH DELETE n`, remaining 0); all 164 integration and 6 concurrency tests passed on the final tree. (One intermediate integration run saw the un-cleared mock-benchmark leftover `ambient:42`; clearing `7688` and re-running gave 164 passed + 6 passed.)
- Worktree `make audit` reports the documented TD-010 DOCX checkout-mtime `WARN`; the same content on `main` reports `0 fail, 0 warn, 8 info` (DOCX WARN is the checkout artefact).

---

## A1 — `DOSTĘPNE` affordance block from the authorised snapshot

**Claim.** `ContextBuilder` renders one new `DOSTĘPNE` section from the same visibility-filtered snapshot (`nodes`/`edges` already filtered by `_admission_map`), never from the fixture list. It is deterministic, one line per offerable slice, and renders nothing (no header/legend) when empty: items `PRZEDMIOT i:<key>|<name>|TAKE` only when unowned and placed at the actor's location, `DROP,USE` when owned (only when the actor has a location) plus `,GIVE` when a co-located agent exists; co-located agents (excluding self) `AGENT a:<key>|<name>|SPEAK_TO,PAY_GOLD` with `PAY_GOLD` only when actor `gold >= 1`; assigned tasks `ZADANIE <key>|BEGIN_TASK` for open tasks and `ZADANIE <key>|COMPLETE_TASK` for in-progress tasks only when the snapshot condition is satisfied (or the task has no condition; unknown/unmet/blocked hide it). Exits remain only in `MIEJSCE`; no per-slice `MOVE_TO` line is added; the legend says `MOVE_TO` uses the listed exits and explains `INTENT`. `IMPROVISE` is not a per-slice affordance.

**Where.** `src/socius_engine/orchestrator/context_builder.py:34-46` (`SECTION_ORDER`, `AFFORDANCE_LEGEND`), `:191-195` (computed in `build` from authorised `nodes`/`edges`), `:323-327` (budgeted assembly + legend only when non-empty), `:530-603` (`_affordance_lines`). Tests: `tests/unit/test_d52_affordances_intent.py::test_affordance_items_take_owned_verbs_and_give_co_location`, `::test_affordance_agents_exclude_self_far_and_gate_pay_gold_on_gold`, `::test_affordance_tasks_gate_complete_task_on_snapshot_condition`, `::test_affordance_empty_renders_nothing_and_snapshot_is_deterministic`, `::test_context_snapshot_affordances_and_legend`; integration `tests/integration/test_d52_affordances_intent.py::test_affordances_render_from_the_committed_graph_snapshot`.

**Command + output.**
```
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d52_affordances_intent.py -q -o addopts="" -p no:cacheprovider
43 passed in 0.09s
```
The integration test reads the committed demo graph: Kael's `DOSTĘPNE` has `AGENT a:barris|Barris|SPEAK_TO,PAY_GOLD` and `ZADANIE t_seed_debt|BEGIN_TASK` and no `PRZEDMIOT` for Barris-owned hidden items; Marta's is exactly `PRZEDMIOT i:i_list|list gończy|DROP,USE`, `PRZEDMIOT i:i_ziola|zioła|DROP,USE`, `ZADANIE t_seed_herbs|BEGIN_TASK`.

---

## A2 — `INTENT` action schema + hint

**Claim.** `INTENT` is a new member of the `AgentAction` union: `{"type":"INTENT","intent":{"verb":<1..40 non-blank>,"object":<optional ref>,"target":<optional ref>,"quantity":<optional int 1..1000>},"rationale":<...>}`. `Intent` and `IntentAction` are frozen `extra="forbid"`; `quantity` rejects bool/non-int/out-of-range; blank refs/verb reject. `INTENT` is in `KNOWN_ACTION_TYPES`, `_ACTION_FIELDS`, shape inference, envelope coercion and `action_field_names`. The prompt and json_object structured hint explain `DOSTĘPNE` and `INTENT` (typed actions primary, table verbs natural, one action per turn) without adding a second `"rationale":` occurrence or advertising unsupported verbs.

**Where.** `src/socius_engine/domain/actions.py:128-176`; `src/socius_engine/orchestrator/turn.py:90-99` (`_ACTION_FIELDS`), `:140` alias, `:160-161` inference, `:206-225` `SYSTEM_PROMPT`, `:846-859` hint; `src/socius_engine/orchestrator/validators.py:148-160` `KNOWN_ACTION_TYPES`.

**Tests.** `tests/unit/test_d52_affordances_intent.py::test_intent_schema_bounds_and_action_registration`, `::test_prompt_and_hint_explain_affordances_and_intent`, `::test_grammar_validator_accepts_intent_shape_and_unknown_refs_are_not_guessed`; existing `test_d21_prompt_contract.py`, `test_d48_world_effects.py`, `test_d51_improv_conditions.py`, `test_d49_movement.py` still pass.

**Command + output.** Covered by the unit command in A1 (`43 passed`) and final unit/contract/e2e `1157 passed`.

---

## A3 — Per-world synonym table in the fixture + load validation

**Claim.** `WorldFixture.intent_synonyms: list[IntentRule]` is `extra="forbid"` at both levels and validated at load: unique normalized verb, known target action type, known bind/fixed fields and slot tokens (`$object/$target/$quantity`), bind/fixed disjoint, and the target action model can be constructed with placeholder bound slots + fixed values (so missing required fields or wrong fixed types fail load; no dangling binding). `world/demo_v1.json` adds a 16-rule table covering Polish and English demo verbs: `zapłać`/`pay` → `PAY_GOLD` from `$target`/`$quantity`; `daj`/`give` → `INTERACT_WITH GIVE` from `$object` with required `$target`; `weź`/`take`, `upuść`/`drop`, `użyj`/`use` → `INTERACT_WITH` with the matching verb; `idź`/`go` → `MOVE_TO` from `$target`; `zakończ`/`complete` → `COMPLETE_TASK SUCCESS`; `zacznij`/`begin` → `BEGIN_TASK STARTED`.

**Where.** `src/socius_engine/domain/intent.py:79-135` (`IntentRule` + `_validate_binding`), `:138-141` (`IntentUnsupported`); `src/socius_engine/domain/ontology.py:382-394` (`intent_synonyms`, duplicate-verb validation); `world/demo_v1.json:54-71`.

**Tests.** `tests/unit/test_d52_affordances_intent.py::test_demo_fixture_intent_synonyms_cover_the_demo_verbs`, `::test_fixture_intent_synonym_validation_rejects_malformed_rules` (8 parametrized malformed mutations), `::test_intent_rule_normalizes_verb_and_is_extra_forbid`.

**Command + output.** Covered by the unit command in A1 (`43 passed`); the fixture validation smoke printed 16 rules.

---

## A4 — Deterministic resolver + repairable `E_INTENT_UNSUPPORTED` + normal validation path

**Claim.** A pure deterministic resolver in `domain/` matches the exact lowercased/trimmed verb (no stemming/fuzzy/diacritic folding beyond exact table match), binds slots, validates every reference against visible snapshot keys (accepting rendered handles and raw visible keys; prefix label must match when prefixed), rejects unmapped verbs, missing slots, unknown references, and slots a rule cannot bind. `SemanticValidator`/`TurnRunner` resolves `INTENT` before the existing semantic/gatekeeper/writer path (no write on refusal), so resolved actions get the unchanged `E_IN_TRANSIT`, `E_NOT_CO_LOCATED`, `E_GOLD_INSUFFICIENT`, `E_LOCATION_UNREACHABLE`, `E_ALREADY_THERE`, task FSM and `E_TASK_REQUIREMENT_UNMET` refusals. Unresolved intents return repairable `E_INTENT_UNSUPPORTED` at `/action/intent` (no write); an unresolved `IntentAction` reaching the gatekeeper is refused typed as defence-in-depth. Raw intent fields are covered by the leak scan (`/action/intent/<field>`, non-retryable) and in-transit check. One action per turn: only the resolved typed action commits.

**Where.** `src/socius_engine/domain/intent.py:184-257` (`resolve_intent`); `src/socius_engine/domain/errors.py:101`; `src/socius_engine/orchestrator/validators.py:319-441` (`resolve_intent_decision` — in-transit, leak scan, `E_INTENT_UNSUPPORTED`, task_ref derivation), `:545-575` (`SemanticValidator` intent resolution); `src/socius_engine/orchestrator/turn.py:1253-1290`; `src/socius_engine/orchestrator/gatekeeper.py:152`, `:343-346`.

**Tests.** `tests/unit/test_d52_affordances_intent.py::test_resolver_maps_every_demo_rule_deterministically`, `::test_resolver_rejects_unmapped_missing_unknown_and_unbound_fields` (15 parametrized refusals), `::test_resolver_accepts_raw_visible_key_without_prefix`, `::test_semantic_validator_intent_refusals_and_normal_path`, `::test_unresolved_intent_never_maps_to_a_write`, `::test_turn_runner_repairs_unsupported_intent_and_records_diagnostics`; integration `tests/integration/test_d52_affordances_intent.py::test_intent_pay_gold_commits_typed_effect_witness_event_and_replay`, `::test_intent_begin_drop_and_complete_task_with_condition`, `::test_unmapped_intent_degrades_without_write`, `::test_engine_tick_commits_a_typed_intent_action`.

**Command + output.** Unit `43 passed`; integration file `5 passed in 0.50s`; in the integration commit test Kael pays 3 gold (14→11, Barris 3→6) via `INTENT`, witness Event `e_d52:it:1:kael:pay:barris:3` has roles `{kael: actor, barris: target, marta: witness}` at `karczma`; Marta begins, drops `i_ziola` and condition-gated completes `t_seed_herbs` via intents; unmapped intent leaves graph version, counts and gold unchanged.

---

## A5 — Turn records raw intent + resolved action; replay never re-infers; digest neutral

**Claim.** On an intent turn `AgentTurnReport.raw_intent` records the raw structured intent and `resolved_action` records `{"type", "rule_id", "params"}` (bound action parameters); both are digest-excluded in `TickReport.deterministic_digest()` (same diagnostic class as `attempted_action_type`), so changing either leaves the digest byte-identical. The committed write/command is the resolved typed action. A recorded-decision replay seam (`TurnRunner.run_recorded` / `run_prepared(recorded_decision=...)`, plus `TickEngine.run_tick(recorded_decisions=...)`) commits the recorded decision through the gatekeeper without inference, validation or resolver calls; unit and integration tests monkeypatch the resolver to raise on replay and still commit / no-op replay. No digest-contract change.

**Where.** `src/socius_engine/domain/decision.py:143-146`, `:383-384`; `src/socius_engine/orchestrator/turn.py:873-954` (`run_recorded`/`_commit_recorded`), `:1034-1035`, `:1063-1064`, `:1258-1281` (diagnostics), `:1113-1114`/`:1150-1151`/`:1374-1375`/`:1442-1443`/`:1516-1517`; `src/socius_engine/orchestrator/tick_engine.py:236`, `:322-370`, `:659-674`.

**Tests.** `tests/unit/test_d52_affordances_intent.py::test_turn_runner_repairs_unsupported_intent_and_records_diagnostics`, `::test_intent_diagnostics_are_digest_excluded`, `::test_replay_commits_recorded_decision_without_calling_resolver`, `::test_tick_engine_recorded_decisions_replay_without_inference`; integration `::test_intent_pay_gold_commits_typed_effect_witness_event_and_replay` (replay with resolver monkeypatched to raise: gold stays 11/6 and Event count stays 1).

**Command + output.** Unit `43 passed`; integration file `5 passed in 0.50s`; `git diff main...HEAD -- src/socius_engine/domain/decision.py` adds only the two digest-excluded report fields and their nested exclude names (asserted by `test_intent_diagnostics_are_digest_excluded`).

---

## A6 — Prompt/hint truthfulness + manifest moved

**Claim.** `AFFORDANCE_LEGEND` explains `DOSTĘPNE` lines and says `MOVE_TO` uses `MIEJSCE` exits; `SYSTEM_PROMPT` and the json_object hint explain `DOSTĘPNE`, `INTENT` (use a natural verb from the world synonym table; typed actions stay primary; one action per turn). The prompt-affecting V1 manifest moved on `system_prompt_sha256`, `structured_hint_sha256.json_object`, `action_schema_sha256`, `fixture_sha256` and six `mock_context_sha256` entries (`repeat_turn_0`, `repeat_turn_1`, `repeat_turn_1_repair`, `s2_turn_0`, `turn_0`, `turn_0_repair`); S2 prompt/contract hint/proposal schema and repair hashes did not move.

**Where / artefacts.** `src/socius_engine/orchestrator/context_builder.py:44-46`; `src/socius_engine/orchestrator/turn.py:206-225`, `:846-859`; `benchmarks/results/external/ab-d52-manifests/base.json` (`sha256 2b9aa8aa…2dfff`), `new.json` (`sha256 4cac7b21…2222`), `eligibility.json` (`sha256 b8f575c6…88c9`). Eligibility: `verdict: "pair_required"`, `pair_required: true`, `reasons: ["manifest_hash_changed","measurement_gate","no_prior_activation"]`, `activation_count: 0` (negative result: no prior recorded activation), `changed_fields: []`, `digest_changed: false`, `dispatch_changed: false`, `manifest_pair.base_manifest_sha256 = 22af387e…1604`, `new_manifest_sha256 = 71c0f40a…c39a`, `hashes_equal: false`.

**Commands + output.**
```
$ .venv/bin/python tools/prompt_manifest.py manifest --s2 --out benchmarks/results/external/ab-d52-manifests/new.json
$ .venv/bin/python tools/prompt_manifest.py eligibility --base .../base.json --new .../new.json --activation-count 0 --measurement-gate --out .../eligibility.json
# output: "verdict": "pair_required", "pair_required": true, reasons as above
```

---

## A7 — `intent_*` metrics

**Claim.** `metrics_from_reports` and `evaluation_from_reports` add `intent_commits` (un-degraded non-ROUTINE turns with a mapped `resolved_action`), `intent_unsupported` split `{repairable, recovered, degraded}` over `E_INTENT_UNSUPPORTED`, and deterministic sorted histograms `intent_resolved_by_action` (`type`) and `intent_resolved_by_rule` (`rule_id`); top-level metrics mirror the evaluation keys exactly. D50 evaluation keys and D51 `improv_*`/`condition_refusal` keep their meaning. `ab_external` adds `intent_commits` to the matrix scalar/pooled keys.

**Where.** `benchmarks/harness/metrics.py:412-476` (helpers), `:1806-1809` + `:1849-1852` (evaluation), `:2254-2257` (top-level mirror); `benchmarks/harness/ab_external.py:976`, `:1005`.

**Tests.** `tests/unit/test_d52_affordances_intent.py::test_metrics_count_intent_commits_unsupported_and_histograms` (expects `intent_commits 3`, `intent_unsupported {repairable:2, recovered:1, degraded:1}`, action histogram `{MOVE_TO:1, PAY_GOLD:2}`, rule histogram `{idź:1, pay:1, zapłać:1}`; old reports yield zeros/empty maps). Integration `test_intent_pay_gold_commits_typed_effect_witness_event_and_replay` asserts the integration report feeds `intent_commits 1`, `{PAY_GOLD:1}`, `{zapłać:1}`.

**Command + output.** Unit `43 passed`; integration file `5 passed in 0.50s`.

---

## A8 — Manifest pair + eligibility + V3 base pre-run + recorded provider pair + honest reading

**V3 base pre-run (architect, recorded).** `benchmarks/results/external/ab-armB-d52-base/summary.json` (`sha256 877ffe47…ab895`), `arm=B_d52_base`, `commit=08ad95ae2f8449db6e615fcea906a5f04dbcee84`, `dirty=false`, `reset_verified=true`, `ticks_completed=80`, `ticks_requested=80`, `incomplete=false`, `seed=42`, `s2.enabled=true`, resolved model `deepseek-flash` -> `DeepSeek-V4.1-Flash`, database `neo4j`. Recorded command: `uv run python benchmarks/harness/ab_external.py --arm B_d52_base --ticks 80 --seed 42 --s2 --capture-rejections --out benchmarks/results/external/ab-armB-d52-base`.

**Treatment arm (implementation commit).** `benchmarks/results/external/ab-armB-d52/summary.json` (`sha256 a73f3959…0de6b`), `arm=B_d52`, `commit=67175fa5adc6d9944bdd85d8a903263035ac7600`, `dirty=false`, `reset_verified=true`, `ticks_completed=80`, `ticks_requested=80`, `incomplete=false`, `seed=42`, `s2.enabled=true`, resolved model `DeepSeek-V4.1-Flash`, database `neo4j`.

| Metric | Base `B_d52_base` (`08ad95a`) | Treatment `B_d52` (`67175fa`) |
|---|---|---|
| turns | 113 | 105 |
| degraded / rate | 30 / 0.2655 | 32 / 0.3048 |
| degraded_reasons | `E_SCHEMA_TYPE 29`, `E_REPEATED_DIALOGUE 1` | `E_SCHEMA_TYPE 32` |
| errors histogram | `E_SCHEMA_TYPE 100`, `E_TRUNCATED 18`, `E_REPEATED_DIALOGUE 2`, `E_STALE_SNAPSHOT 1`, `E_TASK_ILLEGAL_TRANSITION 1` | `E_SCHEMA_TYPE 107`, `E_TRUNCATED 12`, `E_REPEATED_DIALOGUE 2` |
| transport failures / causes | 0 / 0 | 0 / 0 |
| non-WAIT turns / rate | 73 / 0.6460 | 71 / 0.6762 |
| verified_task_closures / claims / precision | 1 / 6 / 0.1667 | 1 / 9 / 0.1111 |
| move_commits / arrival_errors / in-transit at horizon | 4 / 0 / 0 | 8 / 0 / 0 |
| speak_commits / stimulus_followups | 52 / 52 | 43 / 40 |
| social threads / longest / both speakers | 9 / 16 / 3 | 9 / 18 / 2 |
| `effect_changes` (D48/D50) | 0 | 0 |
| D51 `improv_commits` / `improv_degraded` / `cypher_leak_on_what` | 0 / 0 / 0 | 0 / 0 / 0 |
| D51 `condition_refusal` | `{repairable:0, recovered:0, degraded:0, commit_guard_degraded:0}` | `{repairable:0, recovered:0, degraded:0, commit_guard_degraded:0}` |
| D52 `intent_commits` | not emitted by base commit (no `INTENT` action/attempt in base trace) | 0 |
| D52 `intent_unsupported` | not emitted by base commit (0 intent refusals) | `{repairable:0, recovered:0, degraded:0}` |
| D52 `intent_resolved_by_action` / `by_rule` | not emitted by base commit | `{}` / `{}` |
| usage calls / attempts / prompt+completion+total tokens | 218 / 243 / 993,276 + 217,710 = 1,210,986 | 204 / 228 / 1,042,075 + 181,742 = 1,223,817 |
| conflict_retry (D70 R-a) | 1 | 0 |
| S2 committed / rejected | 0 / 8 (`E_EVIDENCE_UNRESOLVED 3`, `E_REF_UNKNOWN_AGENT 4`, `E_JSON_PARSE 1`) | 0 / 8 (`E_EVIDENCE_UNRESOLVED 5`, `E_REF_UNKNOWN_AGENT 3`) |

**Honest reading (single seed, single provider).**
- **Negative activation for D52 (explicit).** In the 80-tick seed-42 treatment sample the model emitted **zero** `INTENT` actions (`intent_commits = 0`, `intent_unsupported` all zeros; action histogram `BEGIN_TASK 9, COMPLETE_TASK 9, INTERACT_WITH 2, MOVE_TO 8, SPEAK_TO 43, WAIT 34`; trace `attempted_action_type` contains no `INTENT`; no rejected attempt mentions `/action/intent`). The prompt/hint/affordance door is open, but this sample does not show the model walking through it; no activation claim is made.
- Base commit predates the D52 metrics, so base A7 values are **not emitted**; its trace shows no intent action/attempt and no intent refusal (`0`). D50/D51 blocks kept their meaning; `improv_commits=0` in both arms (D51 negative activation continues), `condition_refusal` all zeros in both.
- Treatment's degraded count rose (30→32; `E_SCHEMA_TYPE` is the only degraded class), turns fell 113→105, moves rose 4→8, closures stayed 1 while claims rose 6→9. Single-seed observability only: no distribution or improvement claim is made; the deterministic unit/integration suite is the D52 mechanism proof.
- The V1 manifest pair required a pair (`pair_required`, reasons `manifest_hash_changed, measurement_gate, no_prior_activation`); `activation_count=0` is stated explicitly as a negative result.

---

## A9 — No regression + mock re-stamp

**Claim.** On the final source (implementation commit `67175fa`, `main` merged -> already up to date): `ruff check .` clean, `ruff format --check .` `230 files already formatted`, strict mypy `Success: no issues found in 53 source files`, unit/contract/e2e `1157 passed`, integration `164 passed`, concurrency `6 passed`, `make audit` `0 fail, 1 warn, 6 info` before this evidence commit (warn is the documented TD-010 DOCX checkout-mtime artefact; after this docs/artefacts commit the bench rows become `INFO bench stamped 67175fa…; only docs/artefacts changed since` -> expected `0 fail, 1 warn, 8 info`). Mock scripted summaries were regenerated at clean implementation commit `67175fa` (`dirty=False`).

**Commands + output.**
```
$ .venv/bin/ruff check .
All checks passed!
$ .venv/bin/ruff format --check .
230 files already formatted
$ MYPY_CACHE_DIR=/tmp/d52-final-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference
Success: no issues found in 53 source files
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1157 passed in 4.16s
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration -q -o addopts="" -p no:cacheprovider
164 passed in 14.79s
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/concurrency -q -o addopts="" -p no:cacheprovider
6 passed in 5.56s
$ UV_CACHE_DIR=$PWD/.venv/.cache/uv make audit
audit: 0 fail, 1 warn, 6 info
WARN thesis             DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
```

**Mock re-stamp at implementation commit `67175fa` (clean tree, container `7688` via `PYTHONPATH=/private/tmp/d70-shim`):**
```
$ PYTHONPATH=/private/tmp/d70-shim .venv/bin/socius bench --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 --out benchmarks/results
bench complete 30 runs → benchmarks/results/summary.csv
$ PYTHONPATH=/private/tmp/d70-shim .venv/bin/socius bench --scenarios demo --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 --ablations activation,batching,grammar --out benchmarks/results/ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv
```
All 30/30 and 40/40 rows are `commit=67175fa5adc6d9944bdd85d8a903263035ac7600`, `dirty=False`. Non-stamp diff vs `main`: only `wall_s`, `context_tokens_mean`, `context_tokens_max` (the new `DOSTĘPNE` block/legend is in the prompt), e.g. main graphrag seed1 50 `1048.7 -> 1148.9`; active turns, activation ratios, calls/tick, degraded totals (0 main matrix, 10 pre-existing activation ablation rows), `consistency_ok` and all other columns are unchanged.

---

## A10 — Scope boundary

**Claim.** Only the active gate's declared `ImplementerWrite` areas plus necessary companion test edits changed: `src/socius_engine/domain` (`actions.py`, `decision.py`, `errors.py`, `ontology.py`, `__init__.py`, new `intent.py`), `src/socius_engine/orchestrator` (`context_builder.py`, `gatekeeper.py`, new `intent_rules.py`, `tick_engine.py`, `turn.py`, `validators.py`), `world/demo_v1.json`, `benchmarks/harness/{metrics,ab_external}.py`, `benchmarks/results/**` (mock re-stamp, manifest pair/eligibility, copied base summary, treatment summary), `tests/unit/test_d52_affordances_intent.py`, `tests/integration/test_d52_affordances_intent.py`, and one allowlist line in `tests/unit/test_context_builder.py` for the new `PRZEDMIOT` affordance prefix. No `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `README.md`, `docs/thesis/**`, DOCX, `tools/**`, `automation/**`, `simulation/**` or `cli/**` edit; no D53+ work; no new typed effect or EventKind; no D48/D49/D51 semantic change; no digest-contract change (the two new report fields are digest-excluded and `deterministic_digest()` itself is untouched).

**Where.** `git diff --name-status main...HEAD` (before this evidence commit) lists only those paths; `git diff main...HEAD -- docs/engineering/TASKS.md docs/engineering/BACKLOG.md README.md docs/thesis '*.docx' tools automation src/socius_engine/cli src/socius_engine/simulation` is empty.

---

## Open questions / residual limitations

- **Zero provider activation for `INTENT`** in the recorded seed-42 single-seed sample: the mechanism is proven deterministically by unit/integration tests; a future measurement gate can use `intent_commits` / `intent_resolved_by_action` / `intent_resolved_by_rule` to detect actual activation.
- The demo synonym table maps `daj`/`give` to the existing `INTERACT_WITH GIVE` action (which retains D23's deterministic recipient resolution) while requiring a visible `$target` ref; no D23/D48 action shape was changed.
- The demo fixture table is the default fallback for existing call sites that do not pass explicit `intent_synonyms`; `TurnRunner(intent_synonyms=...)` and `SemanticValidator(intent_rules=...)` accept a per-world table explicitly (used by tests and the benchmark runner path via the demo fixture).

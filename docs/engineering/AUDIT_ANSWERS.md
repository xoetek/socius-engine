# AUDIT_ANSWERS

Gate: D99
Round: D99-R1
Status: READY_FOR_AUDIT

Implementer handoff for **D99** (romance: attraction, courtship, partnership — Living world roadmap #4),
worktree `.worktrees/d99-romance`, branch `feature/d99-romance`, contract root `main` (`Gate: D99`,
`Worktree: .worktrees/d99-romance`, `Branch: feature/d99-romance`, `Lifecycle: implementing`,
`ImplementerWrite: benchmarks/results`). Contract baseline `main` `263de1c`; local `main` at handoff is
`9b77ace` (D99 promotion + worktree record); `git merge main` from the worktree returned `Already up to
date.`. Implementation commit is `a87f48f5cee52ff1dfc70c8372a6a282ce9fef66`; the follow-up commit on this
branch carries the manifest pair, recorded pair artefacts, mock re-stamp and this evidence file. Nothing
was merged or pushed to `main`.

**Subagents used.** Dispatched with `agentScope="both"`, `confirmProjectAgents=false` (trusted repo); no
built-in `worker` or `tester` was used.
- `impl-graph` — domain actions/writes/enums/errors/trust/invariants, `T29_partner.cypher`,
  `T30_propose_partnership.cypher`, `T31_decline_partnership.cypher`, `C19_partner.cypher`,
  `graph/writer.py` kind wiring/params/status mapping, `graph/serializer.py` `PARTNER` rank,
  `orchestrator/consistency.py` `C19`.
- `impl-orchestrator` — `domain/prompts_pl.py` prompt/hint/KRAW/HOP1/affordance legend/summaries,
  `domain/__init__.py` exports, `orchestrator/turn_envelope.py`, `orchestrator/validators.py`
  `courtship_refusal` + validator block, `orchestrator/gatekeeper.py`, `orchestrator/context_builder.py`
  affordance/pending markers, `orchestrator/turn.py` target repair, `orchestrator/executor.py` OBSERVE
  mapping, `docs/engineering/API.md`.
- The lead reviewed both diffs, wrote `tests/unit/test_d99_romance.py`,
  `tests/integration/test_d99_romance.py` and the D99/D98 writer-coverage tests in
  `tests/unit/test_d83_writer_depth.py`, updated every moved pin, ran the gates, ran the recorded pair,
  re-stamped the mock baselines and wrote this evidence.

**Scope notes / disclosed deviations.**
- D99-D1's file list did not name `orchestrator/executor.py` or `domain/__init__.py`; both were required
  wiring (`executor` must map the three committed actions to the closed `OBSERVE` command channel, else a
  committed courtship turn would raise after commit; `domain/__init__.py` exports the new action models
  and constants). No new `ActionType`, dependency, setting, migration, fixture or `T28_death` change.
- The `DOSTĘPNE` base affordance strings stay byte-identical for contexts without a courtship state; the
  D99-D9 listed pins in `test_d52_affordances_intent.py`, `test_d73_identity_naming.py`,
  `test_d93_speech_truth.py`, `test_d48_world_effects.py` (`PAY_GOLD` hint line) and
  `test_prompt_manifest.py` key lists were checked and **did not move** (all pass unchanged). The pins
  that did move are disclosed in A4.
- No new `TickReport` field and no digest-semantics change (D99-D7). The one pinned digest move is the
  D64 golden trace tick 10, which is active and therefore carries the changed `prompt_hash`; disclosed in
  A6/A7.

**Feature firing in the recorded sample (honest zero).** In the post arm `B_D99` (80 ticks, seed 42,
`deepseek-flash`) the model emitted **0** `PROPOSE_PARTNERSHIP`, **0** `ACCEPT_PARTNERSHIP`, **0**
`DECLINE_PARTNERSHIP`; base arm had **0** as well → **proposals 0, accepts 0, declines 0, partnerships
formed 0** (recorded negatives). The deterministic mechanism is proved by the unit/integration tests
below, including a full propose → accept -> symmetric `PARTNER` graph path on real Neo4j.

**Files changed** (implementation commit `a87f48f`, plus this commit's artefacts/evidence):
- `src/socius_engine/domain/{__init__,actions,enums,errors,invariants,prompts_pl,trust,writes}.py`
- new `src/socius_engine/graph/cypher/write/{T29_partner,T30_propose_partnership,T31_decline_partnership}.cypher`,
  new `src/socius_engine/graph/cypher/checks/C19_partner.cypher`,
  `src/socius_engine/graph/{serializer,writer}.py`
- `src/socius_engine/orchestrator/{consistency,context_builder,executor,gatekeeper,turn,turn_envelope,validators}.py`
- `docs/engineering/API.md`
- new `tests/unit/test_d99_romance.py` (29 tests), new `tests/integration/test_d99_romance.py` (6 tests),
  `tests/unit/test_d83_writer_depth.py` (+205 lines of D99/D98 writer coverage), updated pins
  `tests/unit/test_{d21_prompt_contract,d37_graph_units,d63_contract_split,d64_properties_orchestrator,d74_question_followthrough,queries,x2_closeout}.py`,
  `tests/integration/test_consistency_check.py`, `tests/fixtures/d64/golden_trace_demo.json`
- `benchmarks/results/external/ab-armB-d99-base/{base-manifest.json,summary.json,trace.jsonl}`,
  `benchmarks/results/external/d99-pair/{base,post}/{summary.json,trace.jsonl}`,
  `benchmarks/results/external/ab-d99-manifests/{base,new,eligibility}.json`,
  `benchmarks/results/{summary,ablations/summary}.{csv,json}` (mock re-stamp at `a87f48f`)
- `docs/engineering/AUDIT_ANSWERS.md` (this handoff)

No `examples/**`, `world/**`, `scenarios/**`, `migrations/**`, `automation/**`, `.pi/**`, `tools/**`,
`Makefile`, `README.md`, `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, thesis/DOCX or
dependency change. `world/demo_v1.json` sha256 `44ee070555df157fbd248a6d1460eef23a4d237525c7eba51e03b219f39e50d9`
and `scenarios/scale-20.json` untouched; `T28_death.cypher` untouched.

---

## A1 — action surface (D99-T1)

**Claim.** Three action models + union, three `WriteActionKind` members, three `EventKind` members, two
typed `ErrorCode`s + hints, and the closed envelope/validator/writer/serializer registries are present.

- `ProposePartnership`, `AcceptPartnership`, `DeclinePartnership` (only `rationale`/`type`/`target_agent_id`):
  `src/socius_engine/domain/actions.py:76-95`; `AgentAction` union `:201-213`; exports
  `src/socius_engine/domain/__init__.py` (actions/trust/errors).
- `WriteActionKind` `"propose_partnership"`, `"accept_partnership"`, `"decline_partnership"`:
  `src/socius_engine/domain/writes.py:52-55`.
- `EventKind.COURTSHIP = "courtship"`, `PARTNERSHIP = "partnership"`,
  `COURTSHIP_DECLINED = "courtship_declined"`: `src/socius_engine/domain/enums.py:127-129`.
- `ErrorCode.E_COURTSHIP_INELIGIBLE` / `E_NO_PROPOSAL`: `src/socius_engine/domain/errors.py:81-82`;
  hint constants `:122-130`; `REPAIR_HINTS` `:135-136`.
- `KNOWN_ACTION_TYPES`: `src/socius_engine/orchestrator/validators.py:169-180`; repair action list
  `:772-774`; self-target fields/reference fields `:937-950` (Agent-only targets).
- `turn_envelope` `_ACTION_FIELDS` `:54-56`, `_TARGET_FIELD_BY_TYPE` `:74-76`, `_ALIASES` `:102-107`,
  shape coercion `:512-514`; `action_field_names` test below.
- Writer maps: `TEMPLATE_BY_KIND` `src/socius_engine/graph/writer.py:73-75`, `_VERSION_GUARDED`
  `:104-106`, `_LEASE_GUARDED` `:125-127`, `_GUARD_BY_KIND` `:147-149`.
- `PARTNER` in `TYPE_RANK`: `src/socius_engine/graph/serializer.py:30`; in `HOP1_TYPES`:
  `src/socius_engine/domain/prompts_pl.py:288`.

**Tests / command / output.**
`tests/unit/test_d99_romance.py::test_action_models_union_and_closed_sets`,
`::test_event_kind_and_error_code_additions`, `::test_writer_wiring_and_template_static_clauses`,
`::test_prompt_hint_and_slice_surface`,
`tests/unit/test_d64_properties_orchestrator.py` (property envelope tests now include the 3 types).

```
.venv/bin/python -m pytest tests/unit/test_d99_romance.py -q -o addopts="" -p no:cacheprovider
29 passed in 0.12s
```

**Baseline-fails.** On `main` (`9b77ace`/`263de1c`) the new test modules fail at collection:
`ImportError: cannot import name 'COURTSHIP_WINDOW_TICKS' from 'socius_engine.domain.trust'` (run against a
`git archive main` snapshot; both unit and integration modules error during collection). The new
templates `T29/T30/T31` and `C19_partner.cypher` do not exist on `main`.

---

## A2 — write path (D99-T2)

**Claim.** `T29_partner.cypher` accepts a pending proposal and writes both directed symmetric `PARTNER`
edges with `since_tick`/`valid_from_tick`/`version` plus a `partnership` Event in one transaction;
`T30_propose_partnership.cypher` writes only a `courtship` Event; `T31_decline_partnership.cypher` writes
only a `courtship_declined` Event. Decline is a normal committed outcome (never `E_*`). Accept/decline
without an open proposal or with a stale one refuse `E_NO_PROPOSAL`.

- Templates: `T29_partner.cypher:6-100` — both agents' CAS `:10`; co-location `:12-19`; living-partner
  check `:21-33`; Event-derived pending window + later-cancellation closure `:35-54`; status order
  `:56-66`; `partnership` Event `:69-78`; symmetric edges `MERGE (a)-[p1:PARTNER]->(b)` and
  `MERGE (b)-[p2:PARTNER]->(a)` with `since_tick = $tick` `:80-83`; actor/target/witness participants
  `:76-78,94-98`.
- `T30_propose_partnership.cypher:7-86` — actor CAS `:11`; co-location `:14-20`; living-partner check
  `:22-34`; threshold checks `:36-56`; `courtship` Event `:60-71`; **no** `PARTNER` write (only
  `-[:PARTNER]-` read for eligibility); witnesses `:73-85`.
- `T31_decline_partnership.cypher:7-78` — actor CAS `:11`; Event-derived pending window `:13-39`;
  dead/no-proposal status `:41-48`; `courtship_declined` Event `:50-62`; **no** `PARTNER` write.
- Writer wiring: `TEMPLATE_BY_KIND` `writer.py:73-75`; `_courtship_params` `:582-616` (target validation,
  summary default/explicit, threshold/window/adult constants); `_params` dispatch `:1196-1197`; accept
  recipient CAS `_bump_keys` `:1097-1100` and `to_expected_version` `:1214-1222`; template status →
  typed `Conflict` `:472-508`; actor/target dead guard `:326-336`.
- Gatekeeper mapping: `gatekeeper.py:512-544` (propose/accept/decline -> one kind with name-free Polish
  summary; decline maps to `decline_partnership` and raises nothing when pending exists).

**Tests / command / output (real Neo4j `:7688`).**
`tests/integration/test_d99_romance.py::test_propose_accept_writes_symmetric_partner_edges_event_and_slice`
— propose (tick 1) writes `courtship` Event `actor_key=kael,target_key=barris` at `karczma`, no `PARTNER`
edge; accept (tick 2) writes both `PARTNER` edges (`kael->barris`, `barris->kael`, `since_tick=2`,
`valid_from_tick=2`, `version=1`), `partnership` Event, actor/target roles, `C19_partner` empty and
`PARTNER` visible as `KRAW ...|PARTNER|a:barris` + `|partner` affordance marker.
`::test_propose_decline_writes_only_decline_event_and_never_degrades` — decline report `degraded=False`,
`fallback_reason=None`, `action_type=DECLINE_PARTNERSHIP`, zero `PARTNER` edges, zero `partnership`
Events, one `courtship_declined` Event; `C19` green.
`::test_accept_without_or_with_stale_proposal_refuses_e_no_proposal` — accept with no proposal degrades
`E_NO_PROPOSAL` on all 3 attempts with no writes; a proposal at tick 1 accepted at tick
`1+COURTSHIP_WINDOW_TICKS+1=22` direct-Writer commit raises `Conflict` code `E_NO_PROPOSAL`, guard
`courtship:ineligible`, no edges.

```
env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY SOCIUS_TEST_NEO4J_URI=bolt://localhost:7688 \
  .venv/bin/python -m pytest tests/integration/test_d99_romance.py -q -o addopts="" -p no:cacheprovider
6 passed in 1.03s
```

Unit writer-param binding (`test_writer_params_bind_every_template_variable` over T29/T30/T31,
`test_writer_courtship_params_validate_and_reject`) confirms every `$var` in all three templates is bound
and invalid/missing/self/overlong params are typed refusals.

---

## A3 — eligibility gates and death scope (D99-T3)

**Claim.** Each D99-D3 precondition is enforced at validator + gatekeeper + Cypher template with typed
repairable refusals and condition-naming hints; the pending-proposal window is derived from committed
Events (no stored pending node); a dead partner's `PARTNER` edge persists as memory and does not block a
new living partnership (D99-D5).

**Three layers (file:line).**
- Shared gate: `orchestrator/validators.py:413-484` `courtship_refusal` — alive `:427-439`, decline
  needs only an open proposal `:438-446`, co-location `:447-451`, adult via
  `age_days`/`life_stage_for`/`ADULT_AGE_YEARS` `:452-456,373-383`, living-partner exclusivity `:385-407,457-458`,
  outgoing KNOWS thresholds `affinity>=0.6`/`trust>=0.1` `:455-479`, accept pending window `:480-486`.
  Validator block + condition-naming hint: `validators.py:1089-1107,486-523`; self-target/reference
  baseline `:668-701,937-950`.
- Gatekeeper re-check: `gatekeeper.py:525-538` raises `TurnRejected(code, policy=REJECT,
  guard="courtship:<reason>", node=target, expected="eligible", actual=<reason>)`.
- Cypher backstops: T30 `:41-56`, T29 `:56-66`, T31 `:41-48` (same priority: dead, co-located, child,
  already-partnered-among-living, thresholds / proposal window), plus writer dead-target guard
  `writer.py:326-336`.
- Pending derivation: pure `open_courtship_proposal` `domain/trust.py:130-168`; snapshot conversion
  `validators.py:323-352`; constants `trust.py:34-36` (`0.6`, `0.1`, `20`).

**Tests / command / output.**
- Unit: `test_d99_romance.py::test_open_courtship_proposal_window_and_cancellation` (fresh at exact
  window boundary, stale outside, future, wrong direction, decline/partnership closure, latest wins);
  `::test_validator_accepts_eligible_propose_accept_decline`;
  `::test_validator_courtship_refusals_and_hints` (parametrized: dead target `E_AGENT_DEAD`, not
  co-located `E_NOT_CO_LOCATED`, child `E_COURTSHIP_INELIGIBLE` + `child` hint, already partnered +
  `already_partnered` hint, low affinity/low trust/no edge hints, accept/decline no proposal and stale
  `E_NO_PROPOSAL`); `::test_validator_self_target_and_both_threshold_hint` (`E_SELF_TARGET`, both
  thresholds, actor child); `::test_gatekeeper_rechecks_every_gate_and_maps_actions` (same refusal set at
  gatekeeper + kind/summary mapping); `::test_validator_dead_partner_does_not_block_new_courtship` and
  `::test_gatekeeper_allows_propose_against_dead_partner`.
- Integration template backstops (`test_d99_romance.py:339-473`):
  `test_template_backstop_refuses_each_ineligible_case` exercises dead target (`E_AGENT_DEAD`,
  guard `agent_alive`), not co-located (`E_NOT_CO_LOCATED`), child (`courtship:child`), already partnered
  (`courtship:already_partnered`), low affinity (`courtship:affinity`), low trust (`courtship:trust`),
  accept/decline no proposal (`E_NO_PROPOSAL`), self-target (`E_SELF_TARGET`).
- D99-D5 integration (`test_d99_romance.py:476-561`):
  `test_dead_partner_edge_persists_and_does_not_block_new_partnership` partners kael-barris, marks barris
  dead in D98 style (status/died_tick, LOCATED_IN closed, `PARTNER` kept), then kael proposes to and marta
  accepts; 4 `PARTNER` edges remain (2 to dead barris, 2 living kael<->marta), `C19_partner` empty and
  full `ConsistencyChecker` on all 19 checks `ok`.

`tests/integration/test_d99_romance.py` 6 passed (output above); `tests/unit/test_d99_romance.py` 29
passed.

---

## A4 — prompt / affordance / slice (D99-T4)

**Claim.** Prompt, structured hint, KRAW `PARTNER` line, affordance verbs/markers and slice rendering are
updated; affordances are advisory and use the same gate as validator/gatekeeper.

- `SYSTEM_PROMPT` action list + Polish handshake clause (thresholds, 20-tick window, decline normal, one
  living partner, dead-partner memory, no breakup) + `PARTNER` KRAW explanation:
  `src/socius_engine/domain/prompts_pl.py:30-55`.
- `STRUCTURED_HINT_TEXT` three exact shape lines `:83-85` and handshake rules `:100-104`.
- `AFFORDANCE_LEGEND` courtship verbs + `|partner`/`|propozycja` markers `:203-208`;
  `EVENT_SUMMARY_TEMPLATES` name-free Polish summaries `:384-386`.
- `HOP1_TYPES` includes `PARTNER` `:288`; serializer `TYPE_RANK["PARTNER"]=1` `serializer.py:30`;
  outgoing/incoming `PARTNER` renders as `KRAW a:<src>|PARTNER|a:<tgt>` via the existing edge renderer.
- Affordance lines: `orchestrator/context_builder.py:1135-1171` — base verbs unchanged; appends
  `PROPOSE_PARTNERSHIP` iff `courtship_refusal(...PROPOSE...) is None`, appends
  `ACCEPT_PARTNERSHIP`/`DECLINE_PARTNERSHIP` iff a pending proposal exists and the corresponding gate
  passes, markers `|partner` (active tick-valid `PARTNER` edge either direction) and `|propozycja`
  (pending). `COURTSHIP_WINDOW_TICKS` re-exported beside `QUESTION_WINDOW_TICKS`
  `context_builder.py:69-82,108-110`.
- Display-name repair now covers the three actions: `orchestrator/turn.py:331-343`; executor maps them to
  `OBSERVE` (`executor.py:169-176`).

**Tests / command / output.** `test_d99_romance.py::test_prompt_hint_and_slice_surface` checks all three
action names + `PARTNER` in `SYSTEM_PROMPT`/`STRUCTURED_HINT_TEXT`/`AFFORDANCE_LEGEND`, exact hint shape
lines, `HOP1_TYPES`, `TYPE_RANK`, Event summaries. `::test_affordance_eligible_propose_and_pending_accept_decline_markers`
renders eligible propose (`...|SPEAK_TO,PAY_GOLD,PROPOSE_PARTNERSHIP`), broke/no-gold variant, pending
(`...|PROPOSE_PARTNERSHIP,ACCEPT_PARTNERSHIP,DECLINE_PARTNERSHIP|propozycja`), and partnered pending
(`...|DECLINE_PARTNERSHIP|partner|propozycja`). `::test_affordance_ineligible_contexts_stay_base_and_do_not_offer_courtship`
checks low affinity, low trust, child, no KNOWS and already-partnered contexts render the unchanged base
line with no courtship verb. Integration `test_propose_accept...` asserts `KRAW ...|PARTNER|...`,
`|partner` and the partnership Event line in the rendered slice.

**Changed pinned assertions (D99-D9 disclosure).**
- `tests/unit/test_d21_prompt_contract.py:28-39` — action-field table extended with the three new action
  shapes.
- `tests/unit/test_d63_contract_split.py:114-120` — prompt hash pins moved:
  `system_prompt 1fb63bb0… -> 19c4f8e1…`, `structured_hint_json_object b1b7645f… -> fa6db1c7…`
  (`repeat_hint`, `s2_system_prompt`, `s2_contract_hint` unchanged).
- `tests/unit/test_d74_question_followthrough.py:397-417` — exact `AFFORDANCE_LEGEND` line extended with
  the D99 courtship/PARTNER note; pinned prompt hash moved `2136b08e… -> ee8682ad…`.
- `tests/unit/test_x2_closeout.py:213-215` — compact hint length bound `2300 -> 2800` (actual 2645 with
  the three appended action lines + rule sentence; still no pydantic `"properties"`).
- `tests/unit/test_d37_graph_units.py:241-287` — C1..C19 / 19 check files / `INV-20: C19`.
- `tests/unit/test_queries.py:26-37,183-189` — 19 checks, C01..C19, T29/T30/T31/C19 presence.
- `tests/integration/test_consistency_check.py:27` — 19 rules on clean graph.
- `tests/unit/test_d64_properties_orchestrator.py:373-400` — property action-type/target maps include the
  three types.
- Exact affordance pins listed in D99-D9 (`test_d52_affordances_intent.py:254,294,352,377,417`,
  `test_d73_identity_naming.py:141,163`, `test_d93_speech_truth.py:343-344`,
  `tests/integration/test_d52_affordances_intent.py:277`), the `PAY_GOLD` hint line
  (`test_d48_world_effects.py:168`) and manifest key lists (`test_prompt_manifest.py:49-63,125-130`) were
  re-run unchanged and pass byte-identically.

---

## A5 — consistency check C19 / INV-20 (D99-T5)

**Claim.** `C19_partner.cypher` checks every `PARTNER` edge for symmetry with matching `since_tick`,
`since_tick <= world tick`, `:Entity:Agent` endpoints, and at most one living-partner edge per living
agent (dead-partner edges exempt); registered as `C19` / `INV-20`.

- Query: `src/socius_engine/graph/cypher/checks/C19_partner.cypher:6-26` (violations
  `endpoint_not_agent`, `asymmetric`, `since_in_future`, `two_living_partners`).
- Invariant `INV-20`: `src/socius_engine/domain/invariants.py:160-174`; `CHECKS` range(1,20) `:175`.
- Rule text `RULES["C19"]`: `src/socius_engine/orchestrator/consistency.py:39-40`.

**Tests / command / output.** `test_d99_romance.py::test_c19_invariant_registration_and_static_query`
(registration + static tokens). Integration `test_d99_romance.py::test_c19_clean_and_reports_asymmetry_future_and_two_living_partners`:
clean graph `C19_partner == []`; one-directional edge -> `{"asymmetric"}`; symmetric future `since_tick=99`
-> `{"since_in_future"}`; two symmetric living partners -> `{"two_living_partners"}`; non-Agent endpoint ->
`{"endpoint_not_agent"}`. Full clean graph check in `tests/integration/test_consistency_check.py` now runs
19 rules.

---

## A6 — manifest, recorded pair, mock re-stamp (D99-T6)

**Manifest eligibility (`pair_required`).** Files:
`benchmarks/results/external/ab-d99-manifests/{base,new,eligibility}.json`. Base is the architect
pre-D99 manifest from `/tmp/d99-base-arm/ab-armB-d99-base/base-manifest.json` (sha256
`763280c8…`, equal to D98's post manifest); new generated at `a87f48f` with
`python tools/prompt_manifest.py manifest --s2` (sha256 `67ccdf329291102118efe83a3e88e46c8c8414305ded6e1a3b18679d644eacb4`).
`eligibility.json`: `verdict: "pair_required"`, `pair_required: true`,
`reasons: ["manifest_hash_changed", "no_prior_activation"]` (activation_count `0` — zero courtship actions
in the recorded sample), `changed_fields: []`, `digest_changed: false`, `dispatch_changed: false`.
`changed_hashes` (9): `action_schema_sha256`, `structured_hint_sha256.json_object`,
`system_prompt_sha256`, and `mock_context_sha256.{turn_0,turn_0_repair,repeat_turn_0,repeat_turn_1,repeat_turn_1_repair,s2_turn_0}`;
`behaviour_sha256`, `fixture_sha256`, S2 prompt/schema/contract and repair hashes unchanged.

**Recorded pair — base `263de1c` vs post `a87f48f`.** Base artefacts copied verbatim from
`/tmp/d99-base-arm/ab-armB-d99-base/` (architect V3 run `B_D99_base`) to
`benchmarks/results/external/ab-armB-d99-base/` and `.../d99-pair/base/`; post arm `B_D99` run on the
clean implementation commit (`dirty=false`), isolated `:7688` Neo4j container, same params
(`--ticks 80 --seed 42 --s2 --system2-every 5 --batch-size 16 --pause 0 --budget-tokens 12000000
--cognitive-budget 8 --capture-rejections --workers 1 --database neo4j`), artefacts in
`.../d99-pair/post/`. Both arms: `model=deepseek-flash`,
`model_resolved={"id":"deepseek-flash","name":"DeepSeek-V4.1-Flash","owned_by":"deepseek"}`,
`ticks_completed=80/80`, `reset_verified=true`, `incomplete=false`, `budget_ok=true`, `dirty=false`,
`provider=deepseek`, `batch_size=16`, `system2_every=5`.

| count | base `B_D99_base` (`263de1c0…`) | post `B_D99` (`a87f48f5…`) |
|---|---|---|
| proposals (`PROPOSE_PARTNERSHIP`) | **0** | **0** |
| accepts (`ACCEPT_PARTNERSHIP`) | **0** | **0** |
| declines (`DECLINE_PARTNERSHIP`) | **0** | **0** |
| partnerships formed (`ACCEPT` committed / `partnership` Events) | **0** | **0** |
| turns / degraded | 105 / 1 = **0.95 %** | 105 / 4 = **3.81 %** |
| degraded reasons | `E_TARGET_LEFT` 1 | `E_REPEATED_DIALOGUE` 1, `E_TASK_ILLEGAL_TRANSITION` 2, `E_TRUNCATED` 1 |
| `conflict_retry` | 6 | 0 |
| calls / attempts | 130 / 132 | 125 / 128 |
| tokens (prompt / completion / total) | 737,652 / 105,191 / **842,843** | 794,677 / 101,361 / **896,038** |
| `wall_s` | 397.49 | 489.86 |
| S2 calls / committed / rejected | 11 / 11 / 0 | 12 / 10 / 1 |
| `metrics.actions` | BEGIN_TASK 9, COMPLETE_TASK 8, INTERACT_WITH 6, MOVE_TO 10, PAY_GOLD 5, SPEAK_TO 63, WAIT 4 | BEGIN_TASK 9, COMPLETE_TASK 10, INTERACT_WITH 9, MOVE_TO 13, SPEAK_TO 57, WAIT 7 |

No new-action attempt appears in either trace (attempted type histograms and `rejected_attempts`: 0
courtship attempts, 0 `E_COURTSHIP_INELIGIBLE`/`E_NO_PROPOSAL`/`E_UNKNOWN_ACTION`); the feature-activation
count is therefore honestly **0** (negative result). The degraded-rate change (+2.86 pp) is a
single-seed/single-provider observation on a different sampled trajectory (all four post reasons are not
courtship codes); the deterministic courtship mechanism is proved by A2/A3. Other read-only observations:
`id_leakage` 0.0 both; `name_match_ratio` 0.5238 -> 0.7368; `speak_commits` 63 -> 57; `move_commits`
10 -> 13; verified task closures 2 -> 2.

**Mock re-stamp.** `make bench` equivalents re-stamped
`benchmarks/results/{summary,ablations/summary}.{csv,json}` at `a87f48f5…` with `dirty=false` in every row
(30 summary rows + 40 ablation rows). Only stamp/observability cells changed: `commit` `75572f83… ->
a87f48f5…`, `wall_s`, and `context_tokens_mean`/`context_tokens_max` (+53–54 tokens per active turn caused
by the longer `AFFORDANCE_LEGEND`; e.g. graphrag seed 1/50 1433.6 -> 1487.0; max 1764 -> 1815). No
behaviour, degraded, activation, task, speech or society cell changed. (Note: `make bench` itself launches
a random-port testcontainer which the role sandbox loopback allowlist rejects; the re-stamp was produced by
the same `socius bench` CLI with a local `/tmp` wrapper that points `Neo4jContainer` at the already-running
`:7688` container; no repo file was modified by the wrapper.)

**Golden-trace pin move (prompt-driven, disclosed).** `tests/fixtures/d64/golden_trace_demo.json` tick 10
(only active turn; digest includes `prompt_hash`) moved `92adefbd… -> c1fcf53b…` on both serial and batched
lists, and was updated; D81's serial==batched parity stays green. No `TickReport` field was added and no
`deterministic_digest()` exclude-set changed.

---

## A7 — green gates, coverage and digest (D99-T7)

All commands run from the worktree; provider keys unset (`env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY`) so
the `.env`-only provider-key test behaves as in a clean environment.

```
make test-fast        -> 2398 passed, 1 skipped in 27.38s
make lint             -> All checks passed! / 356 files already formatted
make typecheck        -> Success: no issues found in 118 source files; Success: no issues found in 2 source files
make test-prompts     -> PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)
make audit            -> audit: 0 fail, 0 warn, 12 info (both bench rows `stamped a87f48f5…; only docs/artefacts changed since`, dead-ref 1868, gate-status 143 closed gates)
```

Real Neo4j `:7688`:
```
SOCIUS_TEST_NEO4J_URI=bolt://localhost:7688 .venv/bin/python -m pytest tests/integration -q -o addopts="" -p no:cacheprovider
250 passed in 54.44s
SOCIUS_TEST_NEO4J_URI=bolt://localhost:7688 .venv/bin/python -m pytest tests/concurrency -q -o addopts="" -p no:cacheprovider
6 passed in 8.12s
```

Coverage ratchet (D83 writer 100.0 baseline restored with the new D99/D98 writer tests):
```
env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make coverage-ratchet
budget.py 100.0 PASS; serializer.py 99.537 PASS; writer.py 100.0 PASS; gatekeeper.py 89.61 PASS; validators.py 87.87 PASS
PASS: all 5 modules at or above recorded baseline
```
`tests/unit/test_d99_romance.py` 29 passed; `tests/integration/test_d99_romance.py` 6 passed; new
D99/D98 writer tests in `tests/unit/test_d83_writer_depth.py` (193 total in that file, passed).

**Digest discipline.** No new `TickReport` field, no exclude-set change; the only pinned digest move is
the D64 golden trace tick 10 from the declared prompt change (A6), disclosed. A no-courtship run changes
no digest semantics; the recorded external arm has no new graph/turn fields.

**Baseline-fails.** Both new test modules fail collection on a `git archive main` snapshot with
`ImportError: cannot import name 'COURTSHIP_WINDOW_TICKS'`; new templates/C19 absent (A1/A2/A3/A5).

---

## A8 — scope proof (D99-T8)

- `bash automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer,
  base=main)` (rc 0) at `a87f48f`.
- Implementation diff paths are exactly `src/socius_engine/**`, `tests/**`, `docs/engineering/API.md`;
  follow-up commit adds only `benchmarks/results/**`, `benchmarks/results/external/**` and
  `docs/engineering/AUDIT_ANSWERS.md` (allowed by `ImplementerWrite: benchmarks/results` and the role
  contract). No `examples/**`, `world/**`, `scenarios/**`, `migrations/**`, `automation/**`, `.pi/**`,
  `tools/**`, `Makefile`, `README.md`, `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`,
  thesis/DOCX or dependency change. `world/demo_v1.json` and `scenarios/scale-20.json` byte-identical;
  `T28_death.cypher` and `T28_death` wiring unchanged; no new setting or `TickReport` field.

## Open questions

None. The only external process artefact is the `/tmp` bench wrapper noted in A6 (sandbox random-port
restriction); it did not modify the repository and the resulting mock rows are stamped at `a87f48f` with
`dirty=false`.

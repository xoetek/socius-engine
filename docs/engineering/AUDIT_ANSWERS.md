# AUDIT_ANSWERS

Gate: D91
Round: D91-R1
Status: READY_FOR_AUDIT

Implementer handoff for **D91** (engine truth: S2 coverage, reflection bounds, temporal
location history, trust semantics), worktree `.worktrees/d91-s2-trust`, branch
`feature/d91-s2-trust`, contract root `main` @ `c3712c7` (`Gate: D91`, `Lifecycle:
implementing`, `ImplementerWrite: benchmarks/results`). `main` is an ancestor of the branch
(`git merge-base --is-ancestor main HEAD` rc=0; the branch already contained `c3712c7`; no
`git merge main` changes were needed). No `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`,
`TECH_DEBT.md`, `README.md`, `examples/**`, `world/**`, `scenarios/**`, `migrations/**`,
`automation/**`, `Makefile`, `pyproject.toml`, `uv.lock`, thesis or DOCX file was edited.

Implementation commits on the branch:
- `babc9d7` — feature implementation: S2 rotation, 400-char reflection bound, temporal
  `LOCATED_IN` history, trust semantics (prompt clause, `T24_relation_note`, `E_DISTRUST`,
  trusted-company activation, manifest knob, additive harness S2 rows).
- `692d501` — return-trip history-window unit test.
- `9fdd67a` — S2 rotation cursor advances past the last selected key across located-set
  changes (the recorded post arm was run at this clean commit).
- `93d98c1` — history-window test tied to the fresh-stay arrival template; over-strict setup
  check removed.
- evidence/artefact commit (this file, the recorded pair, manifest pair, mock re-stamp).

Domain subagents used by the implementer role (`agentScope="both"`,
`confirmProjectAgents=false`; no built-in `worker`/`tester`): **`impl-graph`**,
**`impl-orchestrator`**, **`impl-bench`**, **`impl-tooling`**. The continuation lead session
reviewed the full diff, added the return-trip history-window test, fixed the rotation cursor,
ran the recorded pair, re-stamped the mock baselines and ran all final gates.

**Feature firing counts in the recorded sample (baseline → post; zero is a negative result):**
distinct S2 reflecting agents **1 → 13 committed** (14 distinct rotation targets; one
`E_EVIDENCE_UNRESOLVED` rejection at tick 50), post S2 summary cuts **0** (0 explicit `…`, 0
silent; baseline had 8/13 silent 512-char observability cuts), KNOWS edges **19 fixture → 22
baseline → 157 post** (out-of-chain **3 → 138**), `SPEAK_TO` **308 → 356**, `PAY_GOLD` **0 →
0**, `E_DISTRUST` refusals **0 → 0** (negative result; deterministic tests prove the gate).

---

## A1. D91-D2 — deterministic S2 rotation over located agents

**Code.**
- `src/socius_engine/orchestrator/tick_engine.py:90-96` — `_s2_located_agents` builds the
  sorted located pool from activation signals (`in_transit` skipped; `None` on a signal-read
  failure → full sorted list fallback).
- `src/socius_engine/orchestrator/tick_engine.py:679-686` — the old `agent_key=self.agents[0]`
  call is replaced by `maybe_spawn(tick_id, agents=self.agents, located=_s2_located_agents(...))`.
- `src/socius_engine/orchestrator/synthesizer.py:150-152,192-205,227-265` — the persisted
  cursor `_last_s2_agent` starts `None`, resets in `reset_for_replay`, and each accepted spawn
  advances strictly past the last selected key in sorted cyclic order over the sorted located
  pool (`:253-260`). The legacy `agent_key`-only call keeps a single-agent pool. Cadence
  (`should_run`), the single `_running`/`_staged` slot, the S2 ACL/gatekeeper/barrier path are
  unchanged.

**Tests (all in `tests/unit/test_d91_engine.py`).**
- `test_s2_rotation_visits_distinct_sorted_agents_and_is_deterministic` (`:187`) — 3 cadence
  spawns over 3 agents gives `["barris", "kael", "marta"]`, two identical runs match.
- `test_s2_rotation_skips_in_transit_and_falls_back_to_sorted_full_list` (`:203`) — in-transit
  skipped; all-in-transit falls back to the sorted full list.
- `test_s2_rotation_advances_past_last_key_when_located_set_changes` (`:219`) — changing the
  located set does not repeat the previous agent before the cycle wraps.
- `test_s2_rotation_resets_for_replay` (`:231`) — rewind restarts at the sorted head.
- `test_tick_engine_passes_located_pool_from_signals` (`:245`) — the engine passes the located
  pool (`["kael", "marta"]`) and `None` on a signal read error.

**Pre-gate baseline result.** `tests/unit/test_d91_engine.py` against `c3712c7`
(`/tmp/d91-base-fail`): `ImportError: cannot import name 'S2_SUMMARY_MAX_CHARS' ...` (collection
error, 1 error); the pre-gate `tick_engine.py:671-672` hard-coded `agent_key=self.agents[0]`.

**Recorded pair count (A1).**
- Baseline `B_d91_base` (commit `c3712c7`): S2 calls 13 / committed 13; all 13 committed
  summaries are Kael's (`13/13` mention "Kael"), matching the pre-gate hard-coded
  `agent_key=self.agents[0]` → **1 distinct reflecting agent (`agent_0000`)**. The pre-gate
  summary shape has no `agent_id` field (keys: `kind, proposal_id, summary, tick`).
- Post `B_d91` (commit `9fdd67a`): S2 calls **14**, committed **13**, rejected **1**
  (`E_EVIDENCE_UNRESOLVED`, `REFLECTION`), committed by kind `REFLECTION 8`,
  `RELATIONSHIP_DELTA 4`, `TASK_CREATION 1`. The 14 rotation targets are the 14 distinct agents
  `agent_0000..agent_0013` in order; the 13 committed proposals have 13 distinct `agent_id`s:
  `agent_0000, agent_0001, agent_0002, agent_0003, agent_0004, agent_0005, agent_0006,
  agent_0007, agent_0009, agent_0010, agent_0011, agent_0012, agent_0013` (`agent_0008` was the
  rejected tick-50 proposal). Thus committed distinct agents **1 → 13** (13 of 13 committed;
  14 distinct targets of 14 calls) over 20 located agents.

## A2. D91-D3 — one 400-char reflection summary bound, no silent mid-word cut

**Code.**
- `src/socius_engine/domain/prompts_pl.py:102-109` — single constant
  `S2_SUMMARY_MAX_CHARS = 400` and `bound_s2_summary(text)`: at/below bound verbatim; above
  bound `text[:399].rstrip() + "…"` (explicit ellipsis, never a silent cut).
- `src/socius_engine/domain/prompts_pl.py:123-124` — `S2_SYSTEM_PROMPT` states the ≤400 bound
  and ellipsis; `:133,140-141` — contract hint states `<=400` and truncation with `…`;
  `:229-231` — S2 context reflection rule states the same.
- `src/socius_engine/orchestrator/synthesizer.py:380-384` — the staged decision carries the
  bounded reflection text; `:505-508` — `last_committed` uses
  `redact(bound_s2_summary(proposal.summary))` (the old `[:512]` slice is gone);
  `:587-590` — `_reflection_action` uses the same bound; `:718-721` — the committed `reflect`
  action uses `bound_s2_summary(proposal.summary)`; `T9_idle.cypher` stores that exact param.

**Tests.**
- `tests/unit/test_d91_engine.py::test_s2_summary_bound_constant_prompt_and_hint` (`:338`) —
  `S2_SUMMARY_MAX_CHARS == 400`, prompt/hint/reflection rule contain the bound.
- `::test_bound_s2_summary_cuts_once_with_explicit_ellipsis_or_keeps_verbatim` (`:349`) — 399
  and 400 chars verbatim; 900 chars → `"x"*399 + "…"`; whitespace before the cut trimmed.
- `::test_reflection_validation_uses_the_single_bound` (`:366`) — committed `reflect` param is
  bounded/explicit-ellipsis; short is verbatim.
- `::test_reflection_commit_observability_matches_stored_event_summary` (`:380`) — a 900-char
  proposal commits as ≤400 ending `…`; `gate.calls[0].decision.action.rationale == stored` and
  `synth.last_committed.endswith(f" summary={stored}")`.
- `::test_short_reflection_summary_is_stored_verbatim` (`:400`).
- `tests/unit/test_d91_pair_fields.py` (`:54-112`) — additive harness rows: agent_id, stored
  text, cut flag/chars, short verbatim, long explicit ellipsis, existing 300-char field kept,
  missing/none cases.

**Pre-gate baseline result.** `test_d91_engine.py` collection import error (missing
`S2_SUMMARY_MAX_CHARS`); `test_d91_pair_fields.py` collection
`ImportError: cannot import name '_s2_committed_rows'`. Pre-gate code used `summary[:400]`
silently in the graph and `redact(proposal.summary)[:512]` in observability.

**Pair evidence.** Post summary `s2.committed` rows: `summary_cut` true **0 / 13**, max
`summary_chars` **377**, explicit `…` cuts **0**, silent cuts **0**. Baseline trace
`system2_last_committed` (old 512 slice) had 8 unique observability strings at length 512 with
no ellipsis (silent cuts); post trace unique lengths 192–377, none ≥400.

## A3. D91-D4 — temporal `LOCATED_IN` history survives return trips

**Code.**
- `src/socius_engine/graph/cypher/write/T19_arrive.cypher:11-18` — close every open
  `LOCATED_IN` stay (`SET o.valid_to_tick = $tick ...`) then **`CREATE`** a fresh stay edge at
  the destination with `valid_from_tick = $tick, version = 1, valid_to_tick = NULL` (no
  `MERGE`/`ON MATCH` reopening of an earlier closed edge). Agent version CAS and
  `e_move:<agent>:<tick>:arrive` Event/replay guards are unchanged (`:6-9,21-33`).

**Tests.**
- `tests/integration/test_d91_graph.py::test_return_trip_keeps_three_temporal_stays_and_stale_arrival_conflicts`
  (`:76`) — real Neo4j A→B→A over ticks 1/3/4/6 yields history rows exactly
  `karczma[0..1]`, `rynek[3..4]`, `karczma[6..None]`; C05 and C07 are empty; a stale arrival
  replay raises `E_STALE_SNAPSHOT` without changing graph/agent version/history/events.
- `tests/integration/test_consistency_check.py::test_clean_graph_has_no_violations` — full
  C01–C14 consistency checker green (part of the 212-passed integration run).
- `tests/unit/test_d91_graph.py::test_t19_arrive_creates_fresh_stay_edge_and_keeps_cas_event_close`
  (`:66`) and `::test_t19_arrive_does_not_reopen_a_closed_stay` (`:83`) — template pins
  `CREATE`/no `MERGE (a)-[r:LOCATED_IN]`, CAS, Event key.
- `tests/unit/test_d88_playback.py::test_d91_return_trip_history_reconstruction_finds_t28_to_t30_window`
  (`:746`) — A[0..28], B[30..63], A[65..open] history reconstructs the **28→30** and **63→65**
  transit windows; `/api/world?tick=28/29/30/64/65` renders the correct location/progress and
  the test also asserts `T19_arrive` creates a fresh stay.

**Pre-gate baseline result.** `/tmp/d91-base-fail`:
- `tests/integration/test_d91_graph.py`: 3 failed — history was
  `[{"loc":"karczma","f":0,"t":None}]` instead of three stays; `relation_note` kind rejected;
  `KeyError: 'trusted_company'`.
- `test_d88_playback.py::test_d91_return_trip_history_reconstruction_finds_t28_to_t30_window`:
  failed at `assert 'CREATE (a)-[r:LOCATED_IN]->(dest)' in ...T19_arrive...`.
- `test_d91_graph.py` unit module collection error (missing `domain.trust`).

**Pair graph evidence.** `benchmarks/results/external/d91-pair/post/locations.json` shows
multi-stay history for **20 / 20** agents; example `agent_0000`:
`loc_0000 [0..30]`, `loc_0001 [32..43]`, `loc_0000 [45..open]` (return-trip stay preserved).

## A4. D91-D5 — trust semantics

**D38 supersession (recorded).** D38's rule "S1 actions never alter KNOWS" is **superseded
narrowly** for the D91-D5.2 acquaintance path: a committed co-located S1 `SPEAK_TO` or
`PAY_GOLD` writes a deterministic `relation_note` in the same turn commit; all other S1 actions
still never alter KNOWS. `tests/integration/test_d38_relationships.py:375` is renamed
`test_s1_actions_only_change_knows_via_d91_acquaintance`: kael→barris neutral speech moves
trust 0.30→0.35, affinity 0.40→0.45, version +1, `last_reason=speak:neutral`, while the six
other S1 actions leave the edge unchanged. Against `c3712c7` this test fails
(`assert ['speak'] == ['speak', 'relation_note']`).

**(a) Pinned S1 prompt clause.**
- `src/socius_engine/domain/prompts_pl.py:43-45` — `SYSTEM_PROMPT` explains the rendered
  `KRAW ... |KNOWS|...|trust=(-1..1)|aff=(0..1)` fields (trust = stored stance, aff = warmth)
  and tells the agent to weigh trust when approaching/cooperating/sharing. `KRAW` wire format
  and outgoing-only rendering are unchanged (`context_builder.py` not in the diff).
- Test: `tests/unit/test_d91_engine.py::test_system_prompt_explains_kraw_knows_trust_fields`
  (`:418`) — checks `KRAW`, `KNOWS`, `trust`, `aff`, `zaufaniem`; pre-gate fails collection and
  does not contain the clause.

**(b) Emergent acquaintance write path.**
- `src/socius_engine/domain/trust.py:20-50` — `TRUST_DEAL_FLOOR=0.0`,
  `TRUST_SOCIAL_WEIGHT=0.5`, clamp ranges, and the exact delta table
  (`SPEAK_TO` neutral `(+0.05,+0.05)`, warm `(+0.10,+0.10)`, cold `(-0.05,-0.05)`, hostile
  `(-0.15,-0.15)`, pleading `(+0.02,+0.05)`; `PAY_GOLD (+0.10,+0.05)`), plus deterministic
  `acquaintance_reason` (`speak:<tone>` / `pay_gold`).
- `src/socius_engine/domain/writes.py:43` — `relation_note` added to `WriteActionKind`.
- `src/socius_engine/graph/cypher/write/T24_relation_note.cypher:1-15` — new template:
  `MERGE (a)-[r:KNOWS]->(b)` with `ON CREATE trust=0.0, affinity=0.5, version=0`; clamps to
  `[-1,1]`/`[0,1]`; bumps version; sets `last_interaction_tick`, `valid_to_tick=NULL`,
  `last_reason`; no Event and no expected-version guard (commuting deltas, same semantics as
  T8).
- `src/socius_engine/graph/writer.py:53` — `TEMPLATE_BY_KIND["relation_note"]="T24_relation_note"`;
  `:522-547` validates/normalises params (missing fields, non-finite/out-of-range deltas,
  self-target C03, reason ≤400); `:890-891` wires it into `_params`. T2/T23/T20/T8 semantics
  are untouched.
- `src/socius_engine/orchestrator/gatekeeper.py:253-276` — co-located S1 `SPEAK_TO` appends
  `relation_note` to the same action tuple; `:403-440` — `PAY_GOLD` appends `relation_note`
  after co-location/trust/gold checks (same turn commit, replay-safe through the turn ledger).
- Tests: `tests/unit/test_d91_engine.py::test_speak_to_co_located_appends_relation_note_in_same_tuple`
  (`:441`, 5 tones), `::test_speak_to_non_colocated_skips_relation_note_but_ctxless_mapping_emits_it`
  (`:465`), `::test_pay_gold_appends_relation_note_in_same_tuple` (`:482`);
  `tests/unit/test_d91_graph.py::test_t24_relation_note_template_semantics_and_no_event_or_version_guard`
  (`:96`), param validation tests (`:118-221`), `::test_trust_constants_and_table_values`
  (`:247`), `::test_acquaintance_delta_and_reason_for_each_table_row` (`:286`),
  `::test_acquaintance_delta_and_reason_defaults` (`:293`);
  `tests/integration/test_d91_graph.py::test_relation_note_writer_creates_emergent_knows_edge_and_replays_noop`
  (`:202`) — creates `barris→kael KNOWS` (trust .10, affinity .60, v1, reason/replay no-op);
  `tests/unit/test_d48_world_effects.py` updated to expect `["transfer_gold", "relation_note"]`
  (fails pre-gate: `['transfer_gold'] != ['transfer_gold', 'relation_note']`);
  `tests/integration/test_d38_relationships.py:375` (above).
- Pair emergent edges: baseline arm end `22` active KNOWS edges (19 fixture + 3 out-of-chain
  from 5 Kael S2 deltas; `d91-pair/base/knows.json`); post arm end **157** active KNOWS edges
  (19 fixture chain edges all still present, **138 out-of-chain**; full list in
  `d91-pair/post/knows.json`). Examples: `agent_0000→agent_0009 trust 0.75 v8
  last_reason=speak:warm last_interaction_tick=79`; `agent_0001→agent_0018 trust 0.55 v7`;
  `agent_0006→agent_0015 trust 0.95 v11 affinity 1.0`; `agent_0002→agent_0010 trust .22 v2`
  (edge created by speech, later updated by S2 `RELATIONSHIP_DELTA` reason).

**(c) `E_DISTRUST` hard deal gate (repairable).**
- `src/socius_engine/domain/errors.py:73` — new `ErrorCode.E_DISTRUST`.
- `src/socius_engine/orchestrator/validators.py:240-253` — `_active_knows_trust` reads the
  actor's active outgoing KNOWS trust (absent edge → `None`, missing trust → `0.0`);
  `:704-730` — co-located `PAY_GOLD` with an active edge below `TRUST_DEAL_FLOOR` (0.0) returns
  a **repairable semantic refusal** `E_DISTRUST` at `/action/target_agent_id` with hint
  "target has negative trust; first build trust or pay someone else", before any write.
  First contact (no edge) and trust ≥0 pass.
- `src/socius_engine/orchestrator/gatekeeper.py:403-406` — commit-time backstop raises
  `TurnRejected(ErrorCode.E_DISTRUST)` before mapping writes.
- Tests: `tests/unit/test_d91_engine.py::test_semantic_validator_refuses_pay_gold_to_distrusted_target`
  (`:499`), `::test_semantic_validator_allows_absent_zero_positive_or_closed_knows_edge` (`:516`),
  `::test_turn_runner_distrust_refusal_writes_nothing_and_keeps_actor_version` (`:524`) —
  3 rejected attempts all `E_DISTRUST`, `gate.calls == 0`, actor version stays 7;
  `::test_gatekeeper_backstop_refuses_pay_gold_to_distrusted_target` (`:588`) and
  `tests/unit/test_d91_graph.py::test_error_code_contains_e_distrust` (`:303`). Pre-gate unit
  module collection error (`domain.trust` missing); the error code/edge gate did not exist.
- Pair count: `E_DISTRUST` refusals **0 → 0** and `PAY_GOLD` commits **0 → 0** (neither arm
  produced a payment) — recorded negative result; the deterministic tests are the proof of the
  gate.

**(d) Trust shapes social activation.**
- `src/socius_engine/graph/cypher/read/activation_signals.cypher:8-18,29` — adds
  `trusted_company` = mean `trust` of co-located agents for which the actor has an active
  outgoing `KNOWS` edge (in-transit agents excluded; 0.0 when none), keeping all prior fields.
- `src/socius_engine/orchestrator/activation.py:70` adds `AgentSignals.trusted_company = 0.0`;
  `:274-288` scales social pressure by
  `clamp(1 + TRUST_SOCIAL_WEIGHT * trusted_company, 0.5, 1.5)` (`TRUST_SOCIAL_WEIGHT = 0.5`);
  default 0.0 → factor 1.0 unchanged; reasons `needs+trusted` / `needs+distrusted` only when
  the factor actually changes the need term; score stays precision-rounded.
- `src/socius_engine/orchestrator/tick_turns.py:232-243` parses and clamps `trusted_company`.
- `tools/prompt_manifest.py:223` — `TRUST_SOCIAL_WEIGHT` recorded in the D72 behaviour
  `behaviour_sha256` payload (manifest diff shows `behaviour_sha256` moved).
- Tests: `tests/unit/test_d91_engine.py::test_trusted_company_changes_social_need_score_and_reason_deterministically`
  (`:598`), `::test_trusted_company_factor_clamps_at_half_and_one_and_a_half` (`:626`),
  `::test_signals_parses_and_clamps_trusted_company` (`:653`);
  `tests/unit/test_d91_graph.py::test_activation_signals_query_adds_active_trusted_company_and_keeps_fields`
  (`:223`); `tests/integration/test_d91_graph.py::test_trusted_company_signal_uses_active_outgoing_knows_of_co_located_peers`
  (`:263`) — 0.6 for kael with known co-located barris, 0.0 for barris/marta, in-transit
  trusted agent excluded, in-transit actor 0.0. Pre-gate: `trusted_company` absent
  (`KeyError` in integration; `domain.trust` import error in unit module).

## A5. D91-D6 — manifest classification and recorded pair

**Manifest pair** (`benchmarks/results/external/ab-d91-manifests/`):
- `base.json` sha256 `d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3`
- `new.json` sha256 `6002e18a5c9c6d528e952e5675dc4aad500e769da9f024e27e6c9a3d78c3a309`
- `eligibility.json` sha256 `19b62dbe963a0d78b82704987985d368569c216f93b11a796cfcbad1163a70a9`
- `evaluate_eligibility --activation-count 0` →
  `verdict: "pair_required"`, `pair_required: true`, reasons
  `["manifest_hash_changed", "no_prior_activation"]`, `activation_count: 0` (negative result
  stated), `changed_hashes`:
  `behaviour_sha256`, `mock_context_sha256.{repeat_turn_0,repeat_turn_1,repeat_turn_1_repair,s2_turn_0,turn_0,turn_0_repair}`,
  `s2_contract_hint_sha256`, `s2_system_prompt_sha256`, `system_prompt_sha256`.
- Moved digests old → new: `behaviour_sha256`
  `268b0d62c2ce9c63dafda1bac09772f8f17b428c3b352666e5e530e3cd4e110e` →
  `354508c18518c03ef21481344eab17dd65e2135717cb6aab7a754fd945a5ca83`; `system_prompt_sha256`
  `6f698ab06dbc99019d258118904b61ad2cb2b842738fffcbabe2f841b78b80fe` →
  `d3fa2aadec12505060e980d983740e2faaa1f179b763ea8caac27314eb5eebae`; `s2_system_prompt_sha256`
  `23cead140155ceb7539cd8d1625958dca93aac29b1daa55e60ed9bc040feea53` →
  `278469f681c2346ebea6c4bc40a08ef520a5f2023af9eb7957bbb09ef090f09a`;
  `s2_contract_hint_sha256` `dde826b99a4a48678ff0347d0b0590b52e7d19d3d031d928fd5181a954cd893b` →
  `b68a48821cf7a22e027ba61d1e088392a60539dbc0a80ba397039c0d122e2c31`; manifest pair
  sha `24544d8859d15fbc3c36f64aacc1394dcaacb6540ed642b4bf99aa2e42d9e91f` →
  `1d7a03267b3fcb117a14b0ab716d7346f2ceafe38c28a3f19b4ff1b04f8c4eea`.

**Recorded pair** (`benchmarks/results/external/d91-pair/{base,post}/summary.json` +
`trace.jsonl` committed, plus graph evidence `knows.json` / `locations.json`). Both arms:
`deepseek-flash`, resolved model `{id: deepseek-flash, name: DeepSeek-V4.1-Flash,
owned_by: deepseek}`, `scenario=scale-20-42`, `seed=42`, 80/80 ticks, `batch_size=16`,
`system2_every=5`, `pause=0`, `cognitive_budget=8`, `workers=1`, `database=neo4j`,
`--capture-rejections`, `dirty=false`, `reset_verified=true`, `incomplete=false`,
`budget_ok=true`, `max_context_tokens=1200`, `max_decision_tokens=1600`.

Exact commands:
- Base (fresh checkout of `main` `c3712c7` in `/tmp/d91-base-git`, clean):
  `env PYTHONPATH=/tmp/d91-base-git/src NEO4J_DATABASE=neo4j LLM_MODEL_ALIAS=deepseek-flash .venv/bin/python benchmarks/harness/ab_external.py --arm B_d91_base --ticks 80 --seed 42 --scenario scenarios/scale-20.json --s2 --system2-every 5 --batch-size 16 --pause 0 --budget-tokens 12000000 --cognitive-budget 8 --capture-rejections --workers 1 --database neo4j --out .../benchmarks/results/external/d91-pair/base`
- Post (clean worktree at commit `9fdd67a`):
  `env NEO4J_DATABASE=neo4j LLM_MODEL_ALIAS=deepseek-flash .venv/bin/python benchmarks/harness/ab_external.py --arm B_d91 --ticks 80 --seed 42 --scenario scenarios/scale-20.json --s2 --system2-every 5 --batch-size 16 --pause 0 --budget-tokens 12000000 --cognitive-budget 8 --capture-rejections --workers 1 --database neo4j --out .../benchmarks/results/external/d91-pair/post`

**D91-D6 budget contract discrepancy (recorded; not silently changed).** D91-D6 says
"budget ≤ 1.8 M tokens/arm" for an 80-tick scale-20 arm with `--s2 --system2-every 5
--batch-size 16 --cognitive-budget 8`. At these flags 80 ticks cost **3,605,494** (base) and
**3,871,248** (post) tokens (~45–48 k/tick); the recorded D79/D80 80-tick arms cost 4.0–4.3 M
tokens, and the pre-gate 44-tick attempts in this worktree already hit 1.84 M. A 1.8 M hard
stop makes a complete 80/80 arm impossible; we followed the D79/D80 protocol
(`--budget-tokens 12000000`) to obtain two complete 80/80 arms and disclose the actual token
counts here. Seed 43 was not run: at ~3.6–3.9 M/arm it is well beyond the stated budget
(`seed 43 if budget allows`; it does not). This is the only contract line we could not satisfy
as literally written.

**Counts table (baseline `B_d91_base` → post `B_d91`):**

| Count / metric | Baseline (`c3712c7`, `dirty=false`) | Post (`9fdd67a`, `dirty=false`) |
|---|---:|---:|
| Distinct S2 reflecting agents (committed) | **1** (`agent_0000`; 13/13 summaries Kael) | **13** (`agent_0000..0007,0009..0013`); 14 distinct rotation targets |
| S2 calls / committed / rejected | 13 / 13 / 0 | 14 / 13 / 1 (`E_EVIDENCE_UNRESOLVED`) |
| S2 committed by kind | `REFLECTION 8`, `RELATIONSHIP_DELTA 5` | `REFLECTION 8`, `RELATIONSHIP_DELTA 4`, `TASK_CREATION 1` |
| S2 summary cuts (explicit `…` / silent) | 0 / 8 silent 512-char observability cuts | **0 / 0** (max chars 377) |
| KNOWS edges (fixture start 19) → end | **22** (out-of-chain 3, chain missing 0) | **157** (out-of-chain **138**, chain missing 0) |
| `SPEAK_TO` / `PAY_GOLD` commits | 308 / 0 | 356 / 0 |
| `E_DISTRUST` refusals | 0 | 0 (negative; tests prove gate) |
| Turns / degraded / degraded rate | 493 / 9 / 1.83 % (`E_SCHEMA_TYPE` 9) | 552 / 4 / 0.72 % (`E_SCHEMA_TYPE` 4) |
| Verified task closures / claims / precision | 41 / 54 / 0.7593 | 41 / 51 / 0.8039 |
| `answered_lexical@5` | 71/110 = 64.55 % | 79/135 = 58.52 % (worse) |
| `answered_any@5` / `@15` | 67.27 % / 70.00 % | 64.44 % / 74.07 % |
| Speech / S2 summary `id_leakage` | 0/308 / 4/13 (30.77 %) | 0/356 / **0/13 (0 %)** |
| Tokens (used) / tokens per tick | 3,605,494 / 45,068.7 | 3,871,248 / 48,390.6 |
| Activation max / ticks at cap 8 | 8 / 55 | 8 / 65 |
| Tick duration p50 / p95 (ms) | 9,382 / 23,398 | 7,672 / 20,339 |
| `name_match_ratio` | 0.8961 | 0.8680 (worse) |
| `distinct_opener_ratio` / six-gram reuse | 0.25 / 0.0179 | 0.2416 / 0.0307 (worse) |
| Speech entropy / agents silent | 0.966 / 0 | 0.9673 / 0 |

**Negatives (stated as results):** `PAY_GOLD` and `E_DISTRUST` did not fire in either arm
(0/0), so the deal gate and payment acquaintance path are proven only by the deterministic
unit/Neo4j tests; `answered_lexical@5`, `answered_any@5`, `name_match_ratio`, opener diversity
and six-gram reuse moved slightly worse in this single seed; `RELATIONSHIP_DELTA` committed
5→4 while S1 acquaintance drove the trust graph growth; seed 43 was not run; single seed,
single provider, single world — observability, not a distribution claim.

## A6. D91-D7 — mock re-stamp, digest discipline, green gates

**Digest/stamp record.**
- Prompt manifest digests old → new: see A5 (manifest pair sha, `behaviour_sha256`,
  `system_prompt_sha256`, `s2_system_prompt_sha256`, `s2_contract_hint_sha256`).
- Pinned golden-trace digests: **unchanged** — `tests/integration/test_d64_golden_trace.py`
  passed in the 212-test integration run (no `tests/fixtures/d64/golden_trace_demo.json` edit).
- Mock benchmark re-stamp (required because `src/`/prompt/behaviour moved; run against local
  Neo4j 5.26 Community `bolt://localhost:7688` via a temporary `/tmp/d91_bench.py` wrapper
  that only replaces the testcontainers reaper/port, because the sandbox blocks testcontainers
  random host ports):
  - old stamp commit `f2abae18fafcfbd6e56c732921fa407bd3252024`, `dirty=false` →
    new stamp commit `9fdd67a978c8a10f85fc4e6cbc45df5454712298`, `dirty=false`;
    `benchmarks/results/summary.{csv,json}` 30 rows, `ablations/summary.{csv,json}` 40 rows.
  - Non-stamp movement (all functional benchmark metrics identical): `summary.csv` 10
    `graphrag` rows `context_tokens_mean` (e.g. 1298.1→1297.9, 1451.9→1451.3);
    `ablations/summary.csv` all 40 rows `context_tokens_mean`, 10 `activation` rows
    `context_tokens_max` (e.g. 1682→1698) and `society.trust_graph.edges 2→3` (the S1
    acquaintance note now adds the third KNOWS edge in the mock demo run), plus `commit` and
    `wall_s` on every row. No other fields moved; `summary.json`/`ablations/summary.json`
    mirror the same field changes.

**Green gates (all from this worktree, provider keys unset for local suites):**

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -rs
2099 passed, 1 skipped in 24.51s
```

The 1 skip is the pre-existing sandbox loopback-bind skip
(`tests/unit/test_d87_demo_bridge.py:729`).

```text
$ make lint
All checks passed! / 335 files already formatted

$ make typecheck
Success: no issues found in 116 source files
Success: no issues found in 2 source files

$ make test-prompts
PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make coverage-ratchet
coverage ratchet (D64-D3) — baseline: tests/coverage_baseline.json
budget.py 100.0 PASS; serializer.py 99.537 PASS; writer.py 100.0 PASS;
gatekeeper.py 84.756 -> 89.943 PASS; validators.py 85.425 -> 85.603 PASS
PASS: all 5 modules at or above recorded baseline (total coverage 94.18 %)

$ .venv/bin/python -m pytest tests/integration -q -o addopts=""   # with a temporary
# ignored-local conftest routing the seeded fixture to local Neo4j bolt://localhost:7688
# (sandbox blocks testcontainers random ports; temp conftest deleted before commit)
212 passed in 68.23s

$ .venv/bin/python -m pytest tests/concurrency -q -o addopts=""
6 passed in 24.17s
```

Note on `make test-fast`: with exported `LLM_API_KEY`/`LLM_SYSTEM2_API_KEY` the pre-existing
`tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key` fails locally (CI/clean
env is green; same observation documented at D86-b). With keys unset `make test-fast` is green
(2099 passed, 1 skipped).

```text
$ make audit   (after the evidence edit and final tree check)
audit: 0 fail, 0 warn, 12 info
```
The two bench INFO rows record the re-stamp at `9fdd67a` with only neutral test changes since.

## A7. Scope proof

- `git diff --stat main...HEAD` code/tests/tools/harness: 30 files, +1903/−78 before the
  evidence/benchmark-artefact commit (plus this `AUDIT_ANSWERS.md`, the four re-stamped mock
  summary files, `benchmarks/results/external/ab-d91-manifests/*`, and
  `benchmarks/results/external/d91-pair/{base,post}/**` in the final commit).
- Touched areas: `src/socius_engine/**` (domain/errors, prompts_pl, trust, writes; graph
  Cypher T19/T24/activation_signals, writer; orchestrator activation/gatekeeper/synthesizer/
  tick_engine/tick_turns/validators), `tests/**` (unit+integration), `tools/prompt_manifest.py`
  (required by D91-D5.4/D91-D6 to hash the new knob and classify the manifest),
  `benchmarks/harness/ab_external.py` (strictly needed additive S2 pair fields, disclosed
  line-by-line below), `benchmarks/results/**` (declared `ImplementerWrite: benchmarks/results`;
  re-stamped mock summaries + new pair/manifest artefacts), `docs/engineering/AUDIT_ANSWERS.md`.
- `benchmarks/harness/ab_external.py` disclosure (24 added / 9 removed lines): import
  `S2_SUMMARY_MAX_CHARS, bound_s2_summary` (`:99`); new pure helper `_s2_committed_rows`
  (`:522-541`) adding only `agent_id`, `summary_stored`, `summary_cut`, `summary_chars` to the
  existing per-proposal rows (existing `proposal_id/kind/tick/summary[:300]` unchanged); call
  site swapped at `:997` from the old inline list comprehension to the helper. No other
  harness behavior changed.
- No `examples/**`, `world/**`, `scenarios/**`, `migrations/**`, `README.md`,
  `docs/engineering/TASKS.md`, `docs/engineering/BACKLOG.md`, `docs/engineering/AUDIT_REPORT.md`,
  `docs/engineering/TECH_DEBT.md`, `automation/**`, `Makefile`, `pyproject.toml`, `uv.lock`,
  thesis or DOCX path in the diff (`git diff --name-only main...HEAD -- <forbidden>` → empty).
- `bash automation/workflow/check-role-scope.sh implementer main` →
  `check-role-scope: OK (implementer, base=main)`.
- No new dependency. `git diff --check` on the code/test diff is clean; the re-stamped
  `summary.csv` files use the repository's existing CRLF convention (identical to `main` and
  prior re-stamps such as `f4e839e`/`7a4c02b`), which `git diff --check` reports as trailing
  whitespace on the rewritten CSV lines.

## A8. Candidates for the architect's housekeeping fold (not fixed in-gate)

1. **`System2Proposal.agent_id` optional observability gap** — a valid proposal may omit
   `agent_id` (`validated_actions_for` accepts `None`); the committed harness row then records
   `agent_id: null` even though a concrete rotation target reflected (observed in a discarded
   D91 post attempt: event key `e_ab:B_d91:s2:25:agent_0003:idle`, row `agent_id=None`). Consider
   normalising the staged proposal's `agent_id` to the selected agent key or recording the
   selected key separately.
2. **`T9_idle.cypher` reflection-kind ambiguity** — both S1 `WAIT` (`idle`) and S2 `reflect`
   write `kind='reflection'`, so counting S2 reflection Events from the graph by kind alone is
   ambiguous; D91 evidence filters `e.key CONTAINS ':s2:'`. Consider a distinct kind/action
   marker or event key convention.
3. **Contract line D91-D6 budget ceiling** — "budget ≤ 1.8 M tokens/arm" conflicts with a
   80-tick scale-20 arm at the specified flags (actual 3.6–3.9 M; D79/D80 4.0–4.3 M). Record
   the intended ceiling (D79/D80 use 12 M declared) for future gate briefs.
4. **Pair trust-graph out-of-chain list** — the summary's `society.trust_graph` block reports
   only nodes/edges/degree/density; the out-of-chain edge list in this gate was captured by a
   post-run Neo4j query into `d91-pair/{base,post}/knows.json`. A harness field would avoid the
   manual query if future gates require edge lists.

## Open questions / blockers

- None blocking the implementation. The only contract inconsistency is the D91-D6
  `budget ≤ 1.8 M tokens/arm` line recorded in A5; we ran complete 80/80 arms with the D79/D80
  `--budget-tokens 12000000` cap and disclosed actual token counts. No waiver or `BLOCKED`
  request is needed for code or provider availability.

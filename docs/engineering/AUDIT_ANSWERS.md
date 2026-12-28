# AUDIT_ANSWERS

Gate: D93
Round: D93-R2
Status: READY_FOR_AUDIT

Implementer handoff for **D93** (speech truth: addressee on the prompt path,
departure-mid-speech repairable refusal `E_TARGET_LEFT`, identity learned only through
dialogue introductions with `SPEAK_TO.introduces_as`, per-observer `CALLS` name claims, lies
allowed, strangers rendered as `nieznajomy` with the key intact, engine-authored text
name-free), worktree `.worktrees/d93-speech-truth`, branch `feature/d93-speech-truth`, contract
root `main` (`Gate: D93`, `Lifecycle: implementing`, `ImplementerWrite: benchmarks/results`).
This is remediation round **D93-R2** for the auditor's Round D93-R1 PARTIAL report (committed at
`7754a91`). The branch contains implementation commit `b4d0d77`, hardening commit `e763484`,
the recorded-pair/evidence commit `eeee91f`, the auditor's report commit `7754a91`, and this
round's remediation commit (additive unit tests for the D93 `graph/writer.py` coverage gap +
the A5 evidence corrections). The recorded pair and mock re-stamp were produced on clean commit
`e76348461f19985268d9a00d43cacd1db78b6339`; no `src/`, `benchmarks/harness/`, `bench/` or
benchmark-artefact change was made after that stamp (the only post-stamp code-adjacent change
is additive unit tests, which `make audit` accepts as benchmark-neutral), so the recorded pair
and mock re-stamp remain valid.

**Subagents used:**
- D93-R1 implementation: `impl-graph` (new static `agent_names.cypher` +
  `GraphRepository.agent_names` + query test) and `impl-orchestrator` (`agent_directory`
  world-wide redaction in `context_builder`/`turn`/`synthesizer` + unit test).
- D93-R2 remediation (audit Round D93-R1 finding 1): `impl-graph` — unit tests in
  `tests/unit/test_d83_writer_depth.py` and `tests/unit/test_d93_speech_truth.py` covering the
  D93 `Writer._apply` T26 guard branches and `_introduce_params` error branches (no `src/`
  change).
All of these were dispatched with `agentScope="both"`; file scope was reviewed by the lead. No
built-in `worker`/`tester` was used. No new dependency, no `examples/`, `world/`, `scenarios/`,
`migrations/`, `automation/`, `tools/`, `Makefile`, `README.md`, `TASKS.md`, `BACKLOG.md`,
thesis or DOCX edit was made. `tools/prompt_manifest.py` and
`benchmarks/harness/ab_external.py` were **not** edited.

## Feature-firing counts in the recorded sample (D93-D5)

Recorded pair: `benchmarks/results/external/d93-pair/{base,post}/` (80 ticks, seed 42,
`deepseek-flash` resolved to **DeepSeek-V4.1-Flash**, `--scenario scenarios/scale-20.json --s2
--system2-every 5 --batch-size 16 --pause 0 --budget-tokens 12000000 --cognitive-budget 8
--capture-rejections --workers 1 --database neo4j`; base `9f4de3482f55...` pre-gate,
`dirty=false`; post `e76348461f19985268d9a00d43cacd1db78b6339`, `dirty=false`). The post arm
additionally passed `--capture-prompts` (evidence-only gitignored `prompts.jsonl` sidecar; it
changes only `summary.capture_prompts/prompt_sidecar`, not the trace or deterministic digest;
disclosed). Both arms completed **80/80 ticks**, `incomplete=false`, `reset_verified=true`,
budget used base **3,862,451** / post **4,258,568** of 12,000,000 tokens.

| Count | Base `B_d93_base` | Post `B_d93` |
|---|---|---|
| `E_TARGET_LEFT` refusals (errors) | 0 (code did not exist) | **4** (all recovered, 0 degraded; `conflict_retry=4`) |
| `SPEAK_TO` commands | 371 | 323 |
| `introduces_as` set (introduction commits) | 0 (field did not exist) | **113** of 323 `SPEAK_TO` (20 distinct actors, 28 distinct strings, ticks 12–79) |
| Final `CALLS` edges / targets / observers | 0 / 0 / 0 | **215** / **20** / **20** (`learned_tick` 12–79; C15 bad claims **0**) |
| Claimed names — over-run introductions vs final active `CALLS` graph | 0 | **Over-run** (trace): 113 introductions, **28** distinct claimed strings across 20 speakers, **8** speakers used 2 variants. **Final active graph**: **25** distinct claimed strings across **20** targets; **5** targets had 2 variants (`Hanka`/`Hanka z Karczmy`, `Adrian`, `Albert`, `Aleksy`, `Antoni`), max 2 (supersede-reduced). **0 fabricated false names** in the sample (all variants are short/full forms of the true name — lie capability proven by deterministic tests, recorded honestly) |
| Placeholder renders in S1 user context | 0 (prompt not captured; feature absent) | **5,319** `a:<key> (nieznajomy)` refs in **604 / 666** prompts; **20** distinct placeholder agents; **25,877** named refs; **0** bare agent refs |
| Name-leak findings in S1 user context | n/a (no prompt capture) | **0** across all 666 prompts; **0** true-name hits in system prompt. Fixture/engine audit below |
| Addressee rendering (prompt lines) | no addressee on S1 path | **4,697** directed `actor -> target` `ZDARZ` line occurrences; **1,185** `(do wszystkich)` occurrences (1,208 / 44 unique line texts) |
| Dialogue events with / without addressee (post graph) | not measured (old query had no targets) | **323** / **0** dialogue events addressed (`PARTICIPATED_IN role:'listener'`), **173** non-dialogue events have no addressee (rendered `(do wszystkich)`) |
| `PYTANIA` fires (post prompts) | prompt capture absent | **201 / 666** prompts carry ≥1 `PYTANIE`; **243** `PYTANIE` lines total; D74 `answered_lexical@5` 72.67 % → **84.21 %**, `answered_any@5` 82.00 % → **86.84 %** |
| `KNOWS` edges at horizon | 155 | **150** |
| S2 calls / committed / rejected | 14 / 14 / 0 (`REFLECTION 8`, `RELATIONSHIP_DELTA 6`) | **14 / 14 / 0** (`REFLECTION 8`, `RELATIONSHIP_DELTA 6`); S2 summary cuts 2 → 1 |
| Degraded turns / rate | 4 / 0.0071 | **28 / 0.0532** (all `E_SCHEMA_TYPE`; disclosed negative) |
| Turns / non-WAIT rate | 560 / 0.9643 | 526 / 0.9411 |
| Verified task closures | 41 | **56** |
| `name_match_ratio` | 0.9434 | **0.7492** (worse, disclosed) |
| `dialogue_degeneracy` opener / six-gram reuse | 0.2075 / 0.0214 | 0.2508 / 0.0334 (six-gram worse, disclosed) |
| Engine-vocabulary leakage (S1 dialogue) | 0.0 | 0.0 |
| S2 `id_leakage` | 0/14 | **2/14 (14.29 %)** — agent keys `agent_0001/0012/0014` in S2 summaries (negative result, disclosed; D77 metric) |
| Tokens / wall | 3,862,451 / 723.38 s | 4,258,568 / 971.22 s |
| Tick duration p50 / p95 (ms) | 7,248 / 18,053 | 12,690 / 23,863 |
| Activation max / ticks at cap | 8 / 70 | 8 / 57 |
| `PAY_GOLD` / `IMPROVISE` / `INTERACT_WITH` | 0 / 4 / 0 | **4** / 5 / 1 |

**Negatives stated as results:** degraded rose 0.71 % → 5.32 % (28 `E_SCHEMA_TYPE`), the model
spoke less (371 → 323 `SPEAK_TO`), `name_match_ratio` and six-gram reuse worsened, S2 id
leakage rose 0/14 → 2/14, and no fabricated-name lie appeared in the sample (5/20 targets got
two *name variants*, not conflicting false names). Single seed, single provider, single world —
observability, not a distribution claim.

## A1. D93-D2 / D93-T1 — addressee on the S1 prompt path + `PYTANIA` from graph rows

**Code.**
- `src/socius_engine/graph/cypher/read/recent_events.cypher:1-12` — one prompt-path query now
  projects `visibility`, `owner_id` and `collect(DISTINCT t.key) AS targets` from
  `PARTICIPATED_IN` edges with `role IN ['listener','target']`. `recent_events_targets.cypher`
  was deleted; `GraphRepository.recent_events_with_targets` reuses the same query/method
  (`src/socius_engine/graph/repository.py:230-260`), so there is one source of truth.
- `src/socius_engine/graph/repository.py:242-253` — normalises `targets`, scalar `target` and
  boolean `private` (`visibility == 'PRIVATE'`) on every row; private rows stay participant-only.
- `src/socius_engine/orchestrator/context_builder.py:291-331` — merges slice Event rows and
  caller rows keeping `visibility`/`owner_id`/targets, then calls `_question_lines` and
  `_event_lines`.
- `src/socius_engine/orchestrator/context_builder.py:1181-1226` — `_event_lines` renders
  `ZDARZ t=<tick> [key=… ]<actor> -> <target>: "<summary>"` when `_row_targets` finds a named
  addressee and `ZDARZ t=<tick> [key=… ]<actor> (do wszystkich): "<summary>"` when none; S2
  `key=` insertion is unchanged. `_row_targets` at `:1069-1099` accepts `target_key`, scalar
  `target` and `targets`.
- `src/socius_engine/orchestrator/context_builder.py:1106-1179` — `PYTANIA` filters to
  `actor != me and me in targets`, skips PRIVATE rows, dedupes by asker/tokens and closes on a
  later reply addressed to the asker; a witness to a question for someone else does not see it.

**Tests.**
- `tests/unit/test_d93_speech_truth.py:165`
  `test_graph_only_recent_event_row_renders_directed_addressee_and_no_addressee_marker` —
  graph-only rows render
  `ZDARZ t=6 a:barris (nieznajomy) -> a:kael (Kael): "Czy oddasz dług?"` and
  `ZDARZ t=5 a:kael (Kael) (do wszystkich): "czeka"`.
- `tests/unit/test_d93_speech_truth.py:192`
  `test_pytania_from_graph_rows_witness_scope_and_private_hidden` — PYTANIA is non-empty from
  graph rows for the addressed agent, the witness's question addressed to another agent is
  absent, and the PRIVATE question is absent from PYTANIA.
- `tests/unit/test_queries.py:39,82,131` — recent-events query/row shape (targets + visibility)
  and the shared harness reader; `tests/integration/test_d93_speech_truth_graph.py` exercises
  the committed graph path through `recent_events`.
- **Baseline-fail:** on pre-gate `9f4de348` with the current test file:
  `tests/unit/test_d93_speech_truth.py` **11 failed** (incl. the two addressee/PYTANIA tests);
  `tests/unit/test_queries.py` **5 failed** (incl. `test_recent_events_query_carries_listener_targets_and_visibility`,
  `test_recent_events_returns_targets_and_visibility_for_both_readers`).

---

## A2. D93-D3 / D93-T2 — departure mid-speech is repairable `E_TARGET_LEFT`

**Code.**
- `src/socius_engine/domain/errors.py:73-74,110-117` — new typed code `E_TARGET_LEFT` and
  `TARGET_LEFT_REPAIR_HINT` / `REPAIR_HINTS`; exported via `domain/__init__.py`.
- `src/socius_engine/orchestrator/validators.py:680-698` — semantic snapshot check for
  `SpeakTo`: actor/target must be co-located at the event tick, else a repairable semantic
  failure with pointer `/action/target_agent_id` and the repair hint. This is reached by the
  player-dialogue path too (`TurnRunner.validate_player_dialogue` runs the same
  `SemanticValidator`), producing a typed rejected receipt.
- `src/socius_engine/graph/cypher/read/T26_speak_target_present.cypher:1-11` — commit-time
  guard: actor and named target must share an open `LOCATED_IN` stay whose validity covers the
  event tick in the committed graph.
- `src/socius_engine/graph/writer.py:273-299` — `_apply` runs T26 **before** any action
  template for `speak` and `player_speak`; a missing row raises
  `Conflict(E_TARGET_LEFT, policy=REGENERATE, expected='co_located', actual='target_left',
  guard='speak_target_present', node=<target>)`. Because the transaction rolls back, actor
  version/graph version/Event/participant edges are untouched.
- `src/socius_engine/domain/prompts_pl.py:20-50` — D93-D4.5 pinned clause in `SYSTEM_PROMPT`
  (names only from introductions, strangers shown as `nieznajomy` and still addressable by key,
  optional `SPEAK_TO.introduces_as`); structured hint at `:59-60` advertises the field.

**Tests.**
- `tests/unit/test_d93_speech_truth.py:475`
  `test_e_target_left_semantic_refusal_pointer_hint_and_present_target_pass` — present target
  passes; departed stay closed at tick (`valid_to_tick=3`) and target arrived elsewhere in the
  same tick both return `E_TARGET_LEFT`, stage `SEMANTIC`, pointer `/action/target_agent_id`,
  retryable, exact repair hint; present case `ok=True`.
- `tests/unit/test_d93_speech_truth.py:519`
  `test_player_dialogue_to_departed_target_is_typed_e_target_left` — player dialogue returns
  `decision=None` and `code='E_TARGET_LEFT'`.
- `tests/integration/test_d93_speech_truth_graph.py:148`
  `test_e_target_left_commit_guard_refuses_departed_target_with_zero_writes` — present target
  commits normally; a same-tick departure (`valid_to_tick=1`, new stay at `rynek` at tick 1)
  raises `Conflict` with `E_TARGET_LEFT`, guard/node/expected/actual asserted; **0 writes**
  (actor version, graph version, Event and participant edge counts unchanged), C01/C05/C07/C15
  clean.
- **Baseline-fail:** unit file 11 failed on `9f4de348` (the semantic test fails on missing
  `E_TARGET_LEFT`); integration file **7 failed** on `9f4de348` (the commit-guard test fails at
  `ValidatedAction(kind='introduce')` / missing guard).

---

## A3. D93-D4.1/D4.2/D4.5/D4.6 / D93-T3 — `introduces_as`, `CALLS`, supersede, consistency, prompt clause

**Code.**
- `src/socius_engine/domain/actions.py:56-69` — `SpeakTo.introduces_as: str | None` (1..40,
  stripped non-blank via before-validator); `_decision_text`/`_cypher_leak_pointer` include it
  (`src/socius_engine/orchestrator/validators.py:287-322`), so it gets the same query-token leak
  validation as `dialogue` with pointer `/action/introduces_as`.
- `src/socius_engine/domain/prompts_pl.py:255-257` — `CALLS` added to `HOP1_TYPES`;
  `src/socius_engine/domain/predicates.py:75-77` adds it to `DIRECTIONAL_TYPES` (outward-only
  traversal); `PLACEHOLDER_UNKNOWN_AGENT = "nieznajomy"`.
- `src/socius_engine/orchestrator/gatekeeper.py:237-278` — co-located `SPEAK_TO` with
  `introduces_as` appends `ValidatedAction(kind='introduce')` **after** `speak` in the same
  turn commit (so the speech Event exists before T25 runs).
- `src/socius_engine/domain/writes.py` — `'introduce'` write kind;
  `src/socius_engine/graph/writer.py:40` maps it to `T25_introduce`;
  `src/socius_engine/graph/writer.py:577-594` validates `introduces_as`/`evidence_event_id`
  (default `e_<turn_id>:speak:0` = the dialogue Event key) and `:912-913` sets optional params.
- `src/socius_engine/graph/cypher/write/T25_introduce.cypher:1-14` — matches the speech Event
  and its `listener`/`witness` observer edges (PRIVATE has only listener), `o.key <> actor`,
  `MERGE (o)-[r:CALLS]->(a)` with `name`, `learned_tick`, `source_key`, `evidence_event_id`,
  `valid_from_tick`, `version`; `ON MATCH` updates in place and bumps `version`. Replay is
  covered by the general `G1_replay_check` audit no-op.
- `src/socius_engine/graph/cypher/checks/C15_calls_integrity.cypher:1-17`,
  `src/socius_engine/domain/invariants.py:125-133` (`INV-16` → `C15`, `CHECKS` length 15) and
  `src/socius_engine/orchestrator/consistency.py:35` — both endpoints Agents, one claim per
  `(observer,target)`, `learned_tick <= world tick`, `evidence_event_id` resolves to an Event.
- `src/socius_engine/orchestrator/context_builder.py:340-345` — `CALLS` excluded from
  `KRAWEDZIE`; claims are consumed only by the observer's own outward edges in
  `_observer_name_map` (`:551-599`, `edge.source == agent_key` only).
- `src/socius_engine/domain/prompts_pl.py:21-50,59-60` — pinned prompt clause + structured hint
  field.

**Tests.**
- `tests/unit/test_d93_speech_truth.py:118`
  `test_speak_to_introduces_as_optional_validation_and_cypher_leak` — default `None`,
  strip/validation bounds (1..40, blank/type rejected), `action_field_names('SPEAK_TO')`
  contains it, Cypher token → `E_CYPHER_LEAK` at `/action/introduces_as`.
- `tests/unit/test_d93_speech_truth.py:449`
  `test_first_contact_reveal_is_absent_and_claims_are_outward_only` — `CALLS` in
  `HOP1_TYPES`/`DIRECTIONAL_TYPES`, another observer's claim never enters the observer's name
  map; first contact with no `introduces_as` leaves the placeholder.
- `tests/unit/test_d93_speech_truth.py:562`
  `test_introduce_action_mapping_writer_params_and_template_contract` — action order
  `['speak','introduce','relation_note']`, introduce params, writer params/evidence id,
  T25/C15/INV-16 contract assertions, missing/blank params typed.
- `tests/integration/test_d93_speech_truth_graph.py:222`
  `test_public_introduction_writes_claims_for_listener_and_witnesses_only` — listener +
  co-located witness get `CALLS` with exact name/learned_tick/source/evidence/version; non-witness
  `dorian` does not; no `KNOWS` edge created; no claim without `introduces_as`.
- `tests/integration/test_d93_speech_truth_graph.py:277`
  `test_introduction_turn_replay_is_noop` — same turn replayed: claims, graph version and actor
  version unchanged.
- `tests/integration/test_d93_speech_truth_graph.py:306` `test_private_introduction_is_listener_only`
  — PRIVATE introduction creates only the listener claim; participant edges are actor+listener.
- `tests/integration/test_d93_speech_truth_graph.py:334`
  `test_lie_is_per_observer_and_reintroduction_supersedes_in_place` — same speaker is “Marta”
  for barris and “Maja” for marta; re-introduction updates the single edge in place
  (`version=2`, new `learned_tick`), other observer's claim unchanged.
- `tests/integration/test_d93_speech_truth_graph.py:430`
  `test_c15_consistency_check_passes_clean_then_flags_corruption` — clean graph C15 empty and
  `ConsistencyChecker` ok; duplicate active claim → `duplicate_claim`+`invalid_claim`; future
  `learned_tick`/missing evidence → `invalid_claim`.
- **Baseline-fail:** unit file 11 failed; integration 7 failed on `9f4de348` (all T25/C15 tests
  fail on missing `introduce` kind/`ValidatedTurn` support).

---

## A4. D93-D4.3/D4.4 / D93-T4 — observer-scoped display names, leak sweep, stored-text rework

**Resolution rules.** `agent_names` is built per observer from active outgoing `CALLS`
(`learned_tick <= tick`) plus the observer's own true name (`_observer_name_map`,
`context_builder.py:551-599`); every other Agent renders `a:<key> (nieznajomy)`
(`_agent_ref`, `:667-679`; `_lookup_agent_name`, `:681-690`). Self keeps its own true name
(`_agent_line`, `:731-733`). A world-wide `key -> true-name` directory
(`GraphRepository.agent_names`, `repository.py:144-155`; static `read/agent_names.cypher`)
lets `_redactor` (`context_builder.py:601-665`) replace other agents' true names (full name,
first-name token, Polish feminine inflection variant) in any rendered free text with the
observer's claim/placeholder; it is supplied from `TurnRunner.prepare`
(`orchestrator/turn.py:203-219`) and S2 (`orchestrator/synthesizer.py:302-310`). Claims can
never leak across observers because only `edge.source == agent_key` outgoing claims are read,
and `CALLS` is a directional hop-1 type only (Agent is not expandable; no raw `KRAW` line).

**Complete render-site audit list.**
1. `AGENT` self line — `context_builder.py:731-733` — own true name kept (you know who you are).
2. `LOKALIZACJA … wspolobecni=` — `_location_line`, `:783-817` — each co-located key via
   `_agent_ref` + observer map (claim/placeholder).
3. `DOSTĘPNE` `AGENT …|SPEAK_TO[,PAY_GOLD]` — `_affordance_lines`, `:904-976` — observer map;
   item names go through `redact`; task keys stay keys.
4. `RELACJE` `AGENT a:<key> (<display>)|d=…` — `_node_line`, `:900` — observer map.
5. `RELACJE` `FAKT …|s=…|o=…` — `_display_ref`, `:828-852` + `_node_line`, `:869-877` —
   Agent refs observer map; literals/Location/Item names redacted; stored `statement` is never
   rendered.
6. `ZDARZENIA` `ZDARZ t=… <actor> -> <target>` / `(do wszystkich)` — `_event_lines`,
   `:1181-1226` — actor/targets via `_event_ref` (observer map) and summary via `redact`.
7. `ZDARZENIA` slice Event lines `ZDARZ <key>|…|<summary>` — `_node_line`, `:884-887` —
   summary redacted.
8. `PYTANIA` `PYTANIE od a:<key> (<display>) …` — `_question_lines`, `:1106-1179` — asker via
   observer map; question text redacted.
9. `ZADANIA` title + condition agent — `_task_lines`, `:999-1061` — title redacted; condition
   agent via `_agent_ref` and `format_condition(..., agent_label=…)`
   (`domain/conditions.py:89-100`); item/location slots are keys/location names, not agents.
10. `KRAWEDZIE` endpoints — `_edge_line`, `:1282-1305` + `_edge_endpoint`, `:720-729` —
    Agent endpoints observer map; `CALLS` edges excluded at `:340-345`.
11. `MIEJSCE` / `ITEM` / `DALSZE` node lines — `_node_line`, `:888-899`, used in ring1/ring2
    (`:253-279`) — names passed through `redact`.
12. `S2` contract block (`_s2_contract_lines`, `:1228-1280`) — node keys only, never names.
13. `_agent_ref` fallback — `:667-679` — an Agent key absent even from the directory renders
    `a:<key> (nieznajomy)` (never a bare key); a nameless self keeps the bare-key form.
14. Engine-authored stored text: `EVENT_SUMMARY_TEMPLATES`
    (`domain/prompts_pl.py:339-359`) no longer contains `actor_name`/`person_label`/
    `recipient_name`/`task_title`/payee name; `DAILY_TALK_TITLE_TEMPLATE = "Porozmawiaj z kimś"`
    (`prompts_pl.py:322-324`, `domain/day_clock.py:351`); writer fallback summaries
    (`graph/writer.py:781,810,844`), arrival summary (`orchestrator/tick_prompts.py:9-15`),
    tick-turn payload summaries use actor keys (`orchestrator/tick_turns.py:150,187`), player
    dialogue summary is the human message (`tick_player.py:160`), ambient beats are fixture
    text (`tick_world.py:104`). Audit of fixtures: `world/demo_v1.json` ambient beats **6 with
    0 agent-name hits**, `scenarios/scale-20.json` ambient beats **0**; seeded demo event
    summaries/tasks/fact statements contain decorative names but are either redacted at the
    render site (summary/title/s/o) or never rendered (`statement`); `PRACUJE_W` statements are
    not rendered and `object_literal` goes through `redact`.
15. Pinned prompt examples changed from `a:kael (Kael)` to neutral `a:agent_0001 (Maja)` /
    `a:agent_0001` (`prompts_pl.py:25-27`) and `np. a:agent_0001` (`:149`) so the static prompt
    itself carries no fixture true name.

**Tests.**
- `tests/unit/test_d93_speech_truth.py:296`
  `test_observer_claim_placeholder_lie_and_leak_sweep_across_render_sites` — rich context with
  an observer lie (`barris` = “Maja”), a stranger (`marta` = placeholder), another agent's
  claim (`Fałsz`) and seeded names: asserts placeholder/claim at every site above, own `AGENT`
  line unchanged, `Barris`/`Marta`/`Fałsz` absent from the rendered text, no `KRAW … CALLS`
  line, and after introduction another observer still sees the placeholder; `KRAW` endpoints
  and `FAKT s=/o=` use the observer map.
- `tests/unit/test_d93_speech_truth.py:384`
  `test_agent_directory_renders_absent_references_and_redacts_stranger_names` — an event actor
  and target absent from `ctx.nodes` render `a:<key> (nieznajomy)` (no bare key), full/first/
  feminine-inflected stranger true names (`Zdzisław`, `Halina/Halinę`) are replaced by the
  placeholder, claimed agent renders `(Maja)`, observer self keeps `Kael`.
- `tests/unit/test_d93_speech_truth.py:629`
  `test_engine_summaries_and_planner_titles_carry_no_agent_names` — every gated summary
  (move/wait/improv/use/complete) contains no agent name; no template contains
  `actor_name`/`person_label`/`recipient_name`/`task_title`; `arrival_summary` and all
  planner talk titles carry no agent name or key.
- `tests/unit/test_d93_speech_truth.py:700`
  `test_system_prompt_and_hint_carry_observer_identity_contract` — pinned clause and
  `SPEAK_TO.introduces_as` hint present.
- **Baseline-fail:** both new observer/redaction tests and the summary/prompt tests fail on
  `9f4de348` (11/11 unit module tests fail); the recorded post sample independently confirms
  **0** true-name leaks in 666 S1 user-context prompts and **0** bare agent refs.

---

## A5. D93-D5 — manifest classification, recorded pair, mock re-stamp

**Manifest pair** (`benchmarks/results/external/ab-d93-manifests/`):
- `base.json` file sha256 `6002e18a5c9c6d528e952e5675dc4aad500e769da9f024e27e6c9a3d78c3a309`
  (pre-gate commit `9f4de348`, unchanged from base snapshot);
- `new.json` file sha256 `6406cf2b4dd7a2acdc6585b2f4bafb816810d8149118f42577c3628b1c5ae07d`;
- `eligibility.json` file sha256 `f4b3948ec7b4c01cae177e35bb0aff20d3477162789e379de8941113961d74fb`;
- canonical manifest hashes recorded in `eligibility.json.manifest_pair`:
  base `1d7a03267b3fcb117a14b0ab716d7346f2ceafe38c28a3f19b4ff1b04f8c4eea` →
  new `9372de0c56bb35575ac809df12e9d19cfd4bca6e89d9b22c1fc40968226026c9`.
  (D93-R2 correction: the R1 text quoted the superseded `b4d0d77` file hashes
  `efe8680d…`/`5a6e9e01…`; the committed HEAD blobs are those above.)
- Classification: `verdict: "pair_required"`, `pair_required: true`, `activation_count: 0`,
  `reasons: ["manifest_hash_changed","no_prior_activation"]`, `changed_fields: []`,
  `digest_changed: false`, `dispatch_changed: false`. Changed hashes (12):
  `action_schema_sha256`, `mock_context_sha256.{repeat_turn_0,repeat_turn_1,
  repeat_turn_1_repair,s2_turn_0,turn_0,turn_0_repair}`, `repair_texts_sha256.{instruction,
  mock_run}`, `s2_contract_hint_sha256`, `structured_hint_sha256.json_object`,
  `system_prompt_sha256`.
- Old → new key hashes: `action_schema 70768d3b… → 37d749b2…`; `system_prompt d3fa2aad… →
  123699f8…`; `s2_contract_hint b68a4882… → 43d8679a…`; `structured_hint_json_object
  a6ff2cf8… → b0f7b9d4…`; `repair instruction 79599d01… → 28c0ef04…`, `mock_run e6f83565… →
  928ebd1e…`; mock context hashes in `new.json` (e.g. `turn_0 7e8050a6… → 5e1f92a5…`).
- Commands: `python tools/prompt_manifest.py manifest --ticks 1 --s2 --out
  benchmarks/results/external/ab-d93-manifests/new.json`; `python tools/prompt_manifest.py
  eligibility --base …/base.json --new …/new.json --activation-count 0 --out
  …/eligibility.json`.

**Recorded pair** (`benchmarks/results/external/d93-pair/{base,post}/summary.json` and
`trace.jsonl`; post `prompts.jsonl` is the gitignored D25 sidecar):
- base command (pre-gate `9f4de3482f55bb6d1914e9e37b371c3db4e1b357`, `dirty=false`):
  `env NEO4J_DATABASE=neo4j LLM_MODEL_ALIAS=deepseek-flash .venv/bin/python
  benchmarks/harness/ab_external.py --arm B_d93_base --ticks 80 --seed 42 --scenario
  scenarios/scale-20.json --s2 --system2-every 5 --batch-size 16 --pause 0 --budget-tokens
  12000000 --cognitive-budget 8 --capture-rejections --workers 1 --database neo4j --out
  …/benchmarks/results/external/d93-pair/base`;
- post command (clean branch commit `e76348461f19985268d9a00d43cacd1db78b6339`, `dirty=false`):
  same flags with `--arm B_d93` and the evidence-only `--capture-prompts`, `--out
  …/d93-pair/post`.

Counts/negatives are in the table at the top; all claims above are recomputed directly from the
committed `summary.json`/`trace.jsonl` (plus the post graph and the prompt sidecar in this
worktree). `E_TARGET_LEFT` = **4** (recovered, 0 degraded); introduction commits = **113**
(over-run: 28 distinct strings across 20 speakers, 8 speakers with 2 variants); final active
`CALLS` graph = **215** edges across 20 targets/20 observers, 25 distinct claimed strings across
20 targets, 5 targets with 2 variants; placeholder refs = **5,319**; `PYTANIA` fires =
**201/666** prompts; **0** true-name leaks; negatives disclosed (degraded 0.71 %→5.32 %, S2 id
leakage 0/14→2/14, name match 0.9434→0.7492, six-gram reuse 0.0214→0.0334, no fabricated false
name observed).

**Mock re-stamp** (required by `src/`/prompt/context movement; run against local Neo4j 5.26
Community `bolt://localhost:7688` via a temporary `/tmp/d91_bench.py` wrapper replacing only
testcontainers' reaper/port, because the sandbox denies testcontainers random host ports):
- old stamp `9fdd67a978c8a10f85fc4e6cbc45df5454712298`, `dirty=false` → new stamp
  `e76348461f19985268d9a00d43cacd1db78b6339`, `dirty=false`;
  `benchmarks/results/summary.{csv,json}` **30 rows**, `ablations/summary.{csv,json}` **40
  rows**.
- Non-stamp movement: `summary.csv` all 30 rows `context_tokens_mean`/`context_tokens_max`
  (e.g. graphrag s1/50 mean 1297.9→1418.9, max 1574→1750 — `nieznajomy` is longer than demo
  names) + `commit`/`wall_s`; `ablations/summary.csv` all 40 rows `context_tokens_mean/max`,
  plus the 10 `activation` rows changed `degraded` (1→2/3, seed 5 1→2) and `society`
  speech/utterances (e.g. 48→46, 198→196; barris 25→23) while trust_graph edges stayed 3 and
  all other functional fields stayed identical, and `commit`/`wall_s` on every row. No stamp
  was hand-edited.

---

## A6. D93-D6 / D93-T6 — baseline failures, green gates, scope proof

**Baseline-fail reproduction** (`9f4de3482f55...`):

R1 new tests (extracted tree `/tmp/d93-base-git` with R1 branch test files copied in, worktree
`.venv` Python, `PYTHONPATH=/tmp/audit-d91-shim`):
```text
$ cd /tmp/d93-base-git && env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/tmp/audit-d91-shim \
  /…/d93-speech-truth/.venv/bin/python -m pytest tests/unit/test_d93_speech_truth.py \
  tests/unit/test_queries.py -o addopts="" -q
16 failed, 9 passed in 0.21s
# all 11 R1 D93 unit tests fail; query: test_all_query_files_load,
# test_recent_events_query_carries_listener_targets_and_visibility,
# test_recent_events_returns_targets_and_visibility_for_both_readers,
# test_agent_names_query_is_static_and_repository_returns_mapping,
# test_checks_cover_c01_to_c15 fail
$ ... pytest tests/integration/test_d93_speech_truth_graph.py -o addopts="" -q
7 failed in 0.80s
```
Every R1 new test in `tests/unit/test_d93_speech_truth.py` (11),
`tests/unit/test_queries.py` (4 new/renamed) and
`tests/integration/test_d93_speech_truth_graph.py` (7) fails on pre-gate `9f4de348`; on branch
`e763484` the same modules are green (unit 11, integration 7, queries 9 passed).

R2-added tests (fresh `git archive 9f4de348` at `/tmp/d93-r2-base` + current two test files,
base `src/`, same `.venv` Python):
```text
$ cd /tmp/d93-r2-base && env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY \
  /…/d93-speech-truth/.venv/bin/python -m pytest tests/unit/test_d83_writer_depth.py \
  tests/unit/test_d93_speech_truth.py -o addopts="" -q -p no:cacheprovider \
  -k "speak_target_guard or introduce_params_rejects_non_string"
12 failed, 178 deselected in 0.32s
```
All 12 R2-added cases fail on pre-gate `9f4de348` (missing T26 guard / `introduce` kind) and
pass on the branch (`190 passed in 0.15s` for the two files together).

**D93-R2 remediation of audit finding 1 (coverage ratchet).**
Audit Round D93-R1 found `make coverage-ratchet` failed: `graph/writer.py` 100.0 → 97.44 %,
missing lines `274,279-284,290-291` (T26 `speak`/`player_speak` guard in `Writer._apply`,
`src/socius_engine/graph/writer.py:273-291`) and `584,590` (`_introduce_params` non-str name /
invalid-evidence branches, `src/socius_engine/graph/writer.py:578-594`). No `src/` or baseline
change was made; R2 adds unit tests using the existing D83 scripted fake-driver pattern:
- `tests/unit/test_d83_writer_depth.py:673`
  `test_speak_target_guard_present_checks_t26_then_commits_t2` — present target: T26 guard
  row passes, then T2 commits; exact T26 params asserted.
- `tests/unit/test_d83_writer_depth.py:687`
  `test_speak_target_guard_departed_target_raises_regenerate` — T26 `None` raises
  `Conflict(E_TARGET_LEFT, REGENERATE, guard='speak_target_present', node='barris',
  expected='co_located', actual='target_left')`, no T2 write.
- `tests/unit/test_d83_writer_depth.py:704`
  `test_speak_target_guard_derives_target_from_targets_first_entry` (list/tuple parametrised)
  — absent `target_key` derives `targets[0]`.
- `tests/unit/test_d83_writer_depth.py:721`
  `test_speak_target_guard_without_usable_target_uses_empty_target_key` (empty list/string/
  dict/None parametrised) — guard still runs with empty target key.
- `tests/unit/test_d83_writer_depth.py:737`
  `test_player_speak_target_guard_uses_bound_agent_and_commits_t23` — `bound_agent_key` is the
  T26 actor, `target_key` from params; present target commits T23.
- `tests/unit/test_d83_writer_depth.py:751`
  `test_player_speak_target_guard_departed_target_raises` — departed target raises typed
  `E_TARGET_LEFT`, no T23 write.
- `tests/unit/test_d83_writer_depth.py:767`
  `test_player_speak_target_guard_falls_back_to_turn_agent_key` — falsy `bound_agent_key`
  falls back to `turn.agent_key`.
- `tests/unit/test_d93_speech_truth.py:627`
  `test_introduce_params_rejects_non_string_name_and_evidence_event_id` — non-str
  `introduces_as` → `E_SCHEMA_TYPE`; truthy non-str `evidence_event_id` → `E_SCHEMA_TYPE`;
  empty string falls back to `e_<turn_id>:speak:0`.
Result against the D64-D3 baseline (`tests/coverage_baseline.json`, unchanged) and the CI
suite:
```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make coverage-ratchet
coverage ratchet (D64-D3) — baseline: tests/coverage_baseline.json
module                                                    baseline                actual  status
--------------------------------------------  --------------------  --------------------  ------
src/socius_engine/graph/budget.py                            100.0                 100.0  PASS
src/socius_engine/graph/serializer.py            99.53703703703704     99.53703703703704  PASS
src/socius_engine/graph/writer.py                            100.0                 100.0  PASS
src/socius_engine/orchestrator/gatekeeper.py      84.7560975609756     87.96561604584527  PASS
src/socius_engine/orchestrator/validators.py      85.4251012145749     87.40601503759399  PASS
PASS: all 5 modules at or above recorded baseline
```

**Green gates (all from this worktree; provider keys unset for local suites):**
```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make coverage-ratchet
PASS: all 5 modules at or above recorded baseline   (writer.py 100.0 PASS; full output above)

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make test-fast
rc=0                                       (progress reaches 100%; Makefile's extra -q suppresses summary)
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
2133 passed, 1 skipped in 18.36s           (skip: named loopback-bind skip d87_demo_bridge:729)

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/tmp/audit-d91-shim \
    .venv/bin/python -m pytest tests/integration -o addopts="" -q -p no:cacheprovider
220 passed in 32.62s                       (D93 graph module 7/7; includes golden trace)

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/tmp/audit-d91-shim \
    .venv/bin/python -m pytest tests/concurrency -o addopts="" -q -p no:cacheprovider
6 passed in 3.74s

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make lint
All checks passed!
339 files already formatted

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make typecheck
Success: no issues found in 116 source files
Success: no issues found in 2 source files

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make test-prompts
PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make audit
audit: 0 fail, 0 warn, 12 info
INFO bench  stamped e76348461f19985268d9a00d43cacd1db78b6339; benchmark-neutral cleanup since (tests/imports/deletions) benchmarks/results/summary.csv
INFO bench  stamped e76348461f19985268d9a00d43cacd1db78b6339; benchmark-neutral cleanup since (tests/imports/deletions) benchmarks/results/ablations/summary.csv
```
*Environment note:* the role sandbox denies testcontainers' random host port/Reaper connect
(`PermissionError: [Errno 1]`); integration/concurrency were run sequentially against the
existing local Neo4j 5.26 test container (`bolt://localhost:7688`) through the out-of-repo
`/tmp/audit-d91-shim` (same environment constraint recorded by D91). No repo file was changed
by the shim. The two thesis link FAILs / DOCX WARN from the role prompt did not appear in this
worktree.

**Disclosed test updates (D93-D6):**
- `tests/unit/test_d93_speech_truth.py` (new, 11 tests) and
  `tests/integration/test_d93_speech_truth_graph.py` (new, 7 tests; renamed from
  `test_d93_speech_truth.py` to avoid the unit/integration basename collision when both are
  collected together — the rename surfaced when running the full integration suite).
- `tests/unit/test_queries.py` — recent-events target/visibility shape, shared harness reader,
  `agent_names` query, C15/15 checks.
- `tests/fixtures/d64/golden_trace_demo.json` — tick-10 digest moves from pre-gate `f66463bd…`
  → D93 `8fce20d6…` → final `59e8aa8f…` (last tick is the first ACTIVE prompt; prompt text
  changed by D93 and the neutral prompt example).
- `tests/unit/test_d63_contract_split.py` — prompt hash pins updated:
  `system_prompt 2103020b…→123699f8…`, `s2_contract_hint b68a4882…→43d8679a…`.
- `tests/unit/test_d57_clock_granularity.py` / `test_d73_identity_naming.py` — neutral prompt
  example `a:agent_0001 (Maja)`; D73 fixtures gain `CALLS` introductions to keep intentional
  named tests named, plus placeholder assertions and name-free summary expectations.
- Placeholder/name-free shape updates: `test_d38_render.py`, `test_d74_question_followthrough.py`,
  `test_d76_s2_contract.py`, `test_d79_s2_contract.py`, `test_d80_speech_naming.py`,
  `test_prompt_manifest.py`, `test_d20_repair.py` (SPEAK_TO field list + co-location),
  `test_d21_prompt_contract.py` (`introduces_as` key), `test_d50_dialogue.py` (fields),
  `test_d41_decision_contract.py` / `test_d70_conflict_retry.py` (co-located target fixture),
  `test_d36_tick.py` (`(do wszystkich)`), `test_d37_graph_units.py` (INV-16/C15),
  `test_d44_day_clock.py`/`test_d44_tick.py` (neutral talk title),
  `test_d49_movement.py`/`test_d51_improv_conditions.py`/`test_d83_writer_depth.py`
  (summary loses actor name), `test_d52_affordances_intent.py` (placeholder + CALLS fixtures),
  `test_d64_properties_orchestrator.py` (empty-dialogue fill semantics),
  `test_context_builder.py` (explicit CALLS claim), `test_x2_closeout.py` (absent target now
  placeholder).
- Integration updates: `test_consistency_check.py` (15 checks), `test_d35_witness.py` /
  `test_d46_stimulus.py` (witness sees `nieznajomy`, never the untold true name),
  `test_d38_relationships.py` (KRAW placeholder), `test_d44_planner.py` (neutral talk title),
  `test_d48_world_effects.py`/`test_d49_movement.py`/`test_d51_improv_conditions.py`/
  `test_d52_affordances_intent.py` (name-free summaries + placeholder affordance).

**Scope proof (`A7`).**
- Final branch diff vs `main` touches only: `src/socius_engine/**`, `tests/**`,
  `benchmarks/results/external/ab-d93-manifests/{base,new,eligibility}.json`,
  `benchmarks/results/external/d93-pair/{base,post}/{summary.json,trace.jsonl}`,
  re-stamped `benchmarks/results/{summary,ablations}/{summary.csv,summary.json}`,
  `docs/engineering/AUDIT_ANSWERS.md`, and `docs/engineering/AUDIT_REPORT.md` (the latter is
  the auditor's Round D93-R1 report commit `7754a91`; the implementer did not modify it).
- D93-R2 remediation commit delta (`git diff --name-only 7754a91..HEAD`): only
  `docs/engineering/AUDIT_ANSWERS.md`, `tests/unit/test_d83_writer_depth.py` and
  `tests/unit/test_d93_speech_truth.py` — additive unit tests plus evidence, no `src/` change.
- Forbidden/sensitive paths **empty**: no `examples/`, `world/`, `scenarios/`, `migrations/`,
  `automation/`, `.pi/`, `tools/`, `benchmarks/harness/`, `Makefile`, lockfiles, `README.md`,
  `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, thesis/DOCX; no new dependency.
- `bash automation/workflow/check-role-scope.sh implementer 7754a91` → `check-role-scope: OK
  (implementer, base=7754a91)` for the remediation delta. Running the same command with `main`
  as base now reports only `docs/engineering/AUDIT_REPORT.md` — the auditor's report commit
  `7754a91`, not an implementer edit; the implementer delta contains no other path outside
  the allowed list.
- `git merge main` was performed before the final test run and commit (`Already up to date`;
  branch contains current `main` `f38ea92`). No merge, push or `main` write by the implementer.

## Out of scope (unchanged)
D94 player-as-contactable-speaker (`player:alice` reply addressing/name resolution), third-party
name gossip, trust effects of introductions, `examples/**` GM UI, D95 dispatch/schema health
(TD-266/268/269/271/274), worldgen/fixture changes, multi-proposal S2, thesis/DOCX, D90, auth and
new dependencies.

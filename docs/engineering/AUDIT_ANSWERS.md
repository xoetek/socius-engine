# AUDIT_ANSWERS

Gate: D59
Round: D59-R1
Status: READY_FOR_AUDIT

Worktree: `.worktrees/d59-participant-mode`
Branch: `feature/d59-participant-mode`
Implementation commit: `d7f636c4471cb2cf6abfefaf33f0fa291cf4b9dc` (`D59: participant mode — Player identity, talk, possession, private speech, spectator`)
Main merged before final runs: `e6dfe60` (`git merge main` -> `Already up to date.`)
Mock re-stamp commit: `69ea197` (summary rows stamped `d7f636c4471cb2cf6abfefaf33f0fa291cf4b9dc`, `dirty=False`; only `commit`/`wall_s` moved)
Evidence commit: the branch tip containing this file

Subagents used (all `agentScope="both"`, `confirmProjectAgents=false`, same worktree): `impl-graph` implemented the graph/domain slice (`domain/{enums,models,ontology,writes}.py`, `graph/cypher/**`, `graph/writer.py`); `impl-docs` wrote the D59 section of `docs/engineering/API.md`. The lead implemented the api/orchestrator/session changes and all D59 tests, generated the manifest pair, ran the mock re-stamp, and ran all suites/lint/mypy/audit. No built-in `worker` or `tester` was used.

Environment notes:
- Integration/concurrency and the mock re-stamp used the environment-only `/private/tmp/d70-shim` (`PYTHONPATH`) pointing at the allowed-loopback Neo4j (`bolt://127.0.0.1:7688`, `neo4j`/`testpass`). No source/test/benchmark file depends on the shim. The shared loopback DB was reset with `reset_world` once before the final integration run because the mock benchmark leaves the last scenario graph behind; no repo change is involved.
- `make audit` on this worktree reports the documented DOCX-mtime `WARN`; the same `tools/audit_repo.py` run from `main` reports `0 fail, 0 warn, 9 info`, confirming the WARN is a worktree checkout-mtime artefact (not a D59 finding). No thesis link FAIL was present.

---

## A1 — Player identity and authority boundary

**Claim.** A `Player` is a frozen record `Player(player_id, agent_id)` derived from a D58 binding (`client_id` = player id, one client per agent / one agent per client), never an `:Entity:Agent` (`api/binding.py:38-50,162-177,416-424` in `api/engine.py`). `player_key_for(client_id)` produces a deterministic valid graph key (`player:<id>` for simple ids, otherwise slug+sha256 suffix) (`domain/ontology.py:98-112`). The human-speaker choice implemented is the allowed smallest non-Agent node: `:Entity:Player` (labels `Entity`+`Player`, `visibility='PUBLIC'`, label property `Player`) created by `T23_player_speak.cypher:7-10`, **never** `:Agent`; the bound agent supplies the location/witness anchor and the Player node is never rendered as an `AGENT a:...` line (`tests/integration/test_d59_participant.py:238` asserts no `AGENT a:player:alice` in the prompt and all `Agent` keys stay `{kael,barris,marta}`). `AgentKind.PLAYER` is documented inert/reserved and no live code gates on it (`domain/enums.py:71-75`). There is no admin/god path or direct client write; bindings still persist in the session manifest and validate/restore on rewind (existing D58 pins green). All invariants `C01..C14` are green after public/private player speech (`tests/integration/test_d59_participant.py:238,773`).

**Where.** `src/socius_engine/api/binding.py:38-50,162-177`; `src/socius_engine/api/engine.py:416-429`; `src/socius_engine/domain/enums.py:71-75`; `src/socius_engine/domain/ontology.py:98-112`; `src/socius_engine/graph/cypher/write/T23_player_speak.cypher:1-40`; `docs/engineering/API.md:407-419`.

**Tests.** `tests/unit/test_d59_participant.py:93` (`test_player_is_derived_from_binding_and_key_is_valid_deterministic`), `tests/integration/test_d59_participant.py:238` (`test_player_talk_event_witness_prompt_invariants_and_replay`).

## A2 — Talk: human dialogue event through the normal validator path

**Claim.** `await engine.submit_player_message(client_id, target_agent_id, message, *, private=False) -> PlayerReceipt` (`api/engine.py:484-607`) enforces the binding (`unbound_client`/`invalid_client_id`), validates the constructed `SpeakTo` through `GrammarValidator` + `SemanticValidator` against the bound agent snapshot (`orchestrator/turn.py:816-893`), and queues accepted input for the next tick boundary. At the boundary `_process_player_dialogues` commits a `ValidatedAction(kind='player_speak')` through `gatekeeper.commit_turn` -> `Writer`/`T23_player_speak.cypher` (`orchestrator/tick_engine.py:428-440,857-981`). The Event has `kind='dialogue'`, `actor_key=player_key_for(client_id)`, target as `listener`, `visibility='PUBLIC'` by default, co-located Agent witnesses snapshotted like agent speech (`T23_player_speak.cypher:5-40`), and `OCCURRED_AT` at the bound agent's tick-valid location. Deterministic `decision_id`/`context_id` (derived from session/tick/player/target/scope/message) and deterministic turn id/event key are recorded; the command is in `TickReport.commands` (digest-covered) and replay/re-commits via recorded `PlayerTurn` (`api/session.py:129-139,298-337,409-433`; rewind at `api/engine.py:1302`). The target sees a normal `ZDARZ t=<tick> player:...: "<message>"` line and is woken at that tick even from cooldown (`orchestrator/tick_engine.py:450-461,802-832`). Invalid payloads (empty, >1200, Cypher leak) and unbound clients return typed `rejected` receipts and write no Event/Player node; a submission during an in-flight tick returns `queued` with `target_tick = tick+1`, never applied mid-tick (`api/engine.py:427-429,1020-1062`).

**Where.** `src/socius_engine/api/engine.py:484-607,1020-1062`; `src/socius_engine/orchestrator/turn.py:816-893`; `src/socius_engine/orchestrator/tick_engine.py:428-461,802-981`; `src/socius_engine/graph/cypher/write/T23_player_speak.cypher:1-40`; `src/socius_engine/graph/writer.py:380-463,812-813`; `docs/engineering/API.md:420-435`.

**Tests.** `tests/integration/test_d59_participant.py:238` (`test_player_talk_event_witness_prompt_invariants_and_replay`: Event actor/listener/witness roles, Player node labels, prompt line, consistency, replay equality), `:358` (`test_talk_rejected_payloads_and_unbound_do_not_write`), `:411` (`test_talk_wakes_cooled_target_and_inflight_submissions_queue`). Unit deterministic ids/model checks in `tests/unit/test_d59_participant.py`.

## A3 — Possession: same validator/gatekeeper path, replaces S1

**Claim.** `await engine.submit_player_action(client_id, action, *, agent_id=None, private=False) -> PlayerReceipt` (`api/engine.py:609-796`) accepts the existing `AgentAction` union (or mapping; schema errors are typed `E_SCHEMA_*`), enforces the binding (`unbound_client`, `binding_mismatch`), validates through the full `GrammarValidator` + intent resolver + `SemanticValidator` chain (`orchestrator/turn.py:732-813`), and commits at the boundary through `gatekeeper.commit_turn` -> Writer with the ordinary static templates/guards (`orchestrator/tick_engine.py:983-1151`). It is **not** the validator-skipping `recorded_decisions` path; live and replay both revalidate. Possession uses distinct constants `PLAYER_TURN_NAMESPACE = 'player'` and `PLAYER_LEASE_OWNER = 'player-worker'` (`orchestrator/gatekeeper.py:77-79`) so its deterministic turn id (`session:player:tick:agent`) cannot collide with S1; `decision_id`/`context_id` are deterministic, the turn report and command are digest-covered, and replay re-commits from `PlayerTurn`s. An accepted player action replaces the bound agent's S1 turn for that tick: the batched/serial turn loops skip that agent (`tick_engine.py:565-575` skip, `:600-610,625-639` assemble player result), the inference backend is not called for it (`inference_attempts=0`), and with no submission the agent turns normally. A second pending action for the same agent/tick is rejected `pending_conflict`. Refusals return the validator code and write nothing: co-location (`PAY_GOLD` to non-co-located marta -> `E_NOT_CO_LOCATED`), self-target (`SPEAK_TO` self -> `E_SELF_TARGET`), unknown node (`MOVE_TO l:nowhere` -> `E_REF_UNKNOWN_NODE`), unmet task condition (`COMPLETE_TASK SUCCESS` for `t_seed_herbs` -> `E_TASK_REQUIREMENT_UNMET`), and in-transit (`E_IN_TRANSIT`). Because it is the same `SemanticValidator`, an action the agent could not take is refused with the same code.

**Where.** `src/socius_engine/api/engine.py:609-796`; `src/socius_engine/orchestrator/turn.py:732-813`; `src/socius_engine/orchestrator/gatekeeper.py:77-79,108-124,148-211,427-532`; `src/socius_engine/orchestrator/tick_engine.py:565-575,600-672,983-1151`; `src/socius_engine/orchestrator/validators.py:557-613`; `docs/engineering/API.md:436-453`.

**Tests.** `tests/integration/test_d59_participant.py:510` (`test_possession_actions_replace_s1_turn_with_several_action_types`: WAIT, SPEAK_TO, BEGIN_TASK, MOVE_TO; no model call for bound agent; normal model turn when no submission; in-transit refusal; `pending_conflict`), `:661` (`test_possession_validator_refusals_writes_nothing_and_matches_agent_refusal`: co-location/self-target/unknown/condition refusals leave graph untouched, task stays `in_progress`). `tests/unit/test_d59_participant.py:253` covers unbound/wrong-agent/schema/private-non-SpeakTo rejections.

## A4 — Private speech (opt-in, witness-suppressed) and leak audit

**Claim.** `Visibility.PRIVATE` is a new enum member (`domain/enums.py:43-50`); both `EntityBase` and `Event` model guards require `owner_id` for `PRIVATE` (`domain/models.py:77-80,190-193`) and C12 now flags `PRIVATE` missing `owner_id` (`graph/cypher/checks/C12_visibility_null.cypher:1-9`). `private=True` on `submit_player_message`/`submit_player_action` SPEAK_TO writes `visibility='PRIVATE'`, `owner_id=listener` via `T23_player_speak.cypher:12-15` (player dialogue) or `T2_speak.cypher:8-12` + gatekeeper params (`orchestrator/gatekeeper.py:201-211`), and suppresses witness MERGEs (`$private = false` in `T2_speak.cypher:28-34` and `T23_player_speak.cypher:30-39`). The next-tick `AGENT_SPEECH` stimulus is built from `event_participants` so private speech has only the listener as target (`trigger` `_ingest_speech_stimuli`, `tick_engine.py:1515-1622`), verified in the integration test (`freeze(1)` yields one stimulus with `target_ids=("barris",)` for both player talk and possession speech). Third-party retrieval cannot reach the Event: Event access is participation-gated, and the retrieval outer visibility predicate now admits `PRIVATE` only for `owner_id = $agent_key` (`ego_vis_d1.cypher:16`, `ego_vis_d2.cypher:12,39`, `ego_vis_d3.cypher:12,39,66`); `ContextBuilder._admission_map` admits `PRIVATE` to its owner (`context_builder.py:306,399`). Tests prove non-participants' slices/prompts never contain the private Event/line, listener prompt does, and no witness edges exist; public speech still snapshots co-located witnesses unchanged (existing D35/D46 pins plus the public assertion in `test_private_speech...`). **Leak-point audit (as required):** `event_participants` stimulus — closed (listener only); `context_builder._admission_map` — closed for third parties (owner-only); `recent_events.cypher` — participation-gated (closed); `TickReport.external_events[*].payload.summary` — not used by player speech (no leak); `TickReport.commands[*].action.dialogue` and `socius view`/JSONL trace — intentionally retained as the authoritative host/GM trace and **disclosed** in `A7` and `docs/engineering/API.md:454-465`.

**Where.** `src/socius_engine/domain/enums.py:43-50`; `src/socius_engine/domain/models.py:77-80,190-193`; `src/socius_engine/graph/cypher/checks/C12_visibility_null.cypher:1-9`; `src/socius_engine/graph/cypher/write/T2_speak.cypher:8-34`; `src/socius_engine/graph/cypher/write/T23_player_speak.cypher:12-39`; `src/socius_engine/graph/cypher/read/ego_vis_d{1,2,3}.cypher`; `src/socius_engine/orchestrator/context_builder.py:306,399`; `src/socius_engine/graph/writer.py:358-377`; `docs/engineering/API.md:454-465`.

**Tests.** `tests/unit/test_d59_participant.py:127` (`test_private_visibility_model_guard_requires_owner_id`), `tests/integration/test_d59_participant.py:773` (`test_private_speech_suppresses_witnesses_stimulus_and_third_party_visibility`: private talk + private possession, no witness edges, listener-only stimulus, third-party prompt exclusion, C12 corruption detection + clean graph, host trace disclosure, public witness unchanged). Existing `tests/integration/test_d35_witness.py` and `tests/integration/test_d46_stimulus.py` stay green.

## A5 — Spectator: read-only via D58 view

**Claim.** A spectator is an unbound client: `player_for_client` is `None`, `submit_player_message`/`submit_player_action` return typed `rejected` with `unbound_client`, and no write path exists from a client except the D54/D58 `submit_external_event` ingress with receipts (`api/engine.py:431-482,484-500,609-640`). The spectator reads the session trace through `TraceView`/`socius view`; the trace is the full authoritative host record, so private command content is visible there (disclosed in `A7` and `docs/engineering/API.md:466-474`). There is no filtered/redacted spectator projection (parked) and no possession without binding.

**Where.** `src/socius_engine/api/engine.py:431-482,484-500,609-640`; `docs/engineering/API.md:466-474`.

**Tests.** `tests/integration/test_d59_participant.py:931` (`test_spectator_reads_full_trace_but_has_no_participant_write_path`: unbound talk/action refused; D58 ingress still receipted; `TraceView` reads ticks and shows the private command line; `world_state` snapshot). Existing D58 `TraceView` pins green.

## A6 — Default-preserving manifest pair, eligibility, mock re-stamp

**Claim.** No agent prompt text, `AgentDecision` schema, structured hint, repair text, fixture or budget changed. The V1 prompt manifest (`--s2`) is byte-identical between baseline and implementation: both SHA-256 `4cac7b21e525c33e6b9266d4ef64735b85c34997850fc6b495910cae4da72222`; canonical manifest hash `71c0f40a246eae8506becf74122d3e061531e6a9ce2cbe6d1a3f91f6c11fc39a`; `eligibility.json` SHA-256 `baafc88402ccbd779224220bc2c7cb41259f5fe3ebcbcbb2708a7f4cdf681980` has `changed_hashes: []`, `changed_fields: []`, `pair_required: false`, `verdict: "mock_restamp"` (`activation_count: 2`). No provider pair is claimed or needed.

Mock summaries were re-stamped at implementation commit `d7f636c4471cb2cf6abfefaf33f0fa291cf4b9dc` with `dirty=False` on all 30 + 40 rows. A parser diff against the previous stamp shows every moved field across all CSV/JSON rows is exactly `commit` and `wall_s`; no metric value moved.

**Where.** `benchmarks/results/external/ab-d59-manifests/{base,new,eligibility}.json`; `benchmarks/results/summary.{csv,json}`; `benchmarks/results/ablations/summary.{csv,json}`.

**Commands + output.**
```text
$ .venv/bin/python tools/prompt_manifest.py manifest --s2 --out benchmarks/results/external/ab-d59-manifests/new.json
$ .venv/bin/python tools/prompt_manifest.py eligibility \
    --base benchmarks/results/external/ab-d59-manifests/base.json \
    --new benchmarks/results/external/ab-d59-manifests/new.json \
    --activation-count 2 --out benchmarks/results/external/ab-d59-manifests/eligibility.json
# verdict "mock_restamp"; hashes_equal true; changed_hashes []
$ sha256sum benchmarks/results/external/ab-d59-manifests/*.json
4cac7b21... base.json
4cac7b21... new.json
baafc884... eligibility.json

# at clean commit d7f636c (environment-only Neo4j shim):
$ PYTHONPATH=/private/tmp/d70-shim .venv/bin/socius bench --scenarios demo \
    --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 --out benchmarks/results
bench complete 30 runs → benchmarks/results/summary.csv
$ PYTHONPATH=/private/tmp/d70-shim .venv/bin/socius bench --scenarios demo \
    --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 \
    --ablations activation,batching,grammar --out benchmarks/results/ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv
# parser verification: moved fields = ['commit','wall_s'] only; commit d7f636c...; dirty False
```

## A7 — Honest reading (claimed and not claimed)

**Claim.** D59 makes a human a bound participant: (1) `Player` is a binding record, never an Agent or special LLM actor; (2) talk is a real validated dialogue `:Event` with a deterministic `:Entity:Player` actor key, target listener, public witnesses by default, target woken at the drained tick and rendered as `ZDARZ`; (3) possession runs the same validator/gatekeeper/Writer path under `player`/`player-worker`, replaces the bound agent's S1 turn for that tick, has typed accepted/rejected receipts, deterministic ids, digest-covered commands/reports and replay re-commit; (4) private speech is opt-in `PRIVATE` with owner listener, no witnesses, listener-only next-tick stimulus and third-party retrieval exclusion; (5) spectators are unbound read-only `TraceView` readers; (6) input is queued and drained at the next tick boundary.

**What it is not / disclosure.** No in-flight tick interrupt or cancellable inference (input arriving mid-tick returns `queued` for `tick+1`, never interrupts); no filtered/redacted spectator projection — the trace is the authoritative host/GM evidence and **private line content is visible in `TickReport.commands[*].action.dialogue`, `socius view`, and the JSONL trace** (host/GM trust level, D58-D1 in-process); no god mode/admin actions/direct graph writes; no prompt text or `AgentDecision` schema change; no change to the agent-to-agent witness model or default profile/digests; no D7 conversation threads or D60 geometry. `AgentKind.PLAYER` is inert/reserved. Human talk may address any existing Agent (existence checked via the graph read and added to the validation snapshot only) and is anchored to the bound agent's location/witness set; the bound agent is a co-located witness unless it is the target. Public speech is default and unchanged.

## A8 — Scope boundary

**Claim.** The diff vs `main` is confined to `ImplementerWrite` paths: `src/socius_engine/{api,domain,graph,orchestrator}`, `tests/unit|integration/test_d59_participant.py`, `docs/engineering/{API.md,AUDIT_ANSWERS.md}`, and `benchmarks/results/{summary.*,ablations/summary.*,external/ab-d59-manifests/*}`. No `TASKS.md`/`BACKLOG.md`/`AUDIT_REPORT.md`/`TECH_DEBT.md`/`README.md`/`world/**`/DOCX/`tools/**`/`automation/**`/`Makefile` edit; no new dependency; no D60/parked scope. **Command/output:** `automation/workflow/check-role-scope.sh implementer main` -> `check-role-scope: OK (implementer, base=main)`.

## A9 — Digest / back-compat

**Claim.** With no player input submitted, default profiles and digests are unchanged: the public T2 speech path still uses `visibility='PUBLIC'`, `owner_id=None`, `private=False` and the same witness logic; the new `TickReport.player_outcomes` is digest-excluded (`domain/decision.py:459,565`), `TickReport` default construction is unchanged apart from an empty additive field; `TickReport` digest equality with/without a player receipt is pinned (`tests/unit/test_d59_participant.py:158`). Existing pins stay green: `tests/unit/test_d54_recorded_ingress.py`, `tests/unit/test_d55_interactive_profile.py`, `tests/unit/test_d58_multi_client.py`, `tests/integration/test_d35_witness.py`, `tests/integration/test_d46_stimulus.py`, `tests/integration/test_retrieval.py`, `tests/integration/test_consistency_check.py`, `tests/unit/test_context_builder.py`, `tests/unit/test_serializer.py`, and all suites below. What moved and why: `TickReport.player_outcomes` (additive, digest-excluded diagnostics); `PlayerReceipt`/`PlayerTurn`/`Player`/`player_key_for` exports; session bundle decisions lines gain additive `player_turns` (old rows parse with empty default; `api/session.py:129-139,335,409-433`); `Visibility.PRIVATE` + model/C12/retrieval/admission support; T2 private params with public-default normalization; new T23 template/writer kind; mock summary re-stamp (only `commit`/`wall_s` moved, manifest pair identical).

## A10 — Tech-debt observations (not fixed in gate)

- Pending player inputs (like D58 pending host ingress) live only in the bounded in-memory queue until drained; a process crash before the tick loses queued-not-ticked input. Accepted/ticked turns are durable in trace/session bundles.
- `Player` graph nodes are minimal `:Entity:Player` records with no dedicated retrieval relation/rendering (the current retrieval never surfaces them as `AGENT`; only `T23_player_speak` creates them). A future presence/contact model could attach richer Player metadata.
- Player submission validation runs at submission and is re-run at the tick boundary; an accepted submission can still be refused at the boundary if state changed during an in-flight tick (the final typed outcome is on `TickReport.player_outcomes`, while the submission receipt was `accepted`/`queued`). This two-phase receipt shape is documented.
- Private speech content stays in the authoritative trace by design (disclosed); a filtered spectator projection is parked, as is any redaction layer.
- `tests/integration/test_d59_participant.py` uses environment-only loopback shim + pre-reset for real Neo4j; no CI change was made.

---

## No-regression suites, lint, types, audit, pins

```text
$ .venv/bin/ruff check .
All checks passed!
$ .venv/bin/ruff format --check .
269 files already formatted
$ MYPY_CACHE_DIR=/tmp/d59-mypy .venv/bin/mypy --strict src/socius_engine
Success: no issues found in 96 source files
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1334 passed in 5.67s
$ PYTHONPATH=/private/tmp/d70-shim .venv/bin/python -m pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider
195 passed in 28.63s
$ make audit
audit: 0 fail, 1 warn, 9 info   # WARN = documented DOCX checkout-mtime artefact; main audits 0 fail, 0 warn, 9 info; both bench rows stamped d7f636c; only docs/artefacts changed since
$ automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)
```

**Pins kept green:** all tests above, including D54/D55/D58 ingress/session pins, D35 witness, D46 stimulus/visibility/ambient, retrieval, consistency, context_builder, serializer, replay/view, and determinism e2e. Final integration run was preceded by an environment-only `reset_world` on the shared loopback Neo4j because the mock benchmark leaves the last scenario graph; the suite then reports `195 passed`.

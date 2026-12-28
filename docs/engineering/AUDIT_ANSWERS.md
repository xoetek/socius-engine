# AUDIT_ANSWERS

Gate: D94
Round: D94-R1
Status: READY_FOR_AUDIT

Implementer handoff for **D94** (player as a distinct, contactable speaker — owner option B),
worktree `.worktrees/d94-player-speaker`, branch `feature/d94-player-speaker`, contract root
`main` (`Gate: D94`, `Lifecycle: implementing`, `ImplementerWrite: benchmarks/results`),
baseline `main` `e0e5c12` (D93 + cleanup-D93 merged).

**Subagents used.**
- Implementation (first implementer session, commit `3067aaf`): `impl-graph`,
  `impl-simulation`, `impl-orchestrator`, `impl-docs`, all dispatched with
  `agentScope="both"`, `confirmProjectAgents=false` (trusted repo). File scope reviewed by the
  lead; no built-in `worker`/`tester` used.
- Completion / evidence pass (this resumed implementer session): **no subagent dispatched** —
  no source edit was needed; the remaining work was the recorded pair, mock re-stamp/manifest
  verification, deterministic feature-firing samples, the green-gate runs and this evidence
  file. All commands were run by the lead in this worktree.

**Implementation commits on the branch.**
- `3067aaf` — `feat(D94): player as a distinct, contactable speaker (option B)` (all `src/`,
  `tests/`, `docs/engineering/API.md`, small `examples/` label edits).
- `39d5b3e` — conductor main sync (merge of `main` `c8698f6`; docs only).
- This commit — recorded KEEP pair (`benchmarks/results/external/d94-pair/**`), manifest pair
  (`benchmarks/results/external/ab-d94-manifests/**`), mock re-stamp
  (`benchmarks/results/{summary,ablations/summary}.{csv,json}`) and this evidence file.

**Handoff state / main sync.** `main` advanced after the last conductor sync with two
docs-only commits (`cb40e16`, `8b9bafa`, `8990a45` — `docs/engineering/BACKLOG.md` and
`docs/engineering/TECH_DEBT.md` only; `git diff --name-status HEAD...main` →
`M docs/engineering/BACKLOG.md`, `M docs/engineering/TECH_DEBT.md`). `git merge main` was
attempted from the implementer sandbox and refused by the role write policy:

```
$ git -C .worktrees/d94-player-speaker merge main
error: unable to unlink old 'docs/engineering/BACKLOG.md': Operation not permitted
error: unable to unlink old 'docs/engineering/TECH_DEBT.md': Operation not permitted
Merge with strategy ort failed.
```

Those are architect-owned paths the implementer sandbox must not write, so the merge cannot be
performed in-role. The conductor's `main_sync` before the auditor step merges `main`
(no path overlap with this branch: this branch touches no `BACKLOG.md`/`TECH_DEBT.md`). The
auditor should verify `Contains main: yes` after that sync. No `src/`, `tests/`,
`benchmarks/harness/`, `benchmarks/results/` or contract file differs on `main` vs this
branch's base (`e0e5c12`..`main` is docs only), so none of the evidence below is affected.

No `world/**`, `scenarios/**`, `migrations/**`, `automation/**`, `tools/**`,
`benchmarks/harness/**`, `Makefile`, `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`,
thesis or DOCX was edited. `tools/prompt_manifest.py` and
`benchmarks/harness/ab_external.py`/`metrics.py` were **not** edited (see A3/A7).
No new dependency. `docs/engineering/AUDIT_REPORT.md` was not edited.

---

## A1 — named participant (D94-D2)

| Claim | Evidence |
|---|---|
| Player refs render as `player:<id> (<claim\|nieznajomy>)` with the key intact; an accidental `a:` handle is stripped; never `a:player:*` | `src/socius_engine/orchestrator/context_builder.py:670-688` (`_agent_ref`, `is_player_key` branch), `src/socius_engine/orchestrator/context_builder.py:732-743` (`_edge_endpoint`), `:841-866` (`_display_ref`); test `tests/unit/test_d94_player_speaker.py:100` (`ContextBuilder._agent_ref("a:player:alice", "Maja") == "player:alice (Maja)"`) |
| A Player node in the slice renders with its own `GRACZ <ref>\|d=<depth>` line, never an `AGENT …` line and never its true `name` prop | `context_builder.py:914-920` (`GRACZ {_agent_ref(...lookup_agent_name...)}`), `context_builder.py:552-601` (`_observer_name_map` joins Player keys but reads only the observer's `CALLS` claim/placeholder); `tests/unit/test_d94_player_speaker.py:100` asserts `not any(line.startswith("AGENT ") and "player:alice" in line …)` and `"Alicja"/"Prawdziwa" not in claimed.text/unknown.text` |
| True-name redaction covers Player nodes too (no leak through free text) | `context_builder.py:604-668` (`_redactor` adds `node.label in {"Agent","Player"}` true names → observer display/placeholder); `tests/unit/test_d94_player_speaker.py:100` (summary contains the true name and is redacted) |
| Player introductions reuse D93-D4: `submit_player_message(..., introduces_as=...)` (optional 1..40 validated) | `src/socius_engine/api/engine.py:478-503` (signature + `extra_parts` only when set), `src/socius_engine/orchestrator/turn_player.py:279-318` (`introduces_as` carried into the `SPEAK_TO` action payload), `src/socius_engine/orchestrator/tick_player.py:123,169-185` (adds `player_introduce` write action in the same turn commit); validation: `tests/unit/test_d94_player_speaker.py:176` (41 chars / blank / non-string rejected; Cypher tokens → `E_CYPHER_LEAK`) |
| Per-observer `CALLS` claims (observer Agent → Player) for listener + witnesses only, `evidence_event_id` = the speech Event; re-intro supersedes in place | `src/socius_engine/graph/cypher/write/T27_player_introduce.cypher:1-15` (`PARTICIPATED_IN` role in `['listener','witness']`, `MERGE (o)-[r:CALLS]->(pl)`, `ON MATCH` bumps version), `src/socius_engine/domain/writes.py:29`, `src/socius_engine/graph/writer.py:41,598-624,955-956`; unit query contract `tests/unit/test_d94_graph_contracts.py:101`; real-graph `tests/integration/test_d94_player_speaker_graph.py:321` (`…claims_to_player_for_listener_and_witnesses_only`) |
| C15/INV-16 accepts `:Player` as a `CALLS` target (observer stays `Agent`) | `src/socius_engine/graph/cypher/checks/C15_calls_integrity.cypher:1-4` (`NOT (t:Agent OR t:Player)`), `src/socius_engine/domain/invariants.py:126-134` (INV-16 text); `tests/unit/test_d94_graph_contracts.py:139` (`test_c15_and_inv16_accept_player_as_calls_target_only`); real-graph consistency run is green (`consistency_ok: true` in the sample below, `ConsistencyChecker` assertion in `tests/integration/test_d94_player_speaker_graph.py:566`) |
| Player nodes readable from the graph for the prompt path (static, parameterized) | `src/socius_engine/graph/cypher/read/player_nodes.cypher:1-5`, `src/socius_engine/graph/repository.py:144-153` (`player_nodes`), `src/socius_engine/orchestrator/turn_player.py:52-121` (`_with_player_nodes` adds observed Player nodes read-only); `tests/unit/test_d94_graph_contracts.py:130,282` |
| Pinned prompt clause (one line) | `src/socius_engine/domain/prompts_pl.py:48-51` (`SYSTEM_PROMPT`: human participant `player:...`, name only via `introduces_as`, trust/aff neutral) and `:62-63,86-87` (`STRUCTURED_HINT_TEXT`: `target_agent_id":"a:...|player:...`, neutral for `KNOWS`); `tests/unit/test_d94_player_speaker.py:394`; post prompt sidecar: **672/672 S1 prompts** carry the clause (14 S2 narrator prompts use the S2 system prompt, not `SYSTEM_PROMPT`), **0** `a:player:` occurrences |

## A2 — addressable listener (D94-D3)

| Claim | Evidence |
|---|---|
| `SPEAK_TO.target_agent_id` accepts an existing `:Entity:Player`; `PAY_GOLD` stays Agent-only | `src/socius_engine/orchestrator/validators.py:873-889` (`_reference_fields`: `SPEAK_TO → ("Agent","Player")`, `PAY_GOLD → ("Agent",)`), `:641-672` (label membership check, "expected a Agent or Player node"); non-existent `player:ghost` → typed refusal; co-location via bound agent: `validators.py:235-244` (`_location_of` follows `bound_agent_key`), `:695-710` (`E_TARGET_LEFT` at `:699-706`); unit `tests/unit/test_d94_player_speaker.py:228` (co-located ok, elsewhere `E_TARGET_LEFT` on `/action/target_agent_id`, ghost `E_REF_UNKNOWN_NODE`) |
| `T2_speak` MATCHes an existing Agent or Player listener — never `MERGE`s a phantom Agent | `src/socius_engine/graph/cypher/write/T2_speak.cypher:1-35` (`OPTIONAL MATCH (t:Entity {key: target_key}) WHERE t:Agent OR t:Player`, `FOREACH` only when `t IS NOT NULL`); unit `tests/unit/test_d94_graph_contracts.py:61`; real graph `tests/integration/test_d94_player_speaker_graph.py:467` (`…commits_colocated_and_refuses_when_bound_agent_leaves`, asserts `MATCH (a:Agent {key:'player:alice'}) count == 0`, listener edge written, refusal after the bound agent moves) |
| Player location follows the bound agent's open `LOCATED_IN` (`bound_agent_key` stamped/refreshed by `T23_player_speak`); commit-time guard `T26` resolves a Player through the bound agent | `src/socius_engine/graph/cypher/write/T23_player_speak.cypher:1-15` (`p.bound_agent_key` on create/match), `src/socius_engine/graph/cypher/read/T26_speak_target_present.cypher:1-22` (`OPTIONAL MATCH (b:Entity:Agent {key: t.bound_agent_key})-[bl:LOCATED_IN]->(loc)`); unit `tests/unit/test_d94_graph_contracts.py:48,84`; real graph `tests/integration/test_d94_player_speaker_graph.py:467` |
| Public speech to a Player only; private speech addressed to a Player is parked (D94-D9) | `docs/engineering/API.md:543-544,603-604`; no private-player code path added |

## A3 — reply/question closure both ways + harness metrics (D94-D4)

| Claim | Evidence |
|---|---|
| `recent_events` collects Player listener/target rows so the S1 path sees them | `src/socius_engine/graph/cypher/read/recent_events.cypher:1-14` (`OPTIONAL MATCH (t:Entity)-[p:PARTICIPATED_IN]->(e) WHERE (t:Agent OR t:Player) AND p.role IN ['listener','target']`); unit `tests/unit/test_d94_graph_contracts.py:119` |
| A player question surfaces in the listener's `PYTANIA` and closes when the agent's later `SPEAK_TO` targets `player:alice`; a witness to a player→agent question addressed to someone else sees none | `context_builder.py:1127-1199` (`_question_lines` predicate uses speaker/addressee keys, unchanged logic now works with `player:*` rows); unit `tests/unit/test_d94_player_speaker.py:296` (placeholder `PYTANIE od player:alice (nieznajomy) …`, closed after reply, witness sees none); real graph `tests/integration/test_d94_player_speaker_graph.py:566` (barris tick-1 prompt carries `PYTANIE od player:alice (Alicja) …`, tick-2 prompt no longer carries it; sample below: `barris_tick1_pytania` non-empty, `barris_tick2_pytania: []`, `player_question_closed_by_reply: true`) |
| Same-tick selective closure: a reply to `player:alice` closes only the player's question, an agent's question stays open | `tests/unit/test_d94_player_speaker.py:341` |
| A question asked by the player to the listener is counted by the harness metrics; `answered_any`/`answered_lexical` count `:Player` targets like Agent targets | **no harness line was changed**: `benchmarks/harness/metrics.py:746-774` (`utterances_from_reports` strips only the `a:` handle; `player:alice` stays intact as speaker/addressee) and `:1133-1218` (`answerhood_from_reports` compares `candidate.speaker == question.addressee` / `candidate.addressee == question.speaker`); pinned by `tests/unit/test_d94_player_speaker.py:410` (`test_answerhood_metrics_count_player_target_questions_and_replies`: player question → `barris` reply to `player:alice` counts `answered_any=1`, `answered_lexical=1`; reply to `a:kael` counts 0/0) |
| Question candidates addressed to an agent from `player:alice` still work | `tests/integration/test_d94_player_speaker_graph.py:566` (player → `barris` question) and `tests/unit/test_d94_player_speaker.py:296,341` |

## A4 — trust-neutral, same-tick attribution, labels (D94-D5/D6, TD-273)

| Claim | Evidence |
|---|---|
| Human speech does not move `KNOWS`: no `relation_note` for a Player listener/actor, no `KNOWS` edge to a `:Player` | `src/socius_engine/orchestrator/gatekeeper.py:248-257` (returns only the `speak` action when the listener is a Player key/`Player` node), D91-D5.2 stays Agent↔Agent; unit `tests/unit/test_d94_player_speaker.py:266` (player listener → `["speak"]`; agent listener → `["speak","relation_note"]`); real graph `tests/integration/test_d94_player_speaker_graph.py:714`; deterministic sample below (public+private player speech: `KNOWS` edges 2 → 2, versions `[1,1]` → `[1,1]`, 0 edges to Player) |
| Trust-neutral is a recorded design decision, documented | `docs/engineering/API.md:612-617`; prompt clause `src/socius_engine/domain/prompts_pl.py:49-51,86-87`; `tests/unit/test_d94_player_speaker.py:394` |
| Same-tick player talk + bound-agent S1 turn: two distinct Actors/Events in a deterministic order (player command first), the player utterance does not suppress the agent's S1 turn; a reply links to the right asker | `src/socius_engine/orchestrator/tick_engine.py:585-670` (player results appended to `reports`/`commands` beside the bound agent's S1 result; no suppression), `src/socius_engine/orchestrator/tick_player.py:123-200`; real graph `tests/integration/test_d94_player_speaker_graph.py:566` (tick 0: `report0.commands` carries the player command AND one `kael` `SPEAK_TO`; two dialogue events at tick 0 with actors `["kael","player:alice"]`; listener prompt shows `player:alice (Alicja) -> a:barris` and `a:kael (nieznajomy) -> a:barris`); sample below (`same_tick_player_and_agent_speeches_tick0: 2`, `tick0_dialogue_event_actors: ["kael","player:alice"]`) |
| Society speaker chart and town2d label show `you (alice)`, never the raw key | `examples/bridge/server.py:991-997,1372` (`_speaker_label`, `by_speaker`), `examples/society/index.html:479-489,1668` (`playerActorLabel`), `examples/town2d/index.html:672-673` (`actionTargetDisplay` → `actorName`); `tests/unit/test_d92_demo_truth.py:1273` (`society["speech"]["by_speaker"] == {"agent_0000": 1, "you (alice)": 1}`, society chart texts contain `you (alice)` and not `player:alice`, town2d `actionTargetDisplay("player:alice") == "you (alice)"`) |

## A5 — dispatch (D94-D7, TD-265)

| Claim | Evidence |
|---|---|
| Non-`Agent` (`player:*`) commands are excluded from `adapter.apply_actions` but stay in `TickReport.commands` (digest/replay-covered) | `src/socius_engine/orchestrator/tick_engine.py:649-663` (`dispatch_commands = [c for c in commands if not is_player_key(c.agent_id)]`); real graph `tests/integration/test_d94_player_speaker_graph.py:566` (`player_commands == [SPEAK_TO]` in `report0.commands`, `dispatch_failures == 0`, `adapter_failures == ()`, `degraded is False`, `status == "COMMIT"`); sample below (`player_dialogue_ticks: 1`, `dispatch_failures_by_tick: [0,0,0]`, `degraded_by_tick: [false,false,false]`) |
| Per-command fault isolation: one bad command cannot void the batch | `src/socius_engine/simulation/adapter.py:139-155` (`AdapterCommandFailures`), `:244-276` (`apply_actions` dispatches one fresh command at a time; partial → `AdapterCommandFailures(failures, applied_ids)`, all-failed → original exception, all-ok → ordered ids); `src/socius_engine/orchestrator/tick_engine.py:199-232` (`_dispatch_actions` unpacks `AdapterCommandFailures` into one typed failure per rejected command, counts `len(exc.failures)`); exports `src/socius_engine/simulation/__init__.py:10,40`; unit `tests/unit/test_d94_adapter_isolation.py:29,62,77,87,120,148,180,210` and `tests/unit/test_d94_player_speaker.py:489` (`_bad` command isolated, good command applied, `dispatch_failures == 1`, typed `ValueError` failure, tick still `COMMIT`) |
| Replay/digest unchanged when no player input is present | `docs/engineering/API.md:626-634`; existing digests green: `tests/unit/test_d59_participant.py:158` (`test_tick_digest_excludes_player_receipts_and_keeps_default_digest`), `tests/unit/test_d62_tick_truth.py:273` (`test_replay_tick_digest_equals_live_tick_digest`), both in the green unit run; base-vs-post digest probe below (identical digests and idempotency keys on base `e0e5c12` and post); `introduces_as=None` leaves the deterministic decision/context id inputs unchanged (`api/engine.py:502-524`, `extra_parts == ()`); mock re-stamp changed 0 non-stamp fields |

**Base-vs-post no-player-input digest probe** (throwaway script `/tmp/d94_digest_check.py`,
identical deterministic scripted `WAIT` ticks on `TickEngine` + `ScriptedAdapter`, no Neo4j):

```
tick 0 digest 5d1e35e5c7709ba247700e0c86e50b8d637a7999e240c0961996cca76778c96f
       kael   idempotency 0a2c5b68a82ec6a383acdbe79c448a03c3f4eeeaf5a0fdf6b0a42148de5e07d6
       barris idempotency 9d3bd29c77d8b0e2c1a4c7fb21996c65e8f617aaaea1d2c4f334fc2c8f037796
tick 1 digest 6d5eef902b7164160594bf56c7568b9f32fa5c15242faa85d2e96ec4d8807684
       barris idempotency 3803cfe8216a72622ab12d6cb8c8b1ba60810f591eb9e32dc9b28ef4eff8d05d
       kael   idempotency cae55638176921111cbbdd198ad3dc64a9134f2a39b9c9bb84947831d9192650
$ diff /tmp/d94-digest-base.json /tmp/d94-digest-post.json   # base e0e5c12 src vs post worktree src
IDENTICAL
```

## A6 — docs / API / updated tests / prompt clause (D94-D8)

- `docs/engineering/API.md` diff (`git diff main...HEAD -- docs/engineering/API.md`): new
  `### D94 extensions: the player as a named, addressable speaker (D94-D2..D94-D8)`
  (`API.md:575-641`) and `### D94 compatibility` (`API.md:643-660`): named speaker rendering,
  `introduces_as` + `T27` claims + C15, addressable listener / bound-agent co-location /
  `T2` MATCH / `T26` / parked private-to-Player, `PYTANIA` closure both ways + harness metrics,
  trust-neutral rule (D94-D5, closes TD-270), same-tick attribution + `you (alice)` labels,
  dispatch contract (D94-D7, TD-265), prompt clause + manifest `pair_required`. D59-D1 unchanged,
  D59-D2 extended; the old "Compatibility / no prompt change" paragraph is replaced (disclosed).
- **Prompt clause diff**: `src/socius_engine/domain/prompts_pl.py:48-51` (`SYSTEM_PROMPT`: one
  sentence about a human participant `player:...` whose name is learned only via
  `SPEAK_TO.introduces_as`, and that a human's words do not change the agent's recorded `KNOWS`
  trust/affection) and `:62-63,86-87` (`STRUCTURED_HINT_TEXT`: `SPEAK_TO.target_agent_id` now
  `a:...|player:...`, plus a short human-participant/trust-neutral line).
- **Pinned prompt hashes updated** (`tests/unit/test_d63_contract_split.py:111-119`):
  `system_prompt` `123699f8…` → `c5e3385e…`; `structured_hint_json_object` `b0f7b9d4…` →
  `a2bcaf41…` (the other three hashes unchanged).
- **Updated existing test (disclosed)**: `tests/unit/test_d92_demo_truth.py:349-386` adds the
  existing `actionTargetDisplay` name to the town2d-injection name list (the D92 helper already
  existed; the test's hardcoded list needed the name it now calls), plus the new D94 test at
  `:1273`.
- **Harness/tools lines changed**: none — `benchmarks/harness/ab_external.py`,
  `benchmarks/harness/metrics.py`, `tools/prompt_manifest.py` are untouched (metrics already
  count `player:*` targets; pinned by `tests/unit/test_d94_player_speaker.py:410`).

## A7 — manifest, recorded pair, mock re-stamp, counts (D94-D8)

**Manifest pair** — `benchmarks/results/external/ab-d94-manifests/{base,new,eligibility}.json`
(base generated at `e0e5c12` in `/tmp/d94-base-repo`; new in this worktree):

```
$ uv run python tools/prompt_manifest.py eligibility \
    --base benchmarks/results/external/ab-d94-manifests/base.json \
    --new  benchmarks/results/external/ab-d94-manifests/new.json \
    --activation-count 0 --out benchmarks/results/external/ab-d94-manifests/eligibility.json
verdict: pair_required
reasons: ["manifest_hash_changed", "no_prior_activation"]
changed_hashes: mock_context_sha256.repeat_turn_0, .repeat_turn_1, .repeat_turn_1_repair,
  .turn_0, .turn_0_repair, structured_hint_sha256.json_object, system_prompt_sha256
base_manifest_sha256 9372de0c56bb35575ac809df12e9d19cfd4bca6e89d9b22c1fc40968226026c9
new_manifest_sha256  be586b0093ef12f40a5905aedc08ffca11fccadf848f976f323a8f4cad8dd3ce
digest_changed: false   dispatch_changed: false
```

**Recorded 80-tick pair** (protocol v2, D77): `benchmarks/results/external/d94-pair/{base,post}/`
(`base/summary.json`, `base/trace.jsonl`, `post/summary.json`, `post/trace.jsonl` committed;
`post/prompts.jsonl` is the gitignored evidence sidecar). Both arms on the isolated Neo4j
container `socius-d43-neo4j-test` at `bolt://localhost:7688` (`NEO4J_DATABASE=neo4j`,
`NEO4J_PASSWORD=testpass`) to avoid the shared 7687 database (a concurrent live demo reset the
world mid-run of the first attempt, which was discarded and re-run here; both recorded arms
have `reset_verified: true` and `dirty: false`). Flags (exact from `summary.json` `command`):

```
base: uv run python benchmarks/harness/ab_external.py --arm B_d94_base --ticks 80 --seed 42 \
  --scenario scenarios/scale-20.json --s2 --system2-every 5 --batch-size 16 --pause 0 \
  --budget-tokens 12000000 --cognitive-budget 8 --capture-rejections --workers 1 \
  --database neo4j --out …/benchmarks/results/external/d94-pair/base
post: uv run python benchmarks/harness/ab_external.py --arm B_d94 --ticks 80 --seed 42 \
  --scenario scenarios/scale-20.json --s2 --system2-every 5 --batch-size 16 --pause 0 \
  --budget-tokens 12000000 --cognitive-budget 8 --capture-rejections --capture-prompts \
  --workers 1 --database neo4j --out benchmarks/results/external/d94-pair/post
```

(`base` ran from a clean `/tmp/d94-base-repo` clone at `e0e5c12` with `PYTHONPATH=/tmp/d94-base-repo/src`;
`post` ran from this worktree at clean `39d5b3e`. `--capture-prompts` on the post arm is an
evidence-only sidecar: it changes only `summary.capture_prompts/prompt_sidecar`, not the trace
or deterministic digest — same disclosure as D93.)

| Field | Base `B_d94_base` | Post `B_d94` |
|---|---|---|
| Commit / `dirty` | `e0e5c126ef1b…` / `false` | `39d5b3e12895…` / `false` |
| Model resolved / provider | `DeepSeek-V4.1-Flash` / `deepseek` | `DeepSeek-V4.1-Flash` / `deepseek` |
| Ticks / `incomplete` / `reset_verified` | 80/80 / `false` / `true` | 80/80 / `false` / `true` |
| Tokens used (declared 12,000,000) / `budget_ok` | 3,871,627 / `true` | 4,340,062 / `true` |
| Wall s | 902.83 | 1042.12 |
| Degraded turns / turns / rate | 10 / 522 / **1.92 %** (`E_SCHEMA_TYPE` 10) | 20 / 554 / **3.61 %** (`E_SCHEMA_TYPE` 19, `E_TRUNCATED` 1) |
| `conflict_retry` | 1 | 2 |
| Questions (`answerhood`) | 100 | 91 |
| `answered_any@5` / `answered_lexical@5` | 0.7400 / 0.6900 | 0.7582 / 0.6923 |
| `answered_any@15` / `answered_lexical@15` | 0.8400 / 0.7800 | 0.7912 / 0.7143 |
| `reply_was_question` @5/@15 | 8 / 10 | 12 / 12 |
| Utterances / distinct speakers | 348 / 20 | 365 / 20 |
| `id_leakage` (speech) | 0.0000 (0/348) | 0.0000 (0/365) |
| `id_leakage` (S2 summaries) | 0.0000 (0/14) | **0.0714** (1/14; 5 matches: `agent_0004/0008/0012/0016`, `item_0000`) |
| `distinct_opener_ratio` / `six_gram_reuse` | 0.2500 / 0.0210 | 0.2247 / 0.0435 |
| `engine_vocabulary.leakage_ratio` | 0.0000 | 0.0000 |
| `verified_task_closures` | 52/56 | 57/58 |
| `PYTANIA` prompts (prompt sidecar) | n/a | 258 / 686 (S1: 672 prompts; S2: 14) |
| S1 prompts carrying the D94 clause | n/a | **672 / 672** |
| Prompts with `a:player:` / raw `player:*` outside the clause | n/a | **0 / 0** |
| Player commands in trace (harness has no player input) | 0 | 0 |
| NPC `SPEAK_TO.introduces_as` commands (D93 agent path) | 116 | 128 |
| Tick-level `dispatch_failures` / tick-degraded rows | 484 / 64 of 80 | 527 / 69 of 80 |

**Mock re-stamp** — `benchmarks/results/{summary,ablations/summary}.{csv,json}`, old stamp
`e76348461f19…` (D93) → new stamp `3067aaf15441…`, `dirty=false`; 30 bench rows + 40 ablation
rows, **0 changed non-stamp/non-`wall_s` fields**. (Whether the pinned digest moved: the
deterministic summary fields are identical; the prompt-context hashes moved, which is why the
manifest is `pair_required`, not a mock-only decision.)

**Counts table — recorded deterministic feature-firing sample** (real Neo4j on 7688,
`ScriptedAdapter`, `mock=True`, scripted inference, tick 0: player question with
`introduces_as="Alicja"` to `barris` + bound agent `kael` speaking to `barris`; tick 1: `barris`
replies to `player:alice`; tick 2: idle; reproducible equivalent
`tests/integration/test_d94_player_speaker_graph.py:566`; separate 2-tick trust sample
equivalent `:714`):

```json
{
 "player_messages_accepted": 1,
 "player_speak_commands": 1,
 "player_dialogue_ticks": 1,
 "dispatch_failures_by_tick": [0, 0, 0],
 "degraded_by_tick": [false, false, false],
 "status_by_tick": ["COMMIT", "COMMIT", "COMMIT"],
 "same_tick_player_and_agent_speeches_tick0": 2,
 "tick0_dialogue_event_actors": ["kael", "player:alice"],
 "player_calls_claims": 2,
 "player_calls_observers": ["barris", "kael"],
 "player_calls_name": ["Alicja"],
 "phantom_player_agent_nodes": 0,
 "npc_speeches_targeting_player": 1,
 "reply_listener_player_edge": true,
 "consistency_ok": true,
 "barris_tick1_pytania": ["PYTANIE od player:alice (Alicja) (czeka na odpowiedź): \"Czy oddasz dług, Barris?\""],
 "barris_tick1_player_ref": true,
 "barris_tick1_raw_a_player": false,
 "player_question_closed_by_reply": true,
 "barris_tick2_pytania": []
}
```

Trust-neutral sample (public then private player speech, every agent `WAIT`s so no agent speech
could move `KNOWS`): `public_receipt=accepted`, `private_receipt=accepted`,
`status_by_tick=["COMMIT","COMMIT"]`, `dispatch_failures_by_tick=[0,0]`,
`degraded_by_tick=[false,false]`, `knows_edges_before=2`, `knows_edges_after_public=2`,
`knows_edges_to_player=0`, `knows_delta_after_public=0`, `knows_delta_after_private=0`,
`knows_versions_before=[1,1]`, `knows_versions_after=[1,1]`.

**Honest negatives / disclosures.**
- The `ab_external` harness has **no player input channel** (and D94-D1 forbids adding one), so
  every player-specific count in the 80-tick pair is **0** — recorded as a negative result, not
  a caveat. The player feature is exercised by the deterministic engine samples and the 4
  integration + 21 unit tests above; the pair measures the prompt-clause regression only.
- Post-arm degraded turns rose 1.92 % → 3.61 % (10 → 20 turns, `E_SCHEMA_TYPE` 10 → 19 plus one
  `E_TRUNCATED`, `conflict_retry` 1 → 2). This is within the D70 5-point regression margin vs
  the 21.88 % baseline, but it is a rise on this pair; no claim of improvement is made.
  Answerhood `@15` came out lower on post (`answered_any@15` 0.8400 → 0.7912,
  `answered_lexical@15` 0.7800 → 0.7143), while `@5` `answered_any` rose slightly (0.7400 →
  0.7582) with `answered_lexical@5` flat (0.6900 → 0.6923); `reply_was_question` rose 8→12 /
  10→12, `six_gram_reuse` rose 0.0210 → 0.0435 and `distinct_opener_ratio` fell 0.2500 →
  0.2247 — reported as observed, no win claimed.
- `id_leakage` on S2 summaries was 0.0000 (0/14) on base and 0.0714 (1/14, 5 matches) on post;
  speech `id_leakage` was 0.0000 on both. The S2 example is a single narrator summary; no
  D94-caused mechanism is identified, and it is disclosed as a post-arm negative, not hidden.
- Tick-level `dispatch_failures` / tick-degraded rows exist on **both** arms (64/80 vs 69/80)
  because `ab_external` calls `run_tick(tick)` with the default 5 s tick deadline while provider
  turns take 5–40 s, so the deadline-bounded `apply_actions`/`on_tick_end` time out — the same
  pre-existing pattern as the merged D93 pair (`benchmarks/results/external/d93-pair/post/trace.jsonl`:
  68/80, 482 dispatch failures). These are `TimeoutError` adapter failures, **not** the TD-265
  `ValueError: unknown agent 'player:alice'` class; no player command is dispatched on either
  arm.
- `base` `wall_s`/`ab-d94-manifests/base.json` were produced from a `/tmp/d94-base-repo` clone at
  `e0e5c12` (clean), not from `main`'s working tree.
- One first integration run after the pair failed `tests/integration/test_consistency_check.py::test_clean_graph_has_no_violations`
  because the shared 7688 container still held the pair's scale-20 world (`seeded` does not
  reset); after the suite/reseed it passed and the full suite re-ran green (224 passed). The
  container is left empty (`MATCH (n) RETURN count(n)` = 0) at handoff.

## A8 — green gates, baseline-fails, scope proof

All commands from the worktree with `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` (no provider
keys leaked into deterministic tests) and `UV_CACHE_DIR` outside the build source for the
packaging test.

| Gate | Command | Output |
|---|---|---|
| Test-fast | `make test-fast` (`uv run pytest tests/unit tests/contract tests/e2e -q`) | rc=0, 100 %, one named skip (loopback bind) |
| Unit suite count | `.venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | **2173 passed, 1 skipped in 18.90s** |
| Integration (real Neo4j 7688, `PYTHONPATH=/tmp/audit-d91-shim`) | `.venv/bin/python -m pytest tests/integration -o addopts="" -q -p no:cacheprovider` | **224 passed in 36.26s** |
| Concurrency | `.venv/bin/python -m pytest tests/concurrency -o addopts="" -q -p no:cacheprovider` | **6 passed in 4.80s** |
| Lint / format | `make lint` | `All checks passed!`, `343 files already formatted` |
| Mypy strict | `make typecheck` | `Success: no issues found in 116 source files` + `Success: no issues found in 2 source files` |
| Prompt consistency | `make test-prompts` | `PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)` |
| Coverage ratchet | `make coverage-ratchet` | `Total coverage: 94.36%`, `PASS: all 5 modules at or above recorded baseline` |
| `make audit` (with re-stamped results present) | `make audit` | **`audit: 0 fail, 0 warn, 12 info`**; bench rows `stamped 3067aaf15441…; only docs/artefacts changed` |
| Role scope | `bash automation/workflow/check-role-scope.sh implementer main` | `check-role-scope: OK (implementer, base=main)` |

**Baseline-fails** (new tests against base `e0e5c12` source in `/tmp/d94-base` — the new test
files copied onto base `src/`; pre-gate result stated):

| Test file | Base result |
|---|---|
| `tests/unit/test_d94_graph_contracts.py` | collection `ImportError: cannot import name 'is_player_key' from 'socius_engine.domain.ontology'` |
| `tests/unit/test_d94_adapter_isolation.py` | collection `ImportError: cannot import name 'AdapterCommandFailures' from 'socius_engine.simulation'` |
| `tests/unit/test_d94_player_speaker.py` | **8 failed, 1 passed** (the single pass is `test_answerhood_metrics_count_player_target_questions_and_replies`, a pin that the unchanged metrics handle `player:*`; the other 8 fail: Player ref/GRACZ/leak, introduces_as validation, SPEAK_TO-player co-location/refusals, gatekeeper trust-neutral, PYTANIA, same-tick, prompt clause, dispatch isolation) |
| `tests/integration/test_d94_player_speaker_graph.py` | **4 failed** (`ValidationError` for `player_introduce`, `Conflict E_TARGET_LEFT` for a `player:alice` target, `TypeError: submit_player_message() got an unexpected keyword argument 'introduces_as'` ×2) |
| `tests/unit/test_d92_demo_truth.py::test_d94_player_speaker_labels_you_alice_in_society_and_town2d` | **1 failed** on base (raw `player:alice` in the society chart / no `you (alice)` label) |

**Scope proof.** Changed paths (`git diff --name-only main...HEAD` plus this commit's artefacts):
`src/socius_engine/**` (30 files: ontology, prompts_pl, writes, invariants, api/engine,
graph/{repository,writer}, cypher/{checks/C15,read/T26,read/player_nodes (new),read/recent_events,write/T2,write/T23,write/T27 (new)},
orchestrator/{context_builder,gatekeeper,tick_engine,tick_player,turn,turn_player,validators},
simulation/{__init__,adapter}), `tests/**` (4 new D94 files + updated
`test_d63_contract_split.py`, `test_d92_demo_truth.py`), `docs/engineering/API.md`,
`docs/engineering/AUDIT_ANSWERS.md`, small `examples/` labels (`examples/bridge/server.py`,
`examples/society/index.html`, `examples/town2d/index.html`), and (declared `ImplementerWrite:
benchmarks/results`) `benchmarks/results/{summary,ablations/summary}.{csv,json}`,
`benchmarks/results/external/ab-d94-manifests/{base,new,eligibility}.json`,
`benchmarks/results/external/d94-pair/{base,post}/{summary.json,trace.jsonl}` (ignored by
`.gitignore:43`, force-added like the merged D93 pair). `check-role-scope.sh implementer main`
→ OK. No `world/**`, `scenarios/**`, `migrations/**`, `automation/**`, `.pi/**`, `tools/**`,
`benchmarks/harness/**`, `Makefile`, `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`,
thesis or DOCX change.

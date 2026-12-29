# Parked ideas — do not implement yet

**Status: PARKED. Not authorized for implementation.**

The active work contract is [`docs/engineering/TASKS.md`](TASKS.md) — **no active gate** as of
2026-12-27: the owner delegation sequence **D91** (engine truth) → **cleanup-D91** → **D92** (demo
truth + player agency) is complete, **129 closed gates** (records in
`archive/TASKS-HISTORY.md`). **D90** (host transport) and the scenario generator remain parked
here; the 174-row `TECH_DEBT.md` register is the long tail. Do not write code, migrations, prompts,
tests, thesis text or benchmark rows for the remaining ideas until the architect promotes one
into `docs/engineering/TASKS.md` with explicit acceptance tests.

This is an idea register, not a work contract. An item being here means “we discussed it and chose
not to do it now” — not “rejected forever” and not “approved”.

Promotion rule: one item at a time, after the previous gate is accepted; add it to `docs/engineering/TASKS.md`, state the
gate, acceptance evidence, tests, scope boundaries and whether it changes the thesis claims.

**Provenance:** D15 (S2/agent snapshot contention), D16 (residual repair quality) and D17 (A/B
statistical strength) come from the Round 32 measurements. D18 (off-stage agents) and D19 (dialogue
degeneracy) were added on **2026-10-23** from a read-only measurement of the tracked traces. Nothing
here is authorized now, and nothing here may be used to expand X2.

---

## Workflow trust hardening — external workflow-harness review (2026-12-23) — D85 promoted; leftovers parked

**Provenance.** An external review of the autonomy harness (pasted by the owner 2026-12-23) reported
7 High/Med findings; the architect verified each against `main` @ `b8f87ad` and dispatched the
read-only `src-surveyor` for an independent rating (scope extended to `automation/workflow/**`,
`.pi/` and the sandbox policy). Verdicts: **#6 High** (sandbox `allowWrite` includes `~/.pi/agent` —
`bin/pi` sits on PATH — and the implementer may edit `automation/**`), **#2 Med** (the "human" merge
approval is a self-declaration written by the architect agent; `.runtime/` is not in any sandboxed
role's allowWrite), **#4 Med** (remediation counters not persisted), **#3 Low** (`--by` defaults to
`architect`), **#5 Low** (supervisor/loop derive the state dir differently — latent), **#1
refuted** (fixed by `b8f87ad`). **D85 is promoted into `TASKS.md`** (owner: "Alright, we'll go with
D85" + "#2 will be label"). The items below stay parked.

### D85-a — signed human approval (parked; policy decision) — NOT authorized

Owner decision 2026-12-23: **D85 ships the honest label, not a signature**. If the owner ever wants
real authentication: the human runs `approvals.mjs merge-approve` in their own shell, or the record
is signed with a key outside every `allowWrite` root, and a `make merge` wrapper always passes
`--require-human-approval`. That ends autonomous merges under the standing delegation — a policy
decision, not a code fix.

### D85-b — undelivered review items: 6 low-severity robustness/consistency issues + design suggestions (parked) — NOT authorized

The paste carried only the 7 High/Med findings; the "6 low-severity robustness/consistency issues
and design suggestions (config manifest, decoupling from socius-engine, trust-model docs)" were
never delivered verbatim — re-request them before planning. Surveyor notes on the three named
themes (2026-12-23): (a) **no workflow config manifest** — the same path/role lists are duplicated
in `automation/workflow/preflight.sh` (`required_files`), `prepare-worktree-sandbox.py`
(`ROLE_DENY_WRITE`), `check-role-scope.sh` (role cases), `sandbox-config.mjs`
(denyRead/allowWrite/denyWrite) and `merge-gate.sh`/`preflight.sh` (`workflow_re`) — drift there is
how the D85-D3 gap survived; (b) **engine coupling not decoupled** — hard-coded Neo4j ports
`[7687, 7474, 7688]` (`prepare-worktree-sandbox.py`, `sandbox-config.mjs`), `NEO4J_DATABASE`
isolation in `_common.sh`/`role.sh`, `PI_CONTRACT_ROOT` → `docs/engineering/TASKS.md`; (c) **no
workflow trust model** — D85-D1 writes the paragraph; the sandbox threat model already lives in
`.pi/extensions/local-sandbox/README.md` and `AUTONOMY_PLAN.md`.

## Owner-observed run defects (2026-12-25) — D91 promoted, D92 queued; trust decision recorded

**Provenance.** The owner ran the demo live (`examples/bridge/server.py --scenario scenarios/scale-20.json
--seed 42 --ticks 20` onward) and reported three defects from screenshots plus the trace
`/tmp/socius-demo/scale-20-42/sessions/demo-42-e0c87deb/trace.jsonl` (91 ticks, tick 0–90). The
architect verified every item against `main` @ `c3712c7` (code, trace, live Neo4j graph) before
recording anything. **Owner decisions 2026-12-25:** (1) promote **D91** and **D92** under the owner
standing delegation below; (2) **trust must actually do something** — the trust graph is not to stay
narrative-only (this supersedes D38's "S1 never writes KNOWS" for the narrow acquaintance path
specified in D91-D5); (3) the three screenshots were deleted from the repo root (untracked).

**Verified tree facts (2026-12-25, `main` @ `c3712c7`):**

- **S2 only for Kael.** `tick_engine.py:671-672` calls `synthesizer.maybe_spawn(tick_id,
  agent_key=self.agents[0])` — always the first agent. Trace: `system2_calls=8`, `committed=8`,
  `rejected=0`, `errors=0`, `skipped=165` over 91 ticks; all 8 unique committed proposals are
  `agent_0000` (5 `REFLECTION` + 3 `RELATIONSHIP_DELTA`). 19 of 20 agents never reflect.
- **Reflection trimmed twice + sticky timeline.** Timeline reads `system2_last_committed` built as
  `redact(proposal.summary)[:512]` (`synthesizer.py:469`) — the observed 512-char mid-word cut; the
  graph Event stores `summary[:400]` (`synthesizer.py:681`; Neo4j `kind='reflection'` max length 400).
  `system2_last_committed` is sticky in the report, so the demo timeline repeats one proposal across
  ticks 11–21, 22–31, … (8 unique lines across 80 rows).
- **Trust graph ring is demo layout + fixture chain.** `examples/society/index.html:1132-1141` places
  nodes on an ellipse sorted by key; `worldgen.py:353-363` creates a single directed chain
  `agent_i → agent_{i-1}` (19 edges for 20 nodes; `world/demo_v1.json`: 2 KNOWS edges). Trust is
  rendered only into the actor's outgoing `KRAW` lines (`context_builder.py:1084-1095`); no
  validator, activation rule or witness rule reads it, and the S1 prompt never explains the fields.
  It changes only via S2 `RELATIONSHIP_DELTA → change_relation → T8_change_relation`: in the trace 3
  deltas committed from Kael, creating 2 out-of-chain edges (`agent_0000→agent_0014` trust 0.06,
  `agent_0000→agent_0017` trust 0.2 v2) → 21 KNOWS edges in the live graph.
- **In-transit `location: —` limbo is a demo bridge bug.** D49-K5 makes a travelling agent
  location-less and turn-less for `travel_ticks` (`activation.py:129-132`, `validators.py:578-589`;
  trace: 73 `MOVE_TO`, 42 closed `LOCATED_IN`, 6 agents mid-journey at tick 90). The live
  `_WorldProvider._graph_snapshot()` (`examples/bridge/server.py:730-760`) reads `_AGENTS_QUERY`
  (`:185-192`, no moving fields) and never sets `transit`, while the as-of-tick path
  `_graph_snapshot_at` does; town2d then parks the agent in the `__unplaced__` strip and prints
  `location: —` (`examples/town2d/index.html:2326-2333`).
- **Player perception.** The demo UI exposes only say + WAIT (`examples/town2d/index.html` sayBtn/
  waitBtn) — no move control; the bound agent keeps its own S1 turns (Kael: 27 turns, 2 moves: t28
  → `loc_0001`, t63 → `loc_0000`) and player input replaces only that tick's turn
  (`tick_engine.py:301`). `player:alice` is a phantom square created from the feed command actor key
  (`examples/town2d/index.html:711-717`; the Player is never an Agent, D59-D1). Player dialogue itself
  works: the tick-17 say to `agent_0006` was accepted and `validate_player_dialogue` allows any
  existing Agent (co-location is required only for `PAY_GOLD`).
- **Temporal provenance bug (engine).** `T19_arrive.cypher` MERGEs `LOCATED_IN` on return without
  resetting `valid_from_tick` (`ON MATCH` bumps `version` only, then `valid_to_tick = NULL`): Kael's
  history row reads `loc_0000` from tick 0 → open, erasing the t28→t30 transit window that the
  as-of-tick world derivation reconstructs from `LOCATED_IN` history.

### D91 — engine truth: S2 coverage, reflection bounds, temporal location history, trust semantics — PROMOTED (active, see TASKS.md)

Promoted as the active gate on 2026-12-25 (owner: "I want it to actually do something, go with D91
and D92, under my delegation"). Full contract in [`TASKS.md`](TASKS.md). `src/`+tests+`benchmarks/results`;
not cleanup-skip eligible (touches `src/`).

### D92 — demo truth + player agency (`examples/`-only) — QUEUED next; NOT authorized until D91 closes

**Brief (architect, 2026-12-25; promotes the demo side of the owner's three defects).** `examples/`
only (both views, bridge, `RUN_GUIDE.md` §12, tests under `tests/unit/`), no `src/` change →
cleanup-skip eligible per D84-D1. Required work:

1. **Live world snapshot carries transit.** `_graph_snapshot()` must return the same journey/transit
   shape `_graph_snapshot_at()` does (read `moving_from/moving_to/arrival_tick/travel_ticks` and the
   temporal `LOCATED_IN` history windows); in-transit agents render on the route with progress and
   the tooltip shows `in transit: <from> → <to> (N%)` in live mode, never the `__unplaced__` limbo.
   Keep the graph-at-tick path exact (it depends on the D91-D4 temporal fix).
2. **Player identity is not an agent square.** Never render `player:*` (or any non-world actor key)
   as an agent in either view; show the player as the binding label on the bound agent (and a
   "you" marker) instead.
3. **Player agency.** Town view gains a move/act interface for the bound agent (`POST /api/act` with
   `MOVE_TO` and the small legal action set the UI offers), with the typed rejection surfaced in the
   receipt when refused (e.g. in transit, unknown location); the player must be able to walk to
   another room and talk to agents there. Player dialogue keeps addressing the selected agent.
4. **S2 timeline truth.** The society timeline shows one row per **committed proposal** (dedupe the
   sticky `system2_last_committed`), with the committing tick and kind; after D91-D3 the summary is
   the stored ≤400-char text (no silent mid-word cut).
5. **Trust graph legibility.** Replace the key-ordered ellipse with a deterministic layout that
   reflects topology (e.g. force/spring or degree-ringed layout seeded from keys, rendered
   deterministically), show direction, trust sign/width, and label the emergent edges; the society
   `trust` block keeps its `edges/density/mean_degree/nodes` counts from the graph.
6. Tests (unit, no DB/network/LLM) covering live-snapshot transit, no phantom player square,
   timeline dedupe, move control wiring and the trust layout determinism; `make test-fast`,
   `make lint`, `make typecheck`, `make test-prompts`, `make audit` 0 fail; scope proof: diff
   touches no `src/`, `benchmarks/results/`, `world/`, `migrations/`, `scenarios/`, `Makefile`.

**Out of scope for D92:** engine changes (D91), fixture/worldgen changes, thesis claims,
per-push CI, D90. **Promotion rule:** promote D92 into `TASKS.md` only after D91 + cleanup-D91 are
merged (one active gate at a time), with its own decisions recorded then.

---

## Speech truth and participant identity (owner observations 2026-12-27) — three candidate gates parked; NOT authorized

**Owner observations 2026-12-27 (live run `demo:42`, 89 ticks, trace
`/tmp/socius-demo/scale-20-42/sessions/demo-42-e0c87deb/trace.jsonl`, graph @ `graph_version=2463`):**
dialogue does not land when the target departs mid-dialogue; player and bound agent speaking in the
same tick get mixed up; agents act as if dialogue they merely witnessed was addressed to them; and
agents know who everyone is ("why does Aldona know how Piotr is called if they never met before?").
**Owner decision 2026-12-27:** the player stays a **distinct speaker** (option B below), with proper
planning and as a **separate gate** — not folded into the speech-truth gate.

**Verified tree facts (architect, 2026-12-27, `main` @ `6d79c33`):**

- **Departure mid-speech — 39 / 399 dialogue events (9.8 %).** Dialogue events whose listener target
  has no open `LOCATED_IN` at the event location at that tick: 39/39 are "target's stay closed at
  the event tick" (departed in the same tick). `SPEAK_TO` is validated against the tick-start
  snapshot, then `T2_speak.cypher:18-30` snapshots witnesses at commit from current `LOCATED_IN`;
  the target ends up a listener edge with no location, in transit, turn-less (D49-K5). Examples t18
  `agent_0016→agent_0008`, t27, t33, t35, t36 ×2, t40, t41, t54.
- **No addressee on the S1 prompt path.** `recent_events.cypher` projects only `{key, kind, tick,
  summary, actor_key, location_key}` — no target; `recent_events_targets.cypher` is harness-only;
  `context_builder._event_lines` renders `actor -> target` only when a target is present. Result:
  every S1 line is `ZDARZ t=… <actor>: "<summary>"` (a witness cannot tell it was not for them),
  and `_question_lines` (D74) sees no targets from graph rows — `agent_0008` @ t12 builds `PYTANIA`
  empty (`context_builder.py:868-975`, `repository.py:217-256`, `turn.py:183-200`).
- **Player/bound-agent mixing.** At t30 `player:alice` and `agent_0000` both addressed
  `agent_0008` in the same tick; at t15 Aldona answered the player's line with *"Kaelu, słyszałeś…"*
  to `agent_0000`; the target's prompt shows the raw key `player:alice` (`agent_0008` @ t17:
  `ZDARZ t=15 a:player:alice: "…"`); a question asked by the player can never close (D74 reply
  predicate needs `actor in reply_targets`, and `player:alice` cannot be a `SPEAK_TO` target).
- **Stranger names.** `agent_0008` @ t12 has KNOWS edges to 2 agents, yet her context names 6
  (`LOKALIZACJA … wspolobecni=`, `DOSTĘPNE` `AGENT a:agent_0016 (Ambroży z Młyna)|SPEAK_TO,…`,
  depth-2 `RELACJE`, `ZDARZ` name resolution from `agent_names`). Agent nodes are `visibility=PUBLIC`;
  `_lookup_agent_name`/`_display_ref` resolve any authorised Agent node regardless of acquaintance.
  Roles leak only for self; surnames are decorative (`_LAST` cycles mod 6, not tied to the
  workplace — Aldona "z Traktu" works in Karczma pod Lipą), so the leak is identity, not occupation.
- **Player dispatch degradation (TD-265):** the `player:alice` `SPEAK_TO` command reaches
  `ScriptedAdapter.apply_actions` → `ValueError: unknown agent 'player:alice'` → 5 degraded ticks
  (15, 20, 25, 30, 62), `dispatch_failures` 45. Any B implementation must fix this in the same gate.

### D93 — speech truth: addressee, departure, identity via introduction (`src/`, full cleanup) — PROMOTED 2026-12-27 (active, see `TASKS.md`; contract drafted there, re-parked for D92-a, re-promoted after D92-a merged)

Scope: no player-identity change (the player stays the distinct D59 actor; D94 owns that).

- **D93-D1 — addressee on the S1 prompt path.** Project listener target(s) (and visibility/private)
  into the prompt-path event rows (from `PARTICIPATED_IN {role:'listener'}` or a stored
  `target_key`); `ZDARZ` renders `actor -> target` or an explicit broadcast marker; D74 `PYTANIA`
  works from graph rows again; a witness can tell a line was not for them. Baseline-fail test:
  `PYTANIA` non-empty from a graph-only event row; `-> target` rendered; third-party line marked.
- **D93-D2 — departure mid-speech (owner decision 2026-12-27: repairable refusal).** Re-check
  co-location at commit time; if the target's stay closed in the same tick, refuse **before write**
  with a typed repairable code `E_TARGET_LEFT` (added to error codes + repair hints). Baseline-fail
  test: departed target → typed refusal, no Event written, actor version unchanged; present target
  still passes.
- **D93-D3 — identity is learned by introduction, and can be a lie (owner direction 2026-12-27).**
  Strangers render as a neutral placeholder (`nieznajomy`, key kept resolvable so `SPEAK_TO` works);
  an agent's name is **not** revealed by first contact. Names come only from dialogue:
  - **Introduction rides the speech (architect 2026-12-27; no separate `INTRODUCE` action).** Add an
    optional field on `SPEAK_TO`: `introduces_as` (1..40 chars, validated text like `dialogue`;
    absent = no claim). The engine writes the same dialogue Event as today and, in the **same turn
    commit**, per-observer name claims for the listener + co-located witnesses (witness-scoped like
    D35 speech, static Cypher template + gatekeeper, `evidence_event_id` = that speech event). The
    string is model-chosen → **lying is free**: Marta can speak as "Marta" to one agent and "Maja"
    to another. Re-introduction supersedes the observer's previous claim.
    Rejected alternatives: parsing self-introductions out of `dialogue` free text (non-deterministic,
    Polish morphology, false positives, unverifiable — the engine never parses prose); a separate
    `INTRODUCE` action (costs the single action slot, adds a schema variant in the class that already
    fails most — TD-266 — and splits speech from the name claim it carries); `IMPROVISE` reuse
    (free-text act Event, no structured slot, not witness-scoped speech); `memory_proposals` /
    `KNOWS_ABOUT` (a Fact-belief channel — arbitrary name beliefs with no utterance, a hallucination
    vector; candidate only for later gossip "I was told that's Maja"); `intent_synonyms` (maps verbs
    to actions — nothing to map to).
  - **Per-observer name belief** — recommended representation: a directional edge
    `(observer:Agent)-[:CALLS {name, learned_tick, source_key, evidence_event_id}]->(target:Agent)`,
    hop-traversed outward only, orthogonal to `KNOWS` trust (hearing a name must not create trust),
    rendered only as display names (never a raw `KRAW` line). Alternative considered: reuse the
    `KNOWS` edge with a `known_as` property, or an `OWNER` Fact + `KNOWS_ABOUT` belief. Consistency:
    extend C13 (belief/invariant integrity) or add a check for `CALLS` (target exists, one active
    claim per pair, temporal soundness).
  - **Leak-proof rendering (the hard part):** every site that resolves a display name must use the
    observer's claim or the placeholder — `LOKALIZACJA wspolobecni=`, `DOSTĘPNE` `AGENT …|SPEAK_TO`,
    `RELACJE` agent lines, `ZDARZ` actor/target refs, `PYTANIA` asker ref, `KRAWEDZIE` endpoints,
    `FAKT` statements (e.g. `PRACUJE_W` text embeds the true name), engine-authored event summaries
    (movement: "X wyrusza…"), task titles, ambient beats / worldgen fact statements. Own `AGENT`
    line keeps the agent's own name (you know who you are). The GM view (`socius view`, demo UI)
    keeps true names.
  - **Prompt contract:** a pinned clause telling the model that names are only what it was told
    (introduction), that strangers are `nieznajomy` (still addressable by key), that it may
    introduce itself and may state any name.
  - *Open questions (owner):* (a) broadcast `INTRODUCE` to all co-located witnesses (recommended)
    or optional `target_agent_id` so one room can be told different names? (b) re-introduction
    overwrites (recommended yes) and no third-party "this is X" claims in this gate (candidate
    later)? (c) `CALLS` edge (recommended) vs `KNOWS.known_as`?
- **D93-D4 — evidence + prompt pair.** Rendered context text + prompt contract change → manifest
  `pair_required` → recorded 80-tick pair (seed 42, `deepseek-flash`, clean tree); tests that fail
  on baseline for D1–D3 (addressee, `E_TARGET_LEFT`, placeholder + key intact, introduction writes
  claims for witnesses only, lie accepted and visible per observer, supersede, leak sweep across
  every render site); update pinned prompt-shape tests. `src/` gate → full cleaner → auditor cleanup.
- **Out of scope for D93:** player identity/reply addressing (D94), third-party name gossip,
  "met without introduction" reveal, dispatch/schema health (D95), demo per-observer UI (GM view
  keeps true names), worldgen, thesis/DOCX.

### D95-b — observability and run-health riders (`src/` + small `examples/` rider) — candidate, NOT authorized

Split out of the D95 promotion (2026-12-28) to keep D95 focused on the degradation repair. Scope:
**TD-268** (per-agent activation score/reason counters in the trace so D91-D5.4 is verifiable),
**TD-274** (`system_prompt_sha256` in trace rows so the pinned clause is trace-verifiable),
**TD-269** (S2 `RELATIONSHIP_DELTA` observability: no Event, `last_reason` prose, staging tick,
duplicate `T8`/`T24` templates), **TD-271** (`examples/` live transit snapshot tick race → the
`__unplaced__` flash; `_window_at_tick` fallback). Regroup or split at promotion; a fresh survey
first; promote after cleanup-D95.

### D94 — player as a distinct, contactable speaker (owner decision 2026-12-27: option B, separate gate) — candidate, NOT authorized

**Owner decision:** option B — the human stays a **distinct speaker** (`player:alice`) whom NPCs can
name, address and reply to; **not** the bound-agent's voice. Separate gate, planned properly.
D59-D1 (`Player` is a record, never an `:Entity:Agent`, no god mode) is preserved; D59-D2's actor
model is extended, not replaced. **Depends on D93-D1** (addressee rendering) — promote D94 after
D93 + cleanup-D93 merge.

**Required pieces (each a task with a baseline-failing test):**

1. **Named speaker in prompts.** Resolve `player:alice → alice` (or `gracz alice`) on the S1 prompt
   path: `agent_names`/`_lookup_agent_name` extended to `:Entity:Player` (`context_builder.py:189-191,
   517-530`), so `ZDARZ` renders `alice -> target` not `a:player:alice`; never render a `:Player`
   node as an `AGENT …` prompt line if it enters a slice (`_node_line` fallback at
   `context_builder.py:700-722` currently labels anything non-Fact/Event/Item/Location as `AGENT`).
2. **Addressable listener.** Allow `SPEAK_TO.target_agent_id` to name an existing `:Entity:Player`:
   `_reference_fields` (`validators.py:836-847`) accepts Agent|Player; `T2_speak.cypher:14-16`
   must MATCH an existing listener node instead of `MERGE (t:Entity:Agent …)` (a player target must
   never create a phantom Agent); a Player's location is derived from the bound agent's open
   `LOCATED_IN` (D59-D1 binding), so the co-location check works without a player LOCATED_IN edge;
   witnesses unchanged. Baseline-fail: agent `SPEAK_TO player:alice` commits, no Agent node
   created, co-location enforced against the bound agent's location.
3. **Reply / question closure.** D74 `_question_lines` reply predicate (`context_builder.py:936-968`)
   closes a question once the agent's later speech targets the asker — works for
   `player:alice` only after (2); harness question metrics (`recent_events_targets.cypher`,
   `benchmarks/harness/metrics.py`) count Player targets too. Baseline-fail: player question to an
   agent closes after the agent's reply to `player:alice`.
4. **Whose trust moves (owner decision — options).** Human speech has no `KNOWS` edge to a
   non-Agent: (a) human speech is **trust-neutral** and that is documented (no `relation_note`) —
   recommended for option B, TD-270 becomes a recorded design decision; (b) human words move the
   listener's trust toward the **bound agent** (alice speaks for Kael — crosses actors, not
   recommended); (c) create a Player-aware acquaintance edge kind (schema change, not recommended
   now). Pick one at promotion; tests pin the choice.
5. **No same-tick mixing.** B means two distinct actors: player talk and the bound agent's S1 turn
   in one tick are legitimate, but must be deterministic and correctly attributed: the target
   answers the right speaker (`alice`, not `Kaelu`), both lines render with their own names, and
   the feed/society speaker chart shows `you (alice)` (bridge `by_speaker` at
   `examples/bridge/server.py:1366-1370`, TD-273: stop emitting the raw key). Decide at promotion
   whether a player utterance suppresses the bound agent's S1 turn (recommended: **no** — separate
   actor; only possession actions replace the agent's turn per D59-D3).
6. **Dispatch contract (TD-265).** Player-authored commands must not reach the agent-scoped adapter
   `apply_actions` (`tick_engine.py:397,611-621`): exclude non-`Agent` actor commands from adapter
   dispatch (or route the player namespace separately), and make dispatch per-command fault
   isolated so one bad command cannot void a batch. Baseline-fail: a player dialogue tick is
   `COMMIT`, `dispatch_failures=0`, not degraded.
7. **Docs/tests.** `API.md` § player identity updated (SPEAK_TO may target a Player; actor naming;
   trust decision); D59-D2 extended (D59-D1 stays); tests pinning the raw key / agent-only targets
   updated; recorded pair (prompt text changes → `pair_required`, 80 ticks, seed 42).
8. **Out of scope for D94:** player↔player dialogue, filtered spectator projection (D59-D4
   parked), multiple bindings per agent, D90 transport, worldgen, thesis/DOCX.

### D95 — lower degradation + dialogue on any action (`src/` + small `examples/` rider) — PROMOTED 2026-12-28 (active, see `TASKS.md`; riders TD-268/274/269/271 split to D95-b below)

**Owner direction 2026-12-28:** "That is nice, we should aim for lower degrade I think." → **lowering
the degraded rate is the headline objective of this gate**; the other run-health / observability
riders follow if they fit, or split into a second gate at promotion.

**Measured degradation accounting (architect, 2026-12-28):**

| sample | ticks | turns | degraded turns | ticks with ≥1 degraded turn | error codes |
|---|---:|---:|---:|---:|---|
| D93 recorded pair post (seed 42, 20 agents) | 80 | 526 | **28 (5.32 %)** | 68 | `E_SCHEMA_TYPE` 157, `E_REPEATED_DIALOGUE` 6, `E_SCHEMA_MISSING_FIELD` 1 |
| live demo run 2026-12-28 (`demo:42`, 47 ticks) | 47 | 260 | **23 (8.85 %)** | 18 (38 %) | `E_SCHEMA_TYPE` 91, `E_REF_UNKNOWN_NODE` 16, `E_STALE_SNAPSHOT` 6, `E_REPEATED_DIALOGUE` 4 |
| D91 pair (reference) | 80 | — | 4 (0.72 %) | — | `E_SCHEMA_TYPE` 9 |

A single degraded turn flags the whole tick, so tick-level rates exaggerate small samples; the
turn-level rate (5–9 %) is the number to drive down. **One class dominates both samples:**
`E_SCHEMA_TYPE: dialogue requires action SPEAK_TO` — the model attaches a `dialogue` field to a
non-`SPEAK_TO` action (often `PAY_GOLD`), fails all attempts with the same error, and falls back to
`WAIT` (TD-266). Second class in the live run: `E_REF_UNKNOWN_NODE [/action/target_agent_id]` on
`SPEAK_TO` (16×; correlates with the player's lines — most plausibly NPCs trying to reply to
`player:alice`, which D94 makes addressable; possibly also a display name used as a key under D93's
`(nieznajomy)` rendering — undiagnosable today because the demo bridge records no rejection
excerpts, TD-287). `E_STALE_SNAPSHOT` (6) and `E_REPEATED_DIALOGUE` (4–6) are the residual classes.

**Owner suggestion 2026-12-28 — "maybe the non-dialogue actions should accept dialogue?" (architect
evaluation: yes — this is the natural fix, and it is smaller than a repair rule because
`AgentDecision.dialogue` already exists at the top level and the model is already using it).** The
validator `AgentDecision._consistency` (`domain/decision.py:376-378`) rejects `decision.dialogue`
unless the action is `SPEAK_TO`; the model keeps sending `dialogue` alongside `PAY_GOLD`/other
actions because "say something **while** acting" is a natural intention. Instead of dropping the
words, **make the utterance first-class on any action**:

- **Schema**: relax `_consistency` — `AgentDecision.dialogue` (optional, 1..1200, the existing
  field and the existing S1 schema slot) is allowed with **any** action; no new field on the
  action models. `SPEAK_TO` keeps its required `action.dialogue` as the canonical speech (a
  differing top-level `dialogue` is normalised/dropped in favour of `action.dialogue`, disclosed);
  `tone`/`private`/`introduces_as` stay `SPEAK_TO`-only.
- **Commit**: when a non-`SPEAK_TO` decision carries `dialogue`, the gatekeeper appends one
  **`speak` write in the same turn commit** (the existing D91/D93 pattern — the same tuple that
  already carries `introduce`/`relation_note`), reusing `T2_speak`: public Event
  `e_<turn>:speak:<idx>`, actor + listener + co-located witnesses, `OCCURRED_AT`, deterministic
  order, replay/digest unchanged when no `dialogue` is present. **Listener** = the action's own
  target agent when it has one (`PAY_GOLD`, a GIVE-style `INTERACT_WITH` target), co-location
  already enforced by the action; otherwise **no addressee** (broadcast to the room — the
  `(do wszystkich)` form from D93). **Tone neutral, no `relation_note`** — the words are words;
  trust stays with the action's own semantics (record this decision). **Public only** (private
  speech stays `SPEAK_TO`/player `private=True`).
- **Stimulus**: the appended speech event wakes its listener + co-located witnesses on the next
  tick like any `SPEAK_TO` (the stimulus enqueue must see the turn's appended speech write, not
  only a `SpeakTo` command — design point for the gate).
- **Prompt/contract**: one short clause — "you may add an optional `dialogue` to any action; it is
  spoken alongside the action; `SPEAK_TO` keeps its own dialogue and tone" — and the
  `dialogue requires action SPEAK_TO` validator message disappears. Schema + prompt move →
  `pair_required` (D95 already runs a pair).
- **Baseline-fail tests**: `PAY_GOLD` + `dialogue` commits in one attempt as payment **and** a
  dialogue Event (no `E_SCHEMA_TYPE`, no `WAIT` fallback); `MOVE_TO` + `dialogue` creates the move
  events + a broadcast speech event; no `dialogue` → byte-identical digest as today; `SPEAK_TO`
  unchanged; witness/listener edges match the `SPEAK_TO` rules; replay deterministic.
- **Risk to watch in the pair**: the model may start attaching `dialogue` to most actions →
  speech/stimulus volume up, tokens up; measure and disclose. This **replaces the "drop the stray
  `dialogue`" repair rule** for this class (a repair fallback stays only for genuinely malformed
  shapes, e.g. `tone` on a non-`SPEAK_TO` action).

**Scope (regroup/split at promotion; the degradation repair is the core):**

1. **Schema-repair rule for the `dialogue` + non-`SPEAK_TO` class (TD-266, headline).** Deterministic
   repair in the turn normaliser/repair path before failing: if a valid non-`SPEAK_TO` action carries
   a stray `dialogue` (and no `SPEAK_TO`-only fields), **drop the stray field and commit the action
   it validated as** (record the dropped field in diagnostics — `dropped_key_histogram`-style),
   rather than burning three retries on `E_SCHEMA_TYPE` and falling back to `WAIT`. If the payload is
   otherwise a bare `WAIT`/unknown with `dialogue` + `target_agent_id` present, **coerce to
   `SPEAK_TO`** (keep the words). Exact rule table recorded in the gate evidence; baseline-fail
   tests: the two observed shapes (`dialogue` + `PAY_GOLD`, `dialogue` + other) commit in one
   attempt, the intent is preserved, no silent field loss.
2. **Unknown-target repair (D93/D94 follow-through).** Diagnose the 16 `E_REF_UNKNOWN_NODE` cases
   first: add `--capture-rejections` to the demo bridge (or enable it by default in the trace,
   bounded excerpt — **TD-287**), so the attempted `target_agent_id` lands in the trace. Then the
   deterministic repair: resolve a `target_agent_id` given as a **display name/claim visible to the
   actor** to that agent's key when unambiguous (D93's names make name-as-key a natural model slip);
   `player:alice` addressing is D94's job. Tests: name → key resolution (unambiguous only, refusal
   otherwise); unknown target still a typed refusal.
3. **Residual classes (measure, do not hide).** `E_TRUNCATED` (provider stop at `max_tokens`),
   `E_REPEATED_DIALOGUE`, `E_STALE_SNAPSHOT`/`G3` conflicts — report counts before/after; no
   threshold invented (owner dropped a hard per-run threshold before; the goal is honest reduction).
4. **Acceptance measurement.** A recorded 80-tick pair (seed 42, D77 protocol v2, 12 M cap, base
   `main` vs post) — or two seeds if budget allows — with the **degraded-turn rate** and per-code
   histogram before/after, the goal being **≤ 1 % degraded turns** and the `dialogue + non-SPEAK_TO`
   class at **0**; a miss is disclosed with causes (no retry-loop, no gate weakening). The 2026-12-28
   live-run trace is the motivating sample; the gate re-verifies on a pair.
5. **Observability / run-health riders (fold here or split):** TD-268 (per-agent activation
   score/reason counters in the trace), TD-274 (`system_prompt_sha256` in trace rows), TD-269 (S2
   `RELATIONSHIP_DELTA` observability: Event/`last_reason` prose/staging tick/duplicate templates),
   TD-271 (`examples/` live transit snapshot tick race).

**Out of scope:** D94 player addressability/dispatch (in flight); new social/world mechanics (the
Living world roadmap D96+); prompt-clause rewrites beyond what the repair table needs (any prompt
move → `pair_required`); thesis/DOCX; new dependencies.

**Promotion rule:** promote after **D94 + cleanup-D94**; decide there whether to keep one gate or
split the repair (D95) from the observability riders (D95-b). A fresh `/survey-src` precedes the
promotion.


## Living world roadmap (owner direction 2026-12-27) — generations, age, gender, courtship, pregnancy, birth, death, new locations — planned; NOT authorized

**Owner direction 2026-12-27:** "I want the simulation to be more… grand? I want the agents to be
able to die and be born, also give them age (that would need improvements to time system I think).
Give them ability to create locations I think also? Plan it out as another big roadmap with gates."
**Owner decisions 2026-12-27 (recorded):** (1) time scale **B** — configurable `days_per_year` with
derived year/season/age; (2) death **old age only for now**, other causes noted as future directions;
(3) dead agents **kept in the graph as memory**; (4) **add a gender field and make reproduction the
whole natural process** — relationship → intimacy → pregnancy → birth — **no shortcuts, make it as
natural as possible; if a gate has to be huge, let it be.** The same no-shortcut principle applies to
the other growth items (notably founding locations: a real construction process, not an instant
spawn). **Status: planned roadmap — nothing authorized until the owner names a gate after the
current queue (D93 active → D94 → D95 parked) and a contract is written in `TASKS.md`.** Each gate
touches `src/` → a full cleaner → auditor cleanup follows every gate (D84-D1).

**Verified tree facts (architect, 2026-12-27, `main` @ `b87db02`):**

- **Time is a tick counter with a derived day/phase only.** `domain/day_clock.py`: `TICKS_PER_DAY =
  20`, `PHASES` (4), `PHASE_LENGTH = ticks_per_day // len(PHASES)`, `day_for`/`phase_for` derived
  from the absolute tick, `ticks_per_day` configurable via D57 (`4..240`, divisible by 4, default
  20 keeps pre-D57 behaviour byte-identical). No year, season, calendar, or age anywhere.
- **Lifecycle scaffolding half-exists already.** `domain/enums.py:64-67` has
  `AgentStatus.ALIVE/DEAD/ABSENT`; `graph/seed.py:65` seeds `status: "alive"` on every Agent;
  `domain/invariants.py:54-60` INV-05 already reads "one open LOCATED_IN per **alive** agent …;
  non-alive agents have none" but no code writes `dead` and no rule reads `status`.
- **Characters are static.** `AgentSeed` (`domain/ontology.py:110-121`) has `key, name, kind, role,
  mood, energy, gold, traits` — no birth tick, no age, no generation. `domain/character.py` is a
  pure per-tick mood/energy/needs model (D39/D45); `T14_character_tick.cypher` is version-guarded.
- **Agents are a fixed roster held in memory.** `TickEngine.agents` / `ActivationScheduler` /
  `tick_turns` / S2 rotation (`tick_engine.py:90-96,679-686`, `synthesizer.py:152,205,227-265`) read
  the roster from the seeded fixture; `activation_signals.cypher:27-28` skips `in_transit`
  (`activation.py:69,132`) but nothing skips dead agents. `Player` binding (`D59`, `tick_player.py`)
  assumes the bound agent exists and is alive.
- **Locations are static fixture nodes.** `LocationSeed` (`domain/ontology.py:131-142`),
  `LOCATED_IN` (`T19_arrive.cypher`), `CONNECTS` routes with `travel_ticks` validated at
  `validators.py:674-699` (`MOVE_TO` requires a committed route, `E_LOCATION_UNREACHABLE`);
  `world` is seeded once (`graph/seed.py`), coordinates are an optional adapter mapping (D60), and
  the demo views derive rooms from the world snapshot.
- **Consistency rules C01–C14** (`orchestrator/consistency.py:24-38`, `domain/invariants.py`):
  C05 open-location-per-alive-agent, C07 no duplicate open edges, C08 task assignee ↔ ASSIGNED_TO,
  C12 visibility, C13 belief integrity, C14 contradictions. New lifecycle writes must keep them
  green and extend them where a new invariant appears.
- **Worldgen** (`simulation/worldgen.py`) is deterministic (seed + extra salt stream, D73 RNG-order
  preservation) and produces `scenarios/scale-20.json` byte-identically; fixture changes move
  `mock_context`/`fixture` hashes → `pair_required`.

**The roadmap (ordered; each gate + cleanup; promote one at a time; a gate may be large where the
owner's "no shortcuts" rule requires it):**

| # | Gate | Brief (scope sketch — the contract is written at promotion after a fresh survey) |
|---|---|---|
| 1 | **D96 — Calendar, clock and day/night cycle** (decision 1B) — **CLOSED 2026-12-28 (merged `bd41147`, cleanup-D96 merged `4c5a16c`; Rounds D96-R2 / cleanup-D96-R1 PASS)** | Pure-domain time foundation in `domain/day_clock.py`: `days_per_year` in `Settings` (env, validated, default chosen not to disturb existing outputs), derived `year_for` / `day_of_year` / `season_for`, `age_days(birth_tick, tick, ticks_per_day)` and life-stage thresholds (`child`/`adult`/`elder`) as pure deterministic helpers; **and a real day/night cycle + seasons/holidays**: `hour_of_day` (0–23 derived from tick/`ticks_per_day`) and `is_night` (declared night window, e.g. 21:00–05:00) with the existing four phases (`rano`/`poludnie`/`wieczor`/`noc`), `season_for` (four equal quarters of `days_per_year`: winter/spring/summer/autumn) and a small deterministic **holiday table** (e.g. a winter-holiday window on the year's last day(s), `holiday_for(tick)`); every helper takes `ticks_per_day`/`days_per_year` explicitly, derived never stored, no wall clock, no RNG. **Clock view exposed read-only** (clock boundary decision below): a `clock_for(tick, config)` public helper in `socius_engine.api` plus digest-excluded additive `TickReport` fields (`day`, `year`, `day_of_year`, `season`, `holiday`, `phase`, `hour_of_day`, `is_night`) and the same in the world snapshot so hosts/demos can render from it; `API.md` + the D86-a pinned-names test extended. Settings validation + property/determinism tests; default `ticks_per_day=20` outputs byte-identical. No prompt change (derive-only; rendering lands in D97). Scope `src/` + tests. |
| 1a | **D96-a — Demo clock theme: day/night + seasons + holidays (`examples/`-only)** (owner request 2026-12-27) — **PROMOTED 2026-12-28 (active, see `TASKS.md`)** | Make the demo *feel* the clock: both views theme themselves from the D96 clock view (`hour_of_day`/`is_night`/`season`/`holiday`) — sky/palette and a night overlay (lamps/darkness) driven by the hour, seasonal visuals (winter: snow, bare trees, frosty ground; spring: bloom/green; summer: bright and warm; autumn: leaves), and holiday decorations on `holiday_for(tick)` days (e.g. winter holiday: tree/lights on the map and a festive panel tint). Theme follows the viewed tick in live AND replay scrub (scrubbing across a season/year boundary visibly changes the theme), deterministic for the same tick+clock, no `Math.random`, legible (respect the D88-D5/D6 rules); `examples/bridge/server.py` may pass the clock fields the report/world already carry; no `src/` change. Unit tests (tick → season/holiday/palette mapping, replay-scrub consistency); `RUN_GUIDE.md` §12 note; **`examples/`-only → cleanup-skip eligible per D84-D1**; runs immediately after D96 (+cleanup-D96), before D97. |
| 2 | **D97 — Age, gender, life stages** (decision 4 start) — **PROMOTED 2026-12-29 (active, see `TASKS.md`)** | Add `birth_tick` and `gender` to the agent model (`AgentSeed` → node prop → seed/worldgen; gender values recorded at promotion — recommended `female`/`male`, assigned deterministically from a new RNG stream / index so existing draw order is preserved per D73). `age_days`/`stage` derived at tick `t` (never stored stale); `status` stays `alive`. Render age/stage (and gender where it belongs) in the agent's own `AGENT` line and the derived `godzina`/day-night phase in the day header (a declared prompt change → pair); **night is felt but not social**: the bounded day/night rule is circadian — resting at night recovers energy faster / activity at night costs more (pure `character.py` rule, no social outcome). Descriptive first otherwise (behaviour rules land with the gates that need them — childhood in D101, courtship in D99). Consistency: `birth_tick ≤ tick`, gender in the closed set (D97-D3 reconciliation, 2026-12-29: `birth_tick` may be negative — born before world tick 0; `birth_tick ≥ 0` would keep every seeded agent a child for 6,400 ticks at the defaults, so no adult could ever appear). Worldgen/scenario regeneration declared → `pair_required` + recorded pair. Scope `src/` + tests. |
| 3 | **D98 — Old-age death and memory** (decisions 2, 3) — **PROMOTED 2026-12-29 (active, see `TASKS.md`; template id reconciled to `T28_death.cypher` — `T26_*` collides with the existing read template)** | Deterministic old-age mortality rule (pure function of a seed-derived roll + age threshold, rolled per day; **no other death causes in this gate** — starvation/accident/illness/violence noted as future directions in BACKLOG) + a new static write template (e.g. `T26_death.cypher`) in one turn commit: `status='dead'`, `died_tick`, close any open `LOCATED_IN`, clear journey props, write a `death` Event at the location (witnessed like speech), drop owned gold/items at the location, open tasks of the dead agent reassigned to a co-located living adult when one exists else `failed`, `KNOWS`/`CALLS`/family ties kept as memory. Engine exclusions: activation/routine/S2 rotation skip dead agents, validators refuse actions by/against a dead agent with typed codes (`E_AGENT_DEAD`), `Player` bound to a dead agent gets a typed refusal (binding stays; rewind restores), `at(agent…)` conditions false for the dead. INVs/C-checks extended (dead ⇒ no open LOCATED_IN, `died_tick` set, no open task assigned), replay/digest determinism. Tests (threshold death, deterministic roll, no open LOCATED_IN, exclusions, player receipt, consistency green). Scope `src/` + tests. |
| 4 | **D99 — Romance: attraction, courtship, partnership** (decision 4, step 1) — **PROMOTED 2026-12-29 (active, see `TASKS.md`)** | A real relationship layer above `KNOWS` trust/affinity: a symmetric partnership relation (e.g. `PARTNER` edge with `since_tick`, one active partner per living agent unless decided otherwise) reached only through **agent-driven courtship**: a typed action to court/propose (e.g. `COURT` / `PROPOSE_PARTNERSHIP`) that requires two co-located living **adults** and **mutual consent** (a handshake of decisions — offer + accept — not an automatic roll), with affinity/trust thresholds gating the affordance; refusal is a normal outcome; kinship/consent rules declared (no close-kin pairing once D101 tracks kinship). Prompt clause + affordances; rendering (partner status where it belongs); consistency (symmetric, both alive, both adults, one active partner); tests baseline-failing; `pair_required` + recorded pair. Scope `src/` + tests. |
| 5 | **D100 — Intimacy and conception** (decision 4, step 2) | The private, consensual act between partners — a typed action (with a consent handshake like D99), requiring both partners co-located, both living adults; writes a **PRIVATE** Event (D59-D4 witnesses suppressed, trace remains host evidence); deterministic **conception roll** from the seed conditional on mother's age/energy/health and a per-pair cooldown; on conception the mother gains a pregnancy state (`pregnant_since`, `due_tick`, `father_key`; carried on the node or a `PREGNANT_WITH` edge — decide at promotion), with bounded energy/mood modifiers; consistency checks (pregnancy only on a living adult female with a partner/father; dates sane); tests (determinism, consent, privacy, conception odds bounded, cooldown); `pair_required` + pair if prompts/behaviour move. Scope `src/` + tests. |
| 6 | **D101 — Pregnancy, birth, childhood** (decision 4, step 3) | Pregnancy runs to term deterministically over its duration (days): mother's state/energy evolves, visible changes (who can perceive it — public/LOCATION rule), edge cases (mother dies while pregnant — pregnancy ends, recorded). At the due tick a `birth` Event fires at the mother's location and a child `:Entity:Agent` is created through a static template (e.g. `T27_birth.cypher`): deterministic key (`agent_%04d`, next above the highest ever), gender, name (decide: given by parents via a decision or the deterministic pool), `birth_tick = tick`, `status='alive'`, initial `LOCATED_IN` at the mother's location, inherited `traits` only, `KNOWS` + name claims to both parents and vice versa, **kinship edges** (parent↔child, sibling; needed for consent/incest rules), childhood stage: minors cannot take adult actions (bounded affordance/validator rules), stage transitions as age crosses thresholds. **Roster becomes dynamic**: the engine must refresh its agent pools (activation, S2 rotation, player bindings, demo roster) from the graph/committed set — no stale `self.agents` snapshot. INVs/C-checks extended, replay/digest determinism. Tests (full chain relationship → intimacy → conception → pregnancy → birth; determinism; kinship; minors' rules; dynamic roster; replay). Scope `src/` + tests. |
| 7 | **D102 — Founding locations as a construction process** (no shortcuts) | World growth as real work, not an instant spawn: a construction **project** entity (worksite) started by a living adult at their current location through a typed action (working name `PLAN_BUILDING` / `START_WORK`: name 1..40 validated, kind bounded, gold/material cost paid up front), with `required_effort`; co-located living **adult** agents contribute via a typed action (e.g. `WORK` / `CONTRIBUTE`) that advances `progress` per turn/tick; on completion a static template creates the `Location` (deterministic key `loc_%04d` above the highest ever) and a `CONNECTS` route to the site's parent location (default `travel_ticks`), plus a `founded` Event; a worksite is visible/usable (rendered as a project, agents can join), can stall if nobody works, and has a declared abandonment rule; per-world location cap; validators (alive, adult, not in transit, cost affordable, cap) with typed refusals; coordinates via the D60 adapter when supported. Consistency: routes reachable, projects reference existing locations/agents; tests (start → contribute over ticks → completion creates the room and route; `MOVE_TO` after; cap/cost/transit refusals; replay determinism; C-checks green; demo snapshot shows the project and then the room). Scope `src/` + tests. |
| 8 | **D103 — Life and growth observability + demo + verification run** | Surface the living world: report/trace fields and additive society metrics (population alive/dead/born by stage and gender, relationships, pregnancies, births, deaths, worksites/locations; generations), a long-horizon **verification run** with a compressed calendar (e.g. small `days_per_year`/`ticks_per_day`) that actually demonstrates the chain — partnership → intimacy → pregnancy → birth → growth, a death, and a completed building project — counts table with zeros stated as negative results, D71/D77 metric set for regressions and a provider pair if prompts moved; demo rider (town2d/society: age/stage/gender, partner/pregnancy, birth/death/founded events in the timeline, projects and new rooms appearing — `examples/`); `RUN_GUIDE.md` §12; consistency check green on the final graph. Scope `src/` + tests (+ small `examples/` rider, disclose). |

**Cross-cutting rules.** One gate + its cleanup at a time; each gate: fresh read-only survey first
(`/survey-src`), contract in `TASKS.md` with baseline-failing tests, `src/` gate → full cleanup
(D84-D1); all writes through static Cypher templates + gatekeeper (one turn commit, replay-safe,
digest discipline); deterministic RNG only via `simulation/rng.py`, no wall clock; derived state
(age, year, stage) computed from tick — stored only where a temporal fact needs it (`birth_tick`,
`died_tick`, pregnancy dates); **no shortcuts**: life and world events are agent-driven, multi-step
processes with consent/effort/cost — an instant spawn is a rejected design; every prompt/fixture
move → `pair_required` + recorded 80-tick pair (D77 protocol v2, D79/D80 12 M budget cap, actual
counts disclosed); worldgen RNG draw order preserved or an explicit new-stream salt (D73 lesson);
consistency C01–C14 stay green and new invariants are added in the same gate; no silent weakening
of existing gates.

**Owner decisions recorded 2026-12-27:**
1. **Time scale — B**: `days_per_year` configurable in `Settings` (recommended default ~20 →
   1 year = 400 ticks at 20 ticks/day; demo/tests compress the calendar, e.g. `ticks_per_day=8`,
   `days_per_year=4` → 1 year = 32 ticks); year/day-of-year/season/age derived, never stored.
2. **Death causes**: old-age mortality only for now; starvation, accidents/illness and violence are
   noted as **future directions** (backlog, not part of D98).
3. **Dead agents**: kept in the graph as memory (`status='dead'`, `died_tick`, `KNOWS`/`CALLS`/
   kinship kept; no open `LOCATED_IN`; open tasks reassigned to a co-located living adult else
   `failed`; gold/items dropped at the place of death; `Player` bound to a dead agent → typed
   refusal, binding stays).
4. **Gender + natural reproduction**: add a **gender** field; the reproductive path is the whole
   process — **relationship → intimacy → pregnancy → birth** — with no shortcuts; a huge gate is
   acceptable; the simulation is to be as natural as possible.

**Architect decisions on the owner's delegation ("go with your gut", 2026-12-27) — recorded:**

1. **Gender**: `female` / `male` on the agent model, assigned deterministically from a new RNG
   stream in `worldgen` (existing draws byte-identical); female is the birth mother, male the
   father; rendered alongside age/stage.
2. **Partnership (D99)**: consent handshake — an offer action (`COURT`/`PROPOSE_PARTNERSHIP`) and
   an accept action; both co-located, living **adults**; mutual affinity/trust thresholds gate the
   affordance only (never the outcome); one active partner per living agent; a simple dissolve
   action (`BREAK_UP`) exists; no close-kin pairing once D101 tracks kinship; refusal is a normal
   outcome and writes nothing.
3. **Intimacy and conception (D100)**: explicit consent handshake between partners, co-located,
   adults, **PRIVATE** Event (witnesses suppressed; trace is host evidence); conception is a
   seeded, deterministic roll per act (bounded probability, e.g. ~0.2, modulated by the mother's
   age/energy; per-pair cooldown in days) — an act is a decision, a pregnancy is a consequence;
   never a scripted baby.
4. **Pregnancy and birth (D101)**: duration expressed against the calendar — 9 "months" = `0.75 ×
   days_per_year` days (default 20 days/year → 15 days = 300 ticks at 20 ticks/day; compressed
   demo calendars scale it). Mother and father know from conception; co-located agents can
   perceive the pregnancy once it shows (after ~1/3 of term, `LOCATION` visibility rule). If the
   mother dies while pregnant the pregnancy is lost (recorded `pregnancy_lost` event, no child).
   **The parents name the child**: a parent co-located with the newborn may use a name action
   (`NAME_CHILD`, 1..40 validated) within a window (~1 day) — sets the child's true name and the
   parents' name claim; after the window a deterministic pool name is the fallback so the world
   never stalls.
5. **Childhood**: minors can talk, move, wait, improvise and handle items (`SPEAK_TO`, `MOVE_TO`,
   `WAIT`, `IMPROVISE`, `INTERACT_WITH`), and cannot `PAY_GOLD`, `BEGIN_TASK`, `COMPLETE_TASK`,
   `COURT`, `INTIMACY`, `WORK`, `FOUND`/`NAME_CHILD`; growth into adulthood at the age threshold;
   explicit child-care mechanics are parked (parents may act caringly; nothing forces it).
6. **Founding a location (D102)**: a construction **worksite** started by a living adult at their
   current location (`PLAN_BUILDING`: validated name, kind ∈ building kinds, gold cost e.g. 20
   paid up front, `required_effort` e.g. 20); co-located living adults contribute with a `WORK`
   action (+1 progress per contributor turn) over ticks; completion creates the `Location`
   (`loc_%04d`), a `CONNECTS` route to the site's parent location (default `travel_ticks` 2) and
   a `founded` Event; worksites are visible/usable and persist until completed (decay/abandonment
   parked as a future direction); per-world location cap; coordinates via D60 adapter when
   supported.
7. **Fixtures**: ages + gender seeded in `worldgen` from a new deterministic stream (existing
   fields byte-identical), `scenarios/scale-20.json` regenerated with a declared `pair_required`
   pair.
8. **Day/night cycle**: derived in D96 (`hour_of_day` 0–23, `is_night` window, existing phases);
   rendered in the day header + circadian energy rule in D97 (pair); visual night shading in the
   D103 demo rider.
9. **Demo surfaces**: D103 rider (age/stage/gender, partner/pregnancy, birth/death/founded
   events, worksites/new rooms, night shading).
10. **Guiding principle (owner 2026-12-27)**: the simulation is to feel organic — **the engine
    supplies the tools (typed actions), enforces what is possible and what is knowable, and
    records consequences deterministically; the agents' decisions and dialogue supply the
    creativity.** Physical processes may be engine-timed (ageing, day/night, pregnancy term,
    growth, mortality roll, work progress); social outcomes (pairing, consent, intimacy, naming,
    working, founding) must be agent decisions. No shortcut: an instant, decision-free social or
    world outcome is a rejected design.

11. **Demo clock theme (owner request 2026-12-27)**: the example implementation consumes the D96 clock view — day/night (sky/palette/night overlay/lamps) and season + holiday decorations (snow and winter-holiday lights in winter, bloom in spring, warmth in summer, leaves in autumn) — in both demo views, tick-driven and replay-scrub aware, deterministic, legibility rules respected. Delivered as **D96-a** (`examples/`-only, cleanup-skip) right after D96 so the demo shows the clock before the rest of the living-world work.

**Clock boundary — engine logical time vs host wall time (architect decision, 2026-12-27, on the
owner's question):** there are two clocks and only one may drive behaviour.

- **In scope: the engine's logical calendar.** Time = the absolute tick; day/phase (D44/D57) and the
  new D96 calendar (year, day-of-year, season, `hour_of_day`, `is_night`) are derived from the tick
  and configuration (`ticks_per_day` today; add `days_per_year` and the night window in D96, both
  fail-closed validated and pinned in the session manifest like `ticks_per_day` — `rewind` already
  refuses a mismatched clock, `api/engine.py:1178-1182`). Behavioural durations (age, pregnancy
  term, mortality roll, worksite effort, day/night energy) read this clock. **The engine never
  reads a wall clock for state**: `TickReport.started_at`/`finished_at` and `tick_duration_ms` are
  observability and excluded from `deterministic_digest()` (`domain/decision.py:613-628`);
  external-event `occurred_at` is tick-derived (`EXTERNAL_EVENT_EPOCH + timedelta(seconds=tick)`,
  `orchestrator/tick_helpers.py:34-36`).
- **Out of scope: host wall time, pacing and environment visuals.** The host decides when a tick
  happens (D55 host-paced `step()`/`run_tick()`: a tick can be 100 ms or 10 s of wall time), owns
  real date/time, scene lighting, weather and any real-world day/night rendering. The same split as
  D60 geometry: the adapter/host maps the engine's logical clock/coordinates onto its environment.
- **Resolving a decoupled external day/night cycle:** (i) **recommended — the host renders from the
  engine clock**: D96 exposes a read-only clock view (pure `clock_for(tick, config)` helper +
  digest-excluded additive fields on `TickReport` — `day`, `year`, `day_of_year`, `season`,
  `phase`, `hour_of_day`, `is_night` — and the same in the world snapshot / demo bridge), so the
  host animates its sun/light from `hour_of_day`/`is_night` and there is one authority; (ii) if
  the host's environment must inject its own light/weather moments (eclipse, storm, early night),
  it submits them as tick-stamped **external events through the D54 ingress**
  (`supports_external_events`) — recorded, deterministic, replayable; (iii) a host that wants a
  different calendar configures it at construction/session (`ticks_per_day`, `days_per_year`, night
  window) — the manifest pins it. **Forbidden:** a mid-session mutable `set_time()` API, two clocks
  both driving behaviour, or any engine wall-clock read. A `supports_clock` adapter capability
  (engine asks the host for the time) is **parked/not recommended** — two authorities, replay risk;
  if a host really owns the clock, it sends tick-stamped time events instead.
- **API to add in D96 (small):** configuration via `Settings`/env and `create_engine(...)` (validated
  clock config); a read-only clock view exported from `socius_engine.api` + additive
  digest-excluded `TickReport` fields; session manifest pins the clock config; `API.md` updated and
  the D86-a pinned-names test (`test_d86a_docs_truth.py`, 52 names) extended for the new public
  names. No write API for time inside a session.

**Promotion rule.** Promote one gate at a time into `docs/engineering/TASKS.md` **after the current
queue clears** (D93 speech truth active → D94 player as distinct speaker → D95 dispatch/run health),
with the remaining open decisions for that gate answered and the architect's decisions recorded;
a fresh `/survey-src` pass precedes the first promotion. Nothing here is authorized now.

---

## Scenario generator (owner idea 2026-12-27; owner decision 2026-12-28: a separate part outside the engine, after the Living world roadmap) — queued; NOT authorized until then

**Owner direction 2026-12-27:** "I was thinking about a scenario generator." Parked the same day.
**Owner decision 2026-12-28:** the scenario generator is a **separate part, not included in the
engine itself — kind of how the example implementations are** (`examples/`), and the architect
has permission to **start it after the current roadmap** (D93 → … → D103 + their cleanups).
So it is **queued** (not parked): the gate is promoted after **D103 + cleanup-D103**, with a
fresh read-only survey and its contract written then. Nothing here is authorized before that.

**Verified tree facts (`main` @ `871b3d2`, 2026-12-27):**

- A deterministic world generator already exists: `socius gen-world`
  (`src/socius_engine/cli/commands/gen_world.py`) → `simulation/worldgen.py::generate_fixture`
  (428 lines; options `--agents`, `--seed`, `--cognitive-ratio`, `--locations`, `--out`).
- `scenarios/scale-20.json` is **generated, not hand-authored** — byte-identical to
  `generate_fixture(20, seed=42, cognitive_ratio=0.25, locations=4)` (verified 2026-12-27).
  `scenarios/generated/scale-42.json` is the 200-agent `--scenario scale` output
  (`cli/commands/common.py::scenario_path`).
- `world/demo_v1.json` is the only hand-authored world (3 agents, 6 `ambient_beats`, 16
  `intent_synonyms`, 2 events).
- What `generate_fixture` emits today: N agents (200-name Polish pool, 6 roles cycled, RNG
  mood/energy/gold, `traits: []`); locations cycling `tavern/market/road/room`; round-robin
  placement (`i % n_locs`); `LOCATED_IN`; **one `KNOWS` chain** `i → i-1`; a `CONNECTS` chain;
  `cognitive_ratio` tasks all of the single archetype `Zadanie i` + `Przedmiot i` + `item_owned`
  condition; one `PRACUJE_W` fact per agent; `ambient_beats: []`, `intent_synonyms: []`,
  `events: []`.
- Supported by `WorldFixture` but unused by the generator: the other declarative condition kinds
  (`at`, `item_at`, `debt_amount`; `domain/conditions.py`), ambient beats (D46), intent synonyms
  (D52), seeded events, belief visibility (`SECRET`/`PRIVATE`/`OWNER`).

**The gap.** The generator produces a *population*, not a *scenario*: no communities/clusters or
hubs (KNOWS is one chain — the "ring" the owner saw; D91's emergent edges grow only from
interaction), no hostile seeds, no multi-hop routes beyond a chain, one task archetype, no beats,
no intent table, no seeded narrative.

**Owner decision 2026-12-28 — shape: a standalone generator outside the engine (new shape D).**
Nothing in `src/socius_engine` changes: no `gen-world` extension, no new engine CLI, no change to
`simulation/worldgen.py` or to `scenarios/scale-20.json` (which stays byte-identical: it backs
the recorded pairs, mock baselines and the demo). The generator lives **side-by-side with the
demo**, e.g. `examples/scenario_gen/` — a small Python script/module (stdlib + the engine's public
`WorldFixture` model for load validation, the same way `examples/bridge/` uses `socius_engine.api`)
invoked directly (`python examples/scenario_gen/...`), emitting `WorldFixture`-valid JSON files
under a chosen output path (default `scenarios/generated/`). It may import public `socius_engine`
models but the engine never imports it; an `examples/`-only gate is **cleanup-skip eligible per
D84-D1** (tests under `tests/unit/` and a `RUN_GUIDE.md`/docs note allowed).

**What it generates (richness over `generate_fixture`):** the *scenario* layer the engine's scale
fixture lacks — a named scenario with a theme/template (e.g. village / town / feud / market day),
richer social topology (communities/clusters, hubs, degree-bounded KNOWS, some hostile/negative
ties instead of the single chain), multi-hop `CONNECTS` routes, varied tasks across all four
declarative condition kinds (`at`, `item_at`, `item_owned`, `debt_amount`; `domain/conditions.py`)
with real titles/descriptions, `ambient_beats` (D46), `intent_synonyms` (D52), seeded events/facts
plus belief visibility (`SECRET`/`PRIVATE`/`OWNER`), and — because it runs after the Living world
roadmap — the then-current fixture fields (ages, gender, generations: D97+). Deterministic from a
seed; every output validated by `WorldFixture`; committed sample scenarios; `generate_fixture`
stays untouched.

**Open questions (answer at promotion, after D103):**

1. **Templates / catalog** — which scenario archetypes ship, and how many committed samples
   (e.g. 3–5: village, town market, feud, winter…)?
2. **Fixture or story** — fixture-only or also seeded events/beats/quests (recommended: both,
   bounded — a scenario is a fixture + optional beats/intents/events)?
3. **Location & invocation** — `examples/scenario_gen/` + plain `python` script (recommended, per
   the owner's "like example implementations") vs a top-level `tools/` helper?
4. **Provider probe?** — an optional recorded 80-tick arm on a generated scenario later (a
   measurement/verification gate, not part of the generator gate); the default in the generator
   gate is deterministic + mock evidence only.
5. **One gate or two** — generator core (templates + validation + committed samples + tests), and
   optionally a later catalog/demo/pair gate.

**Scope expectation if promoted:** `examples/**` + `tests/unit/**` + docs → `examples/`-only gate,
cleanup-skip eligible (D84-D1); no `src/`, no change to `world/demo_v1.json` or
`scenarios/scale-20.json`; deterministic golden tests (same seed → same JSON), validation of every
generated scenario by `WorldFixture`, no new dependency.

**Promotion rule:** promote into `docs/engineering/TASKS.md` after **D103 + cleanup-D103** (and
any owner priority change), with a fresh `/survey-src` if engine-side fixture fields changed (D97+)
and the questions above answered.

---

## Engine state evaluation (2026-12-23) — candidate gates parked; NOT authorized

**Provenance.** Two read-only `src-surveyor` passes on `main` @ `93f4635` (whole-`src` inventory +
claim-vs-tree evaluation), spot-checked by the architect; full detail in
[`SRC_SURVEY.md`](SRC_SURVEY.md) § "Latest survey — 2026-12-23". Verdict: the engine's headline
claims hold in the tree (determinism, isolation, S2 dispatch, adapters/API/participant/geometry/
scale/clock, recorded probe numbers all reconcile with the artefacts); the gaps are **process and
truth-in-docs**, not behaviour. Code/doc candidates are registered as TD-229..TD-238. Nothing below
is authorized — the owner names the next gate.

### D87 — two read-only demos (town 2D + society view) — PROMOTED (active, see TASKS.md)

Owner decision 2026-12-23 (after seeing the live run via `/tmp/api_demo.py`): two demos to feel the
engine — an interactive realtime 2D town (agents as simple squares; actions, dialogue and the
per-command `rationale` as “thoughts”) and a society view (trust, tasks, speech, activation, S2).
The barebones rule is respected by keeping **everything in `examples/`** as read-only consumers of
the D58 trace cursor + read-only graph reads, one stdlib host bridge, no new deps, no `src/`
change. Promoted as **D87** in `TASKS.md` on 2026-12-23 (D87-D1..D9). Not a thesis deliverable.

### D88 — demo playback controls + legibility pass — PROMOTED (active, see TASKS.md)

Owner decisions 2026-12-23: stop/pause the live sim and scrub replays back/forward (D88-D2..D4),
and fix the town 2D density shown in the owner's screenshot (40-bubble pile-up, colliding labels,
rooms swallowed — D88-D5/D6). Promoted as **D88** in `TASKS.md`; examples-only, no `src/` change.

### D89 — indefinite runs, demo-only — PROMOTED (active, see TASKS.md)

**Owner decision 2026-12-23: scope indefinite runs to the demo only — no `src/` change.**
Unlimited runs are a host-loop property: the engine has no tick ceiling; the bridge already has
`--ticks 0` = run until interrupted (`examples/bridge/server.py:909-912`) and D88 adds the graceful
stop. So D89 is an **examples/tests/docs-only gate (cleanup-skip eligible)**:

- bridge: `--max-wall-minutes` guard (covers S1+S2) and optional `--max-tokens` via the
  `create_engine(inference=…)` override (S1 only — S2 builds its own client: disclose or rely on
  wall-time) → stop through the D88 control path with `stopped_reason`; `/api/health` shows uptime,
  tick + world day, trace bytes, RSS, token counter;
- soak proof in `tests/` (mock, no DB/LLM): 400+ ticks past day rollover (day 20+), task
  accumulation, measured retention, digest stability;
- `RUN_GUIDE.md` §12: "run until you stop", practical limits, measured numbers.

**Not in scope (deliberately, `src/`):** the engine keeps every tick in memory (`SociusEngine._reports`
at `api/engine.py:328,1077`; `tick_decisions` / `tick_degraded_reports` / `tick_player_turns` at
`orchestrator/tick_engine.py:172-175,574-576`) with no retention policy — needed by
`save_session`/`rewind` from tick 0. Estimate from the live trace: ≈6 MB trace/hour and very roughly
10–25 MB RAM/hour at budget 8; the soak measures it. If the measured growth justifies a retention
policy, that is a separate `src/` code gate (TD candidate), decided by numbers — **not** part of
D89. The CLI (`socius run --ticks 0` = unlimited) is likewise out of scope.

### D90 — host transport for non-Python clients (candidate; NOT authorized)

Owner question 2026-12-23 ("use the engine in a .NET project?"). Fact in the tree: the engine ships
no wire transport (`API.md:258-260` — in-process Python API + JSONL + CLI only); `ARCHITECTURE.md:100`
already lists `WF_05 | Integracja API | REST or WebSocket | Should`. A non-Python host would talk to
a **Python host process** wrapping `socius_engine.api`: options were (A) HTTP/JSON host, (B) stdio
JSON-lines host (simplest embed, stdlib-only, no auth — process boundary is the trust boundary),
(C) read-only .NET over Neo4j + trace, (D) pythonnet (not recommended). **Open question for the
owner: stdio-first or HTTP-first?** Recommended first step: a stdio JSON-lines host with a schema
doc (`seed/create/step/run/say/act/event/feed/world/control/close`) + tests without DB/LLM; an HTTP
variant later would satisfy WF_05. `examples/bridge/server.py` is a demo contract — not a product
API. Scope touches `src/` (or a new package) if promoted → normal code gate with cleanup.

### D88-a — live rewind-and-continue — PROMOTED (active, see TASKS.md)

After pausing/stopping a live run, rewind the session to an earlier tick and continue stepping
from there (what if Kael had answered differently?). Engine support exists (D55
`SociusEngine.rewind(tick, session_dir=...)` + `save_session`), but the bridge would have to save
a session bundle on stop, validate the digest chain, reset the world and resume — a behaviour
change beyond playback, hence parked for an explicit owner decision.

### D86-a — docs & claims truth pass — PROMOTED (active, see TASKS.md)

Fix the verified stale statements so the headline documents match the tree: README:102-103 (ro/rw
role split is implemented, not M5 future work), README:42 (scale numbers vs `benchmarks/scale.json`
1000-agent row: `wall_s 252.73`, `active_ratio 0.0982`), README:40/132 point-in-time text,
`docs/engineering/ARCHITECTURE.md:6` status and `:31` `view` (TUI) wording, README:151 viewer-profile
services, the "replay/mock profile" phrase (no `replay` profile exists); decide `socius replay
--into-session` (implement on `TickEngine(replay=True)` or drop the flag — TD-229); document the 8
undocumented `api.__all__` names (TD-236); fix the stale module docstrings (TD-237) and annotate
`part3-inference-ft.md:412` as a plan, not implemented (TD-232). Docs/tests-only; no `src/`
behaviour change beyond removing a dead CLI flag; one recorded verification pass.

### D86-b — CI enforcement — PROMOTED (active, see TASKS.md)

`.github/workflows/ci.yml:3-4` is `workflow_dispatch` only (never on push/PR) and the unit job
(`:42`) runs `tests/unit` only: `tests/contract` (15), `tests/e2e` (3) and `make coverage-ratchet`
run in no CI job, while README/Makefile advertise `test-fast` as the Docker-free gate. Decide: add
`tests/contract` + `tests/e2e` + `make coverage-ratchet` to CI, and either restore a push/PR
trigger or document explicitly why CI is dispatch-only next to the "all CI jobs green" claims.
Touches `.github/workflows/**` + docs (workflow files; no `src/`).

### Parked with the evaluation (not authorized)

- **TD-230** (`orchestrator/conflict_suite.py` inline Cypher + direct `Writer` calls — the only
  non-`graph/` allow-listed module): architecture-exception hygiene; code gate if wanted.
- **TD-231/232/233/234/235/237** (dormant retriever/serializer surface, grammar helpers, dead
  domain/telemetry surface, unread Settings/budget fields, `SECRET` visibility note, docstring
  sweep): a future source-hygiene wave like D82.
- **D17 second provider** (needs an API key/network); **D69** (PyPI/advisory-DB network);
  **D85-a** signed human approval (policy); **D85-b** config manifest + engine decoupling.

## Slide-truth roadmap (owner decision, 2026-12-19) — TOP PRIORITY

The owner asked that the claims made on the project slides ("czym ma być / po co / jak działa") become
**true in the tree**. The 2026-12-19 source survey ([`SRC_SURVEY.md`](SRC_SURVEY.md)) located the gaps
and they are split into six ordered gates. **One gate is active at a time**; each feature gate is
followed by its cleanup gate. D34 is promoted and active; the rest stay parked — **not authorized** —
until the architect promotes each into `TASKS.md`.

| Order | Gate | Slide claim it makes true |
|---|---|---|
| 0 | **D41** (PROMOTED, active — owner put it before the roadmap) | (not a slide claim) decision-contract robustness: fix the measured degradation classes (alias keys, missing action `type`, invalid `tone`) + a recorded provider pair |
| 1 | **D34** (merged `749f5ee`; cleanup-D34 merged `9d1067c`) | Slajd 3.5 — System 2 asynchronously tidies memory (S2 commit really writes and is honestly counted) |
| 2 | **D36** | Slajd 2.3 — agent knows only what it saw/heard; Slajd 3.1 — only stimulated agents wake (isolation correctness + tick riders) |
| 3 | **D35** | Slajd 1.3 — subjective memory: facts vs beliefs, mistakes, lies, gossip (belief/perception writes + witness-scoped speech) |
| 4 | **D38** | Slajd 3.5 — System 2 updates long-term relations; Slajd 1.2 — relations matter |
| 5 | **D39** | Slajd 1.2 — personalities, needs, relations drive decisions |
| 6 | **D37** | Slajd 2.4 — computational scalability (product-CLI batching parity, test gaps) |

**Why this order.** D34 makes S2 writes real (nothing downstream can be observed otherwise); D36 makes
the context an agent sees correct and fail-closed (the substrate for beliefs); D35 adds the
belief/perception writes plus witness scoping that Slajd 1.3 claims; D38 lets S2 and the engine change
relationships; D39 makes personality/needs visible and dynamic; D37 closes CLI/batching parity so the
scalability claim holds on the product path.

**Slide wording exception (not code).** "Event Sourcing" is not what the tree does: state is a mutable
versioned graph plus an event log, and replay verifies recorded decisions/digests — state is not
rebuilt from events. Recommended: reword the slide to "dziennik zdarzeń + deterministyczny replay".
Optional **D40** (below) is the parked alternative if true event sourcing is ever wanted.

---

## Autonomy roadmap (owner decision 2026-12-20) — agents that act on their own

**The owner's goal:** a living simulation where each agent feels like its own character, moves through
the world and acts on its own — **without predefined tasks**. The slide-truth roadmap closed the
correctness/claims gap; this roadmap is about agency. It selects the parked items that serve that goal
(D1, D2, D3, D4 slice, D5, D12, D13, D14, D15, D18, D21-a, D22, D36-a, D35-a, D11, D17) and adds
five new gates (needs→drives, the `create_task` write path, the measurement suite, and — owner
direction 2026-12-20 — the action-channel split: improvised acts + declarative task conditions, and
affordances + intent resolution, `D51`/`D52` below).
active at a time**; each feature gate is followed by its cleanup; nothing after **D43** is authorized
until the architect promotes it into `TASKS.md`.

**Grounded diagnosis (2026-12-20, `main` @ `b3bc07d` + the `B_d37` run).** Direction comes only from
fixture-authored tasks (`world/demo_v1.json` `created_by: world_init|narrator`; `worldgen.py:79`); at
runtime nothing creates a task — S2 `TASK_CREATION` is refused (`synthesizer.py:402`, D38-T3),
`create_task` has no template, `Agent.goal_summary` (`models.py:92`) is never seeded/rendered/written.
A task-less agent can only `SPEAK_TO`/`MOVE_TO`/`INTERACT_WITH GIVE|TAKE`/`WAIT` (`BEGIN_TASK` needs an
existing task). D39's `mood`/`energy` are written every tick but drive nothing (the activation mood
weight needs `|delta| >= 0.1` and alone cannot reach the 1.0 threshold); committed `SPEAK_TO` does not
re-enter the event queue (D36-a), so talk is one-way; the world does not move on its own.

| Order | Gate (new) | Promotes (parked) | What it ships | Why it serves "living" |
|---|---|---|---|---|
| 0 | **D43** (active) | — | drop invalid `memory_proposals`, truthful schema | prerequisite: beliefs work without burning turns |
| 1 | **D44 — Day clock and deterministic daily plans** | **D1** (+ D18 option 3, new `create_task` write path) | derived day/phase rendered (`DZIEN n \| faza=…`), lazy per-agent-day plan → task with `due_tick`, key `daily:<day>:<agent>:<slot>`, RNG `derive_seed(session_seed, day, agent)`, ≤2 open planned tasks/agent, only solvable archetypes, one free/social slot | agents have goals **nobody authored** |
| 2 | **D45 — Needs drive behaviour** (PROMOTED, active — see `TASKS.md`) | new (follows D39); rider **D35-a** parked (not taken in D45) | needs (energy, social, purpose) decay + satisfaction from validated actions, rendered (`needs=…`), feed activation so an agent wakes because it *wants* something | characters act on their own reasons |
| 3 | **D46 — Stimulus loop and ambient world** (PROMOTED, active — see `TASKS.md`) | **D36-a**, deterministic half of **D14** (narrator-authored beats and the D18 option 2 social pull stay parked) | committed `SPEAK_TO` re-enters the queue (target + witnesses stimulated); ambient beats by the world (never puppeteering `a:kael`/`a:barris`/`a:marta`) | conversations instead of monologues |
| 4 | **D47 — Narrator-authored plans** (PROMOTED, active — see `TASKS.md`; + CI cost-hygiene rider) | **D2**, **D12**; riders **D11**, **D15** | S2 `TASK_CREATION`/`DayPlanProposal` validated (assignee, verbs, caps) with the D44 template as fallback; commit at the tick barrier; the log-based claim stated first (D11) | sampled authorship of goals, bounded |
| 5 | **D48 — Typed world effects** | **D3**, **D18 option 3**, **D4 slice** | bounded validated effects (e.g. deliver/produce/open/use) with pre/postconditions, co-location, consequence events; `gold` mutable through a validated transfer | tasks become **completable** ("deliver the herbs" finally possible) |
| 6 | **D49 — Movement realism** | **D5** | adjacency, travel time, arrival tick; `MOVE_TO` takes ticks; co-location/activation follow | agents *move through* the world |
| 7 | **D50 — Living-simulation evaluation and dialogue quality** (PROMOTED, active — see `TASKS.md`) | **D13**, **D22**, **D21-a**; rider **D17** | metric suite (task completion, non-`WAIT` turns, moves, speeches, consequence chains, social-thread survival) across four arms (no plans / deterministic plans / narrator plans / + effects); dialogue brevity+variety clause; repeat-gate recalibration; recorded provider pair(s); **degraded-rate ceiling + multi-seed protocol (seeds 3–5, per-reason breakdown, transport tracked separately and excluded, deterministic/scripted = 0) — owner decision 2026-12-21** | the claim becomes a number |
| 8 | **D51 — Improvised acts + declarative task conditions** (PROMOTED, active — see `TASKS.md`) | new; builds on **D35** witnesses, **D46** stimulus, **T12** settlement guard | `IMPROVISE` action (`what` ≤ 200 chars) → an `EventKind.ACTION` event via `T17_improv_event.cypher` (actor `PARTICIPATED_IN`, `OCCURRED_AT`, co-located witnesses via the D35-T2 logic; **no Fact, no Item, no relation, no task, no belief**; cypher/vocab-scanned; counted; stimulus-loop compatible); a task `condition` (tiny closed DSL: `at(agent, loc)`, `item_at(item, loc)`, `item_owned(item, agent)`, `debt_amount(fact, 0)`, …) compiled to a read-only `T12`-style completion guard so "deliver the herbs" needs no new verb; the prompt contract hint opens the "do something no action covers" door; **unmet-condition visibility (owner decision 2026-12-21)**: render the unmet task condition (`E_TASK_REQUIREMENT_UNMET` — `deliver_item` + target location, then the DSL) in context and decide whether it stays commit-time/degraded or becomes a repairable semantic rejection (D48 merge-record open question) | agents can do things the schema never enumerated (**"dance in the middle of a fight"**) and tasks become data-driven goals |
| 9 | **D52 — Affordances + intent resolution** (PROMOTED, active — see `TASKS.md`) | new; needs D48 effects + D51 | per-slice affordance rendering from world data (an `Item` kind offers `TAKE`/`GIVE`, a co-located agent offers `SPEAK_TO`/`GIVE`, a task with a satisfied `condition` offers `COMPLETE_TASK`); a free-verb `intent` (`{verb, object, quantity, target}`) resolved by a deterministic, per-world synonym table onto the small typed-effect set; unmapped/unavailable → typed `E_INTENT_UNSUPPORTED`, **no write**; replay records raw intent + resolved action, never re-infers; **affordances gate closure (owner decision 2026-12-21)**: offer `COMPLETE_TASK` only when its condition is satisfied | natural language in, closed writes out — "sprzedaj nóż"/"zapłać 3 grzywny" work without a verb per idea |

### Action channels — the open/closed split (owner direction, 2026-12-20)

The owner wants agents to be able to do things **no predefined action covers** (the example: an agent
decides to dance in the middle of a fight). The agreed design keeps the **write** surface closed and
opens the **observation** channel and the **goal conditions**. Every agent "idea" is routed by the
engine to exactly one of four channels; the model only proposes:

| Channel | What changes | Who can be affected | Current examples | Validation |
|---|---|---|---|---|
| 1. **World state** (typed effect) | entities/edges: `LOCATED_IN`, ownership/`gold`, task status, `KNOWS.trust/affinity` | everyone per ACL | `MOVE_TO`, `GIVE`/`TAKE` (`T10`/`T11`), `BEGIN_TASK`/`COMPLETE_TASK`, `change_relation` (`T8`), `create_task` (`T15`) | closed set of static templates, snapshot validation, optimistic version guards |
| 2. **Shared observation** (speech / improv / ambient) | an `:Event` node only + `PARTICIPATED_IN` / `OCCURRED_AT` edges | participants + co-located witnesses next tick (`ZDARZENIA`, `recent_events`, D46 stimulus queue) | `SPEAK_TO` (`T2`), **`IMPROVISE` (D51)**, ambient beat (`T16`) | bounded text, no `:Fact`, cypher/vocab scan, `EventKind` |
| 3. **Private belief** (memory) | a `KNOWS_ABOUT` edge from that agent | only the holder (its own `PRZEKONANIA`) | `memory_proposals` → `knows_about` (D35/D43) | predicate/target/evidence validated, invalid entries dropped |
| 4. **Internal state** (engine, not model) | agent props: `mood`, `energy`, `social`, `purpose` | nobody else — rendered only in the agent's own `AGENT` line | `character_tick` (`T14`), daily planner (`T15`) | pure deterministic functions, version-guarded |

**Routing rule.** A proposal that matches a declared typed effect → channel 1 (via the action schema
or, later, the D52 intent resolver); otherwise → channel 2 as an `IMPROVISE` event; a proposal about
what the agent now believes → channel 3; nothing else exists. **An unmatched idea is never a write —
at worst it is a sentence in the world's memory.** The engine models visibility + stimulus, never
"influence": whether a witness changes its decision is the model's business next turn.

**Answered at D51 promotion (2026-12-22, recorded in `TASKS.md` D51-I0):** improv cap — no numeric cap, `improv_commits` counted and a cap deferred to D52/D56 if the pair shows drift; stimulus — yes, co-located witnesses next tick, actor excluded, deterministic id, replay once; event kind — `EventKind.ACTION = "action"`; condition DSL — closed structured object with exactly four predicates (`item_at`, `item_owned`, `at`, `debt_amount`), fixture-validated, static read guards, legacy `deliver_item` compiles to `item_at`. **Original open questions (for provenance):** improv cap (e.g. one per N turns per agent if narration drifts
from goals — measure in D50 first); whether improv events wake co-located witnesses through the D46
stimulus loop (recommended yes); event kind name (`action` vs `improv`); the exact closed condition
DSL for tasks.


**Why this order.** D44 gives goals without authorship; D45 makes the agent *want* them; D46 closes the
stimulus loop so the village reacts; D47 lets the narrator author plans (sampled, so after the
deterministic template and the claim wording); D48 gives tasks real effects so they can finish; D49
makes movement believable; D50 measures it. D13's own prerequisite ("only meaningful after D1–D3
exist") is respected.

**Cross-cutting rules for every gate in this roadmap.** (1) One feature gate + its cleanup per gate.
(2) Prompt-affecting gates record a fresh provider pair (80 ticks, seed 42, `deepseek-flash`, clean
tree, resolved model id, `dirty=false`) — the recorded pair is the acceptance evidence, single-seed
caveat stated. (3) Deterministic RNG only through `simulation/rng.py`; no wall clock; all new writes go
through a static `graph/cypher/**` template and the gatekeeper. (4) A plan/task may only reference
verbs and entities that exist — no unsatisfiable tasks (the `t_seed_herbs` lesson, D18). (5) No gate
may make the narrator puppet an agent (`a:kael`/`a:barris`/`a:marta` actions stay model-authored).

**Explicitly NOT in this roadmap** (and why): **D36-b** and **D41-a** (hygiene riders, not agency);
**D40** (event sourcing — architecture alternative); **D6**, **D9**, **D10**, **D24** (other
products/deliverables); **D8** human interaction (participant mode, not agent autonomy — revisit when
the goal widens to "playable"); **D7** conversation storage (only if D46 shows threads are needed);
**D26** frozen-context probe (diagnostic — invoke only if repetition survives D50); **D19** standalone
(folded into D50 via D21-a + D22); **D11** standalone (a rider on D47); **D17** standalone (a rider on
D50); **D4** as a full ledger (only the `gold`/payment slice inside D48 — a full economy remains a
thesis-scope decision).

**Open owner decisions at promotion (recommended defaults in brackets):** `ticks_per_day` (**20** → 4
days per 80-tick run; 4 phases of 5 ticks); day derived, not stored (**derived**, idempotency from the
task key); plan count (**0–1 per agent-day, cap 2 open planned tasks**); whether the `gold`/payment
slice is acceptable given the thesis excluded economics (**yes, bounded slice in D48**); whether
narrator-authored plans (D47) are wanted at all (**yes, after the claim wording**).

---

## Integration roadmap (owner direction 2026-12-21) — external engines, embedding vectors, dual-mode drivers

**Owner direction (2026-12-21).** The engine is not to grow a built-in interactive UI. The product is a
world kernel with *vectors*: a documented seam that lets whatever a user brings — a game driver, a
game master, a physics or weather simulator, a chat server, a human at a keyboard — attach to the
engine, and lets the engine run both as a **societal batch simulation** (large-scale behaviour, the
individual is a distribution sample) and as an **interactive host-driven simulation** (a few visible
agents are the product, the rest of the society ticks in the background). The modes are two *driver
profiles* over the same kernel, not two engines: same graph, gatekeeper, validation, belief/visibility
rules, stimulus queue, derived day clock, trace and digest.

**This roadmap executes AFTER the autonomy roadmap completes** (D48 → D49 → D50 → D51 → D52, plus
each gate's cleanup). **Nothing in it is authorized until the architect promotes a gate into
`TASKS.md`**; one feature gate + its cleanup at a time, exactly like every previous roadmap.

### What already exists, and what is missing (read from the tree 2026-12-21, `main` @ `4b95ba7`)

The seam is not hypothetical — `simulation/adapter.py:1-6` already names the environment adapter as
*“the only seam between the deterministic orchestrator and any external world”*: inbound
`drain_external_events(tick)` / `get_observations(tick)`, outbound `apply_actions(tick, commands)`
with an idempotency ledger and tick-monotonicity guard (`adapter.py:196-233`), `on_tick_end`,
`get_world_snapshot`, `AdapterCapabilities`. Adapter events already enter the `EventQueue` at OBSERVE
and are frozen before activation (`tick_engine.py:235-266`); committed `WorldCommand`s go out at
DISPATCH with failures counted (`:349-363`); `run_tick` is a public async method and `run()` is a
for-loop over it (`:220-221`), so a host can drive the loop tick by tick.

What is missing, in the order it bites:

1. **Nothing loads an adapter.** `run.py:145-148` hardcodes `adapter in {"scripted", "null"}` and
   `pyproject.toml` has only the `socius` script — no entry points; `api/` is an empty package whose
   docstring says “lands in a later milestone”. A host that implements the protocol must edit `src/`.
2. **External input leaves no record.** Adapter events are ingested with `event_id=uuid4()` and
   `occurred_at=datetime.now(UTC)` (`tick_engine.py:250-262`) and never appear in `TickReport`
   (`domain/decision.py:284-326` has no `events` field; `AgentTurnReport` carries only
   `events_kept`/`events_dropped` counts). A trace from a run with an external engine cannot be audited
   or re-simulated: there is no evidence of what the outside world said, and the ids are wall-clock.
3. **Adapter failure is silent.** `drain_external_events` is wrapped in `except Exception: external = ()`
   (`tick_engine.py:238-239`) — an external engine outage is indistinguishable from a quiet tick.
4. **No tick budget.** `run_tick(..., deadline_ms: int = 5000)` is declared at `tick_engine.py:223` and
   never referenced in the body; adapter calls are awaited on the tick's critical path with no timeout.
5. **In-process only.** No transport, versioning or handshake exists (the Protocol is runtime-checkable,
   so it would mirror onto a wire).
6. **Scale is unmeasured with a provider.** `world/demo_v1.json` is 3 agents;
   `scenarios/generated/scale-42.json` is 200 agents / 20 locations / 10 tasks; `socius gen-world`
   defaults to 1000; `benchmarks/harness/scale.py` runs 200/1000-agent passes — **on the mock path only**.
   Every recorded provider arm is 3 agents. Society-level aggregates do not exist in the metric block.
7. **One global clock constant.** `TICKS_PER_DAY = 20` (`domain/day_clock.py:40`) means 1 tick = 72 world
   minutes for every mode; there is no way to give a visible cluster finer granularity.
8. **Tick latency is reported as a mean only.** `metrics.py:1451-1453` emits `tick_duration_ms_mean` /
   `_max`; in `B_d47_base` the median tick is 64 ms against an 11.7 s mean, and the top 10 of 80 ticks
   carry 64 % of wall time — a few provider wobbles move the mean by a third. No median tick metric.
9. **No human participation model.** D8 (talk to / possess / spectator) and D7 (conversation storage)
   are parked; a player today can only be an event source on the adapter vector, not an agent.

### Ordered gates

| Order | Gate (new) | Promotes (parked) | What it ships | Why it serves the direction |
|---|---|---|---|---|
| 1 | **D53 — Embedding API and adapter loading** (PROMOTED, active — see `TASKS.md`; API shape decided: Python entry points + `--adapter module:Class`; riders P1/P4/P6a named in the contract) | new; makes the D§4.1 seam loadable | documented public API in `api/`: construct the engine, drive `run_tick`, read `TickReport`/commands, register an adapter; adapter loading via an entry-point group and `--adapter module:Class`; protocol version constant + `AdapterCapabilities` handshake; a reference host loop that drives N ticks and produces the same mock trace/digest as `socius run`; existing CLI/digest behaviour unchanged; **named riders (product-readiness review 2026-12-21): P1-expanded packaging + package-data, P4-trimmed worker-only compose profile, P6a `socius_ro`/`socius_rw` DB split** | a host can embed the kernel without editing `src/` |
| 2 | **D54 — Recorded ingress, adapter failures, tick budget** (PROMOTED, active — see `TASKS.md`; digest rule decided: ingress recorded, excluded from the digest; rider P3-slice conformance kit) | new; makes external input auditable | external adapter events recorded in the trace with deterministic ids (hash of `session/tick/ordinal/payload`) and a deterministic `occurred_at` (derived from tick, not wall clock); a stated digest rule (external ingress excluded from `deterministic_digest()` like diagnostics, recorded in the report — recommended, or canonicalised into it); adapter exceptions become typed failures in `TickReport` (`adapter_failures`, reason) instead of being swallowed; `deadline_ms` enforced on `drain_external_events`/`apply_actions`/`get_world_snapshot` with a typed timeout | replay/audit shows what the outside world said; an external engine cannot corrupt the evidence or hang a tick |
| 3 | **D55 — Interactive driver profile (host-paced ticks)** (PROMOTED, active — see `TASKS.md`; interactive policy adopted: repair cap 1 + S2 off the interactive barrier, probe as evidence; D17 rider: 2-seed one-provider probe) | new; D8 prerequisite | a host-controlled loop (pause/step; tick per player action); player input delivered as an external event through the D54 ingress; **first acceptance evidence = a measured single-agent tick latency probe** (p50/p95 of a 1-actor tick, S2 on/off), plus a median-tick metric in the summary block; an interactive tick budget (repair cap 1; S2 off the barrier or throttled on interactive ticks — measured, not assumed); session save/rewind contract (graph snapshot + trace position + replay) | proves the interactive profile is usable and quantifies it instead of guessing 3–6 s |
| 4 | **D56 — Societal scale mode: off-stage routine + society metrics + provider scale probe** (PROMOTED, active — see `TASKS.md`; decisions D56-D1..D5: 20-agent provider probe / 200+ mock, deterministic engine routine pass, additive society metrics, ≤ 2.5 M-token probe budget, no dead knobs) | **D18** (off-stage routine half), rider **D17** | cheap deterministic off-stage routine so unvisited agents have continuity without a model call (D18 option 4 / routine micro-actions — no prompt change, deterministic through `simulation/rng.py`); society-level aggregate metrics block (turns/tick, task throughput per world-day, trust-graph shape, speech distribution, social-thread survival, active ratio); a **recorded provider-backed scale run** above 3 agents (size, budget, per-role model tier, wall/cost report) | turns “large-scale society” from a mock-path harness capability into an evidenced number |
| 5 | **D57 — Clock granularity for dual mode** (PROMOTED, active — see `TASKS.md`; decisions D57-D1..D5: configurable `ticks_per_day` default 20, no per-region clocks, no sub-tick profile, derived clock only) | new | configurable `ticks_per_day` (default 20 preserved) and/or an explicit sub-tick profile for the visible cluster; the clock stays derived, never stored; planner keys, `due_tick` horizons, day/phase rendering and replay identity rules follow; recorded provider pair if day rendering changes the prompt | one global 72-minute tick is the one place the two profiles genuinely conflict |
| 6 | **D58 — Multi-client frontends: fan-out, ingress, sessions** (PROMOTED, active — see `TASKS.md`; decisions D58-D1..D6: in-process + JSONL transport only, one writer with a driver lock, sidecar read-only views, client identity ≠ agent identity, no shared-graph multi-user authority, no D7 threads unless needed) | **D9** (+ **D7** if threads are needed) | one writer with many read-only views (event stream/snapshot cursor); client command ingress with idempotency keys and accepted/rejected/deferred responses; client identity ≠ agent identity; session/agent binding; reconnect + replay from cursor; backpressure so a slow client never stalls a tick | generalises one host loop into a product surface |
| 7 | **D59 — Participant mode: human as first-class participant** (PROMOTED, active — see `TASKS.md`; decisions D59-D1..D6: `Player` bound to an agent (not a special Agent), talk as a dialogue event with a human actor, possession through the normal validator/gatekeeper, `PRIVATE` speech visibility, read-only spectator via D58 read view, input queued at the tick boundary, no god mode) | **D8** (talk to / possess / spectator) | human message enters as a dialogue event with a human actor; possession issues the same typed actions through the normal validator/gatekeeper; private speech visibility; read-only spectator mode; explicit authority model (`Player` bound to an agent, not a special `Agent`) | a human *inside* the world, beyond injecting events |
| 8 | **D60 — World geometry adapter (optional)** (PROMOTED, active — see `TASKS.md`; decisions D60-D1..D5: adapter-owned coordinate mapping, optional `target_position` carried only when supplied, core stays coordinate-free, no line-of-sight in D60) | **D6** | coordinate mapping in the adapter; optional `target_position` on movement; the core stays coordinate-free; line-of-sight only if a host requires it | only when a 3D host asks |

**Riders.** D17 (multi-seed / second provider) is a rider on D55 (latency probe) and D56 (scale probe);
the median tick metric and the `tick_duration_ms` distribution note are part of D55's evidence. D7 is
promoted only as D58/D59's prerequisite; if conversation threads are not needed by then, the current
`:Event {kind:"dialogue"}` storage stays and D7 remains parked.

**Cross-cutting rules for every gate in this roadmap.** (1) One feature gate + its cleanup per gate.
(2) Prompt-affecting gates record a fresh provider pair (80 ticks, seed 42, `deepseek-flash`, clean tree,
resolved model id, `dirty=false`), single-seed caveat stated. (3) Deterministic RNG only through
`simulation/rng.py`; no wall clock in replay state; all new writes go through a static
`graph/cypher/**` template and the gatekeeper. (4) **External input is recorded before it is obeyed** — a
D53/D54 vector that leaves no evidence is not shippable. (5) An external engine may not write agent state
except through validated `WorldCommand`s; it cannot puppet an agent any more than the narrator can.
(6) The tick stays the single simulation clock; a host chooses *when* ticks run, never *what a tick is*.
(7) Working profiles are driver profiles — the kernel, the digest contract and the write surface do not
fork.

**Explicitly NOT in this roadmap** (and why): a built-in real-time UI / twitch-speed play (model latency
is the floor; the host owns the UI); a rendering or physics engine (D49/D60 are abstract); **D10**
fine-tuning and **D40** event sourcing (unchanged priorities); **D24** PDF; the full **D4** economy; a
multi-user shared-graph authority model (D9's open question, decided inside D58, not before); any
opening of the write surface; any change to the autonomy roadmap's D48–D52 scope.

**D53 API shape decided 2026-12-22 at promotion: Python library entry points + `--adapter
module:Class` (both), recorded in `TASKS.md` D53-D2.** **D54 digest rule decided 2026-12-22 at promotion: external ingress recorded on the report and
excluded from `deterministic_digest()` (like diagnostics), recorded in `TASKS.md` D54-R2.**
**D55 interactive turn policy decided 2026-12-22 at promotion: repair cap 1 + S2 off the
interactive tick barrier, with the single-actor latency probe (2 seeds, S2 off/on, budget ≤ 0.6 M
tokens) as the evidence — recorded in `TASKS.md` D55-D2/D3.**
**D56 scale size decided 2026-12-22 at promotion: 20 agents provider-backed (recorded probe, 2 seeds
42/43, one provider, budget ≤ 2.5 M tokens), 200+ agents mock — recorded in `TASKS.md` D56-D1/D4.**
**D57 clock decided 2026-12-22 at promotion: configurable `ticks_per_day`, default 20 preserved; no
per-region clocks; no sub-tick profile — recorded in `TASKS.md` D57-D1..D5.**
**Other open decisions at their gates
(recommended defaults in brackets):** D59 authority (**human = separate `Player` bound to an agent, not a special
`Agent`**); execution start (**after cleanup-D52**, or earlier only on an explicit owner decision).


---

## Run-quality roadmap (owner direction 2026-12-22) — better recorded provider runs

**Owner direction (2026-12-22).** The architect rated the recorded provider runs (the D50 matrix arms,
the D51/D52 pairs, the D55 latency probe, the D56 20-agent scale probe) using an independent read-only
`src-surveyor` reference and two feasibility passes; this roadmap is the result. **Delegated to the
architect to execute** (owner instruction 2026-12-22). **Order: after cleanup-D61 this roadmap runs
next (D71 → D77); the post-roadmap queue (D62 → D63 → D64 → D68 → D69 → D67, D66 a pointer) resumes after it,
unchanged.** One gate + its cleanup per step; **nothing is authorized until the architect promotes
each gate into `TASKS.md`**.

**What the rating found (recorded evidence at `main` @ `79b43ee`).**
- *Strengths to keep*: grounded, non-degenerate dialogue (D56: 99/113 utterances, 0 verbatim duplicates,
  six-gram reuse ≤ 1.4 %, MATTR 0.98, 42/47 threads with 18 two-speaker); task honesty 0.78/0.89 in the
  20-agent world; degradation 4.1 %/2.2 %; the `society` block exists.
- *Instrument holes*: `leakage_ratio 0.0` is a **mis-report** (exact match on 21 literal words —
  `agenta 0019`/`agent_0011` invisible); `answerhood` is addressee/tick proximity only, with false
  positives both ways, last-tick bias and same-tick replies never counted; the summary `dialogue`
  sample is a 12-row horizon slice of graph events with `target` always null; no fairness
  (`agents_silent`), thread-resolution, message-level-honesty or address-validity metric; the opener
  ratio mechanically falls with more speech (single-token opener, Polish vocatives).
- *Run defects (D56 observations)*: ids leak into speech (`agent_0011`, `agenta 0019`); English/ids
  in action summaries (`task SUCCESS`, `przybywa do loc_0003`, `Road 2`); `worldgen` recycles the demo
  first names (Kael/Barris/Marta twice) and names locations in English; 10 silent ticks then 15–20
  agents awake at once; ~43–58 % of questions answered and almost none late (a `SPEAK_TO` already
  wakes its target — the gap is model choice/salience); S2 committed one `REFLECTION` per seed and 0
  relationship deltas (one `E_UNSUPPORTED_KIND` rejection).
- *Comparability*: D56 vs the demo arms differ in scenario, roster, tick budget, batch size and task
  satisfiability (`task_claim_precision` 0.89 vs 0.17 is a world difference); D50 seed noise
  (±0.24 degraded rate) exceeds most arm deltas; D55 is a latency probe, not an interaction arm.

**Ordered gates**

| Order | Gate | Depends | Promotes | What it ships | Pair? |
|---|---|---|---|---|---|
| 1 | **D71 — Measurement truth + probe protocol v2** (DONE — merged `ae24bef`, cleanup `31d5aa5`, Round 131/132) | — | new | `id_leakage` regex (`agent_0011`/`agenta 0019`/`loc_*`/`item_*`/handles, spellings inflected and plain), `answerhood` v2 (lexical vs any, reply-is-question, tick distance, horizon disclosure), honest `dialogue` sample (harness-only target query, `sample_selection`), `society.fairness`, thread-resolution / message-level honesty / address-validity extras, roster via `scenario_effects`; `--system2-every`, S2 call/skip counters, matrix pooling; **recorded 40-tick 2-seed 20-agent probe** (`--batch-size 16`, `--pause 0`, `--system2-every 5`, `--workers 2` with two per-arm DBs or serial + recorded reason, budget ≤ 2.6 M/arm) | no prompt change → `mock_restamp`; the probe is the measurement |
| 2 | **D72 — Manifest gap closure** (DONE — merged `1b5bbf9`, cleanup `122cee4`, Round 133/134) | — | new | `tools/prompt_manifest.py`: add the behaviour knobs (activation weights/threshold/max-silence/cognitive budget/S2 cadence → e.g. an `activation_sha256` field, `MANIFEST_VERSION` 2) and one Event node + a `recent_events` stub in `_mock_context` so the `ZDARZ`/`KRAW` rendering is fingerprinted — without this a behaviour-only gate wrongly gets `mock_restamp` from V6 | no prompt change; manifest-tooling gate (`--measurement-gate` handling disclosed) |
| 3 | **D73 — Identity & naming hygiene** (DONE — merged `2ebebc0`, cleanup `7944e64`, Round 135/137; recorded pair with negative id-leakage result: 12.3 % → 16.0 %) | D71, D72 | new | show display names for referenced agents in the context **while keeping each agent id resolvable** (e.g. `AGENT agent_0011 (Barris z Rynku)` — never swap handles blindly or `E_REF_UNKNOWN_AGENT` rises); name-based Polish action summaries in `gatekeeper.py`/`writer.py` (no raw ids, no English `task SUCCESS`); `worldgen` unique first names (20 distinct; RNG draw order preserved via the documented extra-stream salt) + localised location names + regenerate `scenarios/scale-20.json` in the same commit | **pair** (mock_context + fixture) |
| 4 | **D74 — Question follow-through** (DONE — merged `6935980`, Round 138; `answered_lexical@5` 42.7 % → 69.5 %, `answered_any@5` 52.2 % → 79.0 %, `id_leakage` 16.0 % → 9.3 %) | D71, D73 | new | one shared question predicate in `src/` (so instrument and behaviour cannot drift); surface **unanswered directed questions** on the addressee's next turn (a `PYTANIA`/`PYTANIE` context block) + a prompt clause; measure `answered_lexical` before/after. (Stimulus priority rejected: a `SPEAK_TO` already wakes its target, `event_priority` is unpopulated and the weight is already ≥ threshold.) | **pair** |
| 5 | **D75 — Staggered activation (per-tick active budget)** (DONE — merged `b538825`, cleanup `56074fd`, Round 140/141; max active 20 → 8, tokens halved, degraded 6.21 % → 2.25 %, negatives disclosed) | D72 | new | reuse `ActivationScheduler(cognitive_budget=N)` (or an explicit `max_active_per_tick`) as a recorded per-tick active cap in `ab_external`/engine so a quiet 20-agent world paces its day instead of 10 silent ticks then all awake; record the knob in the summary; report the activation histogram and `agents_silent` | **pair** (behaviour; D72 makes eligibility honest) |
| 6 | **D76 — S2 short-horizon social updating** (DONE — merged `32ec76b`, cleanup `c74b68a`, Round 142/144; contract visibility fixed: S2 commits 5/15 → 14/14, evidence rejections 9 → 0; **RELATIONSHIP_DELTA 0 — negative result recorded**) | D72, D73 | new | make the `RELATIONSHIP_DELTA` payload contract visible to `json_schema` providers (S2 context block — the contract hint is **not sent** when `supports_json_schema` is True) + `scope=AGENT` wording; measure relationship deltas or record the negative | **pair** |
| 7 | **D77 — Verification probe at protocol v2** (DONE — merged `9355b9e`, cleanup `ac2267d`, Round 146/147; closes the roadmap: tokens/tick −41 %, answerhood +12.9 pt, max active 20 → 8; negatives: speech id leakage 19 % → 26 %, `RELATIONSHIP_DELTA` 0) | D71, D73–D76 | new | the same probe protocol as D71 with everything in (D73–D76); a D71-baseline vs D77-post table (`id_leakage`, `answered_lexical`, `agents_silent`, activation spread, relationship deltas) with the honest reading; closes the roadmap | measurement gate |

**Decisions recorded at drafting (architect, 2026-12-22):**
- **Instruments before behaviour** (D71 first); no later gate may claim a quality improvement without the D71 metrics.
- **D72 before any behaviour gate** — V6 returns `mock_restamp` for a behaviour-only gate because the activation knobs and the Event rendering are outside the manifest; fix the classifier before relying on it.
- **No thresholds**: every quality number is reported; a zero is a negative result (the activation-evidence policy).
- **`recent_events.cypher` stays untouched** (it is on the S1 prompt path) — a harness-only read query carries the target.
- **Rejected during the survey**: stimulus priority (the target already wakes); changing the anti-starvation modulus or adding a signal weight (does not address the needs-driven phase transition; breaks pinned weight tables); swapping whole handles for names without keeping the id resolvable; changing `worldgen` RNG draw order.
- **`--workers 2` needs two pre-provisioned per-arm databases** (nothing in-repo creates one) — else serial with the V6 reason recorded.
- **Provider-pair policy**: D71, D72 and D77 are measurement/manifest gates (no prompt change); D73–D76 each move the prompt and carry one recorded pair (80 ticks, seed 42 per the cross-cutting rule, with `--batch-size 16` / `--pause 0`).

**Not in this roadmap**: thresholds; a second provider (stays parked in D17/D56); line-of-sight/perception; new actions/effects; the queued post-roadmap work (D62–D67); DOCX.

---

## State-rating follow-up roadmap (architect, 2026-12-23) — from 8.0 toward a harder number

**Owner instruction (2026-12-23).** "Back to the previous rating you gave, compile everything you
deem needed into its own roadmap, you are allowed to execute all of those under delegation."
Recorded. This roadmap is the architect's answer to the 2026-12-23 rating (see below) and is
**delegated to the architect to execute**: one gate + its cleanup per step; nothing is authorized
until the architect promotes each gate into `TASKS.md`.

**What the rating found (recorded evidence at `main` @ `76b02bb`, 107 closed gates, 160 rounds).**
Overall **8.0/10** — architecture 8.5, tests 8.5, workflow 8.5, docs 8.5, **run quality 6.5**,
**tech-debt hygiene 7.0**. The three gaps, in order of consequence:

1. **Agent behaviour is the ceiling, not the infrastructure.** After D71–D77: tokens/tick −41 %,
   `name_match_ratio` 0.877 → 0.937, `answered_lexical@5` 39.3 → 52.2 %, `max_active` 20 → 8,
   S2 commits 5 → 11 — but **speech `id_leakage` is worse** pooled 19.1 → 26.0 % (all `agent_id`;
   s42 19.9 → 16.2, s43 18.1 → 34.3), **`RELATIONSHIP_DELTA` is 0** (the model picks `REFLECTION`
   even with the open contract), closures 49 → 42 and precision 0.84 → 0.72 (the pacing cost),
   `six_gram_reuse` 1.1 → 2.7 %, degraded 3.5 %. Only one provider (DeepSeek); D17 parked.
2. **The deferred-to-code-gate register.** 156 live `candidate` rows, **108 of them "deferred to a
   future code gate"** because docs-only cleanups cannot touch `src/` — individually trivial
   (comments/docstrings, unused params, dead private helpers, documented duplications),
   collectively an IOU pile that only grows.
3. **Process weight.** Every gate pays implementer → auditor → cleanup → auditor; docs/tooling-only
   gates (`D68` 13 min, `D78` ~10 min feature + a full cleanup) carry a cleanup cycle whose only
   real work is a handful of register flips. The `check_links`/dead-ref scanners tripping on quoted
   text in evidence registers cost two extra audit rounds tonight (TD-214 fixed in D78; the
   `check_dead_refs` twin is still open).

Also recorded and **not** fixed by this roadmap: test depth on two thin modules (`graph/writer.py`
53.24 % branch, `graph/serializer.py` 72.69 %), two strict-xfailed **real findings** from D64
(D64-OBS-1 duplicate agent keys in activation; D64-OBS-2 serial-vs-batched digest divergence) —
gates D83 and D81 below; and the dependency/network gaps (D69 closed-deferred, pytest 9 bump,
pre-commit mypy package pin, D17 second provider).

**Ordered gates**

| Order | Gate | Depends | Promotes | What it ships | Pair? |
|---|---|---|---|---|---|
| 1 | **D79 — S2 social-update contract (relationship deltas)** | D72, D73, D76 | **existing** (D76 follow-ups D76-D1..D5, recorded in `archive/TASKS-HISTORY.md` § D76) | Put the S2 payload + evidence contract **in the S2 context**, provider-visible for `json_schema` providers: allowed kinds and their exact `payload` fields (`RELATIONSHIP_DELTA`: `{"target_key": "a:<agent>", "trust_delta": -1..1, "affinity_delta": -1..1, "reason": "<≤400>"}`, `TASK_CREATION`, `REFLECTION`), `scope: "AGENT"` + `agent_id` rule (the `E_UNSUPPORTED_KIND` cause), the `evidence_keys` rule (keys must be nodes visible in this context — list them or show the event key beside the `ZDARZ` line in S2 mode); a short `S2_SYSTEM_PROMPT` clause mirrors scope/evidence; per-kind S2 committed/rejected diagnostics; manifest moves (`mock_context_sha256.s2_turn_0` and/or `s2_system_prompt_sha256` → `pair_required`, `behaviour_sha256` unchanged); one recorded 80-tick pair on the D75 protocol. **Outcome question: does `RELATIONSHIP_DELTA` commit and do `relationship_deltas` / trust edges move from 0?** | **yes** (`pair_required`) **DONE — merged `2759021`, cleanup `1651e2b` (Round 164/165 PASS); `RELATIONSHIP_DELTA` 1 -> 4.** |
| 2 | **D80 — Speech id leakage: stop ids in prose** | D71, D73, D74 | new | Root-cause the D77 regression from the recorded arms (all `agent_id` in speech: self-reference, quoted context, or handle echo?), then the minimal prompt/context change that makes agents name people instead of ids — a speech-style clause ("refer to people by name, never by id/handle") and, if the leak is a rendering artifact, the context lines that still show the raw id where speech copies it. Metrics: `id_leakage` speech (and S2 summaries), `name_match_ratio`, `answered_*@5`, `six_gram_reuse`, the standard tables. **Negative allowed and recorded.** | **yes** **DONE — merged `b940f79`, cleanup `a30d967` (Round 166/167 PASS); speech `id_leakage` 5.93 % -> 0.00 %.** |
| 3 | **D81 — Determinism truth: close D64-OBS-1 and D64-OBS-2** | D54, D62, D64 | new | **TD-198:** dedupe agent keys in `ActivationScheduler.activate` (`activation.py:113,209-228` — `["a","a"]` must give `active == ("a",)` and one state/reasons/total entry). **TD-199:** `TickReport.batch_ids` is batch-scheduling observability like `stage_ms`, not replay state → pull it out of the deterministic digest (serial vs batched digests become identical at tick 10); the pinned D54 digest moves **once**, recorded with old → new like D62 recorded `conflicts`/`commit_tx_id`. **TD-200:** delete the unused `SESSION = "d64"`, point the two strict xfails at the TD rows, then **un-xfail both** (remove the `xfail` markers once the fixes land). Golden trace round-trip stays; coverage ratchet baselines updated only upward. Manifest: `mock_restamp` (no prompt change, no provider pair) — disclose the digest-contract change. | no (`mock_restamp`) **DONE — merged `563ebb2`, cleanup `77e92bf` (Round 168/169 PASS); both D64 xfails closed.** |
| 4 | **D82 — Source-hygiene sweep (the deferred-to-code-gate register)** | D61, D63, D82 itself | new | The gate the register has been promising. Read every live TD row whose status says "future code gate" (108 at `main` @ `76b02bb`), classify each **fix-now / keep-with-reason / needs-behaviour-gate**, and implement the fix-now set: `#`-comment corrections and **pure deletions/renames** in `src/` that `tools/audit_repo.py::_benchmark_neutral` accepts (added executable lines are `#` comments or imports only — docstring rewrites are **not** neutral, so they either stay with a recorded "needs a re-stamp" reason or are paired with a declared re-stamp decision); the architect's standing decisions unlock the private, test-unpinned "notremoved/notdeleted" rows (delete them), while documented duplications are **kept** and the row records that decision. Deliverable: a triage table (row → decision → what changed) in the evidence plus the edited register; the count of `candidate` rows left with an unresolved "future code gate" reason drops materially and no row is dropped silently. | no (`mock_restamp` if `src/` digest moves; neutral if only `#` comments/deletions) **DONE — merged `c395239`, cleanup `eab6a9b` (Round 170/171 PASS); 100 rows triaged 21 fix-now / 40 keep / 39 needs-behaviour-gate.** |
| 5 | **D83 — Test-depth ratchet: writer/serializer coverage** | D64, D81 | new | Raise the branch coverage of the two thinnest modules with real behavioural tests: `graph/writer.py` (53.24 %) and `graph/serializer.py` (72.69 %), plus the D81 fixes' regression tests; update `tests/coverage_baseline.json` to the **new measured** values (ratchet: never lower, no invented target — the baseline records what the suite actually measures). No `src/` behaviour change unless a test uncovers a bug (then a recorded candidate, not a silent fix). | no (tests only) **DONE — merged `282ea6b`, cleanup `d36036f` (Round 172/173 PASS); writer 53.24 -> 100.0, serializer 72.69 -> 99.54.** |
| 6 | **D84 — Process diet: docs/tooling-only gates skip the separate cleanup gate** | D68, D78 | policy | Record in `WORKFLOW.md` + the `TASKS.md` header guidance: when the merged gate diff contains no `src/`, `tests/`, `benchmarks/`, `world/` change (docs/tools/automation only), the architect folds the register updates (TD flips + new candidates) into the housekeeping commit and **no cleanup worktree/loop is opened**; `src/`-touching gates keep the full cleaner → auditor cleanup. Also fix the `check_dead_refs` twin of TD-214: skip the evidence registers (`AUDIT_REPORT.md`, `AUDIT_ANSWERS.md`) or require the auditor to avoid path-like synthetic tokens — pick one and test it (D78's post-merge repair is the evidence: a synthetic path token failed `make audit` on `main` after a green audit on the branch). Demonstrate on D84 itself (its own cleanup skipped). | no **DONE — merged `dcbef50` (Round 174 PASS); cleanup skipped per its own rule; TD-224/TD-225 folded by the architect.** |

**Decisions recorded at drafting (architect, 2026-12-23):**
- **Behaviour before housekeeping**: D79 and D80 first (the two real run-quality negatives), then
  correctness (D81), then the register (D82), then coverage (D83), then the process diet (D84).
- **One feature per pair**: D79 (S2 context) and D80 (S1 speech rendering) are separate prompt
  changes with separate pairs so attribution stays clean.
- **No thresholds** — every quality number is reported, a zero is a negative result
  (feature-activation-evidence policy). No prompt-tuning loops on the metric.
- **Provider-pair protocol**: 80 ticks, seed 42, `--batch-size 16`, `--pause 0`,
  `deepseek-flash`, resolved model id, `dirty=false`, declared budget with the stop rule, base arm
  = the previous recorded arm of the same protocol when the `src`/harness diff is empty for the
  non-prompt path (verify and record), `--workers 1` serial unless two provisioned databases exist
  (current host Neo4j Community: serial, reason recorded).
- **The architect cannot widen the network allowlist**: D69 (`vulture`/`deptry`/`pip-audit`),
  the pytest 9 dependency bump and the pre-commit mypy package pin stay closed-deferred until the
  owner widens `.pi/local-sandbox.json` or installs the tools into the shared cache.
- **Nothing is promoted silently**: each gate is written into `TASKS.md` with decisions, tasks,
  evidence format and explicit out-of-scope before its loop starts.

**Not in this roadmap**: thresholds; a second provider (D17 — needs an API key/network); D69 and
other dependency/network work; line-of-sight/perception; new actions/effects; the historical doc
remaps TD-206/207/208; the TD-209 loader refactor; DOCX/thesis.

---

## Post-roadmap queue (external whole-project review 2026-12-21, architect-triaged)

**Execution note (2026-12-22): the run-quality roadmap (section below) runs next after cleanup-D61; this queue resumes after D77, unchanged.**

**Provenance.** An external agent reviewed the whole project and proposed gates **D61–D67** in an
untracked file (`docs/engineering/POST_ROADMAP_QUEUE.md`, 2026-12-21, not committed). The architect
triaged that proposal against the tree: facts corrected, duplicates of the autonomy (D44–D52) and
integration (D53–D60) roadmaps removed, and the unsafe "ride as riders on D48–D60" suggestion
rejected. This section is the register of what survives. **PARKED — nothing here is authorized.**
It executes **after** the autonomy roadmap (D44–D52) and the integration roadmap (D53–D60), with
each feature gate followed by its cleanup. One gate at a time into `TASKS.md`.

**Verified findings the proposal contributed** (checked against the tree 2026-12-21, `main` @
`c0c94c2`; the two that touched D48 were acted on immediately):
- `TickReport.stage_ms`, `.conflicts`, `.commit_tx_id` are hard-coded empty/`None`
  (`orchestrator/tick_engine.py:374-384`).
- `adapter.on_tick_end` is declared (`simulation/adapter.py:146,234`, `scripted.py:256`) and never
  called by the engine.
- `SemanticValidator.validate` accepts `expected_graph_version` (`orchestrator/validators.py:277,370`)
  but the only product caller never passes it (`orchestrator/turn.py:993`) — `E_CONTEXT_STALE` is dead.
- `T7_item_claim.cypher` sets `owner_key` only, while `T10_transfer_item.cypher` sets
  `owner_key`+`owner_id`+`visibility='OWNER'` and the seed writes `owner_id`
  (`graph/seed.py:168-169`) — ownership is half-represented after a `TAKE`.
- The S1 contract hint advertises `TAKE|GIVE|OPEN|READ|USE|DESTROY` (`turn.py:739-740`) while
  `SUPPORTED_INTERACT_VERBS = {"TAKE","GIVE"}` (D48-T1 fixes it) and `normalise_action_envelope`
  coerced a missing `verb` to `"USE"` (`turn.py:677`) — **pulled into D48 as amendment E11**
  (`c0c94c2`) because E1 makes `USE` a supported effect.
- `turn.py` 1178 lines, `tick_engine.py` 948 lines (verified).
- Corrections applied: "807 tests" is stale (94 files, 24,813 lines, ~1,101 collected tests at D47);
  "TASKS.md ~500 lines" is stale (313 lines; capping is already the archive-on-next-gate policy);
  `deadline_ms` (proposal D62-4) is already **D54**; `on_tick_end` is folded into **D54**; the
  proposal's D65 duplicated D50/D55/D56/D17 and is **folded** (no D65 gate); the proposal's
  "D61/D62 ride as riders on any D48–D60 gate" is **rejected** — a rider must be named in a gate
  contract before the gate opens, never added mid-gate.

| Order | Gate | Effort | Behaviour-neutral? | What it ships |
|---|---|---|---|---|
| 1 | **D61 — Tech-debt wave + cleanup-inside-the-gate policy** (DONE — merged `5f369ca`, cleanup `79b43ee`, Round 129/130; verified scope at promotion; includes the feature-activation evidence policy folded from D65) | M | yes (except TD-035 key) | the policy fix (bounded neutral-cleanup allowance per feature gate: only files the gate already touches, ≤40 changed lines, deletions/dedup/rename only, declared in the gate header, each deletion with a revert test) written into `WORKFLOW.md`; delete/decide the cited `TECH_DEBT.md` candidates (TD-031, 033, 037, 038, 047, 051, 053 + test-only TD-034/043/014/015 — re-verify the list at promotion); dedupe TD-040/TD-052/TD-054; finish static-Cypher parity (TD-044) or register the one machine-checked exception list; **TD-035** deterministic adapter-event ids/ordering keys from `(session, tick, ordinal, payload)`; TD-008, TD-009, TD-010b (DOCX freshness by content hash, not mtime). Also carries the **feature-activation evidence policy** folded from the proposal's D65: every gate's evidence states whether its feature actually fired in the recorded sample, and a zero is recorded as a negative result, not a caveat |
| 2 | **D62 — Tick plumbing truth + prompt/validator consistency** (DONE — merged `d3d2440`, Round 148; `stage_ms`/`conflicts`/`commit_tx_id` real, `E_CONTEXT_STALE` live, T7 ownership, alias collapsed; pinned digest moved once, recorded) | S | no (adds real failures) | fill `stage_ms`/`conflicts`/`commit_tx_id` from the real commit path; each conflict/refusal names the guard (global `G3` vs per-node CAS), the node and `expected`/`actual` (owner decision 2026-12-21: the deep conflict diagnostics home); thread `expected_graph_version` into `SemanticValidator.validate` so `E_CONTEXT_STALE` is live (or delete both); `T7_item_claim.cypher` sets `Item.owner_id` (and the ownership visibility rule) consistently with T10; missing `INTERACT_WITH` verb → `E_SCHEMA_MISSING_FIELD` (already D48-E11 — verify, do not duplicate); collapse the duplicate `"utterance"` alias path after verification. `on_tick_end` and the adapter tick budget stay in **D54**. Prompt text changed → re-stamp + recorded pair |
| 3 | **D63 — Contract/telemetry compression + module split** (DONE — merged `370d191`, Round 151; split behind unchanged surfaces, `TurnDiagnostics` excluded by construction, `prompts_pl.py`, comment guard, static gates) | L | partly (prompt text) | split `turn.py` (prompt assembly / envelope normalisation / validation-repair loop) and `tick_engine.py` phases into cohesive units; one structured diagnostics sub-model on `AgentTurnReport` with digest exclusion by construction, not a hand-edited `exclude` set; replace ticket-coded comments with "why" comments; externalise Polish prompt/domain strings into one module (owner prompt text identical or re-stamped — the thesis pins Polish excerpts); light static gates (mypy on key test helpers, a ratcheted complexity ceiling) |
| 4 | **D64 — Testing depth** (DONE — merged `4d82709`, Round 154; 6 property suites, 14 client cassettes, coverage ratchet, golden fixture, gatekeeper model test; **D64-OBS-1/OBS-2 xfailed findings**) | M | yes | property-based tests for the pure domain (`settlement`, `character`, `day_clock`, `activation`, `normalise_action_envelope`, `deterministic_digest`); cassette/record-replay tests for `InferenceClient` (real SSE, retries sharing one deadline, `finish_reason=length`, empty-response retry, `json_schema`→`json_object`→`none`) against a local stub transport; per-module coverage ratchet on `graph/writer`, `orchestrator/gatekeeper`, `orchestrator/validators`, `graph/budget`+`serializer`; golden trace fixtures (serial vs batched byte-identical digests) and a `TickReport`/`AgentDecision` round-trip schema test; model-based test for gatekeeper conflict paths (lease/version/replay) |
| 5 | **D66 — World/simulation depth leftovers (pointer, not new work)** | — | — | **D35-a**, **D7**, full **D4**, **D10** remain parked where they already are; promote one only on an owner decision. Explicitly not proposed: **D40**, **D24**, **D6** unless a 3D host asks, **D26** unless repetition survives D50 |
| 6 | **D67 — Docs and process diet** — **DONE, merged `d6d2651` (Round 158 PASS); cleanup-D67 merged `8e7bc95` (Round 160 PASS — `TECH_DEBT` live/archive split, TD-214)** | S | yes | README status row generated from one data source (or written from it at housekeeping) one line per closed gate; keep TASKS capped to the active gate + index (already the archive-on-next-gate policy — verify, don't duplicate); collapse `TECH_DEBT.md` to a small live table with closed entries **archived, never deleted**; keep a one-paragraph decision log (D-number → date → one-line outcome); add `docs/ONBOARDING.md` (the six layers, first file to read, how a tick flows, how to run the fast suites) |

**Third-roadmap order with the maintainability track folded in (below):** D61 → D62 → D63 → D64 →
**D78 (post-queue hygiene broom) — DONE, merged `6175754` (Round 161 PASS)**: TD-214 `check_links` code-span/fenced-block fix, TD-205/210/211/212/213, `report_is_current` allowlist + workflow test.

**D68** (human-first local loop) → **D69** (anti-regrowth static gates) → D67 (docs/process diet +
ADR-lite, cookbooks, CONTRIBUTING/SECURITY, TD-027 dead-reference check); D66 is a pointer only.

**Folded, not a gate.** Proposal D65 (evidence strengthening) is covered by D17 (rider on D55/D56),
D50 (dialogue quality), D55 (median/p95 tick latency), D56 (provider-backed scale run); its only new
element — feature-activation evidence per gate — is in **D61**. Proposal D62-4 (`deadline_ms`) and the
`on_tick_end` call are **D54**. D48 amendment **E11** already removes the `"USE"` verb coercion.

**Definition of done for this queue.** D61, D62, D63, D64, D67 shipped (D66 as capacity allows), each
with revert tests and stamped evidence where behaviour moved; the cleanup-inside-the-gate policy is
live in `WORKFLOW.md` so `TECH_DEBT.md` stops growing monotonically; `turn.py`/`tick_engine.py` split;
diagnostics/digest partition enforced by construction; post-roadmap evidence includes a multi-seed,
second-provider, >3-agent provider run and a median/p95 latency report (via D55/D56/D17).


---

## Product-readiness track (external whole-project review 2026-12-21, architect + surveyor triaged)

**Provenance.** The external agent replaced `docs/engineering/POST_ROADMAP_QUEUE.md` (2026-12-21, not
committed) with a **product-readiness proposal P1–P10** — "can someone else adopt and operate it" —
assuming the autonomy (D44–D52), integration (D53–D60) and post-roadmap (D61–D67) queues shipped.
The architect rated it against the project aims and dispatched the read-only `src-surveyor` for an
independent rating; both passes agree. **PARKED — nothing here is authorized.** The proposal's
self-assigned readiness scores (~7.5–8 → ~9/10) are dropped: there is no rubric in the tree.

### Verified tree facts (2026-12-21, `main` @ `6aac9c0`; surveyor-checked)

- `src/socius_engine/py.typed` absent; **no `LICENSE` file** although `pyproject.toml:7` declares MIT;
  no `[project.optional-dependencies]` (`[dependency-groups] dev` exists at `:29-40`); classifiers
  **already exist** at `:10-17` (the proposal's "add classifiers" is stale); `requires-python >=3.11`
  (`:6`).
- **A wheel cannot run anything today:** `graph/migrations.py:21`, `cli/commands/common.py:25-26`,
  `orchestrator/tick_engine.py:81` resolve repo-relative paths while `pyproject.toml:50` ships only
  `src/socius_engine`. P1's acceptance (`import` + `--help`) hides this; D53's own acceptance ("same
  mock trace/digest as `socius run`") would fail from an installed wheel.
- No logging framework: `import logging` only in `graph/connection.py:9,21`; `settings.py:62`
  `log_level` and `:63` `api_cors_origins` have **zero consumers** (dead knobs).
- `api/` empty (`api/__init__.py:1`); no server/daemon; `_Run` node unwired (`domain/models.py:254-263`
  + `V001_constraints.cypher:8`, never instantiated); `session_id` is a free string.
- `socius view --json` already exists (`cli/commands/view.py:91`); `tools/watch_trace.py` is tracked
  (`git ls-files tools/`), documented (`docs/guides/RUN_GUIDE.md:142`) and preflight-guarded — only
  "unshipped" in the wheel sense. `.env.example` covers every `Settings` field (empty diff today).
- Compose has `neo4j` + optional `llama-cpp`/`llama-cpp-s2` only (`docker-compose.yml`); `Makefile:55`
  `viewer` points at a nonexistent `ui/`; no wheel build / release job in `.github/workflows/ci.yml`.
- No retention/pruning beyond `graph/maintenance.py:20` `reset_world`; `graph/maintenance.py:47-62`
  `run_admin_query` is a generic-Cypher escape hatch.
- **Docstrings lie about the DB split:** `graph/__init__.py:3`, `graph/connection.py:3-5`,
  `graph/repository.py:1`, `domain/invariants.py:64` assert `socius_ro`/`socius_rw` exists while
  `settings.py:21` and `connection.py:40-45` use one `neo4j` user (README calls it a known deviation).
- Cost cap has no data: `completion_tokens` appears nowhere in `domain/`/`telemetry/` (only
  `inference/client.py:502-504` and a string at `turn.py:416-418`); existing caps are call-count/TTFT.
- Digest exclusion is hand-maintained (`domain/decision.py:339-360`, recorded past bug at `:348`).
- `tests/contract/test_adapter_contract.py` already is a shared adapter conformance suite (local, 5
  tests); `[project.entry-points]` absent (`pyproject.toml:42-43` has only the `socius` script);
  `ErrorCode` has 35 codes (`domain/errors.py:53-91`).

### Triage (verdict → destination)

| P | Verdict | Destination / notes |
|---|---|---|
| **P1** package | **adopt — as a named rider on D53, expanded** | Add `py.typed`, `LICENSE` (MIT), extras, project URLs, wheel+sdist build; **plus the wheel data-path fix** (`migrations/` + `world/demo_v1.json` via `importlib.resources`/hatch include); keep existing classifiers and dev group; mypy strict currently covers only 4 packages (`pyproject.toml:67`) — adding `py.typed` surfaces the rest. Effort S, not XS |
| **P4** one-command stack | **adopt — trimmed rider on D53** | worker-only `compose --profile app` + healthchecks + graceful shutdown; fix `Makefile:55` (`ui/`); `.env.example` completeness is a regression guard, not a fix; keep it worker-only — no server (owner direction: no built-in UI) |
| **P6a** DB user split | **adopt — rider on D53 (or the first small gate)** | `socius_ro`/`socius_rw` split + fix the four lying docstrings + decide `run_admin_query`'s fate; test "ro cannot write" |
| **P6b** auth/tenant | **refuse as standalone; fold → D58/D59** | Pre-empts D58 (identity, ingress, session binding) and D59 (authority model); "one graph per session" contradicts the single-world SSoT thesis; `_Run`/session entity does not exist yet. Its criteria become D58/D59 acceptance riders, named before those gates open |
| **P3** conformance kit + hosts + quickstart | **fold → D53 + D54 + D64** | Seed exists (`tests/contract/test_adapter_contract.py`); export as `socius_engine.testing` + 2 skeletons + quickstart; cannot certify adapters before D54 failure semantics and D53's entry-point group; quickstart blocked on the P1 data-path fix |
| **P2** API facade + SemVer | **defer; keep only the export-surface pin** | D53 owns the documented `api/`; freezing `TickReport`/trace shapes before D54 (ingress/digest rule), D55 (median/p95, save/rewind) and D62 (`stage_ms`/`conflicts`/`commit_tx_id`) freezes a moving target. D64 owns the round-trip schema test |
| **P5** observability + cost | **split: cost → D56; logs/metrics after D63** | `completion_tokens` plumbing + digest decision needed first; metrics/log fields before D63's structural digest exclusion risk replay regression (`decision.py:339-360`); OTel/Prometheus only behind an extra, never a core dependency; consume or delete `log_level` |
| **P7** session lifecycle/retention/upgrade | **keep two slices; refuse the rest as written** | Keep `_Run` wiring + create/list/close and a read-only export bundle (feeds D55 save/rewind and D58); **refuse retention/pruning as written** — `_TurnAudit.turn_key` is the idempotency ledger (`V008:3-4`, `gatekeeper.py:74`) and Events/traces are what `replay` verifies against; any retention must be archive-first + digest-pinned; **refuse upgrade rollback** (migrations are checksum-immutable by design) |
| **P8** provider resilience | **fold → D56** | Fallback chain/breaker belong to the inference layer; a fallback to a different model changes sampling → record the model id digest-visibly and re-record; cost budgets → P5/D56 |
| **P9** reliability acceptance | **after D55 + D56** | Soak test is a **real gap** (none exists); load acceptance + sizing guide + performance envelope; the "promote the viewer" sub-item is packaging only (`view --json` and `watch_trace.py` already exist) |
| **P10** release engineering | **fold docs → D67; release job after P1** | Changelog presupposes the D67 decision log; 35 `ErrorCode`s need one-line operator notes; per-session delete presupposes session identity (P7 slice) |

**Bet on (adopt-now set):** P1-expanded, P4-trimmed, P6a — all three named as riders on D53's
contract **before D53 opens** (plus P3's kit after D54, P5's cost half and P8 in D56, P9 after
D55/D56, P10 docs in D67). **Refuse:** P6b standalone, P7 retention/rollback as written, any SemVer
freeze before D54/D55/D62, and the unfalsifiable readiness scores.

**New facts to fix inside those gates (truth over feature):** the four DB-split docstrings; the
wheel data paths; `log_level`/`api_cors_origins` dead knobs; `graph/migrations.py:6` cites
`test_migrations_immutable` which does not exist (real one: `tests/unit/test_d37_graph_units.py:159`);
`Makefile:14` `.PHONY` omits `logs` (`:21`).

**Definition of done for this track.** D53 (with its named riders) ships: a clean venv can
`pip install` the wheel, run a quickstart to a committed tick in < 10 min (mock provider), and attach
a conforming third-party adapter using only the documented API; a running session has structured
logs, health probes, metrics, a cost cap and a documented export/resume path; the DB runs with
least-privilege read/write users; no regression in research validity, determinism or audit checks.


### Maintainability / bus-factor track (external review 2026-12-21, architect + surveyor triaged) — folded into this third roadmap

**Provenance.** The external agent replaced `POST_ROADMAP_QUEUE.md` again (2026-12-21, untracked)
with an **M1–M8 maintainability/bus-factor** proposal. The architect verified the claims and
dispatched the read-only `src-surveyor` for an independent rating. **PARKED — nothing authorized.**
**This is the 3rd roadmap:** it now runs as **D61 → D62 → D63 → D64 → D68 → D69 → D67** (D66 remains
a pointer), after the autonomy (D44–D52) and integration (D53–D60) roadmaps — only D68 and D69 are
new gates; everything else is folded into gates already in this queue or the integration roadmap.

**Verified / corrected tree facts (2026-12-21, `main` @ `28bfe73`):**
- 30 tracked markdown files under `docs/` (the 31st was the untracked proposal); `archive/TASKS-HISTORY.md`
  7,474 lines, `WORKFLOW.md` 740, `AUDIT_ANSWERS.md` 308; `README.md:36-65` is a 30-row table (all verified).
- Ticket-coded tokens in `src/**/*.py`: **242** word-bounded (`D*` 179, `INV-*` 47, `X2-T*` 10,
  `WF_*` 6, `TD-nnn` 0; 34 files, densest `orchestrator/turn.py` at 43) — the proposal's 259 does not
  reproduce under any regex tried.
- No `CONTRIBUTING*`, `CODEOWNERS`, issue/PR templates, `SECURITY.md` or `LICENSE` (LICENSE is P1's);
  `.pi/` is tracked (44 files); `mypy --strict` covers four packages (`Makefile:46`, `ci.yml:32`;
  `pyproject.toml:67,69` excludes `tests/`) — 27 of 78 `src` files are untyped; `.pre-commit-config.yaml`
  mypy covers only **three** packages (inconsistent with Makefile/CI); `vulture`/`deptry`/`pip-audit`
  are cited in `TECH_DEBT.md` but absent from dev deps and CI.
- `docs/REPO_MAP.md` is hand-written and last touched at `e719844` (D31) — 6 gates stale. **TD-027**
  (dead-reference check) is in `BACKLOG.md` § D27-era (`:1527`), not in `TECH_DEBT.md`. `docs/README.md`
  and `docs/engineering/README.md` already index live vs history; `docs/engineering/README.md:8` still
  says "D1–D19" and `README.md:23` still says "planned (M6–M8)" (two stale live-doc lines).
- No `make bootstrap`/`doctor`/`test-fast`/`test-full`: `make test` (`Makefile:39`) runs unit+integration
  +contract and `tests/conftest.py:24-30` starts a Neo4j container — **unit tests alone have no
  no-Docker target**; `Makefile:14` `.PHONY` omits `logs` (`:21`).
- Nothing in `src/`/`tests/`/`Makefile`/README requires `.pi/`, but **CI does**: `ci.yml:89-108`
  builds `.pi/extensions/**` and `test-prompt-consistency.mjs` reads `.pi/prompts` + `.pi/roles`.
  Never delete `.pi`.
- **Hazard not in the proposal:** `tools/audit_repo.py:297-326` `_benchmark_neutral` treats any added
  non-`#` line in `src/` (including a docstring edit) as a bench-stamp change (TD-030). A comment/ADR
  pass must exclude docstrings or be its own gate.
- Existing floors: coverage `fail_under = 60` (`pyproject.toml:88`, `ci.yml:42`); ruff already lints
  `tests/`; 645 commits (572 non-merge), not 632; commit subjects are process-coded with **zero**
  trailers (`Gate:`/`Decision:` count 0).

**Triage (M1–M8 → destination):**

| M | Verdict | Destination / notes |
|---|---|---|
| **M4** human-first local loop | **adopt, trimmed → new gate D68** (DONE — merged `52497df`, Round 156; bootstrap/doctor/test-fast/test-full, `.PHONY`, WORKFLOW banner, README block) | best value/risk: `make bootstrap`, `make doctor` (names missing prereqs), **`make test-fast`** (unit+contract, no Docker), `make test-full`, fix `.PHONY` (`logs`), README dev-loop block, a "how we run the agent loop — optional for contributors" **banner** on `WORKFLOW.md` (**do not move** `WORKFLOW.md`: `check-role-scope.sh:96-116` and 10 workflow scripts + 19 `.pi` paths hard-code it; merge authority and human-approval rule stay stated). Premise trimmed: `README.md:128-135` already documents a harness-free loop; the real gap is the missing no-Docker target and `doctor` |
| **M5** anti-regrowth static gates | **split: slice → D69; rest folded — D69 CLOSED — deferred (2026-12-23; owner delegated the call): `vulture`/`deptry`/`pip-audit` are absent from the tree and every cache; adding them needs PyPI access (and the advisory DB for `pip-audit`), while the sandbox allowlist is `api.deepseek.com`-only and `.pi/local-sandbox.json` is outside the architect write surface (owner's minimal-host ruling). Reopen if the allowlist is widened or the three tools are installed into the shared cache. The offline remainder (pre-commit mypy package pin check) can ride a later tooling gate.** | **D69** = `vulture`/`deptry`/`pip-audit` in `[dependency-groups] dev` + checked-in baselines (encode known false positives) + a CI job failing only above baseline; fix the pre-commit mypy 3-vs-4 packages mismatch. Widen `mypy --strict` to the whole package after **P1** (`py.typed`). Complexity ceiling + mypy on test helpers → **D63**; per-module coverage ratchet → **D64**. **Reject** "comment tickets → commit trailers + `docs/TRACEABILITY.md`": deletes in-file provenance that `TECH_DEBT.md`/D63/D64 cite, rewrites 242 tokens, mints a second index that will rot (cf. `REPO_MAP.md`). Keep the tickets; D63 fixes the wording only |
| **M1** ADRs | **fold → D67** | ~10 half-page decision records hung off D67's decision log (not a new `docs/adr/` tree); link from `ARCHITECTURE.md` rather than duplicating it; the "why" comment pass is **D63's** scope and must not touch docstrings (`_benchmark_neutral`, TD-030) |
| **M2** contributor surface | **fold → D67** | `CONTRIBUTING.md` + `SECURITY.md` after P1 ships `LICENSE`; one evidence-format paragraph, not a `.github/` template farm; **reject `CODEOWNERS`** (one maintainer) |
| **M3** cookbooks + module map | **fold → D67; map deferred** | three cookbooks (new action+template; predicate/edge+check; context section) encode tacit knowledge with no other home; the generated module map waits until after D63's split — refresh hand-written `REPO_MAP.md` instead |
| **M6** live-vs-archive docs + dead-ref | **checker only → D67/TD-027; reject the move** | wire TD-027 into `tools/audit_repo.py::check_links` (the `audit` CI job already runs) + a "historical" banner on the three registers; **reject** moving docs wholesale — it edits 10 `automation/workflow/*` scripts, 19 `.pi` paths and `check-role-scope.sh` allowlists, i.e. not docs-only; fix the two stale lines in D67 |
| **M7** release/version + changelog | **defer** | already P10/D67 (`changelog` ⇒ D67 decision log) + release job after P1; no SemVer/commit convention before D54/D55/D62 settle shapes |
| **M8** knowledge redundancy | **fold the two pages → D67; drop the rest** | tick walkthrough + "good first change" list into `ONBOARDING.md`; "a second person lands a PR" is a social fact, not an acceptance |

**Bet on:** D68 (human-first loop), D69 (static-gate baseline), and the free D67 fixes (`CONTRIBUTING.md`/`SECURITY.md`
after P1 + the two stale live-doc lines). **Refuse:** M6's document move, M5's trailer/TRACEABILITY
rewrite, `CODEOWNERS` + reviewer theatre, and any comment/ADR pass that edits docstrings.

**Definition of done for the 3rd roadmap (merged).** D61–D64, D68, D69, D67 shipped (D66 as pointer
only): `TECH_DEBT.md` stops growing (cleanup-inside-the-gate policy live); a fresh clone with no `.pi`
and no Neo4j runs the documented fast suite green and reaches a committed tick via the quickstart;
contributor surface + ADR-lite + cookbooks + live/archive split with a dead-reference check exist and
are linked from README; CI fails on new dead code / unused deps / CVEs above baseline, on type errors
across the whole package, on complexity/coverage regressions; the release/changelog convention lands
only after D54/D55/D62.


### Provider-run efficiency track (external review 2026-12-21, architect + surveyor triaged) — gate D70 + D50/D56/D61 riders

**Provenance.** The external agent replaced `POST_ROADMAP_QUEUE.md` again (untracked) with a
**V1–V6 provider-run-efficiency** proposal for the three authorized roadmaps. The architect verified
the claims and dispatched the read-only `src-surveyor` for an independent rating. Verdict: adopt V1
corrected, V3, V4 scoped, V5, V6 (split); defer/reduce V2 — and, by the owner decision below,
promote them as **gate D70** (superseding the earlier "fold into D50" plan). **Promoted as D70 on
2026-12-21** (owner pass) — the V1/V4/V5/V6/V3 scope + riders R-a/R-b are the active contract in
`TASKS.md`. **Nothing is added to D49 mid-gate** (the rider rule: a rider is named before a gate
opens; D49's E11-style amendment was a correctness fix, not an evidence-policy change).

**Owner decision 2026-12-21 (speed-up): the provider-run efficiency work is promoted as its own
gate — D70 — immediately after cleanup-D49, BEFORE D50**, so the classifier, the matrix workers and
the evidence rules speed up D50 itself and every prompt-affecting gate after it (D51–D69). The
original "fold into D50/D56" placement below is superseded for V1/V4/V5/V6; D50 simply consumes the
D70 tooling.

**D70 brief (written into `TASKS.md` 2026-12-21 when the owner's pass lifted the hold):** `D70 —
provider-run efficiency harness` (small **behaviour rider R-a** included; `ImplementerWrite:
benchmarks/harness, benchmarks/results, tools/, docs/engineering,
src/socius_engine/orchestrator/{turn,gatekeeper}.py, tests/`; prompt-affecting? **no** — no
prompt/schema change, so the prompt manifest is unchanged; **behaviour-affecting** because of R-a,
so D70 records its own provider pair to show `E_STALE_SNAPSHOT` before/after and re-stamps the mock
summaries only if its own manifest says otherwise). Scope: **V1** standalone prompt-diff classifier
tool (`system_prompt_sha256`, capability-conditional `_structured_hint`, action JSON schema, S2
prompt + `System2Proposal` schema, repair texts, fixture hash, context budget, tick/mode;
deterministic mock-run contexts; manifests emitted into gate evidence) + an eligibility helper;
**V4** `benchmarks/harness/ab_external.py` bounded matrix workers (2–4, separate `NEO4J_DATABASE`
per arm, 429/5xx backoff, deterministic sorted assembly, failed/incomplete arms recorded with
reason); **V5** budgets/stop-rule fields reported in summaries (calls, tokens where available,
wall-clock, incomplete flag) **plus the degraded rate and per-reason breakdown**
(`degraded/turns`, `degraded_reasons`, `conflict_retry` when R-a is present) — the D50/D56
contracts then declare their budgets; **V6** eligibility rule text in `WORKFLOW.md` + the gate
evidence format (pair mandatory iff manifest hash moved, no prior recorded activation, measurement
gate, or digest/dispatch semantics changed; every pair reports per-feature activation counts; a
zero is a negative result); **V3** `WORKFLOW.md` procedure — architect pre-runs the base arm from
the branch-base commit during implementer work and records base commit + manifest; **R-a (owner
decision 2026-12-21 — degradation):** in-turn **regenerate on `REGENERATE`-class commit
`Conflict`** — today `TurnRejected` from `commit_turn` returns immediately (`turn.py:1114-1124`)
even though `E_STALE_SNAPSHOT` carries `ConflictPolicy.REGENERATE`; on such a refusal re-prepare
from a **fresh snapshot**, feed the refusal detail back as the repair note (**R-b**: the rejection
record names the guard — global `G3` vs per-node CAS — the node and `expected`/`actual`), allow
one capped retry within the same turn (no write happened; the turn key/idempotency is pinned by
test), count `conflict_retry` separately and keep `deterministic_digest()` unchanged
(digest-excluded diagnostic like `system2_*`/`arrival_errors`); **`E_TASK_REQUIREMENT_UNMET` is
NOT retried** — its `Conflict` policy is `REJECT` and its prevention belongs to D51/D52. Out of
D70: **V2 arm reuse** (deferred to D56 if the scale matrix needs it), any digest-contract change,
any prompt/schema change, any world behaviour, any `E_TASK_REQUIREMENT_UNMET` retry. Acceptance:
classifier unit tests (a prompt string change and a schema-only change both move the verdict; a
neutral refactor does not), matrix worker tests (parallel mock run equals serial assembly;
backoff; incomplete arm recorded), **R-a tests** (unit: a `REGENERATE` conflict → fresh snapshot →
retry succeeds, `conflict_retry` 1, no double write, `E_TASK_REQUIREMENT_UNMET`/`REJECT` never
retried; integration on real Neo4j: two-agent contention retried to a committed turn; retry
exhausted degrades once; `deterministic_digest()` unchanged for a no-conflict tick; summary
carries the degraded rate + per-reason map), `make audit` 0 fail, lint/format/mypy clean, existing
suites green, no digest-affecting `AgentTurnReport`/`TickReport` field added (a `conflict_retry`
counter must be digest-excluded, like `system2_*`/`arrival_errors`).

**Where each item lands (rider rule: named in the contract before the gate opens):**
- **D70 (next gate after the owner lifts the hold):** **V1 corrected** — a standalone prompt-diff classifier
  tool (`system_prompt_sha256`, capability-conditional `_structured_hint`, action JSON schema, **S2
  prompt + `System2Proposal` schema**, repair texts, fixture hash, context budget, tick/mode,
  deterministic mock-run contexts) emitting manifests + eligibility helper; **V4 scoped** — bounded
  matrix workers (2–4) with separate Neo4j databases, 429/5xx backoff, deterministic sorted assembly,
  failed/incomplete arms recorded not dropped; **V6** — eligibility rule text (pair mandatory if a
  manifest hash moved, or the feature has no prior recorded activation, or it is a measurement gate,
  or digest/dispatch semantics changed; otherwise mock re-stamp with the manifest pair as
  justification); **V3** — `WORKFLOW.md` procedure; **V5 + degradation (owner decision 2026-12-21):**
  report degraded rate + per-reason breakdown in summaries, and carry **rider R-a** (in-turn
  regenerate on `REGENERATE`-class `Conflict` with a fresh snapshot + one capped retry, `conflict_retry`
  counted, digest-excluded) and **R-b** (rejection detail: guard, node, expected/actual). D70 builds
  the tooling; D50/D56 declare the V5 numbers.
- **D50 (after cleanup-D70):** consumes D70's V1 classifier and V4 matrix workers; declares its
  **V5** measurement budget in the contract (arms, seeds 3–5 per D17, ticks, agents, concurrency,
  retry budget, stop rule; incomplete arm recorded with reason); reports per-feature activation
  counts under V6; **declares the degradation target (owner decision 2026-12-21):** a ceiling on
  *reducible* reasons, per-reason breakdown, transport failures tracked separately and excluded,
  deterministic/scripted runs asserting 0.
- **D51 (owner decision 2026-12-21 — degradation):** unmet-condition visibility — render the task
  requirement (`deliver_item` + target location, then the declarative DSL) in the agent context so
  `E_TASK_REQUIREMENT_UNMET` is prevented rather than paid for in a degraded turn; resolve the D48
  merge-record design question (stay commit-time/degraded or become a repairable semantic rejection).
- **D52 (owner decision 2026-12-21 — degradation):** affordances gate closure — offer `COMPLETE_TASK`
  only when its condition is satisfied.
- **D62 (owner decision 2026-12-21 — degradation):** deep conflict diagnostics — `conflicts`/
  `stage_ms`/`commit_tx_id` filled from the real commit path with the guard (global `G3` vs per-node
  CAS), the node and `expected`/`actual` (the minimal version lands with R-b in D70).
- **D56 rider:** **V2 optionally, reduced** — arm reuse by content identity, only if the scale
  matrix needs it; key = **resolved model name** (`model_resolved.name`; `.id` is the alias) +
  source-tree hash + fixture hash + prompt manifest + seed/ticks + harness blob hash (`dirty`
  excludes `benchmarks/**`); "no reuse across a different resolved id" is D17's rule, not a blanket
  "no cross-window".
- **D61:** already carries the **activation-count evidence policy** (V6's reporting half) — keep;
  the machine skip rule lands with V1, not before.
- **Architect practice, immediately (no gate):** **V3** — pre-run the base arm from the recorded
  branch-base commit on the host while the implementer works; record base commit + manifest in the
  gate evidence; fall back to a serial pair and record why if the base drifts. Put in `WORKFLOW.md`
  at the next housekeeping.

**Verified / corrected facts (2026-12-21, `main` @ `51eab93`):**
- Pairs exist for D16, D20, D21, D41, D43–D48 (plus `final`/`s2-*`); **no pair** for D34, D35, D38,
  D39; D37 had **no gate arm** but a post-roadmap single-arm run (`B_d37`, `81bc09e`, untracked
  summary). Pair wall sums: d41–d45 10–13 min; d46 34.8, d47 29.2, d48 34.2 min; gate spans
  50–158 min (D48 158 min) — arm wall is ~20–40 % of gate wall; the proposal's "~4–8 h saved" is
  unsupported and dropped.
- `ab_external.py` flags `--arm --ticks(80) --seed(42) --s2 --capture-rejections --context-tokens
  --pause --out --force --assemble --restamp`; **no `--database`**; summary has **no** `hardware`,
  harness version, fixture hash or config object; `dirty` excludes `benchmarks/**`; `model_resolved.id`
  is the alias (`.name` is the resolved model); `prompt_hash` is per-turn context-text SHA-256
  (`context_builder.py:76-86`) and **is inside `deterministic_digest()`** — do not add manifest or
  activation fields to reports (it would move the digest); the classifier is a standalone tool.
- `make audit` checks stamps only on `benchmarks/results/summary.csv` + `ablations/summary.csv`
  (`tools/audit_repo.py:352,388`) — it does **not** verify `external/**` stamps; `.gitignore:43`
  ignores `benchmarks/results/external/arms/**`.
- **Provider-run traces are host-local, not repo artefacts (verified 2026-12-21).** The harness
  writes `trace.jsonl` next to `summary.json` (`ab_external.py:174,386`), but `.gitignore:42-44`
  (added in `ebbebbf`, X2-T5, 2026-10-23) tracks only `benchmarks/results/external/*/*.json`, so
  every tracked `summary.json`'s `trace` field is a dangling path on a fresh clone. On this dev
  machine the surviving tick-level traces live **outside** the repo in `/private/tmp`: base arms in
  `/private/tmp/<gate>-base*/benchmarks/results/external/ab-armB-<gate>-base/trace.jsonl` —
  `d45-base-clone` (80 ticks), `d46-base` (80), `d46-base-r2` (80), `d47-base-repo` (54, aborted
  attempt), `d47-base-r2` (80), `d49-base` (80) — plus the preserved D49 treatment trace at
  `/private/tmp/d49-armB-d49-trace.jsonl` and pre-D41 traces in the main
  checkout (`benchmarks/results/external/ab-armB-d37/trace.jsonl`, untracked;
  `benchmarks/results/external/ab-armB*/demo-42/trace.jsonl`) and the kept worktrees
  (`.worktrees/d16..d25`, `traces/d20`, `traces/d21`). Treatment-arm traces are written inside the
  feature worktree and vanish with it at cleanup; D48 also `rm -rf`'d its `/tmp/d48-base` clone
  after copying only `summary.json` — so D41–D48 have no tick-level trace left. Search
  **`/private/tmp`**, not `/tmp`: on macOS `/tmp` is a symlink and `find /tmp` does not descend.
- **Candidate D70 rider (owner-noted 2026-12-21; NOT in the D70 brief yet, nothing authorized):**
  a trace-retention rule / evidence minimum — preserve both arms' tick-level `trace.jsonl` before
  the worktree is removed, or record explicitly that only summaries are kept. Two related gaps found
  while diffing surviving arm traces: (a) summaries carry no token counts or cost (`wall_s`,
  `ttft_p50/p95`, `tick_duration_ms` only; `max_context_tokens`/`max_decision_tokens` are `null`
  inside `metrics`) — V5 budgets cannot be declared over unmeasured tokens; (b) the D48 system
  prompt mandates `due_tick`/`due_in_ticks` phrasing (`turn.py:184`), which is why
  `prompt_mandated_time` rose 1/48 → 17/38 in the D48 arm and characters say "do due_tick 79" — an
  input for V1's prompt-diff classifier and S1/S2 prompt review.
- **Degradation-rate placement (owner decision 2026-12-21, recorded under the standing delegation;
  nothing started — the hold before D70 stays in force):** keep `degraded` as low as possible by
  (1) making commit-time `Conflict`s with `policy=REGENERATE` repairable **in-turn** — today a
  `TurnRejected` from `commit_turn` returns immediately (`turn.py:1114-1124`) even though
  `E_STALE_SNAPSHOT` carries `REGENERATE`; a **fresh-snapshot** re-read + one capped retry (counted
  separately) turns a wasted turn into a corrected action; (2) making unmet
  requirements/affordances visible so the refusal never happens; (3) measuring it as a pooled
  **rate + per-reason breakdown over seeds 3–5** (D17), with transport failures tracked separately
  and excluded from the ceiling and deterministic/scripted runs asserting 0. Evidence: the D49
  treatment arm's 30/73 degraded turns are **exactly two refusal classes** (`E_STALE_SNAPSHOT` 17 +
  `E_TASK_REQUIREMENT_UNMET` 13; zero schema/transport), while effectively the same code varied
  `E_STALE_SNAPSHOT` 5 (D48 arm, 90 turns) vs 41 (D49 base, 129 turns) — one seed cannot prove an
  improvement. **Placement (put into the briefs above):** D70 = V5 degraded rate + per-reason
  reporting and **rider R-a** (in-turn regenerate on `REGENERATE` conflicts) + **R-b** (rejection
  detail: guard/node/expected/actual); D50 = the ceiling + multi-seed protocol; D51 = unmet-condition
  visibility; D52 = affordances gate closure; D62 = deep `conflicts` truth. **`E_TASK_REQUIREMENT_UNMET`
  stays `REJECT`-policy and is not retried** — it is the visibility lever's job.
- **Refused premise:** "no provider egress for sandboxed roles" is not a tree policy
  (`prepare-worktree-sandbox.py:245-269` allows the `.env` provider hosts for every role; D47 B2 was
  proxy TLS flakiness, not a prohibition). Host-only runs stay a convention.
- Concurrency: `tests/conftest.py` is one session-scoped `Neo4jContainer` that wipes the DB — not
  parallel-safe; live runs need a unique `NEO4J_DATABASE` per arm (`WORKFLOW.md:604-607`).
- D57/D62/D63 are not prompt-neutral (D57 conditional, D62 prompt/validator consistency, D63 "partly
  — prompt text") — the eligibility rule applies to each on its own manifest, never by assumption.
- V1's proposal list missed the S2 prompt/schema, repair texts, capability-conditional hint and
  fixture/context budget — included above.

**Refused:** "no provider egress for sandboxed roles" as a rule; V2 as written (audit does not check
external stamps, arms dir is gitignored, whole-tree hash breaks on docs-only commits, `.id` alias,
blanket no-cross-window contradicts D17); any change to `deterministic_digest()` inputs; any
mid-D49 amendment of skip eligibility. **Dropped:** the proposal's time-saved estimates.

---

## Determinism contract (standing conclusion, 2026-10-23)

The thesis never claimed that the *simulation* is deterministic. It claims that the layer which owns
state is deterministic, so that a sampled generator can be used safely. That distinction is binding for
every item in this file:

| Layer | Deterministic? | Mechanism |
|---|---|---|
| **Generation** — what an agent or the narrator chooses | **No, by design.** | model sampling; temperature/seed only narrow the distribution |
| **Orchestration** — activation, retrieval, context rendering, ordering, validation, commit | **Yes**, as a function of world state + events + seed | pure scheduler, static Cypher, sorted iteration, optimistic versions |
| **Replay** — auditing a past run | **Yes, from the log** | recorded decisions + `deterministic_digest()`; `socius replay --verify-checksums` |

Rules that follow:

1. **Proposals, not writes.** Nondeterminism may enter through *what agents and the narrator propose*;
   it never enters through *what gets committed*. The gatekeeper stays the only writer (`ADR-02`).
2. **“Same seed ⇒ same run” is not a claim.** The supported claim is “same recorded decisions ⇒ same
   run”. Byte-identity is claimed only in the `replay`/mock profile (`benchmarks/evidence/`), never for
   a remote provider.
3. **Agency grows by adding proposal kinds and actors, not by relaxing validation.** D2/D8/D12/D14 add
   actors or proposal kinds; D3/D4 add validated effects. D15 and D16 add **no** freedom — they schedule
   commits and narrow what the validator accepts.
4. **Widening generative nondeterminism is a measurement decision.** Any item that samples more behaviour
   must state how the affected numbers are re-measured (see D17).

Wording rule for the repo: “deterministic orchestrator”, “deterministic commit path”, “deterministic
replay” — never “deterministic simulation” or “deterministic agents”.

---

## Importance ranking (2026-10-23)

Ranked by expected value per unit of cost/risk, **assuming X2 is accepted first**. Tiers: T1 = next
gates, T2 = product depth, T3 = expansion, T4 = long horizon. *Contract* is the effect on the determinism
contract above: `narrows` (less freedom), `neutral`, `extends` (more generative freedom), `rewrites`
(changes the claim). Ranked position is informational; it does not authorize work.

| # | Item | Tier | Contract | Why this rank |
|---|---|---|---|---|
| 1 | ~~**D16** residual repairs~~ | — | narrows | **PROMOTED 2026-10-23 — see `TASKS.md` D16 (active).** Released when the final-tree rerun failed on exactly the deferred shapes. |
| 2 | **D18** off-stage agents | T1 | neutral | Biggest visible product defect: 2 of 3 agents idle, Marta speaks 0 lines in every trace. Blocked only on a policy decision (option 3 is a fixture change). |
| 3 | **D15** S2/agent contention | T1 | narrows (ordering) | S2-on quality loss (3 stale + 2 cypher-leak degraded turns, Kael nearly silent). Needs an ordering/visibility rule first, and the counter fixed. |
| 4 | **D19** dialogue degeneracy | T1 | neutral → narrows | Measure+bound halves delivered by D20; the **diagnostic quality** of the block is now D25 (promoted), and **D21-a** recalibration / **D22** prompt-level variety remain parked. The block as specified cannot separate self-repetition from echo — see D25. |
| 5 | **D3** typed world effects | T2 | extends (validated) | Without effects a “delivery” task cannot complete and ownership cannot change; foundation for D4/D12/D13. |
| 6 | **D4** economy / debt settlement | T2 | extends | Makes the flagship Kael–Barris thread resolvable (the debt can only be talked about today). Depends on D3. |
| 7 | **D11** log-based reproducibility | T2 | rewrites (wording) | Cheap doc/decision item that must precede any deliberate widening of nondeterminism (D2/D8), or the claims drift. |
| 8 | **D1** day clock and plans | T2 | extends (deterministic) | Gives agents goals and a `task_due` signal; only pays off once D18 makes an isolated agent reachable. |
| 9 | **D7** conversation model | T2 | neutral | Needed for D8/D9 and for thread memory beyond `:Event`; medium size, no new actor. |
| 10 | **D17** seeds, repetitions, second provider | T2 | neutral | Strengthens every number and every claim; cost is the only reason it is not #1. |
| 11 | **D5** movement realism | T3 | neutral | Teleporting undermines location semantics and the co-location signal; changes every trace. |
| 12 | **D13** 80-tick plan evaluation | T3 | neutral | Only meaningful after D1–D3 exist; defines the metric suite this backlog now uses informally. |
| 13 | **D2** narrator daily plans | T3 | extends | Adds sampled authorship of goals; needs D1's deterministic template and D11's log-based claim. |
| 14 | **D12** expanded narrator powers | T3 | extends | Needs an authority policy and overlaps D2/D3; high risk of becoming an unrestricted truth writer. |
| 15 | **D14** ambient beats | T3 | extends | Liveliness/cosmetic; needs the S2 contract plus visibility rules; must not puppet an agent. |
| 16 | **D8** human interaction | T4 | extends (unlogged actor) | New actor class with no recorded log by default — worst case for reproducibility. Needs D7 and an input/log policy. |
| 17 | **D9** multiple frontends | T4 | extends | Requires D7/D8 settled; new transport and authority surface. |
| 18 | **D10** fine-tuning | T4 | neutral | Independent of the core; gated on budget/hardware and on a decision to change inference claims. |
| 19 | **D6** coordinates / 3D | T4 | neutral | Explicitly not a thesis deliverable; needs D5 and a real adapter contract. |
| — | ~~**D20** required-field omission~~ | — | narrows | **CLOSED** — accepted Round 46, merged `a4c1d2a`. Evidence corrected the idea (hoist action→decision, do not relax the contract). Its own residual finding is now **D21**. |
| — | ~~**D16** residual repairs~~ | — | narrows | **CLOSED** — accepted Round 44, merged `99ef2b2`; no measured repair-rate improvement. |
| 1 | **D21-a** repeat-gate recalibration | T1 | narrows | The wired gate is measured **inert**: window 5 ticks vs a 12–14-tick loop period, threshold 0.85 vs observed 0.615–0.746. Cheap, but it needs a policy decision (what may be blocked). |
| 2 | **D22** dialogue brevity and variety (prompt) | T1 | neutral | One clause could cut both truncation and 6-gram reuse; needs D21's isolation discipline so it does not ride on the same arm. |
| 3 | ~~**D23** settleable debt (world affordance)~~ | — | extends | **CLOSED Round 51 — negative result, not merged** (A15 `merge nothing`): payment channel + settlement tested, fresh arm settled nothing (`0/3`, `0/5`) and repairs regressed (`3` vs `1`, `2` vs `1`). Code retained on `feature/d23-settleable-debt`; **D30** queued to ship the capability. |
| — | ~~**D27** benchmark/test runtime~~ | — | neutral | **PROMOTED 2026-12-19 — active gate** (`TASKS.md` §D27). Driver notification flood: 49.6 s → 6.0 s one-row bench; full matrix+ablations ~10 min vs ~1.8 h. |
| — | ~~**D28** CI green + notification hygiene~~ | — | neutral | **CLOSED** — Round 54, merged `96f0d29`; cleanup-D28 Round 55, merged `753f61a`. Post-merge CI 9/10: Windows `workflow-scripts` still fails on a pre-existing `expand` path assertion → D29. |
| — | ~~**D29** CI Windows green + gate-watch delivery hardening~~ | — | neutral | **CLOSED** — Round 56, merged `da80ce7`; cleanup-D29 Round 57, merged `71d6ef2`. Windows `expand` path test, gate-watch seen-marking + busy coalescing; A7 post-merge CI run id still pending. |
| — | **D30** ship the D23 agency capability | T1 | extends | **QUEUED behind D32** (human owner decision 2026-12-19): T1/T2/T3 payment channel + deterministic settlement from `feature/d23-settleable-debt`, plus restore `i:`/`t:` handle normalisation; no new arms; D23's negative result stays recorded. |
| — | ~~**D33** workflow ergonomics (conductor main sync, scope delta, cleanup naming, offline deps)~~ | — | neutral | **CLOSED** — Rounds 63–65, merged `f5dbe87`; cleanup-D33 Round 66, merged `3461482`. Windows `test-workflow.sh` green; conductor main sync; scope delta vs main; `merge-gate` accepts `cleanup-<gate>`; offline caches; README owner; riders. **A9 10/10 CI** run `50527371115`. |
| — | ~~**D31** Docker daemon access without the TCP relay~~ | — | neutral | **CLOSED — A8 RED** (Round 58, merged `05e2ed8`; cleanup-D31 Round 59, merged `a2e1f02`). Sandbox side verified (macOS CI green on the kernel probe); `workflow-scripts (windows-latest)` failed on `bash automation/tests/test-workflow.sh` → D32 remediation. |
| — | ~~**D32** D31 A8 remediation (Windows `test-workflow.sh`)~~ | — | neutral | **CLOSED — A6 RED again** (Rounds 60–61, merged `fd5535e`; cleanup-D32 Round 62, merged `fae4efb`). Socket assertions + TD-025 landed; run `50524046958` still 9/10 — Windows `test-workflow.sh` step 8 fails on a later assertion → **D33-T0** (active). |
| 4 | **D24** PDF rendering of the thesis | T3 | neutral | **Parked by owner decision 2026-10-25 — not the next gate.** Submission ergonomics, no engine behaviour. Re-open only if a PDF is actually needed (submission/review); the TOC-field and determinism questions make the "quick" shape depend on a 10-minute LibreOffice probe first. |
| 2 | **D26** temperature × context probe | T1 | neutral | ~120 provider calls, no arm: freezes recorded decision points and resamples per temperature and context variant, to separate sampling lock from memory starvation from unsatisfiable goal. Blocked only on D25-T4 (`--capture-prompts`). |
| — | **cleanup-D20** (housekeeping) | — | neutral | Not opened at merge time (human decision). The D20 worktree is retained as evidence; see `archive/TASKS-HISTORY.md` D20 merge record. |

---

## D1 — Day clock and daily plans (deterministic first) — PROMOTED (active, see TASKS.md)

**Status 2026-12-20: promoted into `TASKS.md` as the active gate D44** (autonomy roadmap #1, under the
owner's standing delegation). Architect decisions A1–A6 in the contract: `ticks_per_day = 20`, day
derived (`tick // 20 + 1`), four 5-tick phases (`rano|poludnie|wieczor|noc`), `DZIEN n | faza=…`
rendered after the `SIM` header; lazy-free deterministic plan (0–1 task per agent-day from
`derive_seed(session_seed, day, agent)`, archetypes `talk|visit|free`, key
`daily:<day>:<agent>:0`, `due_tick` = day end, cap 2 open planned tasks); new `T15_create_task.cypher`
write through the gatekeeper with `planner`/`planner-worker`; day-boundary hook in
`TickEngine.run_tick`; mock re-stamp + recorded provider pair. The contract is authoritative; the text
below is provenance only.

**Idea:** derive a day/phase from the tick (`day = tick // ticks_per_day + 1`), render
`DZIEN n | faza=...` in the prompt, and generate 0–2 planned tasks per agent at the start of a day so
agents have goals instead of wandering. Plans should include free/social slots.

**Why parked:** it is a new domain concept and would contaminate the X2 repair A/B. It also needs a
decision on whether a day is a derived value or a stored node.

**Prerequisites:** X2 accepted; current tick/task/activation semantics stable.

**Sketch when promoted:** lazy per-agent-day generation, idempotent key
`daily:<day>:<agent>:<slot>`, deterministic RNG seeded by `(session_seed, day, agent)`, plans feed
activation (not only the prompt), deterministic fallback when no planner is available.

**Open questions:** `ticks_per_day`; phase boundaries; whether to store `day` on tasks or derive it;
how plans interact with existing `due_tick`; scale behaviour for 1 000 agents.

---

## D2 — Narrator-generated daily plans — PROMOTED (active, gate D47)

**Status 2026-12-20: promoted as gate D47** (decisions N1–N6, `TASKS.md`). The text below is provenance only.


**Autonomy roadmap (2026-12-20): selected → gate D47 (with D11 wording first) — not yet promoted.**

**Idea:** let the System 2 narrator propose a `DayPlanProposal` (slots with kind/title/location/
target/window) instead of using fixed templates. The engine validates feasibility and commits via
the gatekeeper; one repair attempt, then a deterministic fallback.

**Why parked:** S2 is wired on the X2 branch but unaudited; the `System2Proposal` path commits only a
`reflect` event, and `TASK_CREATION` is not implemented. Plans authored by a model extend generative
nondeterminism (see the contract above), so they need D1's deterministic template and D11's log-based
claim first.

**Prerequisites:** D1; X2-T1; a decision on plan persistence/replay.

**Sketch when promoted:** closed-world validation (IDs exist, slots inside the day, no overlaps,
supported action kinds, at least one free slot), idempotent plan keys, accepted plan stored as world
history, replay reads the stored plan rather than calling the narrator again.

**Out of scope even then:** arbitrary `TRUTH_FACT` writes, free-form task effects, payment tasks
before an economy exists.

---

## D3 — World agency: typed effects and consequences

**Autonomy roadmap (2026-12-20): selected → gate D48 (bounded set of effects) — not yet promoted.**

**Idea:** make agents genuinely change the world: `GIVE`, `OPEN`/`CLOSE`, `READ`, `USE`, `DROP`,
`DESTROY`, resource production, ownership transfer, and reactions from affected agents. Every effect
is validated against the snapshot, applied atomically, and emits an event with cause → effect.

**Why parked:** today only `TAKE` has a graph write (`T7_item_claim`); `GIVE`/`OPEN`/`READ`/`USE`/
`DESTROY` raise `NotImplementedError` in `to_validated_actions()`. Adding effects is a larger domain
change than a prompt fix and would make the X2 A/B uninterpretable.

**Prerequisites:** X2 accepted; a decision on object state, ownership and co-location rules.

**Sketch when promoted:** typed pre/postconditions; co-location checks; consequence rules (owner
notices, trust/relationship delta, accusation task); observation feedback on the next tick; tests
for every effect and for replay from the event log.

---

## D4 — Economy and payment (`TRANSFER` / ledger)

**Autonomy roadmap (2026-12-20): only the `gold`/payment slice selected → gate D48; full ledger not selected.**

**Idea:** balances, payments, debt settlement and `TRANSFER`, so the Kael–Barris debt can actually
close.

**Why parked:** the current thesis deliberately excludes economics (P1-6 option B); a ledger is a
new tamper-safety/replay domain, not a task-list feature.

**Prerequisites:** D3; an explicit thesis decision to add economics.

---

## D5 — Movement realism: adjacency, travel time, pathfinding

**Autonomy roadmap (2026-12-20): selected → gate D49 — not yet promoted.**

**Idea:** `EXIT`/`CONNECTED_TO` edges, travel duration, arrival ticks, and validation that a
destination is reachable from the current location. Today `MOVE_TO` teleports in one tick.

**Why parked:** it would change the meaning of `LOCATED_IN`, activation and every 80-tick trace; it
is independent of the repair A/B.

**Prerequisites:** X2 accepted; a decision on whether the graph or the 3D adapter owns pathing.

---

## D6 — Coordinates and 3D integration

**Idea:** map location IDs to 3D transforms in the game/adapter; optionally add a `target_position`
to movement. The core remains coordinate-free unless distance/line-of-sight reasoning is required.

**Why parked:** the engine currently models places as a semantic graph, not geometry; adding
coordinates without a reconciliation rule creates a second source of truth.

**Prerequisites:** D5; an actual 3D adapter contract.

---

## D7 — Conversation storage beyond `:Event`

**Autonomy roadmap (2026-12-20): NOT selected (revisit only if D46 needs conversation threads).**

**Idea:** choose between: (A) current `:Event {kind:"dialogue"}` only, (B) a `Conversation` node with
`REPLY_TO`, (C) a full `:Message` model, or (D) trace-only storage. Current events are slice-injected;
threads, failed outputs, rationale and private visibility are not stored as first-class conversation.

**Why parked:** P0-2 event injection just stabilized; changing the conversation model now would
invalidate the event-memory evidence and the A/B.

**Prerequisites:** X2 accepted; a concrete interactive/frontend requirement.

---

## D8 — Human interaction mode (talk to / possess an NPC)

**Autonomy roadmap (2026-12-20): NOT selected — participant mode, not agent autonomy.**

**Idea:** let a human be a first-class participant, not just a spectator:

- **Talk to an NPC** — the human sends a message to a chosen NPC; it enters the world as a
  `dialogue` event with a human actor, and the NPC perceives/answers it on its next turn.
- **Possess an NPC** — the human takes over one agent (`a:kael`) and issues the same typed actions
  (`SPEAK_TO`, `MOVE_TO`, `BEGIN_TASK`, …) through the normal validator/gatekeeper path.
- **Direct messages / private speech** — a visibility scope for one-to-one conversation, instead of
  every line being `PUBLIC`.
- **Interrupt / async input** — input may arrive between ticks, during a tick, or while the NPC is
  waiting; the engine must decide whether it is queued for the next tick or can interrupt.
- **Spectator mode** — read-only view of events, beliefs and state; no write authority.

**Why parked:** P0-2 event injection just stabilized; private visibility and human-authored events
need a conversation model (D7), and synchronous human input changes the tick/latency contract. It
would also contaminate the 80-tick A/B.

**Prerequisites:** X2 accepted; D7; a decision on whether a human is a special `Agent` or a separate
`Player` entity; an input queue and authority model.

**Open questions:** can a human speak for an NPC while the NPC's LLM turn is in flight? Are human
messages public by default? How are they rendered in memory/prompt? What stops a human from issuing
actions the NPC could not take? Is there a “god mode” (explicitly not in scope) or only in-world
affordances?

---

## D9 — Multiple frontends and clients

**Idea:** one engine, several frontends at the same time — CLI, web UI, game client, spectator
view — with a defined contract for each:

- **Fan-out** — one writer/tick loop, many read-only views (WebSocket/SSE event stream, snapshot API).
- **Command ingress** — clients submit intents; the server validates, queues and commits them; no
  client writes Neo4j directly.
- **Session/agent binding** — which frontend controls which agent; one writer per agent; avoid two
  clients issuing competing actions for the same NPC.
- **Shared vs isolated worlds** — one shared graph with multiple humans, or separate sessions with
  separate graphs; state the isolation boundary explicitly.
- **Presence and visibility** — who can see which events, private conversations, spectator views.
- **Backpressure and ordering** — slow clients must not stall the tick; inputs need idempotency keys,
  ordering and a clear “accepted / rejected / deferred” response.
- **Recovery** — reconnect, replay from a cursor, snapshot + event stream; no lost or duplicated
  actions.
- **Auth/identity** — a client identity separate from an agent identity; a spectator is not an agent.

**Why parked:** all of D7/D8 must be settled first; multi-client write contention and shared-graph
multi-user change the SSoT/authority model. It is new surface area, not an X2 repair.

**Prerequisites:** D7, D8; an API/transport decision (CLI only vs FastAPI/WebSocket vs adapter
protocol); a concurrency/authority design.

**Open questions:** is the first frontend a game adapter or a text chat? Does one human own one agent
or can they switch? Are sessions single-writer or collaborative? How does a client see a tick that
is still committing? What is the public/private event contract?

---

## D10 — Fine-tuning (3B / 27B / LoRA)

**Idea:** fine-tune a local 3B or 27B on `context → AgentDecision` traces, with constrained decoding,
deterministic identity normalisation and an 80-tick A/B against DeepSeek.

**Why parked:** there is no fine-tuning work package; the current priority is making the S1/S2
inference path correct. A 27B is the credible local candidate; a 3B is a cost experiment. Model
choice also changes hardware/TTFT claims.

**Prerequisites:** X2 accepted; a data-generation and evaluation plan; a GPU/hardware budget;
explicit thesis approval to change the inference claims.

---

## D11 — Log-based reproducibility (the determinism claim, stated correctly) — PROMOTED (rider on gate D47)

**Status 2026-12-20: promoted as a wording rider on gate D47 (decision N3).**


**Idea:** stop promising “same seed → same run” and state the contract the system actually implements:
the *orchestrator* is deterministic given world state + events + seed; the *agents* are sampled; a run is
reproducible from its recorded decision log. The architecture already claims this (`ch3` §3.4, `ch5`
§5.1, `WN_07`, `ARCHITECTURE.md` §3.1 principle 2); D11 makes it explicit everywhere and retires the
seed-based wording. It does **not** make the simulation deterministic — it makes the claim honest.

**Why parked:** it is a claims/wording decision, not a mechanism change — which is exactly why it must be
taken before D2/D8 add deliberately sampled behaviour. It affects A/B methodology (repetitions vs single
runs, see D17), regression tests (invariants instead of exact snapshots) and the wording in ch. 1/3/5 and
`README.md`.

**Prerequisites:** owner decision; X2 accepted; one documentation pass (see the documentation follow-ups
at the end of this file). No code change required.

---

## D12 — Expanded narrator powers (`GLOBAL_EVENT`, task creation) — PROMOTED (TASK_CREATION half, gate D47)

**Status 2026-12-20: the task-creation half is promoted in gate D47; `GLOBAL_EVENT` stays refused (D47 N6).**


**Autonomy roadmap (2026-12-20): selected → folded into gate D47 — not yet promoted.**

**Idea:** let S2 propose world events, task creation and relationship deltas, not only reflections.
Current `validated_actions_for()` writes only `reflect`.

**Why parked:** needs validation and authority rules; overlaps D2/D3. Do not turn the narrator into
an unrestricted truth writer.

**Prerequisites:** D2/D3; a policy for which proposal kinds may write which graph elements.

---

## D13 — 80-tick plan evaluation (A/B/C/D)

**Promoted → gate D50 (active, `TASKS.md`), 2026-12-22 — 2×2 arms (planner × S2), 3 seeds, evaluation block.**

**Idea:** compare no plans vs deterministic plans vs narrator plans vs narrator plans + world
effects, using 80-tick runs and metrics for task completion, action diversity, consequence chains and
social-thread survival.

**Why parked:** depends on D1–D3 and a decision on stochastic evaluation (D11). It is not part of the
X2 A/B.

---

## D14 — Ambient narrator beats (world colour, not agent control)

**Autonomy roadmap (2026-12-20): selected → gate D46 — not yet promoted.**

**Idea:** let the narrator write small, non-agent beats that make the world feel inhabited: a customer
ordering at the bar, weather, a rumour in the market, a sound outside. The captured rejected S2
response contains a good example:

> „Już podaję, panie kupcze. Piwo zimne, strawa gorąca — tak jak trzeba.”

These beats would be committed as `:Event` nodes with `source=narrator` and an explicit
`AMBIENT_BEAT` kind, not as `SPEAK_TO` from an agent.

**Boundary:** this is **not** permission for the narrator to choose an NPC’s action, emit
`ACTION_PROPOSAL`/`WAIT`, or speak as a player-controlled agent. The narrator may describe the
world; it may not puppet an agent. If a beat needs an actor, the actor is an ambient extra, not
`a:kael`/`a:barris`/`a:marta`.

**Why parked:** it depends on a stable S2 proposal contract (X2), a decision about whether ambient
events can affect agent observations/memory, and a policy for what the narrator may write without
director approval. It also overlaps D2/D3/D12.

**Prerequisites:** X2 accepted; S2 contract fixed; typed proposal kinds; an `AMBIENT_BEAT` write
path through the gatekeeper; visibility rules (`PUBLIC` vs location-scoped).

**Open questions:** can ambient beats create facts or only events? Do agents perceive them on the
next tick? Can the narrator create unnamed extras, or must every actor resolve to an existing node?
How is repetition/quality controlled? Does an ambient beat count toward the 1 200-token context?

---

## D15 — S2 commits vs. agent turns (snapshot contention) — PROMOTED (rider on gate D47, option 1)

**Status 2026-12-20: promoted as a rider on gate D47 (decision N2: S2 commits at the next tick barrier).**


**Autonomy roadmap (2026-12-20): selected as a rider on gate D47 — not yet promoted.**

**Idea:** stop the narrator's gateway commits from costing agent turns a repair. In the tracked 80-tick
B+S2 confirmation, **5 of 20 turns were degraded: 3 × `E_STALE_SNAPSHOT` and 2 × `E_CYPHER_LEAK`**
(`benchmarks/results/external/ab-armB-s2-final/trace.jsonl`) because the S2 commit advanced the graph
while the tick's agent turns were committing — the first-turn `strict_graph_version` rule working as
documented, but the interaction is expensive. The same run also nearly silences one agent (Kael: 3 turns,
mean gap 19.5 ticks), so this is a quality issue, not only a counter issue.

**Measurement caveat:** `summary.json.metrics.errors` does not include fallback/degraded errors, so the
summary under-reports these codes (it lists 2 × `E_CYPHER_LEAK` + 1 × `E_REF_UNKNOWN_NODE` +
2 × `E_SCHEMA_MISSING_FIELD`). Fix the aggregation before citing the summary as evidence for this item.

**Options when promoted (pick one, do not implement all):** commit S2 only at the tick barrier after
all agent commits; give the S2 write its own non-blocking retry until the next barrier (no agent
repair); or keep the current behaviour and report S2-on repair rates separately forever. Option 1 keeps
every write inside its tick, so the recorded log stays a complete ordering; option 2 floats a write across
a tick boundary and therefore needs an explicit visibility rule before it can be promoted (see the
determinism contract above).

**Why parked:** it would change the meaning of the repair metric mid-gate and the A/B runs S2 off. The
current gate only needs the counters and the honest caveat.

**Prerequisites:** X2 accepted; a decision on whether S2 commits belong to a tick or float between
ticks; a determinism check for replay (diagnostics are excluded from the digest, S2 writes are not).

**Open questions:** does a reflection that lands between ticks become visible to the next tick or the
one after? Does deferring S2 to the barrier make `system2_committed` lag by one tick in the summary?

---

## D16 — Residual repair quality: missing and extra fields

**Promoted — see [`TASKS.md`](TASKS.md) D16 (active), 2026-10-23.** The body below is the parked
original, kept for provenance; the binding scope, acceptance and out-of-scope list live in `TASKS.md`.

**Idea:** reduce the remaining repair pressure below the X2 result (44.7 % → 22.7 % in the tracked
`ab-armB-final`, `deepseek-flash`). The 5 remaining repairs are 3 × `E_JSON_PARSE` (dialogue cut
mid-string) and **2 × `E_SCHEMA_MISSING_FIELD`, both Marta's `WAIT` turns missing `action.rationale`**
(ticks 15 and 60 of `benchmarks/results/external/ab-armB-final/trace.jsonl`). The “extra field” shape is
still only prohibited at prompt level: `extra="forbid"` turns `tone` on `WAIT` into a repair.

**Sketch when promoted:** use `RejectedAttempt.payload_excerpt` to list the fields the model actually
omits per action; then either (a) make the omitted field server-derived like `task_ref`/identity, or
(b) drop unknown extra keys deterministically for known action types (never invent values), each with a
test that fails if the rule is removed. Re-measure the same 80-tick A/B; do not claim < 10 % before it
is measured.

**Carried over from the Round 39 waiver (`TASKS.md`), required acceptance for this gate:**

1. a **fresh B/B+S2 run on the documented `deepseek-flash` alias**, with the **resolved** model id and
the run config (`timeout_ms`, `max_retries`, `ttft_deadline_ms`, `max_context_tokens`) recorded per arm —
the 2026-10-23 rerun is not reproducible without them. Do not pin an undocumented snapshot: the alias is
the vendor's documented name. The rule is **record and re-baseline**, not pin — when the resolved id
changes, re-run the comparator in the same window instead of comparing across models;
2. the transport failure **cause** in the rejection record (`InferenceClientError` currently stores only
`"inference failed after 3 attempts"` while the client carries `cause=`);
3. a **dropped-key counter** so normalisation cannot hide prompt-contract drift;
4. measured evidence that normalisation covers the observed shapes (`target`, `task_id`, `type`, `agent`,
`target_id`, `due_in_ticks`, hoisted `rationale`) and explicitly does **not** cover a missing
`action.SPEAK_TO.dialogue` (23 attempts in the aborted run), which needs the prompt or a
`json_schema`/strict mode instead.

**Why parked:** X2 deliberately deferred the extra-field rule (see X2-T2.2 “Reconciled”) because the
failure mode was unmeasured and a validator change under measurement invalidates the arm. A repair-
rate target is a new experiment with its own hypothesis, not a close-out test.

**Prerequisites:** X2 accepted; the diagnostics from T2b available (`CAPTURE_REJECTIONS=true`); a
separate gate with its own before/after.

---

## D17 — A/B statistical strength (seeds, repetitions, second provider)

**D50 rider (active, `TASKS.md`, 2026-12-22): 3 seeds per arm on one provider; the second provider/model stays parked here (and in D56).**

**Post-roadmap provider check — EXECUTED 2026-12-20** (owner decision: one quick provider run after the
prompt-affecting roadmap gates; not a gate claim). Command:
`.venv/bin/python benchmarks/harness/ab_external.py --arm B_d37 --ticks 80 --seed 42 --capture-rejections --out benchmarks/results/external/ab-armB-d37`
on clean `main` `81bc09e` (D37 + cleanup-D37 merged; `dirty=False`; `DeepSeek-V4.1-Flash` resolved;
S2 off; 80/80 ticks). Artefact: `benchmarks/results/external/ab-armB-d37/summary.json` (untracked on
`main` — the architect does not commit `benchmarks/**`; trace is gitignored).

| Metric | `B_d41_base` (2026-12-19) | `B_d41` (2026-12-19) | **`B_d37` (2026-12-20)** |
|---|---|---|---|
| ticks | 80/80 | 80/80 | 80/80 |
| turns | 25 | 21 | 24 |
| degraded turns | 1 | 2 | **5** |
| multi-attempt turns | 8 | 7 | **18** (51 attempts, repair rate 0.75) |

Degraded classes in `B_d37`: `E_SCHEMA_TYPE` 2 (`dialogue requires action SPEAK_TO`), `E_CYPHER_LEAK`
1, `E_REF_UNKNOWN_NODE` 2. Rejection detail (attempt level): **`E_PREDICATE_NOT_ALLOWED
[/memory_proposals/0/predicate]` 10**, `E_REF_UNKNOWN_NODE [/memory_proposals/0/target_id]` 4,
`E_REF_UNKNOWN_NODE [/memory_proposals/0/evidence_event_id]` 3, `E_VERB_UNSUPPORTED [/action/verb]` 2,
`dialogue requires action SPEAK_TO` 6, `provider stopped at max_tokens` 5, `E_CYPHER_LEAK [/rationale]` 1.

**Reading (honest):** the gates work mechanically — the model now actually emits `memory_proposals`
(D35 makes them real), `E_VERB_UNSUPPORTED` is handled in-loop (D41-T7), 12 `SPEAK_TO` commits landed
and the world settled its debt narrative in dialogue (Barris first denies the debt, then admits it,
offers 3 grzywien and a knife in kind; Kael refuses the knife; **no payment committed and
`completed_tasks = 0`** — the debt stays open at tick 80). But the post-roadmap tree shows **more**
multi-attempt turns (18/24) and degraded turns (5/24) than the D41 arms, and the dominant new class is
**D35's `memory_proposals` refusals being turn-fatal** (17 of 51 attempts): the schema/prompt still
advertises five predicates and free-form targets/evidence, the validator allows only `KNOWS_ABOUT` with
in-snapshot targets (owner decision A1) and a rejected proposal currently rejects the whole turn.
Single seed, single provider, different prompt/tree — not a regression verdict on any gate, but the
first post-roadmap measurement, and it points at **D43** (parked below).


**Owner decision 2026-12-19:** after the prompt-affecting roadmap gates land (D35 → D38 → D39 → D37), run **one quick provider run** as a post-implementation check with a real provider (a fresh recorded pair on a clean tree, `deepseek-flash`, 80 ticks, seed 42, resolved model id captured) — the last recorded pair (`B_d41_base`/`B_d41`) predates the D36/D35/D38/D39 prompt changes and is not comparable to the new tree. Single-seed, single-provider: not a distribution claim; multi-seed/second provider stays parked in this entry.

**Idea:** X2 compares one 80-tick run per arm on a single seed with a non-deterministic remote model.
A stronger design is 3–5 seeds per arm (or repeated runs per seed) with the median and the spread
reported, plus one second provider/model to show the effect is not `deepseek-flash`-specific.

**Why parked:** cost and sampling noise; the X2 claim is deliberately limited to “B beats A on this
measured run, not < 10 %”. Arm A is not re-sampled because a rerun would not be the same baseline.

**Evidence added by D16 (2026-10-23):** the `deepseek-flash` alias resolved to
`DeepSeek-V4.1-Flash` during the D16 runs, while the X2 sample came from whatever the alias pointed at
in the earlier window. `B_x2 → B_d16` is therefore a cross-model comparison and cannot be read as a
normaliser effect. Any future arm must record the **resolved** model id and refuse to compare arms
whose ids differ — that is now provenance, not statistics.

**Prerequisites:** X2 accepted; a decision on how many runs the budget allows; `ab-summary.json` gain
a `runs[]` array rather than one object per arm (schema change, so its own gate).

**Open questions:** per-seed freshness of the graph vs. one reset per arm; whether the thesis may cite
a median across seeds when the provider is non-deterministic at temperature 0.

---

## D43 — `memory_proposals` refusals are turn-fatal (post-roadmap provider observation) — PROMOTED (active, see TASKS.md)

**Status 2026-12-20: promoted into `TASKS.md` as the active gate D43** (owner decision: proceed with
the recommended shape). Architect decisions M1–M6 in the contract: **M1** drop invalid proposals and
commit the rest (D35-A1's whole-turn enforcement replaced; `TRUTH_FACT` stays turn-fatal), **M2** the
JSON-schema field becomes a permissive string whose description names `KNOWS_ABOUT` as the only
writable predicate (narrowing the enum would turn a wrong predicate into a schema error — refined
after the `b3bc07d` survey found the `json_object` hint already says `KNOWS_ABOUT`), **M3** no extra
predicates (D35-a), **M4** digest-neutral `dropped_proposals` counters, **M5** complete the
commit-time `TurnRejected` report builder, **M6** a recorded provider pair as evidence. The contract
is authoritative; the text below is provenance only.

**Evidence (post-roadmap provider run `B_d37`, 2026-12-20 @ `81bc09e`, 80 ticks, `deepseek-flash`).**
Rejection detail: `E_PREDICATE_NOT_ALLOWED [/memory_proposals/0/predicate]` 10, `E_REF_UNKNOWN_NODE
[/memory_proposals/0/target_id]` 4, `E_REF_UNKNOWN_NODE [/memory_proposals/0/evidence_event_id]` 3 —
17 of 51 attempts, 18/24 multi-attempt turns, 5 degraded. D35's decision A1 (only `KNOWS_ABOUT`, target
must be in the snapshot, `FEELS_ABOUT`/`OWNS`/`WITNESSED`/`AT_LOCATION` refused) is honoured by
refusing the **whole turn** (`validators.memory_proposal_rejection` → `TurnRejected`), while the S1
schema/hint still advertises the five predicates (`domain/actions.py:105`).
**Options when promoted:** (a) drop invalid proposals from the turn and commit the rest (record the
refusal without failing the turn); (b) narrow the schema literal/hint to `KNOWS_ABOUT`; (c) map the
other predicates to real edges (D35-a). **Recommended: (a) + (b) together** (turn stays productive,
model is told the truth). **Boundary:** `orchestrator/{gatekeepers,validators,turn}.py`,
`domain/actions.py`, prompt hint; one recorded provider pair to show the effect (the class is
measurable). **Not authorized.**

## D18 — Off-stage agents: activation fairness and actionable tasks

**Autonomy roadmap (2026-12-20): selected — option 3 in gate D44, option 2 in gate D46, option 1 in gate D45.**

**Idea:** make an isolated agent with no due task a first-class case instead of a silent one.

**Measured cause (2026-10-23, arm B / B+S2):** Marta takes 6 of 22 turns in arm B and delivers **0 of
the 14 spoken lines** (also 0 in arm A and in the older 120-tick trace); her mean gap between decisions
is 13 ticks. `ActivationScheduler` scores her `event 0 + task_due 0 + mood 0 + proximity 0 + recency
≤ 0.5`, below `DEFAULT_THRESHOLD = 1.0` (`orchestrator/activation.py:20,22-27,178`), so only the
anti-starvation deadline (`max_silence_ticks = 10` + `crc32(agent) % 10`) wakes her. Her only task
`t_seed_herbs` has no `due_tick`, no target and no matching item (`world/demo_v1.json:30,38-39`), so even
when awake she can only `WAIT` — her own rationales say “brak … obiektu ziół do dostarczenia”. Both
`E_SCHEMA_MISSING_FIELD` repairs in arm B are these `WAIT` turns (see D16).

**Options when promoted (pick one, do not implement all):**
1. give `task_due` a priority-based fallback, so a known task is a signal even without `due_tick`;
2. add a social pull over `KNOWS` edges (or an off-stage percept) instead of requiring co-location;
3. fix the scenario contract instead: give the task a target/location/item and Marta a `KNOWS` edge;
4. accept idle agents as intended and document the behaviour (cheapest, changes nothing).

**Why parked:** options 1–3 change activation or the demo fixture, so they change every 80-tick trace
and invalidate the recorded A/B arms; option 4 is a doc-only decision but needs the owner's call.

**Prerequisites:** X2 accepted; a decision on whether “off-stage” is a supported state with a
deterministic routine or a defect.

**Open questions:** should an isolated agent without a task be `ROUTINE` with micro-actions rather than
silent? Does a `KNOWS` edge justify attention without co-location? Should every task carry a target
validated against the snapshot (ties to D16)?

---

## D19 — Dialogue degeneracy: measure first, then bound

**Partially promoted to D20 (2026-10-23).** D20-T4 wires the existing `E_REPEATED_DIALOGUE` gate and
D20-T5 adds the degeneracy metric block, so the "measure" and "bound" halves are now in the gate. What
stays parked is the **quality claim**: no LLM-judged score, no prompt/context change to raise prose
quality. The body below is the original idea.

**Idea:** make repetition measurable from data already persisted, then decide whether to control it.

**Measured (2026-10-23, from `TickReport.commands[].action.dialogue`):** the older 120-tick trace
repeats a stock 6-gram in **34 of 48** utterances — “jeszcze dziś idę ze księgami do starszyzny” appears
in 21 of them (`traces/demo-42/trace.jsonl`). X2 arm B reuses a 6-gram in 5 of 14 lines; arm A leaks
engine vocabulary (“tick”, “task”, “status”) at **4.14** hits per 100 words, arm B at 2.66, B+S2 at 0.
Verbatim duplicates: 0 in the X2 arms, 2 in the older run. Lexical variety (MATTR-50): 0.830 (B) vs
0.880 (B+S2) vs 0.831 (older run).

**Sketch when promoted:** a read-only metric block — verbatim duplicates, distinct-opener ratio, 6-gram
document-frequency reuse, engine-vocabulary leakage, MATTR-50 — computed from the trace fields that
already exist (no new storage). Only if a threshold is agreed: controls at prompt/context level (vary
which prior lines are injected, add a repetition rule), each tested and re-measured on the 80-tick design.

**Why parked:** no owner today; the metric changes no behaviour; any prompt change would invalidate the
prompt under measurement in X2.

**Prerequisites:** X2 accepted; an agreed threshold; a reporting home (`ab-summary.json` or a small tool).

**Boundary:** this is a diagnostic, not a quality claim. It must not become an LLM-judged “quality score”
without a separate gate.

---


## D20 — Required-field omission with nothing to hoist

**Promoted — see [`TASKS.md`](TASKS.md) D20 (active), 2026-10-23.** The body below is the parked
original, kept for provenance. The promoted gate **corrects its diagnosis**: the value is not missing,
it is one level down (`action.<TYPE>.rationale` present while the decision-level `rationale` is absent,
6/6 in `B_d16` and 3/3 in `B_d16_with_s2`), so the gate hoists **action → decision** instead of
relaxing the contract, and classifies `E_JSON_PARSE` instead of guessing. `json_schema`/strict mode
remains a separate gate; the prompt stays frozen.

**Idea:** the field the model omits most often is `action.<TYPE>.rationale` at the decision level, and
the decision-level `rationale` is often missing too — so D16's hoist has nothing to lift. D16 measured
**6 such rejections in `B_d16` and 3 in `B_d16_with_s2`** (plus 2 `E_JSON_PARSE`, one turn carrying
both classes); the earlier aborted run had 23 `action.SPEAK_TO.dialogue` omissions. No validator rule
can fix this class without inventing content.

**Options when promoted (pick one):**
1. **Relax the contract where the field is semantically empty** — a `WAIT` needs no justification:
   make `rationale` optional (or defaulted) for `WAIT` and keep it required where it carries meaning
   (`SPEAK_TO.dialogue`, task actions). This is a domain-contract change with a test; it removes
   exactly the observed class.
2. **Prompt-level** — restate the required fields per action in the `json_object` hint (D16 froze the
   prompt deliberately, so this is a separate arm).
3. **`json_schema`/strict mode** — let the provider enforce required fields instead of the validator.
   Needs the capability probe and a new comparison arm.

**Why parked:** every option changes either the action contract or the prompt under measurement, so it
needs its own gate and its own before/after. Option 1 is the cheapest and the only one that is a
deterministic engine rule rather than a model request.

**Prerequisites:** D16 accepted; a decision on whether `rationale` is required for `WAIT`;
`ab-summary` comparator declared per the measurement rule.

## Documentation follow-ups (not product ideas, not ranked)

- **Provider probe concurrency (parked 2026-12-22, D56 observation — no threshold).** D56's recorded
  20-agent probe ran `--batch-size 4` (45 sequential rounds at 10.4 s/round, 470 s active wall per
  seed) while the repo default is 16; the next recorded scale measurement should use the default 16
  or an explicit concurrency sweep, `--workers` up to 4 for multi-arm matrices, and record
  `batch_size`, round count, per-round latency and TTFT under load. Batch chunking is digest-safe
  (`batch_id = f"b{tick}-{len(ordered)}"`, results mapped by `request_id`). Not a gate; the policy is
  now in `WORKFLOW.md` (role timeouts + probe concurrency, 2026-12-22).

- **Workflow nit — `report_is_current` allowlist (parked 2026-12-22, cleanup-D55 observation).**
  `automation/workflow/gate-loop.sh` `report_is_current` (line ~221) accepts a report whose `Commit:`
  is an ancestor only when every changed path after it is in `README.md` /
  `docs/engineering/{AUDIT_REPORT,TASKS,BACKLOG}.md`. A cleaner that records its own SHA in
  `docs/engineering/CLEANUP_ANSWERS.md` as a follow-up commit (`cleanup-D55`: `64a677e`) therefore
  makes the report look stale and the conductor re-runs the auditor once (D55 paid one redundant
  audit round; it happened to catch a real defect, but that was luck). Fix: add
  `CLEANUP_ANSWERS.md` (and `TECH_DEBT.md` if a cleaner is allowed to touch it post-audit) to the
  allowlist, or have the cleaner record the SHA inside the content commit. Not a gate; needs an
  `automation/**` edit and its workflow-script test. Not authorized.

- **README wording (architect-owned).** `README.md:3` and `README.md:16` still describe the core as
  “deterministic multi-agent orchestration core” without scoping; align them with the contract above.
- **DOCX rebuild.** `docs/thesis/ch3.md` (§3.4) and `docs/thesis/ch5.md` (§5.1) were scoped on
  2026-10-23; the DOCX is now older than the Markdown and must be rebuilt at the X2 close-out (X2-T5.6)
  with `python3 tools/pages_to_docx.py "docs/thesis/praca inzynierska Marcin Nisio.pages"
  "docs/thesis/praca inzynierska Marcin Nisio.docx"` (verified: 346 blocks, 5 figures, ~0.15 s). Run it on
  the **merged** tree, not before the merge: the X2 branch already carries its own rebuilt binary, so a
  rebuild on `main` first would only produce a binary conflict.
- **Aligned in this pass (2026-10-23):** `docs/engineering/ARCHITECTURE.md` (§1.2 deliverable row, §1.2
  adapter bullet, §3.1 principle 2), `docs/engineering/architecture/part2-orchestrator.md` (§1.3, §4.7
  step 5, test matrix), `docs/guides/RUN_GUIDE.md` (replay comment), `docs/thesis/ch3.md` §3.4,
  `docs/thesis/ch5.md` §5.1.

---

## D21-a — Repeat-gate recalibration (policy, not code)

**Promoted → gate D50 (active, `TASKS.md`), 2026-12-22 — window 18, threshold 0.65, three pinned cases.**

**Parked 2026-10-25, from D20's own measurement.** D20-T4 wired the existing `_repeated_dialogue`
policy and counted `repetitions_blocked`. It is wired, tested and mutated, and it **never fires**:

- `_REPEAT_WINDOW_TICKS = 5` (`orchestrator/turn.py:65`) but consecutive utterances by the same agent
  are **12–14 ticks** apart in every measured arm (the activation cadence, not the model).
- `DIALOGUE_SIMILARITY_THRESHOLD = 0.85` (`turn.py:66`) but the real loops score **0.615–0.746**
  (`B_d20`: barris restates „rozliczenie nie jest w moich rękach” at t47/t59/t71 at 0.746; the worst
  historical pair in the older run is 0.937).

So the gate as specified cannot bound the degeneracy that is actually present, and `repetitions_blocked
= 0` in every arm is a calibration fact, not an absence of loops.

**Idea:** widen the window to ≥ 15 ticks and set the threshold in the 0.60–0.70 band, with tests
pinning three cases — the older run's 0.937 pair blocked, `B_d20`'s 0.746 pair blocked, and kael's
t64/t67/t70 escalation (7 ticks apart, same demand, new tick number) **not** blocked.

**Why parked:** it *raises* the repair count by design, it changes what the engine may refuse, and it
must be measured on an arm whose baseline is fresh — the same reason D20 forbade it mid-gate.

**Prerequisites:** D21 closed (so the prompt variable is settled first); a decision on whether a
blocked line may cost a repair attempt at all.

**Boundary:** a bounded control, not a quality claim. It must not become an LLM-judged prose score.

---

## D22 — Dialogue brevity and variety (prompt-side)

**Promoted → gate D50 (active, `TASKS.md`), 2026-12-22 — one-sentence + no-restatement clause, falsifiable prediction recorded in gate evidence.**

**Parked 2026-10-25.** Measured in the D20 arms: nothing in `SYSTEM_PROMPT` (`turn.py:101-110`) or
`_structured_hint` bounds an utterance, `dialogue` allows 1 200 chars and `rationale` 600
(`domain/decision.py:230,233`), and the measured lines run 300–500 chars. Consequences already in the
traces: 3 `E_TRUNCATED` in `B_d20_with_s2`; `context_tokens_max` 1 195 of a 1 200 budget with only
**7 events** visible per turn, so long lines crowd out dialogue history.

**Idea:** one clause capping `dialogue` to a single sentence plus an explicit "do not restate what you
already said" rule, measured on its own fresh baseline arm.

**Prediction (falsifiable):** `six_gram_reuse` and `truncated` fall, events kept per turn rises, TTFT
falls. If reuse stays above 10 %, the hypothesis is wrong and the cause is scenario-side (D23).

**Why parked:** it is a second prompt variable; it must not share an arm with D21, or neither effect is
attributable. It also interacts with the `E_TRUNCATED` retry budget.

**Prerequisites:** D21 closed. **Boundary:** a mechanism claim (fewer repeats, less truncation), never a
prose-quality claim.

---

## D23 — A settleable debt (world affordance)

**Parked 2026-10-25, from reading the traces.** The flagship Kael–Barris thread cannot be resolved by any
action: `world/demo_v1.json` declares `f_seed_debt` (20 grzywien) and `t_seed_debt` (`due_tick: 60`),
but the world's items are `i_noz` and `i_list` — there is **no coin item**, `gold` is an agent property
with no mutating action, `INTERACT_WITH/GIVE` needs a `target_object_id`, and `SYSTEM_PROMPT` explicitly
forbids promising a transfer (`turn.py:108-110`). The agent is therefore asked to pursue an obligation,
told never to settle it, and renegotiates forever — the 12–14-tick loop and the reused payment excuses in
the D20 traces are that contradiction, not a memory defect (the prior utterance is visible: 7 events
kept).

**Idea (smallest version first):** add a coin `Item` the debt can be handed over with, or make `gold`
transferable through `INTERACT_WITH`; alternatively drop `due_tick` from `t_seed_debt` so failure is not
forced.

**Promoted 2026-10-25 — see `TASKS.md` §D23 (active).** D25's instruments confirmed every premise in this
entry: zero verified effect changes in all five arms, and the loop concentrated in the debtor. The gate
adds the one thing this entry lacked — a deterministic settlement predicate, because today a
`COMPLETE_TASK` proposal claims closure that nothing verifies.

**Original parking rationale (kept for provenance):** it is a world/feature change, not a prompt or
policy tweak; it invalidates every dialogue baseline and needs its own acceptance (task completion, debt
fact mutated, loop broken).

**Prerequisites:** a decision that typed world effects / an economy are in scope for the thesis (this
absorbs the old **D4** item). **Boundary:** it changes what agents *can do*; it must not be smuggled in
as a "prompt fix".

---

## D24 — Render the thesis as PDF from the same builder

**Parked 2026-10-25. Owner decision (same day): do not queue it as the next gate — keep it parked** until
a PDF is genuinely needed. The gate queue after D21 is D21-a / D22 / D23; nothing here is authorized.
The deliverable is a DOCX built by `tools/pages_to_docx.py` (964 lines;
`main()` at `:922` takes exactly two positionals, `pages_path, out_path`). Submission, review and any
future CI artefact usually want a PDF, and today none is produced: `docs/thesis/README.md` documents
only the DOCX, and the only PDF in the tree is the untracked archival supervision file.

**Idea:** one command, two outputs — keep the DOCX as the master (it is self-contained OOXML: styles,
numbering, footer fields, embedded images) and add a PDF rendering derived from it, e.g.

```bash
python3 tools/pages_to_docx.py "… .pages" "… .docx" --pdf "… .pdf"   # or: make thesis
```

The DOCX stays the editable source of truth; the PDF is a build product of the same run, so the two
cannot drift.

**What makes it non-trivial (read from the tree, not guessed):**

1. **The table of contents is field-based.** `DOCX_NOTES.md` records “TOC fields” and that the cached
   TOC was removed. A naive `soffice --headless --convert-to pdf` renders the TOC as it stands in the
   field cache — i.e. empty or stale — which is worse than no PDF. The conversion needs a
   field/index update (a LibreOffice macro, or a pre-pass that populates the cache), and that must be
   verified on the produced pages, not just on exit code 0.
2. **Fields and figures survive or they do not.** Footer page numbers and the 5 embedded figures
   must be checked in the PDF; the 5 dashed placeholder boxes (figures 2.2, 3.1–3.4, 4.1) must not
   turn into empty space. Polish diacritics and the table numbering are the cheapest smoke test.
3. **Determinism.** PDFs embed a creation time, so a rebuild is not byte-identical even from the same
   DOCX. Either set `SOURCE_DATE_EPOCH`/post-process the timestamp, or state the weaker claim
   explicitly: *text extraction is stable; bytes are not.* Do not quietly claim reproducibility.
4. **Freshness checking must not copy TD-010b.** `check_docx_freshness` (`tools/audit_repo.py:134-145`)
   is mtime-based and therefore always warns in a fresh checkout. A PDF check must be **content-based**
   (hash recorded in `DOCX_NOTES.md`), and doing both at once is cheaper than twice.
5. **The PDF is ~2 MB of binary.** Decide whether it is committed like the DOCX or built only in CI;
   committing without the hash check re-creates an untestable artefact.

**Minimal scope if promoted:** a `--pdf` flag (or `make thesis`) that renders through LibreOffice, a
committed-or-CI decision, a text-stability test (extract text, assert chapter headings and the
correction on `ch5.md:209` are present), and one hash-based freshness check covering both artefacts.

**Why parked:** no engine behaviour changes and no thesis claim depends on it; it is submission
ergonomics, and it needs a toolchain decision (LibreOffice in CI is a ~400 MB image) plus a decision on
whether a PDF joins the deliverable.

**Prerequisites:** the TD-010b decision (make freshness content-based). Available locally: no
LibreOffice on this machine is assumed, so the first task is a capability probe, not a code change.

**Boundary:** `tools/**`, `Makefile` and `.github/**` are outside the architect's write surface; this is
implementer/cleaner work with an explicit `TASKS.md` gate. It must never hand-edit the DOCX or the PDF,
and it must not make the DOCX a second-class artefact.

**Open questions:** PDF committed or CI-only? Is the DOCX still the submission artefact (currently yes,
`DOCX_NOTES.md`), or does the PDF become the one that gets submitted? Does the PDF need the field-based
TOC at all, or would a static TOC with page numbers be acceptable?

---

## D26 — Frozen-context resampling probe (temperature × context)

**Parked 2026-10-25, immediately after D21.** D21 proved the model follows the hint exactly (remove
`rationale` from the action shapes and it stops emitting it, 22/22), which means prompt-level field
shuffling cannot buy anything the normaliser does not already buy. Three candidates remain for the
repetition/loop problem, and the current instruments cannot tell them apart:

1. **sampling lock** — every arm so far ran greedy: `inference/client.py:99` defaults
   `temperature=0.0` and `orchestrator/turn.py:620-626` never passes one;
2. **memory starvation** — `recent_events` returns up to 15 events in a 20-tick window
   (`graph/repository.py:183`) but the 1 200-token budget renders ~5 (`events_kept` ≈ 5/turn,
   `events_dropped` 0 → 14 in D21, `context_tokens_max` 1 199/1 200);
3. **unsatisfiable goal** — `f_seed_debt` cannot be settled (no coin `Item`, `gold` immutable,
   `SYSTEM_PROMPT` forbids promising transfers), so the only available move is renegotiation.

**Design.** Freeze recorded decision points, rebuild their exact context **once**, and resample N times
per cell. No world simulation, so no trajectory divergence.

| | |
|---|---|
| frozen points | `barris@t59` (loop peak), `kael@t70` (escalation peak), `barris@t35` (control, no repeat) from `traces/d21/ab-armB-d21.trace.jsonl` |
| temperatures | `0.0`, `0.7`, `1.0` |
| context variants | as-is (1 200), budget 3 200 (all events survive), `f_seed_debt` omitted |
| samples / cell | 5 (120 calls total, ≈6 min at the measured TTFT p50) |
| metrics / cell | distinct openers, mean pairwise similarity, 6-gram reuse, `P(action type changes)`, verbatim duplicates, JSON-valid rate |

**Decision rules, fixed before the run:**

- diverse at `T=1.0` as-is → **sampling-locked**: promote a decoding-parameter arm; D21-a becomes secondary.
- near-identical at `T=1.0` as-is → **context-locked**: D23 first; temperature deprioritised.
- behaviour changes at `T=0.0` with budget 3 200 → **memory starvation is binding**: a memory/context gate
  before D23.
- topic changes when `f_seed_debt` is removed → **unsatisfiable goal confirmed**: D23 confirmed.

**Why it sits under D25 rather than inside it.** It is the same family — measurement — and it answers
the one question D25's own instruments cannot: *is a 17 % reuse figure a property of the system, or of
one greedy rollout?* Every number we own today comes from a single sample per turn at `temperature=0`.
But it is a different instrument **class**: D25 is deterministic code plus recomputation over stored
traces, D26 spends provider calls and produces an experiment. Two constraints keep them apart:

1. **Gate size and auditability.** D25 already carries seven tasks and thirteen acceptance items; adding
   a 120-call experiment with fixed decision rules would mix "write the instrument" with "prove the
   instrument", which is the conflict the auditor would have to unpick.
2. **Ordering matters one way only.** D26 needs prompt capture, and D25-T4 ships it. Nothing in D25 needs
   D26. So D25 first is strictly cheaper.

**Status: queued as the immediate follow-on.** Promoted to a gate as soon as D25 is accepted and merged
(no separate backlog revival step needed — the architect promotes it from this entry). Until then it is
parked, and its results must be read through D25's instruments (per-speaker split, intervals,
`indistinguishable` labelling) rather than through the pooled block.

**Prerequisites:** D25 accepted (T4 in particular). **Boundary:** `bench/` only; production
`temperature` stays 0 until a separate decision, and no prompt or world change rides along.

**Open questions:** do 5 samples per cell give usable intervals, or is 10 required? Should the probe use
`seed` fixed across samples (isolates temperature) or varied (isolates provider nondeterminism)?

---

## D27 — Benchmark and test runtime: the Neo4j notification flood

**Promoted 2026-12-19 — see `TASKS.md` §D27 (active).** Human-owner decision: D23 benchmark waits were
unbearable. The full contract (T1 factory, T2 logger, T3 re-stamp/identical numbers, conditional T4
session reduction, A1–A8) is in `TASKS.md`; the text below is the original parking evidence.

**Original parking note (2026-12-19).** Measured while re-stamping D23's mock benchmark matrix. The cost is not the model or the tick logic: it is the Neo4j
driver's per-query notification stream. On the D23 sandbox the identical one-row command
(`socius bench --scenarios demo --configs graphrag --seeds 1 --horizons 50`) took **49.6 s** as-is and
**6.0 s** with the workaround (~8×; 50 ticks of `graphrag seed=1`). The 30-row matrix + 40-row ablation
re-stamp then completed in **~10 min** (row `wall_s` sums 184.6 s and 352.5 s) instead of the projected
**~1.8 h** (~0.88 s/tick with the mock `ScriptedInference`).

**Root cause (read from the tree).** `src/socius_engine/graph/connection.py:18` already passes
`notifications_min_severity="OFF"`, but the benchmark/test paths build raw drivers without it:
`src/socius_engine/cli/commands/bench.py:152`,
`benchmarks/harness/{scale.py:157,ab_external.py:213,evidence.py:140,external_pilot.py:87}`,
`tests/conftest.py:39`. Every query emits a `Neo.ClientNotification` that the driver serializes and
logs (~16 000 lines / ~38 MB for 13 runs before the D23 timeout). The D23 workaround lives only in the
temporary `/tmp/d23_fast_support/sitecustomize.py` (`logging.disable(WARNING)` plus
`notifications_min_severity="OFF"`) and is not committed; delete it when this gate lands.

**Design.** T1: one shared driver factory (or `Neo4jConnection`-equivalent) used by every site above,
with `notifications_min_severity="OFF"` and only the driver's notification logger silenced (no broad
`logging.disable` that hides real errors). T2: prove identical numbers — same commit, all measured
columns identical before/after (only timing columns may move) — and record a timed one-row benchmark
(≤ 10 s) plus the full matrix+ablations (≤ 15 min) with commands and output. If T1 alone misses the
timing target, a second task may batch the per-tick Neo4j round trips (activation signals N+1 reads,
session reuse) — record it as T3 rather than smuggling it into T1.

**Prerequisites:** none. **Boundary:** driver construction and harness plumbing only; no change to
metrics, seeds, horizons, world, prompts, inference, provider calls, or any gate verdict; `make audit`
0 fail. **Confirmed at promotion:** D27 runs ahead of parked D26; conditional T4 (per-tick session/query
reduction) is allowed only if T1+T2 miss the timing target.

---

## D29 — CI Windows green + gate-watch delivery hardening — CLOSED (archive)

**Closed** — Round 56, merged `da80ce7`; cleanup-D29 Round 57, merged `71d6ef2`. Full contract, merge
record and cleanup record are in
[`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). The text below is the original queue entry, kept
for provenance.

**Queued 2026-12-19 at the D28 merge boundary.** Two follow-ups discovered during D28:

1. **Windows CI failure (D28-A8 not yet clean).** GitHub Actions run `50480439778` on `96f0d29` is
   9/10 green; `workflow-scripts (windows-latest)` fails at `automation/tests/test-sandbox.ts:176`:
   `expand("sub/file", "/tmp/base")` returns `D:\tmp\base\sub\file` while the test expects
   `join("/tmp/base", "sub/file")` = `\tmp\base\sub\file`. The assertion was pre-existing and only
   became reachable once the `typebox` install fix let the job proceed. Fix the test and/or `expand`
   semantics to match `policy.ts`'s documented platform rules, cover win32/posix in the test, and
   verify the post-merge CI run is 10/10 green (record run id/URL).
2. **Gate-watch delivery hardening (residual duplicate-feel injection).** D28 fixed historical replay
   on gate rename and OS-notification duplicates, but `gate-watch.ts` still sends a follow-up for each
   attention event while the architect is busy: events already handled through
   `gate_control status/resume` (e.g. `approval_needed` followed 0.7 s later by `audit_verdict`, then
   `merge_ready` after resume) can still arrive after the turn. Mark the current events length as seen
   whenever the `gate_control` tool executes, buffer/coalesce attention events while busy and flush at
   most one combined injection when idle, dropping anything already seen. Tests in
   `automation/tests/test-sandbox.ts`: event while busy + `gate_control(status)` in-turn → no post-turn
   injection; burst of two attention events while busy → at most one combined injection; a genuinely
   new event after idle is still injected once; gate-rename baseline still holds.

**Prerequisites:** cleanup-D28 merged. **Boundary:** `.pi/extensions/gate-watch.ts`,
`automation/tests/test-sandbox.ts`, `automation/tests/test-workflow.sh`, `.pi/extensions/local-sandbox/lib/policy.ts`
(if the Windows semantic fix belongs there) only; no `src/**`, `tests/**`, `benchmarks/**`, `world/**`,
thesis/DOCX or CI-step weakening; benchmark stamps stay valid (no re-stamp); no D23 agency code.
**Done when:** all 10 CI jobs green on main after the merge push, and the notification regression tests
fail on the old behaviour.

---

## D30 — Ship the D23 agency capability (payment channel + settlement + handle parity) — PROMOTED (active)

**Promoted 2026-12-19 — see [`TASKS.md`](TASKS.md) §D30 (active).** The binding contract (T1–T6,
A1–A11, scope boundary, out-of-scope) lives there; the text below is the original queue entry, kept
for provenance.

**Corrected provenance at promotion.** The retired branch SHAs quoted below
(`6a0c2ae`/`b74e063`/`f7b2a19`/`3ca01b5`) are **not resolvable in this clone** (the D23 branch
history was rewritten before retention). The retained branch is `feature/d23-settleable-debt` @
`fd8879f`: `7a46d10` = T1+T2+T3, `fd8879f` = T3a `i:`/`t:` handle normalisation. The branch is 140
commits behind `main` — the capability is **ported**, not merged; D23's external-arm artefacts stay
on the branch.

**Queued 2026-12-19 by human-owner decision, immediately behind D29; now behind D31** (owner decision
2026-12-19, same day: the relay change is promoted as the next gate after cleanup-D29). Human owner: D23 added and
tested the ability that should be implemented anyway — more agency of agents over the simulation —
independent of D23's negative measured outcome on the prompt arm. D23's own contract closed with A15
`merge nothing`; the capability therefore ships under its own gate (the auditor noted this needs a
contract decision, not an auditor override).

**Base / reuse.** `feature/d23-settleable-debt` (code `7a46d10` = T1 coin `i_mieszec`,
T2 settlement predicate + `T10_transfer_item` + `T11_settle_debt` + validator guard, T3 single prompt
clause; `fd8879f` = T3a `i:`/`t:` handle normalisation). Reuse the tested code and the existing D23 pair as evidence; no new
provider arms are required. **Explicit addition:** restore the `i:`/`t:` handle normalisation (T3a) as
an independent engine-correctness task, because the renderer teaches those prefixes and the payment
channel rejects its own `i:i_mieszec` without it.

**Acceptance (to write into `TASKS.md` at promotion):** D23 A1–A5 + A14 (handle parity) hold on the
shipped tree with tests; the single prompt clause is the only prompt change; mechanical gate green;
D23's negative result remains recorded verbatim; no claim that the model now pays. **Boundary:** no new
actions/verbs/fields/error codes, no economy expansion, no salience/`DEPENDS_ON` change, no
temperature/sampling experiment (D26).

---

## D31 — Docker daemon access without the TCP relay (macOS Seatbelt) — CLOSED (archive)

**Closed** — Round 58, merged `05e2ed8`; cleanup-D31 Round 59, merged `a2e1f02`. A8 CI was RED
(`50521434284`, 9/10 — Windows `test-workflow.sh`), remediation opened as **D32**. Full contract, merge
record and cleanup record are in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). The text below
is the original queue entry, kept for provenance.

**Problem (read from the tree).** On macOS the TCP→Unix relay `tools/docker_tcp_relay.py` exists only
because the Seatbelt profile cannot reach Docker's Unix socket: `tools/docker_tcp_relay.py:1-9`
(Docker Desktop 4.x removed the `tcp://localhost:2375` checkbox; the daemon socket is
`~/.docker/run/docker.sock`), `.pi/extensions/local-sandbox/lib/backends/seatbelt.ts:66-84` emits
`(deny network*)` plus only `(remote tcp "localhost:<port>")` for `allowLoopbackPorts`
(`2375, 7687, 7474, 7688` from `automation/workflow/prepare-worktree-sandbox.py:213`), and
`automation/workflow/_common.sh:277-289` defaults `DOCKER_HOST=tcp://localhost:2375` when not Windows
(npipe) or WSL2 (Unix socket). Measured costs of the workaround: roles blocked whenever the manual
daemon is not running (`AUDIT_ANSWERS.md:1198-1201`, `:2738`), and a fixed unauthenticated
root-equivalent Docker API on `127.0.0.1:2375` reachable by every local process for as long as the
relay runs (the real socket is owner-only, `srwxr-xr-x` on this host).

**Chosen approach (human decision 2026-12-19): allowlist the Docker Unix socket path in the Seatbelt
profile.** Add a policy field (e.g. `allowUnixSockets: string[]` or an explicit `dockerSocket`) to
`SandboxPolicy`, emit `(allow network-outbound (remote unix-socket (path-literal "<path>")))` in
`buildSeatbeltProfile()`'s `proxy` branch (older macOS accepted `(allow network-outbound (literal
"<path>"))`), resolve the socket path from `docker context inspect` / `DOCKER_SOCKET` instead of
hardcoding `~/.docker/run/docker.sock`, and have `role.sh`/`_common.sh` default `DOCKER_HOST` to
`unix://<path>` on macOS; drop `2375` from `allowLoopbackPorts` once the relay is gone and delete (or
demote to a fallback) `tools/docker_tcp_relay.py`.

**Fallback if the SBPL filter cannot be verified on the target macOS version:** per-session auto-bridge
inside the extension — spawn an ephemeral-port TCP→socket bridge per session (mirroring
`linux-netns-relay.mjs`) and inject `DOCKER_HOST` into the child env, killing it on exit. Do not keep
the manual fixed-port daemon.

**First task is a probe, not code.** The architect could not verify the SBPL syntax from a sandboxed
session (`sandbox-exec` nested -> `sandbox_apply: Operation not permitted`; Unix-socket `bind` -> `EPERM`),
so the implementer must first prove on a real host that a profile allowing only the Docker socket path
can `connect()` to it and that a path outside the allowlist is still denied, and record that output.

**Prerequisites:** cleanup-D29 merged. **Boundary:** `.pi/extensions/local-sandbox/**`,
`automation/workflow/{_common.sh,role.sh,preflight.sh,prepare-worktree-sandbox.py}`,
`automation/tests/test-sandbox.ts`, `tools/docker_tcp_relay.py`, and the matching workflow/policy docs;
no `src/**`, `tests/**`, `benchmarks/**`, `world/**`, thesis/DOCX, provider or measurement change; the
sandbox must stay fail-closed for every path/port not explicitly allowlisted; `test-sandbox.ts` must
keep covering proxy allow/deny/ask-failure/CONNECT/relay, Linux bwrap and Windows policy paths.
**Done when:** a sandboxed role reaches Docker through the socket path on macOS with no relay process
running, the non-allowlisted socket/port is denied by a test that fails if the rule is removed, the
Windows npipe / WSL2 Unix-socket defaults are unchanged, and CI is green on all 10 jobs.

**Open questions:** exact SBPL operator (`remote unix-socket` vs `literal`) on the owner's macOS
version; multiple runtime sockets (`docker context`, colima, OrbStack) — allow one resolved path or a
small list; whether the extension should expose a generic `allowUnixSockets` (process-level) or a
Docker-specific field; keep `docker_tcp_relay.py` as a documented fallback or delete it.

---

## D32 — D31 A8 remediation: Windows `test-workflow.sh` socket-path assertions — PROMOTED (active)

**Promoted 2026-12-19 immediately after cleanup-D31 merged — see `TASKS.md` §D32 (active).** The text
below is the original queue entry for provenance; the binding acceptance table (incl. the TD-025 rider
and the A6 10/10 CI check) is in `TASKS.md`.

**Queued 2026-12-19 at the D31 A8 check.** GitHub Actions run `50521434284` on D31's merge `05e2ed8`
is 9/10: `workflow-scripts (windows-latest)` fails at step 8 `bash automation/tests/test-workflow.sh`;
steps 9-11 (`tsx test-sandbox.ts`, `esbuild`, `tsc`) are skipped. The macOS job (kernel verifier for
the new Unix-socket probe) and the ubuntu job pass.

**Most likely cause** (job log unreachable from the architect sandbox: it redirects to
`productionresultssa7.blob.core.windows.net`; owner to paste the `FAIL ...` line): D31 added
assertions in `automation/tests/test-workflow.sh` of the form
`net.allowUnixSockets.some((p) => p.endsWith("/d31-extra.sock"))`, while
`prepare-worktree-sandbox.py:unix_sockets()` emits `os.path.realpath(...)`, which on Windows returns
`C:\...\d31-extra.sock`. The separator-sensitive `endsWith` is false there; the companion `every()`
check already accepts drive paths. Verified as a logic bug with node:
`["C:\\tmp\\t\\d31-extra.sock"].some(p => p.endsWith("/d31-extra.sock")) === false`,
`.endsWith("d31-extra.sock") === true`.

**Scope when promoted (small):** `automation/tests/test-workflow.sh` (separator-portable path suffix
checks; optionally also accept both separators), any other D31 assertions with the same bug, and
`docs/engineering/AUDIT_ANSWERS.md`; no product change, no CI weakening. Verify locally (macOS/Linux)
and confirm **10/10** CI on `main` after the merge push.

**Done when:** all 10 jobs green on `main` after the fix merge, with the run id/URL recorded in the
merge record. **Prerequisites:** cleanup-D31 merged (met: `a2e1f02`).

---

## D33 — Workflow ergonomics + remaining Windows `test-workflow.sh` fix — PROMOTED (active)

**Promoted 2026-12-19 — see `TASKS.md` §D33 (active);** the binding acceptance table (A1–A9) and tasks
T0–T6 are there. Queued
by human-owner decision ("Queue the workflow improvements as next gate") after the D29/D31/D32
session exposed the same structural mismatches repeatedly; opened after `cleanup-D32` merges, ahead
of D30. **T0 (added at promotion):** the remaining `workflow-scripts (windows-latest)` failure in run
`50524046958` — the D31 `allowUnixSockets` assertion is fixed by D32, so a later assertion in
`automation/tests/test-workflow.sh` still fails; diagnose from the real output (owner runs
`bash automation/tests/test-workflow.sh` on Windows or pastes the `FAIL ...` line) and make the
script pass on all three OSes. The text below is the original queue entry for provenance.

**Evidence from the session (each observed, not hypothetical):**

1. **TD-023 — "merge current `main` before the final commit/audit" vs `denyWrite` on contract files.**
   WORKFLOW requires implementer and cleaner to merge `main`; `prepare-worktree-sandbox.py:31-65`
   (`ROLE_DENY_WRITE`) denies writing `docs/engineering/TASKS.md`/`BACKLOG.md` for both. Whenever `main`
   moved those files mid-gate the merge failed (`unable to unlink old ...: Operation not permitted`) →
   role `BLOCKED` → architect sync by hand. Occurrences: cleanup-D28 (`a9259ad`→`befa731`),
   cleanup-D29 (`a837b45`/`c03d6aa`), cleanup-D31 (`102e896`/`da92e67`), and the D32 implementer worked around it
   with `git update-index --skip-worktree docs/engineering/TASKS.md` which left the on-disk contract
   **stale** (new **TD-026**).
2. **TD-019 — `check-role-scope.sh` counts `main`'s own commits as role edits.** The loop calls it with
   the pre-run head (`base_ref = git merge-base <pre-run-head> HEAD`, `check-role-scope.sh:58`); after
   the role merges `main`, the main-side contract edit appears in the delta. Hit in D27 and twice in D32
   (`scope_violation` after `020ea4b` and after remediation `6d3e345`), both times
   `git diff main..HEAD -- docs/engineering/TASKS.md` was empty.
3. **Cleanup gate-name dance.** The cleanup auditor writes `Gate: cleanup-<gate>`; `merge-gate.sh`
   requires the report gate to match TASKS.md's `Gate:`, so the architect renamed `Gate: D29` →
   `cleanup-D29` (and D28, D31) before every cleanup merge. `gate-loop.sh:50-64`
   (`cleanup_evidence_for_gate`) already accepts the `cleanup-` prefix; `merge-gate.sh` should mirror it
   when `Branch: chore/*`.
4. **Roles cannot run the mechanical gate first try.** No `tsx`/`typebox`/`typescript` locally and the
   registry is denied (auditors fell back to temp copies with stubs); bare `make audit/lint/typecheck`
   fail on the read-only `.runtime/cache` (`Could not acquire lock ... Operation not permitted`) so every
   role rediscovers `UV_CACHE_DIR=/tmp/...`; loopback-bind tests and the D31 kernel probe fail inside
   the role Seatbelt (correctly — CI is the verifier, but WORKFLOW never says so).
5. **README status row has no owner with scope.** The `TASKS.md` preamble puts "README status row
   updated in it" in the gate commit; `check-role-scope.sh:95-99` names only the auditor as a README
   writer; per-gate A5/A6 lists (D29, D32) exclude it. The architect wrote every row in housekeeping.
6. **Headless approval queue offers `allow | deny` where `allow` is a no-op**
   (`local-sandbox/lib/headless-approvals.ts:8-11`: the answer does not grant network access). Five such
   entries (4 × `registry.npmjs.org`, 1 × `api.github.com`) in the session, all answered `deny`.
7. **Minor:** stale references created by a gate fall outside its A6 scope (D31 left
   `.pi/roles/implementer.md:25`, `docs/guides/local-sandbox.example.json:14`,
   `AUTONOMY_PLAN.md:60` stale; `.pi/agents/impl-tooling.md:11` became TD-024); the loop's state dir
   mixes feature and cleanup runs for one gate (`.runtime/gate-loop/D32/events.jsonl`), which let
   `gate-watch` deliver an already-triaged `cleanup_result BLOCKED` after resume.

**Tasks when promoted (pick the bounded set; T1–T4 are the payoff):**

- **T1 — conductor-side `main` sync.** `gate-supervisor`/`gate-loop` runs outside the role sandbox:
  merge current `main` into the worktree before each role step and before the auditor, commit the merge
  as the conductor, report a real conflict as `blocked`. Closes the TD-023/TD-019 loop: no contract
  write inside a role, no skip-worktree workaround, no stale on-disk contract (TD-026).
- **T2 — role delta against `main`.** `check-role-scope.sh`: compute the role delta from
  `git diff main..HEAD` (tracked) plus untracked files, with a blob-equality exclusion against `main`
  (the rule `merge-gate.sh` already uses for post-audit deltas). Closes TD-019 even if T1 is skipped.
- **T3 — `merge-gate` accepts `cleanup-<gate>`.** Mirror `cleanup_evidence_for_gate`: when
  `TASKS.md Branch:` is `chore/*`, accept a report gate of `cleanup-<active-gate>`. No manual header
  rename before cleanup merges.
- **T4 — offline deps + writable caches.** `worktree.sh` warms the extension test deps CI installs
  (`typescript@7.1.2 @types/node@26.6.12 typebox@1.3.27 tsx`) from a shared cache into the worktree;
  `make` targets default `UV_CACHE_DIR`/`RUFF_CACHE_DIR`/`MYPY_CACHE_DIR` to a writable per-worktree
  path; WORKFLOW states which verifications are CI-only (loopback bind, nested kernel probe).
- **T5 — README row owner.** One owner only: either drop the preamble sentence and assign the row to
  architect housekeeping, or add it to the auditor's step; align prompt + `check-role-scope.sh`.
- **T6 — riders (cheap).** Headless approval option wording (`acknowledge` instead of `allow`); an
  `audit_repo.py` dead-reference check (a tracked file naming a missing path — would have caught
  TD-024 at CI time); per-branch loop state dir (`.runtime/gate-loop/<gate>-<feature|cleanup>`).

**Boundary:** `automation/workflow/**`, `automation/tests/{test-workflow.sh,test-sandbox.ts}`,
`Makefile`, `tools/audit_repo.py`, `.pi/extensions/local-sandbox/lib/headless-approvals.ts`,
`docs/engineering/WORKFLOW.md` (+ prompts/README references); **no** `src/**`, `tests/**`,
`benchmarks/**`, `world/**`, thesis/DOCX, and no change to gate verdict semantics; `test-workflow.sh`
must stay green on ubuntu/macos/**windows** — its own Windows portability is part of the acceptance.

**Done when:** a role that merges `main` with a moved contract never blocks or false-flags; the
cleanup merge needs no `Gate:` rename; roles can run the mechanical gate first try offline; CI 10/10 on
`main` after the merge.

---

## Tooling follow-ups (queued 2026-12-19 at the D27 boundary)

### TD-018 — worktree `.venv` provisioning and the per-platform `uv` cache

**Recorded at the D27 boundary (observed during D27 startup).** Three failure modes in worktree venv
provisioning:

1. `automation/workflow/worktree.sh` runs `. automation/runtime/use-runtime.sh && uv sync --frozen
   --offline --quiet`; on failure it only prints a warning and leaves a half-built `.venv`
   (`pyvenv.cfg`, `bin/python` symlink, empty `site-packages`). The D27 implementer spent ~5 min
   probing it before falling back to copying the retained D23 worktree's `.venv` and rewriting
   `_editable_impl_socius_engine.pth`.
2. `.runtime/cache` is shared across platforms but held only Windows native wheels for `mypy 1.20.2`
   (`cp311-win_amd64`), so `uv sync --frozen --offline` fails on Linux and new worktrees then try
   `pypi.org`/`files.pythonhosted.org` (fail-closed sandbox denials).
3. Copying a `.venv` between worktrees is not portable because the editable `.pth` pins an absolute
   source path.

**Suggested fix:** remove the partial `.venv` on warm failure and print the recovery command; add a
once-per-platform `automation/runtime/warm-cache.sh`; make `preflight.sh` probe `uv sync --frozen
--offline --dry-run` with an actionable message; document in `WORKFLOW.md` that a `.venv` is never
copied across worktrees. No standing PyPI allow in the role network policy.

### TD-027 — `audit_repo.py` dead-reference check (candidate)

**Recorded 2026-12-19 (D33 out-of-scope note).** D31 deleted `tools/docker_tcp_relay.py` and changed
the macOS `DOCKER_HOST` default, but four files outside its A6 scope kept stale references
(`.pi/roles/implementer.md:25`, `docs/guides/local-sandbox.example.json:14`,
`docs/engineering/AUTONOMY_PLAN.md:60`, `.pi/agents/impl-tooling.md:11` → TD-024); the architect fixed
them in housekeeping and cleanup. A small check in `tools/audit_repo.py` that flags path-like tokens
referencing files that do not exist (`tools/<name>.py`, `automation/...`, `docs/...`) would have failed
CI at D31 merge time. Candidate; needs a careful allowlist for historical/archive files.

---

### TD-023 — cleaner sandbox cannot perform the required `git merge main` when `main` moved contract files

**Recorded 2026-12-19 at the cleanup-D29 blocked handoff (second occurrence; first was cleanup-D28
`a9259ad` -> `befa731`).** WORKFLOW requires both implementer and cleaner to merge current `main` into
their branch before the final test/commit/audit. The cleaner's `.pi/local-sandbox.json` `denyWrite`
protects `docs/engineering/TASKS.md` and `docs/engineering/BACKLOG.md` (architect-owned), so when `main`
advanced those files the merge failed with `unable to unlink old 'docs/engineering/TASKS.md': Operation
not permitted` (no content conflict). The architect had to perform the merge (`388fc45`) and clear the
stale blocked handoff before the cleaner could re-verify. Cost: one blocked loop, one architect
triage, one extra cleaner run.

**Suggested fix (pick one, do not widen the cleaner's write scope):** (a) document in WORKFLOW that the
architect performs the `main` sync for the cleanup worktree before the cleaner's final pass; or (b)
allow the merge to land contract files identical to `main`'s blob without counting as a cleaner write
(same idea as TD-019's blob-equality check) so the merge commit itself is not a scope violation.

---

### TD-019 — `check-role-scope.sh` flags main-side contract commits merged into a branch

**Recorded at the D27 boundary (observed at the end of the D27 implementer run).** The scope check
computes the role delta from the pre-run branch head (`base_ref = merge-base(base, HEAD)`). When the
implementer merges current `main` before finishing and `main` itself moved a contract file
(D27: `docs/engineering/TASKS.md` gained `ImplementerWrite:` in `c7e7b75`), that main-side change
appears in the delta and the run fails with `implementer has out-of-scope changes` — a false
positive. In D27 the architect verified `git diff main..HEAD -- docs/engineering/TASKS.md` was empty
and resumed the loop; the auditor confirmed no contract edit.

**Suggested fix:** exclude paths whose branch blob is identical to `main`'s from the role delta (or
compute the delta against `main..HEAD` for tracked paths, keeping the pre-run head only for
untracked additions), and add a workflow test for the merge-main-then-scope-check case.

---

## cleanup-D20 — not opened (housekeeping)

**Recorded 2026-10-25 at merge time.** The D20 gate was merged (`a4c1d2a`) without a `cleanup-d20`
worktree, by explicit human decision. The `.worktrees/d20-repair` worktree is retained so the raw
gitignored traces stay replayable, and copies were preserved in `traces/d20/` (main checkout,
untracked). Two consequences stay open and are cheap to do later: the D20 `README.md` status row is
still missing (architect-owned since D33-T5), and `TECH_DEBT.md` / `CLEANUP_ANSWERS.md` citations that pointed at the
D20 heading now resolve into `archive/TASKS-HISTORY.md`.

---

## TD-010b — the DOCX freshness check always warns on a clean checkout

**Recorded 2026-10-25, measured in a fresh clone.** After the README link fix (`f688a3d`) a fresh
checkout reports `audit: 0 fail, 1 warn`, exit code 0. The warn is structural, not content:

```text
1792943733.850207  -0.001134s  docs/thesis/ch5.md
1792943733.851341  +0.000000s  docs/thesis/praca inzynierska Marcin Nisio.docx
1792943733.863275  +0.011935s  tools/pages_to_docx.py    ← always stamped last
```

`check_docx_freshness` (`tools/audit_repo.py:134-145`) takes the max mtime over `tools/pages_to_docx.py`
plus `docs/thesis/ch*.md` and compares it with the DOCX. Git writes paths in index order, so
`tools/…` lands ~12 ms after `docs/thesis/…` on every checkout: the generator is newer than its own
output by construction, and the WARN can never clear on CI no matter how fresh the DOCX is.

**Idea (one line):** drop the generator from `sources` (its mtime says nothing about the DOCX) and/or
compare a hash recorded in `DOCX_NOTES.md` instead of a timestamp.

**Why parked:** it is a `tools/` change, outside the architect's write surface, and it is WARN-only —
it has never failed the gate. The DOCX itself is correct and committed; only the check is wrong.

**Prerequisites:** none. **Boundary:** do not "fix" it by touching the DOCX to bump its mtime.

---

## Source-survey triage (2026-12-19)

Queued from the read-only whole-`src` survey of `main` @ `d369e6e`
([`SRC_SURVEY.md`](SRC_SURVEY.md)). **Parked, not promoted.** The next promotion slot stays **D30**
(ship the D23 agency capability). Each item below is one candidate gate; none is authorized. Cleanup
candidates from the same survey were routed to the cleaner-owned [`TECH_DEBT.md`](TECH_DEBT.md) and
are not repeated here.

### D34 — S2 reflection identity: `replayed=True` counted as `committed` — DONE (merged `749f5ee`; cleanup-D34 `9d1067c`)

**Status 2026-12-19: D34 accepted and merged** (Round 69 PASS, merged `749f5ee`; cleanup-D34 Round 70 PASS, merged `9d1067c`). It was the first gate of the slide-truth roadmap; contract and merge record are archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). This entry is provenance only.

**Evidence (survey 2026-12-19 @ `80d2e85`).** `orchestrator/gatekeeper.py:261` builds
`turn_id = f"{session}:{tick}:{agent}"`, identical to S1 for the same agent/tick
(`cli/commands/run.py:87,99` share `session_id=f"run:{seed}"`; S2 reflects on `agents[0]`,
`tick_engine.py:203`). `graph/writer.py:122-128` returns `WriteOutcome(replayed=True)` and writes
nothing; `orchestrator/synthesizer.py:226-236` discards the `TurnResult` and counts the proposal as
committed; `V008` `_TurnAudit.turn_key` uniqueness turns the collision into the silent replay.
`tests/unit/test_synthesizer.py:26-37` cannot catch it because its gatekeeper stub always raises, so
the commit path is never exercised against a real `Writer`. Related: S1 and S2 gatekeepers share the
default lease owner `worker-0` (`gatekeeper.py:199`, `run.py:84,97`); `system2_*` counters are read
before the async S2 task runs and are inside `deterministic_digest()` (`tick_engine.py:203-208`,
`domain/decision.py:342-349`); S2 runs after `seal_tick` with the default `strict_graph_version=True`.

### D35 — Subjective memory: belief/perception write surface + witnesses — PROMOTED (active, see TASKS.md)

**Status 2026-12-19: promoted into `TASKS.md` as the active gate D35.** Owner decisions at promotion: **(A1)** only `KNOWS_ABOUT` maps to a belief write, the other four predicates are explicitly refused; **(B1)** `evidence_event_id` accepts graph keys validated against the snapshot; **(C1)** `assert_fact` is explicitly rejected (S1 writes beliefs and speech Events; objective `Fact`s stay world truth); **(D1)** `T2_speak` records co-located witnesses and the Event gate in `ego_vis_d{1,2,3}` is tightened to participants/perceivers in the same change. The contract in `TASKS.md` is authoritative; this entry is provenance only.

**Note (2026-12-19, at D30 promotion):** D30 ships the `transfer_item`/`settle_debt` templates and the
`INTERACT_WITH/GIVE` mapping, so re-scope D35 to the *remaining* surface when it is promoted.

**Re-scoped 2026-12-19 (survey @ `80d2e85`) to the slide claim Slajd 1.3 "subiektywna pamięć: fakty
kontra przekonania; agenci mogą się mylić, kłamać i przekazywać plotki".** Confirmed gaps:
`memory_proposals` is validated (`decision.py:232-250`) but never mapped by
`gatekeeper.to_validated_actions`; `KNOWS_ABOUT` is written only by the seed loader
(`seed.py:414-430`), `PERCEIVED` never; `assert_fact` has no emitter and `Writer._params`
(`writer.py:238-271`) binds none of `T3_assert_fact.cypher`'s required parameters, and `T3` creates
an Event with no `visibility` (C12) and no `CONFLICTS_WITH`/`Contradiction` (INV-15); there is no
witness scoping — `T2_speak.cypher` writes `visibility='PUBLIC'` with participants = speaker + the
single named target only, no `OCCURRED_AT` edge, no `PERCEIVED`/`KNOWS_ABOUT` for co-located listeners
and no `_speak_recipients`; `SemanticValidator` (`validators.py:104`) only string-scans the proposal
statement. **When promoted, the brief is:** (a) map `memory_proposals` to bounded belief writes
(`KNOWS_ABOUT`/`PERCEIVED` edges with `learned_tick`, `source`, `confidence`) validated against the
snapshot (unknown refs rejected, no objective-truth overwrite, `TRUTH_FACT` still refused for S1);
(b) witness-scoped speech: a `SPEAK_TO` commit records the witnesses deterministically (speaker, named
target, co-located agents) as participants/perceivers and the Event is only reachable by them and by
later retrieval rules — a non-witness must not retrieve it; (c) implement or explicitly reject
`assert_fact` (bind `T3` params, add the missing Event `visibility` and contradiction handling) with
the contract stated in TASKS.md: a claim is recorded as a speech/claim Event, objective `Fact` nodes
stay system/world truth; (d) tests: an agent can hold a belief that differs from objective truth; A
tells B something and B retrieves it, C (absent) cannot; a claim never rewrites an objective `Fact`;
revert tests. **Prerequisite:** D34 (S2 identity), D36 (fail-closed context + provenance rendering).
**Boundary:** belief/perception write surface, witness scoping, `T3`; **static-query parity (inline
Cypher → `graph/cypher/**`) moves to D37**, and `INTERACT_WITH` non-`TAKE`/`GIVE` verb handling moves
to D36.

**Evidence (survey 2026-12-19).** Declared-but-unimplemented: `gatekeeper.py:102` raises
`NotImplementedError` for `INTERACT_WITH` verbs other than `TAKE`; `writer.py:180-183` raises for
`promote_fact|retract_fact|create_task|transfer_item` (`domain/writes.py:27-31`); `T3_assert_fact`
exists but `Writer._params` (`writer.py:207-228`) never binds its required parameters →
`ParameterMissing`. `AgentDecision.memory_proposals` (`domain/decision.py:232-250`) is validated then
dropped by `gatekeeper.py:49-104` (INV-14 belief writes absent). `repository.py:84,143,211` and
`writer.py:80,98,113,131,173` embed inline Cypher, contradicting `queries.py:3-7` (and
`tests/unit/test_queries.py:22-29` only checks the registry).

**Sketch when promoted:** implement or explicitly reject each kind in the contract (no silent
`NotImplementedError` on a model decision — degrade to a validation error instead); bind the T3
parameters; wire `memory_proposals`; move inline Cypher into `graph/cypher/**` so the static-query
invariant is literally true. **Prerequisite:** D30 merged (it already adds `T10`/`T11` templates, so
re-read the branch before scoping to avoid duplicating them). **Boundary:** write/action surface,
gatekeeper mapping, Cypher registry + tests; no new verbs beyond what the contract already declares.

### D36 — Knowledge isolation and tick correctness — DONE (merged `6832a01`)

**Status 2026-12-19: D36 accepted and merged** (Round 73 PASS, merged `6832a01`; branch tip `9af936d`, audited `687fa06`); contract and merge record archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) when the next gate opens. Owner decisions at promotion:
**(A1)** `LOCATION` scope implemented in the Cypher visibility filter (a `visibility='LOCATION'` node is
admitted only when the agent has an open `LOCATED_IN` edge to that location); **(B-a)** the
anti-starvation floor stays and slide 3.1 is reworded (see § D42); **(C)** the tick-plumbing riders are
split out and parked below as **D36-b**. The contract in `TASKS.md` is authoritative; this entry is
provenance only, and its 2026-12-19 @ `80d2e85` evidence is superseded by `SRC_SURVEY.md` (2026-12-19
@ `a4780e8`).

**Evidence (survey 2026-12-19 @ `80d2e85`).** `context_builder.py:150-175` `_authorised` returns the
full unfiltered slice when the root agent node is missing (silent ACL bypass — should fail closed) and
filters **nodes** only while edges render from raw `ctx.edges` (`:134`); `PRAWDA`/`PRZEKONANIA` are
split only by `fact.truth` (`:96-102`), so a believed `SECRET`/`OWNER` fact is rendered as `PRAWDA`
with no `via=/learn=/conf=` provenance (`graph/serializer.py:81-87,192-199`, the only renderer that
emits provenance, is not on the product path); S1 retrieves with `allowed_visibility=("PUBLIC",)`
(`turn.py:352`) and never passes `group_keys` (`:381-383`), so `LOCATION`/`GROUP` nodes are invisible
to S1; `expected_graph_version` is never passed to `SemanticValidator.validate`
(`turn.py:737-739`, `validators.py:200,253`), so `E_CONTEXT_STALE` is unreachable; `INTERACT_WITH`
verbs `OPEN|READ|USE|DESTROY` are in the schema/prompt but raise `NotImplementedError` in
`gatekeeper.py:135` and `TurnRunner` catches only `TurnRejected` (`turn.py:857`), aborting the
tick/run; `tick_engine.py:79-99` ingests external adapter events with `actor_id=str(raw.get("agent_id")
or "")`, dropping `summary`/`location` and raising outside the `try` on an empty id;
`tick_engine.py:116-119` silently skips all turns in the batched branch when the runner lacks
`prepare`; `:176-190` hard-codes `stage_ms={}`, `conflicts={}`, `commit_tx_id=None`;
`simulation/adapter.py:146,234` `on_tick_end` never invoked; `T7_item_claim.cypher` does not set
`Item.owner_id`. `deadline_ms` unused (`tick_engine.py:72`) stays reserved per TD-005.

**Sketch when promoted:** (a) renderer/isolation correctness: `_authorised` fail-closed, edge filtering
with nodes, `PRAWDA` vs `PRZEKONANIA` by belief provenance with `via=/learn=/conf=`, S1 location/group
scope as the contract decides, tests that a non-visible node/edge never reaches the prompt; (b) tick
correctness: external-event ingest (guard empty `actor_id`, keep `summary`/`location`, wake the actor
and targets), batched-branch guard, fill `stage_ms`/`conflicts`/`commit_tx_id`, invoke `on_tick_end`,
wire `expected_graph_version`, set `T7` `Item.owner_id`; one test per fix that fails if reverted.
**Pulled forward:** the unsupported-`INTERACT_WITH`-verb guard (reject `OPEN|READ|USE|DESTROY` as a
validation rejection instead of `NotImplementedError`) was moved into **D41-T7** when the D41-R1
treatment arm aborted on it; D36 no longer carries it.
**Prerequisite:** D34 merged (sequential gates). **Boundary:** orchestrator/context/validator plumbing
+ `graph/cypher/write` (`T7`); no activation, prompt, world-fixture or metric change; no new belief
writes (D35); `deadline_ms` enforcement unscheduled.

### D36-a — Committed `SPEAK` should stimulate co-located listeners — parked (needs D35)

**Autonomy roadmap (2026-12-20): selected → gate D46 — not yet promoted.**

**Evidence (survey 2026-12-19 @ `a4780e8`).** `graph/cypher/write/T2_speak.cypher:1-12` writes the
dialogue `Event` with `visibility='PUBLIC'` and participants = speaker + the single named target
only; no co-located listener gets `PERCEIVED`/`PARTICIPATED_IN`. `recent_events.cypher:2-7` scopes by
`PARTICIPATED_IN`, so a bystander cannot see the utterance, while any agent whose ego slice reaches
the PUBLIC event can. Committed dialogue never re-enters the event queue
(`tick_engine.py:83-99`), so an agent's own speech cannot stimulate anyone. **Sketch when promoted:**
emit a witness/perception edge for co-located agents (or an event-queue ingest on commit) so a heard
utterance both reaches the listener's prompt and counts as a stimulus; one test that a bystander at
the same location wakes and sees the summary, and one that a distant bystander does not.
**Boundary:** `graph/cypher/write/T2_speak.cypher`, gatekeeper/executor dispatch, tick ingest; depends
on the D35 witness model (`PERCEIVED` emission). Not authorized.

### D36-b — Tick plumbing riders split out of the D36 brief — parked (owner decision C)

**Autonomy roadmap (2026-12-20): NOT selected (hygiene, not agency).**

**Evidence (survey 2026-12-19 @ `a4780e8`)**, carried from the earlier D36 brief: `tick_engine.py:176-190`
hard-codes `stage_ms={}`, `conflicts={}`, `commit_tx_id=None`; `simulation/adapter.py:146,234`
`on_tick_end` is never invoked; the batched branch (`tick_engine.py:116-119`) silently skips all turns
when the runner lacks `prepare`; `expected_graph_version` is never passed to
`SemanticValidator.validate` (`turn.py:953-955`, `validators.py:273-281`), so `E_CONTEXT_STALE` is
unreachable on the product path; `T7_item_claim.cypher` does not set `Item.owner_id`.
**Sketch when promoted:** fill the report's timing/conflict/commit fields from the real commit path,
invoke `on_tick_end`, fail closed (or explicitly support) a batcher without `prepare`, thread the
graph version into the semantic gate (or delete `E_CONTEXT_STALE`), set `T7` `owner_id`; one test per
fix that fails if reverted. **Boundary:** `orchestrator/tick_engine.py`, `turn.py`, `validators.py`,
`simulation/adapter.py`, `graph/cypher/write/T7_item_claim.cypher`. Not authorized.

### D35-a — Subjective edge kinds (`FEELS_ABOUT`/`OWNS`/`WITNESSED`/`AT_LOCATION`) — parked (refused in D35)

**Autonomy roadmap (2026-12-20): optional rider on gate D45 (`FEELS_ABOUT` only) — not yet promoted.**

**Evidence (survey 2026-12-19 @ `1c5cb86`).** `MemoryProposal.predicate` (`domain/actions.py:105`)
declares five predicates; only `KNOWS_ABOUT` has an edge type (`PERCEIVED` exists as a read predicate
only). **Owner decision A1 in D35** maps only `KNOWS_ABOUT` and refuses the other four with a typed
error code. **Sketch if ever promoted:** define each predicate's edge type, template and read/render
semantics, extend `_admission_map` provenance (`via=`), and add a refusal-to-write test per kind;
`FEELS_ABOUT` likely overlaps D38's `KNOWS.trust/affinity`, so re-scope against D38 first. Not
authorized.

### D37 — Product-CLI parity, batching, test-gap closure and query parity — PROMOTED (active, see TASKS.md)

**Status 2026-12-20: promoted into `TASKS.md` as the active gate D37** (last roadmap gate). Architect decisions Q1–Q6 under the owner's standing delegation: CLI `--batch-size`/`--scenario` parity and batching wired; loadable `gen-world` (alias dump + adapter honours the fixture); honest `bench` (computed consistency, fixture agents, harness in the dirty stamp, re-stamp); D25 generator label regenerated; CLI/unit test gaps; query parity for `repository` and `writer`. The contract is authoritative; this entry is provenance only.

**Evidence (survey 2026-12-19 @ `80d2e85`; refreshed 2026-12-20 @ `a1a55e2` in `SRC_SURVEY.md`).** `Makefile:29` passes `--batch-size 16 --scenario scale`,
neither accepted by `cli/commands/run.py:39-52`; `BatchCoordinator` (`orchestrator/batching.py`) is
never constructed from `socius run` (`run.py:104-115`); `cli/commands/common.py:29-39` only loads
`demo`, so `socius gen-world` output (`gen_world.py:29-33`, JSON written to a `*.yaml` default path)
is not loadable. `cli/commands/bench.py:153-237` builds no `MemorySynthesizer` (S2 key isolation in
`inference/factory.py` is exercised only by `socius run`/`ab_external.py`), `consistency_ok` is
hard-coded `True` (`:274`), the agent list is hard-coded (`:243`). Zero CLI tests (no `typer.testing`
anywhere); no test for `ImmutableMigrationError` (`graph/migrations.py:25-29`),
`domain/invariants.py:112` (`INVARIANTS`/`CHECK_BY_INVARIANT` have no consumer), or
`telemetry/tracing.py`. Also: `replay.py:79` `--into-session` raises; `view.py:103` `--tui` accepted
and ignored; `repository.py:78,145-147,220` and `writer.py` embed inline Cypher, contradicting
`queries.py:3-7` (static-query parity); the pre-existing D25 generator-string test failure
(`tests/unit/test_d25_measurement.py`, label `bench/measurement_v2.py` vs
`benchmarks/harness/measurement_v2.py`) is still excluded, not fixed.

**Sketch when promoted:** make the CLI accept what `Makefile` passes and enable batching from the
product path (`settings.batch_size`), make `gen-world` output loadable, add `typer.testing` smoke tests
for `main`/`db`/`replay`/`view`/`run`, close the named unit gaps, fix or explicitly pin the D25
label/artefact decision, make `bench` honest (`consistency_ok` computed, agents from the fixture, S2
via the factory or documented out of scope), and move inline Cypher into `graph/cypher/**`.
**Prerequisite:** D34–D39 merged (last gate of the roadmap). **Boundary:** `cli/**`, `graph/**` query
plumbing, `tests/**`; a bench change must re-stamp when it alters measured numbers (record the
decision either way).

---

### D38 — Relationship dynamics and System 2 long-term memory — PROMOTED (active, see TASKS.md)

**Status 2026-12-20: promoted into `TASKS.md` as the active gate D38.** Architect decisions under the owner's standing delegation (R1–R7 in the contract): payload transport for `RELATIONSHIP_DELTA`, context-aware per-kind dispatch with no silent collapse, target-in-snapshot + C03 guards, `agents[0]` reflecting agent + typed refusals for `TASK_CREATION`/`GLOBAL_EVENT`/`scope=WORLD`, S1 never writes `KNOWS`, outgoing-only `trust=`/`aff=` rendering, `T8`/`_params` hardening. The contract is authoritative; this entry is provenance only.

**Evidence (survey 2026-12-19 @ `80d2e85`; refreshed 2026-12-20 @ `243624d` in `SRC_SURVEY.md`).** `synthesizer.py:334-336` `validated_actions_for` returns
`reflect` for every allowed kind, discarding `RELATIONSHIP_DELTA`/`TASK_CREATION`/`GLOBAL_EVENT`
payload, `agent_id` and `scope`; `benchmarks/results/external/ab-armB-s2-final/summary.json` records
two `RELATIONSHIP_DELTA` proposals as committed at ticks 30/40 with no `KNOWS` write implied;
`T8_change_relation.cypher` exists but is reachable only from `conflict_suite.py:182`; the S2 snapshot
is always `agents[0]`'s ego slice (`synthesizer.py:174-179`), so a `GLOBAL_EVENT`/other-agent proposal
has no input; `TASK_CREATION` has no writer template (`writer.py:31-42`); `context_builder._edge_line`
(`:372`) renders no edge properties, so seeded `trust`/`affinity` never reach the S1 prompt.

**Sketch when promoted:** (a) S2 kind dispatch — `RELATIONSHIP_DELTA` → `change_relation{target_key,
trust_delta, affinity_delta}` (clamped by `T8`), `TASK_CREATION` → a bounded create-task write or an
explicit refusal code, `GLOBAL_EVENT` → an event write or an explicit refusal; **no kind may silently
collapse to a reflection**; (b) choose the S2 context deliberately (proposal `scope`/`agent_id`)
instead of always `agents[0]`; (c) decide and state the S1-side path: whether an agent can shift its
own trust/affinity only through validated interaction (and which verb/write), or only S2 changes
relations; (d) render `trust`/`affinity` in the S1 context so the seeded relations inform decisions;
(e) tests: an S2 `RELATIONSHIP_DELTA` changes `KNOWS.trust/affinity` in the committed graph
(deterministic, clamped), an unsupported kind is refused not collapsed, context rendering pinned;
revert tests; mock re-stamp. **Prerequisite:** D34 (S2 identity), D36 (renderer correctness).
**Boundary:** S2 kind dispatch + `T8` reachability + prompt rendering; no new entity kinds beyond the
domain contract; no provider-arm claim.

### D39 — Character: traits in context + needs/mood/energy dynamics — PROMOTED (active, see TASKS.md)

**Status 2026-12-20: promoted into `TASKS.md` as the active gate D39.** Architect decisions C1–C7 under the owner's standing delegation (traits in the AGENT line; the precise deterministic per-tick mood/energy model; `T14_character_tick.cypher` with version guard; engine-initiated per-tick update for all agents through the gatekeeper; activation arithmetic unchanged; `goal_summary` unwired; repo-backed determinism). The contract is authoritative; this entry is provenance only.

**Evidence (survey 2026-12-19 @ `80d2e85`; refreshed 2026-12-20 @ `da57f04` in `SRC_SURVEY.md`).** `mood/energy/gold/traits` are seeded (`seed.py:61-64,180`;
`world/demo_v1.json:4-6`) and `trust/affinity` on `KNOWS` (`seed.py:305,313-314`), but **no write
template mutates any of them** (`rg` over `graph/cypher/write/*.cypher`); `traits` is rendered nowhere
(`context_builder._agent_line` `:258-266` emits mood/energy/gold only; `serializer.py:148` too);
`activation_signals.cypher:13` `a.mood_delta` is permanently 0, so the `mood_delta` weight in
`activation.py:40,187-189` can never fire.

**Sketch when promoted:** (a) render `traits` (and any goal summary already in the contract) in the
AGENT section, pinned by a context test; (b) decide and implement a deterministic, bounded
needs/mood/energy model (e.g. per-tick energy decay, mood drift from validated events/settlement,
critical-need penalty) with clamps and no randomness beyond the session seed, written through a
static template so `mood_delta` becomes real and the activation weight is live; state the model
precisely in `TASKS.md` at promotion and record it in the thesis claims matrix if it changes prompt
content; (c) tests: deterministic change after N turns, traits present in the prompt, activation mood
weight fires when mood moved, revert tests; (d) mock re-stamp. **Prerequisite:** D38 (relationship
writes share the pattern). **Boundary:** character state + context rendering + one write template;
no new agent action type unless the contract adopts it; no change to the decision schema unless
strictly required.

### D40 — Proper event sourcing (parked alternative to a slide wording fix; NOT in the top-priority order)

**Autonomy roadmap (2026-12-20): NOT selected.**

**Why parked.** The slide's "Event Sourcing" wording overstates the tree: state is a mutable versioned
graph (`nodes/edges` with versions and `valid_from/to_tick`), the `Event` nodes are a log of what
happened, and replay verifies recorded decisions + digests (`socius replay --verify-checksums`). State
is never rebuilt by folding events. **Recommended resolution is a slide wording fix** ("dziennik
zdarzeń + deterministyczny replay"), which needs no code. Promoting D40 (rebuild-from-events,
event-sourced projections) is a major architectural change and must not happen without an explicit
owner decision preferring code over wording.

### D41 — Decision-contract robustness: fix the measured degradation classes — DONE (merged `e3b646e`; cleanup-D41 `06bdf2e`)

**Status 2026-12-19: D41 accepted and merged** (Round 71 PASS, merged `e3b646e`; cleanup-D41 Round 72 PASS, merged `06bdf2e`, docs-only, benchmark-neutral, TD-032/TD-033 candidates). It ran before the slide-truth roadmap (owner decision); the roadmap now continues in order D36 → D35 → D38 → D39 → D37. Contract and merge record are archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); this entry is provenance only.

### D41-a — decision-contract follow-ups found by the 2026-12-19 survey — parked (not authorized)

**Autonomy roadmap (2026-12-20): NOT selected (hygiene, not agency).**

**Evidence (survey 2026-12-19 @ `a4780e8`).** Three small leftovers in `orchestrator/turn.py`:
(1) `turn.py:653` coerces a missing `INTERACT_WITH` verb to `"USE"`, which after D41-T7 is *always*
rejected as `E_VERB_UNSUPPORTED` — a coerced payload with no verb is a guaranteed failure rather than
a repairable `E_SCHEMA_MISSING_FIELD`; (2) the small-model contract hint `turn.py:714-715` still
advertises `TAKE|GIVE|OPEN|READ|USE|DESTROY`, i.e. the prompt invites four verbs the validator now
rejects (`domain/actions.py:52-55` and the hint were left unchanged by D41 on purpose); (3)
`"utterance"` is handled twice (`_DIALOGUE_ALIAS_KEYS` at `:85` and the legacy `payload.get(
"utterance")` at `:641`). **Sketch when promoted:** either align the hint and schema literal with
`SUPPORTED_INTERACT_VERBS` or make the missing-verb default a repairable missing-field error; collapse
the duplicate alias path; one test per change. **Boundary:** `turn.py` (+ `domain/actions.py` literal
if the owner wants the schema narrowed); no provider arm, no benchmark re-stamp beyond the mock
summaries if prompt text changes.

### D42 — "Only stimulated agents wake" vs the anti-starvation floor — DECIDED (B-a: keep the floor, reword the slide)

**Evidence (survey 2026-12-19 @ `a4780e8`).** `orchestrator/activation.py:208-213` forces a wake-up
after `max_silence_ticks + _stagger(agent)` (10–19 ticks) regardless of stimuli, and
`activation.py:81-83` counts an event's *actor* as stimulated by its own event. So slide claim 3.1
("only stimulated agents wake") is false as written even after D36 fixes the fail-open all-ACTIVE
path. **Options:** (a) keep the liveness floor and reword the slide to "stimulated agents wake first;
a silence ceiling guarantees liveness" — no code; (b) drop the floor and let silence keep an agent
asleep — changes the tick engine's liveness guarantee and every activation test. Recommended: (a).
**Owner decision 2026-12-19: (B-a)** — keep the anti-starvation floor (it is the engine's liveness
guarantee) and reword slide 3.1 to "stimulated agents wake first; a silence ceiling guarantees
liveness". No code change; the wording edit is on the owner's slide surface, not a gate.

**Evidence (probe trace, 2026-12-19, `/tmp/d23-probe/demo-42/trace.jsonl`, 80 ticks, real
`deepseek-flash`, `json_object`, 34 turns, 16 degraded = 47 %).** Degraded-turn fallbacks:
`E_SCHEMA_MISSING_FIELD` 5, `E_UNKNOWN_ACTION` 5, `E_SCHEMA_ENUM` (`tone`) 4, `E_EMPTY_RESPONSE` 2.
Rejection details across those turns: `Field required [action.SPEAK_TO.dialogue]` ×10,
`[action.SPEAK_TO.target_agent_id]` ×6, `[action.INTERACT_WITH.target_object_id]` ×3;
`E_UNKNOWN_ACTION` = `unknown action type None [/action/type]` ×10; enum = tone outside
`neutral|warm|cold|hostile|pleading` ×6. Dropped-key histogram over the 16 degraded turns:
`target` 10, `type` 9, `agent` 6, `tick` 6, `content` 6, `action.target` 5, `due_tick` 3, `message` 3,
`verb` 2, `action.text` 2, `action.SPEAK_TO` 2, `action.utterance` 1, `action.target_id` 1, `text` 1 —
the model writes alias keys and single-key nested action wrappers, **not a different intent**.
The older arms (`traces/d20`, `traces/d21`, `traces/demo-42`) show the same `E_UNKNOWN_ACTION` and
`E_SCHEMA_MISSING_FIELD` classes; the 2026-10-25 D21 pair was clean (0/1 degraded of 22/21 turns).

**Why this is a bounded normaliser fix, not a prompt rewrite.** `_coerce_action_shape`
(`turn.py:456-503`) already renames wrapper-level keys; `normalise_action_envelope`
(`turn.py:150-230`) drops unknown keys and hoists `rationale`/`dialogue` both ways. The residual
classes are inside the typed action and in `tone`. `tone` is not stored in the graph — it only rides
in the executor's `WorldCommand.payload` (`executor.py:92`) — so an unknown tone is a gratuitous
degradation source.

**Sketch when promoted (exact contract in `TASKS.md` at promotion):**
- **T1 alias renaming inside a typed action** (value-preserving, telemetry `aliased_key_histogram`):
  `target`/`target_id` → the type's target field (`target_agent_id` / `target_object_id` /
  `target_location_id` / `task_id`); `message`/`text`/`utterance`/`content` inside a `SPEAK_TO`
  action → `dialogue`. Never overwrite a present canonical key; an ambiguous payload is left for the
  validator.
- **T2 unambiguous action-type inference when `type` is absent** (extends `_coerce_action_shape`):
  derive the type only when **exactly one** action shape matches the present fields — `verb` (+object)
  ⇒ `INTERACT_WITH`; `dialogue`/aliases + target ⇒ `SPEAK_TO`; `task_id` + `outcome` ⇒
  `COMPLETE_TASK`; `task_id` ⇒ `BEGIN_TASK`; `target_location_id` ⇒ `MOVE_TO`; empty/`duration_ticks`
  ⇒ `WAIT`. Two or more matches → do not guess (`E_UNKNOWN_ACTION` stays). Telemetry
  `inferred_type_histogram`.
- **T3 single-key action wrapper unwrap**: `action: {"SPEAK_TO": {…}}` (or a sibling `action.SPEAK_TO`
  blob) → lift the inner dict when exactly one key names a known action type; record it.
- **T4 `tone` tolerance (explicit contract decision)**: accept an unknown tone by coercing to
  `"neutral"` and counting `tone_unknown` (recommended — `tone` has no graph effect), or widen to a
  bounded free string; keep the five canonical values in `_structured_hint`. The decision is stated
  in the gate contract, not left to the implementer.
- **T5 empty-response handling**: 2 turns (6 % of turns) exhausted D20-T2's single 2×-budget retry.
  Default: out of scope unless the fresh arm shows it matters; no unbounded retries.
- **T6 measurement (first provider run since D23)**: a fresh recorded pair on a clean tree
  (baseline = current `main`, treatment = gate commit, 80 ticks, seed 42, `deepseek-flash`,
  `dirty=false`, resolved model id recorded, D25 instruments) showing degraded-turn count/rate and
  the repair-class split down; recorded as a stamped evidence artefact. Mock re-stamp only if the
  mock benchmark is affected (it emits no degrade).
- **Boundary:** `orchestrator/turn.py` normalisers + `SpeakTo.tone` handling + new unit tests (plus
  one integration turn test), recorded arm artefact, `AUDIT_ANSWERS.md`. No prompt rewrite beyond the
  unchanged hint; no action type added/removed; no domain relaxation beyond the stated `tone`
  decision; no provider or world change.
**Prerequisite:** none; independent of the slide-truth roadmap; promote only when no other gate is open.

---

## Promotion checklist

When an item is promoted:

1. Add a gate to `docs/engineering/TASKS.md` with scope boundaries and acceptance tests.
2. State whether it changes the thesis claims; if yes, name the chapters.
3. Add tests that fail if the behaviour is removed.
4. Record evidence in `docs/engineering/AUDIT_ANSWERS.md` with `file:line` + test + command/output.
5. Regenerate affected benchmark artefacts; `make audit` 0 fail.
6. Remove the item from this file or mark it **promoted — see `<gate>`**.
7. In the slide-truth roadmap, promote strictly in the recorded order unless the owner re-orders it;
   keep exactly one active gate.

# Parked ideas — do not implement yet

**Status: PARKED. Not authorized for implementation.**

The active work contract is [`docs/engineering/TASKS.md`](TASKS.md), currently **X2** (S2 wiring, repair
fixes, 80-tick A/B). Nothing in this file is part of X2. Do not write code, migrations, prompts,
tests, thesis text or benchmark rows for these ideas until the auditor promotes an item into
`docs/engineering/TASKS.md` with explicit acceptance tests.

This is an idea register, not a work contract. An item being here means “we discussed it and chose
not to do it now” — not “rejected forever” and not “approved”.

Promotion rule: one item at a time, after X2 is accepted; add it to `docs/engineering/TASKS.md`, state the
gate, acceptance evidence, tests, scope boundaries and whether it changes the thesis claims.

---

## D1 — Day clock and daily plans (deterministic first)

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

## D2 — Narrator-generated daily plans

**Idea:** let the System 2 narrator propose a `DayPlanProposal` (slots with kind/title/location/
target/window) instead of using fixed templates. The engine validates feasibility and commits via
the gatekeeper; one repair attempt, then a deterministic fallback.

**Why parked:** S2 is not wired yet (X2-T1); the current `System2Proposal` path commits only a
`reflect` event, and `TASK_CREATION` is not implemented. LLM plans also weaken bit-reproducibility.

**Prerequisites:** D1; X2-T1; a decision on plan persistence/replay.

**Sketch when promoted:** closed-world validation (IDs exist, slots inside the day, no overlaps,
supported action kinds, at least one free slot), idempotent plan keys, accepted plan stored as world
history, replay reads the stored plan rather than calling the narrator again.

**Out of scope even then:** arbitrary `TRUTH_FACT` writes, free-form task effects, payment tasks
before an economy exists.

---

## D3 — World agency: typed effects and consequences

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

**Idea:** balances, payments, debt settlement and `TRANSFER`, so the Kael–Barris debt can actually
close.

**Why parked:** the current thesis deliberately excludes economics (P1-6 option B); a ledger is a
new tamper-safety/replay domain, not a task-list feature.

**Prerequisites:** D3; an explicit thesis decision to add economics.

---

## D5 — Movement realism: adjacency, travel time, pathfinding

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

**Idea:** choose between: (A) current `:Event {kind:"dialogue"}` only, (B) a `Conversation` node with
`REPLY_TO`, (C) a full `:Message` model, or (D) trace-only storage. Current events are slice-injected;
threads, failed outputs, rationale and private visibility are not stored as first-class conversation.

**Why parked:** P0-2 event injection just stabilized; changing the conversation model now would
invalidate the event-memory evidence and the A/B.

**Prerequisites:** X2 accepted; a concrete interactive/frontend requirement.

---

## D8 — Human interaction mode (talk to / possess an NPC)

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

## D11 — Stochastic policy and the determinism claim

**Idea:** accept nondeterministic LLM decisions and emergent worlds; keep deterministic
tick/commit/validation and replay from a recorded decision log. Replace “same seed → same run” with
“same event log → same run”.

**Why parked:** it is a thesis-level change, not a code tweak. It affects A/B methodology
(repetitions vs single runs), regression tests (invariants instead of exact snapshots) and the
claims in ch. 1/3/5.

**Prerequisites:** a decision from the project owner; X2 accepted; a replay/log design.

---

## D12 — Expanded narrator powers (`GLOBAL_EVENT`, task creation)

**Idea:** let S2 propose world events, task creation and relationship deltas, not only reflections.
Current `validated_actions_for()` writes only `reflect`.

**Why parked:** needs validation and authority rules; overlaps D2/D3. Do not turn the narrator into
an unrestricted truth writer.

**Prerequisites:** D2/D3; a policy for which proposal kinds may write which graph elements.

---

## D13 — 80-tick plan evaluation (A/B/C/D)

**Idea:** compare no plans vs deterministic plans vs narrator plans vs narrator plans + world
effects, using 80-tick runs and metrics for task completion, action diversity, consequence chains and
social-thread survival.

**Why parked:** depends on D1–D3 and a decision on stochastic evaluation (D11). It is not part of the
X2 A/B.

---

## D14 — Ambient narrator beats (world colour, not agent control)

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

## Promotion checklist

When an item is promoted:

1. Add a gate to `docs/engineering/TASKS.md` with scope boundaries and acceptance tests.
2. State whether it changes the thesis claims; if yes, name the chapters.
3. Add tests that fail if the behaviour is removed.
4. Record evidence in `docs/engineering/AUDIT_ANSWERS.md` with `file:line` + test + command/output.
5. Regenerate affected benchmark artefacts; `make audit` 0 fail.
6. Remove the item from this file or mark it **promoted — see `<gate>`**.

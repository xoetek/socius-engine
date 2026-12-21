### 1. Component architecture
Scope: the deterministic, **non-LLM** core (`orchestrator`, `api`, `domain` contracts) — the gatekeeper is the thesis' central argument, and the LLM only ever *proposes JSON*. Delivery is **headless**: an importable core library plus the `socius` CLI; environment specifics (simulation script, game engine, terminal) and any optional thin viewer live behind `BaseEnvironmentAdapter` at the edge and are explicitly not the core. The loop is **zero-player**: ticks advance without human input. The orchestrator is the **only** writer to the SSoT (`WF_01`); HTTP/WS is a thin transport with no business logic; every artifact crossing a boundary is a versioned Pydantic v2 model.

#### 1.1 Responsibilities

| Module | Components | Does | Req. |
|---|---|---|---|
| `domain` | contracts, ports | Frozen models, action union, error taxonomy, `GraphPort`/`InferencePort`/`Clock`/`EnvironmentPort`. Zero I/O. | `WF_03` |
| `graph` | `GraphRepository`, `GraphRAGRetriever` | Typed parameterized Cypher mutations and ego-subgraph reads (depth 2, deterministic order, token-budgeted). **No** generic `execute()`. | `WF_01`,`WF_02`,`WN_04` |
| `orchestrator` | `TickEngine`, `EventQueue`, `WorldState` | Tick state machine, deadlines, RNG; bounded ingest queue with dedup; per-tick read model. | `WF_05`,`WN_01` |
| `orchestrator` | `ActivationScheduler`, `BatchCoordinator` | Cognitive state per agent (`ACTIVE`/`ROUTINE`/`ASLEEP`), `next_think_tick`, per-tick LLM budget, anti-starvation; deterministic batch assembly, `request_id` result mapping, partial-failure handling. | `WF_05`,`WN_01`,`WN_05` |
| `orchestrator` | `ContextBuilder`, `GrammarValidator`, `SemanticValidator` | Prompt assembly under budget; parse/schema gate; existence + physics + task + policy gates. | `WF_01`,`WF_03`,`WN_04` |
| `orchestrator` | `TransactionGatekeeper`, `ActionExecutor` | Single tx per turn, version check, audit + outbox, rollback; decision → `DispatchCommand`. | `WF_01`,`WF_05` |
| `orchestrator` | `MemorySynthesizer`, `TaskGenerator`, `ConsistencyChecker` | System 2 reflection every N ticks, task proposals, invariant sweep — writes only via the gatekeeper. | design extension (no WF id; supports `WF_01`,`WN_03`) |
| `inference` / `simulation` / `adapters` | `InferenceClient`, `BaseEnvironmentAdapter`, `Neo4jAdapter`, `LlamaCppAdapter` | llama.cpp OpenAI-compatible HTTP, TTFT histogram, timeouts, grammar handle; environment port; concrete I/O (DSN, retries). | `WF_05`,`WN_01`,`WN_03` (`WF_07` deferred) |
| `graph` bootstrap | world-init / migrations | profile initialization as `:Agent`/`:Location`/`:Fact` nodes and edges; idempotent seed | `WF_06` |
| `api` / `telemetry` / `config` | routers, WS hub, `Tracer`, `Metrics`, `AuditSink`, settings | `/v1/*`, bearer auth, idempotency, RFC 7807, OpenAPI; structlog events, Prometheus registry, tick-trace JSONL, YAML scenario + profiles. | `WF_05`,`WN_01` |

#### 1.2 Allowed dependency directions (CI-enforced via `import-linter`)
```
domain            -> (nothing)
config, telemetry -> domain
graph, inference  -> domain, config, telemetry
orchestrator      -> domain, graph, inference, telemetry, config
simulation        -> domain                       # implements EnvironmentPort
adapters          -> domain, config, telemetry    # implements GraphPort / InferencePort
api               -> orchestrator, domain, telemetry, config
cli               -> api, simulation, adapters, config   # composition root: binds adapters to ports
```

Forbidden: `graph`/`inference` → `orchestrator`; `orchestrator` → `adapters`; `api` → `graph`; anything → `api`; `domain` → anything.

#### 1.3 Async model, queues, backpressure
One `asyncio` loop per process (uvloop in `prod`); inference concurrency is capped by `inference.max_concurrency` (`1` for a llama.cpp single slot) and by `inference.max_batch`. `parallel_turns=false` by default, so turns commit sequentially; agents are visited in seeded order either way, making visit and commit *order* deterministic — the decision content itself is sampled and is not deterministic. `parallel_turns=true` only overlaps *batch submission* — commit order is fixed by `rand_key(session_seed, agent_id)` (§4.1).

| Task | Count | Input | Backpressure |
|---|---|---|---|
| `event_ingest_worker` | 1 | `asyncio.Queue(maxsize=queue_capacity)` | Full ⇒ `503` + `Retry-After` before any graph read |
| `tick_worker` | 1 global | `tick_gate` + per-session slot (size 1) | Concurrent request joins the in-flight tick (same idempotency key), else `409 TICK_IN_PROGRESS` |
| `dispatch_worker` / `system2_worker` | 2 / 1 | outbox rows → adapter; `tick_id % every_n_ticks == 0` | Bounded in-flight, dead-letter at `max_attempts`; S2 skips (`skipped_busy`) if the prior reflection still runs |
| `batch_worker` | 1 per tick | `ActivationPlan` → `CompletionRequest[]` | one in-flight batch per inference slot; deadline + partial failure degrade per agent (§3.3), never the whole tick |

#### 1.4 Lifecycle
**Configure** (profile + YAML scenario, resolve `${ENV}`, fail on unknown keys) → **telemetry** (structlog JSON, correlation contextvars, Prometheus registry) → **graph connect** (driver verify + idempotent `schema_bootstrap()`: uniqueness on `Agent.agent_id`, `Location.location_id`, `Task.task_id`, `Fact.fact_id`, `Event.event_id`, `TurnAudit.turn_audit_id`, `Session.session_id`) → **warm-up** (`/health`, hash-check `agent_decision.gbnf`, one dry-run generation, log `warmup_ttft_ms`; readiness `false` until it passes) → **recovery** (`Session.last_committed_tick`, replay `DispatchRecord{PENDING}`, rebuild `WorldState`) → **serve** → **shutdown** on SIGTERM (readiness 503, finish the current tick within `shutdown_grace_s=20`, drain outbox best-effort, close driver, flush traces; an abandoned `COMMIT` is rolled back by the driver and recovered).

#### 1.5 Concurrency invariants (each with a test)

| # | Invariant | Mechanism |
|---|---|---|
| C1 | One in-flight turn per agent | per-agent `asyncio.Lock` + graph lease (`Agent.lease_owner`/`lease_expires_tick`, §4.2) asserted inside commit |
| C2 | Ticks serialized globally | single `tick_worker`; `Session.active_tick` uniqueness blocks a second process |
| C3 | System 2 never interleaves a commit window | S2 commits after the owning tick, own transaction, `actor=SYSTEM_2`, append-only; skips while `tick_gate` is in COMMIT |
| C4 | One snapshot per decision | subgraph read + commit carry `graph_version`; mismatch ⇒ `E_CONTEXT_STALE` |
| C5 | Dispatch never precedes commit; no partially applied tick | outbox row written **inside** the commit tx; one transaction per turn, tick commits only if every turn committed |
| C6 | Only ACTIVE turns call the LLM; `action_budget` is never exceeded | `ActivationScheduler` plan is the sole source of `ACTIVE`; gatekeeper rejects `actions_used >= action_budget` with `E_ACTION_BUDGET_EXCEEDED` |
| C7 | Every conflict resolves by an explicit policy, never by race order | conflict policy table + optimistic `expected_version` guards (§4.5); `conflicts_total{type}` asserted in tests |
| C8 | Batch results map back by `request_id`, never by position | `BatchCoordinator` dict keyed on `request_id`; duplicate/missing id ⇒ `E_BATCH_MALFORMED` (fail closed) |

### 2. Tick engine
#### 2.1 State machine
```mermaid
stateDiagram-v2
  [*] --> IDLE
  IDLE --> OBSERVE
  OBSERVE --> ACTIVATE
  ACTIVATE --> RETRIEVE
  RETRIEVE --> BATCH
  BATCH --> INFER
  INFER --> VALIDATE
  VALIDATE --> INFER: retry (<=2, structured feedback)
  VALIDATE --> COMMIT: all valid | fallback WAIT (degraded=true)
  COMMIT --> DISPATCH: tx committed, outbox written
  COMMIT --> FAILED: abort / DB unavailable
  DISPATCH --> IDLE
  FAILED --> IDLE: recorded; paused if repeated
```

Swimlanes vs thesis Fig. 2.2: *Silnik Symulacyjny* → `POST /v1/events`, `DispatchCommand` consumption; *Moduł Orkiestracji* → OBSERVE/RETRIEVE/VALIDATE/COMMIT; *Baza Grafowa* → READ subgraph + single WRITE tx; *Moduł LLM* → INFER (grammar-constrained decoding; a LoRA adapter is an optional accelerator in future work, never an MVP dependency).

`ACTIVATE` is the deterministic cognitive scheduler (§3.2): before any prompt exists it classifies every agent `ACTIVE`/`ROUTINE`/`ASLEEP` and fixes the tick's LLM budget. `BATCH` is the round-1 inference stage (§3.3): one request per `ACTIVE` agent, sorted by `agent_id`, chunked by `batch_size`; results are validated per agent in `VALIDATE`, and only failed items enter the per-agent `INFER` repair loop. The retry loop is `VALIDATE → INFER`. The fork node (WRITE ‖ return actions) is realized as a **transactional outbox**: both branches are consequences of one commit, so neither can observe the other's absence.

#### 2.2 Loop (pseudocode)
```python
async def run_tick(session_id: str, tick_id: int, deadline_ms: int) -> TickReport:
    async with tick_gate:                                                      # C2
        t0, rep = clock.monotonic(), TickReport.open(session_id, tick_id, rng_seed=derive_seed(seed, tick_id))
        try:
            events = await event_queue.freeze(tick_id, timeout=BUDGET["observe"])
            ws = await world_state.hydrate(session_id, tick_id)
            plan = scheduler.activate(ws, events, tick_id, cfg.activation)      # ACTIVATE: no LLM
            rep.activation, rep.deferred_turns = plan.stats, plan.deferred_count
            outs = await batcher.run(plan.active, tick_id, ws, events,          # BATCH: round 1
                                     deadline_ms=min(deadline_ms - ms_since(t0), BUDGET["batch"]))
            for agent_id in sorted(plan.turn_order, key=lambda a: rand_key(rep.rng_seed, a.id)):
                left = deadline_ms - ms_since(t0) - RESERVE["commit"]
                async with agent_locks[agent_id]:                              # C1
                    ctx = await context_builder.build(ws, agent_id, events, plan.state(agent_id), cfg.context.token_budget)
                    if plan.state(agent_id) != "ACTIVE":                        # ROUTINE / ASLEEP
                        decision = routine.step(ws, agent_id, events)
                    else:
                        for attempt in range(1, cfg.retry.max_retries + 2):     # 1..3
                            out = outs.get(agent_id) if attempt == 1 else await inference.generate(
                                ctx, deadline_ms=min(left, BUDGET["infer"]))
                            vr = grammar.validate(out.text) or semantic.validate_one(out, ctx) or policy.validate_one(out, ctx)
                            if vr.ok: break
                            metrics.validation_failures.labels(vr.code).inc()
                            ctx = ctx.with_repair_feedback(vr.to_feedback()); rep.record_attempt(agent_id, attempt, vr)
                        else:
                            decision = WAIT_FALLBACK; rep.degraded = True
                    await gatekeeper.commit_turn(ctx, decision, plan, rep)
                    rep.commands += (action_executor.to_command(ctx, decision),)
            await gatekeeper.seal_tick(rep)
        except TickAborted as exc:
            return await rep.fail(exc)
        finally:
            rep.close(t0); trace_sink.write(rep)
    dispatch_worker.wake(rep.session_id)                                        # DISPATCH
    return rep
```

A failed or timed-out batch item yields a synthetic `Completion` carrying `batch_error` instead of text: it consumes attempt 1 (the parse/semantic gate rejects it) and the per-agent `INFER` path takes over, so a partial batch never aborts the tick.

#### 2.3 Deterministic RNG
Seeding is **content-addressed, not sequential**, so replay from any tick is bit-identical: `derive_seed(s, t, a) = blake2b(s ‖ t ‖ a, size=8)` (`h.update(struct.pack(">Q", …))` per component, `a or "*"`). `rand_key(seed, agent_id) = blake2b(seed ‖ agent_id)` drives iteration order, fallback jitter and scenario tie-breaks only — never `temperature` (fixed per profile). `session_seed` lives on `:Session`; `TickReport.rng_seed` is logged so any tick reproduces offline.

#### 2.4 Event queue semantics
- **Ordering key**: `(tick_id, priority DESC, ingest_seq ASC)`, `priority ∈ {CRITICAL=0, NORMAL=1, AMBIENT=2}`; events arriving after `freeze()` roll to `tick_id+1` (a frozen tick is immutable) and increment `late_events_total`.
- **Dedup + idempotency**: `event_id` (UUIDv7) in a TTL set (`dedup_ttl_s=600`) plus a graph uniqueness constraint for cross-restart dedup; duplicates ⇒ `200 {duplicate: true}`, never re-applied. `turn_key = "{session_id}:{tick_id}:{agent_id}:{attempt}"`, `dispatch_key = sha256(command_id ‖ payload_hash)`; both checked *inside* the commit transaction, so a retried request after a crash cannot double-write. `event_queue_depth` is exported; readiness degrades above `queue_high_watermark=0.8`.

#### 2.5 Tick clock and timeout policy

| Stage | Default budget | On exceed |
|---|---|---|
| observe (freeze) / retrieve + context | 50 / 250 ms | proceed with the frozen set (`stage_timeout_total`); `E_CONTEXT_TIMEOUT` ⇒ tick FAILED (no context-less inference) |
| activate / batch (per tick) | 20 / 8000 ms | activation falls back to the event-only `ACTIVE` set (`activation_timeout_total`); batch deadline ⇒ unfinished items retried singly, then `E_BATCH_TIMEOUT` and degrade (§3.4) |
| infer (per attempt) | 4000 ms, hard `ttft_deadline_ms=1500` | attempt fails `E_INFERENCE_TIMEOUT`, consumes a retry |
| validate (all gates) | 40 ms | `E_VALIDATOR_TIMEOUT` ⇒ attempt fails |
| commit (tx) / dispatch enqueue | 500 / 30 ms | `E_COMMIT_TIMEOUT` ⇒ tick FAILED, recovery retries; outbox is already durable |

Logical time is `tick_id`; wall clock is used **only** for latency metrics, never for graph state (`occurred_at` is stamped by the adapter and stored as data). Total deadline `tick_budget_ms` (5 000 `dev` / 30 000 `village`): exceeding it aborts before COMMIT (never a partial tick) and seals committed turns only (`WAIT` for the rest). `WN_01`: `ttft_ms` p95 > 1500 emits `ttft_slo_breach` and alerts but does not abort — only `ttft_deadline_ms` does.

#### 2.6 Crash recovery

| Failure point | Durable state | Recovery |
|---|---|---|
| before / during COMMIT | nothing (tx atomic ⇒ rolled back) | tick replayed from `last_committed_tick + 1`; absent `TurnAudit` proves no partial write |
| during a batch (requests in flight, no turn committed) | nothing durable — batch results are in-memory only | a batch is a pure function of `(tick_id, sorted agent ids, prompt_hash)`; replay recomputes it, and duplicate inference is harmless because only `commit_turn` writes |
| after COMMIT, before DISPATCH | outbox row `PENDING` | dispatcher replays; adapter dedups on `dispatch_key` |
| System 2 / restart mid-tick | tx atomic, `:Reflection` unique on `(session,tick,scope)`; queue lost | re-run reflection idempotently (`reflection_id` is content-derived); events re-POSTed with `Idempotency-Key`, ticks return `409 RECOVERY_REQUIRED` until recovery finishes |

Resume: `READ Session.last_committed_tick` → `WorldState.hydrate` → drain outbox → `IDLE`; `ConsistencyChecker` asserts no stale `DispatchRecord(PENDING)`, no `Task{status:DONE}` without `COMPLETED_BY`, no edge to a deleted node.

### 3. Scale model and cognitive activation
Target: ~1000-agent village (zero-player, `WF_05`) on one local/edge host (`WN_05`), 100 passes. Naive: `1000 × 2 actions × 100 passes × 1.5 s = 300 000 s ≈ 83 h`. Deterministic code and graph reads are µs-to-ms, so the LLM call dominates by five orders of magnitude; the only levers are *how many agents think* and *how many calls one thought costs*.

#### 3.1 Cost model

| Strategy | LLM calls / 100 passes | Wall clock (1.5 s serial, 1.9 s per batch of 8) |
|---|---|---|
| Naive serial, no batching | 200 000 | 83.3 h |
| All agents `ACTIVE` + batching `b=8` | 200 000 | 47 500 s ≈ 13.2 h |
| Selectivity 4 % (40 agents/tick) | 8 000 | 1 900 s ≈ 32 min |
| Target village profile (3 %, `b=8`) | 6 000 | ≈ 24 min LLM + ≈ 10 min routine/graph |

A `ROUTINE` turn costs ≈ 50 µs (state machine over a cached subgraph); ego reads (p95 25 ms, `AC-DL-02`) run only for cognitively `ACTIVE` agents and are invalidated by relevant `graph_version` deltas, so 1000 agents do not imply 1000 read-modify-write cycles per tick.

#### 3.2 Cognitive states, activation policy, anti-starvation

| State | Set when | Per pass | Graph reads | Cost |
|---|---|---|---|---|
| `ACTIVE` | event targets the agent (dialogue, witnessed fact, conflict), task due/urgent, `next_think_tick <= tick`, mood/trust threshold crossed, explicit API request | LLM decision (batched) | fresh ego subgraph | ~1.5 s / call |
| `ROUTINE` | open task with a known plan, unchanged location/actors | deterministic micro-action (`domain/routine_fsm.py`: follow `PATH_TO`, work, wait) | cached subgraph | ~50 µs |
| `ASLEEP` | no task, no event, night/low energy, `sleep_until_tick > tick` | folded into one `WAIT` | none | ~5 µs |

Event-driven first, clock-driven second: `next_think_tick = tick + clamp(think_base // (1 + urgency), 1, think_max)` with `urgency = max(event.priority_boost, due_proximity, mood_delta)`; `ASLEEP` uses `4 × think_base`. The plan is a pure function of `WorldState` + frozen events + `session_seed`; deferred agents carry `deferred_count` and a `w_starve` floor, so nobody waits longer than `max_silence_ticks` (anti-starvation), and every plan is logged (`activation.planned`).

```python
def activation_score(a, ev, tick, cfg) -> float:
    trig  = max([e.boost for e in ev.touching(a.id)] + [0.0])
    due   = 1.0 if a.open_tasks and min(t.due_tick for t in a.open_tasks) <= tick + cfg.due_horizon else 0.0
    stale = clamp((tick - a.last_think_tick) / cfg.max_silence_ticks, 0, 1)
    return max(trig, cfg.w_due * due, cfg.w_stale * stale, cfg.w_starve if a.deferred_count else 0.0)

def activate(ws, ev, tick, cfg) -> ActivationPlan:                                 # no LLM
    order = sorted(((a.id, activation_score(a, ev, tick, cfg)) for a in ws.agents if a.status == "alive"),
                   key=lambda s: (-s[1], rand_key(ws.rng_seed, s[0]), s[0]))      # score, seed, id
    eligible = [aid for aid, s in order if s >= cfg.activation_threshold]
    active = eligible[: cfg.max_llm_calls_per_tick]
    return ActivationPlan(active=active, deferred=eligible[len(active):], state={
        a.id: "ACTIVE" if a.id in active else ("ROUTINE" if a.has_plan else "ASLEEP") for a in ws.agents})
```

#### 3.3 Batch inference contract
- **Collect** one `CompletionRequest` per `ACTIVE` agent (`request_id`, `agent_id`, `context_id`, `prompt`, `prompt_hash`, `seed = derive_seed(session_seed, tick, agent_id)`); **sort by `agent_id`**, chunk by `batch_size` (default 8, cap `inference.max_batch`). Membership depends on the plan only, never on completion order.
- **Identify** `batch_id = blake2b(tick_id ‖ "|".join(sorted agent_ids) ‖ "|".join(prompt_hashes))`, stored in `TickReport`/`:TurnAudit` so a batch replays offline. **Send** one backend call per batch (`CompletionRequest{items:[…]}`); a llama.cpp single slot takes the same object and processes items serially — only wall time changes.
- **Map back by `request_id`, never by index** (C8): duplicate/missing ids ⇒ `E_BATCH_MALFORMED`, those agents fall back to single calls. Partial failure commits successful items, retries failed ones individually (or `WAIT`/`ROUTINE`), and increments `batch_partial_failures_total`. Seeds are unchanged, so `batched(tick) == serial(tick)` (`test_batch_order_determinism`).

#### 3.4 Per-tick budgets, backpressure and degradation ladder
Per tick: `max_llm_calls_per_tick` 160 / 8 (`village` / `dev`) — overflow is deferred to `next_think_tick` (`deferred_turns_total += n`); `max_tokens_per_tick` (in+out) 320 000 / 24 000 — no new batch is admitted and the lowest-score `ACTIVE` agents downgrade to `ROUTINE`; `tick_budget_ms` 30 000 / 5 000 — the tick seals what committed and unprocessed turns become `WAIT` (`degraded=true`); `batch_deadline_ms` 8 000 / 4 000 — affected items retry singly, then degrade.

Ladder, applied in order until the tick fits: (1) raise `activation_threshold` by `+0.1` next tick; (2) defer the lowest-score `ACTIVE` agents; (3) downgrade `ACTIVE → ROUTINE` where the last decision was routine-consistent; (4) `WAIT` fallback, `degraded_turns_total{reason}`; (5) pause the session after `tick_failure_threshold`. No step silently mutates graph state.

#### 3.5 Throughput targets and explicit non-goals (reference GPU, `batch_size=16`)

| Agents | `ACTIVE` / tick | LLM calls / tick | Batches / tick | p95 tick wall | 100 passes |
|---|---|---|---|---|---|
| 50 | 3 – 8 | ≤ 8 | 1 | ≤ 3 s | ≈ 2 min |
| 200 | 10 – 30 | ≤ 32 | 2 | ≤ 8 s | ≈ 6 min |
| 1000 | 50 – 150 | ≤ 160 | 10 | ≤ 30 s | ≈ 30 min |

Contract targets for the synthetic load profile (§11), not measurements. **Out of scope:** real-time (sub-second, frame-locked) cognition for 1000 agents, one LLM call per agent per tick, multi-host/distributed ticks, GPU-fleet scheduling and model sharding, learned schedulers. `WN_01` is a per-call SLO; per-tick wall clock is a separate target and an explicit validity threat.

### 4. Concurrency, isolation and conflict resolution
Thesis §2.6 candidate. Many agents mutate one graph, so two turns can target the same node, edge or task within one tick; resolution must be deterministic and auditable.

#### 4.1 Scheduling model: tick barrier + per-agent turn queue
The global **tick barrier** is the consistency point: one tick is admitted, `Session.active_tick` serializes it across processes, and every turn of that tick is terminal before `seal_tick` advances the cursor. Inside the barrier each agent has a **turn queue of length 1** (absent or fully resolved), so per-agent state is serialized while different agents' *LLM calls* may overlap. Commits happen in `rand_key(session_seed, agent_id)` order; `parallel_turns=true` only overlaps batch submission and never that order. Free-running agent coroutines without a barrier are rejected: they would make `TickReport` and replay non-reproducible. Budget fairness (no agent permanently last) is the activation staleness floor (§3.2).

#### 4.2 Isolation: per-agent serialization and leases with expiry
Four walls isolate a turn (`E_LEASE_HELD`; C1/C2/C4): an `asyncio.Lock` per `agent_id` (process — one in-flight turn per agent); `Agent.lease_owner`/`lease_expires_tick` asserted in the commit `WHERE` (graph — cross-process guard); uniqueness on `Session.active_tick` (graph — one tick globally); `graph_version` + per-node `expected_version` (graph — read-modify-write isolation).

**Naming bridge (canonical, as in part 1 §1.3.1):** the graph stores `lease_owner` (worker id), `lease_expires_tick` (deadline) and `writer_turn_id`; the older `turn_lease_tick` / `lease_expiry_tick` names in this document mean the same fields and must not be used in code. The lease is taken at turn start (`lease_expires_tick = tick + lease_ttl_ticks`, `lease_owner = worker_id`) and released at commit (`lease_owner = null`, `writer_turn_id = turn_id`); an expired lease is reclaimable **only** by `recover_leases()` during startup/recovery, never by a competing turn — pre-empting a turn whose LLM call is in flight is exactly how a double commit would happen.

#### 4.3 Optimistic concurrency and the retry algorithm
```python
async def commit_turn(ctx, decision, plan, rep) -> TurnAudit:
    gv, exp = ctx.subgraph.graph_version, ctx.expected_versions           # snapshot versions from RETRIEVE
    for attempt in range(1, cfg.tx_attempts + 1):                          # 3
        try:
            return await driver.execute_write(_tx_fn, decision, plan, expected=exp, graph_version=gv)
        except Retryable as e:                                             # deadlock / transient / unavailable
            metrics.conflicts_total.labels(type="retryable", code=e.code).inc()
            await clock.sleep(backoff_ms(attempt) + jitter(derive_seed(seed, tick_id, agent_id, attempt)))
        except Conflict as e:                                              # optimistic guard / claim lost
            metrics.conflicts_total.labels(type=e.policy.value, code=e.code).inc()
            if e.policy is Policy.REGENERATE and not plan.regenerated:      # at most one re-read per turn
                return await retry_after_reread(ctx, decision, plan)        # fresh graph_version + context
            raise TurnRejected(e.code)                                      # turn degrades; tick still seals
```

Jitter is `derive_seed`-based (reproducible; zero in `test`). Retryable: `Neo.TransientError.Transaction.DeadlockDetected`, `LockClientStopped`, `ServiceUnavailable`, `E_COMMIT_TIMEOUT`. Non-retryable: `ConstraintViolation` on `turn_key` (= replay, return the stored audit), `E_STALE_SNAPSHOT` (regenerate once), `E_CYPHER_LEAK`, `E_TRUTH_FACT_FORBIDDEN`.

#### 4.4 Deterministic lock ordering (deadlock freedom)
One actor per turn (never two agent mutexes); `_tx_fn` statements run in a fixed order (guards → typed mutations → relationship/memory → task transitions → lease update → outbox → session cursor); multi-node writes are ordered by `Entity.key ASC`, so overlapping turns request locks in the same global order; no transaction spans an LLM call (`BATCH`/`INFER` sit strictly between `RETRIEVE` and `COMMIT`, §2.1); the outbox insert precedes only the cursor, so a committed turn can never lack its dispatch record.

#### 4.5 Conflict policy per predicate (decision table)

| Conflict | Example | Policy | Test |
|---|---|---|---|
| `LOCATED_IN` lost update | two turns move the same agent/location slot | last-writer-wins by commit order `(tick, rand_key)` **only** if `expected_version` matches; else regenerate once, then `E_STALE_SNAPSHOT` | `test_race_move_lww` |
| `KNOWS.trust` / affinity | two turns adjust the same relationship | **delta/merge**: commit applies `trust = clamp(trust + Δ, -1, 1)` with the delta recorded in `:TurnAudit`; deltas commute, so no write is lost | `test_trust_delta_commutes` |
| task claim (`BEGIN_TASK`) | two agents claim one open task | **first-valid-claim**: atomic `MATCH (t:Task) WHERE t.status='open' AND t.version=$v SET t.status='in_progress', t.assignee_key=$a`; loser gets `E_TASK_TAKEN` and regenerates | `test_task_claim_single_winner` |
| item ownership (`INTERACT_WITH TAKE`) | two agents take one object | first-valid-claim on the open `OWNS` edge; loser `E_ITEM_TAKEN` | `test_item_claim` |
| functional `Fact` (`MA_DŁUG`, `PRACUJE_W`) | two assertions in one tick | append-only: both Facts may exist; the in-tx overlap guard closes only the previously active one, ordered by `(tick, rand_key)` | `test_functional_fact_overlap` |
| task transition (`COMPLETE_TASK`) | stale task version | versioned `SET … WHERE t.version=$v`; loser `E_TASK_ILLEGAL_TRANSITION` / regenerate | `test_task_transition_conflict` |
| duplicate turn replay | retried request after crash | idempotent no-op via `EventConsumed.turn_key` uniqueness, returns stored `:TurnAudit` | `test_replay_conflict` |
| duplicate dispatch | dispatcher retried after ack lost | adapter dedupes on `dispatch_key`; `dispatch_delivery_total{status="duplicate"}` | `test_dispatch_dedupe` |

#### 4.6 Neo4j transaction semantics, outbox and exactly-once effects
One managed `execute_write(tx_fn)` per turn, `tx_fn` side-effect-free outside the tx; `max_transaction_retry_time = 0` so the driver never retries silently (the orchestrator owns counted, bounded retries); read-your-writes via the adopted `graph_version_after`; Memgraph-safe write paths (no `CALL {} IN TRANSACTIONS`, no query hints) with engine snapshot isolation plus our optimistic guards. `:DispatchRecord` is written **inside** the commit tx (C5) and delivered at-least-once with `dispatch_key = sha256(command_id ‖ payload_hash)` dedupe at the adapter ⇒ exactly-once *effects* (losing an effect is worse than a duplicate; no at-most-once shortcut). Duplicates are harmless at every hop: ingest TTL dedup + `Event.event_id` uniqueness, `EventConsumed.turn_key` in-tx, adapter dedupe table, `max_attempts=5` then dead-letter.

#### 4.7 Worked race: two agents, one ledger, tick 41
1. `ACTIVATE` marks `agent_kael` and `agent_barris` `ACTIVE` (co-located, one event references both); both prompts are built at `graph_version=17`; the batch returns `INTERACT_WITH obj_ledger TAKE` for both.
2. Commit order `rand_key(seed, …)`: Barris first. Barris commits with `WHERE o.version=3` holding, closes/creates the open `OWNS` edge, `graph_version 17→18`, outbox row in the same tx.
3. Kael asserts `expected_version[obj_ledger]=3` and `graph_version=17` → no match ⇒ `Conflict(policy=FIRST_VALID_CLAIM, code=E_ITEM_TAKEN)`; the tick does **not** abort.
4. `retry_after_reread` rebuilds Kael's context at `graph_version=18` (now `OWNS(barris → obj_ledger)`) with a structured repair hint; his second decision is `SPEAK_TO barris`, committed at `18→19`.
5. `seal_tick` runs only after both turns are terminal (had regeneration failed, Kael would be `WAIT` and the tick would seal `degraded=true`). `:TurnAudit` records `conflict`, `policy`, `attempt`, `graph_version_before/after`; replaying tick 41 reproduces the same winner from the recorded decisions (same decisions ⇒ same order ⇒ same conflict; the orchestrator is deterministic given world state, events and seed, while agent decisions are sampled — so the reproducible artefact is the recorded decision log, and byte-identical replay is claimed only in the replay/mock profile).

### 5. Data contracts
All models: `model_config = ConfigDict(extra="forbid", frozen=True)`, `schema_version: Literal["1.0"] = "1.0"`, UUIDv7 ids, UTC datetimes. Golden examples in `tests/contracts/examples/*.json` are validated in both directions.

```python
# domain/contracts.py
from __future__ import annotations
from datetime import datetime; from enum import Enum
from typing import Annotated, Literal, Union; from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, JsonValue, StringConstraints, model_validator
SCHEMA_VERSION = "1.0"
NonEmpty = Annotated[str, StringConstraints(min_length=1, max_length=256)]
class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True); schema_version: Literal["1.0"] = SCHEMA_VERSION
class ObservationEvent(Model):                                     # stage 1
    event_id: UUID; session_id: NonEmpty; tick_id: int = Field(ge=0); occurred_at: datetime
    kind: Literal["ENV_TICK","AGENT_SPEECH","OBJECT_INTERACTION","LOCATION_CHANGE","TASK_EVENT","SYSTEM"]
    source: Literal["adapter","system2","api"]; priority: Literal[0,1,2] = 1
    actor_id: NonEmpty | None = None; target_ids: tuple[NonEmpty, ...] = (); location_id: NonEmpty | None = None
    payload: dict[str, JsonValue] = Field(default_factory=dict, max_length=32)
    @model_validator(mode="after")
    def _check(self):
        if self.kind == "LOCATION_CHANGE" and not self.location_id: raise ValueError("location_id required")
        return self
class AgentContext(Model):                                         # stages 2/3 -> 4
    context_id: UUID; session_id: NonEmpty; tick_id: int; agent_id: NonEmpty
    persona: dict[str, JsonValue]; subgraph: Subgraph
    active_tasks: tuple[TaskRef, ...] = (); recent_observations: tuple[ObservationEvent, ...] = ()
    known_predicates: tuple[str, ...] = (); context_tokens: int = 0; token_budget: int = 2048
    cognitive_state: Literal["ACTIVE","ROUTINE","ASLEEP"] = "ACTIVE"      # activation plan (§3.2)
    last_think_tick: int = 0; next_think_tick: int = 0                     # event/clock scheduling
    action_budget: int = Field(2, ge=1, le=4)                              # actions per pass (C6)
    truncated: bool = False; prompt_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    @model_validator(mode="after")
    def _budget(self):
        if self.context_tokens > self.token_budget: raise ValueError("context_tokens > token_budget")  # WN_04
        if len(self.recent_observations) > 12: raise ValueError("recent_observations capped at 12")
        return self
class ActionBase(Model): rationale: str = Field(min_length=1, max_length=600)
class MoveTo(ActionBase): type: Literal["MOVE_TO"]; target_location_id: NonEmpty
class SpeakTo(ActionBase):
    type: Literal["SPEAK_TO"]; target_agent_id: NonEmpty; dialogue: str = Field(min_length=1, max_length=1200)
    tone: Literal["neutral","warm","cold","hostile","pleading"] = "neutral"
class InteractWith(ActionBase):
    type: Literal["INTERACT_WITH"]; target_object_id: NonEmpty
    verb: Literal["TAKE","GIVE","OPEN","READ","USE","DESTROY"]
class TaskActionStatus(str, Enum):                                  # what the model may ask for
    STARTED="STARTED"; PROGRESSED="PROGRESSED"; BLOCKED="BLOCKED"
    COMPLETED="COMPLETED"; FAILED="FAILED"; ABANDONED="ABANDONED"   # gatekeeper maps -> task FSM
class BeginTask(ActionBase): type: Literal["BEGIN_TASK"]; task_id: NonEmpty; status: TaskActionStatus = TaskActionStatus.STARTED
class CompleteTask(ActionBase):
    type: Literal["COMPLETE_TASK"]; task_id: NonEmpty; outcome: Literal["SUCCESS","PARTIAL","FAILED"]
    evidence: str | None = None; status: TaskActionStatus = TaskActionStatus.COMPLETED
class WaitAction(ActionBase): type: Literal["WAIT"]; duration_ticks: int = Field(1, ge=1, le=10)
AgentAction = Annotated[Union[MoveTo, SpeakTo, InteractWith, BeginTask, CompleteTask, WaitAction],
                        Field(discriminator="type")]
class MemoryProposalKind(str, Enum):
    BELIEF="BELIEF"; OBSERVATION="OBSERVATION"; TRUTH_FACT="TRUTH_FACT"        # LLM: BELIEF|OBSERVATION only
class MemoryProposal(Model):
    proposal_id: UUID; kind: MemoryProposalKind = MemoryProposalKind.BELIEF
    predicate: Literal["KNOWS_ABOUT","FEELS_ABOUT","OWNS","WITNESSED","AT_LOCATION"]; target_id: NonEmpty
    statement: str = Field(max_length=400); confidence: float = Field(ge=0, le=1); evidence_event_id: UUID | None = None
    @model_validator(mode="after")
    def _truth(self):
        if self.kind is MemoryProposalKind.TRUTH_FACT and self.evidence_event_id is None:
            raise ValueError("TRUTH_FACT requires evidence_event_id")            # else E_TRUTH_FACT_FORBIDDEN
        return self
MemoryWrite = MemoryProposal                                       # rename bridge (part 1 / part 4 use MemoryWrite)
class AgentDecision(Model):                                        # stage 4
    decision_id: UUID; session_id: NonEmpty; tick_id: int; agent_id: NonEmpty
    context_id: UUID; action: AgentAction; dialogue: str | None = Field(default=None, max_length=1200)
    task_ref: TaskRef | None = None; memory_proposals: tuple[MemoryProposal, ...] = ()
    rationale: str = Field(min_length=1, max_length=600); confidence: float = Field(0.6, ge=0, le=1)
    @model_validator(mode="after")
    def _consistency(self):
        if self.dialogue and self.action.type != "SPEAK_TO": raise ValueError("dialogue needs SPEAK_TO")
        if self.action.type in {"BEGIN_TASK","COMPLETE_TASK"} and not self.task_ref: raise ValueError("task_ref required")
        if any(p.kind is MemoryProposalKind.TRUTH_FACT for p in self.memory_proposals):
            raise ValueError("the LLM may propose BELIEF/OBSERVATION only")        # E_TRUTH_FACT_FORBIDDEN
        if len(self.memory_proposals) > 4: raise ValueError("memory_proposals capped at 4")
        return self
class ErrorCode(str, Enum):  # every code maps to exactly one validation stage
    E_JSON_PARSE="E_JSON_PARSE"; E_SCHEMA_MISSING_FIELD="E_SCHEMA_MISSING_FIELD"; E_SCHEMA_TYPE="E_SCHEMA_TYPE"
    E_SCHEMA_ENUM="E_SCHEMA_ENUM"; E_UNKNOWN_ACTION="E_UNKNOWN_ACTION"; E_REF_UNKNOWN_NODE="E_REF_UNKNOWN_NODE"
    E_REF_UNKNOWN_AGENT="E_REF_UNKNOWN_AGENT"; E_LOCATION_UNREACHABLE="E_LOCATION_UNREACHABLE"
    E_TASK_NOT_ASSIGNED="E_TASK_NOT_ASSIGNED"; E_TASK_ALREADY_DONE="E_TASK_ALREADY_DONE"
    E_PREDICATE_NOT_ALLOWED="E_PREDICATE_NOT_ALLOWED"; E_SELF_TARGET="E_SELF_TARGET"
    E_CYPHER_LEAK="E_CYPHER_LEAK"; E_CONTEXT_STALE="E_CONTEXT_STALE"; E_CONTEXT_OVERFLOW="E_CONTEXT_OVERFLOW"
    E_CONTEXT_TIMEOUT="E_CONTEXT_TIMEOUT"; E_INFERENCE_TIMEOUT="E_INFERENCE_TIMEOUT"
    E_INFERENCE_UNAVAILABLE="E_INFERENCE_UNAVAILABLE"; E_VALIDATOR_TIMEOUT="E_VALIDATOR_TIMEOUT"
    E_STALE_SNAPSHOT="E_STALE_SNAPSHOT"; E_COMMIT_TIMEOUT="E_COMMIT_TIMEOUT"; E_DUPLICATE_TURN="E_DUPLICATE_TURN"
    E_TRUTH_FACT_FORBIDDEN="E_TRUTH_FACT_FORBIDDEN"; E_TASK_TAKEN="E_TASK_TAKEN"; E_ITEM_TAKEN="E_ITEM_TAKEN"
    E_TASK_ILLEGAL_TRANSITION="E_TASK_ILLEGAL_TRANSITION"; E_LEASE_HELD="E_LEASE_HELD"; E_BATCH_MALFORMED="E_BATCH_MALFORMED"
    E_ACTION_BUDGET_EXCEEDED="E_ACTION_BUDGET_EXCEEDED"; E_BATCH_TIMEOUT="E_BATCH_TIMEOUT"
class ValidationErrorReport(Model):
    stage: Literal["JSON_PARSE","SCHEMA","SEMANTIC","POLICY","BATCH","INFERENCE"]; code: ErrorCode
    message: str; json_pointer: str | None = None; offending_value: JsonValue | None = None
    repair_hint: str = Field(max_length=300); retryable: bool = True; attempt: int = Field(ge=1, le=3); agent_id: NonEmpty | None = None
class DispatchCommand(Model):                                      # stage 7
    command_id: UUID; tick_id: int; session_id: NonEmpty; agent_id: NonEmpty; decision_id: UUID
    action: AgentAction; commit_tx_id: str; graph_version: int; issued_at: datetime
    idempotency_key: str = Field(pattern=r"^[0-9a-f]{64}$")
class TickReport(Model):
    session_id: NonEmpty; tick_id: int; status: Literal["COMMIT","FAILED"]; degraded: bool = False
    rng_seed: int; graph_version_before: int; graph_version_after: int | None = None
    agents: tuple[AgentTurnReport, ...] = (); stage_ms: dict[str, int] = {}; conflicts: dict[str, int] = {}
    cognitive_active: int = 0; deferred_turns: int = 0; batch_partial_failures: int = 0
    batch_ids: tuple[str, ...] = (); tick_duration_ms: int = 0; commands: tuple[DispatchCommand, ...] = ()
    commit_tx_id: str | None = None; failure: ErrorCode | None = None
    trace_id: str; started_at: datetime; finished_at: datetime
class System2Proposal(Model):                                      # reflection | global event | task
    proposal_id: UUID; session_id: NonEmpty; produced_at_tick: int; model_id: str
    kind: Literal["REFLECTION","GLOBAL_EVENT","TASK_CREATION","RELATIONSHIP_DELTA","TRUTH_FACT"]
    scope: Literal["AGENT","WORLD"]; agent_id: NonEmpty | None = None; confidence: float = Field(ge=0, le=1)
    summary: str = Field(max_length=2000)
    evidence_keys: tuple[NonEmpty, ...] = (); status: Literal["PROPOSED","VALIDATED","REJECTED"] = "PROPOSED"  # only VALIDATED reaches the gatekeeper
    payload: dict[str, JsonValue] = Field(default_factory=dict, max_length=16)
class System2Reflection(Model):
    reflection_id: UUID; session_id: NonEmpty; produced_at_tick: int; scope: Literal["AGENT","WORLD"]
    agent_id: NonEmpty | None = None; summary: str = Field(max_length=2000); model_id: str
    memory_proposals: tuple[MemoryProposal, ...] = (); new_tasks: tuple[TaskProposal, ...] = (); relationship_deltas: tuple[RelationshipDelta, ...] = ()
    source_subgraph_hash: str; model_id: str; confidence: float = Field(ge=0, le=1)
```
**Write vocabulary rule.** The model emits *only* `AgentDecision` JSON: no Cypher, no property names, no edge types outside `AgentAction` and `MemoryProposal`. There is no query-text field anywhere in the schema, `E_CYPHER_LEAK` rejects query-language payloads, and `GraphRepository` exposes no generic `execute()`, so a hallucinated query has no path to the database. System 1 may write `BELIEF`/`OBSERVATION`; `TRUTH_FACT` is restricted to `System2Proposal` validated against world rules (§7).

Supporting frozen types (same base, same `schema_version`): `Subgraph{nodes, edges, root_agent_id, depth=2, graph_version}`, `SubgraphNode{node_id,label,props}`, `SubgraphEdge{edge_id,type,source_id,target_id,props}`, `TaskRef{task_id,title,status}`, `TaskProposal{title,description,assignee_id,priority}`, `RelationshipDelta{source_id,target_id,type,trust_delta,reason}`, `AgentTurnReport{agent_id,decision_id,cognitive_state,attempts,degraded,fallback_reason,errors,ttft_ms,total_ms,context_tokens,action_type}`, `ActivationPlan{state,active,deferred,stats}`, `BatchResult{batch_id,items,partial_failures}`.

**Generated JSON Schema** (`AgentDecision.model_json_schema(mode="validation")`, published at `/v1/schemas/agent_decision.json`, hash-checked in CI against `agent_decision.gbnf`; excerpt, `$defs` elided):

```json
{"$schema":"https://json-schema.org/draft/2020-12/schema","title":"AgentDecision","type":"object","additionalProperties":false,
 "required":["schema_version","decision_id","session_id","tick_id","agent_id","context_id","action","rationale"],
 "properties":{"schema_version":{"const":"1.0"},"tick_id":{"type":"integer"},"confidence":{"type":"number","minimum":0,"maximum":1},
  "memory_proposals":{"type":"array","maxItems":4,"items":{"$ref":"#/$defs/MemoryProposal"}},
  "action":{"oneOf":[
    {"type":"object","additionalProperties":false,"required":["type","target_location_id","rationale"],
     "properties":{"type":{"const":"MOVE_TO"},"target_location_id":{"type":"string","minLength":1}}},
    {"type":"object","additionalProperties":false,"required":["type","target_agent_id","dialogue","rationale"],
     "properties":{"type":{"const":"SPEAK_TO"},"dialogue":{"type":"string","minLength":1,"maxLength":1200}}}],
   "discriminator":{"propertyName":"type"}}}}
```

**Canonical payload — Kael/Barris tavern, tick 41.** Graph: `loc_tavern`, `loc_cellar`, `agent_kael`, `agent_barris`, `obj_ledger`, `task_find_ledger`; Kael's ego subgraph (depth 2) holds Barris with `FEELS_ABOUT{trust:0.31}` and `:Fact f_ledger_gap` ("Barris owes the guild 40 silver").

```json
{"schema_version":"1.0","decision_id":"0192f3c1-7a4e-7c31-9b02-51e0b8a1c001","session_id":"sess_kael_01",
 "tick_id":41,"agent_id":"agent_kael","context_id":"0192f3c1-7a4e-7c31-9b02-51e0b8a1bf01",
 "action":{"type":"SPEAK_TO","target_agent_id":"agent_barris","tone":"cold", "rationale":"trust=0.31 plus WITNESSED f_ledger_gap makes a direct accusation the best probe.",
   "dialogue":"The ledger is missing a page, Barris. Forty silver, and you were last at the counting table."},
 "dialogue":"The ledger is missing a page, Barris. Forty silver, and you were last at the counting table.",
 "task_ref":{"task_id":"task_find_ledger","title":"Recover the missing ledger page","status":"IN_PROGRESS"},
 "memory_proposals":[{"proposal_id":"0192f3c1-7a4e-7c31-9b02-51e0b8a1c101","kind":"BELIEF",
   "predicate":"KNOWS_ABOUT","target_id":"f_ledger_gap","statement":"Confronted Barris","confidence":0.82}],
 "confidence":0.74}
```

### 6. Validation chain

| Gate | Checks | Failure codes | Retryable |
|---|---|---|---|
| a) Parse + schema (`GrammarValidator`) | UTF-8 body, exactly one JSON value, `AgentDecision` revalidation, `context_id` matches `AgentContext` | `E_JSON_PARSE`, `E_SCHEMA_*`, `E_UNKNOWN_ACTION` | yes |
| b) Semantic (`SemanticValidator`) | every referenced id ∈ `ctx.subgraph`; `MOVE_TO` target adjacent (≤1 hop) to current `LOCATED_IN` and `Location.passable`; `SPEAK_TO` target co-located; `INTERACT_WITH` object in current location with `verb ∈ allowed_verbs` and an open `OWNS`/claim guard; task actions: `ASSIGNED_TO` agent and legal `TaskActionStatus`→FSM transition and task still claimable; `memory_proposals.predicate ∈ known_predicates`, `target_id` exists; `target != self` | `E_REF_UNKNOWN_NODE`, `E_REF_UNKNOWN_AGENT`, `E_LOCATION_UNREACHABLE`, `E_TASK_NOT_ASSIGNED`, `E_TASK_ALREADY_DONE`, `E_TASK_TAKEN`, `E_ITEM_TAKEN`, `E_TASK_ILLEGAL_TRANSITION`, `E_PREDICATE_NOT_ALLOWED`, `E_SELF_TARGET` | yes |
| c) Policy (`SemanticValidator` + precheck) | no Cypher tokens in the payload (`MATCH`,`MERGE`,`SET`,`CALL`,`CREATE`,`DELETE`); writes confined to the agent's write set (`SELF`, `:Fact` it witnessed, its tasks); `len(memory_proposals) ≤ 4`, `confidence ≥ memory_min_confidence`; `kind ∈ {BELIEF, OBSERVATION}` for `actor=SYSTEM_1`; `graph_version` unchanged since RETRIEVE | `E_CYPHER_LEAK`, `E_TRUTH_FACT_FORBIDDEN`, `E_ACTION_BUDGET_EXCEEDED`, `E_CONTEXT_STALE`, `E_CONTEXT_OVERFLOW` | leak / truth: **no** (fail fast), else yes |
| d) Repair loop (`TickEngine`) | max **2 retries** (3 attempts); the report is rendered into a `REPAIR` block; a repeated `code` short-circuits to fallback | — | — |

Batch path: a batch item is validated by the *same* gates `a→c` in `agent_id` order, so a batched turn and a serial turn produce identical `ValidationErrorReport`s and identical `DispatchCommand`s. A missing/timed-out item surfaces as `E_BATCH_TIMEOUT`/`E_BATCH_MALFORMED` at stage `BATCH` and is retried on the per-agent path with its own attempt counter.

Repair feedback is structured only (no model output echoed beyond 600 chars), bounding context growth (`WN_04`) and prompt-injection amplification:

```
REPAIR ATTEMPT 2/3 — code: E_REF_UNKNOWN_NODE  pointer: /action/target_object_id  value: "obj_vault"
hint: valid ids in your location are obj_ledger, obj_tankard — pick one or use WAIT; rule: every id must exist in the EGO-SUBGRAPH, never invent ids.
```

Fallback: `WaitAction(duration_ticks=1)` with `degraded=true`, `fallback_reason=<code>` on `AgentTurnReport`; the tick still COMMITs — an idle turn beats a stalled simulation. `degraded_ticks_total / tick_total > 0.2` trips `session_degraded` and the API adds `warnings: ["DEGRADED_SESSION"]`. Counters: `validation_failures_total{stage,code}`, `retries_total{agent_id,code}`, `fallback_total{code}`, `repair_success_total`, `cypher_leak_total` (alarm, expected 0).

### 7. TransactionGatekeeper
Sole write path (`WF_01`). One turn = **one** Neo4j managed transaction, entered through the retry loop of §4.3:

1. `MATCH (s:Session {session_id}) WHERE s.active_tick = $tick AND s.graph_version = $graph_version` — optimistic guard; no match ⇒ `E_STALE_SNAPSHOT`, abort.
2. `MATCH (a:Agent {agent_id}) WHERE coalesce(a.turn_lease_tick,-1) < $tick AND coalesce(a.lease_expiry_tick,0) >= $tick SET a.turn_lease_tick = $tick, a.lease_expiry_tick = $tick + $lease_ttl` (C1 lease, §4.2), then `MERGE (:EventConsumed {turn_key:$turn_key})` under a uniqueness constraint; conflict ⇒ `E_DUPLICATE_TURN`, abort (idempotent replay). Claim-style actions add `WHERE t.status='open' AND t.version=$v` / open-`OWNS` guards (§4.5) and lose with `E_TASK_TAKEN`/`E_ITEM_TAKEN`.
3. `CREATE (:TurnAudit {turn_audit_id, session_id, tick_id, agent_id, decision_id, context_id, prompt_hash, raw_output_sha256, action_type, cognitive_state, proposal_kinds, batch_id, conflict_code, conflict_policy, degraded, actor, created_at})` — append-only.
4. Typed mutations in fixed order (ordering is part of replay determinism): `repo.apply_action(...)` (`move_agent`, `append_dialogue`, `task_claim`, `task_transition`), then `repo.append_memory_proposals(...)` (`MERGE (:Fact {content_hash})` + `MERGE (a)-[:KNOWS_ABOUT {confidence, turn_audit_id}]->(f)`), then `repo.touch_relationship(...)` as a **delta** (§4.5), then claim guards re-checked in-tx.
5. `SET a.last_decision_id = $decision_id, a.turn_lease_tick = $tick + 1, a.last_think_tick = $tick, a.next_think_tick = $next_think_tick`, then `CREATE (:DispatchRecord {command_id, idempotency_key, payload_json, status:'PENDING', created_at})` — transactional outbox (C5).
6. `MATCH (s:Session) SET s.last_committed_tick = $tick, s.graph_version = s.graph_version + 1`; commit. Transient errors (`Neo.TransientError.*`, `ServiceUnavailable`, `E_COMMIT_TIMEOUT`) ⇒ whole-transaction retry through the §4.3 loop (max 3, exponential backoff + deterministic jitter); `Conflict` ⇒ policy lookup in §4.5, at most one re-read/regeneration; anything else aborts: `TickReport.status=FAILED`, no partial state, session paused after `tick_failure_threshold=3`.
7. **Truth gate.** A `MemoryProposal` becomes a graph `:Fact` only as `kind=BELIEF`/`OBSERVATION` (with `confidence`, `turn_audit_id`, provenance `source=llm`). `TRUTH_FACT` is accepted solely from a `System2Proposal` whose `status=VALIDATED`, carrying `evidence_keys` that resolve to existing `:Event`/`:Fact` nodes and passing the world-rule checks (§6); otherwise `E_TRUTH_FACT_FORBIDDEN`, no write. The LLM therefore cannot promote its own output to world truth — the strongest form of the `WF_01` guarantee.

WF_01 enforced technically, not by convention:

- `GraphRepository` exposes **only** typed coroutines (`load_ego_subgraph`, `move_agent`, `append_dialogue`, `task_claim`, `task_transition`, `append_memory_proposals`, `touch_relationship`, `seal_tick`, `outbox_*`, `session_*`). No `execute`, `run`, `query` or `run_cypher` attribute exists — asserted by `tests/unit/test_wf01_no_generic_execute.py` (class reflection).
- Cypher lives in `graph/cypher/*.cypher` as static templates with `$params` only; a lint test forbids f-strings/`+` there and forbids importing the `neo4j` driver outside `adapters/neo4j_adapter.py`.
- LLM output is never interpolated: `AgentDecision` is destructured into typed fields, each bound as a parameter; `E_CYPHER_LEAK` rejects query-language payloads earlier.
- Audit `:TurnAudit` per turn, joined to `:DispatchRecord`, mirrored to `traces/{session}/{tick}.jsonl`; no `SET`/`DELETE` on `:TurnAudit` exists. Facts are append-only (`valid_from`/`valid_to`, superseded via `INVALIDATED_BY`); `ConsistencyChecker` may only append compensating `:Fact` nodes. Naming bridge to `part1-data-layer.md`: `graph/writer.py` is this gatekeeper's write half, `GraphContext` ≡ `Subgraph`, node `key` ≡ `*_id`, `expected_version` ≡ `graph_version`, `valid_from_tick`/`valid_to_tick` ≡ `valid_from`/`valid_to`.

### 8. API surface

| Method | Path | Purpose | WF | Notes |
|---|---|---|---|---|
| `POST`/`GET` | `/v1/sessions`, `/v1/sessions/{id}` | create session from scenario; status, cursor, health | `WF_05` | idempotent, seeds `session_seed`, bootstraps graph; returns `last_committed_tick`, `degraded_ticks_total`, `paused` |
| `POST` | `/v1/events` | ingest observation batch | `WF_05` | batch ≤ 64, per-event dedup, `202` |
| `POST` | `/v1/sessions/{id}/ticks` | run one tick (`?mode=sync` / `async`, `?activate=auto\|force:{ids}`) | `WF_05` | `Idempotency-Key` required; `200 TickReport` / `409`; `force` bypasses activation for debugging |
| `GET` | `/v1/agents/{id}/state` | ego subgraph + tasks + last decision + `cognitive_state`/`next_think_tick` | `WF_02`,`WF_05` | token-budgeted, `?depth=` |
| `GET` | `/v1/sessions/{id}/trace` | paged tick traces | `WF_05` | cursor paging, `limit ≤ 200` |
| `WS` | `/v1/ws/events` | live `TickReport`/`DispatchCommand` stream | `WF_05` | `?session_id=&since_tick=`; resume by cursor |
| `GET` | `/v1/schemas/{model}.json` · `/healthz/{live,ready}` | schema publication · probes | `WF_03`,`WN_01` | hash-versioned; not ready during warm-up/recovery |

```http
POST /v1/sessions/sess_kael_01/ticks HTTP/1.1
Authorization: Bearer $SOCIUS_API_TOKEN
Idempotency-Key: 0192f3c1-7a4e-7c31-9b02-51e0b8a1c0ff

{"tick_id": 41, "agent_ids": ["agent_kael", "agent_barris"], "mode": "sync"}
```

```http
HTTP/1.1 200 OK
Content-Type: application/json
{"schema_version":"1.0","tick_id":41,"status":"COMMIT","degraded":false,"rng_seed":9137712445001182233,
 "graph_version_before":17,"graph_version_after":18,"tick_duration_ms":1412,"cognitive_active":2,"deferred_turns":0,
 "batch_ids":["b7d1…"],"stage_ms":{"observe":11,"activate":4,"retrieve":63,"batch":1284,"validate":9,"commit":41},
 "agents":[{"agent_id":"agent_kael","cognitive_state":"ACTIVE","attempts":1,"degraded":false,"ttft_ms":612,"context_tokens":1841,"action_type":"SPEAK_TO"},
           {"agent_id":"agent_barris","cognitive_state":"ACTIVE","attempts":2,"ttft_ms":701,"action_type":"WAIT",
            "errors":[{"stage":"SEMANTIC","code":"E_TASK_NOT_ASSIGNED","json_pointer":"/task_ref/task_id","attempt":1}]}],
 "commands":[{"command_id":"0192f3c1-0e21-7b44-8a51-3c9d2f0b7a11","action":{"type":"SPEAK_TO","target_agent_id":"agent_barris"}}],
 "commit_tx_id":"neo4j-tx-9f21","trace_id":"4bf92f3577b34da6","warnings":[]}
```

Error envelope (RFC 7807 + extensions, `application/problem+json`):

```json
{"type":"https://socius.local/errors/tick-in-progress","title":"Tick already in progress","status":409,
 "detail":"Tick 41 is running for session sess_kael_01; retry after 1.4s.","instance":"/v1/sessions/sess_kael_01/ticks",
 "code":"TICK_IN_PROGRESS","trace_id":"4bf92f3577b34da6","retry_after_ms":1400,
 "errors":[{"stage":"SEMANTIC","code":"E_TASK_NOT_ASSIGNED","json_pointer":"/task_ref/task_id"}]}
```
Conventions: auth = static bearer token from `SOCIUS_API_TOKEN` (constant-time compare; `local` binds `127.0.0.1` without token; WS passes it via subprotocol). Rate limit = token bucket `api.rate_limit_rps=8`, burst 16 ⇒ `429` + `Retry-After`. Idempotency: 24 h cache keyed on `Idempotency-Key` + body hash; same key with a different body ⇒ `422 IDEMPOTENCY_KEY_REUSED`; replays return the stored report with `Idempotent-Replay: true`. OpenAPI 3.1 is generated from routers and committed as `docs/api/openapi.json` (CI diffs it); every route carries `x-socius-wf`. Trace paging uses opaque `cursor` = base64`{tick_id,offset}`, `limit ≤ 200`, `X-Total-Ticks` header.

### 9. Configuration

| Env var | Default | Meaning |
|---|---|---|
| `SOCIUS_PROFILE` | `dev` | `dev` / `test` / `prod` / `village` / `bench` |
| `SOCIUS_NEO4J_URI` / `_USER` / `_PASSWORD` / `_DATABASE` | `bolt://localhost:7687` / `neo4j` / `${secret}` / `socius` | graph DSN |
| `SOCIUS_S1_PROVIDER` / `_BACKEND` / `_BASE_URL` / `_MODEL` / `_API_KEY_ENV` | `local` / `llamacpp` / `http://localhost:8080/v1` / `socius-s1-q4_k_m` / `SOCIUS_S1_API_KEY` | System 1 role: `local` or `remote`; provider is config-only, core always speaks OpenAI-compatible HTTP (`WN_05` for `thesis-local`) |
| `SOCIUS_S2_PROVIDER` / `_BACKEND` / `_BASE_URL` / `_MODEL` / `_API_KEY_ENV` | `local` / `llamacpp` / `http://localhost:8081/v1` / `socius-s2-q4_k_m` / `SOCIUS_S2_API_KEY` | System 2 role; may be remote (e.g. `remote` + `openai_compatible` + `gpt-4.1-mini`) |
| `SOCIUS_ALLOW_REMOTE` | `false` (`prod`/`thesis-local`), `true` (`dev`/integrator) | Egress guard: when false, any `provider: remote` fails startup; CI asserts zero egress |
| `SOCIUS_INFERENCE_TIMEOUT_MS` / `_TTFT_DEADLINE_MS` | `4000` / `1500` | `WN_01` (local reference profile) |
| `SOCIUS_SYSTEM2_BASE_URL` / `_EVERY_N_TICKS` / `SOCIUS_CONTEXT_TOKEN_BUDGET` / `_RESERVE_OUTPUT` | `http://localhost:8081/v1` / `10` / `2048` / `384` | narrator cadence, `WN_04` |
| `SOCIUS_RETRY_MAX_RETRIES` / `_TICK_DEADLINE_MS` / `_QUEUE_CAPACITY` | `2` / `5000` / `1024` | repair loop, total budget, backpressure |
| `SOCIUS_ACTIVATION_THRESHOLD` / `_BATCH_SIZE` / `_MAX_LLM_CALLS_PER_TICK` | `0.35` / `16` / `160` | activation selectivity (§3.2), batching (§3.3), per-tick call budget |
| `SOCIUS_TICK_BUDGET_MS` / `_BATCH_DEADLINE_MS` / `_MAX_TOKENS_PER_TICK` | `30000` / `8000` / `320000` | per-tick budgets and degradation ladder (§3.4) |
| `SOCIUS_MAX_AGENTS` / `_SCALE_PROFILE` | `1000` / `village` | `demo` / `village` / `stress`; bounds world load and synthetic generation |
| `SOCIUS_LEASE_TTL_TICKS` / `_TX_ATTEMPTS` / `_TX_BACKOFF_MS` | `2` / `3` / `20` | lease expiry (§4.2), optimistic retry (§4.3) |
| `SOCIUS_API_TOKEN` / `_RATE_LIMIT_RPS` / `SOCIUS_TRACE_DIR` / `_LOG_*` / `SOCIUS_SESSION_SEED` | `${secret}` / `8` / `./var/traces` / `INFO`,`json` / `0` | auth, limits, sinks, structlog, deterministic replay |

```yaml
# scenarios/tavern.yaml
schema_version: "1.0"
scenario_id: tavern_kael_barris
world:
  tick_limit: 50
  start_tick: 1
  locations:
    - {id: loc_tavern, name: "The Gilded Tankard", passable: true, props: {light: dim}}
    - {id: loc_cellar, name: Cellar, passable: true, props: {locked: false}}
  objects: [{id: obj_ledger, location_id: loc_cellar, allowed_verbs: [TAKE, READ]}]
agents:
  - id: agent_kael
    persona: {name: Kael, role: "guild enforcer", traits: {caution: 0.7, aggression: 0.4}, mood: wary}
    location_id: loc_tavern
    initial_tasks: [task_find_ledger]
    relations: [{target: agent_barris, type: FEELS_ABOUT, props: {trust: 0.31}}]
  - {id: agent_barris, persona: {name: Barris, role: "tavern keeper", traits: {caution: 0.5, deceit: 0.6}, mood: nervous}}
inference:
  # temperature MUST be 0.0 with top_k=1 for replay; 0.7 is a dev-only exploration override
  system1: {provider: local, backend: llamacpp, base_url: "http://localhost:8080/v1", api_key_env: SOCIUS_S1_API_KEY,
            model: socius-s1-q4_k_m, temperature: 0.0, top_p: 1.0, top_k: 1, max_tokens: 420, grammar: gbnf, max_slots: 16}
  system2: {provider: local, backend: llamacpp, base_url: "http://localhost:8081/v1", api_key_env: SOCIUS_S2_API_KEY,
            model: socius-s2-q4_k_m, every_n_ticks: 10, max_tokens: 900, grammar: gbnf}
  # remote variant (integrator profile only; not used for thesis measurements):
  #   system2: {provider: remote, backend: openai_compatible, base_url: "https://api.openai.com/v1",
  #             model: gpt-4.1-mini, grammar: json_schema, api_key_env: OPENAI_API_KEY}
  allow_remote: false
retry: {max_retries: 2, backoff_ms: 0, inject_repair_block: true}
context: {token_budget: 2048, depth: 2, recent_observations: 8, max_tasks: 6}
dispatch: {max_attempts: 5, dead_letter_after_s: 120, concurrency: 2}
activation: {threshold: 0.35, think_base: 4, think_max: 32, max_silence_ticks: 24, w_due: 0.8, w_stale: 0.6, w_starve: 0.9}
budget: {max_llm_calls_per_tick: 160, max_tokens_per_tick: 320000, tick_budget_ms: 30000, batch_deadline_ms: 8000}
batch: {size: 8, max_batch: 32, sort: agent_id, map_by: request_id}
scale: {max_agents: 1000, profile: village}
concurrency: {lease_ttl_ticks: 2, tx_attempts: 3, tx_backoff_ms: 20, regenerate_on_conflict: true}
```

Profiles: `dev` (verbose logs, `tick_budget_ms=15000`, `max_llm_calls_per_tick=8`, batch 1, host Neo4j, real llama.cpp); `test` (fake inference, tx-scoped graph, strict determinism, zero backoff, batch 4); `prod` (uvloop, JSON logs, token auth, metrics on `:9101`); `village` (1000 agents, `tick_budget_ms=30000`, batch 16, `activation_threshold=0.35`, single-host edge stack, `WN_05`); `bench` (System 2 off, trace fsync off, fixed seed, batch 16, TTFT + `batch_efficiency` exported to CSV). Secrets come from env/`.env` only; `Settings.__repr__` masks them.

### 10. Observability
structlog JSON, one event per stage transition, correlation ids bound via contextvars (`trace_id`, `session_id`, `tick_id`, `agent_id`, `decision_id`, `turn_key`):

| Event | Level | Key fields |
|---|---|---|
| `tick.admitted` / `events.frozen` | info | `tick_id`, `rng_seed`, `event_count`, `late_count`, `duplicates`, `queue_depth` |
| `context.built` | info | `context_tokens`, `budget`, `truncated`, `nodes`, `edges`, `prompt_hash` |
| `inference.requested` / `.completed` | debug / info | `model_id`, `attempt`, `ttft_ms`, `completion_tokens`, `finish_reason` |
| `validation.failed` | warning | `stage`, `code`, `json_pointer`, `attempt`, `repair_hint_hash` |
| `turn.committed` / `turn.replayed` / `dispatch.*` | info / error | `commit_tx_id`, `graph_version_after`, `degraded`, `idempotency_key`, `delivery_attempt` |
| `activation.planned` / `batch.dispatched` / `.completed` | info | `cognitive_active`, `routine`, `asleep`, `deferred`, `activation_ratio`, `batch_id`, `batch_size`, `partial_failures` |
| `conflict.detected` / `turn.deferred` | warning / info | `type`, `policy`, `code`, `agent_id`, `graph_version`, `attempt` / `score`, `budget`, `next_think_tick` |
| `system2.proposal` / `tick.failed` | info / error | `proposal_id`, `kind`, `status`, `memory_proposals`, `new_tasks` / `failure`, `stage`, `recoverable` |
| `inference.request` / `inference.fallback` | info / warn | `provider`, `backend`, `model_id`, `model_version`, `grammar_mode`, `ttft_ms`, `batch_size` / `from_provider`, `to_provider`, `reason` |

Tick trace JSONL (`traces/{session_id}/{tick_id:06d}.jsonl`): one line per stage event plus a terminal line with the full `TickReport`; line schema `{ts, trace_id, session_id, tick_id, stage, agent_id?, attempt?, duration_ms, ...stage_payload, schema_version}`. Append-only, one directory per session; `GET /v1/sessions/{id}/trace` merges these with `:TurnAudit` (graph is authoritative).

Prometheus: `tick_duration_ms{tick_status}` (h, buckets 100…10000), `stage_duration_ms{stage}` (incl. `activate`, `batch`), `ttft_ms{model_id}` (buckets 100,250,500,750,1000,1500,3000), `completion_tokens`, `context_tokens{agent_id}` (h), `validation_failures_total{stage,code}`, `retries_total{code,reason}`, `fallback_total{code}`, `cypher_leak_total`, `tick_failures_total{reason}`, `dispatch_delivery_total{status}`, `event_queue_depth`, `graph_tx_duration_ms{op}`, `degraded_ticks_total`, `degraded_turns_total{reason}`, `activation_ratio{state}` (gauge), `activation_score` (h), `batch_size` (h), `batch_efficiency_ratio` (useful tokens / batch wall-second), `batch_partial_failures_total`, `queue_wait_ms{stage}`, `conflicts_total{type,policy}`, `deferred_turns_total`. Alerts: `ttft_p95 > 1500` for 5 min (`WN_01`), `cypher_leak_total > 0`, `degraded_ratio > 0.2`, `deferred_ratio > 0.3`, `batch_efficiency_ratio < 0.5`, `conflicts_total{policy="REGENERATE"}` rate spike.

Redaction: a structlog processor masks keys matching `password|token|authorization|api_key|secret`, truncates strings > 2 KB, and in `prod` replaces raw dialogue with `sha256[:12]` unless `SOCIUS_LOG_DIALOGUE=true`. Prompts are logged as `prompt_hash`; raw completions only when `SOCIUS_LOG_RAW_OUTPUT=1` (benchmarks/harness/test).

### 11. Testing

| Layer | Suite | Proves |
|---|---|---|
| Unit | `test_tick_engine.py`, `test_event_queue.py` | state transitions, deadline cascade, degraded fallback, seed reproducibility; ordering key, dedup, late events roll to `tick+1`, backpressure |
| Unit | `test_activation_scheduler.py`, `test_batcher.py` | `ACTIVE`/`ROUTINE`/`ASLEEP` transitions, `next_think_tick`/`action_budget` propagation, budget cut defers deterministically, anti-starvation within `max_silence_ticks`; batch membership sorted by `agent_id`, `request_id` mapping, partial-failure fan-out, `batch_id` reproducible |
| Unit | `test_validators.py`, `test_context_builder.py` | every `ErrorCode` reachable, JSON Pointer accuracy, Cypher payload rejected; budget never exceeded, truncation keeps freshest facts |
| Unit | `test_gatekeeper.py` (fake repo) | one tx per turn, stale-version abort, outbox in-tx, lease enforcement + expiry, no generic execute, `TRUTH_FACT` rejected for `actor=SYSTEM_1` |
| Concurrency | `test_concurrency_races.py`, `test_conflict_policies.py` | one winner for task/item claims (`E_TASK_TAKEN`/`E_ITEM_TAKEN`), `KNOWS` delta merges commute, `LOCATED_IN` LWW only with a matching `expected_version`, deadlock-free lock ordering under `asyncio.gather` of overlapping turns, `conflicts_total` matches the decision table (§4.5) |
| Determinism | `test_deterministic_schedule.py`, `test_batch_order_determinism.py` | orchestrator deterministic given world state + events + seed; agent decisions sampled (outside the replay/mock profile a run is reproducible from the recorded decision log, not from the seed alone); in the replay/mock profile with the recorded decision log ⇒ identical activation plan, turn order, batch ids, `DispatchCommand` sequence; `batched(tick) == serial(tick)` for the same scripted model; shuffled input order ⇒ identical output order |
| Contract / API | `test_contracts.py`, `test_api_*.py` (`ASGITransport`) | golden examples round-trip, schema↔GBNF hash match, `extra="forbid"`, `schema_version` everywhere; status codes, RFC 7807 shape, idempotent replay, `409`, paging, WS resume |
| Integration / Chaos | `test_neo4j_integration.py` (testcontainers Neo4j 5), `test_chaos.py` | real Cypher, constraints, rollback on injected failure, replay after kill; inference timeout/hang, truncated JSON, 500s, DB down mid-commit, kill between COMMIT and DISPATCH |
| Perf | `test_bench_ttft.py` (`-m slow`) | `p95 ttft_ms ≤ 1500` on reference hardware, CSV for the thesis |
| Load | `test_scale_smoke.py` (`-m slow`) | synthetic 1000-agent village (`fixtures/gen_world.py --agents 1000`), `scale.profile=village`, fake batch inference with 1.5 s latency: activation selectivity ≤ 15 %, `calls/tick ≤ 160`, p95 tick wall ≤ 30 s, `consistency_violations == 0`, 20 passes complete without OOM or budget breach |

Fakes: `FakeGraphRepository` (dict graph, records call order, can raise `TransientError`), `FakeInferenceClient` (scripted: valid / malformed / unknown-id / timeout / cypher-leak), `FakeBatchInferenceClient` (per-item latency, partial failure, out-of-order completion), `ManualClock`, `RecordingAdapter` (captures `DispatchCommand`s), `SyntheticWorld(agents=N)` (deterministic graph generator: 1 town, 20 locations, 40 objects). CI default `-m "not slow"`; no network access.

| Scenario | Attempts | Status | degraded | Commands | Key code |
|---|---|---|---|---|---|
| Happy path / one retry after unknown id | 1,1 / 1,2 | COMMIT | false | 2 | — / `E_REF_UNKNOWN_NODE` @1 |
| Both fail 3× | 3,3 | COMMIT | **true** | 2 × WAIT | last code in `fallback_reason` |
| Inference timeout / malformed JSON ×3 / Cypher leak | 2 / 3 / 1 | COMMIT | false / true | 2 / WAIT | `E_INFERENCE_TIMEOUT` / `E_JSON_PARSE` / `E_CYPHER_LEAK` |
| Stale snapshot / Neo4j down at COMMIT | — | FAILED (paused after 3) | — | 0 | `E_STALE_SNAPSHOT` / `E_COMMIT_TIMEOUT` |
| Repeated `Idempotency-Key` / kill after COMMIT | replayed exactly once | COMMIT | false | 1 | — |
| Two agents claim one task / one item | 1, 2 | COMMIT | false | 2 | `E_TASK_TAKEN` / `E_ITEM_TAKEN` (loser regenerates) |
| Batch item times out / shuffled ids; budget exhausted (1000-agent plan) | 1, 2 / — | COMMIT | false / true | 2 / deferred + WAIT | `E_BATCH_TIMEOUT` / `E_BATCH_MALFORMED`; `deferred_turns_total > 0` |

Acceptance criteria: (1) 50-tick tavern scenario runs headless with zero intervention and `consistency_violations == 0`; (2) no write path outside `TransactionGatekeeper` (reflection test + `rg` CI guard); (3) `schema_version` enforced on every cross-boundary model; (4) `p95 ttft_ms ≤ 1500` for System 1 on reference hardware (`WN_01`); (5) `context_tokens ≤ 2048` on every turn, asserted in tests and at runtime (`WN_04`); (6) replaying a tick from `TickReport.rng_seed` reproduces agent order, batch ids and identical `DispatchCommand` payloads; (7) a kill at any stage leaves no partial tick and resumes at `last_committed_tick + 1`; (8) two concurrent conflicting turns always resolve by the §4.5 policy — exactly one winner, no lost `KNOWS` delta, no duplicate open `LOCATED_IN` (AC-DL-05 parity); (9) `batched(tick)` equals `serial(tick)` byte-for-byte on scripted inference; (10) 1000-agent synthetic load: `ACTIVE` ratio ≤ 15 %, `calls/tick ≤ 160`, p95 tick ≤ 30 s, zero invariant violations, zero `E_TRUTH_FACT_FORBIDDEN` bypasses (`WN_02`/`WN_05` profile stays 4-bit, fully offline); (11) swapping a role between local and remote is a config change only, and `replay`/`bench` refuse `provider: remote`; a missing structured-output capability fails fast instead of silently dropping the grammar.

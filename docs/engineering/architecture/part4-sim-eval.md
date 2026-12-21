Scope of this part: the environment adapter contract, the reference scenario, the headless CLI, scale & concurrency validation, testing/CI, the benchmark protocol, the `ConsistencyChecker` and delivery. The system is **headless-first**: the deliverable is a Python library + `socius` CLI plus a reference adapter; the world and any UI belong to the integrator. Requirement ids used here (canonical table in the master plan §2): **WN_01** TTFT ≤ 1500 ms, **WN_02** 4-bit / VRAM budget, **WN_03** retrieval precision vs vector RAG (no false matches), **WN_04** context budget, **WN_05** fully local stack; **WF_01** gatekeeper writes, **WF_02** GraphRAG injection, **WF_03** JSON-Schema validation, **WF_04** Cypher ego-subgraph query, **WF_05** REST/WS API, **WF_06** profile initialization. `WF_07` (LoRA adapters) is deferred to future work (see 4.7) and is not an acceptance criterion.

### 4.1 Environment adapter layer (`BaseEnvironmentAdapter`)
The adapter is the **only** seam between the deterministic orchestrator and any external world. It carries no LLM, no Cypher and no validation logic: it converts environment observations into `Observation` records, and validated `WorldCommand` records back into engine mutations. The graph (`GraphRepository`) remains SSoT; the adapter owns *physical* state only. This keeps the orchestrator testable with `NullAdapter` and reduces Unity/Phaser integration to a thin transport shim.

#### 4.1.1 Design rules
- **Tick = atomic transaction.** `apply_actions` either applies **all** commands for the tick or raises before mutating anything; adapters validate the batch, then commit.
- **Pull-based, one-way.** The adapter never calls back into the orchestrator; it only answers. No wall-clock semantics: `tick: int` is the only time axis, so adapters must not read `datetime.now()`.
- **Deterministic iteration.** Agents returned sorted by `agent_id`, events by `(tick, event_id)`, so serialized context is byte-stable.
- **Explicit capabilities, loud failure.** Unsupported features raise `CapabilityError` at startup — never silent degradation; retry/backoff policy belongs to `TickEngine`, not the adapter.

#### 4.1.2 Contract
```python
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol, runtime_checkable

Tick, AgentId, LocationId = int, str, str
ActionType = Literal["MOVE", "SPEAK", "TRADE", "WORK", "WAIT", "OBSERVE",
                     "ASSIGN_TASK", "COMPLETE_TASK"]
@dataclass(frozen=True, slots=True)
class Observation:                            # pre-filtered percept, one agent, one tick
    tick: Tick
    agent_id: AgentId
    location_id: LocationId | None
    percepts: tuple[str, ...]                 # human-readable, already filtered
    visible_agents: tuple[AgentId, ...]
    events: tuple[str, ...] = ()              # event_ids affecting this agent
    meta: Mapping[str, Any] = field(default_factory=dict)
@dataclass(frozen=True, slots=True)
class WorldCommand:                           # engine-facing; never LLM-authored directly
    tick: Tick
    agent_id: AgentId
    action_type: ActionType
    target_id: str | None = None
    payload: Mapping[str, Any] = field(default_factory=dict)
    correlation_id: str = ""                  # Decision.id for trace join
    idempotency_key: str = ""                 # sha256(tick|agent|decision_id|seq)
@dataclass(frozen=True, slots=True)
class WorldSnapshot:
    tick: Tick
    agents: Mapping[AgentId, Mapping[str, Any]]
    locations: Mapping[LocationId, Mapping[str, Any]]
    edges: tuple[tuple[str, str, str, Mapping[str, Any]], ...]  # (src, rel, dst, props)
    checksum: str                             # sha256 of canonical JSON; determinism evidence
@dataclass(frozen=True, slots=True)
class AdapterCapabilities:
    supports_partial_observation: bool = True
    supports_external_events: bool = True
    supports_world_snapshot: bool = True
    supports_rollback: bool = False
    supports_async_apply: bool = False
    deterministic_ordering: bool = True
    max_agents: int | None = None
class AdapterError(Exception): ...
class AdapterNotInitialized(AdapterError): ...
class AlreadyInitialized(AdapterError): ...
class UnknownAgentError(AdapterError): ...
class StaleTickError(AdapterError): ...       # tick <= last_applied
class CommandRejected(AdapterError): ...      # semantic refusal by engine
class CapabilityError(AdapterError): ...
class SnapshotUnavailable(AdapterError): ...
@runtime_checkable
class BaseEnvironmentAdapter(Protocol):
    """`AbstractEnvironmentAdapter` (ABC) supplies the shared idempotency ledger,
    tick monotonicity guard and default no-op `on_tick_end`/`drain_external_events`."""
    @property
    def capabilities(self) -> AdapterCapabilities: ...
    async def initialize_world(self, world: Mapping[str, Any], *, seed: int) -> WorldSnapshot: ...
    async def get_observations(self, tick: Tick, *,
                               agent_ids: Sequence[AgentId] | None = None) -> Sequence[Observation]: ...
    async def apply_actions(self, tick: Tick, commands: Sequence[WorldCommand]) -> Sequence[str]: ...
    async def get_world_snapshot(self) -> WorldSnapshot: ...
    async def on_tick_end(self, tick: Tick, *, committed: Sequence[WorldCommand]) -> None: ...
    async def drain_external_events(self, tick: Tick) -> Sequence[Mapping[str, Any]]: ...
    async def close(self) -> None: ...
```

All methods are `async` even when the implementation is synchronous: the tick loop must never block the event loop or the outbox dispatcher (WF_05), and sync-only signatures would force `asyncio.to_thread` at every call site, corrupting latency accounting for WN_01. Sync adapters simply `return` from an `async def`. `max_agents` exists so the loader can reject a 1000-agent world on adapters that cannot scale (4.5).

#### 4.1.3 Error semantics
| Exception | Raised when | TickEngine reaction |
|---|---|---|
| `AlreadyInitialized`, `AdapterNotInitialized` | second init, or any call before `initialize_world` | abort run, exit `3` |
| `UnknownAgentError` | observation/command references agent absent from world | abort run, consistency report `fatal` |
| `StaleTickError` | `tick <= last_applied_tick` | abort run; indicates clock bug, never retried |
| `CommandRejected` | engine refuses a semantically legal command | mark decision `rejected`, continue tick |
| `CapabilityError` | feature flag is `False` | abort at startup, not mid-run |
| `SnapshotUnavailable` | `get_world_snapshot` unsupported | `--out` skips snapshot, warning |

Guarantees the adapter must provide: (1) no partial writes — validate the entire batch, then apply; (2) idempotency — replaying the same `idempotency_key` is a no-op returning the original command id; (3) mutations are visible to `get_observations` only for ticks `> applied_tick`; (4) `get_world_snapshot()` is side-effect free and canonicalizable; (5) `apply_actions` is safe under concurrent callers (the ABC serialises via its ledger, but the implementation must not hold state that breaks on retry).

#### 4.1.4 Built-in adapters
```python
class NullAdapter(AbstractEnvironmentAdapter):
    """No-op world: one location, unlimited agents, no external events.
    Used by unit tests and by api/ when only GraphRAG is exercised."""
    capabilities = AdapterCapabilities(supports_world_snapshot=False, supports_external_events=False)
    # initialize_world returns an empty snapshot; apply_actions validates tick then returns ids.

class ScriptedAdapter(AbstractEnvironmentAdapter):
    """Reference world loaded from YAML: 3-agent demo (4.2) or a generated village (4.5)."""
    def __init__(self, script: ScenarioScript, *, rng: random.Random) -> None: ...
```

`ScriptedAdapter` loads `scenarios/demo.yaml` **or** a `scenarios/generated/*.yaml` from `socius gen-world`, holds `dict[AgentId, AgentState]` and `dict[LocationId, LocationState]`, and injects external events at declared ticks. Routine (non-cognitive) agents are driven by deterministic state machines inside this adapter, so a 1000-agent village needs no extra process. It is the reference implementation used to validate the conformance suite in `tests/contract/test_adapter_contract.py`.

#### 4.1.5 Third-party engine integration
Unity/Phaser keep their own transform/physics state; the adapter is a **bridge**, not a reimplementation. Recommended shape: JSON-RPC 2.0 over WebSocket, one request per orchestrator call, engine is the server.

| Protocol method | Wire method | Payload |
|---|---|---|
| `initialize_world` | `world.init` | `{seed, entities[], locations[]}` |
| `get_observations` | `world.observe` | `{tick, agent_ids[]}` |
| `apply_actions` | `world.apply` | `{tick, commands[{idempotency_key,...}]}` |
| `get_world_snapshot` | `world.snapshot` | `{tick}` |
| `on_tick_end` | `world.tick_end` | `{tick, committed[]}` |
| `drain_external_events` | `world.events` | `{tick}` |

```python
class WebSocketBridgeAdapter(AbstractEnvironmentAdapter):
    def __init__(self, url: str, *, capabilities: AdapterCapabilities,
                 timeout_s: float = 5.0) -> None: ...
    async def _rpc(self, method: str, params: Mapping[str, Any]) -> Any:
        # request_id = f"{tick}:{method}:{seq}" -> deterministic logs; timeout -> AdapterError
        ...
```

A Unity `WorldBridge : MonoBehaviour` deserializes commands into an `ActionQueue`, drains it in `FixedUpdate` with a pinned `Time.fixedDeltaTime`/`targetFrameRate`, and must not let physics introduce nondeterminism; Phaser registers the same six handlers over `ws` in Node. Both return `world.snapshot` in the canonical edge-tuple shape so `checksum` is comparable across engines — the practical test of WN_03 (deterministic path parsing, no fuzzy matching).

### 4.2 Demo scenario specification (`scenarios/demo.yaml`)
**World.** Two locations — `Karczma` (tavern) and `Rynek` (market) — connected bidirectionally by `PATH_TO` with `traversal_cost: 1`. Three agents:

| Agent | Home | Traits | Initial task | Starting facts |
|---|---|---|---|---|
| `kael` | Karczma | `brave=0.8, trust=0.5, coin=12` | `T1: find who stole the ledger` | `knows(barris)`, `ledger_missing=true` |
| `barris` | Karczma | `cautious=0.7, coin=40` | `T2: keep the tavern open` | `knows(kael, trust=0.6)`, `knows(marta, trust=0.3)` |
| `marta` | Rynek | `greedy=0.6, coin=85` | `T3: sell the silver scales` | `knows(barris, trust=0.2)`, `owes(barris, 20)` |

Initial edges: `(:Agent)-[:LOCATED_IN]->(:Location)` ×3, `(:Agent)-[:KNOWS {trust}]->(:Agent)` ×3 (directed, asymmetric), `(:Agent)-[:ASSIGNED_TO {status:"open"}]->(:Task)` ×3, `(:Task)-[:REQUIRES]->(:Location)` for `T2`. Six `Fact` nodes with `asserted_at_tick=0`, `source="world_seed"`.

**Scripted external events** (injected by `ScriptedAdapter.drain_external_events`):

| Tick | Event | Visible to | Graph consequence (via Gatekeeper) |
|---|---|---|---|
| 10 | `rumor_ledger` — a traveller says Marta pawned the ledger | Karczma occupants | `(:Fact {id:"F_rumor"})-[:ABOUT]->(:Agent marta)`, `(:Agent kael)-[:KNOWS_ABOUT {confidence:0.4}]->(F_rumor)` |
| 20 | `debt_due` — Barris calls in Marta's debt | Rynek + Karczma | `(:Agent barris)-[:DEMANDS {amount:20, due_tick:20}]->(:Agent marta)` |
| 30 | `market_fire` — Rynek becomes `state="closed"` for 5 ticks | global | `(:Location rynek).state="closed"`, `(:Fact F_fire)` |
| 40 | `ledger_found` — ledger reappears in Karczma cellar | Karczma | `F_rumor` gets `status="refuted"`, `F_ledger_found` asserted |

**Determinism requirements (all enforced by `tests/e2e/test_determinism.py`):**

1. Single `seed` fans out into named substreams: `rng = numpy.random.default_rng(seed)`; `scenario_rng`, `tiebreak_rng` derived via `SeedSequence(seed).spawn(2)`. Never use global `random`.
2. Agent iteration order = `sorted(agent_id)`; commands within a tick ordered by `(agent_id, sequence)`.
3. Retrieval queries end with `ORDER BY n.id` (Neo4j does not guarantee row order) — a hard requirement for WN_03.
4. Inference: `temperature=0`, `top_k=1`, `seed` forwarded to llama.cpp, `cache_prompt=false` in benchmark mode.
5. JSON serialization: `sort_keys=True`, `ensure_ascii=False`, fixed `separators`; floats formatted via `repr`.
6. No `datetime.now()`, no `time.time()` in decision paths (enforced by a ruff `flake8-banned-api`-style custom check / `grep` gate in CI).
7. Timeouts are recorded but never change outcomes: retries use fixed `max_retries=2` with recorded attempts.
8. `PYTHONHASHSEED=0`, `TZ=UTC`, `LC_ALL=C.UTF-8` in `pytest` and Docker — in the replay/mock profile, replaying the recorded decision log must reproduce a byte-identical snapshot `checksum` (golden-trace assertion). Outside that profile agent decisions are sampled, so a run is reproducible from its recorded decision log, not from the seed alone; the orchestrator itself is deterministic given world state, events and seed.
9. **Batch invariance**: batch composition is `sorted(agent_id)` and `batch_size` is recorded; a run at `--batch-size 1` and at `--batch-size 16` must yield the identical decision sequence and checksum (`tests/e2e/test_batch_invariance.py`). Server-side KV reuse is disabled in benchmark mode.

**Expected emergent behaviours and thesis evidence.** (a) *Memory continuity*: at tick 12 Kael's prompt contains `F_rumor` only because it was written to the graph at tick 10 — no conversation buffer survives between ticks. (b) *Grounding*: at tick 20 Marta cannot claim "I owe nothing" without the `SemanticValidator` flagging contradiction with `DEMANDS`. (c) *Task lifecycle*: `T1` transitions `open → in_progress → done` in the graph, and the transition is attributable to a specific `Decision.id`. (d) *Corruption resistance*: at least one scripted adversarial decision at tick 33 (fixture-injected) attempts `MOVE` for a non-existent agent and is blocked with `graph_corruption_attempts_blocked += 1`. (e) *Bounded context*: context tokens stay under `max_context_tokens=1200` for every turn, versus a growing full-context baseline (WN_04/WN_03 evidence). This scenario is also the **reference environment**: the primary validation evidence is its CLI log, `report.md`, `trace.jsonl` replayed through `socius view`, and `consistency.json` — not a GUI (4.4).

### 4.3 Headless runner and CLI
```shell
socius init-world --scenario demo --seed 42 --reset
socius gen-world --agents 1000 --seed 42 --cognitive-ratio 0.05 --out scenarios/generated/village-42.yaml
socius run --scenario demo --ticks 50 --seed 42 --model sys1 \
           --out traces/ --adapter scripted --fail-on-inconsistency \
           --max-ttft-ms 1500 --json
socius run --profile scale --agents 1000 --ticks 100 --seed 42 --model sys1 \
           --activation selective --cognitive-budget 160 --batch-size 16 --out traces/scale-42
socius conflict-test --suite all --seed 42 --repeat 20 --out traces/conflict-42 --json
socius view traces/demo-42/trace.jsonl --tui          # terminal trace viewer (reference UI)
socius replay traces/demo-42/trace.jsonl --verify-checksums
socius consistency-check --run traces/demo-42/run.meta.json --rules all --llm-judge
socius bench --scenarios demo,scale-200 --configs graphrag,vector,full --seeds 1,2,3,4,5 --out benchmarks/results
```

| Flag | Default | Meaning |
|---|---|---|
| `--ticks` / `--passes` | `50` | hard stop; engine never runs past it (`--passes` is an alias used by load profiles) |
| `--seed` | `42` | single source of RNG + inference seed |
| `--model` | `sys1` | alias → `config/models.toml` (base URL, grammar, adapter path) |
| `--adapter` | `scripted` | `scripted`, `null`, `ws://…` |
| `--profile` | `demo` | `demo`, `ci-mock`, `scale-50`, `scale-200`, `scale` (= 1000 agents), `stress` (4.5.3); sets agents/ticks/batch defaults |
| `--agents`, `--cognitive-ratio`, `--cognitive-budget` | `3`, `1.0`, `160` | world size, fraction of the population allowed a cognitive turn, per-tick LLM turn cap |
| `--activation` | `all` | `all` (demo) or `selective` (scale): routine state machines + scored activation (4.5.2) |
| `--batch-size` | `1` | prompts coalesced per inference request; recorded in `run.meta.json` |
| `--out` | `traces/` | artifact directory, created if missing; `--json` also prints a machine-readable summary (CI) |
| `--fail-on-inconsistency` | `false` | non-zero exit if any `ConsistencyChecker` rule of severity `error` fires |
| `--max-ttft-ms` | `1500` | fail (exit `6`) if p95 TTFT exceeds threshold (WN_01 gate) |
| `--max-context-tokens` | `1200` | abort turn on `context_budget_exceeded` |

**Artifacts** written under `--out/<scenario>-<seed>/`:

| File | Format | Content |
|---|---|---|
| `trace.jsonl` | one JSON object per line | `tick_started`, `stage`, `retrieval`, `prompt_built` (context ids), `decision`, `validation_failed`, `committed`, `tick_finished` |
| `report.md` | Markdown | per-tick table: agent, action, latency, tokens, validation result |
| `snapshot.json` | canonical JSON | final `WorldSnapshot` with `checksum` |
| `metrics.json`, `consistency.json`, `concurrency.json`, `run.meta.json` | JSON | TTFT p50/p95, tokens/turn, batch fill, queue wait, degraded turns, failures, blocked attempts; checker report (4.8); conflict-suite report; git SHA, model hash, seed, batch size, agents, versions, hardware |

Trace line (stable key order, no floats in ids):
```json
{"v":1,"type":"decision","tick":12,"agent_id":"kael","decision_id":"d-12-kael-0","task_id":"T1",
 "action":{"type":"MOVE","target_id":"rynek"},"raw_hash":"sha256:…","attempt":1,"ttft_ms":412,
 "queue_wait_ms":0,"batch_id":"b-12-0","batch_size":1,"tokens_in":1180,"tokens_out":64,
 "validation":{"grammar":"ok","semantic":"ok"}}
```

`socius view` is a `rich`/Textual TUI over `trace.jsonl` (tick lane per agent, decision JSON, context-vs-output diff, metrics sparkline) and reads nothing but the trace, so it works offline and in CI logs. `replay` re-emits the trace through the same reducer without touching Neo4j or the model, and `--verify-checksums` recomputes each `snapshot` checksum. Exit codes: `0` success, `2` usage, `3` adapter/world error, `4` schema/grammar budget exhausted, `5` inconsistency with `--fail-on-inconsistency`, `6` TTFT threshold exceeded, `7` unhandled internal error (traceback to stderr, trace preserved for post-mortem), `8` concurrency assertion failed (`conflict-test` or a race in the run).

### 4.4 Optional reference viewer (stretch goal)
**Status: optional, demonstration-only — not a thesis deliverable.** The thesis' „wizualne środowisko testowe" requirement is satisfied by (a) the reference adapter (`ScriptedAdapter` + `socius gen-world`) as the environment, (b) the terminal trace viewer `socius view` (tick timeline, decision JSON, injected-context vs output diff, metrics) and (c) the CLI artifacts `report.md` / `trace.jsonl` / `consistency.json` / `concurrency.json`. A browser viewer is built only if weeks 8–10 leave slack; it *demonstrates* the claims of WF_02/WF_03/WF_05, it does not constitute evidence for them, and no acceptance criterion or milestone depends on it.

**Scope** (if built). An observer-only inspector over the trace: it filters and explains, it is not a game client, world editor or prompt IDE. Only mutation: `POST /api/v1/runs/{id}/step` advances one tick while paused. **Non-goals.** No 3D, asset pipeline, multi-user auth, fact editing, mobile layout, offline mode, or arbitrary Cypher console (named read-only queries only). Reuse part 2's `/v1/ws/events` transport — no second event schema.

| Screen | Content | Backing endpoint / event |
|---|---|---|
| **Graph** | pure render of the snapshot: nodes by label (`Agent` circle, `Location` rect) and edges by type (`LOCATED_IN` solid, `KNOWS` labelled+weighted, `KNOWS_ABOUT` dashed) — no client-side inference; `cose` layout with pinned locations | `GET /api/v1/runs/{id}/graph?tick=` or `committed` |
| **Timeline** | horizontal tick strip, one lane per agent, coloured blocks per action type, badges for retries/violations/activation reason; scrub to tick *t* fetches the snapshot | `GET /api/v1/runs/{id}/ticks` |
| **Decision JSON** | split pane: **left** = exact injected context (system prompt + serialized subgraph), **right** = raw model output + parsed `Decision`; diff of `raw` vs `validated`; grammar/semantic verdicts | `GET /api/v1/runs/{id}/decisions/{decision_id}` |
| **Metrics** | TTFT series with the `1500 ms` reference line, tokens in/out, context-token growth, batch fill, queue wait, consistency findings | `GET /api/v1/runs/{id}/metrics` |

**WebSocket protocol** (retained, optional; `/ws/runs/{id}`, JSON, server → client; client may send `{type:"subscribe", ticks:[…]}`). Because it mirrors part 2's `TickReport`, the optional viewer needs no new backend concept:

```ts
type TickStarted   = { type: "tick_started";   run_id: string; tick: number; agents: string[] };
type StageEvt      = { type: "stage"; tick: number; agent_id: string; duration_ms: number;
                       stage: "observe"|"retrieve"|"build_context"|"infer"|"validate"|"commit" };
type DecisionEvt   = { type: "decision"; tick: number; agent_id: string; decision: Decision; raw_hash: string;
                       ttft_ms: number; queue_wait_ms: number; batch_id: string; tokens_in: number; tokens_out: number };
type ValidationEvt = { type: "validation_failed"; tick: number; agent_id: string; decision_id: string;
                       layer: "grammar"|"semantic"|"schema"; errors: string[]; attempt: number };
type CommittedEvt  = { type: "committed"; tick: number; commands: WorldCommand[]; delta: GraphDelta };
type TickFinished  = { type: "tick_finished"; tick: number; checksum: string; metrics: TickMetrics };
```

`GraphDelta = { nodes_added, nodes_updated, edges_added, edges_removed }` so the canvas patches instead of re-laying out. Client state is one `useReducer` over this union; `socius replay` feeds the same reducer from JSONL, which is why the TUI, replay and (optional) browser canvas cannot diverge. Reconnect: exponential backoff (0.5→8 s, jitter) with `resume_from_tick`; a dropped WS degrades to polling `/ticks?after=` every 2 s. Accessibility: keyboard timeline control, `aria-live` on the tick counter, Okabe–Ito palette with redundant icons, contrast ≥ 4.5:1, explicit empty/error states.

**Effort: 4 days maximum, whole thing deletable** — V1 scaffold + trace loader + shared event schema 0.5 d, V2 graph + timeline + delta patching 1.5 d, V3 decision viewer 1 d, V4 metrics/a11y/Playwright `@smoke` 1 d. If V1–V4 are not built, the `socius view` TUI and `report.md` cover the same four views at ~1 % of the cost, and the thesis figures use a terminal capture plus the trace excerpt, clearly labelled as such.

### 4.5 Scale & concurrency validation
Zero-player village simulation: up to **1000 agents**, several actions per pass, ~1.5 s per LLM action. Naively that is `1000 × 2 × 100 = 200 000` actions ≈ 83 h of wall clock, so the engine must (i) activate only a small cognitive subset per tick, (ii) batch inference, and (iii) keep routine behaviour in deterministic code. Both properties are measured here; races on shared graph state are tested, not assumed.

#### 4.5.1 Synthetic 1000-agent world generator
`socius gen-world --agents N --seed S --profile village` emits a scenario YAML + a bulk `LOAD CSV` seed:
- **Topology**: 40 `Location` nodes (market, tavern, mill, well, temple, gate, 20 homesteads) with a `PATH_TO` ring-plus-lattice (mean degree 3.5, diameter 6) and `traversal_cost`.
- **Population + cognitive subset**: agents get `routine ∈ {farmer, baker, smith, guard, trader, elder, child}` and `home`; a **deterministic routine state machine** per role (`simulation/routines.py`: `SLEEP → WORK → HAUL → SOCIALISE → IDLE`) with tick-phase offsets, no LLM. `--cognitive-ratio 0.05` → 50 of 1000 are cognitive every tick; any agent is additionally promoted for the tick it is triggered (spoke to, dispute, stranger, global event, task deadline).
- **Belief graph**: 3–6 seed facts per agent, 1–3 tasks, `KNOWS` with trust sampled from role priors; ~4 k `Fact`, ~2.5 k `Task`, ~12 k edges at N=1000 (matches part 1's ≥10 k node / 50 k edge performance target).
- **Determinism**: `SeedSequence(seed).spawn(6)` — layout, traits, tasks, facts, routine jitter, activation. `village-50` / `village-200` are committed under `tests/fixtures/scale/` as golden worlds; N=1000 is generated at run time (repo size) and its checksum is recorded in `run.meta.json` and asserted on replay.

#### 4.5.2 Selective activation and batching
- `orchestrator/activation.py`: `score = trigger(5) > task_deadline(3) > co_location_dialogue(2) > periodic_replan(1)`; keep the top `--cognitive-budget` agents per tick, tie-broken by `(−score, agent_id)`; the decision and its reason go into the trace (`activation: {score, reason}`), so "why did this agent think" is answerable.
- Non-activated agents execute their routine transition (sub-millisecond) but still write **only** through the gatekeeper, so SSoT invariants hold identically for both paths.
- `inference/batching.py`: coalesces all activated contexts of a tick into `ceil(n/batch_size)` requests (llama.cpp `-np` with continuous batching; vLLM `guided_json` in the optional `batch` compose profile). Batch composition is sorted by `agent_id` and logged, which is what makes `test_batch_invariance` meaningful. **Degraded path**: queue wait > `max_queue_wait_ms` (default 8000) or budget exhausted → the agent takes a routine `WAIT`/continuation action and the turn is counted in `degraded_turns`; it is never silently dropped, and `--fail-on-degraded` turns any degraded turn into exit `6`.

#### 4.5.3 Load profiles (`scenarios/profiles.yaml`)

| Profile | Agents | Cognitive/pass | Batch | Passes | Model | Wall-clock budget | Purpose |
|---|---|---|---|---|---|---|---|
| `ci-mock` | 50 | 100 % | 8 | 10 | mock | < 60 s | CI determinism + concurrency smoke |
| `demo` | 3 | 3 | 1 | 50 | `sys1` | < 5 min | thesis demo, full trace |
| `scale-50` | 50 | 50 (100 %) | 16 | 100 | `sys1` | ≤ 15 min | no-activation control |
| `scale-200` | 200 | 40 (20 %) | 16 | 100 | `sys1` | ≤ 20 min | main scale datapoint |
| `scale` | 1000 | 50–150 (5–15 %, budget 160) | 16 | 100 | `sys1` | ≤ 30 min | headline scale claim |
| `stress` | 200 | 40 + 5 % churn | 16 | 200 | `sys1` | ≤ 45 min | stability, consistency under churn |

#### 4.5.4 Metrics emitted by every scale run
| Metric | Definition | Instrument |
|---|---|---|
| `agents_per_s` | applied agent actions ÷ wall clock | `TickEngine` |
| `cognitive_turns_per_pass` | turns that reached inference | trace `decision` count |
| `llm_calls_per_tick` | inference requests (post-batching) | batching client |
| `batch_fill` / `batch_efficiency` | mean batch size ÷ max; `1 − batch_p95 ÷ (n × single_p50)` | batching client |
| `tick_wall_ms` p50/p95 | freeze→commit, per tick | timing spans |
| `ttft_ms` p50/p95 | request send → first token, per turn (WN_01) | `InferenceClient` |
| `queue_wait_ms` p50/p95 | activation → request admitted | batching client |
| `degraded_turns`, `degraded_ratio`, `fallback_total{code}` | routine fallback ÷ turns | `TickEngine` |
| `false_match_rate` | injected context items not reachable from the ego-subgraph/KNOWS_ABOUT closure ÷ injected items (WN_03) | trace `prompt_built` + retriever |
| `peak_vram_mb`, `peak_rss_mb` | `nvidia-smi` sampling / `psutil` (WN_02) | host probe |
| `blocked_writes`, `consistency_findings_per_1k_turns` | gatekeeper + checker | 4.8 |

#### 4.5.5 Concurrency and conflict scenario tests (`tests/concurrency/`)
Every test runs against a real Neo4j container, is repeated (`--repeat 20`, plus `hypothesis` interleavings at the port boundary), asserts the final `ConsistencyChecker` returns 0 errors and a byte-identical graph checksum for the serialized interleaving, and is also runnable as a scripted report via `socius conflict-test --suite all` (writes `concurrency.json`).

| Test | Setup | Invariant / expected outcome |
|---|---|---|
| `test_two_agents_claim_same_task` | two turns in the same tick `ASSIGN_TASK` on `T1` | exactly one `:ASSIGNED_TO{status:"in_progress"}`; loser gets `E_TASK_ALREADY_CLAIMED`, retried with fresh context (≤ 1 retry) or falls back to `WAIT`; `graph_version` +1 only |
| `test_simultaneous_trust_update` | two `SPEAK_TO` in one tick update `KNOWS{trust}` from 0.6 | both deltas applied in `(agent_id)` commit order; `version` increments twice; final trust equals the serialized replay value; no lost update |
| `test_duplicate_event` | same `event_id` posted twice + retried turn with the same `Idempotency-Key` | one `EventConsumed`, one mutation set, second response `{duplicate:true}`, graph checksum unchanged |
| `test_stale_version_write` | commit with `expected_version` behind the current graph | `E_STALE_SNAPSHOT`, transaction rolled back, turn re-reads once and retries; zero partial writes |
| `test_db_restart_mid_tick` | kill Neo4j between the read and `COMMIT`, restart container | open tx rolled back; run resumes from `last_committed_tick + 1`; no `TurnAudit` for the failed tick; no duplicate dispatch (outbox) |
| `test_crash_between_commit_and_dispatch` | SIGKILL after `COMMIT`, before dispatch | outbox `PENDING` replayed; adapter dedups on `dispatch_key`; exactly one applied command |

#### 4.5.6 Acceptance thresholds and how they appear in thesis ch. 5

| Req. | Threshold enforced by `socius run --profile scale-*` / `conflict-test` | Where reported |
|---|---|---|
| WF_01 | 0 lost updates, 0 duplicate commits, 0 partial ticks over 20 repeats × 7 scenarios | ch. 5.3 table: concurrency matrix (test × repeats × PASS) |
| WF_02/WF_04 | 0 `visibility_leak`, 0 `belief_truth_divergence` fatal findings at run end | ch. 5.3 integrity audit table |
| WN_01 | `ttft_ms` p95 ≤ 1500 ms per turn at `batch_size ≤ 16` | ch. 5.2 latency table + TTFT CDF |
| WN_02 | peak VRAM ≤ 20 GB with 4-bit weights + batch 16 (24 GB card) | ch. 5.2 hardware table |
| WN_03 | `false_match_rate ≤ 5 %` vs measured vector baseline (same token budget) | ch. 5.4 comparison table |
| WN_04 | `context_tokens ≤ 1200` on every turn of the 1000-agent run | ch. 5.4 context-growth figure |
| WN_05 | run completes with the network namespace isolated (`unshare -n`), zero egress | ch. 5.6 deployment section |
| Scale | `scale` × 100 passes unattended within 30 min (GPU profile); CPU profile documented as an explicit deviation | ch. 5.5 throughput table + figure |

Reporting rule: every scale claim is stated as *(agents, activation ratio, batch size, hardware) → agents/s ± CI and p95 tick*, never as a bare number. The concurrency matrix and the throughput table are the two ch. 5 artefacts that carry WF_01 and the scale argument.

#### 4.5.7 Capacity planning (planning numbers — measure and record actuals)
| Hardware | Model (4-bit) | `batch_size` | ctx | KV cache | Peak VRAM | Batch p95 | Cognitive turns/s | 1000 agents × 100 passes |
|---|---|---|---|---|---|---|---|---|
| 24 GB (4090/3090) | 7–8 B Q4_K_M | 16 | 1600 | ~3.3 GB | ~11 GB | ~2.0 s | ~8 | ~15–20 min |
| 24 GB | 7–8 B Q4_K_M | 32 | 1200 | ~5.0 GB | ~14 GB | ~2.6 s | ~12 | ~12–18 min |
| 16 GB (4060 Ti) | 7 B Q4_K_M | 8 | 1200 | ~1.3 GB | ~8 GB | ~2.4 s | ~3 | ~40–60 min |
| 32 GB RAM, no GPU | 3 B Q4_K_M | 1 | 500 | — | — | ~6 s | ~0.17 | 3–8 h (WN_01 deviation) |
| 2 × 24 GB | S1 batch 16 + S2 8 B | 16 | 1600 | — | ~11 + ~10 GB | ~2.0 s | ~8 | ~15–20 min, System 2 concurrent |

Non-LLM cost is small but not free: 2000 routine actions/tick at ~1 ms + batched Cypher writes ≈ 1–3 s per pass at N=1000, i.e. it overlaps with the LLM batches rather than adding to them. A second GPU (or the same one after the tick) lets System 2 reflections run without widening the tick.

### 4.6 Testing strategy
Pyramid: ~60 % unit (pure domain, validators, retriever query builders), ~20 % integration (Neo4j via testcontainers, FastAPI via `httpx.ASGITransport`), ~10 % concurrency/contract (adapter conformance, inference client, race scenarios), ~10 % e2e (50-tick deterministic mock run) plus a nightly performance lane.

| Layer | Tooling | Examples / invariants |
|---|---|---|
| Unit | pytest, `pytest-asyncio`, `hypothesis` | grammar validator rejects unknown keys; `ContextBuilder` never exceeds budget; tick ordering; activation scoring is deterministic |
| Integration | `testcontainers[neo4j]`, real Cypher | migration idempotency, ego-subgraph depth, transaction rollback on constraint violation, uniqueness constraints, 1000-agent bulk seed |
| Concurrency | `pytest-repeat` + `hypothesis` interleavings, 4.5.5 | claim/task race, trust delta race, duplicate event, stale write, DB restart mid-tick, crash between commit and dispatch |
| Contract | shared parametrised suite | every adapter passes `test_adapter_contract.py` (idempotency, stale tick, atomicity) |
| Fake inference / golden traces | `respx` + fixtures in `tests/fixtures/llm/`, `tests/golden/*.jsonl` | malformed/truncated/wrong-entity outputs; replay reproduces identical `checksum` and decision sequence; batch invariance |
| Property-based | hypothesis strategies over graph mutations | *no reachable state* has an agent in two locations, a dangling `target_id`, a non-monotonic tick, or a lost `version` increment |
| E2E | `socius run --profile ci-mock --model mock --ticks 50` | exit `0`, `consistency.json` empty, `concurrency.json` all-pass, checksum stable across 3 runs |
| Performance | `benchmarks/harness/ttft.py` + `socius run --profile scale-200` | TTFT p50/p95 over 200 warm turns, context-token percentiles, agents/s |

```python
# tests/integration/conftest.py
@pytest.fixture(scope="session")
def neo4j():
    with Neo4jContainer("neo4j:5-community").with_env("NEO4J_AUTH", "neo4j/testpass") as c:
        yield c.get_connection_url()          # per-session container, ~8 s startup

@pytest.fixture
def repo(neo4j):
    r = GraphRepository(neo4j, "neo4j", "testpass")
    r.apply_migrations("migrations/"); r.reset()   # wipe data, keep constraints/indexes
    return r
```

Coverage gates: `--cov-fail-under=60` overall, `--cov-fail-under=80` for `domain/`, `graph/`, `orchestrator/` enforced by a second `pytest` invocation with `--cov=socius_engine.domain --cov=socius_engine.graph`. Rust-free strictness: `mypy --strict src/socius_engine/{domain,graph,orchestrator}` and `ruff check` + `ruff format --check`. A grep gate fails the build on `datetime.now(`, `time.time(`, `random.random(` outside `simulation/rng.py`.

```yaml
# .github/workflows/ci.yml (condensed)
on: { push: { branches: [main] }, pull_request: {}, schedule: [{ cron: "0 3 * * *" }] }
concurrency: { group: ci-${{ github.ref }}, cancel-in-progress: true }
jobs:
  lint:
    runs-on: ubuntu-latest
    steps: [{ uses: actions/checkout@v4 }, { uses: astral-sh/setup-uv@v5 },
      { run: "uv sync --frozen && uv run ruff check . && uv run ruff format --check . && ./scripts/check_banned_apis.sh" },
      { uses: actions/setup-node@v4, with: { node-version: 20, cache: npm, cache-dependency-path: ui/package-lock.json } },
      { run: "cd ui && npm ci && npm run lint && npm run build && npx playwright test --grep @smoke" }]
  types-and-unit:
    runs-on: ubuntu-latest
    steps: [{ uses: actions/checkout@v4 }, { uses: astral-sh/setup-uv@v5 },
      { run: "uv sync --frozen && uv run mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator" },
      { run: "uv sync --frozen && uv run pytest tests/unit -q --cov=socius_engine --cov-fail-under=60" }]
  integration-and-races:
    runs-on: ubuntu-latest
    steps: [{ uses: actions/checkout@v4 }, { uses: astral-sh/setup-uv@v5 },
      { run: "uv sync --frozen && uv run pytest tests/integration tests/contract -q" },
      { run: "uv run pytest tests/concurrency -q --repeat 5" },
      { run: "uv run socius conflict-test --suite all --seed 42 --repeat 20 --out traces/conflict-42 --json" }]
  e2e-mock:
    runs-on: ubuntu-latest
    steps: [{ uses: actions/checkout@v4 }, { uses: astral-sh/setup-uv@v5 },
      { run: "uv sync --frozen && uv run socius run --profile ci-mock --model mock --ticks 50 --seed 42 --fail-on-inconsistency --json" },
      { run: "uv run socius replay traces/demo-42/trace.jsonl --verify-checksums" },
      { uses: actions/upload-artifact@v4, with: { name: e2e-traces, path: traces/ } }]
  nightly-bench:
    if: github.event_name == 'schedule'
    runs-on: [self-hosted, gpu]
    steps: [{ uses: actions/checkout@v4 },
      { run: "docker compose up -d neo4j llama-cpp && ./scripts/wait_healthy.sh" },
      { run: "uv run socius run --profile scale --ticks 100 --seed 42 --out traces/scale-42 --json" },
      { run: "uv run socius bench --scenarios demo,scale-200 --configs graphrag,vector,full --seeds 1,2,3,4,5 --out benchmarks/results" },
      { run: "uv run python benchmarks/harness/aggregate.py benchmarks/results --csv benchmarks/results/summary.csv --plots" },
      { uses: actions/upload-artifact@v4, with: { name: bench-results, path: benchmarks/ } }]
```

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.6.9
    hooks: [{ id: ruff, args: [--fix] }, { id: ruff-format }]
  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.11.2
    hooks: [{ id: mypy, args: [--strict], files: "^src/socius_engine/(domain|graph|orchestrator)/" }]
  - repo: local
    hooks: [{ id: banned-apis, name: no wall-clock in decision paths, entry: ./scripts/check_banned_apis.sh, language: script }]
```

### 4.7 Benchmark & experiment protocol
**Configurations (independent variable).** (1) `graphrag` — the system under test. (2) `vector` — Vector RAG baseline: same prompt skeleton, context from top-k=8 chunks in Chroma (or FAISS) using `sentence-transformers/all-MiniLM-L6-v2`, same `max_context_tokens`. (3) `full` — full-context baseline: all facts plus complete dialogue history, truncated at the model's window. That is the whole comparison: **5 seeds × 3 configs × 2 horizons `{50, 200}` = 30 runs** (~2 500 turns at 50 ticks, ~10 000 at 200), plus one discarded warm-up per config. Baseline code lives in `benchmarks/harness/baselines/` and reuses `ContextBuilder`'s budget accounting so token counts are comparable. **No fine-tuning in this delivery**: `graphrag-qlora` and part 3's SFT/QLoRA pipeline (§3.7–3.8, `WF_07`) are deferred; the model is the base instruct weights + GBNF grammar, which also keeps the comparison about retrieval rather than about weights.

**Configuration ablations (one factor off, `scale-200`, 100 ticks, 5 seeds = 15 runs).**

| Ablation | Change | Question answered |
|---|---|---|
| `activation=off` | every agent gets a cognitive turn each tick (200 turns/pass) | how much does selective activation buy in wall clock, and does it change outcomes? |
| `batching=off` | `batch_size=1`, sequential requests | batching gain; must not change decisions (`test_batch_invariance`) |
| `grammar=off` | schema-constrained decoding disabled, schema validation only | how many turns are lost to unparseable output without GBNF (WF_03) |

**Controlled variables.** Identical scenario scripts, seeds `{1..5}`, horizons `{50, 200}`, temperature 0, same GGUF file hash, same grammar, same machine, `cache_prompt=false`, one discarded warmup run, pinned Docker CPU/GPU limits and Neo4j page cache — all logged in `run.meta.json` and diffed across configs except the intended variable. **Provider is fixed to `thesis-local` (`allow_remote: false`) for every compared run**; remote-provider runs are exploratory, flagged `provider_switched`/`exploratory` in the trace and excluded from the comparison tables (semantic validity of remote structured outputs is reported separately, per part 3). Aggregate per run, then report mean ± 95 % CI across seeds.

| Metric | Definition | Source |
|---|---|---|
| TTFT p50 / p95 (ms) | request send → first token, server-measured (WN_01) | `InferenceClient` |
| Tokens/turn (in, out) | tokenizer counts, prompt vs completion | inference response |
| Context tokens | injected subgraph + system prompt size (WN_04) | `ContextBuilder` |
| False-match rate | injected items not reachable from the ego-subgraph/KNOWS_ABOUT closure ÷ injected items (WN_03) | retriever + trace `prompt_built` |
| Schema-failure rate | grammar/schema rejects ÷ turns (before retry) | `GrammarValidator` |
| Semantic-violation rate | decisions contradicting graph facts ÷ turns | `SemanticValidator` |
| Hallucinated-entity rate | decisions referencing ids absent from the graph ÷ turns | `ConsistencyChecker` |
| Task completion rate | `Task.status=="done"` ÷ tasks by horizon end | graph |
| Corruption attempts blocked | rejected mutating commands ÷ attempts | `TransactionGatekeeper` |
| Agents/s, LLM calls/tick, batch efficiency, queue wait, degraded turns | 4.5.4 definitions | `TickEngine`, batching client |

**Cost model (per 100-tick run, reported alongside quality).**

| Config | LLM calls | Tokens in / out | Wall clock (GPU profile) | GPU-hours | Marginal $ |
|---|---|---|---|---|---|
| `graphrag` (activation+batching) | ~50 / tick | ~1.1 k / 70 per turn | ~20 min | ~0.35 | 0 (local); ~0.03 electricity at 300 W |
| `graphrag`, activation or batching off (two runs) | ~200 / ~50 per tick | ~1.1 k / 70 per turn | ~70 / ~75 min | ~1.2 / ~1.3 | 0; ~0.1 electricity |
| `vector` | ~50 / tick | ~1.1 k / 85 per turn | ~25 min | ~0.45 | 0; ~0.04 electricity |
| `full` | ~50 / tick | ~2.4 k / 85 per turn (window-truncated) | ~45 min | ~0.8 | 0; ~0.07 electricity |

All API spend is **$0** by construction (WN_05); the electricity column is an estimate to be recomputed from measured wall clock and the PSU rating, not measured. Token counts come from the tokenizer, not from the provider bill.

**Recording.** `benchmarks/results/<config>/<scenario>-<seed>.jsonl` (turn-level), `benchmarks/results/summary.csv` with columns `config,scenario,horizon,seed,agents,cognitive_ratio,batch_size,ttft_p50_ms,ttft_p95_ms,queue_wait_p95_ms,tokens_in_mean,tokens_out_mean,ctx_tokens_mean,false_match_rate,schema_fail_rate,semantic_violation_rate,halluc_entity_rate,task_completion,blocked_attempts,degraded_turns,agents_per_s,checksum`. `benchmarks/harness/aggregate.py` emits CSV + matplotlib figures into `benchmarks/figures/`.

**Thesis artifacts.** Table: *Baseline comparison — mean ± CI per metric per config at 50 and 200 ticks.* Table: *Latency distribution (p50/p95/p99) per config* (WN_01). Table: *Integrity audit — schema failures, semantic violations, hallucinated entities, false matches, blocked corruption attempts* (WF_01/WF_03/WN_03). Table: *Ablations — activation / batching / grammar on vs off.* Table: *Cost and throughput model* (above). Figure: context-token growth vs tick, three configs (WN_04). Figure: TTFT over tick index with the 1500 ms line. Figure: task-completion curves. Figure: throughput vs activation ratio at N=1000. Figure: annotated `socius view` capture showing injected context next to the decision (WF_02/WF_03; optional browser screenshot as a secondary illustration). Figure: hardware/deployment diagram (WN_05).

**Threats to validity.** Small n (5 seeds) → report CIs, not p-values; single model family → state externally, avoid generalising; scenario authored by the same person who built the system → publish scenario + fixtures, include a held-out `stress` scenario; LLM-judge bias → dual-judge with ≥ 30 hand-sampled disagreements; hardware variance → pin clocks where possible, report absolute + normalised TTFT; vector baseline may be under-tuned → document k sweep and use best-of to avoid a straw man; synthetic 1000-agent village is not a real population → claim throughput, not sociologically valid behaviour.

### 4.8 `ConsistencyChecker`
Runs (a) after every `consistency_interval` ticks (default 10), (b) at end of run, (c) on demand via `socius consistency-check`, (d) as a post-condition of every conflict test. All rules except the LLM judge are pure Cypher over the graph plus the trace, hence deterministic.

| Rule | Severity | Detection |
|---|---|---|
| `dangling_reference` | error | any edge or `Task.assigned_to`/`Decision.target_id` pointing to a missing node |
| `agent_multi_location` | error | `MATCH (a:Agent)-[:LOCATED_IN]->(l:Location) WITH a, count(l) AS c WHERE c > 1` |
| `fact_contradiction` | error | node property contradicts an edge, e.g. `Fact(predicate:"owes", object:"marta", status:"false")` while `(:Agent)-[:DEMANDS]->(:Agent)` exists |
| `belief_truth_divergence` | error | a belief (a `Fact` with `source ∈ {dialogue, rumor, inference}` or a `KNOWS_ABOUT` payload) asserted as world truth while the adapter `WorldSnapshot` contradicts it and the belief lacks `status="suspected"`; beliefs may diverge, assertions may not — the rule fires only when a **decision acted on** an unmarked belief as if it were truth |
| `visibility_leak` | error | any id in a trace `prompt_built` context that is not in the retriever's returned ego-subgraph or outside the `KNOWS_ABOUT`/co-location closure at that tick (WN_03/WF_04), checked by joining `prompt_built.context_ids` against `retrieval.subgraph_ids` |
| `task_orphan_agent` | error | `(:Task)-[:ASSIGNED_TO]->(:Agent)` where agent missing or `alive=false` |
| `non_monotonic_tick` | error | `Fact.asserted_at_tick` decreasing along a causal chain, or `applied_at_tick < previous` in audit log |
| `duplicate_action` | error | two `WorldCommand`/`Decision` with the same `idempotency_key`, or the same `(tick, agent_id, action_type, target_id)` applied twice, or `EventConsumed` count > 1 for one `turn_key` — i.e. a retry that leaked past the ledger |
| `lost_update` | error | two commits sharing one `expected_version`, or `Agent.version` delta ≠ number of committed mutating commands, or a `SET` in the audit log whose pre-image value is not the value read at `retrieval` time |
| `orphaned_event` | warn | `Event` with no `:AFFECTS` edge |
| `unreachable_location` | warn | location with no `PATH_TO` edge and >1 occupant |
| `stale_confidence` | info | `KNOWS_ABOUT.confidence` unchanged for >100 ticks |

**LLM-judge cross-check.** For each tick, sample decisions with `SPEAK`/`TRADE` and ask System 2, with the serialized ego-subgraph only, whether the dialogue asserts anything not entailed by the graph. Structured output `{"entailed": bool, "unsupported_claims": [...], "cited_ids": [...]}`. `cited_ids` not present in the subgraph ⇒ `hallucinated_entity`. Judge is advisory (`severity: "judge"`), never gates CI by default; `--llm-judge` makes it blocking.

**Report** (`consistency.json`, also rendered in `socius view` metrics and the optional Metrics screen):

```json
{"run_id":"scale-42","checked_at_tick":100,"interval":10,"graph_version":84012,"checksum":"sha256:…","rules_version":"1.3","scope":"full",
 "summary":{"error":1,"warn":2,"info":5,"judge":1,"rules_run":12,"turns_judged":14,
            "contexts_checked":480,"items_injected":23110,"items_unauthorized":41,
            "beliefs_checked":3110,"belief_divergences":7,"leaks":0,
            "duplicate_commands":0,"lost_updates":0,"blocked_attempts":3,"degraded_turns":12},
 "findings":[{"rule":"task_orphan_agent","severity":"error","tick":37,"subject":"task:T4",
              "expected":"assigned agent exists","actual":"agent:ghost missing",
              "evidence":{"decision_id":"d-37-kael-0","trace_line":812,"context_hash":"sha256:…"},
              "remediation":"reject / re-assign"}],
 "checks":[{"rule":"dangling_reference","ok":true,"duration_ms":18,"rows_examined":120433}]}
```

Field semantics: `items_unauthorized / items_injected` is the reported `false_match_rate` (WN_03); `leaks`, `duplicate_commands` and `lost_updates` are the concurrency/visibility gates and must be `0` for a passing run; `belief_divergences` is informational (beliefs *should* diverge from truth) unless a finding of severity `error` is attached; `contexts_checked` and `rows_examined` document checker coverage so an empty finding list is not mistaken for an unchecked run. Blocking semantics: any `error` with `--fail-on-inconsistency` ⇒ exit `5` (WF_01 evidence). `TransactionGatekeeper` increments `blocked_attempts` **before** the write, so the metric measures prevention, not detection-after-the-fact.

### 4.9 Repository layout and delivery
```
socius-engine/
├── docs/       engineering/{TASKS,BACKLOG,ARCHITECTURE,WORKFLOW,AUDIT_*}.md  thesis/  guides/  thesis/{figures,tables,chapters}
├── src/socius_engine/
│   ├── domain/            models.py (Agent, Location, Fact, Task, Decision), actions.py, invariants.py, errors.py
│   ├── graph/             repository.py (GraphRepository), queries.py (ORDER BY-safe Cypher), migrations.py, retriever.py (GraphRAGRetriever), snapshot.py
│   ├── orchestrator/      tick_engine.py, event_queue.py, activation.py (ActivationScheduler), context_builder.py, gatekeeper.py (TransactionGatekeeper), validators.py (GrammarValidator, SemanticValidator), executor.py (ActionExecutor), synthesizer.py (MemorySynthesizer), consistency.py (ConsistencyChecker)
│   ├── inference/         client.py (InferenceClient), batching.py (batch coalescer), grammar.py, models.py, mock.py (recorded fixtures), lora.py (deferred, WF_07)
│   ├── simulation/        adapter.py (BaseEnvironmentAdapter, NullAdapter), scripted.py (ScriptedAdapter), worldgen.py (gen-world), routines.py (routine state machines), bridge_ws.py, scenario.py, rng.py (all seeded substreams)
│   ├── adapters/          vector_baseline.py, full_context_baseline.py   # bench-only
│   ├── api/               app.py, routes.py, ws.py, schemas.py, deps.py   # ws.py optional (4.4)
│   ├── telemetry/         tracing.py (JSONL writer), metrics.py, timing.py
│   ├── config/            settings.py (pydantic-settings), models.toml, logging.py
│   └── cli/               main.py (typer), view.py (TUI), commands/{init_world,gen_world,run,replay,conflict_test,bench,consistency}.py
├── tests/      unit/ integration/ contract/ concurrency/ e2e/ property/ conftest.py
│               fixtures/{llm,graph,scenarios,scale/village-50.yaml,village-200.yaml} golden/trace-42.jsonl
├── scenarios/  demo.yaml  stress.yaml  heldout.yaml  profiles.yaml  generated/ (gitignored, N≥1000)
├── prompts/    system_s1.txt  system_s2.txt  grammar/decision.gbnf  grammar/judge.gbnf
├── migrations/ V001_constraints.cypher  V002_indexes.cypher  V003_schema_guards.cypher
├── infra/      docker/neo4j.conf  docker/llama-entrypoint.sh  grafana/
├── ui/         src/{screens,components,state,api,lib}, tests/e2e/smoke.spec.ts   # optional, 4.4
├── benchmarks/harness/      ttft.py  run_matrix.py  ablation.py  cost_model.py  aggregate.py  baselines/
├── benchmarks/ results/ (committed summary.csv, figures)  README.md
├── scripts/    check_banned_apis.sh  wait_healthy.sh  export_thesis_assets.py
├── Makefile  docker-compose.yml  pyproject.toml  .env.example  .pre-commit-config.yaml
└── .github/workflows/ci.yml
```

```make
.PHONY: up init gen-world run run-scale conflict-test view replay test test-race lint typecheck bench bench-ablations viewer
up:            ; docker compose up -d neo4j llama-cpp
init:          ; uv run socius init-world --scenario demo --seed 42 --reset
gen-world:     ; uv run socius gen-world --agents 1000 --seed 42 --cognitive-ratio 0.05 --out scenarios/generated/village-42.yaml
run:           ; uv run socius run --scenario demo --ticks 50 --seed 42 --out traces/
run-scale:     ; uv run socius run --profile scale --ticks 100 --seed 42 --activation selective --batch-size 16 --out traces/scale-42
conflict-test: ; uv run socius conflict-test --suite all --seed 42 --repeat 20 --out traces/conflict-42 --json
view:          ; uv run socius view traces/demo-42/trace.jsonl --tui
replay:        ; uv run socius replay traces/demo-42/trace.jsonl --verify-checksums
test:          ; uv run pytest tests/unit tests/integration tests/contract -q
test-race:     ; uv run pytest tests/concurrency -q --repeat 20
lint:          ; uv run ruff check . && uv run ruff format --check .
typecheck:     ; uv run mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator
bench:         ; uv run socius bench --scenarios demo,scale-200 --configs graphrag,vector,full --seeds 1,2,3,4,5 --out benchmarks/results
bench-ablations: ; uv run socius bench --scenarios scale-200 --configs graphrag --ablations activation,batching,grammar --seeds 1,2,3,4,5 --out benchmarks/results/ablations
viewer:        ; cd ui && npm run dev    # optional, 4.4
```

| Service | Image / build | Ports | Key settings |
|---|---|---|---|
| `neo4j` | `neo4j:5-community` | 7474, 7687 | `NEO4J_AUTH=neo4j/${NEO4J_PASSWORD:-socius}`, heap 2G / page cache 1G (1000-agent world), `neo4j-data` volume, healthcheck on 7474 |
| `llama-cpp` (reference provider) | `ghcr.io/ggerganov/llama.cpp:server` | 8080 | `-m /models/sys1-q4_k_m.gguf --ctx-size 4096 -np 16 --cont-batching --grammar-file /prompts/decision.gbnf --no-context-shift`; GPU via `deploy.resources.reservations.devices`; `-np 16` matches the batch profile (4.5.7) |
| `vllm` | `vllm/vllm-openai:latest` | 8001 | optional `--profile batch`: `--guided-json` + continuous batching for `--batch-size 32`; excluded from determinism runs |
| `api` + `ui` | `infra/docker/api.Dockerfile`, `./ui` | 8000, 5173→80 | optional `--profile viewer` only (4.4); `VITE_API_URL=http://localhost:8000`, `depends_on: [api]` |

Compose notes: `docker compose up -d neo4j` is the whole requirement for the headless core; `llama-cpp` is the **reference provider** for benchmarks, not a component of the library (`api`/`ui` are in the `viewer` profile, so a scale run does not pay for them); `-np` must be ≥ `--batch-size`, otherwise the batching client serialises and `batch_efficiency` silently drops. `.env.example`: `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`, `LLM_BASE_URL`, `LLM_MODEL_ALIAS`, `LLM_TIMEOUT_MS=5000`, `LLM_MAX_RETRIES=2`, `LLM_SEED=42`, `MAX_CONTEXT_TOKENS=1200`, `MAX_QUEUE_WAIT_MS=8000`, `BATCH_SIZE=16`, `COGNITIVE_BUDGET=160`, `TTFT_BUDGET_MS=1500`, `CONSISTENCY_INTERVAL=10`, `TRACE_DIR=traces/`, `RUN_SEED=42`, `LOG_LEVEL=INFO`, `API_CORS_ORIGINS=http://localhost:5173`.

README sections: Overview (headless core + adapters) · Research question & scope · Architecture diagram · Quick start (`make up init run`, then `make run-scale`) · CLI reference · Scenario & world generation · Graph schema (ontology) · Validation & gatekeeper · Scale, activation & batching · Concurrency guarantees · Validation evidence (trace viewer, reports, consistency/concurrency JSON) · Optional reference viewer · Benchmarking & thesis results · Testing & CI · Deployment (local/edge, WN_05) · Limitations (no fine-tuning in v1) & threats to validity · License.

**10-week schedule** (aligned with `docs/engineering/archive/BASIC_PLAN.md` phases 1–5, requirement ids, and the thesis artefacts each milestone must produce). M0–M9 are milestones; M9's viewer is optional.

| Wk | Phase | Milestone | Deliverables | Acceptance (req.) | Thesis artefacts |
|---|---|---|---|---|---|
| 1 | P1 | **M0 Foundation** | repo scaffold, uv/pyproject, compose, Neo4j, `domain/models.py`, `V001` constraints | `make up` healthy; migrations idempotent; unit tests green | ch. 3.4 ontology table; Fig. 3.2 schema diagram |
| 2 | P1 | **M1 Graph store + GraphRAG** | `GraphRepository`, constraints/indexes, ego-subgraph retriever, snapshot+checksum | depth-1..3 retrieval tests; p95 ≤ 25 ms on 10k/50k (**WF_02**, **WF_04**, **WN_03**) | ch. 4.2; Fig. 4.2 ego-subgraph; Tab. 4.1 query latency |
| 3 | P2 | **M2 Deterministic loop + adapter contract** | `TickEngine`, `EventQueue`, adapter ABC/`NullAdapter`, trace writer, `NullAdapter` conformance | adapter contract suite passes; 10-tick no-op loop deterministic (**WF_05**) | ch. 4.3; Fig. 4.3 tick state machine |
| 4 | P2 | **M3 Gatekeeper + ACID/concurrency** | `GrammarValidator`, `SemanticValidator`, `TransactionGatekeeper`, `ActionExecutor`, per-agent lease, optimistic `expected_version`, idempotency ledger; `tests/concurrency/` + `socius conflict-test` | 6 race scenarios (4.5.5) green × 20 repeats: exactly-one-commit, no lost update, no duplicate, rollback on stale/restart (**WF_01**, **WF_03**) | ch. 4.4; Tab. 4.2 concurrency invariants; Fig. 4.4 write path |
| 5 | P3 | **M4 Inference + TTFT** | `InferenceClient`, GBNF grammar, mock backend, TTFT instrumentation, warm-up gating | p95 TTFT < 1500 ms on the reference profile (**WN_01**); peak VRAM ≤ 20 GB at 4-bit (**WN_02**) | ch. 4.5; Fig. 5.1 TTFT CDF; Tab. 5.1 VRAM profile |
| 6 | P4 | **M5 Turn cycle + context budget + System 2** | `ContextBuilder` budget enforcement, task FSM, `MemorySynthesizer` reflection on a graph slice | 20-tick real-model run; context ≤ 1200 tokens every turn (**WN_04**, **WF_02**) | ch. 4.6; Fig. 5.2 context growth; Tab. 5.2 tokens/turn |
| 7 | P4/P5 | **M6 Scale: activation + batching** | `simulation/worldgen.py`, `routines.py`, `orchestrator/activation.py`, `inference/batching.py`, `scenarios/profiles.yaml` | `scale` × 100 passes unattended ≤ 30 min; batch invariance test green; degraded ratio < 5 % | ch. 4.7; Tab. 5.3 capacity/throughput; Fig. 5.3 throughput vs activation |
| 8 | P5 | **M7 Reference environment + CLI evidence** | `ScriptedAdapter`, `scenarios/{demo,stress,heldout}`, `socius run/replay/gen-world/view`, artifact writer | deterministic 50-tick run, identical checksum ×3 (**WN_03**); `socius view` renders the run offline | ch. 5.4 reproducibility table; Fig. 5.4 annotated viewer capture |
| 9 | P5 | **M8 ConsistencyChecker + benchmark matrix** | 12 checker rules + judge, `benchmarks/harness/baselines`, 30-run comparison + 15-run ablations, `aggregate.py`, cost model | full matrix unattended; summary CSV + figures + cost model generated; 0 errors on every passing run (**WF_01**, **WN_03**) | Tab. 5.4 baseline comparison; Tab. 5.5 ablations; Tab. 5.6 cost; Figs. 5.5–5.7 |
| 10 | all | **M9 Hardening, delivery, optional viewer** | CI hardening, docs, `export_thesis_assets.py`, offline rehearsal; **optional** V1–V4 viewer (4.4) if slack | CI green on all jobs; coverage ≥ 60 % (≥ 80 % core); run completes with network isolated (**WN_05**); viewer (if built) replays `demo-42` identically | ch. 5.5 scale results; ch. 5.6 threats & WN_05 deployment; appendix CLI reference |

Dependency notes: M0→M1→M2→M3 is a hard chain (week 4 blocks the commit path); M4 depends on M2 (client interface) and blocks M5; M6 depends on M3 (routines write through the gatekeeper) and M4 (batching over the real client); M7 depends on M2+M6; M8 depends on M7 and M5; M9 depends on everything. Fine-tuning (part 3 §3.7–3.8) is **not** on this schedule: it is a documented follow-up, and M4/M8 are built so that a later adapter can be swapped in without touching the harness.

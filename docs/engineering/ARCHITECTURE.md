# ARCHITECTURE — socius-engine implementation plan

| | |
|---|---|
| **Version** | 1.0 (aligned with the finalised scope) |
| **Status** | Core milestones M0–M9 accepted; post-submission gates are recorded in [`DECISIONS.md`](DECISIONS.md) and the README gate-status block. Claim-by-claim code/plan/thesis gap: [`AUDIT_REPORT.md`](AUDIT_REPORT.md) |
| **Sources** | `docs/engineering/archive/HISTORY.md` (5-phase roadmap), thesis draft `docs/thesis/praca inzynierska Marcin Nisio.pages` (ch. 1–2), Gemini session `docs/thesis/Architektura agentów oparta na bazie grafowej - Google Gemini.pdf` (scope decisions, 22/10/2026) |
| **Deliverable** | `socius-engine`: headless multi-agent orchestration core with a graph SSoT, GraphRAG context injection and hybrid inference, plus CLI, reference adapter and evaluation harness. The **orchestration/commit/replay** path is deterministic; agent decisions are model-sampled (see §3.1 principle 2) |

This document is the plan of record. Detailed engineering references live in four appendices (also committed as separate files, so they can be reviewed and versioned independently):

| Appendix | File | Covers |
|---|---|---|
| **A** | [`architecture/part1-data-layer.md`](architecture/part1-data-layer.md) | LPG ontology, truth/belief/visibility model, DDL, Cypher library, write path, serialization, migrations, data tests |
| **B** | [`architecture/part2-orchestrator.md`](architecture/part2-orchestrator.md) | Deterministic core, tick engine, activation, batching, concurrency/ACID, contracts, validation, gatekeeper, API, config, observability |
| **C** | [`architecture/part3-inference-ft.md`](architecture/part3-inference-ft.md) | Inference abstraction, System 1/2, context builder, grammar-constrained decoding, batch/cache, prompts, eval harness |
| **D** | [`architecture/part4-sim-eval.md`](architecture/part4-sim-eval.md) | Adapter contract, demo world, CLI, scale & concurrency validation, tests/CI, benchmark protocol, consistency checker, repo layout, schedule |

Section numbers inside the appendices are local; references below use the form "A §1.2" (appendix A, section 1.2).

---

## 1. Scope

### 1.1 Refined goal

The draft's title (*Wykorzystanie grafowych baz danych i wielkich modeli językowych do budowy autonomicznych agentów ze spójną pamięcią długoterminową*) is retained, but the centre of gravity moves from model training to **orchestration over a single source of truth**. Recommended goal statement for the introduction:

> Celem pracy jest zaprojektowanie i implementacja architektury orkiestracji wieloagentowej, wykorzystującej grafową bazę danych jako centralne, spójne źródło prawdy (SSoT) oraz modele LLM do autonomicznego wnioskowania.

The thesis claim becomes testable: *a deterministic gatekeeper over an LPG SSoT plus topology-scoped GraphRAG keeps multi-agent state consistent and cheaper than full-context or vector-RAG memory, at a bounded per-decision latency.*

### 1.2 Product definition

`socius-engine` is a **headless core**, not an application:

- **Python library** (`socius_engine`) — deterministic orchestrator, graph repository, GraphRAG retrieval, validation, inference **client** (no embedded engine), consistency checker.
- **`socius` CLI** — `init-world`, `gen-world`, `run`, `replay`, `conflict-test`, `consistency-check`, `bench`, `view` (read-only text trace renderer; `--tui` accepted and discarded).
- **Reference environment adapter** — a scripted zero-player village (3 agents / 2 locations for the demo; procedural up to 1 000 for scale tests) and a `NullAdapter` for tests. The adapter is deterministic; runs driven by a real model are not.
- **Optional thin viewer** (stretch only) — read-only trace/graph viewer consuming the WebSocket/trace stream; **not** a thesis deliverable.

The integrator supplies the real environment (game engine, terminal, CI bot, Unity/Phaser bridge) behind `BaseEnvironmentAdapter`. This is the Arch/Neovim split the supervisor conversation converged on: the core owns correctness and memory; the edge owns I/O.

### 1.3 In scope / out of scope

| In scope (MVP, defended in the thesis) | Out of scope (documented as future work / explicitly not claimed) |
|---|---|
| Deterministic, non-LLM orchestrator as sole writer to the LPG SSoT | Any LLM generating or executing Cypher |
| Neo4j 5 (Memgraph-compatible DDL path) running locally in Docker | Multi-host / distributed tick execution, model sharding, GPU-fleet scheduling |
| Ego-centric, visibility-filtered GraphRAG retrieval (`n = 2`, budgeted) | Vector database in the product path (implemented only as a benchmark baseline) |
| Truth / belief separation, contradiction review, poisoning containment | Automatic truth promotion from free-form LLM text without evidence |
| Grammar-constrained JSON decoding (GBNF / `guided_json`) on a 4-bit local model | **Fine-tuning / LoRA training as a work package** (kept as ch. 1 theory + optional future work) |
| Hybrid inference: System 1 (fast, per turn) + System 2 (narrator, async) | Real-time (frame-locked, sub-second) cognition for 1 000 agents |
| Task list as graph nodes; System 1 executes/updates, System 2 plans | Human-in-the-loop UI, accounts, multi-tenancy, auth beyond a local bearer token |
| Zero-player tick loop, deterministic replay, crash recovery | A production-grade GUI (optional reference viewer only) |
| Scale to ~1 000 agents via selective activation + batching | Learned schedulers, RL-based policies |

### 1.4 Decision log (what changed relative to the draft)

| # | Decision | Rationale | Thesis action |
|---|---|---|---|
| D1 | Core is **headless** (library + CLI + adapter), no built-in frontend | Keeps the diploma about the hard problem (state integrity), not CSS; matches the Arch/Neovim philosophy agreed in the session | Rewrite ch. 2 scope bullet "wizualne środowisko testowe" as "referencyjny adapter + trace viewer"; move UI to future work |
| D2 | Orchestrator is **deterministic code**, never an LLM | An LLM gatekeeper could hallucinate validation or emit bad Cypher; determinism is also the only way to replay and to hit the latency budget | Strengthen ch. 2.1/2.4; add explicit "gatekeeper ≠ LLM" paragraph |
| D3 | LPG is the **only** source of truth; LLM output is a proposal | Direct LLM writes are the graph-corruption vector identified in ch. 1.2.3 | Keep WF_01 as the strongest claim; add the truth-vs-belief mechanism |
| D4 | Retrieval is **topology- and visibility-scoped**, not similarity-scoped | Answers `Lost in the Middle` and false matches; makes the comparison against vector RAG meaningful | Expand ch. 1.3.3 and add "prawo wiedzy" (right to know) subsection |
| D5 | **Truth ≠ belief**: agents accumulate private beliefs; world truth is promoted only with evidence | Separates "the NPC is wrong" from "the world is corrupted"; containment instead of prevention-only | New subsection in ch. 2 (domain model) and ch. 4 (implementation) |
| D6 | **System 1 / System 2** split (small 4-bit local model per turn; larger narrator in background) | Latency/VRAM budget for real-time turns, narrative depth and task planning off the critical path | Add explicit hybrid-engine table to ch. 2 and ch. 3 |
| D7 | **Selective cognitive activation + batching** | Naive 1 000 agents × 2 actions × 100 passes × 1.5 s = 83 h; only a fraction of agents need an LLM each tick | New subsection: scale model + activation policy (ch. 2/4) |
| D8 | **Concurrency is a first-class chapter**: tick barrier, per-agent lease, optimistic versioning, conflict policies | Two agents mutating one edge is the normal case, not an edge case; needed for ACID claims | New subsection 2.x "Współbieżność i rozwiązywanie konfliktów" + implementation section |
| D9 | **No fine-tuning work package** (LoRA/PEFT stays theory + optional future work) | Base instruct + 4-bit + grammar meets the SSoT/latency goals; a training pipeline would consume the schedule and add no evidence for the thesis claim | Cut ch. 1 LoRA formulas to a short optimisation subsection; remove any "trained adapter" promise; WF_07 → future |
| D10 | Requirement IDs are the ones in **Table 2.2**, not the ones quoted in the Gemini answers (which mislabel WN_02↔WN_03 and WN_04↔WN_05) | The thesis must be internally consistent | Fix references in ch. 1–2 and in the new sections (see §9.4) |
| D11 | **Both LLM roles are provider-agnostic HTTP clients** (System 1 and System 2 may each be local or remote); local is the reference profile for measurements | Integrators may pay for a strong narrator while keeping real-time turns local; the core stays one wire contract (OpenAI-compatible), and swapping providers is config, not code | Add a "warianty wdrożenia" subsection to ch. 3; report remote numbers separately in ch. 5 |
| D12 | **The core ships no inference engine.** It is an API client; llama.cpp/vLLM/Ollama and cloud APIs are providers in the deployment environment | Keeps the deliverable headless and hardware-independent; the engine choice (and its VRAM, quantization, batching) belongs to the operator, not to the library | State it explicitly in ch. 3/4; treat the local llama.cpp server as the *reference provider* of the evaluation setup |

---

## 2. Requirements

### 2.1 Actors and system context

| Actor | Role after the scope change |
|---|---|
| **Silnik symulacyjny / środowisko** | External process implementing `BaseEnvironmentAdapter`; emits observations, consumes validated commands. In the MVP: the bundled `ScriptedAdapter` / procedural village. |
| **Baza grafowa (SSoT node)** | Neo4j 5; authoritative world state, beliefs, tasks, events; enforces constraints and receives writes only through the gatekeeper. |
| **Moduł wnioskujący (LLM)** | System 1 (local, quantized, grammar-constrained) and System 2 (larger narrator, asynchronous). Proposes JSON; never writes. |
| **Moduł orkiestracji (gatekeeper)** | Deterministic core: scheduling, GraphRAG retrieval, context build, validation, transaction, dispatch, audit. |
| **Inżynier danych / administrator** | World/ontology definitions, scenario config, prompt/schema versions, benchmark runs. |
| **Narrator (System 2)** | Design addition beyond the draft's actor list: reflection, global events, task generation, chronicling. |

### 2.2 Functional requirements (canonical)

Priority column is the plan's assumption where the draft table is ambiguous; confirm before ch. 2 is finalised.

| ID | Module | Requirement (condensed) | Priority | Planned evidence |
|---|---|---|---|---|
| **WF_01** | Baza grafowa + orkiestrator | The system must prevent direct record modification by the LLM; every write passes through strict mutating-query control in the orchestrator | Must | Static write path, integration test `no_dynamic_cypher`, race suite |
| **WF_02** | Orkiestrator | Inject the extracted graph context into the LLM input window (GraphRAG) | Must | Context builder golden tests, prompt-context diff |
| **WF_03** | Orkiestrator | Validate the syntactic correctness of model output against a defined structural schema (JSON Schema) | Must | Schema/golden tests, repair loop, 100 % constrained validity |
| **WF_04** | Orkiestrator + baza | Query the DB via a dedicated language (Cypher) to fetch the agent's ego-centric knowledge subgraph | Must | Query library, plan checks, latency benchmark |
| **WF_05** | Integracja API | Provide a communication interface (REST or WebSocket) accepting observation vectors and returning parsed action objects | Should | FastAPI contract tests, WS resume test |
| **WF_06** | Baza + orkiestrator | Initialise the agent profile (knowledge base) as nodes and edges representing facts, attributes and relations | Must | `init-world` idempotency test, seed fixtures |
| **WF_07** | Moduł wnioskujący | Support overlaying adaptive matrices (LoRA) on base weights to steer structured generation | Should — **deferred** | Not an MVP criterion; documented as future work |
| **WF_08** | Baza grafowa + orkiestrator | Confine agent context to knowledge the agent is entitled to at that tick (topology + visibility level) | Must | Randomized leakage test, context diff, INV-13 |
| **WF_09** | Baza grafowa + orkiestrator | Maintain the task lifecycle (select, claim, progress, complete) and forbid task creation outside it | Must | Task FSM tests, claim race suite |
| **WF_10** | Moduł wnioskujący | Asynchronous narrator reflection, whose output is a proposal subject to the same validation as agent decisions | Could | Cadence test, non-blocking tick test |

### 2.3 Non-functional requirements (canonical)

| ID | Category | Requirement | Verification |
|---|---|---|---|
| **WN_01** | Performance / latency | TTFT for orchestrator requests ≤ 1 500 ms | p95 over bench matrix; `ttft_slo_breach` alert |
| **WN_02** | Resource use (VRAM) | The core must not require a local GPU; it works against an API provider. When a local provider is used, it must support a 4-bit profile within the VRAM budget | Provider-API run with no GPU + peak VRAM measured for the local reference profile |
| **WN_03** | Reliability | False-match / context-fuzz rate drastically reduced vs vector RAG via deterministic graph-path parsing | `false_match_rate` metric (ConsistencyChecker) vs baseline |
| **WN_04** | Context scalability | Bounded context buffer; only indispensable, filtered data (graph traversal) is injected; no Lost-in-the-Middle degradation | `context_tokens` ≤ budget on every turn; truncation tests |
| **WN_05** | Architecture (deployment flexibility) | Full-local deployment (DB, orchestrator, both models) must work offline; either role may instead be served by an API, by configuration only | Offline run with network isolated + provider-swap test |
| **WN_06** | Scalability | 100 passes for ~1 000 agents in an acceptable wall clock on one host via selective activation and batching | `scale` profile runs, throughput curve |
| **WN_07** | Reproducibility / auditability | Every tick replayable from the recorded seed and decision trace; every state change has an audit entry | Replay checksum test, audit coverage test |

> Note: the Gemini transcript cites "WN_03" for VRAM and "WN_04" for locality. The thesis table is authoritative and the plan uses **WN_02 = VRAM**, **WN_05 = deployment flexibility** (offline-capable, API optional).
>
> Provider note: both LLM roles are HTTP clients, so a remote OpenAI-compatible provider is a supported deployment mode (D11), selected per role by configuration. WN_05 requires that the *fully local* mode works offline; the API mode is a supported variant with different trade-offs (latency, determinism, privacy, cost) and is excluded from the benchmark baseline, where the local profile is measured.

### 2.4 Traceability (requirement → component → test → milestone)

| Req | Primary components | Test suite | Milestone |
|---|---|---|---|
| WF_01 | `TransactionGatekeeper`, `graph/writer.py`, truth gate | `tests/integration/test_gatekeeper.py`, `tests/concurrency/`, `check_banned_apis.sh` | M3 |
| WF_02 | `GraphRAGRetriever`, `ContextBuilder` | `tests/contract/test_context.py`, golden prompts | M1, M5 |
| WF_03 | `GrammarValidator`, `SemanticValidator`, grammar file | `tests/contract/test_decision_schema.py`, grammar-hash check | M3, M4 |
| WF_04 | `GraphRepository`, Cypher library | `tests/integration/test_queries.py`, `PROFILE` checks | M1 |
| WF_05 | `api/` routers + WS hub, adapter | `tests/e2e/test_api.py`, adapter conformance | M2, M7 |
| WF_06 | world-init, migrations | `tests/integration/test_migrations.py` | M0, M1 |
| WF_07 | — (deferred) | none | — |
| WF_08 | visibility filter in `GraphRAGRetriever`, serializer | `tests/property/test_visibility.py`, leakage matrix | M1, M5 |
| WF_09 | task FSM, gatekeeper transitions | `tests/unit/test_task_fsm.py`, claim race | M3 |
| WF_10 | `MemorySynthesizer` | `tests/unit/test_synthesizer.py` | M5 |
| WN_06 | activation + batching | `tests/scale/test_throughput.py` | M6 |
| WN_07 | seeds, trace, audit | `tests/e2e/test_replay.py` | M2, M7 |
| WN_01 | `inference/`, `batching.py`, `telemetry/` | `benchmarks/harness/ttft.py`, CI bench job | M4, M6 |
| WN_02 | quantization config, VRAM budget table (C §3.3) | `benchmarks/harness/vram.py` | M4 |
| WN_03 | visibility filter, `ConsistencyChecker` | false-match matrix | M8 |
| WN_04 | `graph/budget.py`, `ContextBuilder` | budget assertions + truncation tests | M5 |
| WN_05 | provider profiles, compose | offline run + per-role provider-swap test | M9 |

### 2.5 Global acceptance criteria (Definition of Done)

1. `make up && make run` completes a 50-tick demo unattended, exits 0, and produces trace + metrics.
2. `consistency_violations == 0` and `lost_updates == 0` on every passing run.
3. No write path outside the gatekeeper (CI reflection + grep guard); no Cypher in `orchestrator`/`inference`.
4. `p95 TTFT ≤ 1 500 ms` (System 1) and `context_tokens ≤ budget` on every turn.
5. `batched(tick) == serial(tick)` byte-for-byte with a scripted model; replay reproduces checksums.
6. The default/`thesis-local` profile runs offline on one machine with zero egress (`allow_remote: false`); remote-provider profiles are opt-in, traced and never mixed into baseline numbers.
7. Every claim in ch. 5 is backed by a committed CSV/figure and a reproducible command.

---

## 3. Architecture

### 3.1 Principles

1. **One writer.** Only the deterministic gatekeeper mutates the graph; LLMs emit proposals.
2. **Determinism where it matters — and only there.** The *orchestrator* (activation, retrieval, context rendering, ordering, validation, commit, replay) is deterministic as a function of world state + events + seed. The *agents' decisions* are sampled from a model and are deliberately not reproducible. Three layers, three guarantees:
   - **generation** — nondeterministic by design;
   - **orchestration** — deterministic given the same world state, events and seed;
   - **replay** — deterministic from the recorded decision log (`WN_07`).

   Byte-identical output is claimed only in the `replay`/mock profile (`benchmarks/evidence/`), never for a remote provider. Seeded RNG streams, ordered iteration, static Cypher templates and replayable traces are mechanisms that constrain *ordering and commit*; they do not make agent behaviour deterministic. Never write "deterministic simulation" or "deterministic agents" — only "deterministic orchestrator", "deterministic commit path", "deterministic replay".
3. **Truth is explicit.** World facts, agent beliefs, and model claims are different types with different promotion rules.
4. **Bounded everything.** Context tokens, action budget, LLM calls per tick, tick wall clock, retry counts, batch size.
5. **Edge owns I/O.** Environment, UI and transport are adapters; the core has no knowledge of a game engine.

### 3.2 Layered view

```mermaid
flowchart TB
  subgraph L1["1. Interface & environment (adapter-owned)"]
    ENV["Simulation / game / CLI<br/>BaseEnvironmentAdapter"]
    API["REST + WebSocket<br/>(thin transport)"]
  end
  subgraph L2["2. Deterministic orchestrator (core)"]
    TE["TickEngine<br/>ActivationScheduler · BatchCoordinator"]
    GR["GraphRAGRetriever · ContextBuilder"]
    VAL["GrammarValidator · SemanticValidator"]
    GK["TransactionGatekeeper · ActionExecutor"]
    S2["MemorySynthesizer · TaskGenerator<br/>(System 2 worker)"]
  end
  subgraph L3["3. Hybrid inference"]
    S1["System 1: 4-bit LLM<br/>GBNF / guided JSON"]
    BIG["System 2: larger LLM<br/>reflection · narration"]
  end
  subgraph L4["4. Persistence"]
    DB[("Neo4j 5 / Memgraph<br/>LPG SSoT<br/>truth · beliefs · tasks · events")]
  end
  ENV -->|observations| TE
  TE --> GR
  GR <-->|Cypher read| DB
  TE --> S2
  GR --> S1
  GR --> BIG
  S1 -->|proposal JSON| VAL
  BIG -->|System2Proposal| VAL
  VAL --> GK
  GK -->|single tx, optimistic version| DB
  GK -->|validated commands| ENV
  GK --> API
  S2 --> GK
```

### 3.3 Component map

| Component | Responsibility | Package | Appendix |
|---|---|---|---|
| `TickEngine` | tick state machine, deadlines, RNG, seal/commit | `orchestrator/tick_engine.py` | B §2 |
| `EventQueue` | dedup, ordering, idempotency, ingest batch | `orchestrator/event_queue.py` | B §2.4 |
| `ActivationScheduler` | ACTIVE/ROUTINE/ASLEEP, `next_think_tick`, anti-starvation | `orchestrator/activation.py` | B §3 |
| `BatchCoordinator` | deterministic batch assembly, result mapping, partial failure | `orchestrator/batching.py` | B §3.5, C §3.4 |
| `GraphRepository` | typed reads/writes, no generic `execute()` | `graph/repository.py` | A §1.5–1.6 |
| `GraphRAGRetriever` | visibility-filtered ego subgraph, depth/budget | `graph/retriever.py` | A §1.2.9, §1.5 |
| `ContextBuilder` | TRUTH/BELIEF rendering, truncation priority | `orchestrator/context_builder.py` | C §3.5 |
| `InferenceClient` | HTTP-only client for llama.cpp / vLLM / OpenAI-compatible remote / mock; batch, timeouts, seeds, capability probe — never loads weights | `inference/client.py` | C §3.2–3.4 |
| `GrammarValidator` | JSON parse + JSON Schema | `orchestrator/validators.py` | B §5.1 |
| `SemanticValidator` | id existence, physics, task ownership, predicate whitelist | `orchestrator/validators.py` | B §5.2 |
| `TransactionGatekeeper` | truth gate, single tx, version check, audit, outbox | `orchestrator/gatekeeper.py` | B §6, A §1.6 |
| `ActionExecutor` | validated commands → adapter | `orchestrator/executor.py` | D §4.1 |
| `MemorySynthesizer` / `TaskGenerator` | System 2 reflection and task proposals | `orchestrator/synthesizer.py` | B §3.5, C §3.3 |
| `ConsistencyChecker` | invariant + belief/visibility/race sweep | `orchestrator/consistency.py` | D §4.8 |
| `BaseEnvironmentAdapter` | the only environment seam | `simulation/adapter.py` | D §4.1 |

### 3.4 Read → Infer → Write lifecycle

```mermaid
sequenceDiagram
  participant ENV as Environment
  participant TE as TickEngine
  participant DB as Neo4j (SSoT)
  participant CB as ContextBuilder
  participant LLM as System 1
  participant V as Validators
  participant GK as Gatekeeper
  ENV->>TE: observations (batch, deduped)
  TE->>TE: schedule / activation for tick t
  TE->>DB: READ visibility-filtered ego subgraph (n=2)
  DB-->>TE: GraphContext + lock tokens (version)
  TE->>CB: render TRUTH / BELIEF / tasks / events
  CB->>LLM: batched prompts (sorted agent ids)
  LLM-->>V: AgentDecision JSON (grammar-constrained)
  alt schema/semantic failure
    V->>LLM: repair prompt (max 2)
    LLM-->>V: repaired JSON or fallback WAIT
  end
  V->>GK: validated decision
  GK->>DB: BEGIN; guards (version, lease, idempotency); write BELIEF/facts/tasks; outbox; COMMIT
  GK-->>ENV: DispatchCommand
  Note over DB,LLM: System 2 runs asynchronously every N ticks / simulated day end
```

### 3.5 System 1 / System 2 and task ownership

| | System 1 | System 2 (Narrator) |
|---|---|---|
| Trigger | every tick, only for `ACTIVE` agents | every N ticks / end of simulated day / after K new facts |
| Model | local 4-bit instruct (e.g. Qwen2.5-7B-Instruct Q4_K_M; 3B CPU profile) | larger local model (e.g. Llama-3.1-8B/14B Q4) |
| Input | ego subgraph (≤ ~1 200 tok), observation, task list | aggregated world slice (≤ ~3 200 tok), recent events, contradictions |
| Output | one `AgentDecision` (action + dialogue + memory proposal + task status) | `System2Proposal`: reflection, global event, task creation, relationship delta, `TRUTH_FACT` (validated only) |
| Writes | none (proposal only) | none (proposal only) |
| Latency | p95 ≤ 1 500 ms | bounded but not on the critical path |
| Blocking | blocks its own agent turn only | never blocks the tick barrier; results applied at a tick boundary |

Task lifecycle: `Task` nodes are owned by an agent (`:ASSIGNED_TO`); System 1 selects a task and reports progress/status; System 2 creates long-horizon tasks and global events. Statuses: `OPEN → CLAIMED → IN_PROGRESS → (COMPLETED | FAILED | ABANDONED)`, transitions validated by the gatekeeper (no LLM-defined transitions).

### 3.6 Truth, belief and visibility (summary)

- `:Fact` carries `truth ∈ {WORLD, CLAIM}`, `status`, validity ticks, provenance.
- Agents hold beliefs via `(:Agent)-[:KNOWS_ABOUT {confidence, source, learned_tick}]->(:Fact)`; only beliefs are injected into that agent's prompt.
- `(:Agent)-[:PERCEIVED]->` records direct observation provenance.
- `visibility ∈ {PUBLIC, OWNER, GROUP, LOCATION, SECRET}` filters retrieval; leakage is an invariant violation (INV-13).
- A model claim becomes a `CLAIM` fact at most; `TRUTH_FACT` requires System 2 + evidence keys resolving to existing nodes + world rules.
- Contradictions open a `(:Contradiction)` review record; resolution is explicit and audited.

Detail: A §1.2.9–1.2.10, §1.4.

### 3.7 Deployment topology (local/edge by default, API optional)

| Service | Image | Purpose | Notes |
|---|---|---|---|
| `neo4j` | `neo4j:5-community` | SSoT | 2 GB heap / 1 GB page cache for 1 000-agent world; APOC not required |
| `llama-cpp` | `ghcr.io/ggerganov/llama.cpp:server` | **Reference provider** for System 1 (+ optional System 2) in the evaluation environment; not part of the library | `--ctx-size 4096 -np 16 --cont-batching --grammar-file` |
| `vllm` (optional) | `vllm/vllm-openai` | high-throughput batching profile | `--guided-json`; excluded from determinism runs |
| `api` + `ui` (optional) | FastAPI / Vite | transport + reference viewer | `viewer` compose profile only |

The core requires only `neo4j` plus a provider URL. `docker compose up -d neo4j` starts the store; `llama-cpp` is started only as the reference provider for evaluation (`--profile provider`) or replaced by any OpenAI-compatible endpoint (`LLM_BASE_URL`).

### 3.8 Architecture decision records

| ADR | Decision | Main consequence |
|---|---|---|
| ADR-01 | Headless core + adapter seam | Small API surface, testable; integrator writes environment glue |
| ADR-02 | Deterministic orchestrator, LLM proposes | Replayable, auditable, fast; LLM cannot corrupt state |
| ADR-03 | LPG SSoT over RDBMS/vector store | Relationship-first retrieval, property-rich edges, no JOIN explosion |
| ADR-04 | Ego subgraph + visibility ACL instead of top-k similarity | Deterministic, explainable context; false-match reduction measurable |
| ADR-05 | Truth/belief split with evidence-based promotion | Containment of hallucination instead of impossible prevention |
| ADR-06 | Grammar-constrained decoding as the output contract | 100 % syntactic validity; semantics still validated separately |
| ADR-07 | Two-model hybrid (S1/S2) | Bounded turn latency + deep reflection off critical path |
| ADR-08 | Optimistic concurrency + leases + single-writer gatekeeper | Correctness under parallel turns without long transactions across LLM calls |
| ADR-09 | Selective activation + batching | 1 000-agent simulation feasible on one host |
| ADR-10 | No fine-tuning in v1 | Schedule and evidence focus on orchestration; LoRA documented as optimisation/future work |

Post-ADR decision log (one line per shipped gate) and ADR-lite records for the load-bearing choices the
ADR table does not spell out: [`DECISIONS.md`](DECISIONS.md). Scope decisions D1–D12 are in §1.4 above.

---

## 4. Concurrency, consistency and scale (cross-cutting)

### 4.1 Consistency model

- **Tick barrier** is the consistency point: one tick admitted at a time (`Session.active_tick`), all turns terminal before the cursor advances.
- **Per-agent serialization**: a length-1 turn queue + `asyncio.Lock` in process; a graph lease (`lease_owner`, `lease_expires_tick`) across processes.
- **No transaction across an LLM call**: READ snapshot → INFER → COMMIT. The write transaction begins after validation.
- **Optimistic concurrency**: the read returns `LockToken(version, updated_tick, writer_turn_id)`; every write template asserts `version = expected` and bumps it.
- **Exactly-once effects**: transactional outbox (`DispatchRecord`) + idempotency keys for commands and events.
- **Deterministic order**: agent iteration and commit order derive from `rand_key(session_seed, agent_id)`; batch composition is sorted by `agent_id`.

### 4.2 Conflict policies

| Conflict | Policy | Loses with |
|---|---|---|
| Two `LOCATED_IN` writes for one agent | last committed writer wins within a tick; single-open-edge invariant | `Conflict` on stale version |
| Concurrent `KNOWS` trust updates | arithmetic delta merge (read-modify-write inside the tx, not overwrite) | stale version → retry once |
| Same task claimed by two agents | first valid claim wins (`WHERE t.status='OPEN'`) | `E_TASK_TAKEN` |
| Same task completed twice | idempotent completion (status already terminal → no-op + audit) | — |
| Fact supersession race | append-only: both claims persist, newest `valid_from_tick` wins for reads | loser keeps history |
| Duplicate event delivery | dedup on `event_id`; turn idempotency key | `E_DUPLICATE_TURN` |
| Crash between COMMIT and dispatch | outbox replay on startup, idempotent dispatch | at-least-once + dedup |
| Deadlock risk | global lock order by `Entity.key ASC`; Neo4j retryable codes retried with jitter | bounded retries, then `WAIT` + degraded flag |

Detail and a worked two-agent race: B §4.

### 4.3 Degradation ladder

`full decision` → `retry with repair prompt (≤ 2)` → `deterministic fallback action (WAIT / continue current task)` → `defer turn to next tick` → `mark tick degraded`. Every step is counted; `degraded_ratio > 0.2` fails the run in CI.

### 4.4 Scale math and activation

Naive cost: `1 000 agents × 2 actions × 100 passes × 1.5 s = 300 000 s ≈ 83 h`.

Design target: **1 000 agents, 100 passes, ≤ 30 min** on one host.

| Lever | Setting (planning target) |
|---|---|
| Cognitive selectivity | 5–15 % of agents `ACTIVE` per tick (events, dialogue, task due, proximity), rest `ROUTINE` (deterministic state machines) or `ASLEEP` |
| Action budget | 1 cognitive decision + up to 2 deterministic micro-actions per agent per pass |
| Batching | 8–16 concurrent prompts per System 1 call (`-np 16`), continuous batching on vLLM profile |
| Per-tick budget | ≤ 160 LLM calls, ≤ 320 k tokens, ≤ 30 s wall clock (`village` profile, batch 16) |
| Compute | 1 000 agents × 100 passes × 5 % ≈ 5 000 calls ÷ batch 16 ≈ 313 batch calls; at ~2 s/batch ≈ 10 min. At the 15 % activation ceiling: ≈ 15 000 calls → ≈ 940 batches → ≈ 31 min, so the ≤ 30 min target holds only while activation stays at or below ~15 %. Measured in M6. |

The activation principle is also a *semantic* claim for the thesis: a village where most behaviour is routine is exactly the regime in which a deterministic core + selective cognition is the right architecture. SLO reporting stays honest: WN_01 (TTFT p95 ≤ 1 500 ms) is claimed at the interactive batch of 8, while the scale-throughput target uses batch 16 and reports per-item latency as a curve (C §3.4). Detail: B §3, C §3.3, D §4.5.

### 4.5 Capacity assumptions

| Resource | Demo (3 agents) | Scale (1 000 agents) |
|---|---|---|
| Neo4j heap / page cache | 512 MB / 256 MB | 2 GB / 1 GB |
| Graph size | ~50 nodes | ~10⁵ nodes / 5·10⁵ edges (generated) |
| Model VRAM (4-bit 7B, ctx 4 096) | ~6 GB | ~6 GB (same model) + KV slots |
| System 2 | on demand | every 10 ticks or end of simulated day |
| Disk per 100-tick run | < 5 MB trace | ~100–300 MB trace (sampling on) |

---

## 5. Work plan

### 5.1 Milestones

Schedule assumes one developer, ~20 h/week, 10 weeks. Detail, per-file deliverables and the exact acceptance commands: D §4.9.

| Week | Milestone | Content | Exit criterion | Thesis artefacts |
|---|---|---|---|---|
| 1 | **M0 Foundation** | repo, uv/pyproject, compose, Neo4j, domain models, V001 constraints | migrations idempotent, `make up` healthy | ch. 3 stack + Fig. ontology |
| 2 | **M1 Graph + GraphRAG** | repository, constraints/indexes, visibility-filtered ego retrieval, budget, snapshot/checksum | depth 1–3 retrieval, p95 ≤ 25 ms on 10k/50k, no `AllNodesScan` | ch. 4.2, Fig. ego subgraph, latency table |
| 3 | **M2 Loop + adapter** | `TickEngine`, `EventQueue`, activation skeleton, adapter ABC, trace writer | 10-tick no-op loop deterministic; adapter conformance | ch. 4.3, Fig. tick state machine |
| 4 | **M3 Gatekeeper + ACID** | validators, gatekeeper, executor, leases, optimistic version, idempotency, conflict suite | 6 race scenarios green × 20 repeats; exactly-one-commit | ch. 4.4, Tab. concurrency invariants |
| 5 | **M4 Inference + TTFT** | client, GBNF grammar, mock backend, warm-up, VRAM measurement | p95 TTFT ≤ 1 500 ms; peak VRAM recorded | ch. 4.5, Fig. TTFT CDF |
| 6 | **M5 Turn cycle + System 2** | context budget, task FSM, belief proposals, narrator reflection, contradiction review | 20-tick real-model run; context ≤ budget every turn | ch. 4.6, Fig. context growth |
| 7 | **M6 Scale** | `gen-world`, routines, activation scheduler, batching, scale profile | 1 000 agents × 100 passes unattended ≤ 30 min; degraded < 5 % | ch. 4.7, Tab. throughput/capacity |
| 8 | **M7 Reference env + evidence** | `ScriptedAdapter`, demo/stress/heldout scenarios, `socius` CLI, read-only text trace renderer (socius view; --tui accepted and discarded) | identical checksum × 3 runs; replay verifies | ch. 5.4 reproducibility |
| 9 | **M8 Consistency + benchmark** | 12 checker rules, vector/full baselines, 30-run matrix + ablations, cost model | matrix unattended; summary CSV + figures | ch. 5 tables 5.4–5.6 |
| 10 | **M9 Hardening + delivery** | CI, docs, offline rehearsal, optional web viewer (only if slack) | CI green, coverage ≥ 60 % (≥ 80 % core), offline run | ch. 5.5–5.6, appendix |

**Critical path:** M0 → M1 → M2 → M3 → (M4) → M5 → M6 → M7 → M8 → M9. M3 is the risk point; if it slips, M4 can run in parallel with a scripted inference client, but M5+ cannot start.

### 5.2 Work breakdown (module level)

| Module | Tasks | Est. | Milestone |
|---|---|---|---|
| `domain` | models, action union, error taxonomy, invariants, predicate whitelist | 3 d | M0–M3 |
| `graph` | DDL, migrations, repository, query library, budget, serializer, writer | 7 d | M1 |
| `graph` (visibility) | belief/visibility filter, contradiction nodes, leakage tests | 2 d | M1–M5 |
| `orchestrator` (loop) | tick engine, event queue, RNG, recovery, trace | 4 d | M2 |
| `orchestrator` (validation) | schema + semantic validators, repair loop, fallback | 3 d | M3 |
| `orchestrator` (gatekeeper) | tx envelope, leases, version checks, outbox, audit | 5 d | M3 |
| `orchestrator` (activation/batch) | scheduler, batch coordinator, budgets, fairness | 4 d | M6 |
| `inference` | client, batch, grammar, prompts, warm-up, mock | 4 d | M4 |
| `simulation` | adapter ABC, scripted world, worldgen, routines, TUI viewer | 6 d | M2, M7 |
| `api` | routes, WS, schemas, idempotency | 2 d | M2 |
| `telemetry` | traces, metrics, timings | 1.5 d | M2 |
| `bench` | TTFT, matrix, baselines, aggregation, figures | 4 d | M8 |
| **Total** | | **~48 person-days** (fits the 50-day schedule with ~2 days of buffer; the optional web viewer is the first thing to drop) | |

### 5.3 First 3 days (concrete start)

1. Scaffold `pyproject.toml` (uv), package skeleton, `ruff`/`mypy`/`pytest`, pre-commit, CI stub.
2. `docker-compose.yml` with Neo4j + llama.cpp; `.env.example`; `make up` healthcheck script.
3. `domain/models.py` + `V001_constraints.cypher` + `V002_indexes.cypher`; `init-world` loads the 3-agent demo and a test asserts idempotency.

---

## 6. Test and validation strategy

| Level | Scope | Tooling | Gate |
|---|---|---|---|
| Unit | validators, budget math, schedulers, serializers | pytest, hypothesis | ≥ 80 % core |
| Contract | Pydantic schemas ↔ GBNF grammar hash, API envelopes | pytest + schema hash check | must pass |
| Integration | Neo4j via testcontainers; gatekeeper; migrations | pytest, testcontainers | must pass |
| Concurrency | races, leases, duplicates, stale versions, crash/restart | pytest-repeat × 20, `socius conflict-test` | 0 anomalies |
| E2E (mock LLM) | 50-tick deterministic run, replay checksum | recorded fixtures | byte-identical × 3 |
| Scale | 50/200/1 000 agents, 10/100 passes | `socius run --profile scale` | targets in D §4.5 |
| Performance | TTFT percentiles, batch efficiency, VRAM | `benchmarks/harness/ttft.py` | p95 ≤ 1 500 ms |
| Consistency | invariants, belief/truth, visibility leakage, duplicates | `ConsistencyChecker` | 0 violations |

CI jobs: `lint`, `typecheck`, `unit+contract`, `integration` (Neo4j service), `e2e-mock`, nightly `bench` and `scale-smoke` with artifacts. Coverage gates 60 % overall / 80 % core.

---

## 7. Experiments and evaluation (thesis ch. 5)

### 7.1 Research questions

| RQ | Hypothesis | Measurement |
|---|---|---|
| RQ1 | GraphRAG + visibility scope reduces false matches vs vector RAG at equal token budget | `false_match_rate`, semantic-violation rate (LLM judge + rules) |
| RQ2 | Deterministic gatekeeper prevents state corruption under adversarial model output | injected-corruption acceptance rate (target 0), contradictions contained |
| RQ3 | Selective activation + batching makes a 1 000-agent village feasible on one host | wall clock for 100 passes, calls/tick, agents/s, degraded ratio |
| RQ4 | A 4-bit local provider with grammar decoding meets the turn SLO | TTFT p50/p95/p99, constrained-validity rate |

### 7.2 Configurations

- `graphrag` (system under test, P1 = base + grammar), `vector` (top-k = 8, same prompt skeleton and token budget), `full` (whole dialogue + facts truncated to window).
- Ablations (one factor off): activation on/off, batching on/off, grammar on/off, visibility filter on/off.
- Matrix: 3 configs × 5 seeds × 2 horizons (50, 200 ticks) = 30 runs; ablations 15 runs; 1 discarded warm-up each.

### 7.3 Metrics

TTFT p50/p95/p99 · tokens/turn and context tokens · constrained-validity and semantic-validity rate · hallucinated-entity rate · belief-truth contradiction rate · visibility leaks · false-match rate · task completion rate · degraded turns · commits/conflicts/lost updates · agents/s and batch efficiency · peak VRAM · wall clock per 100 passes.

### 7.4 Reporting

`benchmarks/results/summary.csv` (one row per run), committed figures (CDF, throughput vs activation, context growth, baseline comparison), cost model table (local $0, GPU-hours, tokens), threats-to-validity section. Exact figure list: D §4.7. Threats must include provider/version and remote-latency effects whenever a non-local profile is used, and the trace must record `provider`, `model_version` and `system_fingerprint` so a run can be classified after the fact.

---

## 8. Risks

| # | Risk | Impact | Mitigation / trigger |
|---|---|---|---|
| R1 | Concurrency bugs (lost updates, duplicate commits) | High — undermines the central claim | Lease + optimistic version + outbox from day one (M3), 20× race suite, fail build on any anomaly |
| R2 | 4-bit model quality insufficient for valid actions | Medium | Grammar guarantees syntax; few-shot + repair loop; fall back to 8-bit/3B→7B swap; measure semantic validity early (M4) |
| R3 | TTFT > 1 500 ms on reference hardware | Medium | Context budget, prompt-prefix KV cache, batch ≤ 16, warm-up; document hardware in ch. 5; SLO breach alerting |
| R4 | Scale target missed (1 000 agents / 30 min) | Medium | Activation tuning, shorter outputs, batch sizing; report measured curve rather than a single claim |
| R5 | Visibility leakage (mentions facts the agent should not know) | High for credibility | Query-level ACL + INV-13 + randomized leakage test over 200 slices |
| R6 | Thesis schedule vs implementation slip | High | 2-day buffer in week 10, optional web viewer cut first, M3 spike in week 4 |
| R7 | Neo4j vs Memgraph compatibility divergence | Low | `graph/dialect.py`, DDL tests on both images (nightly, non-blocking) |
| R8 | Prompt injection via world text (names, dialogue) | Medium | Treat world text as data; schema-constrained output; no tool/query fields; redaction in logs |
| R9 | Scope creep back into fine-tuning | Medium | D9 written into ch. 2 scope; WF_07 marked future; no training artefacts in milestones |
| R10 | Draft inconsistencies (WF/WN IDs, numbering) reaching the defence | Low–medium | §9.4 checklist applied before ch. 2 freeze |
| R11 | LLM nondeterminism breaks byte-identical replay | Low | Temperature 0, fixed seeds, `replay` profile; claim byte-identity only there; batch-composition hash recorded |
| R12 | Single developer bus factor / hardware unavailability | Medium | Everything containerised; CPU profile documented; traces committed for offline analysis |

---

## 9. Thesis integration plan

### 9.1 Chapter structure (draft → target)

| Draft | Target |
|---|---|
| 1. Wstęp teoretyczny (1.1–1.5, LoRA-heavy 1.4) | 1. Wstęp: 1.1 problem, 1.2 pamięć/stan, 1.3 RAG/GraphRAG **+ widoczność wiedzy**, 1.4 sterowanie generacją (grammar; LoRA jako optymalizacja, nie cel), 1.5 analiza rozwiązań |
| 2. Analiza i wymagania (2.1–2.5, duplicate 2.2) | 2. Analiza: 2.1 cel/ramy, 2.2 aktorzy (incl. Narrator), 2.3 WF, 2.4 WN, 2.5 przepływ danych, 2.6 UML, **2.7 współbieżność i spójność**, **2.8 skala i aktywacja poznawcza** |
| — (not written) | 3. Projekt: stack + uzasadnienie, architektura warstw, ontologia LPG (truth/belief/visibility), kontrakty JSON, model wdrożenia lokalnego i hybrydowego |
| — (not written) | 4. Implementacja: rdzeń deterministyczny, GraphRAG, walidacja, gatekeeper/ACID, S1/S2, aktywacja/batching, CLI/adapter, decyzje inżynierskie |
| — (not written) | 5. Badania i wyniki: metodyka, RQ1–RQ4, macierz 30+15 uruchomień, tabele/wykresy, zagrożenia trafności, wnioski |
| — | 6. Podsumowanie + kierunki dalszych prac (LoRA, distributed ticks, viewer, bigger worlds) |

### 9.2 New/expanded content (the Gemini advice, made concrete)

- **Visibility model** ("prawo wiedzy"): formal definition + Cypher filter + leakage test → ch. 1.3.3 and ch. 3/4. This is the strongest addition: it explains *why* graph retrieval is precise, not merely different.
- **Concurrency** (ch. 2.7): tick barrier, per-agent queue, lease, optimistic version, conflict-policy table, worked race. Directly answers "what if two agents change the same state?".
- **Scale/activation** (ch. 2.8): 83 h calculation, ACTIVE/ROUTINE/ASLEEP model, batching, budget table. Turns a weakness ("1 000 agents is slow") into a designed contribution.
- **Gatekeeper as the thesis' engineering thesis**: one sentence in 2.1, one section in 2.7, one section in 4.4, one result in 5 (injected corruption attempts blocked).
- **System 2 narrator**: reflection, global events, chronicling, task generation — ch. 2 aktorzy + 3.5 + 4.6.
- **Deployment variants** (D11): ch. 3 gets a short subsection with three profiles — `thesis-local` (both roles local, the reference profile), `integrator-hybrid` (S1 local, S2 remote), `integrator-cloud` (both remote) — and states which claims apply to which. Ch. 5 measures the local profile; API numbers appear only as a clearly labelled variant, and the limitation is stated explicitly.

### 9.3 Cuts and moves

- Move LoRA/PEFT formulas from the centre of 1.4 to a compact subsection "1.4.4 Optymalizacja kosztem dostrajania (poza zakresem implementacji)"; state explicitly that the implementation uses a pretrained 4-bit model + grammar decoding, and that fine-tuning is future work.
- Remove any promise of "wytrenowane wagi LoRA" from 2.4/2.5 (the draft's data-flow stage 3 mentions trained LoRA weights — change to "model 4-bit z dekodowaniem gramatycznym").
- Replace "Implementacja wizualnego środowiska testowego" in 2.1 with "referencyjny adapter środowiska + trace viewer"; keep a screenshot of the TUI/trace as evidence, not a separate deliverable.
- Keep Table 1 (Inworld vs Generative Agents) and extend its "wnioski" paragraph with the visibility model (Inworld: black box; Stanford: memory stream without a global truth).

### 9.4 Editorial fixes in the draft (must-do before ch. 2 freeze)

1. **Section numbering**: 2.2 appears twice (`Identyfikacja interesariuszy` and `Analiza wymagań funkcjonalnych`); 2.3–2.5 are shifted. Renumber as in §9.1.
2. **Requirement IDs**: use Table 2.2 values everywhere (WN_02 = VRAM, WN_03 = false matches, WN_04 = context, WN_05 = deployment flexibility, WN_06 = scale, WN_07 = reproducibility). The Gemini transcript's labels are wrong — do not copy them into the thesis.
3. **Missing figure caption** `Rys. 2.2` (activity diagram) and `Rysunek 2.X` placeholder in 2.5.1 → number consistently (2.1 use case, 2.2 activity, 2.3 deployment, 2.4 component).
4. **Placeholder heading** "Dziedzina" in the ToC/body → remove.
5. **Table 2.1 priorities** are partly unreadable in the draft (MoSCoW column order); restate WF_01–WF_07 with explicit Must/Should and mark WF_07 as future.
6. **WN_01 wording**: it is an SLO per decision (p95), not a hard per-turn cutoff — state the measurement method (bench, hardware, batch size).
7. **"Tabela 1" vs "Tabeli 1"** and caption format: unify to "Tabela 1." and "Rysunek 1.1." per the thesis template.
8. **Theory claim about LoRA** ("pozwala na przeprowadzenie skutecznego procesu SFT na maszynach klasy konsumenckiej") — keep as literature statement, but add that this work does not train adapters.

### 9.5 Figures and tables to produce

| Artefact | Content | Source |
|---|---|---|
| Fig. 3.1 | Layered architecture (4 layers, S1/S2) | §3.2 |
| Fig. 3.2 | LPG ontology (labels, key edges, truth/belief/visibility) | A §1.2 |
| Fig. 3.3 | Read→Infer→Write sequence with retry + commit | §3.4 |
| Fig. 3.4 | Deployment (local/edge, compose) | §3.7 |
| Fig. 4.1 | Tick state machine (incl. ACTIVATE/BATCH) | B §2.1 |
| Fig. 4.2 | Visibility-filtered ego subgraph example (Kael) | A §1.2.9 |
| Fig. 4.3 | Gatekeeper transaction + outbox | B §6 |
| Fig. 4.4 | Two-agent conflict race timeline | B §4 |
| Fig. 5.1 | TTFT CDF (p50/p95/p99) | bench |
| Fig. 5.2 | Context tokens per turn vs budget | traces |
| Fig. 5.3 | Throughput vs activation ratio (50/200/1000 agents) | D §4.5 |
| Fig. 5.4 | GraphRAG vs vector vs full comparison | D §4.7 |
| Tab. 2.1/2.2 | Requirements (updated) | §2.2/2.3 |
| Tab. 3.1 | Component responsibilities | §3.3 |
| Tab. 3.2 | Conflict policies | §4.2 |
| Tab. 5.1–5.6 | TTFT, context, scale, baselines, ablations, cost | §7 |

### 9.6 Writing schedule

Weeks 1–4: freeze ch. 1 edits and ch. 2 (2.1–2.8) while M0–M3 run. Weeks 5–7: ch. 3 (design). Weeks 6–8: ch. 4 (implementation, written alongside M4–M7). Weeks 8–9: ch. 5 experiments. Week 10: conclusions, appendix, proofreading.

---

## 10. Open questions (need a decision)

| # | Question | Default if unanswered | Needed by |
|---|---|---|---|
| Q1 | Neo4j only, or dual-target Memgraph? | Neo4j 5 primary, Memgraph DDL path tested nightly | M1 |
| Q2 | Reference hardware for the SLO and VRAM claims | Single RTX 3060 12 GB / 32 GB RAM; CPU profile documented | M4 |
| Q3 | System 1 model choice (3B vs 7B) | 7B Q4_K_M; 3B as CPU fallback | M4 |
| Q4 | Include the optional web viewer? | Only if M8 finishes early; TUI is the committed evidence | M9 |
| Q5 | Is WF_05 (REST/WS) Must or Should? | Should, but implemented in M2 (cheap) | before ch. 2 freeze |
| Q6 | Visibility granularity beyond PUBLIC/OWNER/GROUP/LOCATION/SECRET? | Five values, extendable | M1 |
| Q7 | Does the thesis keep "1 000 agents" as a claim or as a scaling study? | Scaling study with measured curve; no real-time claim | ch. 5 |
| Q8 | Do we defend belief/truth separation as a contribution? | Yes — it is the mechanism behind poisoning containment | ch. 1/2 |
| Q9 | Is a remote provider a first-class supported mode or a dev convenience? | First-class: per-role configuration (`local` or `remote`), covered by WN_05 as deployment flexibility; the local profile remains the measured baseline and the trade-offs are documented | before ch. 3 |

---

## Appendix index

- **A — Data layer** (`architecture/part1-data-layer.md`): LPG ontology for the demo world and the 1 000-agent variant, truth/belief/visibility model, constraints/indexes, query library with budget, single-write-path templates, deterministic serialization, seed/migrations, data-layer tests.
- **B — Orchestrator** (`architecture/part2-orchestrator.md`): tick state machine and contracts, scale/activation model, concurrency/isolation/conflict resolution, validation chain and repair, gatekeeper and outbox, API, configuration, observability, test matrix.
- **C — Inference** (`architecture/part3-inference-ft.md`): inference port and backends, System 1/2 budgets, batched/cached inference, GraphRAG context composition, GBNF/guided decoding, prompt assets and versioning, deferred LoRA track, evaluation harness.
- **D — Simulation and evaluation** (`architecture/part4-sim-eval.md`): adapter protocol, demo scenario, CLI, optional viewer, scale and concurrency validation, test/CI setup, benchmark protocol, consistency checker, repo layout, 10-week schedule with per-milestone thesis artefacts.

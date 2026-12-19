# Source survey

Architect-owned snapshot of read-only whole-`src` surveys produced by the `src-surveyor` project
agent (`.pi/agents/src-surveyor.md`). This is planning input, not a gate contract and not cleanup
authorization. Cleanup candidates are only *noted for* [`TECH_DEBT.md`](TECH_DEBT.md) (cleaner-owned);
nothing here is approved work.

## Latest survey — 2026-12-19, `main` @ `80d2e85` (D30 `65791a0` + cleanup-D30 `182d207` included)

Scope: all 76 `.py` files under `src/socius_engine/**` (~10.6k LOC), read-only. The surveyor read
every file plus `tests/**`, `migrations/**`, `world/demo_v1.json`, `graph/cypher/**`, `Makefile`,
`pyproject.toml`, CLI entrypoints and the bench harness. No file was modified. Focus: the gaps behind
the owner's "make the slides true" decision — S2 commit path, belief/subjective memory, character
state, knowledge isolation, CLI/batching wiring. The previous survey (2026-12-19 @ `d369e6e`) is
superseded; it is in git history at `01d8e44`.

Status legend: `wired` · `partial` · `dead-candidate` · `stub`.

### Top findings

1. **S2 commit is a silent no-op.** `gatekeeper.py:261` builds `turn_id = session:tick:agent`, the
   S1 and S2 runners share `session_id=f"run:{seed}"` (`run.py:87,99`), S2 always reflects on
   `self.agents[0]` (`tick_engine.py:203`), and both gatekeepers default to `lease_owner="worker-0"`.
   When `agents[0]` committed that tick, S2 hits the `_TurnAudit.turn_key` replay branch
   (`writer.py:122-128`) and writes nothing; `MemorySynthesizer.run` discards the returned
   `TurnResult` and records the proposal as `VALIDATED`/`committed` (`synthesizer.py:226-236`).
   `tests/unit/test_synthesizer.py:26-37` stub the gatekeeper, so the real commit path is never
   exercised.
2. **S2 proposal kinds collapse to one reflection.** `validated_actions_for()` returns
   `ValidatedAction(kind="reflect", …)` for every allowed kind (`synthesizer.py:284-286`);
   `RELATIONSHIP_DELTA`, `TASK_CREATION`, `GLOBAL_EVENT` payloads/agent/scope are discarded and the
   write is `T9_idle` → a `reflection` Event only. `RELATIONSHIP_DELTA` proposals recorded as
   "committed" in `benchmarks/results/external/ab-armB-s2-final/summary.json` imply no `KNOWS` write.
3. **Subjective memory is contract-only.** `AgentDecision.memory_proposals`
   (`decision.py:232-250`) is validated (≤4, `TRUTH_FACT` refused) and string-scanned for Cypher
   tokens (`validators.py:104`) but never mapped by `gatekeeper.to_validated_actions`
   (`gatekeeper.py:50-136`) or written. `KNOWS_ABOUT` is created only by the seed loader
   (`seed.py:414-430`); `PERCEIVED` is never created anywhere in `src/`. `assert_fact` has no emitter,
   and `Writer._params` (`writer.py:238-271`) binds none of `T3_assert_fact.cypher`'s required
   parameters (`ParameterMissing`); `T3` also creates an Event with no `visibility` (C12) and no
   `CONFLICTS_WITH`/`Contradiction` (INV-15).
4. **Knowledge isolation has fail-open and rendering holes.** `ContextBuilder._authorised`
   (`context_builder.py:150-175`) returns the whole unfiltered slice when the root agent node is
   missing and filters **nodes** only while edges render from raw `ctx.edges` (`:134`);
   `PRAWDA`/`PRZEKONANIA` are split only by `fact.truth` (`:96-102`), so a believed `SECRET` fact is
   rendered as `PRAWDA` with no `via=/learn=/conf=` provenance (the renderer that emits provenance,
   `graph/serializer.py:81-87,192-199`, is not on the product path). S1 retrieves with
   `allowed_visibility=("PUBLIC",)` (`turn.py:352`) and never passes `group_keys` (`:381-383`), so
   `LOCATION`/`GROUP`-scoped nodes are invisible to S1.
5. **Character state is static and mostly unrendered.** `mood/energy/gold/traits` are seeded
   (`seed.py:61-64,180`) and `trust/affinity` on `KNOWS` (`:305,313-314`), but **no write template
   mutates any of them**; `traits` is rendered nowhere; `context_builder._edge_line` (`:372`) emits no
   edge properties so seeded `trust`/`affinity` never reach the prompt; `activation_signals.cypher:13`
   `a.mood_delta` is therefore permanently 0. `T8_change_relation` is reachable only from
   `conflict_suite.py:182`.
6. **Witness scoping does not exist.** `T2_speak` (`T2_speak.cypher`) writes the dialogue Event with
   `visibility='PUBLIC'`, participants = speaker + the single named target only, no `OCCURRED_AT`
   edge, no `PERCEIVED`/`KNOWS_ABOUT` for co-located listeners; there is no `_speak_recipients`.
   `recent_events.cypher` returns only events the agent `PARTICIPATED_IN`.
7. **Dead validation branch and unsafe commit path.** `expected_graph_version` is never passed to
   `SemanticValidator.validate` (`turn.py:737-739`, `validators.py:200,253`), so `E_CONTEXT_STALE` is
   unreachable on the product path. `INTERACT_WITH` verbs `OPEN|READ|USE|DESTROY` are in the schema
   and prompt but raise `NotImplementedError` inside `gatekeeper.to_validated_actions`
   (`gatekeeper.py:135`); `TurnRunner` catches only `TurnRejected` (`turn.py:857`), so such a
   decision aborts the tick/run.
8. **Tick riders.** Adapter events are ingested with `actor_id=str(raw.get("agent_id") or "")`
   (`tick_engine.py:79-99`), dropping `summary`/`location` and raising outside the `try` on an empty
   id; `on_tick_end`/`get_observations` are never called by core; batched branch silently skips all
   turns when the runner lacks `prepare` (`tick_engine.py:116-119`); `stage_ms={}`, `conflicts={}`,
   `commit_tx_id=None` are hard-coded (`:176-190`); `deadline_ms` is unused (TD-005, reserved);
   `T7_item_claim.cypher` does not set `Item.owner_id`.
9. **Batching and CLI parity.** `BatchCoordinator` is never constructed from `socius run`
   (`run.py:104-115`); `Makefile:29` passes `--batch-size 16 --scenario scale` which `run.py:39-52`
   does not accept; `common.scenario_path` (`:29-39`) loads only `demo`, so `gen-world` output
   (`gen_world.py:29-33`, JSON to a `*.yaml` path) is not loadable; `bench.py` builds no
   `MemorySynthesizer` (S2 key isolation exercised only by `socius run`/`ab_external.py`),
   `consistency_ok` is hard-coded `True` (`:274`), agent list is hard-coded (`:243`).
10. **S2 accounting leaks into the digest.** `system2_*` counters are sampled right after
    `create_task` (before the async body runs) and are inside `deterministic_digest()`
    (`decision.py:342-349` excludes only `system2_last_*`), so digest content can depend on S2 task
    completion timing.

### File inventory

| File | Purpose | Status |
|---|---|---|
| `src/socius_engine/__init__.py` | package version string | wired |
| `adapters/__init__.py` | re-exports benchmark baselines | wired (bench-only) |
| `adapters/baselines.py` | vector/full context baselines for `socius bench` | partial (bench only) |
| `api/__init__.py` | docstring-only placeholder | stub |
| `cli/__init__.py` | docstring | wired |
| `cli/commands/__init__.py` | docstring | wired |
| `cli/commands/bench.py` | benchmark matrix (`graphrag/vector/full` + ablations) | partial (no S2, hard-coded `consistency_ok`, hard-coded agents) |
| `cli/commands/common.py` | scenario path + migration/seed helper | wired (`demo` only) |
| `cli/commands/conflict_test.py` | concurrency race suite CLI | wired |
| `cli/commands/consistency.py` | C01–C14 + trace findings CLI | wired |
| `cli/commands/db.py` | `socius db init/reset` | wired |
| `cli/commands/gen_world.py` | procedural fixture writer (JSON) | partial (output not loadable; `.yaml` default path) |
| `cli/commands/init_world.py` | `socius init-world` | wired |
| `cli/commands/replay.py` | trace digest verification | wired (`--into-session` stub) |
| `cli/commands/run.py` | headless tick loop, S1/S2 wiring | wired (no batching, no `--batch-size`/scale) |
| `cli/commands/view.py` | text trace viewer | wired (`--tui` ignored) |
| `cli/main.py` | typer app, 9 commands registered | wired |
| `config/__init__.py` | settings re-export | wired |
| `config/settings.py` | pydantic-settings incl. `LLM_SYSTEM2_*` | wired (4 knobs unused: `max_queue_wait_ms`, `batch_size`, `cognitive_budget`, `consistency_interval`) |
| `domain/__init__.py` | domain re-exports | wired |
| `domain/actions.py` | action union + `MemoryProposal(Kind)` | wired (proposals contract-only) |
| `domain/decision.py` | decision/turn/report contracts + `deterministic_digest` | wired (6 models unreferenced) |
| `domain/diagnostics.py` | redaction + bounded rejection payloads | wired |
| `domain/enums.py` | closed vocabularies | wired |
| `domain/errors.py` | `ErrorCode`/`Conflict`/`TurnRejected` taxonomy | wired (11+ codes never raised) |
| `domain/ids.py` | UUIDv7 helper | wired |
| `domain/invariants.py` | INV-01..15 table | wired (documentation-grade; registry unused) |
| `domain/models.py` | SSoT entity models | wired (several classes never instantiated in `src/`) |
| `domain/ontology.py` | key grammar + `WorldFixture` seed schema | wired |
| `domain/predicates.py` | predicate whitelist + hop maps | wired |
| `domain/settlement.py` | pure settlement predicate + `resolve_give_recipient` | wired |
| `domain/task_fsm.py` | task transition table | wired (`assert_transition` tests only) |
| `domain/validation.py` | `ValidationResult`/`ValidationErrorReport` | wired |
| `domain/writes.py` | `ValidatedAction/Turn/WriteOutcome` | wired (`promote_fact|retract_fact|create_task` unused) |
| `graph/__init__.py` | graph re-exports | wired |
| `graph/budget.py` | node/edge ranking + `select` | wired (`Budget.max_tokens` unused) |
| `graph/connection.py` | async driver/`Neo4jConnection` | wired |
| `graph/dialect.py` | Neo4j/Memgraph DDL translation | partial (`for_uri`/`detect_dialect` unused) |
| `graph/maintenance.py` | reset/counts/admin escape hatch | wired |
| `graph/migrations.py` | checksum-locked migration runner | wired (immutability path untested) |
| `graph/queries.py` | static Cypher registry + param builders | wired |
| `graph/repository.py` | typed reads (`ego_subgraph`, `open_tasks`, `recent_events`, `activation_signals`, `run_check`) | wired (2 readers dead: `agent_core`, `neighbours_s2`; inline Cypher at `:78,145-147,220`) |
| `graph/retriever.py` | visibility-filtered retrieval + budget trim | wired (`render`/`render_with_budget` dead) |
| `graph/seed.py` | idempotent fixture loader, belief/edge seeding | wired |
| `graph/serializer.py` | line grammar renderer with belief provenance | dead-candidate on product path |
| `graph/snapshot.py` | `GraphContext`/lock tokens/checksum | wired |
| `graph/writer.py` | sole mutation path, audit, leases, templates | wired (unimplemented kinds, `_params` gaps, T3) |
| `inference/__init__.py` | inference re-exports | wired |
| `inference/capabilities.py` | capability/outcome contracts | wired |
| `inference/client.py` | OpenAI-compatible HTTP client, SSE, retries | wired |
| `inference/errors.py` | retryable/final error types | wired |
| `inference/factory.py` | role-scoped client factory (`s1`/`s2` key isolation) | wired (`run.py`/`ab_external.py` only) |
| `inference/grammar.py` | GBNF load/hash helpers | dead-candidate |
| `inference/mock.py` | scripted-response mock client | wired |
| `orchestrator/__init__.py` | orchestrator re-exports | wired |
| `orchestrator/activation.py` | deterministic ACTIVE/ROUTINE selection | wired |
| `orchestrator/batching.py` | chunked batch coordinator | partial (bench + tests only) |
| `orchestrator/conflict_suite.py` | 6 concurrency scenarios | partial (CLI/tests only; only `change_relation` caller) |
| `orchestrator/consistency.py` | invariant sweep + trace findings | wired (CLI) |
| `orchestrator/context_builder.py` | S1/S2 prompt assembly under token budget | wired (isolation/rendering gaps above) |
| `orchestrator/event_queue.py` | dedup/priority/freeze queue | wired |
| `orchestrator/executor.py` | decision → `DispatchCommand`/`WorldCommand` | wired |
| `orchestrator/gatekeeper.py` | S1 action mapping + lease/version guard | wired (`NotImplementedError` verbs, turn-id collision, no belief mapping) |
| `orchestrator/synthesizer.py` | System 2 narrator + proposal validation | partial (findings 1, 2, 10) |
| `orchestrator/tick_engine.py` | tick state machine, S2 spawn, dispatch | wired (findings 8, 10) |
| `orchestrator/turn.py` | S1 turn pipeline (retrieve→infer→validate→commit→dispatch) | wired (`memory_proposals` dropped, `expected_graph_version` unpassed) |
| `orchestrator/validators.py` | grammar + semantic validation | wired (`expected_graph_version` branch dead) |
| `simulation/__init__.py` | simulation re-exports | wired |
| `simulation/adapter.py` | adapter contract + `NullAdapter` | wired (`get_observations`/`on_tick_end` uncalled by core) |
| `simulation/rng.py` | deterministic seeds + single clock source | wired |
| `simulation/scripted.py` | reference zero-player village adapter | wired |
| `simulation/scripted_inference.py` | deterministic fake model for bench/evidence | partial (bench only, hard-coded demo ids) |
| `simulation/worldgen.py` | procedural fixture generator | partial (output not loadable) |
| `telemetry/__init__.py` | telemetry re-exports | wired |
| `telemetry/timing.py` | re-export of clock helpers | dead-candidate (no consumer) |
| `telemetry/tracing.py` | JSONL trace writer | wired (no direct test) |

### Triage (decided in this pass — owner decision 2026-12-19: "make the slides true", top priority)

The gaps are split into an ordered six-gate **slide-truth roadmap** recorded in
[`TASKS.md`](TASKS.md) and briefed in [`BACKLOG.md`](BACKLOG.md) § "Slide-truth roadmap":

- **D34** (promoted, active) — S2 reflection identity and honest commit: finding 1 and 10.
- **D36** — knowledge isolation and tick correctness: findings 4, 7, 8.
- **D35** — subjective memory: belief/perception write surface, witness scoping, `T3`/`T7` fixes:
  findings 3, 6 (plus the `PRAWDA`/`PRZEKONANIA` provenance rendering from finding 4 if not already
  fixed in D36).
- **D38** — relationship dynamics and S2 long-term memory: finding 2 + S2 context selection +
  `T8_change_relation` reachability.
- **D39** — character: traits in context, needs/mood/energy dynamics: finding 5.
- **D37** — product-CLI parity (batching, `gen-world`, bench honesty) and test-gap closure: finding 9.

**Slide wording (not code):** "Event Sourcing" stays inaccurate regardless of these gates — the tree
records an event log plus deterministic replay from the recorded trace, and state is a mutable
versioned graph, not a fold of events. Recommended: reword the slide; optional **D40** in
`BACKLOG.md` if proper event sourcing is ever wanted.

**Cleanup candidates — noted for `TECH_DEBT.md` (cleaner-owned), not authorized here:**
`graph/dialect.py` (`for_uri`/`detect_dialect` unused); `inference/grammar.py` (no `.gbnf` artefact);
`telemetry/timing.py` (no consumer); `api/__init__.py` + `settings.api_cors_origins`; dead readers
`repository.agent_core`/`neighbours_s2`; `GraphRAGRetriever.render*`; `ScriptedAdapter.world_fixture_payload`;
`simulation/scripted.py` write-only `_seed`/`_event_cursor`; `Domain/decision.py` unreferenced
`TaskProposal`/`RelationshipDelta`/`AgentContext`/`Subgraph*`/`BatchResult`/`System2Reflection`;
`config/settings.py` unused knobs; `domain/errors.py` never-raised codes; `context_builder.py:340`
no-op; `writer.py` inline Cypher vs `graph/cypher/**`; `repository.py` inline Cypher;
`batching.py:4`/`event_queue.py:3` docstring mismatches; `domain/invariants.py` registry with no
consumer.

## How to refresh

```text
/survey-src [optional focus]
```

The surveyor is read-only: it inventories every `src/socius_engine/**/*.py` file as
`wired` / `partial` / `dead-candidate` / `stub`, with `file:line` evidence and suggestions.
The architect triages actionable items into `TASKS.md` / `BACKLOG.md`; cleanup candidates are routed
through `TECH_DEBT.md` and the cleaner.

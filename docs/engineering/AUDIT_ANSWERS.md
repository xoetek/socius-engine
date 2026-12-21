Gate: D49
Round: D49-R1
Status: READY_FOR_AUDIT

# D49-R1 — movement realism (CONNECTS routes, journeys, engine arrival, transit state)

Implementer handoff for D49 in worktree `.worktrees/d49-movement-realism`, branch
`feature/d49-movement-realism`. Contract root is `main` (`docs/engineering/TASKS.md`);
implementation commit **`adb4834678f4fb1b6b1a637c9074e90d7f429f1d`** (on top of branch base
`51157424262fe46d6a4d1624508d23bbc6a69471`). The evidence commit on this branch adds only
`benchmarks/results/**` and this file.

**Subagents used:** none this round (lead implementer). All edits were in the authorized
`domain/`, `graph/`, `orchestrator/`, `tests/`, `world/demo_v1.json` and `benchmarks/results/`
surface, plus the necessary companion edits listed in A9 (no `automation/**`, `TASKS.md`,
`BACKLOG.md`, `AUDIT_REPORT.md`, `README.md`, `docs/thesis/**`, DOCX, `benchmarks/harness/**` or
`migrations/**`).

**Main-sync note (same sandbox constraint as D48):** `main` advanced with **docs-only** commits
`51eab93`, `9a13adc`, `b4a7976`, `5a4eb85`, `11eaa7b` (TASKS/BACKLOG records) while this work ran.
A local `git merge main` fails with:

```text
error: unable to unlink old 'docs/engineering/BACKLOG.md': Operation not permitted
error: unable to unlink old 'docs/engineering/TASKS.md': Operation not permitted
Merge with strategy ort failed.
```

Those two files are in the role sandbox's `denyWrite` list and are architect-owned; there is no
code conflict. The conductor `main_sync` (or architect) must merge current `main` before audit,
exactly as recorded for D48-R1.

---

## A1 — K1 fixture/edge validation + CONNECTS seeding — PASS

- **Claim:** `EdgeSeed.travel_ticks` is optional; a `CONNECTS` edge requires an int in `1..10`
  (bool/float/string rejected), rejects self-loops, and both endpoints must be existing fixture
  `Location` keys (`ValueError` at fixture load, never a silent seed). Any non-`CONNECTS` edge
  carrying a non-null `travel_ticks` is rejected. `world/demo_v1.json` adds exactly one
  `CONNECTS karczma↔rynek travel_ticks:2 since_tick:0`, seeded by `graph/seed.py` as one stored
  symmetric edge (`travel_ticks`, `since_tick`, `valid_to_tick=NULL`); `repository.routes()` reads
  it through static `read/routes.cypher` (both directions from one stored edge).
- **Code:** `src/socius_engine/domain/ontology.py:139-175,363-382` (`EdgeSeed` rules + fixture
  location endpoint validation); `src/socius_engine/graph/seed.py:377-399`;
  `src/socius_engine/graph/cypher/read/routes.cypher:1-4`;
  `src/socius_engine/graph/repository.py:83-95`; `world/demo_v1.json:19`.
- **Tests:** `tests/unit/test_d49_movement.py:109`
  `test_demo_fixture_declares_one_connects_edge_with_ticks`, `:133`
  `test_connects_edge_fixture_validation_rejects_bad_input` (missing/0/11/bool/string/unknown
  endpoints/self-loop/non-CONNECTS with ticks), `:140`
  `test_connects_travel_ticks_accepts_bounds_1_and_10`; integration
  `tests/integration/test_d49_movement.py:173`
  `test_seed_connects_route_is_symmetric_and_single_stored` (one stored edge, both route
  directions, rendered exit).
- **Command/output:** `1014 passed in 3.34s` unit/contract/e2e and `155 passed in 17.64s`
  integration/concurrency (A8).

## A2 — K2 route helper + typed validator refusals — PASS

- **Claim:** pure `find_route` is symmetric (one CONNECTS edge serves both directions), returns
  the minimum total-tick path (Dijkstra by tick sum, not hop count), breaks equal-cost ties by the
  lexicographically smallest location-key sequence, and returns `None` when unreachable.
  `SemanticValidator` rejects unknown locations `E_REF_UNKNOWN_NODE`, same-place movement with
  repairable `E_ALREADY_THERE`, reachable check failure with live `E_LOCATION_UNREACHABLE`, and
  in-transit turns (`MOVE_TO` and co-location-dependent `DROP`/`USE`/`GIVE`/`TAKE`/`PAY_GOLD`)
  with repairable `E_IN_TRANSIT`. Production route data comes from `repository.routes()` via
  `routes.cypher` and is passed through `TurnRunner.prepare` → validator/gatekeeper; gatekeeper
  maps `move` with `to_key`, `travel_ticks`, `path`, and an actor/origin/destination summary.
- **Code:** `src/socius_engine/domain/ontology.py:195-232` (`find_route`);
  `src/socius_engine/domain/errors.py:64-67`; `src/socius_engine/domain/predicates.py:58`
  (`Location` traversal includes `CONNECTS` so exit neighbours are in the snapshot);
  `src/socius_engine/orchestrator/validators.py:206-221,361-470`;
  `src/socius_engine/orchestrator/gatekeeper.py:98-190,405-469`;
  `src/socius_engine/orchestrator/turn.py:550-561,1020-1033,1126-1135`.
- **Tests:** `tests/unit/test_d49_movement.py:151`
  `test_find_route_is_symmetric_and_returns_direct_route`, `:161`
  `test_find_route_minimises_total_ticks_not_hop_count`, `:173`
  `test_find_route_breaks_equal_cost_ties_by_lexicographic_key_sequence`, `:185`
  `test_find_route_unreachable_returns_none`, `:191`
  `test_validator_location_unreachable_already_there_and_same_place`, `:250`
  `test_validator_in_transit_refusals_are_typed_and_repairable`, `:258`
  `test_gatekeeper_in_transit_refuses_co_location_dependent_mapping`, `:272`
  `test_gatekeeper_maps_move_with_route_ticks_and_path`.
- **Command/output:** `1014 passed in 3.34s` unit/contract/e2e; `155 passed in 17.64s`
  integration/concurrency (A8).

## A3 — K3 departure template (`T18_move`) — PASS

- **Claim:** `T18_move.cypher` replaces `T1_move.cypher` (removed): it keeps the Agent optimistic
  version CAS, closes the open `LOCATED_IN` (`valid_to_tick=$tick`, edge version bump), sets
  `moving_to`, `moving_from`, `arrival_tick = T + travel_ticks`, `travel_ticks`, deterministic
  `moving_path`, and writes one PUBLIC `kind='movement'` Event keyed `e_<turn_id>:move` with
  `OCCURRED_AT` the origin, actor participant, co-located witnesses, and a summary naming actor,
  origin and destination. Same-turn replay is a no-op via the writer idempotency ledger; a stale
  Agent version is `E_STALE_SNAPSHOT`.
- **Code:** `src/socius_engine/graph/cypher/write/T18_move.cypher:1-34` (old `T1_move.cypher`
  deleted); `src/socius_engine/graph/writer.py:35,56,76,90,479-520,659`;
  `src/socius_engine/domain/writes.py:22-26` (`arrive` literal alongside `move`).
- **Tests:** integration `tests/integration/test_d49_movement.py:197`
  `test_full_departure_arrival_flow_command_once_and_replay_noop` (closes `LOCATED_IN`, journey
  props, movement Event at origin with origin witnesses, replay no-op);
  `:443` `test_stale_departure_agent_version_is_stale_snapshot`; unit
  `tests/unit/test_d49_movement.py:297` `test_writer_move_and_arrive_templates_and_params`.
- **Command/output:** `155 passed in 17.64s` integration/concurrency (A8).

## A4 — K4 arrival step (`T19_arrive`) — PASS

- **Claim:** at the start of every tick, after the S2 barrier and before OBSERVE, `TickEngine`
  runs a deterministic arrival pass (`repository.due_arrivals` over static `arrivals.cypher`).
  Each due/overdue arrival commits through the gatekeeper with lease owner `move-worker` and
  per-agent namespace `move:<agent>:<arrival_tick>`, using `T19_arrive.cypher`: Agent version CAS,
  fresh `LOCATED_IN` to `moving_to`, journey properties cleared, Event key exactly
  `e_move:<agent>:<arrival_tick>:arrive` (`kind='movement'`, PUBLIC, `OCCURRED_AT` destination,
  co-located witnesses). Arrival does not advance the S1 think clock, so the arriving agent can
  act at its arrival tick. A failure is appended to `engine.arrival_errors` and counted on
  `TickReport.arrival_errors` (cumulative, digest-excluded); the tick never aborts and the agent
  stays in transit for retry on the next tick. The arrival emits no dispatch command (only the
  departure MOVE command exists).
- **Code:** `src/socius_engine/orchestrator/tick_engine.py:84-85,225,242-244,393,442-572`;
  `src/socius_engine/graph/cypher/write/T19_arrive.cypher:1-34`;
  `src/socius_engine/graph/cypher/read/arrivals.cypher:1-11`;
  `src/socius_engine/graph/writer.py:36,56,76,90,189-197,522-547`;
  `src/socius_engine/domain/decision.py:303,386`.
- **Tests:** unit `tests/unit/test_d49_movement.py:526`
  `test_arrival_pass_runs_after_s2_barrier_before_observe_and_uses_move_identity` (order
  `s2 → arrival → commit → observe`, `move-worker`, `move:kael:1`, lock token),
  `:563` `test_arrival_error_is_counted_surfaced_and_never_aborts_the_tick`; integration
  `tests/integration/test_d49_movement.py:197` (arrival at T+2, props cleared, arrival Event
  key/fields/witnesses, act at arrival tick, replay no-op), `:475`
  `test_arrival_failure_is_counted_not_fatal_and_retries_next_tick` (stale-version failure counted,
  still in transit, next-tick retry succeeds).
- **Command/output:** `1014 passed in 3.34s` unit/contract/e2e; `155 passed in 17.64s`
  integration/concurrency (A8).

## A5 — K5 C05, transit exclusion, visibility and co-location refusals — PASS

- **Claim:** `C05_location_cardinality.cypher` now accepts an alive agent with exactly one open
  `LOCATED_IN` and no transit state, or no open `LOCATED_IN` with both `moving_to` and
  `arrival_tick` set; a non-alive agent has none (and no transit state). `INV-05` and the checker
  rule text follow. `activation_signals.cypher` exposes `in_transit`; the scheduler returns score
  0, reason `transit` for travelling agents before cooldown/event/asleep/anti-starvation logic, so
  the anti-starvation floor never wakes them. In-transit agents have no open `LOCATED_IN`, so they
  are absent from location joins, witness snapshots and co-location preconditions. A turn that
  somehow arises in transit gets repairable `E_IN_TRANSIT` for `MOVE_TO` and
  `DROP`/`USE`/`GIVE`/`TAKE`/`PAY_GOLD`; other agents' `PAY_GOLD`/`GIVE` to a transit agent are
  refused by the normal co-location checks.
- **Code:** `src/socius_engine/graph/cypher/checks/C05_location_cardinality.cypher:1-9`;
  `src/socius_engine/domain/invariants.py:49-57`;
  `src/socius_engine/orchestrator/consistency.py:24`;
  `src/socius_engine/graph/cypher/read/activation_signals.cypher:16-18`;
  `src/socius_engine/orchestrator/activation.py:52,101-106`;
  `src/socius_engine/orchestrator/tick_engine.py:1077-1087`;
  `src/socius_engine/orchestrator/validators.py:361-381`;
  `src/socius_engine/orchestrator/gatekeeper.py:145-154`.
- **Tests:** unit `tests/unit/test_d49_movement.py:423`
  `test_scheduler_excludes_in_transit_agent_from_events_and_anti_starvation`, `:441`
  `test_activation_signal_query_reports_in_transit_from_journey_props`, `:604`
  `test_c05_text_and_tick_digest_arrival_errors_exclusion`; integration
  `tests/integration/test_d49_movement.py:379`
  `test_in_transit_agent_has_no_visibility_and_effects_are_refused` (not an event witness, no
  location/co-location, all six `E_IN_TRANSIT` actions refused without writes,
  `PAY_GOLD`/`GIVE` co-location refusals, C05 clean), `:527`
  `test_c05_accepts_transit_and_rejects_broken_location_states`.
- **Command/output:** `1014 passed in 3.34s` unit/contract/e2e; `155 passed in 17.64s`
  integration/concurrency (A8).

## A6 — K6 context `MIEJSCE` exits + prompt/hint truthfulness — PASS

- **Claim:** `ContextBuilder` renders the current location's exits with travel ticks in
  deterministic lexicographic order as `|wyjscia=<key>(<ticks>),...` on its `MIEJSCE` line (from
  the committed `CONNECTS` routes passed by `TurnRunner.prepare`, or `CONNECTS` edges in a unit
  slice); non-current `MIEJSCE` lines and existing `AGENT` lines are unchanged. `SYSTEM_PROMPT`
  and the JSON-object contract hint explain that `MOVE_TO` takes ticks and cannot be cancelled or
  redirected mid-journey, and advertise no new verbs.
- **Code:** `src/socius_engine/orchestrator/context_builder.py:110,137-144,407-432,489-498`;
  `src/socius_engine/orchestrator/turn.py:184-193,551-561,778-781`.
- **Tests:** unit `tests/unit/test_d49_movement.py:339`
  `test_context_renders_current_location_exits_in_deterministic_order`, `:376`
  `test_context_accepts_connects_edges_without_explicit_routes`, `:392`
  `test_prompt_and_hint_explain_move_takes_ticks_and_cannot_be_cancelled`; integration
  `tests/integration/test_d49_movement.py:173` (seeded route rendered as `wyjscia=rynek(2)`).
- **Command/output:** `1014 passed in 3.34s` unit/contract/e2e; `155 passed in 17.64s`
  integration/concurrency (A8).

## A7 — K8 mock re-stamp + recorded provider pair — PASS

- **Mock re-stamp at implementation commit `adb4834`, `dirty=False`:**

```text
$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 \
    UV_CACHE_DIR="$PWD/.venv/.cache/uv" .venv/bin/socius bench \
    --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 \
    --out benchmarks/results
bench complete 30 runs → benchmarks/results/summary.csv

$ ... .venv/bin/socius bench --scenarios demo --configs graphrag --seeds 1,2,3,4,5 \
    --horizons 50,200 --ablations activation,batching,grammar \
    --out benchmarks/results/ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv

benchmarks/results/summary.csv 30 {'adb4834678f4fb1b6b1a637c9074e90d7f429f1d'} {'False'} {'True'} {'0'}
benchmarks/results/ablations/summary.csv 40 {'adb4834678f4fb1b6b1a637c9074e90d7f429f1d'} {'False'} {'True', 'False'} {'0', '1'}
```

  All 30 summary rows are `consistency_ok=True`, `degraded=0`; the 40 ablation rows retain the
  pre-existing activation-ablation `E_TASK_REQUIREMENT_UNMET` degraded=1 rows (now 30/10 split).

- **Recorded provider pair (summaries committed; raw traces stay gitignored):**

```text
base:      benchmarks/results/external/ab-armB-d49-base/summary.json
           commit 51157424262fe46d6a4d1624508d23bbc6a69471  dirty=false  80/80 ticks
           (run from `/tmp/d49-base`: `git init` + fetch/checkout of 5115742, `.env` copied)
treatment: benchmarks/results/external/ab-armB-d49/summary.json
           commit adb4834678f4fb1b6b1a637c9074e90d7f429f1d  dirty=false  80/80 ticks
both:      seed 42, model deepseek-flash -> DeepSeek-V4.1-Flash, --s2 --capture-rejections,
           reset_verified=true, max_context_tokens=1200, max_decision_tokens=1600,
           retries=2, ttft_deadline_ms=30000, timeout_ms=60000, S2 enabled on the same resolved model
```

```text
$ cd /tmp/d49-base && NEO4J_URI=bolt://127.0.0.1:7688 NEO4J_USER=neo4j \
    NEO4J_PASSWORD=testpass NEO4J_DATABASE=neo4j PYTHONPATH=/tmp/d49-base/src \
    .../.worktrees/d49-movement-realism/.venv/bin/python \
    benchmarks/harness/ab_external.py --arm B_d49_base --ticks 80 --seed 42 --s2 \
    --capture-rejections --out benchmarks/results/external/ab-armB-d49-base

$ NEO4J_URI=bolt://127.0.0.1:7688 NEO4J_USER=neo4j NEO4J_PASSWORD=testpass \
    NEO4J_DATABASE=neo4j UV_CACHE_DIR="$PWD/.venv/.cache/uv" .venv/bin/python \
    benchmarks/harness/ab_external.py --arm B_d49 --ticks 80 --seed 42 --s2 \
    --capture-rejections --out benchmarks/results/external/ab-armB-d49
```

| Metric | `B_d49_base` (`5115742`) | `B_d49` (`adb4834`) |
|---|---:|---:|
| ticks / wall_s | 80/80, 1590.80 | 80/80, 611.95 |
| turns | 129 | 73 |
| degraded | 49 | 30 |
| attempts | 196 | 88 |
| `MOVE_TO` committed | 0 | 8 |
| `MOVE_TO` refused by code | `E_REF_UNKNOWN_NODE` (`/action/target_location_id`) 12 | `E_IN_TRANSIT` 0, `E_LOCATION_UNREACHABLE` 0, `E_ALREADY_THERE` 0 |
| departures | n/a (pre-D49 instant relocation) | 8 (ticks 14, 21, 27×2, 48, 50, 69, 71) |
| arrivals within horizon (80 ticks) | n/a | 8 (all at departure+2: 16, 23, 29×2, 50, 52, 71, 73) |
| agents still in transit at tick 80 | n/a | 0 |
| committed `WAIT` commands (`metrics.actions.WAIT`) | 8 (`13`) | 2 (`2`) |
| `E_IN_TRANSIT` / `E_LOCATION_UNREACHABLE` / `E_ALREADY_THERE` attempts | n/a (codes introduced by D49) | 0 / 0 / 0 |

- **Interpretation (observational only):** in the treatment sample the model committed 8 journeys
  (Barris and Kael each walked karczma→rynek→karczma repeatedly), all 8 arrivals completed within
  the 80-tick horizon, and no agent was still in transit at tick 80. No movement refusal code
  appeared in the treatment sample; the deterministic integration tests are the mechanism evidence
  for refusals. The treatment also had fewer turns/degraded/attempts than the base sample, but
  this single pair is not a quality claim (random/sampled provider behaviour and different
  sampled action mixes).
- **Caveat:** single seed (42), single provider alias (`deepseek-flash` / resolved
  `DeepSeek-V4.1-Flash`, alias behaviour can change), one sample per arm; numbers are
  observability, not statistical claims.

## A8 — no regression — PASS

- **Lint/format:** `UV_CACHE_DIR="$PWD/.venv/.cache/uv" .venv/bin/ruff check .` →
  `All checks passed!`; `.venv/bin/ruff format --check .` → `218 files already formatted`.
- **Typed check:** `MYPY_CACHE_DIR="$PWD/.venv/.cache/mypy" .venv/bin/mypy --strict
  src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator
  src/socius_engine/inference` → `Success: no issues found in 50 source files`.
- **Unit/contract/e2e:** `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest
  tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` → `1014 passed in
  3.34s`.
- **Unit coverage:** `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest
  tests/unit -q --cov=socius_engine --cov-fail-under=60 -p no:cacheprovider` → `Required test
  coverage of 60% reached. Total coverage: 81.25%`.
- **Integration/concurrency (real Neo4j 5.26):** `PYTHONPATH=/tmp/d41-shim
  D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY
  .venv/bin/python -m pytest tests/integration tests/concurrency -o addopts="" -q
  -p no:cacheprovider` → `155 passed in 17.64s`.
- **`make audit`:** `audit: 0 fail, 1 warn, 6 info` before the evidence commit (bench stamp equals
  implementation HEAD); after the evidence commit the same command reports `0 fail, 1 warn, 8
  info` with both bench rows `INFO … stamped adb4834…; only docs/artefacts changed since`. The
  single WARN is the documented TD-010 DOCX checkout-mtime artefact (not a FAIL); both benchmark
  rows are clean and committed at `adb4834` with `dirty=False`.
- **Main-sync:** local `git merge main` is blocked by the sandbox's `denyWrite` on architect-owned
  `docs/engineering/TASKS.md` and `BACKLOG.md` (see top note); `main` advanced only with docs
  commits, so there is no code conflict for the conductor `main_sync`/architect.

## A9 — scope boundary — PASS (with necessary companion edits noted)

- Changed paths vs `main` (committed implementation + evidence):
  - `src/socius_engine/domain/{__init__,decision,errors,invariants,ontology,predicates,writes}.py`
  - `src/socius_engine/graph/cypher/checks/C05_location_cardinality.cypher`
  - `src/socius_engine/graph/cypher/read/{activation_signals,arrivals,routes}.cypher`
  - `src/socius_engine/graph/cypher/write/{T18_move,T19_arrive}.cypher` (new);
    `T1_move.cypher` removed
  - `src/socius_engine/graph/{repository,seed,writer}.py`
  - `src/socius_engine/orchestrator/{activation,conflict_suite,consistency,context_builder,executor,gatekeeper,tick_engine,turn,validators}.py`
  - `src/socius_engine/simulation/scripted_inference.py`
  - `world/demo_v1.json`
  - `tests/**` (new `test_d49_movement.py` unit/integration; existing unit/integration tests
    updated for the new fixture route, transit semantics and T18 deprecation)
  - `benchmarks/results/{summary,ablations/summary}.{csv,json}` (allowed `ImplementerWrite:
    benchmarks/results`)
  - `benchmarks/results/external/ab-armB-d49-base/summary.json`,
    `benchmarks/results/external/ab-armB-d49/summary.json`
  - `docs/engineering/AUDIT_ANSWERS.md`
- **Companion-edit justification:** `domain/writes.py` adds the `arrive` `WriteActionKind`;
  `domain/__init__.py` exports `Route`/`RouteEdge`/`find_route`; `domain/predicates.py` adds
  `CONNECTS` to the `Location` hop map so exit-neighbour Locations are in the agent's retrieval
  snapshot (otherwise `MOVE_TO l:rynek` would be `E_REF_UNKNOWN_NODE` for an agent at karczma);
  `orchestrator/conflict_suite.py` updates the move-LWW race to the new departure params and C05
  transit invariant; `simulation/scripted_inference.py` updates the mock fixture's existing
  "walk to market and back" to `t2 rynek`, `t4 karczma` so the re-stamped mock matrix does not
  degrade every run on the newly-live `E_ALREADY_THERE` rule (mock fixture only; no product
  contract change). No `automation/**`, `tools/**`, `migrations/**`, `benchmarks/harness/**`,
  `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `README.md`, `docs/thesis/**` or DOCX edit; no
  second worktree; no merge/push of `main`; raw traces not committed.

## A10 — determinism — PASS

- **Claim:** departure Event key is content-derived `e_<turn_id>:move`; arrival Event key is the
  fixed content-derived `e_move:<agent>:<arrival_tick>:arrive`; arrival decision/context ids use
  `deterministic_uuid(session, namespace, tick, agent, ...)`; no wall clock or RNG enters journey
  state or keys. Departure and arrival replay are no-ops via the writer idempotency ledger + Agent
  version CAS + fixed arrival Event key; `due_arrivals` after a successful arrival returns no row.
  `TickReport.arrival_errors` is cumulative diagnostics and excluded from
  `deterministic_digest()`, leaving the digest of a no-move tick unchanged.
- **Code:** `src/socius_engine/graph/cypher/write/T18_move.cypher:13` (path/props/key),
  `T19_arrive.cypher:17` (arrival key); `src/socius_engine/graph/writer.py:136-141,264-270`;
  `src/socius_engine/orchestrator/tick_engine.py:484,510-548`;
  `src/socius_engine/domain/decision.py:303,386`;
  `src/socius_engine/graph/cypher/read/arrivals.cypher:1-11`.
- **Tests:** integration `tests/integration/test_d49_movement.py:197` (departure + arrival replay
  no-ops, keys/version/event counts stable), `:475` (failure retry + one arrival Event);
  unit `tests/unit/test_d49_movement.py:526` (deterministic arrival decision/identity fields),
  `:604` (`arrival_errors` excluded from digest; model dump carries it as diagnostics); existing
  `tests/e2e/test_determinism.py`, `tests/unit/test_tick_engine.py` and trace replay tests in
  `1014 passed in 3.34s`.
- **Command/output:** `1014 passed in 3.34s` unit/contract/e2e; `155 passed in 17.64s`
  integration/concurrency; provider traces digest-verified by the harness at capture (summaries
  recorded both arms completed 80/80 with `reset_verified=true`).

## Open questions

None for D49. Main is ahead with docs-only TASKS/BACKLOG commits; conductor `main_sync` or the
architect must merge current `main` into this branch before audit (local merge blocked by the
role sandbox's architect-file `denyWrite`, no code conflict).

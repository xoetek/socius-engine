Gate: D48
Round: D48-R1
Status: READY_FOR_AUDIT

# D48-R1 — typed world effects (DROP/USE/PAY_GOLD, placement, delivery guard, fixture)

Implementer handoff for D48 in worktree `.worktrees/d48-typed-world-effects`, branch
`feature/d48-typed-world-effects`. Contract `main` was merged at `00975a7` (through `6aac9c0`,
including the E11 amendment `c0c94c2`). During the provider runs `main` advanced twice with
**docs-only BACKLOG commits** (`28bfe73`, `b0048af`); a local `git merge main` in this role fails
with `EPERM unable to unlink old 'docs/engineering/BACKLOG.md'` because the role sandbox denies
writing architect-owned files outside `ImplementerWrite`. There is no code conflict; the conductor
`main_sync` (or architect) must merge current `main` before audit.
Treatment implementation commit: `e43bca08d4148883cbd399ba2db79907a0c8d8e7` (on top of the initial
D48 implementation `0d0af67`; adds the E11 missing-verb refusal). Evidence + mock re-stamp +
provider summaries are committed in the final evidence commit.

**Subagents used:** none in this round (lead implementer). All edits stayed in
`domain/`, `graph/`, `orchestrator/`, `tests/`, `world/demo_v1.json`,
`benchmarks/results/` and this file. No `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`,
`README.md`, `automation/**`, `docs/thesis/**`, DOCX, `benchmarks/harness/**`,
`migrations/**` or workflow file was edited.

---

## A1 — T1 output contract, truthful hints, E11 missing-verb refusal — PASS

- **Claim:** `SUPPORTED_INTERACT_VERBS = {"TAKE", "GIVE", "USE", "DROP"}` (exact); `InteractWith.verb`
  is the schema literal including `DROP`; `PayGold` is in `AgentAction` with
  `target_agent_id: NonEmpty` and `amount: int` in `1..1000` (bool rejected); `OPEN`/`READ`/`DESTROY`
  remain repairable `E_VERB_UNSUPPORTED`; `SYSTEM_PROMPT` and the JSON-object contract hint advertise
  only the real actions/verbs (`TAKE|GIVE|USE|DROP`, `PAY_GOLD`) and not `OPEN`/`READ`/`DESTROY`;
  E11: the legacy flat-action coercion no longer defaults a missing/empty `verb` to `"USE"`, and a
  missing/empty verb is a repairable `E_SCHEMA_MISSING_FIELD` with pointer `/action/verb`.
- **Code:** `src/socius_engine/domain/actions.py:60-78,111-114`;
  `src/socius_engine/orchestrator/validators.py:149,277-291,384-395`;
  `src/socius_engine/orchestrator/turn.py:180-190,684-692,748-762`.
- **Tests:** `tests/unit/test_d48_world_effects.py:126`
  `test_supported_verbs_are_exactly_take_give_use_drop`, `:131`
  `test_pay_gold_schema_bounds_and_rejects_bool`, `:152`
  `test_prompt_and_hint_advertise_only_the_real_effects`, `:176`
  `test_missing_or_empty_verb_is_never_invented_and_rejected_as_missing_field`, `:235`
  `test_missing_verb_payload_degrades_without_performing_use` (flat legacy payload missing `verb`
  never reaches the gate and records `E_SCHEMA_MISSING_FIELD` `/action/verb` on all three attempts),
  `:426` `test_unsupported_verbs_remain_open_read_destroy`; existing
  `tests/unit/test_d41_decision_contract.py:586,606,623` updated to the new supported set;
  `tests/unit/test_x2_closeout.py:193` `test_json_object_hint_is_complete`.
- **Command/output:** full unit/contract/e2e run `979 passed in 3.51s` (see A8); the two new E11
  tests fail if the `or "USE"` default or the missing-verb pre-check is removed.

## A2 — T1 mapping and typed refusals from snapshot preconditions — PASS

- **Claim:** `DROP → drop_item{item_key}`, `USE → use_item{item_key}`,
  `PAY_GOLD → transfer_gold{to_key, amount}`; snapshot checks raise `E_ITEM_NOT_OWNED` (DROP without
  active `OWNS`), `E_NOT_CO_LOCATED` (DROP/USE placement mismatch, PAY_GOLD recipient elsewhere or
  actor unplaced), `E_SELF_TARGET`, `E_REF_UNKNOWN_AGENT` and `E_GOLD_INSUFFICIENT`; all PAY_GOLD
  semantic refusals are repairable (`retryable=True`). `ActionExecutor` maps `PAY_GOLD` and `DROP` to
  `TRADE`, `USE` to `OBSERVE`.
- **Code:** `src/socius_engine/graph/write`-facing mapping in
  `src/socius_engine/orchestrator/gatekeeper.py:203-269`; snapshot placement/co-location helpers
  `src/socius_engine/orchestrator/validators.py:185-228`; PAY_GOLD semantic gate
  `src/socius_engine/orchestrator/validators.py:397-427`; new error codes
  `src/socius_engine/domain/errors.py:66-69`; executor mapping
  `src/socius_engine/orchestrator/executor.py:29-35,116-122`.
- **Tests:** `tests/unit/test_d48_world_effects.py:271`
  `test_use_drop_pay_gold_map_to_expected_write_actions`, `:310`
  `test_drop_missing_owns_is_item_not_owned_and_wrong_location_is_not_colocated`, `:353`
  `test_use_requires_ownership_or_placement_at_actor_location`, `:393`
  `test_pay_gold_semantic_preconditions_are_typed_and_repairable`, `:466`
  `test_executor_maps_new_effects_to_trade_and_observe`.
- **Command/output:** `979 passed in 3.51s` (A8); integration semantic degradation at
  `tests/integration/test_d48_world_effects.py:639`
  `test_pay_gold_semantic_refusals_degrade_typed` at `149 passed` (A8).

## A3 — T2 `drop_item` and co-location-aware `TAKE` — PASS

- **Claim:** `T18_drop_item.cypher` requires active `OWNS` + actor `LOCATED_IN`, closes the `OWNS`
  edge (`valid_to_tick=$tick`), clears `owner_key`/`owner_id`, restores `visibility='PUBLIC'`, closes
  any previous item `LOCATED_IN`, creates `(item)-[:LOCATED_IN {since_tick,valid_from_tick}]->(actor
  location)`, guards `Item.version = expected+1`, and writes one `kind='trade'` PUBLIC Event with
  actor + co-located witnesses and `OCCURRED_AT` the location. Same-turn replay is a no-op (writer
  replay check; Event key `e_<turn_id>:drop:<item>`), stale Item version is `E_STALE_SNAPSHOT`.
  `T7_item_claim.cypher` keeps the first-valid-claim CAS, rejects a placed item when the actor is not
  at its location with `E_NOT_CO_LOCATED` after the version CAS, and leaves unplaced-item behaviour
  unchanged.
- **Code:** `src/socius_engine/graph/cypher/write/T18_drop_item.cypher:1-35`;
  `src/socius_engine/graph/cypher/write/T7_item_claim.cypher:1-33`;
  writer wiring `src/socius_engine/graph/writer.py:42-45,63-66,95-98,264-274`; guard/mapping
  `src/socius_engine/orchestrator/gatekeeper.py:203-220`.
- **Tests:** `tests/integration/test_d48_world_effects.py:135`
  `test_drop_places_item_closes_owns_writes_trade_event_and_is_witness_visible` (stale-drop refusal,
  OWNS closure, new `LOCATED_IN`, Event, witness visibility via `ego_subgraph`/`recent_events`,
  replay no-op), `:264`
  `test_take_placed_item_requires_colocation_and_unplaced_item_keeps_old_behaviour` (wrong-location
  direct-writer refusal, stale CAS, successful take, unplaced item old path, consistency rules
  C07/C08); unit registration `tests/unit/test_d48_world_effects.py:495`.
- **Command/output:** integration/concurrency `149 passed in 20.54s` (A8).

## A4 — T2 `use_item` bounded observable effect — PASS

- **Claim:** `T19_use_item.cypher` requires co-location (owned/carried by actor or placed at actor's
  location), sets `last_used_tick`/`last_used_by` under the optimistic Item version, writes exactly
  one PUBLIC `kind='observation'` Event naming actor and item (actor + co-located witnesses,
  `OCCURRED_AT` actor location), and changes no value, owner, location, fact or task. Mismatch is
  `E_NOT_CO_LOCATED`; stale version is `E_STALE_SNAPSHOT`; replay is a no-op.
- **Code:** `src/socius_engine/graph/cypher/write/T19_use_item.cypher:1-33`;
  `src/socius_engine/orchestrator/gatekeeper.py:221-238`;
  `src/socius_engine/graph/writer.py:264-274`.
- **Tests:** `tests/integration/test_d48_world_effects.py:363`
  `test_use_item_sets_last_used_and_writes_observation_event_only` (no value/owner/location/fact/task
  change, replay no-op), `:430`
  `test_use_placed_item_by_another_colocated_agent_and_mismatch_refusal` (placed use by another
  co-located agent, direct-writer mismatch refusal, stale version); unit registration
  `tests/unit/test_d48_world_effects.py:495`.
- **Command/output:** `149 passed in 20.54s` (A8).

## A5 — `transfer_gold` + delivery guard — PASS

- **Claim:** `T20_transfer_gold.cypher` re-checks co-location and `from.gold >= $amount` in the
  committed graph, debits/credits both agents under version guards on both agents, writes one PUBLIC
  `kind='trade'` Event with actor+target `PARTICIPATED_IN` and `OCCURRED_AT` actor location,
  content-derived key `e_<turn_id>:pay:<to>:<amount>`, and never touches debt facts, `MA_DŁUG` or the
  debt task (no `settle_debt` action is emitted for `PAY_GOLD`). Stale payer or recipient versions map
  to `E_STALE_SNAPSHOT`; graph-level failures map to `E_NOT_CO_LOCATED` / `E_GOLD_INSUFFICIENT`.
  `T21_delivery_guard.cypher` is read-only and runs only on `COMPLETE_TASK SUCCESS` with
  `deliver_item`; it returns a row only when the item lacks an active `LOCATED_IN` to the task
  location, mapping to `E_TASK_REQUIREMENT_UNMET`; an empty guard with stale task version remains
  `E_STALE_SNAPSHOT` (T12 unchanged and still first).
- **Code:** `src/socius_engine/graph/cypher/write/T20_transfer_gold.cypher:1-39`;
  `src/socius_engine/graph/cypher/read/T21_delivery_guard.cypher:1-12`;
  `src/socius_engine/graph/cypher/write/T12_task_settled_guard.cypher` unchanged;
  writer `src/socius_engine/graph/writer.py:43-45,96-98,231-288,473-515,576-604`.
- **Tests:** `tests/integration/test_d48_world_effects.py:484`
  `test_pay_gold_debits_credits_both_versions_event_and_never_touches_debt` (balances, both agent
  versions, Event, debt/MA_DŁUG/task unchanged, replay no-op), `:570`
  `test_transfer_gold_rechecks_versions_colocation_and_balance_in_graph` (payer stale, recipient
  stale, balance re-check, co-location re-check), `:653`
  `test_delivery_task_success_requires_item_at_location_and_stale_is_stale_snapshot` (unmet guard,
  stale-version precedence, met guard commits), `:725`
  `test_delivery_wrong_location_refuses_and_partial_is_unchanged`, `:759`
  `test_task_without_delivery_requirement_closes_on_success`; existing T12/D23 settlement tests in
  the same `149 passed` run remain green.
- **Command/output:** `149 passed in 20.54s` (A8).

## A6 — T3/T4 fixture + real-Neo4j delivery flow — PASS

- **Claim:** `TaskSeed`/`Task`/seed gain optional `deliver_item`; fixture validation raises
  `ValueError` for an unknown `location`, unknown `deliver_item`, or `deliver_item` without
  `location`; `tasks.cypher` returns `deliver_item` and context renders `location_key`/`deliver_item`
  only when present. `world/demo_v1.json` adds `i_ziola` (name `zioła`, kind `food`, value 3, owner
  `marta`), `t_seed_herbs` (`location: "rynek"`, `deliver_item: "i_ziola"`) and `KNOWS marta → kael`
  (`trust: 0.2`, `affinity: 0.3`, `since_tick: 0`) — no other fixture change. Real-Neo4j flow: DROP
  at `rynek` then `SUCCESS` closes the delivery task; wrong location (or carried before DROP)
  refuses with `E_TASK_REQUIREMENT_UNMET`.
- **Code:** `src/socius_engine/domain/ontology.py:182,266-281`;
  `src/socius_engine/domain/models.py:157`;
  `src/socius_engine/graph/seed.py:132,216`;
  `src/socius_engine/graph/cypher/read/tasks.cypher:4`;
  `src/socius_engine/orchestrator/context_builder.py:465-469`;
  `world/demo_v1.json:17,32,43`.
- **Tests:** `tests/unit/test_d48_world_effects.py:515`
  `test_world_fixture_validates_delivery_references`, `:550`
  `test_world_fixture_rejects_invalid_delivery_reference`
  (`deliver_item i_missing`, `location nowhere`, missing location); integration
  `tests/integration/test_d48_world_effects.py:653` and `:725` (real-Neo4j delivery
  commit/refusal flow), `:777` `test_fixture_delivery_refs_resolve_after_seed`; updated fixture
  counts in `tests/unit/test_ontology.py:55`, `tests/unit/test_d25_measurement.py:126,619`,
  `tests/integration/test_migrations.py:18`.
- **Command/output:** `979 passed in 3.51s` unit/contract/e2e and `149 passed in 20.54s`
  integration/concurrency (A8).

## A7 — T5 mock re-stamp + recorded provider pair (E10) — PASS

- **Mock re-stamp:** `socius bench` (30 runs) and ablations (40 runs) at implementation commit
  `e43bca08d4148883cbd399ba2db79907a0c8d8e7`, `dirty=False` on every row:

```text
$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 \
    UV_CACHE_DIR="$PWD/.venv/.cache/uv" uv run socius bench \
    --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 \
    --out benchmarks/results
bench complete 30 runs → benchmarks/results/summary.csv

$ ... uv run socius bench --scenarios demo --configs graphrag --seeds 1,2,3,4,5 \
    --horizons 50,200 --ablations activation,batching,grammar \
    --out benchmarks/results/ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv

benchmarks/results/summary.csv 30 ['e43bca08d4148883cbd399ba2db79907a0c8d8e7'] ['False']
benchmarks/results/ablations/summary.csv 40 ['e43bca08d4148883cbd399ba2db79907a0c8d8e7'] ['False']
```

- **Recorded provider pair (both summaries committed; traces stay gitignored):**

```text
base:      benchmarks/results/external/ab-armB-d48-base/summary.json
           commit b0fb8d5dc8f86cd2538e33eca2cba40e454440e4  dirty=false  80/80 ticks
           (branch base = main; run from an extracted `git archive b0fb8d5` tree with a HEAD pin)
treatment: benchmarks/results/external/ab-armB-d48/summary.json
           commit e43bca08d4148883cbd399ba2db79907a0c8d8e7  dirty=false  80/80 ticks
both:      seed 42, model deepseek-flash -> DeepSeek-V4.1-Flash, --s2 --capture-rejections,
           reset_verified=true, max_context_tokens=1200, max_decision_tokens=1600,
           retries=2, ttft_deadline_ms=30000, timeout_ms=60000
```

```text
$ cd /tmp/d48-base && NEO4J_DATABASE=neo4j PYTHONPATH=/tmp/d48-base/src \
    .../.worktrees/d48-typed-world-effects/.venv/bin/python \
    benchmarks/harness/ab_external.py --arm B_d48_base --ticks 80 --seed 42 --s2 \
    --capture-rejections --out benchmarks/results/external/ab-armB-d48-base

$ NEO4J_DATABASE=neo4j UV_CACHE_DIR="$PWD/.venv/.cache/uv" uv run python \
    benchmarks/harness/ab_external.py --arm B_d48 --ticks 80 --seed 42 --s2 \
    --capture-rejections --out benchmarks/results/external/ab-armB-d48
```

| Metric | `B_d48_base` (`b0fb8d5`) | `B_d48` (`e43bca0`) |
|---|---:|---:|
| ticks / wall_s | 80/80, 951.26 | 80/80, 1101.01 |
| turns | 82 | 90 |
| degraded | 4 | 24 |
| attempts | 128 | 141 |
| committed commands | 78 | 66 |
| committed `INTERACT_WITH` by verb | `GIVE 1` | `DROP 1, USE 4, GIVE 1, TAKE 1` |
| committed `PAY_GOLD` | 0 | 3 (t15 `barris→kael 3`, t50 `kael→barris 3`, t77 `barris→kael 3`) |
| `PAY_GOLD` refused/degraded attempts | 0 | 2 `E_GOLD_INSUFFICIENT` refusals (tick 36 ended degraded on `E_SCHEMA_TYPE`; tick 39 recovered to `GIVE`); 3 `PAY_GOLD` committed |
| `t_seed_herbs` `COMPLETE_TASK` committed outcomes | none (0) | none (0); 10 degraded attempts refused `E_TASK_REQUIREMENT_UNMET` (ticks 13,27,48,49,50,51,52,53,54,79); final status `in_progress` |
| gold totals before → after (kael/barris/marta) | 26 → 26 (14/3/9 → 14/3/9) | 26 → 26 (14/3/9 → 17/0/9) |
| `metrics.errors` | `E_REF_UNKNOWN_NODE 20, E_SCHEMA_TYPE 11, E_STALE_SNAPSHOT 2, E_TRUNCATED 15, E_VERB_UNSUPPORTED 1` | `E_GOLD_INSUFFICIENT 2, E_REF_UNKNOWN_NODE 9, E_SCHEMA_TYPE 29, E_STALE_SNAPSHOT 5, E_TASK_REQUIREMENT_UNMET 10, E_TRUNCATED 17` |

- **Interpretation (honest, observational):** the treatment sample exercised all three new effects
  as committed writes (`USE 4`, `DROP 1`, `PAY_GOLD 3`, gold moved only through `PAY_GOLD` with
  total conserved at 26, no debt/settlement change). `marta` dropped `i_ziola` at `rynek` at tick 65
  but re-`TAKE`d it at tick 75, so no `SUCCESS` delivery closure committed in this sample; the ten
  `E_TASK_REQUIREMENT_UNMET` refusals and the deterministic integration tests are the mechanism
  evidence. The treatment also degraded more (24 vs 4) in this single sample, mostly
  `E_TASK_REQUIREMENT_UNMET` (10) and `E_SCHEMA_TYPE` (29 error detail occurrences); this is not a
  quality claim and the sample does not establish a distribution.
- **Caveat:** single seed (42), single provider alias (`deepseek-flash` / resolved
  `DeepSeek-V4.1-Flash`, alias behaviour can change), one sample; numbers are observability, not
  statistical claims. (The first base attempt aborted at tick 21 on a transient proxy
  `ssl.SSLError: [SSL] record layer failure`; the clean rerun above completed 80/80 ticks and is the
  recorded base arm.)

## A8 — no regression — PASS

- **Lint/format:** `UV_CACHE_DIR="$PWD/.venv/.cache/uv" uv run ruff check .` →
  `All checks passed!`; `... ruff format --check .` → `216 files already formatted`.
- **Typed check:** `MYPY_CACHE_DIR="$PWD/.venv/.cache/mypy" UV_CACHE_DIR="$PWD/.venv/.cache/uv"
  uv run mypy --strict src/socius_engine/domain src/socius_engine/graph
  src/socius_engine/orchestrator src/socius_engine/inference` →
  `Success: no issues found in 50 source files`.
- **Unit/contract/e2e:** `UV_CACHE_DIR="$PWD/.venv/.cache/uv" env -u LLM_API_KEY
  -u LLM_SYSTEM2_API_KEY uv run pytest tests/unit tests/contract tests/e2e -o addopts="" -q
  -p no:cacheprovider` → `979 passed in 3.51s`.
- **Integration/concurrency (real Neo4j 5.26, test container 7688, wiped first):**
  `PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688
  UV_CACHE_DIR="$PWD/.venv/.cache/uv" uv run pytest tests/integration tests/concurrency
  -o addopts="" -q -p no:cacheprovider` → `149 passed in 20.54s`.
- **`make audit` (final evidence commit):** `audit: 0 fail, 1 warn, 8 info`; the only WARN is the
  documented TD-010 DOCX checkout-mtime artefact (confirmed on `main` via
  `automation/workflow/preflight.sh` → `OK audit: 0 fail (8 info)`, no DOCX warn on main); both
  benchmark rows report `INFO bench stamped e43bca08...; only docs/artefacts changed since`.
  Before the evidence commit the same command reported `audit: 0 fail, 1 warn, 6 info` with the same
  single WARN.

## A9 — scope boundary — PASS

- Changed paths vs `main` (`git diff --name-status main...HEAD`, plus the evidence commit's
  `benchmarks/results/{summary,ablations/summary}.{csv,json}`, the two new external
  `summary.json` files and this `AUDIT_ANSWERS.md`):
  - `src/socius_engine/domain/{__init__,actions,errors,models,ontology,writes}.py`
  - `src/socius_engine/graph/cypher/read/{T21_delivery_guard,tasks}.cypher`
  - `src/socius_engine/graph/cypher/write/{T7_item_claim,T18_drop_item,T19_use_item,T20_transfer_gold}.cypher`
  - `src/socius_engine/graph/{seed,writer}.py`
  - `src/socius_engine/orchestrator/{context_builder,executor,gatekeeper,turn,validators}.py`
  - `world/demo_v1.json`
  - `tests/**` (new `test_d48_world_effects.py` unit/integration; existing tests updated for the new
    fixture item/task fields and supported verb set)
  - `benchmarks/results/{summary,ablations/summary}.{csv,json}` (allowed `ImplementerWrite:
    benchmarks/results`)
  - `benchmarks/results/external/ab-armB-d48-base/summary.json`,
    `benchmarks/results/external/ab-armB-d48/summary.json`
  - `docs/engineering/AUDIT_ANSWERS.md`
- Boundary notes: `domain/__init__.py` is the package export for `PayGold`; `domain/writes.py` adds
  the three new `WriteActionKind` literals required by `ValidatedAction`; both are necessary
  companion edits inside the authorized domain/graph/orchestrator surface. No `automation/**`,
  `benchmarks/harness/**`, `migrations/**`, `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`,
  `README.md`, `docs/thesis/**` or DOCX edit; no `T17` template; no second worktree; no merge/push
  of `main`; traces not committed.

## A10 — determinism — PASS

- **Claim:** the three new templates use content-derived Event keys
  (`e_<turn_id>:drop:<item>`, `e_<turn_id>:use:<item>`, `e_<turn_id>:pay:<to>:<amount>`) and no
  wall-clock/`now()` expression; replay of the same turn is a no-op (writer replay check + the same
  content keys), stale versions are `E_STALE_SNAPSHOT`, and new effect Event ids/keys do not enter
  `TickReport.deterministic_digest()`.
- **Code:** Event keys in `T18_drop_item.cypher:27`, `T19_use_item.cypher:16`,
  `T20_transfer_gold.cypher:17`; writer replay/version ordering
  `src/socius_engine/graph/writer.py:136-141,252-274`; no inline Cypher
  (`src/socius_engine/graph/writer.py` uses `read_query`/`write_query` only).
- **Tests:** integration replay assertions in `tests/integration/test_d48_world_effects.py:135,363,484`;
  deterministic key pin `tests/unit/test_d48_world_effects.py:495`
  `test_d48_templates_are_registered_and_t17_stays_reserved`; existing
  `tests/e2e/test_determinism.py` and tick digest tests included in `979 passed in 3.51s`. Existing
  A/B traces and historical external summaries were not modified; only the two new D48 summaries
  were added.

## Open questions

None in the gate scope. Environment note: current `main` (`b0048af`) contains two docs-only
`BACKLOG.md` commits made after the D48 branch merged `main`; the role sandbox blocks the implementer
from writing `docs/engineering/BACKLOG.md`, so `git merge main` cannot complete inside this role.
Conductor `main_sync` / architect should merge current `main` into this clean branch before the
auditor runs (no source, test, fixture, benchmark or contract conflict).

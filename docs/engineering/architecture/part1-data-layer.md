### 1.1 Scope and module map

The data layer owns everything that survives a tick: LPG ontology, schema DDL, retrieval queries, the single mutation gateway, LLM serialization, seed/migration tooling, and invariant tests, plus the visibility/belief split (1.2.9) that decides what each agent is allowed to see. It is the only component that speaks Cypher; `orchestrator` passes typed objects and `inference` never receives a driver handle (WF_01). Boundaries: `domain/*` holds Pydantic v2 models, enums, the predicate whitelist, and task FSM (no driver import); `adapters/neo4j_adapter.py` owns read/write sessions under two users (`socius_ro`, `socius_rw`); `graph/cypher/*.cypher` are static read templates Q-A..Q-F; `graph/repository.py` returns a `GraphContext`; `graph/budget.py` caps and ranks it; `graph/serializer.py` renders it; `graph/writer.py` is the only mutation path; `graph/migrations.py` applies numbered Cypher; `graph/dialect.py` isolates Neo4j 5 vs Memgraph DDL differences.

### 1.2 LPG ontology for the demo world

Every domain node carries supertype `:Entity` plus exactly one concrete label. `:Entity` exists for a **global key index**: inter-node references are human-readable `key` strings, so `MATCH (n:Entity {key:$k})` is one index seek. System nodes (`_WorldState`, `_Migration`, `_Run`) are not `:Entity`. `label` is denormalized so hop filters and serialization never call `labels()` (label order is not contractual). Conventions: `snake_case` properties; `SCREAMING_SNAKE` relationship types; Polish vocabulary preserved in `predicate`/`statement`; backticks for diacritic types (`` :`MA_DŁUG` ``). Time is the integer simulation `tick`, never wall-clock (wall-clock only in `_Migration.applied_at`). `id` is UUIDv7 (`uuid_utils.uuid7()`), giving index locality and sortable recency; the LLM never sees raw UUIDs, only short `label:key` handles.

#### 1.2.1 Agent

| Property | Type | Req | Default | Notes |
|---|---|---|---|---|
| `id` | STRING | yes | UUIDv7 | stable PK, opaque to LLM |
| `key` | STRING | yes | slug(`name`) | immutable, globally unique |
| `label` | STRING | yes | `"Agent"` | denormalized type label |
| `name`,`kind` | STRING | yes | — / `"npc"` | `Kael`, `Barris`; `npc\|player\|narrator` |
| `status`,`role` | STRING | yes/no | `"alive"` / `null` | `alive\|dead\|absent`; `szynkarz`, `najemnik` |
| `mood`,`energy` | FLOAT | yes | `0.5` / `1.0` | `mood [-1,1]`, `energy [0,1]` |
| `gold`,`traits` | INTEGER/LIST | yes/no | `0` / `[]` | unit `grzywna`; max 6 ASCII tags |
| `goal_summary` | STRING | no | `null` | <=160 chars, narrator-maintained |
| `created_tick`,`updated_tick` | INTEGER | yes | `0` | last equals last mutation tick |
| `version`,`schema_version` | INTEGER | yes | `1` | optimistic lock; ontology revision |
| `source`,`confidence` | STRING/FLOAT | yes | `"world_init"` / `1.0` | `world_init\|llm\|sft\|system`; trust `[0,1]` |
| `cognitive_state`,`next_think_tick` | STRING/INTEGER | yes | `"ACTIVE"` / `0` | `ACTIVE\|ROUTINE\|ASLEEP`; wake-up tick for selective activation (1.3.2) |
| `writer_turn_id`,`lease_owner`,`lease_expires_tick` | STRING/INTEGER | no | `null` | last successful writer + write-lease holder/deadline (1.3.1) |

#### 1.2.2 Location

| Property | Type | Req | Default | Notes |
|---|---|---|---|---|
| `id`,`key`,`label` | STRING | yes | UUIDv7 / slug / `"Location"` | |
| `name`,`kind` | STRING | yes | — / `"room"` | `Karczma`, `Rynek`; `tavern\|market\|road\|room` |
| `region`,`description` | STRING | no | `null` | `Stare Miasto`; <=240 chars of narration fodder |
| `capacity`,`discovered` | INTEGER/BOOLEAN | no/yes | `null` / `true` | `>=1`; hidden until event |
| `created_tick`,`updated_tick`,`version`,`source`,`confidence` | mixed | yes | as Agent | same semantics |

#### 1.2.3 Fact (append-only assertion)

| Property | Type | Req | Default | Notes |
|---|---|---|---|---|
| `id`,`key`,`label` | STRING | yes | UUIDv7 / `f_*` / `"Fact"` | `key` is also idempotency key |
| `subject_key`,`predicate` | STRING | yes | — | resolve through `Entity`; whitelist-only NFC |
| `object_key`,`object_literal` | STRING | no | `null` | XOR; literal <=120 chars (`"20 grzywien"`) |
| `statement` | STRING | yes | — | Polish surface form, <=240 chars |
| `confidence`,`source` | FLOAT/STRING | yes | `0.6` / `"llm"` | provenance |
| `observed_tick`,`valid_from_tick` | INTEGER | yes | current tick | event time; inclusive validity |
| `valid_to_tick`,`status` | INTEGER/STRING | no/yes | `null` / `"active"` | exclusive, `null` = open; `active\|superseded\|retracted` |
| `turn_id`,`evidence_event_key` | STRING | yes/no | — / `null` | `run:7:tick:42`; required unless `world_init` |
| `supersedes_key` | STRING | no | `null` | previous active fact |
| `created_tick`,`updated_tick`,`version`,`schema_version` | INTEGER | yes | as Agent | |
| `truth` | STRING | yes | `"objective"` | `objective\|claim\|refuted`; truth class (1.2.9, 1.2.10) |
| `visibility`,`owner_id` | STRING | yes/no | `"PUBLIC"` / `null` | `PUBLIC\|OWNER\|GROUP\|LOCATION\|SECRET`; `owner_id` required for OWNER/GROUP |
| `discovered_tick`,`origin` | INTEGER/STRING | yes | `created_tick` / `"llm_claim"` | visibility epoch; `world_init\|llm_claim\|system_rule\|narrator\|derived` |

#### 1.2.4 Task

| Property | Type | Req | Default | Notes |
|---|---|---|---|---|
| `id`,`key`,`label` | STRING | yes | UUIDv7 / `t_*` / `"Task"` | |
| `title`,`description` | STRING | yes/no | — / `null` | <=80 / <=400 chars |
| `status`,`priority` | STRING/INTEGER | yes | `"open"` / `5` | `open\|in_progress\|blocked\|done\|failed\|cancelled`; `0..10` |
| `assignee_key`,`created_by` | STRING | no/yes | `null` / — | null = unassigned; `world_init\|system1\|narrator\|orchestrator` |
| `due_tick`,`progress` | INTEGER/FLOAT | no/yes | `null` / `0.0` | soft deadline; `[0,1]` |
| `location_key` | STRING | no | `null` | where the task can be performed |
| `created_tick`,`updated_tick`,`version`,`source`,`confidence` | mixed | yes | as Agent | |

#### 1.2.5 Event (immutable log)

| Property | Type | Req | Default | Notes |
|---|---|---|---|---|
| `id`,`key`,`label` | STRING | yes | UUIDv7 / `e_*` / `"Event"` | `key` = turn idempotency key |
| `kind` | STRING | yes | — | `dialogue\|movement\|trade\|combat\|observation\|task_update\|reflection` |
| `tick`,`summary` | INTEGER/STRING | yes | — | must equal `_WorldState.tick`; one Polish sentence |
| `payload_json`,`actor_key` | STRING | no/yes | `null` / — | compact JSON <=2 KB; initiating agent |
| `location_key`,`source` | STRING | no/yes | `null` / `"llm"` | mirrors `OCCURRED_AT`; narrator uses `llm` |
| `dispatch_state` | STRING | yes | `"pending"` | outbox: `pending\|dispatched\|failed` |
| `created_tick`,`version` | INTEGER | yes | tick / 1 | only `dispatch_state` changes later |

#### 1.2.6 Item (optional, config flag)
`id`, `key` (`i_*`), `label="Item"`, `name`, `kind` (`weapon|tool|food|key|treasure`), `value` INTEGER `>=0`, `portable` BOOLEAN, `description`, `created_tick`, `updated_tick`, `version`, `source`, `confidence`.

#### 1.2.7 Relationships

| Type | Direction | Properties | Cardinality / rule |
|---|---|---|---|
| `LOCATED_IN` | Agent -> Location | `since_tick`, temporal, `source`, `confidence`, `version` | exactly 1 open edge per `alive` Agent; history closed, never deleted |
| `KNOWS` | Agent -> Agent | `trust [-1,1]`, `affinity [0,1]`, `since_tick`, `last_interaction_tick`, temporal, provenance, `version` | <=1 open edge per ordered pair; no self-edge |
| `KNOWS_ABOUT` | Agent -> Fact | `learned_tick`, `confidence`, `weight [0,1]`, `stance`, `source`, `origin`, temporal | <=1 open edge per `(agent,fact)`; never before `learned_tick`; the belief edge (1.2.9) |
| `PERCEIVED` | Agent -> Fact \| Event \| Agent | `confidence`, `tick`, `channel` (`sight\|hearing\|rumour\|inference`), `learned_tick` (mirror of `tick`) | optional observation provenance; <=1 per `(agent,target,channel,tick)`; the mirror lets belief filters use one predicate |
| `ASSIGNED_TO` | Agent -> Task | `role`, `assigned_tick`, temporal, `source` | <=1 open edge per Task; an Agent may hold many |
| `PARTICIPATED_IN` | Agent -> Event | `role` (`actor\|target\|witness`), `valid_from_tick` | unique per `(agent,event,role)` |
| `OCCURRED_AT` | Event -> Location | `valid_from_tick` | exactly 1 per Event |
| `REQUIRES` | Task -> Item \| Location | `qty` default 1, `optional` default false | no duplicate open requirement |
| `OWNS` | Agent -> Item | `since_tick`, temporal, `source` | <=1 open owner per Item; no self-edge |
| `` `MA_DŁUG` `` | Agent -> Agent | `amount` INTEGER >0, `currency` `"grzywna"`, `fact_key`, `since_tick`, temporal, provenance | debtor -> creditor; <=1 open edge per ordered pair, `amount` aggregated |
| `SUPERSEDES` / `PRODUCED` | Fact -> Fact / Event -> Fact | — | <=1 outgoing `SUPERSEDES`; `PRODUCED` required for INV-02 |
| `UPDATES` / `DERIVED_FROM` / `DEPENDS_ON` | Event -> Task / Task -> Fact\|Event / Task -> Task | `from_status`,`to_status` on `UPDATES` | task audit, narrator lineage, acyclic dependency |

Materialized predicates (`MA_DŁUG` in v1) are projections of active Facts: the edge exists iff an active Fact with that `key` exists and is linked by `fact_key`. `LOCATED_IN`, `KNOWS`, `ASSIGNED_TO`, `PARTICIPATED_IN` are state edges, not Facts; their history is the Event log. This avoids two competing truths while keeping traversals cheap. An optional `PATH_TO` edge (Location -> Location, `traversal_cost`, bidirectional) may be supplied by the environment adapter for movement adjacency; without it, the validator treats only visible locations as reachable.

#### 1.2.8 Predicate whitelist (`domain/predicates.py`)

| Predicate | Functional | Object domain | Materialized | Example |
|---|---|---|---|---|
| `MA_DŁUG` | yes | Agent | `` :`MA_DŁUG` `` | `Barris` winien `Kaelowi` 20 grzywien |
| `PRACUJE_W` | yes | Location | no | Kael pracuje w Karczmie |
| `LUBI` | no | Agent \| Item | no | Marta lubi Kaela |
| `UKRYWA` | no | Item \| Fact | no | Barris ukrywa nóż |
| `ZNA_SIE_Z` | derived | Agent | — | computed from `KNOWS`, never stored |

`ZNA_SIE_Z` is derived: storing it as a Fact would duplicate `KNOWS` and create a second truth. Normalization strips diacritics only for lookup (`MA_DLUG` -> `MA_DŁUG`), never for storage.

#### 1.2.9 Knowledge visibility and belief model

Two layers, never merged: **world truth** (`:Fact {truth:'objective'}`, written only by `writer` after validation) and **agent belief** (a subjective stance carried by edges, never by rewriting the Fact). "Right to know" is the retrieval contract: an agent sees a node/edge only if it could plausibly know it at `$tick` — it is co-located, shares a direct relationship or event, the fact is public, or it holds an explicit belief/perception edge. This is the GraphRAG claim of the thesis: the cut is a deterministic ACL over topology and time, not a similarity top-k.

| Property | Type | Applies to | Semantics |
|---|---|---|---|
| `visibility` | STRING | Fact, Event, Task, Item, Location | `PUBLIC` (world-known), `OWNER` (only `owner_id`), `GROUP` (members of `owner_id`), `LOCATION` (agents co-located between `discovered_tick` and now), `SECRET` (only explicit belief/ACL). Default `PUBLIC`; `OWNER` for Items |
| `owner_id` / `owner_key` | STRING | same | required iff `visibility IN {OWNER, GROUP}`; resolves through `Entity.key` |
| `discovered_tick`,`origin` | INTEGER/STRING | same | visibility epoch (default `created_tick`), never retroactive; `origin` ∈ `world_init\|llm_claim\|system_rule\|narrator\|derived` (the causal class, while `source` names the model) |
| `truth` | STRING | Fact | `objective\|claim\|refuted`; only `objective` is world truth, `claim` is one agent's assertion (1.2.10) |

**(a) Belief carriers.** `KNOWS_ABOUT` is the belief edge (subjective; `stance ∈ {believe, doubt, reject}`). A stronger justification is observation: `(:Agent)-[:PERCEIVED {confidence, tick, channel}]->(:Fact|:Event|:Agent)`, written by the orchestrator when the environment adapter reports perception and stamped with `learned_tick = tick` so temporal filters do not branch on type. Rule: **every non-`PUBLIC` node requires a belief or perception edge from the root agent**; `PUBLIC` nodes pass on `visibility` alone. `PUBLIC` never means "everyone knows it now" — `discovered_tick` still gates Events.

**(b) Retrieval filtering.** The orchestrator, never the LLM, chooses `$allowed_visibility` for the current mode: `['PUBLIC']` for the System 1 default, `['PUBLIC','LOCATION']` once the agent's location is in the slice, `['PUBLIC','LOCATION','GROUP']` for System 2 reflection over the agent's own group. It is a bound parameter and the query text is a static file, so neither agent nor model can widen it.

**(c) Not the same as vector RAG.** Vector retrieval returns a fuzzy top-k of an embedding space: recall depends on cosine similarity and nothing prevents another agent's similar memory from being returned. Here recall is a function of graph distance, edge type, tick and visibility, so leakage is not a retrieval-quality metric but a property of the query, asserted by a check on every turn (C12, INV-13). That converts "agents only know what they can know" from an empirical claim into a testable invariant.

**(d) Visibility-filtered ego query** (`q_ego_vis_d1.cypher`; d2/d3 repeat the block from `n1`/`n2`, exactly as in 1.5(b)):

```cypher
MATCH (root:Entity:Agent {key:$agent_key})
MATCH (root)-[r1]-(n1:Entity)
WHERE type(r1) IN $hop1_types
  AND coalesce(r1.valid_from_tick,0) <= $tick AND (r1.valid_to_tick IS NULL OR r1.valid_to_tick > $tick)
  AND (NOT type(r1) IN $directional OR startNode(r1)=root)
  AND (n1.visibility IN $allowed_visibility
       OR (n1.visibility='OWNER' AND n1.owner_id=$agent_key)
       OR (n1.visibility='GROUP' AND n1.owner_id IN $group_keys)
       OR EXISTS { MATCH (root)-[b:KNOWS_ABOUT|PERCEIVED]->(n1) WHERE b.learned_tick <= $tick })
  AND (NOT n1:Fact OR (n1.status='active' AND n1.observed_tick <= $tick
       AND (n1.valid_to_tick IS NULL OR n1.valid_to_tick > $tick)
       AND (n1.visibility='PUBLIC' OR n1.owner_id=$agent_key
            OR EXISTS { MATCH (root)-[b2:KNOWS_ABOUT|PERCEIVED]->(n1) WHERE b2.learned_tick <= $tick })))
  AND (NOT n1:Event OR (n1.tick <= $tick
       AND (n1.visibility IN $allowed_visibility OR EXISTS { MATCH (root)-[:PARTICIPATED_IN|PERCEIVED]->(n1) })))
RETURN root, r1, n1 LIMIT $raw_limit;   // 600 (n=2), 1500 (n=3)
```

`$group_keys` comes from the agent's `origin='world_init'` memberships; migration `007_backfill_visibility` gives every legacy node an explicit `visibility`, after which no `NULL` branch survives (C12 fails on it). The `Fact` clause is layered on purpose: visibility answers *may I see it*, `status`/`observed_tick` answer *is it true now*, and the belief clause answers *do I actually know it*. INV-13 (no visibility leakage), INV-14 (belief integrity: a belief edge references an existing entity and never precedes its observation) and INV-15 (contradiction review, 1.2.10) are asserted by C12..C14 in 1.4.

#### 1.2.10 Contradictions and poisoning containment

Containment rests on append-only facts plus a truth class. An agent assertion (`assert_fact`, T3) is written as `truth='claim'`, `origin='llm_claim'`, `confidence <= 0.7`; it is visible only to agents holding a belief edge for it, so a hallucination cannot silently become world truth and cannot cascade past its believers. Promotion to `objective` is a separate recorded action (`promote_fact`, T10): only the orchestrator performs it, only on evidence — a matching `PERCEIVED` edge, a `system_rule` derivation, or a narrator directive with `origin='narrator'`.

`(:Contradiction {id, key (x_*), kind, severity, status, detected_tick, resolved_tick, resolution, resolver})` with `kind ∈ {belief_vs_truth, belief_vs_belief, claim_vs_claim}`, `status ∈ {open, resolved, dismissed}`. The writer creates it in the same transaction as the offending claim, with `(:Contradiction)-[:CONFLICTS_WITH]->(:Fact)` and `(:Contradiction)-[:DOUBTS]->(:Fact)` edges, when a functional predicate (1.2.8) holds two incompatible active objects, when a claim negates an objective Fact, or when one agent holds two mutually exclusive beliefs.

Resolution order is fixed and deterministic: (1) rules first — functional overlap, arithmetic on `` `MA_DŁUG` ``, tick ordering, projection vs Fact; (2) System 2 reflection may *propose* a resolution as a new claim with `origin='narrator'`, never as `objective`; (3) a `Contradiction` closes only through an explicit orchestrator action recording `resolver` and `resolution ∈ {accepted_claim, rejected_claim, merged, no_action}`. Nothing auto-trusts confidence. Open contradictions survive as `status='open'` and render with `conflict=1` in the belief section (1.7), so the agent can act on doubt instead of on a laundered fact; open `Contradiction` count per tick is the knowledge-poisoning KPI for Phase 5.

### 1.3 Constraints and indexes

Neo4j 5 Community supports uniqueness constraints and all index types used here. Property-existence/type constraints are Enterprise-only, so requiredness is enforced by Pydantic + `writer._guard_required` before Cypher; `dialect.py` emits no Enterprise DDL, and Memgraph substitutes `CREATE CONSTRAINT ON (n:Entity) ASSERT n.id IS UNIQUE` plus equivalent indexes.

```cypher
// migrations/001_entity_constraints.cypher
CREATE CONSTRAINT entity_id_unique  IF NOT EXISTS FOR (n:Entity) REQUIRE n.id  IS UNIQUE;
CREATE CONSTRAINT entity_key_unique IF NOT EXISTS FOR (n:Entity) REQUIRE n.key IS UNIQUE;
CREATE CONSTRAINT world_key_unique  IF NOT EXISTS FOR (w:_WorldState) REQUIRE w.key IS UNIQUE;
CREATE CONSTRAINT migration_id_unique IF NOT EXISTS FOR (m:_Migration) REQUIRE m.id IS UNIQUE;
CREATE CONSTRAINT run_id_unique     IF NOT EXISTS FOR (r:_Run) REQUIRE r.id IS UNIQUE;

// migrations/002_lookup_indexes.cypher
CREATE INDEX agent_status          IF NOT EXISTS FOR (a:Agent)    ON (a.status);
CREATE INDEX location_kind         IF NOT EXISTS FOR (l:Location) ON (l.kind, l.discovered);
CREATE INDEX fact_active_lookup    IF NOT EXISTS FOR (f:Fact)     ON (f.subject_key, f.predicate, f.status);
CREATE INDEX fact_temporal         IF NOT EXISTS FOR (f:Fact)     ON (f.valid_from_tick, f.valid_to_tick);
CREATE INDEX task_queue            IF NOT EXISTS FOR (t:Task)     ON (t.status, t.priority, t.due_tick);
CREATE INDEX task_assignee         IF NOT EXISTS FOR (t:Task)     ON (t.assignee_key, t.status);
CREATE INDEX event_tick_kind       IF NOT EXISTS FOR (e:Event)    ON (e.tick, e.kind);
CREATE INDEX event_dispatch        IF NOT EXISTS FOR (e:Event)    ON (e.dispatch_state);
CREATE TEXT INDEX agent_name_text  IF NOT EXISTS FOR (a:Agent)    ON (a.name);

// migrations/003_relationship_indexes.cypher
CREATE INDEX rel_located_open   IF NOT EXISTS FOR ()-[r:LOCATED_IN]-()   ON (r.valid_to_tick);
CREATE INDEX rel_knows_open     IF NOT EXISTS FOR ()-[r:KNOWS]-()       ON (r.valid_to_tick);
CREATE INDEX rel_assigned_open  IF NOT EXISTS FOR ()-[r:ASSIGNED_TO]-() ON (r.valid_to_tick);
CREATE INDEX rel_debt_open      IF NOT EXISTS FOR ()-[r:`MA_DŁUG`]-()   ON (r.valid_to_tick);

// migrations/004_fulltext.cypher  (optional fuzzy fallback only)
CREATE FULLTEXT INDEX fact_text_ft IF NOT EXISTS
FOR (f:Fact) ON EACH [f.statement, f.object_literal]
OPTIONS { indexConfig: { `fulltext.analyzer`: 'standard' } };
```

The Lucene `polish` analyzer is not guaranteed in Neo4j distributions, so `standard` is used and Polish inflection is handled by predicate canonicalization, not stemming. Fulltext serves explicit free-text queries only; all GraphRAG paths are deterministic traversals (WN_03). `Entity.key` regex `^[a-z][a-z0-9_.:-]{2,80}$` (generated keys reserve `f_`/`t_`/`e_`/`i_` prefixes) is validated in `domain/ontology.py`; keys are immutable, so no alias table is needed in v1. `version` increments on every mutation of `Agent`, `Location`, `Task`, `Item` and of `KNOWS`/`KNOWS_ABOUT`/`LOCATED_IN`/`MA_DŁUG` edges. `Event` is append-only (`version=1`); `Fact` payload fields are immutable and only lifecycle fields (`status`, `truth`, `valid_to_tick`, `version`) change on supersession or promotion. `schema_version` is stamped from `_WorldState.schema_version`; migrations that reinterpret properties bump it and backfill.

#### 1.3.1 Concurrency fields, leases and DDL

Every mutable node (`Agent`, `Location`, `Task`, `Item`, `Fact` lifecycle) and every mutable edge (`LOCATED_IN`, `KNOWS`, `KNOWS_ABOUT`, `OWNS`, `` `MA_DŁUG` ``) carries the same five fields, so the gatekeeper's compare-and-set is uniform and refuses nothing it cannot see:

| Field | Type | Meaning |
|---|---|---|
| `version` | INTEGER | increments on every mutation; the compare-and-set token |
| `updated_tick` | INTEGER | tick of the last mutation; never ahead of `_WorldState.tick` |
| `writer_turn_id` | STRING | `run:7:tick:42:kael` — last successful writer; audit trail and replay detection |
| `lease_owner` | STRING | orchestrator worker holding the write lease; `null` when free |
| `lease_expires_tick` | INTEGER | lease deadline; valid iff `lease_expires_tick >= $tick`, so a dead worker's lease is reclaimable at the next tick |

```cypher
// migrations/006_concurrency.cypher
CREATE INDEX agent_activation    IF NOT EXISTS FOR (a:Agent) ON (a.cognitive_state, a.next_think_tick);
CREATE INDEX fact_visibility     IF NOT EXISTS FOR (f:Fact)  ON (f.visibility, f.status, f.subject_key);
CREATE INDEX contradiction_open  IF NOT EXISTS FOR (c:Contradiction) ON (c.status, c.detected_tick);
CREATE INDEX rel_belief_learned  IF NOT EXISTS FOR ()-[r:KNOWS_ABOUT]-() ON (r.learned_tick);
```

**What the optimistic-lock read returns.** Retrieval ships `GraphContext.lock_tokens: {(label,key): LockToken(version, updated_tick, writer_turn_id)}` read from the same snapshot as the slice, and nothing else. Every write template implements compare-and-set as **increment-then-verify** — `SET n.version = n.version + 1 WITH n WHERE n.version = $expected_version + 1` — and then stamps `n.updated_tick=$tick, n.writer_turn_id=$turn_id` (same for `r`). A plain `WHERE n.version = $expected_version` is **not** sufficient: under Neo4j read-committed isolation the predicate can be evaluated against the pre-write snapshot, so two concurrent claimers both pass. The `SET` takes the write lock and the subsequent `WHERE` re-reads the property, making exactly one turn win. The per-agent lease is enforced separately by `L1_guard_lease` (agent-scoped actions) before the templates run; leases bound duplicate work, they do not replace `version`. Zero rows means either a stale version or a live foreign lease: the writer raises `Conflict(expected, actual, holder)` with the observed values, which the orchestrator logs and lets the agent regenerate at most once. Leases are per-agent and short (`lease_expires_tick = $tick + 1`); they bound duplicate work, they do not replace `version`.

#### 1.3.2 Scale-oriented access paths (≈1000 agents)

Selective activation makes pass cost proportional to ACTIVE agents, not to world size; each hot path therefore needs one composite index and a bounded result set.

| Path | Query shape | Index / expected plan | Cardinality at 1000 agents |
|---|---|---|---|
| Activation lookup | `MATCH (a:Agent) WHERE a.cognitive_state='ACTIVE' AND a.next_think_tick <= $tick RETURN a.key, a.next_think_tick ORDER BY a.next_think_tick, a.key LIMIT $batch` | `agent_activation`, `NodeIndexRangeScan` + top-N | ACTIVE ≈ 5–15% → 50–150 rows per pass; `$batch` = 16 aligns with LLM continuous batching. The wake-up sweep (`ASLEEP` + `next_think_tick <= $tick` → `ACTIVE`) uses the same index once per pass |
| Tasks due | `MATCH (t:Task) WHERE t.status IN $open AND t.due_tick <= $tick RETURN t.key ORDER BY t.due_tick LIMIT 100` | `task_queue` (002), prefix on `t.status` | ≤ 30 rows; assigned-task reads stay on `ASSIGNED_TO` |
| Event window | `MATCH (e:Event) WHERE e.tick > $tick-$window AND e.tick <= $tick RETURN e{.key,.tick,.kind} ORDER BY e.tick DESC LIMIT $limit` | `event_tick_kind` (002, `tick` prefix) | `window=20`, ≈3 events/tick → ≈60 rows |

Expected world size after 500 ticks: ≈1004 `Agent`, 2–4k `Fact` (append-only, superseded rows retained), ≈5k `Event`, ≈1.5k `KNOWS`/`KNOWS_ABOUT` edges. Requirements: every per-turn read is an index seek plus bounded expansion (depth ≤ 3, `raw_limit` ≤ 1500); no `AllNodesScan`, no unbounded `MATCH (n)`, no `labels()` call in a filter. `PROFILE` assertions on the 1004-agent fixture (AC-DL-13) gate the Phase 5 scale run.

### 1.4 SSoT invariants

| ID | Invariant | Enforcement | Check |
|---|---|---|---|
| INV-01 | Referential integrity: every `*_key` resolves to an existing `Entity` | `writer` resolves refs from the validated alias table before opening the tx; no free-form strings reach Cypher | C1 |
| INV-02 | No orphan facts: every Fact is produced by an Event or is `world_init` | `assert_fact` always creates `(:Event)-[:PRODUCED]->(:Fact)`; seed bypass only for `source=world_init` | C2 |
| INV-03 | No self-relationships, no duplicate open edges | templates reject `from == to`; `MERGE` on endpoints + open-edge guard | C3, C7 |
| INV-04 | Monotonic tick: exactly `tick -> tick+1`, commit marker last | `_WorldState` guard `WHERE w.tick + 1 = $tick`; skips impossible | C4 |
| INV-05 | One open `LOCATED_IN` per agent; exactly one if `alive` | close-then-open template + in-tx count guard | C5 |
| INV-06 | Whitelist predicates only | `ValidatedTurn` rejects unknown predicates before any DB call; re-checked in-tx | C6 |
| INV-07 | No direct LLM writes (WF_01) | only `graph/writer.py` holds `socius_rw`; retrieval uses `socius_ro`; templates are static files; CI asserts no `session.run` outside `graph/` | `test_no_dynamic_cypher` |
| INV-08 | Facts append-only; `statement`/`confidence` never rewritten | writer has no update path; supersession/retraction only; CI greps forbidden `SET f.statement` | `test_fact_supersession` |
| INV-09 | Knowledge temporally sound: `learned_tick <= tick`, no knowledge before observation | template stamps `learned_tick`; retrieval filters it | C11 |
| INV-10 | `Task.assignee_key` equals the open `ASSIGNED_TO` agent | both updated in one template | C8 |
| INV-11 | Projection bijection: open `MA_DŁUG` edge iff active debt Fact | Fact and edge written in the same tx | C9 |
| INV-12 | No overlapping validity for functional predicates | append closes the previous active Fact before opening the new one | C10 |
| INV-13 | No visibility leakage: every rendered node is covered by `$allowed_visibility`, ownership, or a root belief/perception edge | retrieval predicate 1.2.9(d); serializer never expands beyond the slice | C12, AC-DL-11 |
| INV-14 | Belief integrity: `KNOWS_ABOUT`/`PERCEIVED` references an existing entity and `learned_tick`/`tick` >= the target's observation or creation tick | writer resolves targets and stamps the tick; claims only via T3 | C13 |
| INV-15 | Every `claim` contradicting `objective` truth, or two exclusive beliefs, has a `Contradiction` node linked in the same tx | T3/T10 create claim + `CONFLICTS_WITH` + `DOUBTS` together | C14 |

```cypher
// C1 dangling references
MATCH (f:Fact) WHERE NOT EXISTS { MATCH (:Entity {key:f.subject_key}) }
   OR (f.object_key IS NOT NULL AND NOT EXISTS { MATCH (:Entity {key:f.object_key}) })
RETURN f.key LIMIT 50;
// C2 orphan facts
MATCH (f:Fact) WHERE f.source <> 'world_init'
  AND NOT EXISTS { MATCH (:Event)-[:PRODUCED]->(f) } RETURN f.key LIMIT 50;
// C5 location cardinality (includes agents with zero open locations)
MATCH (a:Agent) OPTIONAL MATCH (a)-[r:LOCATED_IN]->(:Location) WHERE r.valid_to_tick IS NULL
WITH a,count(r) AS n WHERE (a.status='alive' AND n<>1) OR (a.status<>'alive' AND n>0)
RETURN a.key,a.status,n;
```

C3 (`MATCH (x:Entity)-[r]->(x)`), C4 (tick regression), C6 (`f.predicate NOT IN $whitelist`), C7 (duplicate open edges), C8 (assignment mismatch), C9 (projection mismatch both directions), C10 (overlap of active facts), C11 (`KNOWS_ABOUT` before `learned_tick`), C12 (non-public node with no belief/perception edge, or `visibility IS NULL`), C13 (belief edge whose `learned_tick` precedes the target's `observed_tick`), and C14 (contradiction without an open `Contradiction`) live in `graph/cypher/checks/`, run after every turn in debug mode, and always in acceptance tests.

### 1.5 Query library
All templates are `.cypher` files bound with parameters and executed on the `socius_ro` session. The only dynamic element is traversal depth, validated against `{1,2,3}` and selected from pre-generated `q_ego_d1/d2/d3.cypher`; the visibility-checked variants `q_ego_vis_d1/d2/d3.cypher` are the same files plus the 1.2.9(d) predicate and are what the solver actually calls. Nothing from input is interpolated.

**(a) Agent core** (two index seeks, no traversal explosion):

```cypher
MATCH (a:Entity:Agent {key:$agent_key})
OPTIONAL MATCH (a)-[loc:LOCATED_IN]->(l:Location) WHERE loc.valid_to_tick IS NULL
WITH a, l
CALL { WITH a MATCH (a)-[k:KNOWS]->(o:Agent) WHERE k.valid_to_tick IS NULL
       WITH o, k ORDER BY k.trust DESC, o.key LIMIT $neighbour_cap
       RETURN collect({node:o{.key,.name,.status,.role}, rel:k{.trust,.affinity,.version}}) AS neighbours } RETURN a AS agent, l AS location, neighbours;
```

**(b) Ego-centric subgraph, n=1..3, temporal window.** Depth blocks are unrolled; hop2/hop3 only expand from `expandable` labels, and directional types traverse outwards only. This prevents knowledge leakage: an Agent reaches its own `KNOWS_ABOUT` facts, and every Fact in the slice must carry a root `KNOWS_ABOUT` edge with `learned_tick <= $tick`, so a Fact cannot enter through another Agent's knowledge.

```cypher
MATCH (root:Entity:Agent {key:$agent_key}) MATCH (root)-[r1]-(n1:Entity)
WHERE type(r1) IN $hop1_types AND coalesce(r1.valid_from_tick,0) <= $tick
  AND (r1.valid_to_tick IS NULL OR r1.valid_to_tick > $tick)
  AND (NOT type(r1) IN $directional OR startNode(r1)=root)
  AND (NOT n1:Fact OR (n1.status='active' AND n1.observed_tick <= $tick
       AND (n1.valid_to_tick IS NULL OR n1.valid_to_tick > $tick)
       AND EXISTS { MATCH (root)-[ka:KNOWS_ABOUT]->(n1) WHERE ka.learned_tick <= $tick }))
OPTIONAL MATCH (n1)-[r2]-(n2:Entity)
WHERE n1.label IN $expandable AND type(r2) IN $hop2_types[n1.label]
  AND coalesce(r2.valid_from_tick,0) <= $tick
  AND (r2.valid_to_tick IS NULL OR r2.valid_to_tick > $tick)
  AND (NOT type(r2) IN $directional OR startNode(r2)=n1)
  AND (NOT n2:Fact OR (n2.status='active' AND n2.observed_tick <= $tick
       AND (n2.valid_to_tick IS NULL OR n2.valid_to_tick > $tick)
       AND EXISTS { MATCH (root)-[kb:KNOWS_ABOUT]->(n2) WHERE kb.learned_tick <= $tick }))
RETURN root,r1,n1,r2,n2 LIMIT $raw_limit;  // 600 (n=2), 1500 (n=3)
```

`q_ego_d3.cypher` repeats the second `OPTIONAL MATCH` block from `n2` with `$hop3_types[n2.label]`, the same temporal/knowledge filters, and `RETURN ... n3`. `$hop1_types` / `$hop2_types` are static maps in `domain/predicates.py`: from `Agent` -> `LOCATED_IN|KNOWS|KNOWS_ABOUT|ASSIGNED_TO|PARTICIPATED_IN|OWNS|MA_DŁUG`; from `Fact` -> `SUPERSEDES` only; from `Task` -> `REQUIRES|ASSIGNED_TO|UPDATES`; from `Event` -> `OCCURRED_AT|PRODUCED|PARTICIPATED_IN`; from `Location` -> `LOCATED_IN|OCCURRED_AT`. `directional = [KNOWS_ABOUT, ASSIGNED_TO, PARTICIPATED_IN, OCCURRED_AT, PRODUCED]`; `LOCATED_IN` is deliberately traversed both ways so co-located agents surface, while outward-only `KNOWS_ABOUT` prevents a shared Fact from leaking another agent's knowledge.

**(c) Task list** (open assigned tasks; the local unassigned pool is a separate repository call):

```cypher
MATCH (a:Entity:Agent {key:$agent_key})-[r:ASSIGNED_TO]->(t:Task)
WHERE r.valid_to_tick IS NULL AND t.status IN $statuses
RETURN t{.key,.title,.status,.priority,.progress,.due_tick,.location_key} AS task ORDER BY t.priority DESC, coalesce(t.due_tick,1000000), t.created_tick LIMIT $limit;
```

**(d) Recent events:**

```cypher
MATCH (a:Entity:Agent {key:$agent_key})-[:PARTICIPATED_IN]->(e:Event)
WHERE e.tick <= $tick AND e.tick > $tick - $window
RETURN DISTINCT e{.key,.kind,.tick,.summary,.actor_key,.location_key} AS event
ORDER BY e.tick DESC, e.key DESC LIMIT $limit;
```

**(e) Neighbour-of-neighbour for System 2 reflection** (aggregated, not raw graph):

```cypher
MATCH (a:Entity:Agent {key:$agent_key})-[ab:KNOWS]->(b:Agent) WHERE ab.valid_to_tick IS NULL
OPTIONAL MATCH (b)-[bc:KNOWS]->(c:Agent) WHERE bc.valid_to_tick IS NULL AND c <> a
OPTIONAL MATCH (b)-[kb:KNOWS_ABOUT]->(fb:Fact)
WHERE kb.valid_to_tick IS NULL AND fb.status='active' AND kb.learned_tick <= $tick
OPTIONAL MATCH (b)-[bt:ASSIGNED_TO]->(tb:Task)
WHERE bt.valid_to_tick IS NULL AND tb.status IN ['open','in_progress','blocked']
RETURN b.key AS agent, ab.trust AS trust, collect(DISTINCT c.key)[0..$fanout] AS second_degree,
       count(DISTINCT fb) AS known_fact_count, collect(DISTINCT tb.title)[0..$sample] AS open_tasks
ORDER BY trust ASC, agent;
```

**(f) Consistency** checks are C1..C11 above; the suite asserts zero rows on the seeded world and after every tick. **Budget algorithm:** `raw_limit` is deliberately oversized; `budget.select()` enforces caps and is deterministic for a given graph state.
```python
LIMITS = Budget(max_nodes=120, max_edges=200, max_tokens=1200)   # System 2: 3200
TYPE_W = {"Agent": 1.0, "Location": 0.8, "Task": 0.9, "Fact": 0.6, "Event": 0.5}
def score(n, tick):
    age = max(0, tick - n.get("observed_tick", n.get("updated_tick", 0)))
    return TYPE_W[n["label"]] * (1 / (1 + age / 20)) * (0.5 + 0.5 * n.get("confidence", 1.0))
def select(nodes, edges, root_key, tick, limits):
    hop = bfs_hops(root_key, edges, max_depth=3)
    ranked = sorted(nodes, key=lambda n: (hop[n.key], -score(n, tick), n.label, n.key))
    keep, per_anchor = [], Counter()
    for n in ranked:
        if n.label == "Fact":
            if per_anchor[n.subject_key] >= 12: continue
            per_anchor[n.subject_key] += 1
        if n.label == "Event" and sum(k.label == "Event" for k in keep) >= 15: continue
        keep.append(n)
        if len(keep) == limits.max_nodes: break
    kept = {n.key for n in keep}
    edges = [e for e in edges if e.src in kept and e.dst in kept]   # referential closure
    return keep, sorted(edges, key=lambda e: (e.type, e.src, e.dst))[:limits.max_edges]
```

Ordering is `(hop asc, score desc, label, key)`, so truncation always drops the farthest and stalest nodes; at most 12 facts per subject and 15 events survive; edges are dropped after nodes and never dangle. When truncation occurs the header carries `trunc=1`.

### 1.6 Write path

`orchestrator` calls `writer.commit_turn(ValidatedTurn)` once per agent turn (`turn == tick`). `ValidatedTurn` contains only whitelisted actions, resolved `(label,key)` references, and `expected_version` values from the retrieval snapshot. A turn is one Neo4j transaction; there is no cross-turn write batching. Generated node keys are `<prefix>_<turn_id>:<suffix>` (`f_`, `t_`, `e_`) so the key regex holds, and every create template uses `MERGE (n:Entity:<Label> {key:$key})` so the supertype label is never lost.

| Action | Template | Idempotency key | Conflict policy |
|---|---|---|---|
| `move` | T1: close open `LOCATED_IN`, create new, emit Event | `"e_" + turn_id + ":move"` | agent version mismatch -> `Conflict` |
| `speak` | T2: Event + `PARTICIPATED_IN` for speaker/listener(s) | `"e_" + turn_id + ":speak:" + idx` | duplicate key -> replay, no dispatch |
| `assert_fact` | T3: supersede previous active Fact, MERGE new Fact as `truth='claim'`, `PRODUCED`, `KNOWS_ABOUT` to the actor only | `"f_" + turn_id + ":f:" + idx` | functional overlap guard in-tx; contradiction node if it negates a truth |
| `promote_fact` | T10: `SET f.truth='objective'`, `verification` note, Event, close the `Contradiction` | `"e_" + turn_id + ":promote:" + fact_key` | already objective -> no-op; no evidence -> `Conflict` |
| `retract_fact` | T4: close validity, `status='retracted'`, Event | `"e_" + turn_id + ":retract:" + fact_key` | already retracted -> no-op |
| `update_task` | T5: versioned `SET`, `UPDATES` Event | `"e_" + turn_id + ":task:" + task_key` | task version mismatch -> `Conflict` |
| `create_task` | T6: MERGE Task, optional `ASSIGNED_TO`, `DERIVED_FROM` | `"t_" + turn_id + ":t:" + idx` | duplicate key -> replay |
| `transfer_item` | T7: close `OWNS`, open new, Event | `"e_" + turn_id + ":item:" + idx` | owner mismatch -> `Conflict` |
| `change_relation` | T8: MERGE `KNOWS`, commutable clamped `SET trust/affinity` (+ `last_reason`), `version+1`, self-loop refused before write | `_TurnAudit.turn_key` (S2 turn key; T8 emits no Event) | no `expected_version` guard — deltas commute, so there is no lost update (B §4.5) |
| `idle` / `reflect` | T9: Event only; narrator may also create Tasks/Facts | `"e_" + turn_id + ":idle"` | none |
`update_task` is `MATCH (t:Task {key:$task_key}) SET t.version=t.version+1 WITH t WHERE t.version=$expected_version+1 SET t.status=$status, t.progress=$progress, t.updated_tick=$tick` plus an `UPDATES` Event and, when the assignee changes, a closed/open `ASSIGNED_TO` pair.
```cypher
// T1 move — increment-then-verify CAS (a plain WHERE on a prior read is racy)
MATCH (a:Entity:Agent {key:$agent_key})
SET a.version = a.version + 1
WITH a
WHERE a.version = $expected_version + 1
MATCH (a)-[old:LOCATED_IN]->(:Location) WHERE old.valid_to_tick IS NULL
SET old.valid_to_tick=$tick, old.version=old.version+1, a.updated_tick=$tick
MATCH (l:Entity:Location {key:$to_key}) MERGE (a)-[r:LOCATED_IN]->(l)
ON CREATE SET r.since_tick=$tick, r.valid_from_tick=$tick, r.version=1 ON MATCH SET r.version=r.version+1
SET r.valid_to_tick=NULL, r.source=$source, r.confidence=$confidence
MERGE (e:Entity:Event {key:'e_'+$turn_id+':move'})
ON CREATE SET e.id=$event_id, e.label='Event', e.kind='movement', e.tick=$tick,
  e.summary=$summary, e.actor_key=$agent_key, e.location_key=$to_key,
  e.source=$source, e.dispatch_state='pending', e.version=1
MERGE (e)-[:OCCURRED_AT]->(l) MERGE (a)-[p:PARTICIPATED_IN {role:'actor'}]->(e);

// T3 assert_fact (append-only, supersession, projection)
MATCH (s:Entity {key:$subject_key}) WHERE s.version=$subject_version
OPTIONAL MATCH (prev:Fact {subject_key:$subject_key, predicate:$predicate, status:'active'})
WHERE $functional OR coalesce(prev.object_key,prev.object_literal)=coalesce($object_key,$object_literal)
SET prev.status='superseded', prev.valid_to_tick=$tick, prev.updated_tick=$tick,
    prev.version=prev.version+1
MERGE (f:Entity:Fact {key:'f_'+$turn_id+':f:'+$idx})
ON CREATE SET f.id=$fact_id, f.label='Fact', f.subject_key=$subject_key,
  f.predicate=$predicate, f.object_key=$object_key, f.object_literal=$object_literal,
  f.statement=$statement, f.confidence=$confidence, f.source=$source, f.observed_tick=$tick,
  f.valid_from_tick=$tick, f.status='active', f.turn_id=$turn_id,
  f.evidence_event_key='e_'+$turn_id+':speak', f.created_tick=$tick, f.updated_tick=$tick, f.version=1
FOREACH (p IN CASE WHEN prev IS NULL THEN [] ELSE [prev] END | MERGE (f)-[:SUPERSEDES]->(p))
WITH f MATCH (actor:Entity:Agent {key:$actor_key}) MERGE (actor)-[ak:KNOWS_ABOUT]->(f)
  ON CREATE SET ak.learned_tick=$tick, ak.weight=1.0, ak.source=$source, ak.confidence=$confidence, ak.valid_from_tick=$tick
MERGE (e:Entity:Event {key:'e_'+$turn_id+':speak'}) ON CREATE SET e.id=$event_id, e.label='Event', e.kind='observation', e.tick=$tick, e.summary=$statement, e.actor_key=$subject_key, e.source=$source, e.dispatch_state='pending', e.version=1
MERGE (e)-[:PRODUCED]->(f)
RETURN f.key;
```

Only the asserting actor receives a `KNOWS_ABOUT` edge in T3; other agents must learn the fact through a later observation or dialogue event, so knowledge cannot spread by assertion alone.

Projection rule: for materialized predicates the same transaction MERGEs `` (s)-[d:`MA_DŁUG` {fact_key:f.key}]->(o) `` and closes the previous open edge. Fact and edge cannot diverge because they are written in one tx and checked by C9.

The envelope is `guard_tick_ahead` (INV-04, before any write), then each action template in order (a dropped row means the optimistic `WHERE` failed -> `Conflict`), then `guard_invariants` (INV-05, INV-10..12), then `advance_tick` as the commit marker. Any exception aborts the whole transaction.

Rollback: validation failures happen before a session is acquired, so nothing is written. Any exception inside `commit_turn` rolls back all statements including already-created Events; the tick marker is last, so a rolled-back turn cannot advance time. Driver transient retries are bounded (`max_transaction_retry_time=2s`); `ConstraintViolation` and `Conflict` are not retried inside the driver — the orchestrator re-reads and permits one regeneration. Replaying a `turn_id` hits unique keys and returns existing state (`replayed=True`), so dispatch is effectively exactly-once (at-least-once plus event-key dedupe). Dispatch uses the Event outbox: `dispatch_state='pending'` survives commit and is the only Event field updated afterwards.

Facts append, never mutate. A correction is a new Fact with `supersedes_key` and a `SUPERSEDES` edge; the old one keeps `status='superseded'`, `valid_to_tick=tick`. Retraction closes validity and sets `status='retracted'` without deleting history, so reflection can explain "Kael believed X until tick 42". Tasks are the inverse: one mutable node with `version`, an `UPDATES` Event per transition, and allowed transitions in `domain/task_fsm.py` (`open -> in_progress -> done|failed`, any -> `cancelled`; no resurrection).

### 1.7 Serialization for the LLM
The renderer emits line-oriented text, not pretty JSON: fewer tokens, no escaping, and a deterministic grammar the model sees during SFT. Field names are 1-3 chars, values positional after `|`. Sections are fixed: the `SIM` header, then three labelled blocks in order — `TRUTH`, `BELIEF`, `UNCERTAIN` — each internally ordered agents, locations, facts, items, tasks, events, then one shared `EDGE` block. `TRUTH` holds only `truth='objective'` nodes; `BELIEF` holds nodes whose only justification is a root `KNOWS_ABOUT`/`PERCEIVED` edge and always carries `via=`, `learn=`, `conf=`; `UNCERTAIN` holds `conf < 0.70` or `conflict=1` (open `Contradiction`). `vis=` and `own=` carry visibility provenance, so the model can reason about *who may know this*, and the test suite can diff the prompt against the ACL (INV-13). Nodes sort by `(label_rank, key)`, edges by `(type_rank, src, dst)`. Floats round to 2 decimals, `null` is omitted, strings strip `|`, newlines, and control characters.

```text
SIM t=42 n=10 e=8 trunc=0 vis=1
TRUTH
AGENT a:barris|Barris|najemnik|mood=-0.20|energy=0.55|gold=3|v=5
AGENT a:kael|Kael|szynkarz|mood=0.60|energy=0.80|gold=14|v=7
LOC l:karczma|Karczma|tavern|vis=PUBLIC
LOC l:rynek|Rynek|market|vis=PUBLIC
FACT f_seed_debt|s=a:barris|p=MA_DŁUG|o=a:kael|amt=20|conf=0.95|t=0|st=active|vis=PUBLIC|org=world_init
ITEM i_noz|nóż|weapon|vis=PUBLIC
TASK t_seed_debt|Ściągnąć dług od Barrisa|open|pri=7|prog=0.00|due=60|by=world_init|vis=PUBLIC
EVENT e_041|dialogue|41|Barris zaprzecza długowi|actor=barris|loc=karczma|vis=LOCATION
BELIEF conf>=0.70
FACT f_042_1|s=a:barris|p=UKRYWA|o=i_noz|conf=0.70|t=42|st=active|vis=SECRET|own=a:barris|via=PERCEIVED|learn=42
UNCERTAIN conf<0.70
TASK t_seed_roof|Naprawić dach stajni|open|pri=4|prog=0.00|by=narrator|conf=0.55
EDGE e1|a:kael|LOCATED_IN|l:karczma|since=3
EDGE e2|a:kael|KNOWS|a:barris|trust=0.30|aff=0.40|last=41
EDGE e3|a:barris|MA_DŁUG|a:kael|amt=20|fact=f_seed_debt|vis=PUBLIC
EDGE e4|t_seed_debt|REQUIRES|l:karczma|qty=1
EDGE e5|a:kael|ASSIGNED_TO|t_seed_debt
EDGE e6|a:kael|KNOWS_ABOUT|f_seed_debt|learn=0|via=world_init
EDGE e7|a:kael|PERCEIVED|f_042_1|chan=sight|learn=42
EDGE e8|e_041|OCCURRED_AT|l:karczma
```

Omission is silent by design: at depth 2 the raw traversal also reaches `f_061` (`s=a:barris|p=UKRYWA|o=i_list|vis=SECRET|own=a:barris`) through Barris's own `KNOWS_ABOUT` edge, but Kael holds no belief or perception edge for it, so `q_ego_vis_d2` drops the node and its edges. The renderer emits no placeholder, no count and no hint, so `n=10` is the only number the model sees and the prompt cannot leak the existence of the secret. One belief is marked instead of asserted: `f_042_1` sits under `BELIEF` with `via=PERCEIVED|learn=42` because Kael saw Barris hide the knife, not because the world says so.

Field codes: `s/p/o` subject/predicate/object, `amt`, `conf`, `t` observed tick, `st` status, `pri`, `prog`, `due`, `by`, `v`, `trust`, `aff`, `last`, `loc`, `fact`, `qty`, `since`, plus provenance `vis`, `own`, `org`, `via`, `learn`, `chan`, `conflict`. Prompt IDs are handles: `label:key` for agents/locations (`a:kael`, `l:karczma`) and the prefixed key for facts/tasks/events/items (`f_seed_debt`, `t_seed_debt`); write actions must reference these handles and the validator maps them back through the alias table, rejecting invented ones before Cypher runs. Token estimate: ASCII-heavy lines average ~3.6 chars/token; this example is 1214 chars ≈ **337 tokens** for 10 nodes / 8 edges, about 9% above the unlabelled form, which is charged against the same budget. The S2 3200-token budget typically holds ~80 nodes / 130 edges; the full 120/200 cap truncates.

Measured slices: System 1 default (40 nodes/60 edges) ~900 tokens against a 1200 hard limit; dense input truncates from ~1650; System 2 reflection (90/150, aggregated) ~2800 against 3200; agent core plus open tasks (~5 nodes) reserve ~120 tokens unconditionally. `serializer.estimate_tokens(text)` uses `len(text) / 3.6`, calibrated in CI against the actual GGUF tokenizer (`llama_cpp.Llama.tokenize`) with a 10% safety margin; if the estimate exceeds budget, `budget.select()` reruns with a smaller `max_nodes`. Reservation order: agent core and open tasks, hop-1, facts, events, hop-2 (WN_04).

### 1.8 Seed world and migrations

Fixture `world/demo_v1.json` is validated by `domain.ontology.WorldFixture` and loaded by `socius db init`: 3 agents, 2 locations, 8 facts, 3 tasks, 2 events, 2 items, all `source=world_init`, keys are stable slugs and seed-created facts/tasks carry `_seed_` so they are recognizable and resettable (JSON abridged below: 2 of 8 facts and 3 of 3 tasks shown; events/items omitted).

```json
{"world": {"key": "world", "tick": 0, "seed": 1337, "schema_version": 1},
 "agents": [
   {"key": "kael", "name": "Kael", "role": "szynkarz", "mood": 0.6, "energy": 0.8, "gold": 14,
    "traits": ["lojalny", "podejrzliwy"]},
   {"key": "barris", "name": "Barris", "role": "najemnik", "mood": -0.2, "energy": 0.55, "gold": 3,
    "traits": ["porywczy", "dumny"]},
   {"key": "marta", "name": "Marta", "role": "gończyni", "mood": 0.4, "energy": 0.9, "gold": 9,
    "traits": ["spostrzegawcza"]}],
 "locations": [
   {"key": "karczma", "name": "Karczma", "kind": "tavern", "region": "Stare Miasto"},
   {"key": "rynek", "name": "Rynek", "kind": "market", "region": "Stare Miasto"}],
 "edges": [
   {"type": "LOCATED_IN", "from": "kael", "to": "karczma", "since_tick": 0},
   {"type": "LOCATED_IN", "from": "barris", "to": "karczma", "since_tick": 0},
   {"type": "LOCATED_IN", "from": "marta", "to": "rynek", "since_tick": 0},
   {"type": "KNOWS", "from": "kael", "to": "barris", "trust": 0.3, "affinity": 0.4}],
 "facts": [
   {"key": "f_seed_debt", "subject": "barris", "predicate": "MA_DŁUG", "object": "kael",
    "amount": 20, "known_by": ["kael", "barris"], "statement": "Barris winien Kaelowi 20 grzywien", "confidence": 0.95},
   {"key": "f_seed_work", "subject": "kael", "predicate": "PRACUJE_W", "object": "karczma",
    "known_by": ["kael"], "statement": "Kael prowadzi Karczmę", "confidence": 1.0}],
 "tasks": [
   {"key": "t_seed_debt", "title": "Ściągnąć dług od Barrisa", "priority": 7, "assignee": "kael",
    "due_tick": 60, "created_by": "world_init"},
   {"key": "t_seed_herbs", "title": "Dostarczyć zioła na Rynek", "priority": 5, "assignee": "marta",
    "created_by": "world_init"},
   {"key": "t_seed_roof", "title": "Naprawić dach stajni", "priority": 4, "created_by": "narrator"}]}
```

Loader compiles to `UNWIND $rows AS row MERGE (n:Entity {key:row.key}) SET n += row.props` batches in one transaction; it expands each fact's `known_by` list (default: subject) into `KNOWS_ABOUT` edges and creates the materialized `MA_DŁUG` edge from the active debt Fact, so C9 passes immediately. `socius db init` refuses a non-empty world unless `--force`, which resets first.

Migrations are numbered Cypher files applied lexically by `graph/migrations.py`. DDL auto-commits, so each file is a statement sequence, not one transaction; the runner records `(:_Migration {id, checksum, applied_at, duration_ms, statement_count})` only after every statement succeeds. Mid-file failure sets `_WorldState.schema_dirty=true` and blocks further migration until reset (schema rollback is not attempted).

Files: `001_entity_constraints` (uniqueness), `002_lookup_indexes` (range/composite/text), `003_relationship_indexes` (relationship ranges), `004_fulltext` (fallback index), `005_backfill_fact_labels` (batched data migration via `CALL ... IN TRANSACTIONS`), `006_concurrency` (activation/visibility/contradiction indexes, 1.3.1), `007_backfill_visibility` (sets `visibility`, `truth`, `origin` on legacy nodes, then C12 can drop its `NULL` branch). DDL files are non-transactional; data files commit per batch. Checksums are SHA-256; CI fails if an applied file's checksum changes (`test_migrations_immutable`). New behavior is a new numbered file. Reset: `socius db reset --yes` drops constraints/indexes by name (DDL identifiers cannot be parameters; names come from `SHOW CONSTRAINTS`/`SHOW INDEXES` and are validated against `^[a-z0-9_]+$`), deletes nodes in batches (`MATCH (n) CALL { WITH n DETACH DELETE n } IN TRANSACTIONS OF 10000 ROWS`), re-runs migrations, optionally re-seeds. Test teardown discards the container.

### 1.9 Testing the data layer

```python
# tests/graph/conftest.py
@pytest.fixture(scope="session")
def neo4j_container():
    with Neo4jContainer("neo4j:5.26-community").with_admin_password("testpass") as c:
        yield c

@pytest_asyncio.fixture
async def seeded(neo4j_container):
    async with AsyncGraphDatabase.driver(neo4j_container.get_connection_url(),
                                         auth=("neo4j", "testpass")) as d:
        await run_migrations(d); await load_fixture(d, "world/demo_v1.json")
        yield d
        async with d.session() as s: await s.run("MATCH (n) DETACH DELETE n")
```

| Test layer | Tooling | Proves |
|---|---|---|
| Schema/migrations | pytest, testcontainers, `SHOW CONSTRAINTS` | DDL idempotent twice; checksums immutable; seed loads; C1..C11 zero rows |
| Repository queries | `seeded`, 10k-node generator | depth 1/2/3 shapes, temporal filtering, knowledge isolation, budget caps |
| Visibility / belief | `vis_matrix` fixture (public/location/group/owner/secret per agent), 200 random `(agent,tick)` slices, raw vs filtered diff | zero leakage at d1..d3; every rendered non-public node has a belief/perception edge; claims never appear under `TRUTH`; omitted nodes leave no count or placeholder |
| Concurrency / scale | `asyncio.gather` on conflicting turns, expired leases, 1004-agent synthetic graph, `PROFILE` | one winner per `(node, version)`; loser gets `Conflict(actual, holder)`; lease reclaimed after `lease_expires_tick`; hot paths are index seeks |
| Write path | action sequences, `asyncio.gather` on conflicting turns | one commit wins, other raises `Conflict`; rejected turn leaves zero delta; replay idempotent |
| Property-based | Hypothesis action sequences | INV-01..INV-15 after every turn; shrinking finds a minimal corrupting sequence |
| Query plans / serialization | `EXPLAIN`/`PROFILE`, golden files, GGUF tokenizer | no `AllNodesScan`; plan uses `entity_key_unique` or `fact_active_lookup`; byte-identical render within 10% token estimate |

```python
@settings(max_examples=200, deadline=None)
@given(turns=action_sequences(agents=["kael", "barris", "marta"], max_turns=40))
async def test_invariants_hold_after_every_turn(seeded, turns):
    async with seeded.session() as s:
        for tick, actions in enumerate(turns, start=1):
            try: await s.execute_write(commit_turn, validated(actions, tick))
            except (Conflict, ValidationRejected):
                assert await graph_delta(seeded, tick) == 0      # rollback leaves no trace
                continue
            for check in CHECKS: assert await run_check(seeded, check) == []
```

| ID | Criterion | Requirement |
|---|---|---|
| AC-DL-01 | Migrations apply cleanly twice on an empty DB; seed loads 3 agents / 2 locations | WF_06, Phase 1 |
| AC-DL-02 | Ego n=2 retrieval p95 <= 25 ms on 10k nodes / 50k edges; no `AllNodesScan` | WF_02, WF_04, WN_03 |
| AC-DL-03 | Knowledge isolation: context never contains facts without a `KNOWS_ABOUT`/`PERCEIVED` path unless `vis=PUBLIC` (C12) | WF_04, WN_03 |
| AC-DL-04 | Rejected turn leaves a byte-identical graph dump (no partial writes, tick unchanged) | WF_01 |
| AC-DL-05 | Two concurrent conflicting writes: exactly one commits; no duplicate open `LOCATED_IN` | WF_01 |
| AC-DL-06 | Replaying a committed `turn_id` yields the same graph and one dispatch | WF_01 |
| AC-DL-07 | Supersession/retraction preserves history and never rewrites `statement` | WF_01, Phase 4 |
| AC-DL-08 | 120-node/200-edge context <= 3200 tokens; default System 1 slice <= 1200 | WN_04 |
| AC-DL-09 | After 500 simulated ticks, C1..C14 return zero rows | WF_01, Phase 5 |
| AC-DL-10 | All mutation Cypher comes from `graph/cypher/write/`; none in `orchestrator`/`inference` | WF_01 |
| AC-DL-11 | Visibility leakage: over 200 randomized `(agent,tick)` slices, a raw 2-hop traversal and the rendered prompt differ only by dropped nodes, and no `SECRET`/`OWNER`/`GROUP` node appears without a root belief or perception edge (C12, INV-13) | WF_04, WN_03 |
| AC-DL-12 | Conflict/optimistic lock: two concurrent turns on the same node commit exactly once; the loser receives `Conflict` with expected/actual version and lease holder, its transaction leaves zero delta, and a lease past `lease_expires_tick` is reclaimed instead of deadlocking | WF_01 |
| AC-DL-13 | Scale index checks on 1004 agents / 50k edges: activation, due-task and event-window reads `PROFILE` as `NodeIndexSeek`/`NodeIndexRangeScan` (no `AllNodesScan`, no unbounded expansion), p95 ≤ 15 ms, and a full pass touches context proportional to ACTIVE agents only | WF_02, WF_04, WN_03 |
| AC-DL-14 | Contradiction containment: an injected false claim stays `truth='claim'`, reaches only believers, opens a `Contradiction`, never enters `TRUTH`, and is never promoted without recorded evidence (C13, C14, INV-14, INV-15) | WF_01, Phase 5 |

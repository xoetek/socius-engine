# Source survey

Architect-owned snapshot of read-only whole-`src` surveys produced by the `src-surveyor` project
agent (`.pi/agents/src-surveyor.md`). This is planning input, not a gate contract and not cleanup
authorization. Cleanup candidates are only *noted for* [`TECH_DEBT.md`](TECH_DEBT.md) (cleaner-owned);
nothing here is approved work.

## Latest survey — 2026-12-29, `main` @ `263de1c` (D98 + cleanup-D98 merged; pre-D99, romance)

A focused read-only `src-surveyor` pass before **D99** (Living world roadmap #4: romance —
attraction, courtship, partnership). No file modified. (Condensed.)

- **Action surface is a closed 9-variant discriminated union** (`domain/actions.py:146-159`)
  mirrored in six places that must move together: the action model + `AgentAction` union;
  `domain/writes.py:24-53` `WriteActionKind`; a `graph/cypher/write/T*.cypher` template + the
  `graph/writer.py:41-67,86-131` maps + params; `orchestrator/gatekeeper.py:180-198,456-495`
  `_base_actions`; `orchestrator/validators.py` (`KNOWN_ACTION_TYPES:147-159`, self-target
  `:679-693`, reference fields `:943-957`, per-action block e.g. `PAY_GOLD` `:797-833`);
  `orchestrator/context_builder.py:1041-1131` `_affordance_lines` + `domain/prompts_pl.py:17-80`
  (`SYSTEM_PROMPT`, `STRUCTURED_HINT_TEXT`); and `orchestrator/turn_envelope.py:44-53,66-96`
  (`_ACTION_FIELDS`/`_TARGET_FIELD_BY_TYPE`/`_ALIASES`). Next write template id after `T28_death`:
  **`T29_*`**.
- **No offer/accept state exists.** D74 `PYTANIA` is a *lexical* proxy over committed speech
  Events (`domain/questions.py:44-69`; rendered `context_builder.py:1243-1330`, window 20 ticks);
  nothing is stored or closed. Reusable idea: derive pending state from committed Events + a
  bounded window (same idiom as `_question_lines`/`_active_knows_trust`); not reusable: matching,
  exclusivity, typed decline. D99 must design the handshake explicitly.
- **`KNOWS` is the only trust/affinity carrier**: `T8_change_relation.cypher:5-14` / identical
  `T24_relation_note.cypher:5-14` (props `since_tick`, `valid_from_tick`, `valid_to_tick`,
  `trust` clamp ±1, `affinity` 0..1, `last_interaction_tick`, `last_reason`, `version`); no
  version guard, deltas commute; `domain/trust.py:24-48` holds `TRUST_DEAL_FLOOR` and the delta
  table. `HOP1_TYPES` (`prompts_pl.py:266`) is a hard retrieval boundary — a new `PARTNER` edge is
  invisible unless listed there (and ranked in `graph/serializer.py:27-41` `TYPE_RANK` for budget
  trimming); S1 renders KNOWS as `KRAW src|KNOWS|tgt|trust=…|aff=…`
  (`context_builder.py:1425-1442`, explained `prompts_pl.py:43-46`).
- **Affordances (`DOSTĘPNE`) are prompt-only guidance, not a gate.** Every hard precondition
  lives in `SemanticValidator` + gatekeeper re-check + the Cypher template backstop (PAY_GOLD:
  `validators.py:797-833`, `gatekeeper.py:456-495`, `T20_transfer_gold.cypher:9-13`). A
  courtship threshold gate must be in all three layers; constants belong in `domain/trust.py`.
- **Adult/life-stage derivation is reusable** (`day_clock.py:263-291`, `ADULT_AGE_YEARS = 16`
  `:93`), Python (`context_builder.py:861-874`) and Cypher (`T28_death.cypher:114-121`).
- **Refusals vs declines.** `E_*` refusals trigger repair and, unrepaired, `degraded=True`
  (`turn.py:656,695,942,1014`; harness metrics by code `benchmarks/harness/metrics.py:463-560`).
  A **declined proposal must not be an `E_*`** — record it as a committed Event (normal
  template) and/or digest-excluded diagnostics (`TurnDiagnostics` is excluded by construction,
  `domain/decision.py:668-670`); `TickReport` top-level fields move the digest unless excluded.
- **Consistency registry** (`graph/queries.py:46` loads `cypher/checks/*.cypher`; `RULES`
  `orchestrator/consistency.py:20-39`; `INVARIANTS`/`CHECKS = C1..C18` `domain/invariants.py:164`):
  D99 adds `C19_*.cypher` + `RULES["C19"]` + `INV-20` + `range(1,20)`. Note the D98 interaction:
  `T28_death` keeps `KNOWS`/`CALLS`/family ties (`T28_death.cypher:12`), so a dead partner's
  `PARTNER` edge stays open — the "one active partner" rule must be scoped to **living** partners.
- **Manifest:** a new action variant + prompt clause moves `action_schema_sha256`,
  `structured_hint_sha256`, `system_prompt_sha256` and `mock_context_sha256.*`
  (`tools/prompt_manifest.py:678-696`) → `pair_required` per D70 V6. No fixture change needed
  (`world/demo_v1.json` / `scenarios/scale-20.json` already carry `gender`/`birth_tick`;
  `EdgeSeed` accepts arbitrary types, `domain/ontology.py:161-196`).
- **Test pins that will move by design:** exact affordance strings
  (`tests/unit/test_d52_affordances_intent.py:254,294,352,377,417`,
  `test_d73_identity_naming.py:141,163`, `test_d93_speech_truth.py:343-344`,
  `tests/integration/test_d52_affordances_intent.py:277`), the action-field table
  (`tests/unit/test_d21_prompt_contract.py:28-36`), the `PAY_GOLD` hint assertion
  (`test_d48_world_effects.py:168`), manifest key lists (`test_prompt_manifest.py:49-63,125-130`).
  Deterministic mock/scripted adapters (`api/mock.py:33-50`,
  `simulation/scripted_inference.py:120-158`) emit explicit action literals and stay additive-safe.

## Previous survey — 2026-12-29, `main` @ `ca8b0f5` (D97 + cleanup-D97 merged; pre-D98, old-age death and memory)

A focused read-only `src-surveyor` pass before **D98** (Living world roadmap #3): where agent
status is (not) used, the engine-driven write seam, what a death must touch, and the digest /
fixture tripwires. No file modified. (Condensed.)

- **`AgentStatus` is vocabulary only.** `ALIVE/DEAD/ABSENT` (`domain/enums.py:65-68`); only
  `"alive"` is ever written (`graph/seed.py:67`), nothing branches on it, `ABSENT` is unused.
  One Cypher check already understands non-alive: `C05_location_cardinality.cypher:6-7`
  (`status <> 'alive'` ⇒ no open `LOCATED_IN`, no transit).
- **Nothing skips a dead agent today.** `self.agents = list(agents)` is a static snapshot
  (`orchestrator/tick_engine.py:168`); scheduler/`fail_closed_plan` (`:406-413`), routine records
  (`tick_turns.py:242-259`), character tick and daily planner (`tick_world.py:185,312`), S2 pool
  (`tick_engine.py:749-757` + `_s2_located_agents:101-107`), player forced wake
  (`tick_player.py:33-71`) and `activation_signals.cypher` (no `a.status` filter) all treat every
  agent as alive; `_agent_line` (`context_builder.py:841-879`) renders no `status`.
- **Engine-driven write seam is established** (no new plumbing): a `ValidatedAction(kind=…)` +
  `gatekeeper.commit_turn(strict_graph_version=False, turn_namespace=…, lease_owner=…)` — see
  character tick (`tick_world.py:239-250`), ambient beat (`:89`), arrival pass
  (`tick_arrivals.py:130-137`), daily planner (`tick_world.py:378`), S2 barrier
  (`tick_lifecycle.py:52-67`). A new kind needs: `domain/writes.py:21-49` (`WriteActionKind`),
  `writer.py:35-58` (`TEMPLATE_BY_KIND`), `_VERSION_GUARDED`/`_GUARD_BY_KIND` membership
  (`:62-113`), a `_<kind>_params` branch + optional-param `setdefault`s (`:896-1009`),
  `tick_constants.py:24-41` namespace/lease owner.
- **Template numbering:** write templates run to `T27` (`T27_player_introduce.cypher`), and
  `read/T26_speak_target_present.cypher` already exists — BACKLOG's `T26_death` would collide;
  a new write template is **`T28_death.cypher`** (D98-D2).
- **What a death must touch — existing idioms vs missing.** (a) `died_tick` does not exist
  anywhere yet (`Agent.status` `domain/models.py:89`); `migrations/V002_lookup_indexes.cypher:3`
  already indexes `a.status`. (b) Closing edges: `valid_to_tick` + `version` + `updated_tick`
  idiom at `T19_arrive.cypher:11-15`; `OWNS` close at `T18_drop_item.cypher:11-16`; `ASSIGNED_TO`
  in `T6_task_claim.cypher:8-10`/`T10_transfer_item.cypher:15`. (c) Journey props
  (`moving_from`/`moving_to`/`arrival_tick`/`travel_ticks`/`moving_path`) set by
  `T18_move.cypher:8-13`, cleared by `T19_arrive.cypher:16-17` — death must clear all five
  (`C05:7`). (d) Event writes: node props `T2_speak.cypher:10-14`/`T17_improv_event.cypher:9-13`,
  witness block `T2_speak.cypher:41-52`; **`EventKind` has no `death`** (`enums.py:100-110`).
  (e) Gold is a prop (`models.py:94`, only `T20_transfer_gold.cypher:15` moves it); items via
  `OWNS` + `owner_*`/`visibility` (`T7_item_claim.cypher:26-35`, `T18_drop_item.cypher`) — no
  template zeroes gold or bulk-drops items today. (f) Open tasks: `ASSIGNED_TO` +
  `Task.assignee_key` must move together (INV-10, `C08_assignment_mismatch.cypher`); no
  reassignment/failure template exists. (g) `KNOWS`/`CALLS` must stay (memory); `activation_signals.cypher:11-14`
  `trusted_company` silently loses a dead peer.
- **Refusals:** closed `E_*` enum (`domain/errors.py:55-107`) — **no `E_AGENT_DEAD`** yet;
  `E_TASK_NOT_ASSIGNED` (`:79`) exists but is unused in `src/`. Actor/target guards belong beside
  `E_IN_TRANSIT` (`orchestrator/validators.py:626-641`, target loop `:671-706`), with a
  commit-time backstop like the `T26_speak_target_present` guard (`writer.py:288-306`). Player
  bindings stay (`api/engine.py:451-500`); refusal receipt precedent `reason=validation.code`
  (`:622,820`). `at(...)` goes false automatically once `LOCATED_IN` closes
  (`domain/conditions.py:182-184`, `T22_condition_at.cypher:4-12`) — pin it with a test.
- **Determinism/digest tripwires:** runtime seed helpers `derive_seed(session_seed, tick, salt)` /
  `make_rng` (`simulation/rng.py:31-53`) — D97's `_LIFECYCLE_STREAM_SALT = 0xD97` is a
  *worldgen* fixture stream, not a runtime roll; `deterministic_digest()` (`domain/decision.py:636-716`)
  includes `agents`/`cognitive_active`/`deferred_turns`/`activation_ratio`/`routine`/`commands`
  and excludes clock/diagnostics/ingress fields (`:650-701`) — any new `TickReport` field must be
  digest-excluded or it moves every recorded digest. `tests/e2e/test_determinism.py:15-32` (10-tick
  loop, no repository ⇒ engine paths must stay no-ops without a repo) and
  `scenarios/scale-20.json` byte identity (`tests/unit/test_d97_age_gender_lifecycle.py:148-153`,
  `test_d56_worldgen.py:99`) are the hard tripwires.
- **Checks:** `C01..C16` registered via a `.cypher` file in `graph/cypher/checks/` (auto-discovered
  `graph/queries.py:42-46`), `INVARIANTS` + `CHECKS` (`domain/invariants.py:148`, currently
  `range(1,17)`), `RULES` (`orchestrator/consistency.py:19-36`). Natural D98 checks: dead ⇔
  `died_tick` set, `died_tick <= tick` and `>= birth_tick`, dead ⇒ no open `LOCATED_IN`/transit;
  no open task with an open `ASSIGNED_TO` to a dead agent.

## Previous survey — 2026-12-29, `main` @ `19e4a8b` (D96-a merged, cleanup skipped; pre-D97, age/gender/life stages)

A focused read-only `src-surveyor` pass before **D97** (Living world roadmap #2): where an agent's
identity is modelled/seeded, what the prompt surface renders, the circadian seam, and the
regeneration blast radius of adding `birth_tick` + `gender`. No file modified. (Condensed.)

- **Agents are defined twice, neither has age/gender.** Fixture seed model `AgentSeed`
  (`domain/ontology.py:118-133`, `extra="forbid"`) and graph entity model `Agent`
  (`domain/models.py:75-86`, `extra="forbid"`). The **only** `:Entity:Agent` creation path is
  `graph/seed.py:183-193` (static Cypher in `_NODE_TEMPLATES`), fed by `_agent_row`
  (`graph/seed.py:54-71`); props written today: `label,name,kind,role,mood,energy,gold,traits,
  status,cognitive_state,next_think_tick,source,confidence,visibility,schema_version,
  created_tick,updated_tick,version` (+ `id` ON CREATE). No migration adds Agent columns
  (migrations are index/constraint/backfill only). `domain/enums.py:64-76` holds `AgentStatus`/
  `AgentKind` (natural home for a gender enum).
- **Worldgen draws from two streams with a byte-identity contract.** `simulation/worldgen.py`:
  keys `agent_%04d` `:334`, roles cycle `ROLES` `:19`, names `_first_name(i)+_LAST[i%6]`
  `:230,285` (index-derived, no draws), main stream draws `mood/energy/gold` `:342-344`, extra
  stream `seed^0xD56` `:25,310` for routes/items/fact confidence `:355-403`. `tests/unit/
  test_d56_worldgen.py:101-112` **byte-compares `scenarios/scale-20.json`** against
  `generate_fixture(20, seed=42, …)` and `:182-205` pins concrete RNG numbers — a new draw on an
  existing stream shifts every later value (D73 RNG-order rule).
- **D96 age helpers are pure, tested and unconsumed in `src/`**: `age_days`
  (`domain/day_clock.py:263`) raises when `birth_tick > tick` (`:269-270`), `life_stage_for`
  `:273` (child <16y / adult 16–54y / elder ≥55y via `days_per_year`). No caller under `src/`.
- **Prompt surface (the pair-moving part).** `DAY_HEADER_TEMPLATE = "DZIEN %(day)s |
  faza=%(phase)s"` (`domain/prompts_pl.py:199`, rendered in `context_builder.py:224-235` from
  `day_for`/`phase_for` — **no hour, no night flag**). `ContextBuilder._agent_line`
  (`orchestrator/context_builder.py:795-811`) renders `AGENT a:<key> (<Name>)|<role>|mood=…|
  energy=…|gold=…|traits=…|social=…|purpose=…`; D39/D45 kept the pre-D39/pre-D45 form
  byte-identical when the props are absent (same pattern applies to `plec`/`wiek`/`etap`). Depth
  lines re-render agents at `:972,1048`; a second `AGENT` renderer exists for snapshots in
  `graph/serializer.py:144-152` (key,name,role,mood,energy,gold,v). Prompt consumers parse
  `AGENT a:` by key only (`api/mock.py:60-69`, `simulation/scripted_inference.py:74-84`); prompts
  use ASCII Polish (`DZIEN`, `faza`, `godzina`-style, no diacritics).
- **Circadian seam is clean and pure.** `domain/character.py:38 character_tick` (active −0.02
  energy / resting +0.04; mood drift 5 %, +0.15 bonuses) and `:71 character_needs_tick`
  (social/purpose) — pure functions of flags, **no clock input**. The call site
  `orchestrator/tick_world.py:199` already has `tick_id` and `self.ticks_per_day` in scope but
  passes no night flag. Numeric pins that would move at night ticks: `tests/unit/
  test_d39_character.py:11-23,26-63`, `tests/integration/test_d39_character.py:189,334-343`,
  `tests/integration/test_d45_needs_tick.py:140-148`, `tests/unit/test_d45_character.py`.
- **Invariants are Cypher-only.** `domain/invariants.py:23-138` (INV-01..16 + `CHECKS`) maps to
  `graph/cypher/checks/C01..C15`; the rule map is `orchestrator/consistency.py:20-123`.
  `C04_tick_regression.cypher` already walks entity `created_tick/updated_tick` vs the world tick
  — the natural neighbour for `birth_tick <= tick` (or a new C16). No check reads gender today.
- **Digest/replay risk.** `TickReport` (`domain/decision.py:546`) carries the D96 clock view as
  **digest-excluded** observability `:655-666`; `AgentTurnReport` fields are digest-included. A
  per-agent derived age/stage must stay out of `deterministic_digest()` (render-time derivation,
  not report state) — `tests/e2e/test_determinism.py:27-38` and `orchestrator/consistency.py:
  118-123` pin the trace digest.
- **Manifest blast radius.** `tools/prompt_manifest.py:687` hashes `world/demo_v1.json` bytes
  (`fixture_sha256`) and re-renders the context from it (`mock_context_sha256`), so a prompt-line
  or fixture change moves both → `evaluate_eligibility` `:703-760` returns `pair_required`
  (expected-diff shape in `tests/unit/test_prompt_manifest.py:441-497`).
- **Demo bridge has its own agent Cypher** (`examples/bridge/server.py:263-292`,
  role/mood/energy/gold) — not manifest-covered; touching it is D103's business, not D97.
- **mypy strict** covers `src/` but not `tests/` (`pyproject.toml:110-114`); worldgen rows are
  `list[dict[str, Any]]`, so a new field is validated only through `AgentSeed`/`WorldFixture`.

## Previous survey — 2026-12-28, `main` @ `76b92f9` (D96 + cleanup-D96 merged; pre-D96-a, demo clock theme)

A focused read-only `src-surveyor` pass before **D96-a** (demo clock theme, `examples/`-only): what
the merged D96 clock surface exposes to a host, what the demo bridge/views forward today, and
where the theme hooks in. No file modified. (Condensed from the surveyor report.)

- **D96 is fully present and wired in `src/`.** `domain/day_clock.py`: constants `:76-93`
  (`SEASONS` `:88`, `NIGHT_START_HOUR` `:89`, `NIGHT_END_HOUR` `:90`, `HOLIDAYS` `:92`
  `{"boze_narodzenie": (0, 1)}`), validators `:136`/`:164`, view helpers `year_for:189`,
  `day_of_year:200`, `season_for:211`, `hour_of_day:220`, `is_night:232`, `holiday_for:247`,
  `age_days:263`, `life_stage_for:273`, `ClockConfig:288`, `ClockView:303`, `clock_for:316`.
  `TickEngine.run_tick` writes the 8 clock fields onto every `TickReport`
  (`orchestrator/tick_engine.py:702-716`; model fields `domain/decision.py:555-572`,
  digest-excluded `:658-667`) and the trace writer serialises the whole report
  (`telemetry/tracing.py:32`), so **every D96+ trace row already stores the clock**.
  `WorldStateSnapshot` `api/view.py:82-95`, derivation `:301-337`; `api/__init__.py` exports
  `:90-101`/`__all__:166-178`; engine properties `api/engine.py:370-392`; settings
  `config/settings.py:185,194-196` + validators `:187-211`; CLI `cli/commands/run.py:83-129`.
- **Per-tick clock needs no `src/` change for a host**: the values live on the `TickReport` the
  bridge already holds. `clock_config` on `TraceView` (`api/view.py:165-174`) matters only for
  `world_state()` re-derivation, which otherwise falls back to
  `ClockConfig(ticks_per_day=last.ticks_per_day)` + default calendar/night (`:317-322`).
  Legacy (pre-D96) rows parse with clock defaults via `TickReport.model_validate`
  (`api/view.py:116-124`) — the raw JSON lacks the 8 keys, so presence is detectable.
- **The demo bridge forwards no clock fields today.** `examples/bridge/server.py`: `_feed_row`
  `:1292-1325` carries only `ticks_per_day` (`:1313`); `health()` `:1247-1275` hand-computes
  `world_day = tick // ticks_per_day + 1` (`:1250,1261`) — a duplicate of `day_for`; `world()`
  `:1327-1352` and `society()` `:1354-1400` carry no clock; `TraceView` constructed without
  `clock_config` (`:1108`); bridge args `:1844-1938` expose no clock flags (settings/env drive
  them, `get_settings` `:2147`, `create_engine` `:2177-2189`). Endpoints: `/api/health`,
  `/api/feed?after=&limit=`, `/api/feed?tick=N`, `/api/world[?tick=N]`,
  `/api/society[?tick=N]`, `POST /api/control` (`pause/resume/step/stop/rewind`).
- **Both views re-derive the day client-side** from `row.ticks_per_day` —
  `examples/town2d/index.html:2744-2746`, `examples/society/index.html:1980-1982` — ignoring the
  report fields. Theme today: only the dark `:root` variables (`town2d:8-20`, `society:8-17`);
  no overlay pass, no season/holiday hooks; town2d draws continuously via
  `requestAnimationFrame(draw)` (`:2380-2469`), society repaints on `redraw()` (`:2062-2066`).
  Replay scrub already fetches a feed row per viewed tick (`town2d:1270-1305`,
  `society:911-935`), so the theme can follow the viewed tick with no new endpoint.
- **Determinism holds today**: no `Math.random` in either view; `Date.now()` only for UI
  poll/debounce throttles (`town2d:1315,1703,2922,2937,2961`, `society:963`).
- **Tests that pin what D96-a will change**: `tests/unit/test_d87_demo_bridge.py` pins the exact
  feed-row key set `:407-440` and health keys `:361-400` (must be updated when clock keys are
  added); `tests/unit/test_d88_playback.py` replay-scrub consistency `:475-877` and the
  legibility / no-external-URL HTML assertions `:1170-1245`; `tests/unit/test_d92_demo_truth.py`
  has a node + fake-DOM/canvas harness (`:395-440`, `_run_view:502`) usable for pure-JS theme
  tests; fixtures build `TickReport` without clock fields (`test_d87_demo_bridge.py:89`,
  `test_d88_playback.py:81`).
- **Docs**: `docs/guides/RUN_GUIDE.md` §12 `:209` (health field table `:283` incl. `world_day`,
  playback/legibility `:308`, bridge JSON contract `:440-467`) — no clock/theme mention yet.
- **Legibility constraints to preserve**: D88-D5 map bubble cap (`town2d:521-524`, asserted
  `test_d88_playback.py:1225-1228`), D88-D6 trust-graph label/collision cap (`society:1406`,
  asserted `:1243-1250`), the no-external-URL check over both HTML files (`:1174-1177`).
- **Note, not a blocker**: `socius_engine.api` does not export `SEASONS`/`HOLIDAYS`/`NIGHT_*`
  constants — the demo already receives the season/holiday names via `ClockView`/`TickReport`
  fields, so no `src/` change is needed (`age_days`/`life_stage_for` are exported but unconsumed
  in `src/` — D97 prep).

## Previous survey — 2026-12-28, `main` @ `45ff62b` (cleanup-D95 merged; pre-D96, Living world roadmap)

A focused read-only `src-surveyor` pass before the first Living-world gate (D96 — calendar, clock
and day/night cycle): the time/clock surfaces and the shared touch points a read-only clock view
must cross. No file modified. (Condensed; full report read by the architect.)

- **One clock, fully derived from `tick`.** `domain/day_clock.py` holds all day/phase math —
  `day_for` `:102`, `phase_for` `:112`, `phase_window` `:127`, `day_end_tick` `:143`,
  `daily_task_key` `:154`, `plan_daily_task` `:305`, `validate_ticks_per_day` `:81` — plus
  `TICKS_PER_DAY = 20` `:54`, `PHASES = DAY_PHASES = ("rano","poludnie","wieczor","noc")`
  (`prompts_pl.py:331`), `PHASE_LENGTH` `:57` (default-only; do not use in new parameterised
  helpers), `MIN/MAX_TICKS_PER_DAY = 4/240` `:59-60`. No stored day/phase anywhere.
- **`ticks_per_day` is the only clock setting, with a complete, replicable pattern:** `Settings`
  field + shared validator (`config/settings.py:171-177`), env/`.env` int-decoder sources
  (`:26-101`, `_TicksPerDay*Source` wired at `settings_customise_sources` `:186-210`),
  `create_engine(..., ticks_per_day=None)` (`api/engine.py:1443,1454-1456,1552-1590`), CLI
  `socius run --ticks-per-day` (`cli/commands/run.py:79-99`), component ctors
  (`ContextBuilder:163-166`, `MemorySynthesizer:138-141`, `TickEngine:132-135`), `TickReport`
  field (`domain/decision.py:554`, digest-excluded `:639`), session `profile` + rewind check
  (`api/engine.py:1094-1106,1190-1197`), docs (`API.md:285-295`), tests
  (`tests/unit/test_d57_clock_granularity.py`).
- **No calendar/season/hour/age/gender/birth/death surface exists in `src/`** — only
  `AgentStatus.ALIVE/DEAD/ABSENT` (`domain/enums.py:64-67`) and `status: "alive"` seeded
  (`graph/seed.py:65`). `Agent` model (`domain/models.py:84-96`) has no age/gender fields.
- **Day header rendering** is one template `DAY_HEADER_TEMPLATE = "DZIEN %(day)s | faza=%(phase)s"`
  (`prompts_pl.py:199`), rendered as the mandatory second core line
  (`context_builder.py:224-229`) — prompt-visible (any rendering change is a prompt change; D97,
  not D96). `SYSTEM_PROMPT:28-29` tells agents to express time in ticks only.
- **`TickReport` / digest.** `TickReport` (`domain/decision.py:546-616`, `extra="forbid"`),
  `deterministic_digest()` exclude dict `:629-671` (inline-comment convention per field;
  `ticks_per_day` excluded `:554/:639`; `routine` deliberately covered `:585-587`); new clock
  fields MUST be added to that exclude dict or every replay digest moves. `WorldStateSnapshot`
  (`api/view.py:79-86`) carries only `tick, graph_version, session_id, trace_id`.
- **Manifest is neutral for D96.** `tools/prompt_manifest.py` hashes prompts/schemas/repair texts/
  fixture/budgets/mode/ticks (`:654-697`) and an allow-listed `behaviour_sha256` payload
  (`_behaviour_payload:214-245`); **`ticks_per_day` appears nowhere in the manifest payload**; a
  derive-only clock helper + digest-excluded report fields move no hash (manifest verdict neutral →
  no provider pair; mock re-stamp per the bench-stamp rule). `pair_required` for D96 would have to
  come from another reason flag. TD-108: the manifest mock run is 1 tick at the default clock.
- **API pinning.** `socius_engine.api.__all__` + `docs/engineering/API.md` are pinned by
  `tests/unit/test_d86a_docs_truth.py:32-38` (every pinned name must appear in `API.md`) — any new
  public name (e.g. `clock_for`/`ClockConfig`/`ClockView`) must be documented there.
- **Wall-clock reads live only in observability** (`simulation/rng.py:61-68` `utc_now`/
  `monotonic_ms`, `api/driver_lock.py`, `domain/ids.py:25`, `graph/migrations.py:87`,
  `cli/commands/bench.py:386`); none in `domain/` decision/clock paths.
- **Tests that pin the clock** (to extend, not break): `tests/unit/test_d44_day_clock.py:54-71`
  (constants + boundary table), `tests/unit/test_context_builder.py:546-581,632+` (`DZIEN` lines,
  mandatory core, line-prefix allowlist), `tests/unit/test_d57_clock_granularity.py` (settings/
  env/CLI/factory/rewind/ambient/S2/report `:692-701`), `tests/unit/test_d64_properties_domain.py`
  (`INV-CLOCK-1..4c` `:327-427`, digest-mutation list `:760-798` incl. `ticks_per_day` `:787`).
- **Carried gaps/risks**: TD-105 (duplicated env sources), TD-106 (`AMBIENT_OFFSET=2` breaks at
  `ticks_per_day` 4/8), TD-107 (clock threaded as kwargs, no `Clock` object), TD-108 (manifest
  mock run 1 tick), `phase_window` has zero `src/` callers, `days_per_year` default/validation
  open (recommend 20, divisible by 4 for four seasons), `hour_of_day` rounding at small
  `ticks_per_day` (`MIN=4` → degenerate hour mapping; formula `(tick % tpd) * 24 // tpd` works
  but aliases), `examples/bridge/server.py:1249-1250` computes `world_day` itself (demo side;
  D96-a reads the clock view).
- **D96 surface map (advisory):** `domain/day_clock.py` (new pure helpers + `ClockConfig`/
  `ClockView`/`clock_for`), `config/settings.py` (`days_per_year`, night window; env decoders),
  `api/engine.py` (`create_engine` override + session profile/rewind), `cli/commands/run.py`
  (`--days-per-year` parity), `domain/decision.py` (`TickReport` fields + digest excludes),
  `orchestrator/tick_engine.py:687` (populate), `api/view.py` (`WorldStateSnapshot` clock
  fields), `api/__init__.py` (`__all__`), `docs/engineering/API.md`, tests.

## Previous survey — 2026-12-23, `main` @ `93f4635` (D85 merged; whole-src + claim-evaluation passes)

Two read-only `src-surveyor` passes on current `main`: (1) whole-`src` inventory/wiring/dead-code,
(2) an evaluation pass — is the claimed state TRUE in the tree (README / ARCHITECTURE / recorded
probe outcomes). No file modified. Delta since the previous survey (`79b43ee`): `src/` 53 files
changed, +4,973/−2,731 (20 added, 33 modified) — a decomposition (`tick_engine.py` 2,300+ → 708
lines into 6 mixins + helpers; `turn.py` 1,972 → 1,034 into 5 `turn_*` modules), new
`domain/prompts_pl.py` (414 lines, one Polish surface), `domain/questions.py`, new behaviour from
D62/D63/D71/D73/D74/D75/D76/D79/D80/D81 — verified in code, not only commit text. (Condensed.)

### Inventory facts

- **115 `.py`, 24,980 lines, 11 packages** (`orchestrator/` 30 files/9,005 lines, `domain/` 22/4,691,
  `api/` 9/3,801, `graph/` 15/2,872, `cli/` 13/1,452); 66 `.cypher` in `graph/cypher/`, 8
  migrations; 165 test modules (1,530 test functions; collected suites: unit 1,932 · contract 15 ·
  e2e 3 = 1,950, integration 209, concurrency 6).
- **No TODO/FIXME/XXX in `src/**`; no `raise NotImplementedError`** — the only stub is a CLI flag:
  `cli/commands/replay.py:68-79` advertises `--into-session` and raises `SystemExit(... not
  implemented)`; no test references it.
- **Public API complete**: 52 `api.__all__` names all resolve and are exercised (4 by indirect
  tests only: `TraceViewPage`, `WorldStateSnapshot`, `IngressStatus`,
  `DEFAULT_MAX_PENDING_EXTERNAL_EVENTS`); 8 of 52 are undocumented in `docs/engineering/API.md`
  (`IngressStatus`, `ENTRY_POINT_GROUP`, `unregister_adapter`, `validate_adapter`,
  `AdapterProtocolError`, `AbstractEnvironmentAdapter`, `AgentTurnReport`, `AdapterFailure`).
- **Architecture rules**: gatekeeper-only writes hold on the turn path; **exceptions**:
  `orchestrator/conflict_suite.py` has 5 inline Cypher literals (`:93-201`, allow-listed) and 7
  direct `Writer.commit_turn` calls (race harness) — the only non-`graph/` module in the Cypher
  allow-list; `graph/seed.py` (18), `migrations.py` (2), `maintenance.py` (2) hold in-package
  literals.
- **Dead / dormant candidates**: `graph/retriever.py:55,58` `render`/`render_with_budget` (zero
  callers → `GraphSerializer` off the product prompt path; `context_builder` imports only
  `estimate_tokens`), `inference/grammar.py:11,15` (tests + `__init__` only; `part3-inference-ft.md:412`
  describes a dynamic handle-closure grammar that exists nowhere under `inference/`),
  `domain/ontology.py:70` `normalize_key`, `domain/decision.py:130,688` `TaskProposal`/
  `System2Reflection`, `domain/models.py` (type/doc surface), `telemetry/timing.py` (pure
  re-export), 5 unread `Settings` fields (`max_queue_wait_ms`, `consistency_interval`, `run_seed`,
  `log_level`, `api_cors_origins`) + `graph/budget.py:31` `Budget.max_tokens` unread,
  `domain/day_clock.py:127` `phase_window` (tests only).
- **Visibility gap**: `Visibility.SECRET` (`domain/enums.py:48`) is allowed in the ontology but has
  no branch in `context_builder._admission_map:340-393` (admitted only via a belief edge or never;
  appears intentional, undocumented).
- **Degradation-grade**: `api.create_engine` always opens Neo4j role connections
  (`api/engine.py:1496-1508`) — no graph-less API mode; only the low-level `TickEngine` runs with
  `repository=None`.

### Claim-vs-tree evaluation (spot-checked by the architect)

TRUE with file:line evidence: determinism surface (`domain/decision.py:604-663`, `batch_ids`
excluded), D81 serial == batched (`tests/integration/test_d64_golden_trace.py:190-241`, both D64
xfails closed), knowledge isolation (fail-closed renderer, belief provenance, `LOCATION` scope,
witness-scoped speech, `PRIVATE`), S2 per-kind dispatch + counters + digest independence,
D79 `RELATIONSHIP_DELTA` 1 → 4 (both `summary.json` artefacts), adapters/API/multi-client/
participant/geometry/scale/clock (D53–D60) wired and tested. Recorded probe numbers re-checked
against `benchmarks/results/external/*/summary.json` and `matrix-summary.json` — match (D71, D73,
D74, D75, D76, D77 lex@5, D79, D80).

PARTIAL / stale:

- **CI is manual-only and skips two suites**: `.github/workflows/ci.yml:3-4` (`workflow_dispatch`
  only, never on push/PR); the unit job runs `pytest tests/unit --cov-fail-under=60` (`:42`), so
  `tests/contract` (15), `tests/e2e` (3) and `make coverage-ratchet` run in **no** CI job
  (integration + concurrency jobs exist at `:53,63`).
- **Replay-from-decision-log is API-only**: `socius replay` verifies digests read-only
  (`cli/commands/replay.py:36-60`) and `--into-session` raises; only `SociusEngine.rewind`
  (`api/engine.py:1294-1326`) re-runs from recorded decisions. README's "byte-identical replay only
  in the replay/mock profile" names a `replay` profile that does not exist (`config/settings.py:165`).
- **README/ARCHITECTURE drift** (verified): README:102-103 "single `neo4j` admin user … future work
  (M5)" vs implemented `socius_ro`/`socius_rw` split (`config/settings.py:108-118`,
  `graph/provisioning.py:1`); README:42 "245 s @ 10.9 % ACTIVE" vs `benchmarks/scale.json` 1000-agent
  row `wall_s 252.73`, `active_ratio 0.0982`; README:132 "deterministic WAIT turns until the
  inference client lands" and README:40 "31 unit tests" (point-in-time text);
  `docs/engineering/ARCHITECTURE.md:6` "post-submission X2 in progress" (120 gates later) and
  `:31` "`view` (TUI)" vs `cli/commands/view.py:146-149` (`--tui` accepted and discarded);
  README:151 viewer-profile `api`/`ui` services do not exist in `docker-compose.yml` (services:
  `neo4j`, `llama-cpp`, `llama-cpp-s2`, `worker`).
- **Coverage ratchet local-only**: `tests/coverage_baseline.json` covers 5 modules (`graph/{budget,
  serializer,writer}.py`, `orchestrator/{gatekeeper,validators}.py`); enforced only by
  `Makefile:76-84`, not CI.
- **Working tree**: untracked `benchmarks/results/external/ab-armB-d37/` (the D37 post-roadmap pair,
  recorded as untracked on main by owner/architect decision — not a survey finding).
- **Single-seed / single-provider evidence base** (already disclosed in every gate row): D71–D80
  numbers are 1 seed × 1 provider (`DeepSeek-V4.1-Flash`), 36–80 ticks, 20-agent scenario.

Triage: see `BACKLOG.md` § "Engine state evaluation (2026-12-23)" for the two candidate gates and
`TECH_DEBT.md` TD-229..TD-238 for the registered code/doc candidates. Nothing here is authorized.

## Previous survey — 2026-12-22, `main` @ `79b43ee` (D61 + cleanup-D61 merged; run-quality roadmap / D71 focus)

Two read-only `src-surveyor` passes: an **external reference** on the recorded provider runs + the
interaction-quality metrics, then a feasibility pass over the proposed run-quality roadmap. No file
modified. (Condensed.)

### Metric facts (as measured, `benchmarks/harness/metrics.py`)

- `ENGINE_VOCABULARY` is a 21-literal frozenset matched by exact token equality (`:150-175`, `:658-659`);
  no id regex exists → `leakage_ratio 0.0` in D56 does not see `agent_0011`, `agenta 0019`,
  `agent 0008`, `loc_0003`, `item_0002`. `id_leakage` is unmeasured.
- `answerhood_from_reports` (`:904-981`): a reply is the first committed `SPEAK_TO` from the named
  addressee within `window` ticks (`:924-944`) — no lexical test, no "reply is itself a question" check,
  no same-tick replies, questions in the final window are unanswerable by construction (verified
  mis-counts in D56 s42 `unanswered_examples[4]` and the diag trace tick 11).
- The summary `dialogue` sample (`ab_external.py:762-779`) is a 12-row **horizon slice of graph events**
  (`recent_events.cypher`), kinds mixed (`dialogue/movement/task_update/observation/reflection`),
  `target` always `null` (no `target_key` property on Event nodes — targets are `PARTICIPATED_IN` edges).
- `society_from_reports` (`:1987-2135`) has no roster, no `agents_silent`, no fairness block; the roster
  exists in `ab_external.py` (~`:611`) and `scenario_effects` already reads `world["agents"]`.
- `--system2-every` does not exist in `ab_external.py`; `every_n_ticks=10` is hardcoded (~`:696`); the
  matrix spec keys are per-arm (`database` pinned in D56 to one DB → legal only at `workers == 1`);
  nothing in-repo creates a database (`arm_database()` expects a pre-provisioned DB).
- Manifest blind spots: `_mock_context` has **no Event node** (`_StubRepository.recent_events` → []),
  and the behaviour knobs (`SIGNAL_WEIGHTS`, `DEFAULT_THRESHOLD`, `max_silence_ticks`,
  `cognitive_budget`, `every_n_ticks`) are **not** in `CONFIG_FIELDS` → a behaviour-only gate gets
  `mock_restamp` from V6.
- A committed `SPEAK_TO` already wakes its named target next tick (D46 stimulus weight 2.0 ≥
  threshold); `event_priority` is never populated in production → stimulus-priority buys ordering only.
- S2: `_contract_hint()` returns `""` when `supports_json_schema` is True (the recorded provider), so
  the S2 contract hint is not sent; the `RELATIONSHIP_DELTA` payload contract is never shown to the
  model; D56 s43 rejected one proposal with `E_UNSUPPORTED_KIND`.
- Digest: `AgentTurnReport.prompt_hash` is digest-covered (`decision.py:163`, not excluded), so any
  prompt/context change moves digests; event `summary` strings are not in `DispatchCommand` but reach
  prompts via `ZDARZ` (so `prompt_hash` moves).

### Run evidence (numbers read from the summaries; D50 → D56)

D56 vs demo arms: degraded 4.1 %/2.2 % vs 27–78 % (D50 matrix), utterances 99/113 vs 12–57, six-gram
reuse ≤ 1.4 % vs 3–11 %, task claim precision 0.78/0.89 vs 0.0–0.20 (**world difference**: scale tasks
are `item_owned`-satisfiable), threads 42/47 (18 two-way) vs 4–10. Weak: opener ratio falls
mechanically with speech (0.60 → 0.12); answerhood best in D50 (small denominators); demo
`threads_with_both_speakers` flat (1–7 of 4–10) across D50–D52; `intent_commits` 0 in every recorded
summary; `improv_commits` 0/2; D55 is a latency probe (no dialogue); D70 summaries predate the
`evaluation`/`society` blocks and `d70-base` has no `degraded_rate`; D50 seed noise ±0.24 degraded rate.

### D71 planning facts (run-quality roadmap #1)

1. Fix the instruments add-only: `id_leakage` regex on verbatim text (+ S2 summaries), `answerhood` v2,
   honest `dialogue` sample via a harness-only target query, `society.fairness`, thread/honesty/address
   extras, `distinct_first_content_token_ratio`; roster via `scenario_effects`.
2. Pinned shapes to extend, not break: `test_ab_metrics.py:752-809` (degeneracy dict equality),
   `test_d56_society_metrics.py:268,398` (`society["speech"]` dict).
3. `--system2-every` + S2 call/skip counters; matrix pooling for the new keys.
4. Protocol v2 probe: 40 ticks, seeds 42/43 via `--matrix`, `--batch-size 16`, `--pause 0`,
   `--system2-every 5`, `--workers 2` with two pre-provisioned DBs (or serial + reason), budget
   ≤ 2.6 M tokens/arm, committed under `benchmarks/results/external/d71-scale-probe/`.
5. D71 is manifest-neutral (`mock_restamp`); the later behaviour gates depend on fixing the manifest
   blind spots first (D72).

---

## Previous survey — 2026-12-22, `main` @ `db22a3f` (D60 + cleanup-D60 merged; integration roadmap complete; D61 focus)

Read-only `src-surveyor` pass focused on **D61** (tech-debt wave + cleanup-inside-the-gate policy).
No file modified. (Condensed.)

### Key facts

- **`TECH_DEBT.md` census** (1197 lines): 132 rows → **110 `candidate`, 18 `done`, 3 `rejected`, 1
  non-conforming (TD-010)**. Rows are retained and status-flipped on resolution (precedent
  TD-001/002/005/009), so "delete a TD" = apply the change + flip the Status cell.
- **BACKLOG-named list re-verified**: TD-009 and TD-035 are **already `done`** (D70 / D54);
  TD-010 is half-done (link half; DOCX check remains); the other 11 (TD-031, 033, 037, 038, 047, 051,
  053, 034, 043, 014, 015) are open `candidate` with accurate line refs.
- **Cleanup policy today**: `WORKFLOW.md:383-401` (benchmark-neutral cleanup), `:713-725` (cleaner
  rules), `:189-196` (decision classes); `check-role-scope.sh:44-114` is **path-only** (implementer
  hard-denied `TECH_DEBT.md`/`TASKS.md`/`BACKLOG.md`/`AUDIT_REPORT.md`/`README.md`/`*.docx`;
  benchmark artefacts allowed only when declared in `ImplementerWrite:`); no line-count /
  gate-touched / deletion-only rule exists; `automation/tests/test-workflow.sh:243-292,715-733` is
  the only test of the guard; `prepare-worktree-sandbox.py:118-125` reads `ImplementerWrite` only.
- **TD-044**: `graph/queries.py` registry + `cypher/{read,write,checks}`; guard only covers
  `repository.py`/`writer.py` (`tests/unit/test_d37_graph_units.py:52-63`); **27 inline Cypher
  literals** in `graph/migrations.py:62,93`, `graph/maintenance.py:20,27`, `graph/seed.py:184-459`
  (18), `orchestrator/conflict_suite.py:93,103,119,148,201` (5; TD row's `:109` is stale).
- **TD-010b**: `tools/audit_repo.py:134-146` compares **mtimes only** (WARN `"DOCX is older than its
  sources; rebuild it"`); `docs/thesis/DOCX_NOTES.md` is the natural digest host; **no unit test
  covers `tools/audit_repo.py`**.
- **TD-035** already satisfied by D54 (`tick_engine.py:1301-1303` deterministic id from
  `(session, tick, ordinal, canonical_payload)`, `event_queue.py:41-45` ordering, `turn.py:641`
  `obs:{event_id}`), pinned `tests/unit/test_d54_recorded_ingress.py:227-252`.
- **TD-008**: `pip-audit` `pytest 8.4.2` → `PYSEC-2026-1845`; dev-dependency bump, needs its own
  gate — defer to D69.
- **TD-040/052/054**: three distinct duplications sharing one disposition (documented two-layer
  hardening) — register-only edit.
- **Activation evidence**: `WORKFLOW.md:759-765` (V6) mentions `--activation-count` only for the
  manifest-pair vote; the universal "Evidence format" (`:783-795`) and `TASKS.md:5` have no
  activation clause; practice exists only in merge records.

### Tests that pin / would break

`tests/unit/test_queries.py:20` (TD-043 removal), `tests/unit/test_context_builder.py:351` (TD-034
removal), `tests/unit/test_d37_graph_units.py:52-63` (TD-044 allow-list),
`automation/tests/test-workflow.sh:243-292,715-733` (scope guard), and the full suites. TD citations
in `archive/TASKS-HISTORY.md` (148), `CLEANUP_ANSWERS.md`, `TASKS.md`, `BACKLOG.md` stay valid
because rows are retained.

### D61 planning facts

1. Verified open list: 7 dead-code deletions (TD-031, 033, 037, 038, 047, 051, 053) + 8 dead-test
   items (041, 042, 050, 070, 085, 098, 104, 135); 4 decisions (TD-034, 043, 014, 015); TD-009/035
   already done; TD-008 deferred to D69; TD-040/052/054 register-only; TD-010 status fix.
2. Policy needs: `CleanupAllowance:` header field + `check-role-scope.sh` branch + `test-workflow.sh`
   cases + WORKFLOW prose; "revert test" is an evidence rule; `TECH_DEBT.md` declarable.
3. TD-044 smallest machine-checked option: repo-wide AST scan + explicit allow-list (test-only).
4. TD-010b: sha256 over `tools/pages_to_docx.py` + `ch*.md` recorded in `DOCX_NOTES.md` + unit test.
5. Activation-evidence sentence goes in WORKFLOW "Evidence format" + `TASKS.md:5`.
6. D61's own activation count is 0 (negative result, per the new policy).

---

## Previous survey — 2026-12-22, `main` @ `751a751` (D59 + cleanup-D59 merged; D60 focus)

Read-only `src-surveyor` pass focused on **D60** (world geometry adapter, optional; promotes D6). No
file modified. (Condensed.)

### Key facts

- **No geometry exists anywhere**: no `x/y/z`/`position`/`coord*` in `src/`, `migrations/`,
  `graph/cypher/**`, `world/`, `scenarios/`, `benchmarks/harness/**` or tests; movement is
  location + ticks (`Location` nodes, `CONNECTS {travel_ticks}` `domain/ontology.py:165-278`,
  `find_route` `:224-249`, `MoveTo.target_location_id` `domain/actions.py:51-53`, validator
  `E_LOCATION_UNREACHABLE`/`E_ALREADY_THERE` `orchestrator/validators.py:655-682`, in-transit
  refusal `:583-598`, `T18_move`/`T19_arrive`, arrival pass `tick_engine.py:1322-1425`).
- **The extension seam exists**: `WorldCommand.payload` (`simulation/adapter.py:65-76`),
  `Observation.meta` (`:52-62`), `WorldSnapshot` (`:78-85`), closed `ActionType` incl. `"MOVE"`
  (`:46-48`); reference adapters ignore unknown payload keys (`simulation/scripted.py:212-224`);
  `WorldCommand` is not digested (`TickReport` digests `DispatchCommand.action`,
  `domain/decision.py:288-301,481`).
- **`AdapterCapabilities` is a frozen dataclass with no extension slot** (`adapter.py:87-95`);
  `validate_adapter` only checks `protocol_version` (`api/adapter_loading.py:195-201`); only
  `supports_world_snapshot` is consumed (`tick_engine.py:2006-2007`); conformance checks
  capabilities (`testing/conformance.py:268-281`).
- **`get_observations()` has no engine consumer**: adapter calls in `TickEngine` are
  `drain_external_events` (`:407`), `apply_actions` (`:722`), `on_tick_end` (`:733`),
  `get_world_snapshot` (`:2010`); `get_observations` is API + conformance only (`api/engine.py:178-181`,
  `testing/conformance.py:137`) — so there is no adapter→context perception path.
- **A `MoveTo` coordinate field is not free**: `tools/prompt_manifest.py:469` hashes
  `AgentDecision.model_json_schema()` → `action_schema_sha256` → `pair_required`
  (`tests/unit/test_prompt_manifest.py:231-253`); pydantic serialises defaults (proof:
  `"duration_ticks":1` in checked-in traces), so `payload_hash` → `idempotency_key`
  (`orchestrator/executor.py:70-78`) → `TickReport.commands` → digest would move for every future
  `MOVE_TO` tick at default.
- **Core-purity guards already exist**: `graph/writer.py:638-681` whitelists move params and drops
  extras; `context_builder.py:173-183` renders exits as `Location.key + travel_ticks`;
  `WorldFixture` is `extra="forbid"` (`domain/ontology.py:149-162`).
- **Visibility is witness/location-based only** (`T2_speak`, `T18_move:17-22`, `T19_arrive:26-31`,
  `ego_vis_d{1,2,3}.cypher`) — no geometric perception.
- Checked-in traces with `MOVE_TO` no longer replay-verify (measured; `socius replay` is read-only
  and only used on freshly generated traces).

### Tests that pin current behaviour

`tests/unit/test_d49_movement.py` (`:115-145,156-182,291-305,526-627`),
`tests/integration/test_d49_movement.py` (`:173,197,379,443,475,527`),
`tests/unit/test_d48_world_effects.py:473-489`, `tests/unit/test_d53_api_adapters.py:96-270`,
`tests/contract/test_adapter_contract.py:36-70`, `tests/unit/test_d54_testing_kit.py`,
`tests/unit/test_scripted_adapter.py`, `tests/unit/test_d54_recorded_ingress.py:379-381` (frozen
digest), `tests/e2e/test_determinism.py:27-37`, `tests/unit/test_prompt_manifest.py:72-114,231-253`,
`tests/unit/test_replay_view.py`, `tests/unit/test_ontology.py`, `tests/unit/test_predicates.py`,
`tests/unit/test_envelope_normalisation.py` (`extra="forbid"`).

### D60 planning facts

1. No geometry in the tree; the seam (`WorldCommand.payload`, `Observation.meta`, `WorldSnapshot`)
   is open and already tolerates extra keys.
2. `AdapterCapabilities` has no extension slot; a default-off `supports_coordinates` flag is additive
   and harmless (not in `TickReport`).
3. Adding `target_position` to `MoveTo` moves `action_schema_sha256` (provider pair required) and
   changes the `MOVE_TO` digest at default → D60 must not do it.
4. Pathing/time stay with the graph; the adapter owns points — `Location.key` authoritative,
   coordinates adapter-private ephemera.
5. No line-of-sight and no perception wiring (`get_observations` unconsumed) — park both.
6. D6 open questions answered in `TASKS.md` D60-D1..D6.

---

## Previous survey — 2026-12-22, `main` @ `f643903` (D58 + cleanup-D58 merged; D59 focus)

Read-only `src-surveyor` pass focused on **D59** (participant mode: talk to / possess / private
speech / spectator; promotes D8). No file modified. (Condensed.)

### Key facts

- **Speech is Agent-only**: `T2_speak.cypher:4` `MATCH (a:Entity:Agent {key:$agent_key})`, listeners
  `MERGE (t:Entity:Agent …)` (`:14-16`), witnesses = co-located Agents auto-MERGEd (`:27-36`),
  `visibility='PUBLIC'` hard-coded (`:8-11`). `Visibility` = `PUBLIC/OWNER/GROUP/LOCATION/SECRET`
  (`domain/enums.py:43-48`) — **no PRIVATE**. A non-Agent actor fails the target reference check as
  `E_REF_UNKNOWN_NODE`; a bypassed check ends in misleading `E_LEASE_HELD` (`writer.py:186-196`) or a
  phantom `:Agent` MERGE (`T2:15`, would fail `C12_visibility_null`).
- **Event access is participation-gated, not visibility-gated**: `ego_vis_d{1,2,3}.cypher:25-30`
  requires root `PARTICIPATED_IN|PERCEIVED`; `visibility` is never consulted for Events. So
  "private speech" = **suppress the witness MERGE** + leak audit, not an enum value alone.
  Leak points: `event_participants.cypher:2-5` → next-tick `AGENT_SPEECH` stimulus
  (`tick_engine.py:1098-1140`); `TickReport.external_events[*].payload.summary`;
  `TickReport.commands[*].action.dialogue` (digest-covered, `socius view --json`);
  `context_builder._admission_map:295-315`; `recent_events.cypher:2`.
- **No human/Player identity in code**: `client_id` is a free string (D58 `api/binding.py:47`);
  `Source`/`Origin` (`enums.py:123-137`) have no human member; `AgentKind.PLAYER` exists but nothing
  reads `kind` (`seed.py:59,187`); `submit_external_event` does not validate `actor_id` against
  `_known_agents` (`api/engine.py:520`).
- **No path for externally authored agent actions**: `run_prepared(prefetched=…)` runs the full
  validator chain (`turn.py:1088-1091`) but nothing feeds it from `tick_engine`/`engine`;
  `run_tick(recorded_decisions=…)` → `_commit_recorded` **skips the validators** (`turn.py:904-906`).
  One turn per agent per tick pinned by `turn_id = session:tick:agent` (`gatekeeper.py:60-72`) + `G1`
  replay check; distinct namespaces exist for `s2`, `move:<agent>:<tick>`, `world`, `ambient`,
  `character`; leases via `L1_guard_lease` (`S1_LEASE_OWNER`, `S2_LEASE_OWNER`, `MOVE_LEASE_OWNER`).
- **D58 surface to reuse**: `ClientBindingRegistry` 1:1 + bundle persistence (`api/binding.py`,
  `api/session.py`), `submit_external_event` receipts/idempotency/bounded queue, `TraceView`,
  `DriverLock`, `step()`.
- **Prompt rendering**: `ZDARZ t=<tick> <actor_key>[->target]: "<summary>"` (`context_builder.py:684-701`);
  observation visibility only `actor_id == agent_id ∨ agent_id in target_ids` (`turn.py:616-618`);
  `SYSTEM_PROMPT` (`turn.py:209-228`) and `_agent_line` know no non-agent speaker.
- **Timing**: host input drained at the start of the next tick (`api/engine.py:620-626`,
  `tick_engine.py:399-401,412`); `EventQueue.ingest` rolls late rows to `frozen+1`
  (`event_queue.py:36-37`); inference has no timeout/cancel in `turn.py` — no in-flight interrupt.
- **Digest**: `commands` and `routine` are digest-covered (`domain/decision.py:462-465,381-383`);
  ingress rows/receipts excluded; a human-authored command shifts that tick's digest; live turns
  mint `uuid4()` `context_id` (`turn.py:645`) — possession needs deterministic ids for replay.

### Tests that pin current behaviour

`tests/integration/test_d35_witness.py:173,213,243`; `tests/unit/test_d46_stimulus.py:116,154,174,191`;
`tests/integration/test_d46_visibility.py:61`; `tests/unit/test_context_builder.py`;
`tests/unit/test_serializer.py`; `tests/integration/test_retrieval.py`;
`tests/integration/test_consistency_check.py`; `tests/unit/test_d54_recorded_ingress.py`
(`:227,336,363,666,758`); `tests/integration/test_d55_interactive_profile.py` (`:125,222,261`);
`tests/unit/test_d58_multi_client.py` (`:167-285,409,468,510,593,691,712,752,784,828,884`);
`tests/integration/test_d58_multi_client.py` (`:97,131,188,298,343`).

### D59 planning facts

1. Speech is Agent-only (actor/ listener / witness all `:Entity:Agent`); no PRIVATE visibility.
2. Event access is participation-gated — private needs witness suppression, not an enum alone.
3. No Player identity; `client_id` is a string; `AgentKind.PLAYER` inert.
4. No external action-authorship path that runs the normal validators; the recorded path skips them.
5. One turn per agent per tick per namespace; possession needs its own namespace/lease owner + a
   rule for the agent's own S1 turn.
6. D58 gives bindings, receipts, idempotency, cursor view and the driver lock to build on.
7. Human dialogue renders through the existing `ZDARZ` line shape; no prompt change intended.
8. Input is next-tick-boundary only; no interrupt; inference is not cancellable.
9. Leak points for private content: witness stimulus, trace external summary, trace command
   dialogue / `socius view --json`, admission map, `recent_events`.
10. Digest covers commands/routine — human-authored actions are digest-visible; deterministic ids
    required for replay.

---

## Previous survey — 2026-12-22, `main` @ `640688a` (D57 + cleanup-D57 merged; D58 focus)

Read-only `src-surveyor` pass focused on **D58** (multi-client frontends: fan-out, ingress, sessions).
No file modified. (Condensed.)

### Key facts

- **One writer seam**: `SociusEngine` (`api/engine.py`) wires `TickEngine` + `Writer`/`Gatekeeper`;
  `cli/commands/run.py:100-172` duplicates that wiring inline (parity pinned by
  `tests/integration/test_d53_api_parity.py:64`); `api/worker.py:88-152` runs `run_tick` in a loop
  with a ready file and SIGTERM handling. **No driver lock / session lease / re-entrancy guard** in
  `api/` or `cli/` — only per-agent per-turn exclusivity (`L1_guard_lease`, `L2`, `V008` turn_key).
- **Trace** = append-only JSONL, one line per tick, `flush()` per record, no fsync
  (`telemetry/tracing.py:28-34`); row order = tick order; `TickReport.tick_id` is the only monotonic
  sequence; `trace_id = "<session>:tick:<n>"`. **No cursor/stream API**: `socius view` loads the
  whole file (`cli/commands/view.py:24-29`); `replay` has `--from-tick` but is digest verification
  only (`cli/commands/replay.py:68-79`, `--into-session` refused). Graph anchors:
  `_WorldState {key:'world', tick, graph_version}` (`domain/models.py:225-235`,
  `repository.world_state()`).
- **Ingress** (D54/D55): `submit_external_event` appends to an **unbounded** list
  (`api/engine.py:299,338-394`); **no idempotency key, no client identity, no cross-tick dedup**
  (deterministic `event_id` hashes `session/tick/ordinal/payload`, `tick_engine.py:820-821`); **no
  accepted/rejected/deferred response** (only totals); no per-row outcome. Outbound `WorldCommand`
  already carries `idempotency_key` (`domain/decision.py:280-294`, `executor.py`).
- **No client identity**: `session_id` is a session label; `Run`/`_Run` (`domain/models.py:255`)
  exists only as a constraint (`migrations/V001_constraints.cypher:8`).
- **Transport is in-process + CLI + JSONL only** (`pyproject.toml:21-29`); `httpx` only for the
  outbound inference client; `test_d53_packaging.py:153-154` asserts no fastapi/uvicorn.
- **Latent hazards**: `INV-04` claimed but unenforced (`domain/invariants.py:43-48` vs
  `graph/cypher/write/L5_seal_tick.cypher:2-3` — bare `SET w.tick = $tick`); session trace path is
  scenario+seed keyed (`api/engine.py:804-808`) so two sessions collide; `save_session` writes
  non-atomically (`api/session.py:213-227`); `rewind` unlinks+recreates the trace
  (`api/engine.py:604-611`) changing inode; `save_session` refuses non-contiguous-from-0
  (`api/engine.py:458-461`); `EventQueue._seen` unbounded (`orchestrator/event_queue.py:21-30`).
- **D7 not needed**: dialogue is `:Event {kind:'dialogue', visibility:'PUBLIC'}` with
  `actor`/`listener`/`witness` `PARTICIPATED_IN` edges (`T2_speak.cypher:8-36`), no thread field;
  D50's social-thread metric is pair-derived (`benchmarks/harness/metrics.py:1652-1696`).
- **What breaks with two hosts on one session**: interleaved trace lines with duplicate `tick_id`
  (silent, per-record digests still pass); `L5_seal_tick` has no cursor guard so a lagging writer can
  move `w.tick` backwards; per-agent conflicts mostly caught by leases/versioning except unleased
  `character_tick`; non-atomic bundle writes + trace inode change under a tailing reader; two
  private `_pending_external` queues with no shared ordering or dedup.

### Tests that pin current behaviour

`tests/unit/test_d55_interactive_profile.py` (`:426,492,529,613,670,753`),
`tests/integration/test_d55_interactive_profile.py` (`:125,222,261`),
`tests/unit/test_d54_recorded_ingress.py` (`:227,294,315,336,539,666,758`),
`tests/integration/test_d53_api_parity.py` (`:64,123,188`), `tests/unit/test_d53_api_adapters.py`
(`:96,270`), `tests/unit/test_d53_packaging.py:153-154`, `tests/unit/test_replay_view.py`
(`:45,51,63,78`), `tests/unit/test_d57_clock_granularity.py:685,697`.

### D58 planning facts

1. One writer seam exists; **no enforcement** (no lock of any kind) — D58-D2 must add one.
2. Trace is tail-able append-only JSONL with `tick_id` monotonic; **no read-view/cursor API**.
3. Ingress is thin: unbounded list, no `client_id`, no idempotency, no receipts, no per-row outcome.
4. No client identity; `session_id` only; `Run` model inert.
5. Transport in-process + CLI + JSONL only (no server, no new deps).
6. `INV-04` claimed, unenforced in `L5_seal_tick.cypher` — make it real or correct the claim.
7. Trace path collision (scenario+seed) and non-atomic bundles / rewind inode change — fan-out hazards.
8. `save_session` refuses non-contiguous-from-0; `rewind` replays from 0; `replay --into-session` refused.
9. D7 threads not needed for D58; D50 thread metric is pair-derived.
10. D9 open questions answered in `TASKS.md` D58-D1..D6 (transport, one writer, cursor view,
    identity ≠ agent, single-writer per session, no collaborative authority).

---

## Previous survey — 2026-12-22, `main` @ `7a22c83` (D56 + cleanup-D56 merged; D57 focus)

Read-only `src-surveyor` pass focused on **D57** (clock granularity for dual mode). Deep-read every
clock-touching file; docstring + reference scan elsewhere. No file modified. (Condensed.)

### Key facts

- **The clock is two module constants**: `TICKS_PER_DAY = 20`, `PHASE_LENGTH = 5`,
  `PHASES = ("rano","poludnie","wieczor","noc")` (`domain/day_clock.py:39-41`); day/phase derived,
  never stored (`:62-76`: `day_for = t // TICKS_PER_DAY + 1`, `phase_for = PHASES[(t %
  TICKS_PER_DAY) // PHASE_LENGTH]`); `phase_window` `:79-90` has **no src caller** (tests only).
- **No config surface exists**: no `Settings` field (`config/settings.py`), no `create_engine`
  kwarg (`api/engine.py:737-756`), no `--ticks-per-day` (`cli/commands/run.py:44-68`,
  `bench.py:198-206`), no env var, **no validator** (nothing rejects 0, -1, >20, non-multiple-of-4).
- **Consumers**: `context_builder.py:149-151` renders `DZIEN {day_for(tick)} | faza={phase_for(tick)}`
  unconditionally into the core bucket → S1 (`turn.py:640`) and S2 (`synthesizer.py:266` both get it;
  verified in a mock run); day-boundary planner `tick_engine.py:412-417` (`tick_id % TICKS_PER_DAY
  == 0`), `_daily_plans` `:1389-1496`, key `daily:<day>:<agent>:<slot>` (`day_clock.py:93-101`), caps
  `PLANNER_MAX_OPEN=2`, `NARRATOR_MAX_OPEN=1`; `due_tick` = day end `day_clock.py:246`; S2 horizon
  `synthesizer.py:579` `due_tick > tick + TICKS_PER_DAY` → `E_SCHEMA_TYPE`; D56 society throughput
  `benchmarks/harness/metrics.py:2032,2054` reads the **module constant**, not a run clock.
- **What breaks if the constant moves (each verified or read)**:
  1. `phase_for` `day_clock.py:76` has no bound → `IndexError` at `ticks_per_day > 20` (verified
     `phase_for(39)` with 40); `< 20` silently collapses phases (verified 10 → only rano/poludnie).
  2. `synthesizer.py:60` hardcodes `"due_tick":<bieżący tick + 1..20>` in the S2 contract hint
     (hashed as `s2_contract_hint_sha256`) while the validator uses the constant.
  3. D56 `society_from_reports` divides by 20 regardless of the run's clock (no clock on
     `TickReport`); `bench.py:130-140`, `ab_external.py:218`, `latency_probe.py:491` call it.
  4. Session rewind does not pre-refuse a clock mismatch: `api/engine.py:437-448 _profile_snapshot()`
     has no clock field and `api/session.py:173-210 prompt_manifest_sha256()` does not cover
     `TICKS_PER_DAY`; the mismatch surfaces later as a digest error at a boundary tick (`:645-649`).
  5. Ambient cadence is a separate hardcoded `AMBIENT_CADENCE = 5` / `AMBIENT_OFFSET = 2`
     (`tick_engine.py:91-92`); docs describe it as `ticks_per_day // 4`.
  6. Planner RNG `derive_seed(session_seed, day, agent)` (`day_clock.py:221`) → a different day
     length changes day numbers → archetypes/targets; digest-visible `create_task` commands move at
     boundary ticks.
  7. `activation.py:227-228` `task_due` threshold fixed at 3 ticks; `world/demo_v1.json`
     `due_tick=60` and `worldgen.py:95` `rng.randint(5,200)` are fixture-authored, not day-aligned.
  8. `turn.py:211-214` system prompt says "nie wymyślaj dni, tygodni ani godzin" while a `DZIEN`
     line is rendered — pre-existing wording tension, not a D57 regression.
- **Manifest**: `TICKS_PER_DAY` is not a `prompt_manifest.py` field and not in `CONFIG_FIELDS =
  ("max_context_tokens","max_decision_tokens","mode","s2","ticks")` (`tools/prompt_manifest.py:66-72`);
  the field list `:341-360` includes `mock_context_sha256` (message-list hashes) and
  `s2_contract_hint_sha256`. Verified: a default-preserving config reproduces the committed
  `ab-d56-manifests/new.json` byte-for-byte; `20→10` at `--ticks 1` moves nothing (`DZIEN 1 |
  faza=rano` still); `20→4` at `--ticks 6` moves `mock_context_sha256.turn_4/turn_4_repair/turn_5/
  turn_5_repair` → `pair_required`. A 1-tick manifest is blind to day-length changes (weakness to
  disclose, not fix here).
- **Pins** (all fail if the default 20 changes): `tests/unit/test_d44_day_clock.py:30-60,64-97,217`;
  `tests/unit/test_d44_tick.py:322,396-397,342,417,459`; `tests/unit/test_context_builder.py:536-547`
  (`DZIEN` table for ticks 0,4,5,19,20,39,40) + `:99,356-360,566-571,625,649`;
  `tests/integration/test_d44_planner.py:89,166,210,291,308,405-406`;
  `tests/unit/test_d47_narrator_plans.py:198-214` (S2 horizon); `tests/unit/test_d44_storage.py:59,153,190`;
  `tests/unit/test_d56_society_metrics.py:36,252-258,328-347,380-385`; `test_prompt_manifest.py`
  (field set + sensitivity, no literal hash pins); pinned digests in `test_d54_recorded_ingress.py`.

### Dead / unreferenced candidates (noted only)

`day_clock.py:79-90 phase_window` (no src caller), `:104-107 FixtureRefs`, `:117-149
coerce_fixture_refs`, `:42 DAILY_ARCHETYPES`, `:155 DailyPlan`, `:93 daily_task_key` — internal or
test-only today.

### D57 planning facts

1. Derived clock only; two free constants (`TICKS_PER_DAY`, `PHASE_LENGTH`) plus `PHASES`.
2. Zero config plumbing today; nothing validates a day length.
3. `DZIEN` render is unconditional in **both** S1 and S2 prompts (`context_builder.py:151`).
4. `phase_for` is unbounded → `IndexError` >20 / phase collapse <20; `PHASE_LENGTH` must derive.
5. S2 hint literal "1..20" (`synthesizer.py:60`) must format from the clock.
6. Day-boundary planner, planner keys, `due_tick` end, S2 horizon all keyed on the constant.
7. Society throughput reads the module constant, not a run clock.
8. Session profile/`prompt_manifest_sha256` do not carry the clock → rewind cannot pre-refuse.
9. Ambient cadence is a separate hardcoded 5 (docs say `ticks_per_day // 4`).
10. Manifest is neutral to a default-preserving clock (verified) and blind at `--ticks 1`.

---

## Previous survey — 2026-12-22, `main` @ `61e5df9` (D55 + cleanup-D55 merged; D56 focus)

Read-only `src-surveyor` pass focused on **D56** (societal scale mode: off-stage routine + society
metrics + provider scale probe). Files read: all 92 `.py` under `src/socius_engine/**`,
`benchmarks/harness/{metrics,scale,ab_external,external_pilot,latency_probe}.py`,
`cli/commands/**`, `scenarios/generated/scale-42.json`, `world/demo_v1.json`, `tests/**`,
`docs/engineering/{TASKS,BACKLOG,WORKFLOW}.md`. No file modified. (File inventory condensed; facts
carry `file:line`.)

### Key facts

- **No off-stage routine exists.** `ActivationScheduler.activate` emits only `ACTIVE` / `ASLEEP`
  (`orchestrator/activation.py:143-146`); `CognitiveState.ROUTINE` exists (`domain/enums.py:59`) but
  is never assigned live, and the ROUTINE branch of `tick_engine._turn` (`tick_engine.py:990-1000`) is
  unreachable because the turn loop iterates `plan.active` only (`tick_engine.py:406,509`). A deferred
  agent produces no report row and no graph write of its own.
- **What deferred agents already get:** `_character_updates` writes mood/energy/social/purpose for
  **every** agent with `was_active=agent_key in plan.active` (`tick_engine.py:1223-1350`,
  `domain/character.py:61-118`); D46 stimulus wakes them (weight 2.0, `activation.py:88-90,215-227`);
  D44 daily plans run for all agents (`tick_engine.py:417-419`, caps `PLANNER_MAX_OPEN=2`,
  `TICKS_PER_DAY=20`, `day_clock.py:38-45`); exclusions are in-transit isolation (`activation.py:101`)
  and the `next_think_tick` cooldown (`:106`, think clock advances only on lease-guarded turns,
  `writer.py:86-99,208-216`); anti-starvation is `max_silence_ticks=10` + `crc32(agent) % 10`
  (`activation.py:181-184`).
- **Determinism hooks ready:** `derive_seed(session_seed, tick, agent_id)` (blake2b, `simulation/rng.py:29-36`),
  `rand_key`, `make_rng`, `crc32`; no wall clock in state; digest covers `agents[]` and `commands[]`
  (`domain/decision.py:384-440`), so any routine report row enters the digest and must be
  replay-identical. `metrics_from_reports` filters `action_type != "ROUTINE"` (`metrics.py:2129`).
- **Society metrics gaps (exact):** `metrics_from_reports` (`benchmarks/harness/metrics.py:2120-2299`)
  has tick p50/p95/mean/max, `turns`, `degraded`, `degraded_rate`, `conflict_retry`, `actions`,
  `outcome`, `degeneracy`, `evaluation` — **no** turns/tick, **no** per-world-day normalisation
  (day length only in `day_clock.py`), **no** trust/affinity graph shape (0 hits for `trust|affinity`),
  only partial speech distribution (`degeneracy.by_speaker`/`by_pair`, `:849-873`). Social-thread
  keys **already exist** (D50: `thread_count`, `longest_thread_ticks`, `threads_with_both_speakers`,
  `:1644-1689,1857-1859`). `activation_ratio` is a `TickReport` field (`domain/decision.py:347`,
  `tick_engine.py:653`) and a row key in `bench.py:150` / `scale.py:145` (`active_ratio`), **absent**
  from `metrics_from_reports` and `summary.json.metrics`; `ActivationPlan.stats["ratio_ppm"]`
  (`activation.py:150-157`) is computed but unused.
- **Scale harness is mock-only:** `benchmarks/harness/scale.py --real-provider` raises `SystemExit`
  (`:187-188`); runs 200/1000-agent generated fixtures with `MockInference` + `NullAdapter`, 5 %-of-N
  `AGENT_SPEECH` events, prints an ad-hoc row (`wall_s/seed_load_s/active_turns/active_ratio/
  calls_per_tick/p50_tick_ms/p95_tick_ms/degraded/batch_ids_seen`). `--cognitive-budget` is accepted
  and threaded to `_measure()` but never applied (`:78,168,181`); `Settings.cognitive_budget`
  (`config/settings.py:67`) is read by nothing (scheduler default 160 at `activation.py:69`).
  Largest fixture: `scenarios/generated/scale-42.json` = 200 agents / 20 locations / 399 edges /
  10 tasks; `world/demo_v1.json` = 3 agents / 2 locations, no `CONNECTS` routes.
- **Provider-backed harness cannot address >3 agents:** `benchmarks/harness/ab_external.py` hardcodes
  `AGENTS = ("kael","barris","marta")` (`:105`) and `WORLD = world/demo_v1.json` (`:106`), stamps
  `"scenario": "demo-42"` (`:415`), and has no `--scenario` / `--world` / `--agents` / `--batch-size` /
  `--budget-tokens` (argparse `:2276-2360`). `--workers` is matrix-arm concurrency 1..4 (`:693-699`),
  `--pause 1.5` s per tick dominates wall at 80 ticks. Token accounting exists
  (`_UsageMeter:226-302`, `usage` block `:305-327`) with **no** budget stop rule (the pattern lives in
  `latency_probe.py:627-634`). Serial S1: no `batcher=` passed to `TickEngine` (`:574-585`).
- **What breaks at 20 agents in `ab_external` as written:** hardcoded `AGENTS`/`WORLD`; `"scenario":
  "demo-42"`; `ScriptedAdapter.initialize_world({})` falls back to `DEMO_AGENTS`/`DEMO_LOCATIONS`
  (`scripted.py:99-118`); `dialogue` loop over `AGENTS` (`:595-604`); `_default_ambient_beats` returns
  `()` for any non-demo roster (`tick_engine.py:189-190`); `worldgen` emits no `CONNECTS` routes,
  items, facts or ambient beats (`simulation/worldgen.py:31-99`) → `MOVE_TO` would fail
  `E_LOCATION_UNREACHABLE` and item/task conditions cannot resolve.
- **Per-tick DB cost scales O(N):** `activation_signals` = 1 + N queries (`graph/repository.py:241-253`;
  per-agent query has an unbounded `OPTIONAL MATCH` over co-located agents), `_character_updates` = 1
  `world_state` + N `agent_core` reads + N gatekeeper commits (`tick_engine.py:1264-1350`, ~7 Cypher
  statements per commit, `writer.py:186-238`), day boundary adds N `open_tasks` reads + 1 planner
  commit (`:1392`). S2 does not scale with N (one call per trigger tick, `:668-670`).
- **Constants assuming 3 agents / demo roster:** `ab_external.AGENTS`/`WORLD`
  (`benchmarks/harness/ab_external.py:105-106`), `external_pilot.AGENTS`/`WORLD`,
  `latency_probe.AGENTS=("marta",)` (`:90-92`), `scripted.DEFAULT_SCRIPT` (`scripted.py:138-145`),
  `scripted_inference` kael/barris branches (`:119-124`), `tick_engine._default_ambient_beats`
  roster equality (`:189`).
- **New write kinds need a template + wiring:** `WriteActionKind` literal (`domain/writes.py:23-46`,
  `extra="forbid"`) has no routine kind; adding one needs a `graph/cypher/write/T*.cypher` template +
  `writer._apply` branch (`writer.py:249-350`) + `_params` whitelist (`:641-688`).
- **Cost drivers at 20 agents:** per tick = (1+N) `activation_signals` reads + 1 `world_state` + N
  `agent_core` reads + N `character_tick` commits + up to `min(20, cognitive_budget=160)` S1 turns
  (S1 budget 1200, decision `MAX_DECISION_TOKENS=1600`, ×2/×3 on retry, `turn.py:1055,1106,1207`) +
  1 `seal_tick`; day boundary N `open_tasks` reads + planner commit; S2 one call every 10 ticks.

### Dead / unreferenced candidates (noted only)

- `Settings.cognitive_budget` (`config/settings.py:67`) and `scale.py --cognitive-budget`
  (`scale.py:78,168,181`) — dead knob (D56-D5).
- `ActivationPlan.stats` / `plan.reasons` (`activation.py:150-157,194-210`) produced, consumed only by
  tests.
- `tick_engine._turn` ROUTINE branch (`:990-1000`) and `CognitiveState.ROUTINE` (`domain/enums.py:59`)
  — no live producer.
- `benchmarks/harness/postfix_trace.py` — no references anywhere; `simulation/scripted.py:265-270`
  `world_fixture_payload` (TD-014); `cli/commands/common.py:50-57` writes
  `scenarios/generated/scale-{seed}.json` as a side effect of resolving the `scale` scenario.

### Tests that pin behaviour

- Activation: `tests/unit/test_activation.py` (`test_events_make_agents_active`,
  `test_deferred_are_kept_out_of_turn_order`), `tests/unit/test_activation_signals.py:165`
  (`test_existing_signal_weights_and_threshold_unchanged` pins `DEFAULT_THRESHOLD=1.0`,
  `NEED_WEIGHT=1.0`, exact `SIGNAL_WEIGHTS`), `:423` in `tests/unit/test_d49_movement.py`
  (in-transit exclusion), `tests/unit/test_d36_tick.py:94,185,215`.
- Off-stage dynamics: `tests/unit/test_d45_tick.py`, `tests/integration/test_d45_needs_tick.py`,
  `tests/unit/test_d44_tick.py:268,342`, `tests/integration/test_d39_character.py`.
- Metrics: `tests/unit/test_ab_metrics.py:752,812`, `tests/unit/test_d50_evaluation.py:264,819`,
  `tests/unit/test_d55_latency_metrics.py:58,75`.
- Scale/bench: `tests/integration/test_scale_world.py:90` (`activation_ratio < 0.5` at 40 agents),
  `tests/integration/test_d37_gen_world.py`, `tests/unit/test_d37_bench.py:176,200`.
- `ab_external`: `tests/unit/test_ab_external.py:287,1542,1614,848,1481,1310,1399`.
- Digest/replay: `tests/e2e/test_determinism.py`, `tests/integration/test_d55_interactive_profile.py`.

### Cleanup / TD observations (noted only)

TD-049 (`activation.py:237-248` unnamed literals), TD-048 (`_OPEN_TASK_STATUSES` duplicated with
different membership: `tick_engine.py:97` six vs `day_clock.py:51` three), TD-060 (four identical
`_*_gatekeeper()` helpers), TD-051/TD-059 (unreachable `gatekeeper is None` guards), TD-065/TD-066
(`ab_external` wrapper pass-throughs / `_logical_arm_group` duplication), `bench.py:381-382` mutates
the scheduler post-construction for the `activation` ablation.

### D56 planning facts

1. **Off-stage state is "silence", not `ROUTINE`** — classifier emits ACTIVE/ASLEEP only; deferred
   agents produce no report row. A routine needs an engine-initiated pass (like `_character_updates` /
   `_ambient_beat`) plus, if it writes, a `WriteActionKind` + Cypher template + `writer._apply` branch.
2. **Deferred agents already drift deterministically** (`_character_updates` for all agents) — D56
   must not double-write mood/energy/social/purpose.
3. **Stimulus already wakes deferred agents**; exclusions are in-transit and think-clock cooldown;
   silence/anti-starvation is real.
4. **Daily plans are state-independent** (`PLANNER_MAX_OPEN=2`, `TICKS_PER_DAY=20`).
5. **Determinism hooks ready**; digest covers `agents[]` + `commands[]`, so any routine row enters the
   digest and must be replay-identical.
6. **Metrics gaps (exact):** no turns/tick, no per-world-day throughput, no trust-graph shape, only
   partial speech distribution; thread survival exists (D50); `activation_ratio` absent from
   `metrics_from_reports`.
7. **Scale harness is mock-only** with an ad-hoc vocabulary and a dead `--cognitive-budget` knob.
8. **`ab_external` cannot run >3 agents**: hardcoded roster/world/scenario, no `--scenario`/
   `--budget-tokens`/`--batch-size`, usage accounting without a stop rule, serial turns.
9. **20-agent world needs routes/items/facts** — `worldgen` supplies none of them today.
10. **Cost at 20 agents** is O(N) reads + N character commits per tick plus up to 20 S1 turns/tick
    (each ~1.6k decision tokens + 1.2k context), so the probe budget must be declared and guarded.

---

## Previous survey — 2026-12-20, `main` @ `f063a15` (D44–D46 + cleanups merged; D47 focus)

Read-only pass focused on **D47** (narrator-authored plans — D2/D12 — plus D11/D15 and the CI
cost-hygiene rider). Files read: all 78 `.py` under `src/socius_engine/**`, `tests/**`,
`world/demo_v1.json`, `benchmarks/results/external/**`, `.github/workflows/ci.yml`, `Makefile`,
`docs/engineering/{TASKS,BACKLOG,WORKFLOW,ARCHITECTURE}.md`, `docs/engineering/architecture/*.md`.
No file modified.

### Key facts

- **S2 commits two kinds today**: `REFLECTION → reflect` (T9) and `RELATIONSHIP_DELTA →
  change_relation` (T8) (`synthesizer.py:388-421`); `TASK_CREATION` and `GLOBAL_EVENT` are refused
  typed (`synthesizer.py:402-403`) while `S2_CONTRACT_HINT` still advertises all four kinds
  (`synthesizer.py:45`) — the hint lies; `tests/unit/test_rejection_diagnostics.py:256-272` pins it.
- **The `create_task` write path already exists** (D44): `T15_create_task.cypher`,
  `writer.py:336-420` `_create_task_params` (note `created_by` defaults to `"planner"` at `:372-377`),
  the day-boundary planner `tick_engine.py:740-836` (`strict_graph_version=True`, `planner`/
  `planner-worker`), and the caps in `domain/day_clock.py:203-208,247-261`. `create_task` is **not**
  version- or lease-guarded (`writer.py:52,68,78`); unknown assignee surfaces as
  `E_REF_UNKNOWN_AGENT` from the template row check (`writer.py:239-243`).
- **`tasks.cypher:4` does not return `created_by`**, so the cap reader falls back to the `daily:`
  key prefix (`day_clock.py:255-261`); a narrator key scheme would be invisible to it.
- **D15 ordering**: tick order `tick_engine.py:272-386` — turns `:320-323`, `seal_tick` `:340`,
  dispatch `:345`, **`maybe_spawn` S2 at `:386`** (after the barrier, reflects `agents[0]` only,
  `strict_graph_version=False` at `synthesizer.py:258`); first commit in a tick is strict
  (`writer.py:140-148`) so a trailing S2 commit can degrade the next tick's first turn or the
  planner's strict commit. Recorded evidence `ab-armB-s2-final/summary.json:92-116`
  (`E_STALE_SNAPSHOT: 3`, `turns 20`, `degraded 5`; `metrics.errors` omits it). The architecture doc
  `part2-orchestrator.md:52` describes a `tick_gate` guard that does not exist (`rg tick_gate` → 0).
- **D11 wording sites still stale**: `README.md:3,16`; `docs/thesis/ch3.md:19,63`, `ch5.md:31`;
  `docs/engineering/architecture/part2-orchestrator.md:267,593`, `part4-sim-eval.md:160`,
  `part3-inference-ft.md:418,517`; `src/socius_engine/__init__.py:1` — against the contract in
  `BACKLOG.md:174-181` / `ARCHITECTURE.md:167`.
- **Tests pinning the current refusals**: `tests/unit/test_d38_s2.py:127-131,356-357,458-479`;
  `tests/integration/test_d38_relationships.py:285-320`;
  `tests/integration/test_d34_s2_reflection.py:192-249` (S2 commit after an S1 turn).
- **CI**: `.github/workflows/ci.yml:3-6` triggers on `push` main + `pull_request`; no workflow-level
  `concurrency:` (the `concurrency` at `:53` is a job name); `workflow-scripts` 3-OS matrix `:66-70`;
  last green run 2026-12-19T23:27Z; since then every run fails unstarted on Actions billing.
- Dead candidates re-confirmed: `api/__init__.py`; `System2Reflection`/`TaskProposal`
  (`decision.py:414-429,107-113`, deliberate dormant contract — do not delete without a decision);
  `day_clock.phase_window` has no caller.

### Triage (this pass)

- **D47** absorbs these; promoted 2026-12-20 (owner pass after the hold) with decisions N1–N6 in
  `TASKS.md` (payload contract, barrier commit for D15, D11 wording, CI on-demand rider, `--s2`
  provider pair, `GLOBAL_EVENT` stays refused).
- **Cleanup candidates for `TECH_DEBT.md` (cleaner-owned):** `System2Reflection`/`TaskProposal`
  dormant-contract note; `day_clock.phase_window` unused; `part2-orchestrator.md:52` `tick_gate`
  claim (architecture doc describes unimplemented guard); `metrics.errors` aggregation gap (D47-T5
  may fix it).

## Previous survey — 2026-12-20, `main` @ `a1a55e2` (D39 `692998b` + cleanup-D39 `27da65e` merged)

Scope: read-only pass focused on **D37** (product-CLI parity, batching, loadable `gen-world`,
benchmark honesty, test-gap closure, query parity): every `.py` under `src/socius_engine/**` (77
files), `Makefile`, `tools/audit_repo.py`, `benchmarks/harness/**`, `benchmarks/results/**`,
`tests/**`, `migrations/**`, `world/**`. No file modified.

### Top findings (D37 focus)

1. **CLI / `Makefile` parity is broken as recorded.** `Makefile:29` `run-scale` passes `--scenario
   scale --batch-size 16`; `cli/commands/run.py:39-53` has **no** `--batch-size` (typer rejects it) and
   `cli/commands/common.py:30-41` `scenario_path` resolves **only `"demo"`** (`world/demo_v1.json`).
2. **`BatchCoordinator` is never constructed from the product path.** `run.py` imports contain no
   `BatchCoordinator`; `TickEngine` batching exists (`tick_engine.py:177-213`, `tests/integration/
   test_turn_pipeline.py:374-401,429-492`) and `settings.batch_size` exists (`config/settings.py:50`)
   but no `src` caller reads it (only `bench.py:237`, `benchmarks/harness/*`, tests).
3. **`gen-world` output is not loadable.** `cli/commands/gen_world.py:31-33` dumps
   `model_dump(mode="json")` **without `by_alias=True`** → edges written as `from_key` instead of
   `from` (`EdgeSeed` alias `ontology.py:132-135`); the default path is `scenarios/generated/
   village-42.yaml` containing JSON (`gen_world.py:22`, `Makefile:25`); `scenario_path` rejects any
   non-`demo` name. **New observation:** `ScriptedAdapter._initialize` ignores the `world` mapping and
   always loads `DEMO_AGENTS`/`DEMO_LOCATIONS` (`simulation/scripted.py:90-101,32-60`), `run.py:122`
   calls `env.initialize_world({}, seed=seed)` — so even a loadable fixture would not drive a generated
   environment.
4. **Benchmark honesty gaps.** `cli/commands/bench.py:285` `"consistency_ok": True` hard-coded
   (`ConsistencyChecker` never imported); `:243` `agents=["kael","barris","marta"]` hard-coded; `:155`
   world path hard-coded to `world/demo_v1.json`; `:268` only `scenarios[0]` echoed; no
   `MemorySynthesizer` anywhere in `bench.py`; S1 credentials use `InferenceClient` directly
   (`:183-192`) bypassing `build_inference`; `:287` `"model": "external-model"` placeholder; `:200-201`
   budget 1200 hard-coded (not `settings.max_context_tokens`); `:156` spins testcontainers Neo4j
   instead of `settings.neo4j_uri`; `_dirty()` (`:45-51`) excludes all of `benchmarks` — **harness edits
   do not mark a row dirty**.
5. **The D25 generator-string test still fails on `main`.** `tests/unit/test_d25_measurement.py:817`
   `test_tracked_table_is_reproducible_and_labels_indistinguishable`: tracked
   `benchmarks/results/measurement-v2.json:4` records `"generator": "bench/measurement_v2.py"` while
   `benchmarks/harness/measurement_v2.py:156` writes `"benchmarks/harness/measurement_v2.py"`; the
   test import is already corrected (`test_d25_measurement.py:27`). `tools/audit_repo.py:330-389` does
   not check this artefact, so `make audit` stays green while the unit suite is red.
6. **Zero CLI smoke tests.** `grep -rln "CliRunner|typer.testing" tests` → none; nothing imports
   `cli.main`. Named unit gaps: `ImmutableMigrationError` (`graph/migrations.py:28-29,81-83`) untested;
   `domain/invariants.py:119-122` `CHECKS`/`CHECK_BY_INVARIANT` no consumer outside `domain/__init__.py`
   (and stale test-name strings `test_no_dynamic_cypher`/`test_fact_supersession` at `:65,71` naming
   tests that do not exist); `telemetry/tracing.py` no dedicated test.
7. **Query parity violations.** `graph/queries.py:3-7` states all Cypher lives in `graph/cypher/**`;
   inline Cypher remains in `graph/repository.py:84,143,211`, `graph/writer.py:117,131,134,141-143,
   205-206` (`:141-143` is the only f-string-interpolated Cypher — the `=`/`>=` graph-version operator),
   `graph/migrations.py:62,93`, `graph/maintenance.py:20,27`, `graph/seed.py` (~12 sites), and
   `orchestrator/conflict_suite.py:92,109,138,191`. `graph/cypher/**` holds 8 read + 14 checks + 16
   write templates; `T3_assert_fact` absent (`tests/unit/test_queries.py:28`).
8. **Constraining assertions:** `tests/unit/test_queries.py:21-28` (14 checks, `T13`/`T14` present,
   `T3_assert_fact` absent), `tests/unit/test_d35_graph.py:26-34,55-69` (`TEMPLATE_BY_KIND` keys,
   `WriteActionKind` includes `assert_fact`, INV-02/15 wording), `tests/unit/test_d25_measurement.py:754-757,791,806-810`
   (`NOTES`/`COMPARISONS` verbatim), `tests/unit/test_replay_view.py`, `tests/unit/test_batching.py:134-155`
   (batched payload equals serial), `tools/audit_repo.py:352-364` (pins the tracked stamping commit;
   touching `src/**` requires a re-stamp decision).

### Triage (decided in this pass)

- **D37** absorbs findings 1–8; the architect states the bounded decisions Q1–Q6 in `TASKS.md` under
  the owner's standing delegation.
- **Cleanup candidates for `TECH_DEBT.md` (cleaner-owned):** `graph/repository.py:196-207`
  `neighbours_s2` + `read/neighbours_s2.cypher` dead reader; `graph/migrations.py` / `maintenance.py` /
  `seed.py` / `conflict_suite.py` inline Cypher (D37 documents them as exceptions, not fixes);
  `domain/invariants.py` stale test-name strings; `inference/grammar.py` (no GBNF loader caller);
  `domain/models.py` classes unused in `src`; `domain/task_fsm.py:37-40` `assert_transition`;
  `api/__init__.py` stub; `bench/` root dir holding only an untracked `__pycache__` (stale path).

## Previous survey — 2026-12-20, `main` @ `da57f04` (D38 `ff357ee` + cleanup-D38 `7c1308e` merged)

Scope: read-only pass focused on **D39** (character: traits in context + needs/mood/energy
dynamics): `domain/{models,ontology,writes,decision}.py`, `graph/{seed,writer,repository,serializer,queries}.py`,
`graph/cypher/{read,write}/*`, `orchestrator/{context_builder,activation,tick_engine,gatekeeper,synthesizer}.py`,
`world/demo_v1.json`, `simulation/worldgen.py`, plus the constraining tests. No file modified.

### Top findings (D39 focus)

1. **Character fields exist and are seeded, and nothing writes them.** `Agent.mood/energy/gold/traits`
   (`domain/models.py:88-91`), `AgentSeed` mirror (`domain/ontology.py:98-107`), seeded into the graph
   (`graph/seed.py:61-64,175-183`), fixture values in `world/demo_v1.json:4-6` (kael 0.6/0.8/14
   `[lojalny, podejrzliwy]`, barris -0.2/0.55/3 `[porywczy, dumny]`, marta 0.4/0.9/9 `[spostrzegawcza]`).
   **No Cypher write template mutates mood/energy/gold/traits/mood_delta** — the only hit for those
   words under `graph/cypher/` is the read `activation_signals.cypher:13`. `T10_transfer_item` /
   `T11_settle_debt` do not touch `gold`.
2. **`mood_delta` is permanently 0.0.** Read at `activation_signals.cypher:13`
   (`coalesce(a.mood_delta, 0.0)`), mapped at `tick_engine.py:341`, weighted at `activation.py:25,214-216`
   (`SIGNAL_WEIGHTS["mood_delta"] = 1.0`, gate `abs(delta) >= 0.1`, `DEFAULT_THRESHOLD = 1.0`) — and
   nothing writes it, so the activation mood weight is dead in production.
3. **`traits` is rendered nowhere.** `context_builder.py:352-360` `_agent_line` emits
   `AGENT a:<key>|name|role` + `mood=`/`energy=`/`gold=` only (in the always-kept core bucket
   `:124-129`); other-agent lines are `_node_line` (`:425`, `AGENT a:<key>|name|d=<depth>`). `goal_summary`
   (`models.py:92`) is never seeded, rendered or written. `simulation/worldgen.py:61` always writes
   `"traits": []`.
4. **The write path is ready for a new engine-authored template** (post D35/D38): `WriteActionKind`
   (`domain/writes.py:19-35`) → `TEMPLATE_BY_KIND` (`writer.py:32-44`) + guard sets
   (`_VERSION_GUARDED:47-58`, `_LEASE_GUARDED:60-68`, `_GUARD_BY_KIND:70-79`) + `_params` (`:273-331`).
   Engine-authored precedent: S2 commits a synthetic `AgentDecision` through
   `gatekeeper.commit_turn(..., actions=validated_actions_for(...))` with its own namespace + lease owner
   (`synthesizer.py:239-262`; `gatekeeper.py:56-60,255-306`). `graph/cypher/write/*.cypher` is
   auto-loaded by `queries.py:47` — a new `T14_…cypher` needs no registry edit.
5. **Per-tick dynamics cannot live in the turn path.** `writer._commit` L4 think clock (`writer.py:167-176`)
   runs per *turn*; ASLEEP/deferred agents get no turn (`tick_engine.py:253-262`), so a decay model must
   run in the tick loop (`tick_engine.run_tick`, `:87-237`, after ACTIVATE `:120-130` and the turn loop,
   before/after `writer.seal_tick` `:187-189`) and cover every agent. `seal_tick`/`_seal`
   (`writer.py:110-114`) bypasses gatekeeper/lease/audit — do not copy that for character writes.
6. **Determinism surface.** `TickReport.deterministic_digest()` (`domain/decision.py:324-390`) hashes
   everything except an explicit exclude set; `replay.py:54-56` recomputes it; any new `TickReport` field
   is digest-affecting by default. `tests/e2e/test_determinism.py:12-45` runs **without a repository**, so
   a repo-backed per-tick character write is not exercised there until a repo-backed determinism test is
   added (`tests/integration`).
7. **Mood weight arithmetic vs a bounded model.** With gate `|delta| >= 0.1` and weight 1.0, a mood
   delta alone can only reach the wake threshold (1.0) at |delta| = 1.0; realistic per-tick deltas
   (±0.05–0.15) contribute to the score and reason list but do not wake an agent alone — a design fact
   to state in the contract, not a bug (`tests/unit/test_activation_signals.py:63-87` pins the weight).
8. **Constraining tests:** `tests/unit/test_context_builder.py:79-82,87,247` (determinism, `"AGENT
   a:kael|Kael"`, line-prefix allowlist), `:47-64` (S1 budget truncation — the core bucket is always
   kept, so growing `_agent_line` shifts truncation counts), `tests/integration/test_d35_memory.py:300-301`
   (regex `^AGENT a:([^|]+)\|`), `simulation/scripted_inference.py:75-79` (parses the first `AGENT a:`
   line), `tests/unit/test_serializer.py:105`, `tests/unit/test_d36_tick.py:479-480`,
   `tests/unit/test_activation_signals.py`, `tests/e2e/test_d36*`/`test_d38*`.

### Triage (decided in this pass)

- **D39** absorbs findings 1–8; the architect picks the recommended options under the owner's standing
  delegation and states the model precisely in `TASKS.md`.
- **Cleanup candidates for `TECH_DEBT.md` (cleaner-owned), not authorized here:** `models.py:92`
  `goal_summary` (never seeded/rendered/written); `graph/serializer.py:146-150` second AGENT renderer
  without `traits` (off product path); `simulation/scripted.py:38-58,98,130,144` adapter-local
  mood/energy/gold shadow diverging from the graph; `graph/repository.py:211` inline Cypher;
  `simulation/worldgen.py:61` `traits: []` and the `gen-world` `by_alias` bug (D37 scope, noted).

## Previous survey — 2026-12-20, `main` @ `243624d` (D35 `cf39936` + cleanup-D35 `df286de` merged)

Scope: read-only pass focused on **D38** (relationship dynamics + System 2 long-term memory):
`orchestrator/{synthesizer,tick_engine,context_builder,gatekeeper,validators}.py`,
`graph/{writer,queries,repository,seed}.py`, `graph/cypher/write/T8_change_relation.cypher`,
`domain/{decision,writes,predicates,actions}.py`, `orchestrator/conflict_suite.py`, plus the
covering tests. No file modified. Line numbers below are current (D35/D36 moved several of the
`BACKLOG.md` D38 citations).

### Top findings (D38 focus)

1. **S2 kind dispatch is a hard collapse.** `synthesizer.py:334-336` `validated_actions_for` returns
   exactly `ValidatedAction(kind="reflect", params={"summary": …})` for **every** proposal kind
   (`REFLECTION|GLOBAL_EVENT|TASK_CREATION|RELATIONSHIP_DELTA|TRUTH_FACT`, `decision.py:395`).
   `scope`, `agent_id`, `payload` (`decision.py:403`, bounded ≤16 keys) and `confidence` are never read
   after validation — `rg "proposal.payload"` finds nothing in `src/`. Real-model evidence of the
   collapse: `benchmarks/results/external/ab-armB-s2-final/summary.json:49,55` (two `RELATIONSHIP_DELTA`
   proposals recorded as committed with no `KNOWS` write).
2. **No S1 path changes `KNOWS`.** `T8_change_relation.cypher` is the only writer of `KNOWS`, reachable
   only from `conflict_suite.py:182` (`socius conflict-test`). `T2_speak` (D35: Event +
   `PARTICIPATED_IN`, witnesses) writes no `KNOWS`. So trust/affinity change only via the conflict suite
   today.
3. **Seeded relations are retrieved but invisible to S1.** `trust`/`affinity` live on the `KNOWS` edge
   (`seed.py:297-318`; `repository.py:135-143` copies rel props into `GraphEdge.props`), but
   `ContextBuilder._edge_line` (`context_builder.py:458-459`) renders only `KRAW {src}|{type}|{target}`.
   `graph/serializer.py:205-227` renders `trust`/`aff` but is off the product path and keys `"aff"`
   while the graph stores `"affinity"`. `KNOWS` is **bidirectional** in retrieval
   (`predicates.py:52`, not in `DIRECTIONAL_TYPES:70-72`), so an agent's slice also carries incoming
   `KNOWS` edges — rendering props blindly would show the other side's stance.
4. **`T8_change_relation.cypher:1-11`** — `MERGE (a)-[r:KNOWS]->(b) ON CREATE SET r.trust=0.0,
   r.affinity=0.5`, clamps trust `[-1,1]`, affinity `[0,1]`, bumps `r.version`, sets
   `last_interaction_tick`; params `$agent_key,$target_key,$trust_delta,$affinity_delta,$tick`. **No
   self-loop guard** (`target_key == agent_key` violates C03/INV-03), **no reason/summary sink**, no
   Event; in `_LEASE_GUARDED` (`writer.py:59-66`) but not in `_VERSION_GUARDED`/`_GUARD_BY_KIND`
   (deltas commute by design — no lost update).
5. **T8 wiring gaps:** `writer.py:255-270` `_params` optional list lacks `trust_delta`/`affinity_delta`
   (only present if the action supplies them → Neo4j `ParameterMissing`, not `TurnRejected`);
   `domain/decision.py:116-122` `RelationshipDelta` has `trust_delta` + `reason` + `type` but **no
   `affinity_delta`**; `validated_actions_for(proposal)` has **no `ctx`** so a delta target cannot be
   checked against the slice (T8's MERGE would otherwise invent a `KNOWS` pair).
6. **S2 always reflects `agents[0]`** (`tick_engine.py:244`), regardless of activation; the commit
   decision uses `agent_id=agent_key` (`synthesizer.py:233`), ignoring `proposal.agent_id`/`scope`.
   `scope="WORLD"` has no snapshot. `tests/unit/test_tick_engine.py:36` pins the
   `maybe_spawn(tick, *, agent_key)` signature.
7. **`TASK_CREATION` has no template** (`create_task` in `WriteActionKind`, `writes.py:31`, absent from
   `TEMPLATE_BY_KIND` `writer.py:31-43` → typed `TurnRejected(E_UNSUPPORTED_KIND)` at `writer.py:211-215`).
   `GLOBAL_EVENT` has no venue or writer. `System2Reflection` (`decision.py:405-419`) is never
   constructed in `src/`; `System2Proposal.payload` is the modelled carrier for deltas.
8. **Tests that constrain D38:** `tests/unit/test_d34_s2_reflection.py:215` asserts
   `actions[0].kind == "reflect"` (REFLECTION must stay `reflect`);
   `tests/unit/test_rejection_diagnostics.py:263-265` iterates `GLOBAL_EVENT`/`TASK_CREATION`/
   `RELATIONSHIP_DELTA`; `tests/integration/test_d34_s2_reflection.py:89-92,164-167,246` pins the
   reflection Event; `tests/unit/test_context_builder.py:268` asserts the bare
   `KRAW kael|KNOWS|f_pub` line with empty props (prop rendering must be additive-only);
   `tests/unit/test_synthesizer.py:227-257,259-286` pins the D36 ACL and no-backfill;
   `tests/concurrency/test_conflict_suite.py` + `conflict_suite.py:169-196` is the only T8 exerciser.

### Triage (decided in this pass)

- **D38** absorbs findings 1–8; the owner's standing delegation lets the architect pick the
  recommended options, recorded in `TASKS.md` at promotion.
- **Cleanup candidates for `TECH_DEBT.md` (cleaner-owned), not authorized here:**
  `domain/decision.py:107-122,405-419` `TaskProposal`/`RelationshipDelta`/`System2Reflection` never
  instantiated outside tests; `graph/repository.py:196` + `read/neighbours_s2.cypher` dead reader;
  `graph/serializer.py:205-227` off the product path with an `"aff"` vs `"affinity"` key mismatch;
  `domain/writes.py:27-31` declared-without-template kinds; `docs/engineering/architecture/part1-data-layer.md:375`
  describes a T8 event key and `expected_version` conflict that are not implemented;
  `BACKLOG.md` D38 line citations were stale (fixed at promotion).

## Previous survey — 2026-12-19, `main` @ `1c5cb86` (D36 `6832a01` + cleanup-D36 `a02cc5c` merged)

Scope: read-only pass focused on **D35** (subjective memory: belief/perception write surface +
witnesses): `domain/{actions,decision,writes,predicates,invariants}.py`,
`orchestrator/{gatekeeper,synthesizer,context_builder,executor,turn,tick_engine,validators,consistency}.py`,
`graph/{writer,retriever,queries,seed}.py`, all cited `graph/cypher/**`, plus the covering tests.
Files outside that focus carry their `a4780e8` status. No file was modified.

### Top findings (D35 focus)

1. **`memory_proposals` is a live schema surface with no writer.** It is in the S1 JSON schema
   (`turn.py:815`), validated at `domain/decision.py:240,249-258`, string-scanned for Cypher tokens
   (`validators.py:109-112,262`) — and **silently dropped**: `gatekeeper.to_validated_actions`
   (`gatekeeper.py:80-171`) has no branch for it and never raises. The model can believe it wrote
   memory; nothing is written, rejected or counted.
   `MemoryProposal.kind` (`domain/actions.py:94-98`) has `BELIEF|OBSERVATION` (S1) and `TRUTH_FACT`
   (refused for S1 at `decision.py:252-255`, for S2 at `synthesizer.py:82-83`);
   `predicate` (`actions.py:105`) allows `KNOWS_ABOUT|FEELS_ABOUT|OWNS|WITNESSED|AT_LOCATION` — 4 of 5
   have no edge type or template anywhere. `evidence_event_id` is typed `UUID | None`
   (`actions.py:109`) and the D41 provider arms recorded **real rejections** there
   (`ab-armB-d41/summary.json:122` ×2, `ab-armB-d41-base/summary.json:104` ×3 —
   `Input should be a valid UUID … [memory_proposals.0.evidence_event_id]`, the model sent `f_…` keys).
2. **Belief edges are write-once at seed.** `KNOWS_ABOUT` only at `graph/seed.py:414-430`
   (`learned_tick=0`, `stance='believe'`, `origin='world_init'`); `PERCEIVED` is created nowhere in
   `src/`; no write template emits either edge except the unwired `T3_assert_fact.cypher:17`.
   So `C11`/`C13` (`checks/C11_knowledge_temporal.cypher:3-4`, `C13_belief_integrity.cypher:2-3`) and
   `INV-09`/`INV-14` (`invariants.py:71-76,101-106`) are exercised only by seed data today.
3. **After D36 the renderer is ready and fail-closed — with one asymmetry to decide.**
   `_admission_map` (`context_builder.py:190-237`) classifies every node with a reason; edges are
   filtered to authorised endpoints (`:105-108`); provenance emits `learn=`/`via=` (`:334-336`).
   But `PUBLIC` is admitted at `:227-229` **before** the belief branch, so a belief edge to a
   `PUBLIC` fact never renders as `PRZEKONANIA`/`via=KNOWS_ABOUT` — only non-PUBLIC nodes show belief
   provenance. The belief map also picks exactly **one** edge by lowest `(learned_tick, type)`
   (`:204-215`), so an agent cannot hold both "saw" and "heard" provenance for one node.
4. **Witness scoping does not exist.** `T2_speak.cypher:7` writes `visibility='PUBLIC'`, participants =
   speaker + single named target (`:10-13`; `gatekeeper.py:95-105` passes exactly one), no
   `OCCURRED_AT` edge, no `PERCEIVED`/`PARTICIPATED_IN{role:'witness'}` for co-located listeners.
   `recent_events.cypher:2-5` is participant-scoped, but `context_builder.build` also merges Event
   nodes from the slice (`:137-150`) — and the Event gate `visibility IN $allowed_visibility OR
   PARTICIPATED_IN|PERCEIVED` (`ego_vis_d1:25-26`) means **the moment a witness edge or `OCCURRED_AT`
   is added, a PUBLIC speech Event becomes reachable by anyone who can traverse to it** unless that
   clause is tightened in the same change.
5. **`assert_fact` is registered-but-unreachable and broken as-is.** In `WriteActionKind`
   (`writes.py:26`), `TEMPLATE_BY_KIND` (`writer.py:36`) and `_LEASE_GUARDED` (`:62`), but no
   gatekeeper producer, no `_VERSION_GUARDED`/`_GUARD_BY_KIND` entry, and `_params` (`:238-272`) binds
   **none** of `T3_assert_fact.cypher`'s ~17 required parameters → a hand-built action fails with
   `ParameterMissing`. `T3` also violates **C12** (its Event has no `visibility`,
   `T3_assert_fact.cypher:20-23`) and creates no `Contradiction`/`CONFLICTS_WITH` (**INV-15**;
   `invariants.py:107-112` describes code that does not exist). `promote_fact`/`retract_fact`/
   `create_task` are declared with no template (`writer.py:208-212` raises `NotImplementedError`).
6. **S2 post-D36 is narrowed.** `synthesizer.py:191-192` `allowed_visibility=("PUBLIC",)`,
   `group_keys=()`, no evidence backfill (`:216-223`), still collapses to
   `ValidatedAction(kind="reflect")` → `T9_idle` (`:334-336`, `writer.py:35`).
7. **D36-T6 observation plumbing is prompt-only.** Adapter rows → `ObservationEvent`
   (`tick_engine.py:106-131`) → queue freeze → per-agent filter (`turn.py:521-534`) → `ZDARZ` lines.
   Nothing writes graph state; committed `SPEAK` never re-enters the queue (parked as D36-a).
8. **New-write-kind blast radius.** `domain/writes.py:23-38` Literal, `writer.TEMPLATE_BY_KIND:30-42`,
   `_VERSION_GUARDED:45-56`, `_LEASE_GUARDED:59-66`, `_GUARD_BY_KIND:68-75`, `_params` optional tuple
   `:252-264`, `gatekeeper.to_validated_actions`/`validated_actions_for`; an unknown kind raises
   `NotImplementedError` (`writer.py:208-212`) — **not `TurnRejected`** — so a mapping gap aborts a
   turn/run (the hazard class D41-T7 closed for verbs). Residual `NotImplementedError` at
   `gatekeeper.py:169-171` is unreachable today but remains an untyped escape hatch.

### Coverage map for the D35 areas

- Memory proposals: `tests/unit/test_decision.py:75-90,92-102` (truth-fact refusal/evidence);
  **nothing asserts a proposal is written**; `tests/unit/test_d23_settlement.py:265-278` pins the
  exact `AgentDecision.model_fields` set and `:281-285` pins `MoveTo` → `["move"]`.
- Belief/provenance: `tests/unit/test_context_builder.py:340-363,365-383,385-400,227-271`;
  `tests/unit/test_x2_closeout.py:280-328`; `tests/unit/test_serializer.py:77,89-129`;
  `tests/integration/test_retrieval.py:50-52`; `tests/integration/test_d36_location.py:26,67-70,114`;
  `tests/integration/test_d36_s2_acl.py:36-37,65`.
- S2: `tests/unit/test_synthesizer.py:227-257,259-287,183-221,62-72`;
  `tests/unit/test_d34_s2_reflection.py:77-258`.
- T3/`assert_fact`: only `tests/unit/test_d25_measurement.py:599-603` ("no action maps to
  `assert_fact`"); **no test touches `T3_assert_fact.cypher`** (C12/INV-15 regressions would not be
  caught). Witness-scoped speech: **no test** references `PARTICIPATED_IN`; `tests/integration/test_writer.py`
  covers only `idle`/stale-version.
- Registry guards: `tests/unit/test_queries.py:19-23` (subset assertion, 14 checks), `tests/unit/test_writes.py:25-27`.

### Triage (decided in this pass)

- **D35** (subjective memory: belief/perception write surface + witnesses) is the next roadmap gate
  and absorbs findings 1–5, 7–8. Open owner decisions are flagged in `TASKS.md` at promotion: the
  `memory_proposals` output contract (`evidence_event_id` as graph key vs UUID; which predicates map
  to an edge vs explicit refusal), belief provenance on `PUBLIC` nodes, and `assert_fact` (implement
  vs explicitly reject).
- **Cleanup candidates for `TECH_DEBT.md` (cleaner-owned), not authorized here:** `gatekeeper.py:8-9`
  and `:169-171` stale M5 docstrings; `writer.py:209-211` stale M3 docstring;
  `domain/invariants.py:32,110` describing T3/INV-15 behaviour that no code implements;
  `domain/decision.py:403-419,107-113,118-125,193-223` `System2Reflection`/`TaskProposal`/
  `RelationshipDelta`/`AgentContext` never instantiated outside tests; `domain/writes.py:27,28,30`
  declared-without-template kinds; `domain/models.py:202-213` `Contradiction` with no write path.
- `SECRET` visibility is ACL-dead: no Cypher or `_admission_map` branch handles `"SECRET"`
  (`ego_vis_d1:14-17`, `context_builder.py:219-236`) — such a node is visible only through a root
  belief/perception edge. Do not assume `SECRET` means "owner-only"; recorded for D35 scoping.

## Previous survey — 2026-12-19, `main` @ `a4780e8` (D41 `e3b646e` + cleanup-D41 `06bdf2e` included)

Scope: all 76 `.py` files under `src/socius_engine/**` (11 003 LOC), read-only, plus `tests/**`,
`graph/cypher/**`, CLI entrypoints, `benchmarks/harness/**`. `src/` and `tests/` are unchanged since
the D41 merge `e3b646e`. The previous survey (`80d2e85`) is kept below for provenance; where the two
disagree, this one wins. No file was modified.

Status legend: `wired` · `partial` · `dead-candidate` · `stub`.

### Top findings

1. **Knowledge isolation (slide 2.3 "agent knows only what it saw/heard") is a static
   PUBLIC-or-belief filter, with two fail-open paths in the renderer.**
   - ACL is chosen by the orchestrator, never the model: `turn.py:479` `allowed_visibility=("PUBLIC",)`,
     passed at `:509`; `socius run` does not override it (`run.py:99-111`). The filter lives in Cypher
     (`graph/cypher/read/ego_vis_d{1,2,3}.cypher`) via `queries.py:70-95`; `graph/retriever.py:31-53`
     only trims by budget, never re-widens.
   - **Fail-open #1** — `context_builder.py:156-157` `_authorised` returns `list(ctx.nodes)`
     **unfiltered** when `agent_key` is absent from the slice. Only the positive path is tested
     (`test_context_builder.py:110-118`).
   - **Fail-open #2** — `context_builder.py:108,121` builds `KRAW` edge lines from the **raw**
     `ctx.edges`; `_authorised` filters nodes only, so an edge line can name a withheld node.
   - `context_builder.py:150-171` is otherwise sound (PUBLIC, self, `believed` via
     `KNOWS_ABOUT|PERCEIVED`, OWNER/GROUP with `owner_id == agent_key`).
2. **No location scoping exists in retrieval.** No `LOCATION` branch in `ego_vis_d*.cypher`; `turn.py`
   never passes a location key. Location appears only presentationally: `context_builder.py:268-296`
   `_location_line` → `LOKALIZACJA l:<key>|wspolobecni=…` from open `LOCATED_IN` edges. An agent can
   see any PUBLIC Fact/Agent/Item within hop 2–3 of its ego graph regardless of where it stands.
   `E_LOCATION_UNREACHABLE` (`errors.py:63`) is defined but raised nowhere; `validators.py:295-297`
   checks only slice membership.
3. **Provenance is `vis=/src=/t=` only, and `PRAWDA`/`PRZEKONANIA` is a `truth`-flag split, not a
   knowledge split.** `context_builder.py:97-102` picks the section from `fact.truth`;
   `:248-256` `_prov` emits `vis=`, `src=`, `t=<observed_tick>` with no belief provenance
   (`learn=`, `via=`). The richer renderer in `graph/serializer.py:79-121,192-199` exists but is **off
   the product path** (`retriever.render*` has no callers). `KNOWS_ABOUT` is created only by
   `graph/seed.py:414-430`; `PERCEIVED` appears nowhere outside read predicates, so an agent never
   gains knowledge during a run.
4. **S2's snapshot is strictly wider than any agent's.** `synthesizer.py:186-187` retrieves with
   `allowed_visibility=["PUBLIC","LOCATION","GROUP"]` and **no** `group_keys`; `LOCATION` is a
   visibility (`domain/enums.py:47`) S1 never allows. Evidence attribution backfills to **all** Fact/
   Event keys in the snapshot when the model names none (`synthesizer.py:210-212`, up to 16, `:187`).
   Every allowed proposal kind collapses to `ValidatedAction(kind="reflect")` (`synthesizer.py:24,244-246`),
   and `scope`/`agent_id` default to `AGENT`/`None` (`:91-95,99-100`).
5. **Tick correctness (slide 3.1 "only stimulated agents wake") is false as stated.**
   - Control flow: `tick_engine.py:81-104` OBSERVE → `freeze(tick)` (`:100`) → `scheduler.activate(...)`
     (`:102-104`) → `turn_order = sorted(plan.active, key=rand_key(...))` (`:105`); signals from
     `_signals` (`:274-297`) → `repository.activation_signals(tick)` (`repository.py:209-222`,
     `read/activation_signals.cypher:1-15`). Classification in `activation.py:69-137`;
     `stimulated` = `{e.actor_id} ∪ {t for e in events for t in e.target_ids}` (`activation.py:81-83`) —
     the actor counts as stimulated by its own event.
   - **Anti-starvation floor is by design**: `activation.py:208-213` `deadline = max_silence_ticks +
     _stagger(agent)` (10–19 ticks), forced agents bypass the threshold (`:112,117`).
   - **Fail-open on missing/failing signals**: `tick_engine.py:276-281` returns `{}` on
     `repository is None` or a raised read; `activation.py:78-80` then falls into `_default_plan`,
     where `default_state = CognitiveState.ACTIVE` (`:55`) → **every agent wakes every tick**. Codified
     by `tests/e2e/test_determinism.py:45` (`cognitive_active == 3`, no repository) and
     `tests/unit/test_activation.py:33-37`.
6. **`_states` is never updated and `ASLEEP` is never assigned.** `tick_engine.py:67,104` passes
   `self._states` (always `{}`); `plan.state` reports ACTIVE for everyone, so the `ASLEEP` gate
   (`activation.py:93-99`) is unreachable and the `ROUTINE` branch `tick_engine.py:242-252` never
   executes. **`mood_delta` is never written** (`activation_signals.cypher:13` reads `a.mood_delta`,
   no write template sets it) → the mood path is permanently dead.
7. **Adapter stimulus text is dropped.** `tick_engine.py:84-98` ingests
   `ObservationEvent(kind="SYSTEM", source="adapter", actor_id=…)` with no `summary`, no `target_ids`,
   so a woken agent never sees *why* it woke. `NullAdapter.drain_external_events` returns `()`
   (`adapter.py:237-238`); committed `SPEAK` events never re-enter the queue.
8. **What D41 changed (do not re-specify in D36).** `domain/errors.py:59-60` `E_VERB_UNSUPPORTED`;
   `orchestrator/validators.py:70-73` `SUPPORTED_INTERACT_VERBS = {"TAKE","GIVE"}` and `:244-255` the
   repairable semantic guard; `gatekeeper.py:34,113-116` defence-in-depth `TurnRejected`;
   `turn.py:81-94` alias/tone constants, `:117-168` `_action_field_present`/`_infer_action_type`,
   `:214-245` `_rename_action_aliases`, `:248-347` `normalise_action_envelope` (+`:313-320` tone
   coercion), `:582-664` `_coerce_action_shape` (+`:601-612` wrapper unwrap, `:614-623` inference),
   `:766-769,902-912,920-941` telemetry; `domain/decision.py:161-168` four new report fields, all in
   the digest-exclusion set at `:352-356`. The schema literal (`domain/actions.py:52-55`) and the hint
   (`turn.py:714-715`) still advertise `TAKE|GIVE|OPEN|READ|USE|DESTROY` by design.

### Coverage map for the D36 areas

- **Context/renderer**: `tests/unit/test_context_builder.py:66,72,79,84,93,100` (budget, determinism,
  provenance, truncation), `:110,120` (the *only* `_authorised` coverage — no test for the
  `:156-157` fail-open, none for the `:108` edge leak), `:169,176,182,187` (location line).
- **Retrieval/ACL**: `tests/integration/test_retrieval.py:20,30,38,45,59,66` — 5 of 6 call
  `repo.ego_subgraph` directly; only `:66` goes through `GraphRAGRetriever.retrieve`.
- **Activation**: `tests/unit/test_activation_signals.py:30,43,59,90,99,108,117,127,137,148`;
  `tests/unit/test_activation.py:25,33,40` (all three exercise the `signals=None` fail-open);
  `tests/integration/test_scale_world.py:89-90`, `tests/integration/test_turn_pipeline.py:408`;
  `tests/e2e/test_determinism.py:45` (asserts all-ACTIVE without a repository).
- **Tick engine**: `tests/unit/test_tick_engine.py:40` (digest/trace ordering only — 65-line file).
- **No test exists** that a fact is hidden because of the agent's location; `E_LOCATION_UNREACHABLE`
  has no test; no `TickEngine(repository=None)` test asserts *nobody* wakes.

### Triage (decided in this pass)

- **D36** (knowledge isolation + tick correctness) is **promoted** and absorbs findings 1, 2, 3, 4, 5,
  6, 7 — contracted in [`TASKS.md`](TASKS.md). The D41-T7 unsupported-`INTERACT_WITH`-verb guard is
  already landed (finding 8) and is not re-specified.
- **Owner decisions at D36 promotion (2026-12-19):** (A1) `LOCATION` scope in the Cypher visibility
  filter; (B-a) keep the anti-starvation floor and reword slide 3.1 ("stimulated agents wake first; a
  silence ceiling guarantees liveness" — `BACKLOG.md` § D42); (C) the tick-plumbing riders are parked
  as D36-b, and committed-`SPEAK` re-stimulation as D36-a (needs D35).
- **D41 follow-ups parked in `BACKLOG.md`** (not D36, non-overlapping): `turn.py:653` coerced
  `INTERACT_WITH` default `"USE"` is now a guaranteed `E_VERB_UNSUPPORTED`; the contract hint
  `turn.py:714-715` still invites four rejected verbs; duplicated `"utterance"` handling
  (`turn.py:641` vs `:85`).
- **Cleanup candidates — noted for [`TECH_DEBT.md`](TECH_DEBT.md) (cleaner-owned), not authorized
  here:** `context_builder.py:89,91,103,110` write-only `ring1`/`facts`; `:108-110` vs `:221-223`
  hop-2 items rendered twice (`RELACJE` and `DALSZE`); `context_builder.py:359` no-op statement;
  `repository.agent_core:92-109`, `repository.neighbours_s2:196-207` (+ their `.cypher`);
  `retriever.render:55-60` and therefore `graph/serializer.py` off the product path;
  `writer.py:36` `assert_fact`/`T3_assert_fact` producer-less; `E_LOCATION_UNREACHABLE`;
  `tick_engine.py:242-252` unreachable `ROUTINE` branch and `:76` unused `deadline_ms`;
  `synthesizer.py:323-325` `_reflection_action` value-only; `turn.py:953-955` `SemanticValidator`
  called without `expected_graph_version` (making `E_CONTEXT_STALE` unreachable on the product path);
  `api/__init__.py` stub. `ruff check --select F401,F841 src/socius_engine/` is clean.

## Previous survey — 2026-12-19, `main` @ `80d2e85` (D30 `65791a0` + cleanup-D30 `182d207` included)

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

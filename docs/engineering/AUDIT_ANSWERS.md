# AUDIT_ANSWERS

Gate: D97
Round: D97-R2
Status: READY_FOR_AUDIT

Implementer handoff for **D97** (age, gender, life stages — Living world roadmap #2), worktree
`.worktrees/d97-age-gender-stages`, branch `feature/d97-age-gender-stages`, contract root `main`
(`Gate: D97`, `Worktree: .worktrees/d97-age-gender-stages`, `Branch:
feature/d97-age-gender-stages`, `Lifecycle: implementing`, `ImplementerWrite: benchmarks/results,
world/demo_v1.json`), baseline `19e4a8b`; `main` at handoff is `0ed08d7` (D97 promotion + D97-D1
header correction + corrected D97-D10 base pre-run). `git merge main` from the worktree returned
`Already up to date.` before the final gates; `git rev-list --left-right --count main...HEAD` is
`0 5` at the pre-evidence tip `5a34143`.

**Handoff history.** The earlier D97-R1 handoff was blocked because `world/demo_v1.json` was not
in the gate's `ImplementerWrite:` header; the architect corrected the header on `main` at
`0ed08d7` (D97-D1 correction; the contract already required the fixture edit). This round applies
the three-line fixture patch (`f47806b`), runs the post arm and mock re-stamp (`5a34143`), re-runs
all gates on the corrected tree, and hands off for audit. No code or test was weakened to work
around the earlier block.

**Subagents used.** Dispatched with `agentScope="both"`, `confirmProjectAgents=false` (trusted
repo); no built-in `worker` or `tester` was used.
- `impl-graph` — domain enum/model/seed/C16/invariants/consistency, `age_days` negative-birth
  support, pure circadian character rule, `DAY_HEADER_TEMPLATE`.
- `impl-orchestrator` — `ContextBuilder` clock-aware header / `AGENT` line, `tick_world` night
  flag, clock plumbing in `api/engine.py` and `cli/commands/run.py`; lead added the two clock
  attributes to `orchestrator/tick_base.py` for mypy strict.
- `impl-simulation` — worldgen third stream + regenerated `scenarios/scale-20.json`; the fixture
  patch was applied by the lead after the D97-D1 header correction.
- The lead implementer wrote the D97 tests, updated affected pins/fixtures, copied the base-arm
  artefacts, ran the post arm + manifest pair + mock re-stamp, re-ran gates, and wrote this
  evidence.

**Files changed** (`git diff --name-status main...HEAD` at `5a34143`; scope proof: only declared
paths, all under `src/socius_engine/**`, `tests/**`, `scenarios/scale-20.json`,
`world/demo_v1.json`, `benchmarks/results/**`, plus this `AUDIT_ANSWERS.md`):
- `src/socius_engine/domain/{enums,__init__,ontology,models,day_clock,character,prompts_pl,invariants}.py`
- `src/socius_engine/graph/seed.py`, new `src/socius_engine/graph/cypher/checks/C16_agent_lifecycle.cypher`
- `src/socius_engine/orchestrator/{context_builder,tick_world,tick_base,consistency}.py`
- `src/socius_engine/api/engine.py`, `src/socius_engine/cli/commands/run.py`,
  `src/socius_engine/simulation/worldgen.py`
- `scenarios/scale-20.json` (regenerated), `world/demo_v1.json` (3 agents gain `gender`/`birth_tick`)
- `tests/unit/test_d97_age_gender_lifecycle.py` (new, 16 unit tests),
  `tests/integration/test_d97_age_gender.py` (new, 2 integration tests)
- updated test pins/fixtures: `tests/unit/test_{models,context_builder,d37_graph_units,d39_tick,d45_tick,d57_clock_granularity,d59_participant,d74_question_followthrough,d79_s2_contract,d96_calendar,queries}.py`,
  `tests/integration/test_{consistency_check,d39_character,d45_needs_tick}.py`,
  `tests/fixtures/d64/golden_trace_demo.json`
- `benchmarks/results/{summary.csv,summary.json,ablations/summary.csv,ablations/summary.json}`
  (mock re-stamp), `benchmarks/results/external/ab-armB-d97-base/{base-manifest.json,summary.json,trace.jsonl}`,
  `benchmarks/results/external/ab-d97-manifests/{base.json,new.json,eligibility.json}`,
  `benchmarks/results/external/d97-pair/base/{summary.json,trace.jsonl}`,
  `benchmarks/results/external/d97-pair/post/{summary.json,trace.jsonl}`
- `docs/engineering/AUDIT_ANSWERS.md` (this handoff)

No `examples/**`, `migrations/**`, `automation/**`, `.pi/**`, `tools/**`, `Makefile`, `README.md`,
`TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, thesis/DOCX or dependency change.
`bash automation/workflow/check-role-scope.sh implementer main` →
`check-role-scope: OK (implementer, base=main)` rc=0.

**Feature firing in the recorded sample.** Post arm `B_D97` (80 ticks, seed 42, `deepseek-flash`,
`dirty=false`): seeded lifecycle props applied to **3/3 agents** (2 male / 1 female; 2 adult /
1 elder / 0 children at tick 0 and unchanged at tick 80); the mandatory day header and the
`AGENT` line render on **95/95 turns** (all 3 agents carry the props, so every `AGENT` line has
`plec`/`wiek`/`etap`; deterministic rendering is proved by the unit tests); the night circadian
energy rule applies on **28/80 night ticks** in both arms (`is_night` true at hours 0–4 and 21–22;
post has 29/95 turns on night ticks). Deterministic mechanism counts: 21/21 new tests fail on the
pre-gate baseline and 21/21 pass on this tree.

---

## A1 — model / storage evidence (D97-D2)

**Claim.** `Gender` is a closed `female`/`male` enum; both `AgentSeed` and `Agent` require
`gender` and `birth_tick`; `_agent_row` and the `Agent` MERGE template persist both node props.

- `Gender` closed enum: `src/socius_engine/domain/enums.py:79-81` (exported from
  `src/socius_engine/domain/__init__.py:78,274`).
- `AgentSeed.gender` / `AgentSeed.birth_tick`: `src/socius_engine/domain/ontology.py:129-130`
  (`extra="forbid"` at `:120`), bool/non-int `birth_tick` rejected at `:137-142`.
- `Agent.gender` / `Agent.birth_tick`: `src/socius_engine/domain/models.py:95-96`, bool/non-int
  rejected at `:101-106`.
- `_agent_row` writes `"gender": a.gender.value`, `"birth_tick": a.birth_tick`:
  `src/socius_engine/graph/seed.py:65-66`; `Agent` MERGE SET adds `n.gender = row.gender,
  n.birth_tick = row.birth_tick`: `src/socius_engine/graph/seed.py:191`.

**Tests / command / output.**

```
env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
  tests/unit/test_d97_age_gender_lifecycle.py tests/integration/test_d97_age_gender.py \
  -q -o addopts="" -p no:cacheprovider
21 passed
```

(the integration tests ran too — see command under A5 for the full integration suite result;
the unit-only module selection is included in the `2338 passed, 1 skipped` `make test-fast` run
below).

- `test_gender_enum_is_closed_female_male` (`tests/unit/test_d97_age_gender_lifecycle.py:76`) —
  closed set, `Gender("other")` raises.
- `test_agent_seed_requires_and_validates_gender_and_birth_tick` (`:86`) — accepts
  `female`/`male` and negative/zero ints; rejects unknown gender, bools (`True`/`False`), `"0"`,
  `1.5`, `None`, and missing fields.
- `test_agent_model_validates_gender_and_birth_tick` (`:101`) — same on `Agent`.
- `test_seed_row_and_agent_merge_template_carry_lifecycle_props` (`:111`) — `_agent_row` and the
  `_NODE_TEMPLATES["Agent"]` text carry `gender`/`birth_tick`.
- `test_seeded_agents_persist_gender_and_birth_tick` (`tests/integration/test_d97_age_gender.py:19`)
  — real Neo4j: `kael male -16800`, `barris male -12400`, `marta female -23200`.

---

## A2 — worldgen third stream + fixtures (D97-D3, D97-D7)

**Claim.** The two lifecycle fields draw from a third, distinct RNG stream; every pre-D97 field
is byte-identical for the pinned seed; `scenarios/scale-20.json` is regenerated; `world/demo_v1.json`
carries a deterministic adult/elder mix at tick 0.

- Third salt `_LIFECYCLE_STREAM_SALT = 0xD97`: `src/socius_engine/simulation/worldgen.py:27-29`;
  stream created `lifecycle_rng = random.Random(seed ^ _LIFECYCLE_STREAM_SALT)` at `:315`;
  life-stage draws (`gender`, `years`, `day_in_year`, `tick_in_day`, negative `birth_tick`) at
  `:341-348`; fields added to the agent row at `:359-360`. The main `rng` and D56 `extra_rng`
  draw sequences are untouched.
- Adult/elder-only population: every 5th agent (`i % 5 == 4`) is 55–80 y (elder), the rest 18–54 y
  (adult); no children (`worldgen.py:344`).
- `scenarios/scale-20.json` regenerated; diff adds only `gender`/`birth_tick` after `traits` for
  the 20 agents.
- `world/demo_v1.json:4-6` carries the resolved tick-0 table:

| agent | gender | birth_tick | age at tick 0 | age at tick 80 | stage |
|---|---|---|---|---|---|
| kael | male | -16800 | 840 d = 42 y | 844 d = 42 y | adult |
| barris | male | -12400 | 620 d = 31 y | 624 d = 31 y | adult |
| marta | female | -23200 | 1160 d = 58 y | 1164 d = 58 y | elder |

Counts: **2 adults, 1 elder, 0 children; 2 male, 1 female** at both tick 0 and tick 80
(80 ticks = 4 world days = 0.2 year, so no stage boundary is crossed).

**Tests / command / output.**

- `test_worldgen_third_stream_preserves_pre_d97_fields_and_adds_lifecycle`
  (`tests/unit/test_d97_age_gender_lifecycle.py:124`) — generates `generate_fixture(20, seed=42,
  cognitive_ratio=0.25, locations=4)` twice (equal), checks all agents have valid
  `gender`/`birth_tick <= 0`, strips only the two new fields and hashes the canonical JSON to the
  pinned pre-D97 hash `b0a555289c0e53d127cd9d62f0861f35862effd87678347142f291c71c78b291`, and
  asserts the population has `adult` and `elder` but no `child`.
- `test_scale_20_and_demo_fixture_lifecycle_table_at_tick_zero`
  (`tests/unit/test_d97_age_gender_lifecycle.py:148`) — `scenarios/scale-20.json` equals the
  generator bytes, scale-20 has ≥2 adults and ≥1 elder with 0 children, and the demo table equals
  the exact table above.
- Existing `tests/unit/test_d56_worldgen.py::test_scale_20_file_matches_generator_exactly`
  (`:101-112`) stays green without edits (it compares generator output to the regenerated file);
  the pinned RNG values `:182-205` stay identical and green.

---

## A3 — prompt rendering (D97-D4, D97-D5)

**Claim.** The day header gains derived `godzina` and `noc`; the `AGENT` line gains
`plec`/`wiek`/`etap` appended only when the props are present; age/stage are derived at render
time, never stored; a missing/future `birth_tick` clamps to age 0; an agent without props keeps
the pre-D97 line byte-identically.

- `DAY_HEADER_TEMPLATE = "DZIEN %(day)s | faza=%(phase)s | godzina=%(hour)s | noc=%(night)s"`:
  `src/socius_engine/domain/prompts_pl.py:199`.
- Header rendered from derived helpers `hour_of_day` / `is_night`:
  `src/socius_engine/orchestrator/context_builder.py:261-276`; `noc` is `tak`/`nie` from the
  configured night window (`:267-274`).
- `ContextBuilder` validates and carries `days_per_year`, `night_start_hour`, `night_end_hour`
  (`context_builder.py:175-188`, properties `:197-209`); `create_engine` passes the resolved
  calendar/night window (`src/socius_engine/api/engine.py:1612-1618,1629-1635`) and `socius run`
  does the same (`src/socius_engine/cli/commands/run.py:197-203,213-219`).
- `_agent_line` appends `plec=` then derives `wiek=<years>l` and `etap=` from
  `age_days`/`life_stage_for` only when `gender`/`birth_tick` are present:
  `context_builder.py:859-878`; `ValueError` (future/malformed `birth_tick`) clamps to 0 days
  (`:870-875`). Depth lines and the snapshot renderer are unchanged.
- `age_days` accepts a negative `birth_tick` (D97-D3) and still rejects bool/non-int and
  `birth_tick > tick`: `src/socius_engine/domain/day_clock.py:263-276`.

**Tests / command / output.**

- `test_day_header_renders_derived_hour_and_night_cue` (`:181`) — exact lines:
  `DZIEN 1 | faza=rano | godzina=0 | noc=tak` (tick 0), `... godzina=4 | noc=tak`,
  `DZIEN 1 | faza=poludnie | godzina=6 | noc=nie`, `DZIEN 1 | faza=noc | godzina=22 | noc=tak`,
  `DZIEN 2 | faza=rano | godzina=0 | noc=tak`; custom 4-tick / 4-day / night window 0→12 gives
  `DZIEN 1 | faza=wieczor | godzina=12 | noc=nie`.
- `test_agent_line_renders_plec_wiek_etap_after_existing_fragments` (`:211`) — exact line
  `AGENT a:kael (Kael)|szynkarz|mood=0.60|energy=0.80|gold=14|traits=lojalny|social=0.50|purpose=0.50|plec=male|wiek=44l|etap=adult`.
- `test_agent_line_without_lifecycle_props_is_pre_d97_identical` (`:232`) — absent props give
  `AGENT a:kael (Kael)|szynkarz|mood=0.60|energy=0.80|gold=14` and no `plec=`/`wiek=`/`etap=`;
  a sibling with the props appends the suffix.
- `test_age_and_stage_boundaries_render_right_etap` (`:256`) — `15y 364d → child`, `16y → adult`,
  `54y 399d → adult`, `55y → elder` (`days_per_year=400`).
- `test_advancing_the_tick_moves_age_and_stage` (`:267`) — `birth_tick=0` at ticks
  `6399/6400/21999/22000` renders `15l child` → `16l adult` → `54l adult` → `55l elder`.
- `test_future_birth_tick_clamps_age_to_zero_without_crashing` (`:283`) — `birth_tick=50` at
  tick 0 renders `plec=male|wiek=0l|etap=child`.
- Updating the declared prompt change re-pinned existing exact-line/hash assertions (disclosed):
  `tests/unit/test_context_builder.py:96,364,546-552,575,660-678`;
  `tests/unit/test_d57_clock_granularity.py:507-521`;
  `tests/unit/test_d74_question_followthrough.py:392-416` (prompt hash
  `2136b08e495d19a905b9ca22aff1a257e75b70d45b50b29020f047da87028f6d`);
  `tests/unit/test_d96_calendar.py:338-343` (`age_days(-1, 10) == 0`, negative birth allowed);
  `tests/unit/test_models.py:21,31`; `tests/unit/test_d59_participant.py:149-160`;
  `tests/unit/test_d79_s2_contract.py:309-314` (D97 fixture hash added to allowed moved set).

---

## A4 — circadian character rule (D97-D6)

**Claim.** Night is felt only through energy: active decay −0.03 (vs −0.02 by day), resting
recovery +0.06 (vs +0.04 by day); mood, social and purpose are unchanged; `is_night=False` is the
default and reproduces pre-D97 numbers; the engine call site derives the flag from the tick and
configured night window. No social outcome was added.

- Constants `_NIGHT_ACTIVE_ENERGY_DECAY = 0.03`, `_NIGHT_RESTING_ENERGY_GAIN = 0.06`:
  `src/socius_engine/domain/character.py:16-19`; `character_tick` keyword
  `is_night: bool = False` `:42-50`, energy branches `:62-67`; `character_needs_tick` forwards it
  `:80-112`; mood drift/bonuses unchanged `:69-77`.
- Call site derives `night = is_night(tick_id, ticks_per_day=..., night_start_hour=...,
  night_end_hour=...)` once per tick and passes `is_night=night`:
  `src/socius_engine/orchestrator/tick_world.py:177-183,218`. Engine clock attributes validated in
  `src/socius_engine/orchestrator/tick_engine.py:144-156`; static typing attributes added at
  `src/socius_engine/orchestrator/tick_base.py:44-47`.

**Tests / command / output.**

- `test_character_circadian_night_day_energy_and_unchanged_mood` (`:294`) — day active
  `0.5 → 0.48`, night active `0.5 → 0.47`; day resting `0.5 → 0.54`, night resting `0.5 → 0.56`;
  mood and `mood_delta` identical day/night; default `is_night=False` equals the day tuple.
- `test_character_needs_night_changes_only_energy_not_social_or_purpose` (`:347`) — day energy
  `0.78` vs night `0.77`; `(mood, mood_delta, social, purpose)` identical.
- `test_engine_call_site_passes_derived_night_flag` (`:439`) — real `TickEngine.run_tick` at tick 0
  (night) commits energy `0.47`, tick 5 (day) `0.48`.
- Re-pinned existing night-tick pins (disclosed; no rule weakening):
  `tests/unit/test_d39_tick.py:299-335` (`0.77/0.52/0.96`, `is_night=True`);
  `tests/unit/test_d45_tick.py:265-294` (`is_night=True` expectations);
  `tests/integration/test_d39_character.py:186-190,331-339,371-376,419-424` (night energies
  `0.77/0.61/0.96` and the seeded `AGENT` line with `plec=male|wiek=42l|etap=adult`);
  `tests/integration/test_d45_needs_tick.py:145-148` (same suffix).

No social outcome, mood change, new setting or stored energy flag was added.

---

## A5 — consistency / invariants (D97-D8)

**Claim.** New Cypher check `C16_agent_lifecycle` enforces `birth_tick <= world tick` and the
closed gender domain (also non-null on every `:Entity:Agent`); it is registered in `CHECKS` and
`RULES`; integration proves a clean graph is green and violating rows are reported.

- `src/socius_engine/graph/cypher/checks/C16_agent_lifecycle.cypher:1-9` — matches
  `(w:_WorldState {key:'world'})` and every `(a:Entity:Agent)` with `birth_tick IS NULL OR
  birth_tick > w.tick OR gender IS NULL OR NOT gender IN ['female','male']`.
- `INV-17` with `check="C16"`: `src/socius_engine/domain/invariants.py:136-142`; `CHECKS` C1..C16:
  `:148`; `RULES["C16"]`: `src/socius_engine/orchestrator/consistency.py:36`; check query loaded
  into `CHECK_QUERIES` via the standard loader (`tests/unit/test_d97_age_gender_lifecycle.py:470`).
- Count pins updated for the new check: `tests/unit/test_d37_graph_units.py:238-281`,
  `tests/unit/test_queries.py:23-27`, `tests/integration/test_consistency_check.py:24-27`
  (15 → 16 checks/RULES), disclosed.

**Tests / command / output.**

- `test_c16_agent_lifecycle_check_is_registered_and_static` (`:470`) — presence in
  `CHECK_QUERIES`, static text contains both predicates, `INV-17 → C16`, `C16` in `CHECKS` and
  `RULES`, no `.format`/f-string.
- `test_c16_clean_graph_green_and_reports_lifecycle_violations`
  (`tests/integration/test_d97_age_gender.py:28`) — clean seeded graph returns `[]`; after
  `kael.birth_tick = 1` and `marta.gender = 'other'`, the check reports exactly those two agents.

Full integration suite (real Neo4j on `:7688`, own DB reset/cleaned per fixture):

```
env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY -u DEEPSEEK_API_KEY -u OPENAI_API_KEY \
  SOCIUS_TEST_NEO4J_URI=bolt://localhost:7688 .venv/bin/python -m pytest tests/integration \
  -q -o addopts="" -p no:cacheprovider
232 passed in 48.11s
```

---

## A6 — manifest, recorded pair and mock re-stamp (D97-D5, D97-D10)

**Manifest pair.** Base manifest at baseline `19e4a8b` vs new manifest with the fixture patch:
`benchmarks/results/external/ab-d97-manifests/{base,new,eligibility}.json`.

- `verdict: "pair_required"`, `pair_required: true`, `reasons: ["manifest_hash_changed"]`
  (`eligibility.json:21-25`); `digest_changed: false`, `dispatch_changed: false` (`:13-14`).
- `changed_hashes` (`eligibility.json:4-12`): `fixture_sha256` plus all six
  `mock_context_sha256.*` (`turn_0`, `turn_0_repair`, `repeat_turn_0`, `repeat_turn_1`,
  `repeat_turn_1_repair`, `s2_turn_0`).
- Unchanged: `system_prompt_sha256`, `action_schema_sha256`, `behaviour_sha256`,
  `s2_system_prompt_sha256`, `s2_proposal_schema_sha256`, `s2_contract_hint_sha256`,
  `repair_texts_sha256`, `structured_hint_sha256` (`base.json:2-3,25,30` vs `new.json:2-3,25,30`).
- `fixture_sha256` `28268c89…` → `44ee070555df157fbd248a6d1460eef23a4d237525c7eba51e03b219f39e50d9`
  (`base.json:4` vs `new.json:4`); manifest sha256 `2b5d78bd…` → `763280c8…`
  (`eligibility.json:16-18`).

**Recorded pair (80 ticks, seed 42, `deepseek-flash`, resolved `DeepSeek-V4.1-Flash`,
`dirty=false`, `reset_verified=true`, `incomplete=false`).** Base arm `B_D97_base` is the
architect's surviving D97-D10 run 2 (run 1 was lost with its checkout, disclosed in TASKS D97-D10;
the surviving `/tmp/d97-base-arm/ab-armB-d97-base/` artefacts were copied into the worktree;
`ab-armB-d97-base/summary.json` and `d97-pair/base/summary.json` are byte-identical, sha256
`dfa512f8ac3625c041f3c825d4b4be410c80ab4f333b9b68972d48641f8b6752`). Post arm `B_D97` ran at
`f47806b` (implementation + demo fixture patch; the only later commit is documentation) with the
same params on the isolated `:7688` container.

| metric | base (`19e4a8b`) | post (`f47806b`) |
|---|---|---|
| commit / dirty | `19e4a8b…` / `false` (`d97-pair/base/summary.json:3-4`) | `f47806b…` / `false` (`d97-pair/post/summary.json:3-4`) |
| ticks completed | 80 (`base summary:8`) | 80 (`post summary:8`) |
| turns / degraded | 88 / 0 (`base:2677`) | 95 / 1 = **1.05 %** (`post:2561`) |
| degraded reasons | `{}` (recorded zero, `base:2678`) | `E_REF_UNKNOWN_AGENT` 1 (`post:2562-2564`) |
| `answered_lexical@5` | 12/13 = 92.31 % (`base:475-481`) | 15/17 = 88.24 % (`post:486-492`) |
| `answered_any@5` | 13/13 = 100 % (`base:455-461`) | 16/17 = 94.12 % (`post:466-472`) |
| `id_leakage` speech | **0/51** (`base:807`, recorded zero) | **0/49** (`post:802`, recorded zero) |
| `id_leakage` S2 summaries | **0/10** (`base:817-821`, recorded zero) | **0/10** (`post:812-816`, recorded zero) |
| tokens prompt / completion / total | 603,281 / 96,923 / **700,204** (`base:2516`) | 647,074 / 88,464 / **735,538** (`post:2400`) |
| calls / attempts | 107 / 107 (`base summary` usage) | 114 / 115 (`post summary` usage) |
| `conflict_retry` | 2 (`base:2679`) | 3 (`post:2565`) |
| wall_s | 308.86 | 319.84 |
| stage distribution (roster at tick 0/80) | 2 adult, 1 elder, 0 child; 2 male, 1 female | same fixture roster: 2 adult, 1 elder, 0 child; 2 male, 1 female |
| night ticks (`is_night=true`) | 28/80 | 28/80 |

Base and post summaries: `benchmarks/results/external/d97-pair/{base,post}/summary.json`; traces
`.../trace.jsonl` (80 rows each, force-added; `git diff --name-status` shows them tracked). Base
arm copy: `benchmarks/results/external/ab-armB-d97-base/`. Post sample single-seed/single-provider
pair is observability, not a distribution (recorded honestly; the deterministic mechanism tests
are the proof). Zeros (degraded base, `id_leakage`, S2 id leakage, children) are recorded as
negative/zero results, not caveats.

**Mock re-stamp.** `benchmarks/results/summary.csv` and `benchmarks/results/ablations/summary.csv`
are both stamped `f47806b5d3134c741ff6a99b1b92fc5d0fbb6ada,False` (all rows); `make audit` reports
`0 fail, 0 warn` and only docs/artefacts changed since the stamp (see A7). The stamp commit
`f47806b` is an ancestor of the final evidence commit; no benchmark code or result was edited by
hand.

---

## A7 — green gates, baseline fails

All commands run from `.worktrees/d97-age-gender-stages` on the tree at `5a34143` with provider
keys unset (`LLM_API_KEY`/`LLM_SYSTEM2_API_KEY` are exported by the launcher; unset for tests).

```
env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY -u DEEPSEEK_API_KEY -u OPENAI_API_KEY make test-fast
# rc=0; equivalent pytest -o addopts="" -q:
2338 passed, 1 skipped in 25.94s
```

```
make lint
All checks passed!
350 files already formatted

make typecheck
Success: no issues found in 116 source files
Success: no issues found in 2 source files

make test-prompts
PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)

make audit
audit: 0 fail, 0 warn, 12 info
INFO bench  stamped f47806b5d3134c741ff6a99b1b92fc5d0fbb6ada; only docs/artefacts changed since benchmarks/results/summary.csv
INFO bench  stamped f47806b5d3134c741ff6a99b1b92fc5d0fbb6ada; only docs/artefacts changed since benchmarks/results/ablations/summary.csv
```

Integration and concurrency (real Neo4j on `:7688`; separate DB state per fixture):

```
env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY -u DEEPSEEK_API_KEY -u OPENAI_API_KEY \
  SOCIUS_TEST_NEO4J_URI=bolt://localhost:7688 .venv/bin/python -m pytest tests/integration \
  -q -o addopts="" -p no:cacheprovider
232 passed in 48.11s

env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY -u DEEPSEEK_API_KEY -u OPENAI_API_KEY \
  SOCIUS_TEST_NEO4J_URI=bolt://localhost:7688 .venv/bin/python -m pytest tests/concurrency \
  -q -o addopts="" -p no:cacheprovider
6 passed in 4.97s
```

**Baseline-fails evidence (every new test).** Extracted `git archive main` (pre-gate baseline
`0ed08d7`/`19e4a8b` code) to `/tmp/d97-base-check`, copied only the two new D97 test modules, ran
them with `PYTHONPATH=/tmp/d97-base-check/src` against the same `:7688` Neo4j:

```
env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY SOCIUS_TEST_NEO4J_URI=bolt://localhost:7688 \
  PYTHONPATH=/tmp/d97-base-check/src .venv/bin/python -m pytest \
  tests/unit/test_d97_age_gender_lifecycle.py tests/integration/test_d97_age_gender.py \
  -q -o addopts="" -p no:cacheprovider
21 failed in 0.59s
```

All 16 unit tests + 2 integration tests = 18 functions, 21 collected cases including the
`test_age_and_stage_boundaries_render_right_etap` 4-case parametrisation; all 21 fail on baseline
(e.g. `KeyError: 'gender'` for the seeded node props and `unknown check query:
'C16_agent_lifecycle'`). All pass on the D97 tree (included in the 2338-passed run above and the
`tests/integration` 232-passed run).

Note on digest: `deterministic_digest()` itself is untouched and no D97 field was added to
`TickReport`/`WorldStateSnapshot` (D97-D4); `tests/e2e/test_determinism.py` passes. The declared
D97-D5 prompt change moved the one D64 golden-trace digest that has an active turn (tick 10,
`59e8aa8f…` → `92adefbd…`, `tests/fixtures/d64/golden_trace_demo.json:23,36`); `test_d64_golden_trace.py`
is green on the current tree (2 passed, serial == batched, tick 10 only), disclosed rather than
hidden.

---

## A8 — scope proof and disclosures

- `bash automation/workflow/check-role-scope.sh implementer main` →
  `check-role-scope: OK (implementer, base=main)` rc=0.
- No `examples/**`, migration, `automation/**`, `.pi/**`, `tools/**`, `Makefile`, README/TASKS/
  BACKLOG/AUDIT_REPORT/TECH_DEBT, thesis/DOCX, or new dependency/setting; `ImplementerWrite:
  benchmarks/results, world/demo_v1.json` respected.
- Disclosed files beyond D97-D1's illustrative enumeration (still inside `src/`/`tests/`/declared
  artefacts): `src/socius_engine/api/engine.py` and `src/socius_engine/cli/commands/run.py` pass
  the resolved `days_per_year`/night window into `ContextBuilder` so the D97-D5 header and
  `wiek`/`etap` follow the configured calendar instead of defaults; `src/socius_engine/
  orchestrator/tick_base.py` adds three static-typing attributes used by `tick_world.py`;
  `src/socius_engine/domain/__init__.py` re-exports `Gender`; `tests/unit/test_d79_s2_contract.py`
  adds `fixture_sha256` to the allowed moved-hash set (the fixture genuinely moved the manifest).
- D97-D1 conditional `docs/engineering/API.md` was **not** edited (no `socius_engine.api` exported
  symbol changed; only `domain` re-export + model fields). Note for the architect/cleanup: the
  D96 section of `docs/engineering/API.md` still says "No prompt text changed (the rendered
  `DZIEN` line stays day + phase only)", which D97-D5 supersedes; left untouched to stay inside
  the D97-D1 write boundary.
- `git diff --check` is clean except the pre-existing CRLF line endings in the regenerated
  benchmark CSV artefacts (`benchmarks/results/{,ablations/}summary.csv`, already CRLF on `main`);
  excluding `benchmarks/results` it is empty.

## Open questions

None blocking. The only note is the `docs/engineering/API.md` D96 prompt sentence above, which
the D97-D1 boundary did not authorize editing; recommend the architect fold that doc update into
housekeeping or cleanup-D97.

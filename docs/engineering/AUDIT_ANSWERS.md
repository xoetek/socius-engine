# AUDIT_ANSWERS

Gate: D97
Round: D97-R1
Status: BLOCKED

Implementer handoff for **D97** (age, gender, life stages — Living world roadmap #2), worktree
`.worktrees/d97-age-gender-stages`, branch `feature/d97-age-gender-stages`, contract root `main`
(`Gate: D97`, `Worktree: .worktrees/d97-age-gender-stages`,
`Branch: feature/d97-age-gender-stages`, `Lifecycle: implementing`,
`ImplementerWrite: benchmarks/results`), baseline `main` at `9689dbc` (D97 promotion +
corrected D97-D10 base pre-run; `git merge main` from the worktree returned
`Already up to date.`).

**Subagents used.** Dispatched with `agentScope="both"`, `confirmProjectAgents=false` (trusted
repo); no built-in `worker` or `tester` was used.
- `impl-graph` — domain enums/models/seed/C16/invariants/consistency, `age_days` negative-birth
  support, pure circadian character rule, `DAY_HEADER_TEMPLATE`.
- `impl-orchestrator` — `ContextBuilder` clock-aware header/AGENT line, `tick_world` night flag,
  clock plumbing in `api/engine.py` and `cli/commands/run.py`; lead added the two clock attributes
  to `orchestrator/tick_base.py` for mypy strict.
- `impl-simulation` — worldgen third stream + regenerated `scenarios/scale-20.json`; its attempt
  to patch `world/demo_v1.json` was blocked by the role sandbox (see BLOCKED below).
- The lead implementer wrote the D97 tests, updated affected existing pins/fixtures, generated
  the manifest pair, copied the base-arm artefacts, and wrote this evidence.

---

## BLOCKED — gate-policy / scope mismatch on `world/demo_v1.json`

**Blocker.** D97-D1/D7 require adding `gender` and `birth_tick` to every agent in
`world/demo_v1.json`, and acceptance A2 checks the demo ages/stages table at tick 0. However the
gate header in `main`'s `docs/engineering/TASKS.md` declares only
`ImplementerWrite: benchmarks/results`; `world/demo_v1.json` is not declared, so the generated
role sandbox denies writing `world` and `automation/workflow/check-role-scope.sh` would reject the
change.

**Exact commands and outputs.**

- Edit/write attempt in this worktree:
  `edit` on `world/demo_v1.json` → `local-sandbox: write blocked
  (/Users/marcinnisio/Repos/socius-engine/.worktrees/d97-age-gender-stages/world/demo_v1.json)
  — denied by denyWrite`; subagent bash write →
  `PermissionError: [Errno 1] Operation not permitted: 'world/demo_v1.json'`.
- `.pi/local-sandbox.json:36` (filesystem.denyWrite) contains `"world"`; the header allowance
  parser only removes deny entries named in `ImplementerWrite`.
- `bash automation/workflow/check-role-scope.sh implementer main` currently prints
  `check-role-scope: OK (implementer, base=main)` only because `world/demo_v1.json` is still
  unmodified; with the required fixture change it would flag `world/demo_v1.json`.
- Required blocking-request command (per WORKFLOW) was attempted and refused by the sandbox:
  ```
  node automation/workflow/approvals.mjs request --role implementer --blocking \
    --question "D97 gate header ImplementerWrite lists only benchmarks/results, but D97-D1/D7 require writing world/demo_v1.json; the role sandbox denyWrite includes world and check-role-scope rejects world without ImplementerWrite. Add world/demo_v1.json to ImplementerWrite or advise how to apply the authorized fixture change." \
    --options "add-world-to-ImplementerWrite,defer,revert" --default "add-world-to-ImplementerWrite"
  Error: EPERM: operation not permitted, open
  '/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D97.jsonl'
  ```
  (the shared `.runtime` on `main` is outside the worktree allowWrite set).

**Exact patch still required in `world/demo_v1.json`** (three agent lines; intended fixture
sha256 `44ee070555df157fbd248a6d1460eef23a4d237525c7eba51e03b219f39e50d9`):

```diff
-    { "key": "kael", "name": "Kael", "role": "szynkarz", "mood": 0.6, "energy": 0.8, "gold": 14, "traits": ["lojalny", "podejrzliwy"] },
-    { "key": "barris", "name": "Barris", "role": "najemnik", "mood": -0.2, "energy": 0.55, "gold": 3, "traits": ["porywczy", "dumny"] },
-    { "key": "marta", "name": "Marta", "role": "gończyni", "mood": 0.4, "energy": 0.9, "gold": 9, "traits": ["spostrzegawcza"] }
+    { "key": "kael", "name": "Kael", "role": "szynkarz", "mood": 0.6, "energy": 0.8, "gold": 14, "traits": ["lojalny", "podejrzliwy"], "gender": "male", "birth_tick": -16800 },
+    { "key": "barris", "name": "Barris", "role": "najemnik", "mood": -0.2, "energy": 0.55, "gold": 3, "traits": ["porywczy", "dumny"], "gender": "male", "birth_tick": -12400 },
+    { "key": "marta", "name": "Marta", "role": "gończyni", "mood": 0.4, "energy": 0.9, "gold": 9, "traits": ["spostrzegawcza"], "gender": "female", "birth_tick": -23200 }
```

Resolved tick-0 table: Kael `male`, age 840 days = 42 y, `adult`; Barris `male`, 620 days = 31 y,
`adult`; Marta `female`, 1160 days = 58 y, `elder` (2 adults + 1 elder, 0 children).

**Affected file / missing evidence.** `world/demo_v1.json` is unmodified in this worktree, so:
`WorldFixture.model_validate(world/demo_v1.json)` fails with 6 missing-field errors and the
worktree `make test-fast` fails 69 tests that load the demo fixture (the code is otherwise
complete). The requested resolution is for the architect to add `world/demo_v1.json` to the D97
`ImplementerWrite:` header (and regenerate the role sandbox) so the implementer can apply the
three-line patch, merge/commit, rerun the gates, run the recorded `B_D97` post arm and the mock
re-stamp, and re-hand off READY_FOR_AUDIT. No generated artefact was weakened and no test was
silently changed to hide the missing fixture.

**Independent verification of the implemented code using the exact intended fixture patch** was
done in a scratch copy `/tmp/d97-verify` (rsync of this worktree + only the three-line patch
above; not committed, not in the worktree):
- `pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` →
  `2338 passed, 2 skipped in 25.96s` (provider keys unset; Node v22 present).
- `SOCIUS_TEST_NEO4J_URI=bolt://localhost:7688 pytest tests/integration -q -o addopts="" -p no:cacheprovider`
  → `232 passed in 45.53s`.
- `ruff check .` → `All checks passed!`; `ruff format --check .` → `351 files already formatted`;
  `mypy --strict src/socius_engine` → `Success: no issues found in 116 source files`;
  `mypy --strict --follow-imports=silent tests/conftest.py tests/helpers.py` → `Success`.
- `make test-prompts` in this worktree → `PASS prompt templates/routing consistent (13 templates,
  13 assignments, 13 short-command rows)`.
- `make audit` in this worktree before commit → `audit: 0 fail, 0 warn, 12 info` (bench rows
  still stamped `08bc4f52…`). After this commit the mock re-stamp is required (see A6).
- Baseline-fail check of all 21 new tests against a `git archive main` checkout at
  `19e4a8b`/baseline code: `21 failed in 0.40s` (19 unit + 2 integration; every new test fails
  pre-gate — the day-tick engine case and absent-props case were combined with their night/new
  assertions so they fail pre-gate too).

---

## Evidence by acceptance (implemented parts; all file:line verified on this worktree)

| Acceptance | Status | Evidence |
|---|---|---|
| A1 — model/storage | Code + unit green in scratch; integration seeded test green in scratch; worktree seeded run blocked by demo fixture | `Gender` closed enum `src/socius_engine/domain/enums.py:79-81`; `AgentSeed.gender/birth_tick` `domain/ontology.py:129-130` + bool-int validator `:136-141`; `Agent.gender/birth_tick` `domain/models.py:95-96` + validator `:101-106`; `_agent_row` writes `"gender": a.gender.value` / `"birth_tick"` `graph/seed.py:65-66`; Agent MERGE SET `n.gender = row.gender, n.birth_tick = row.birth_tick` `graph/seed.py:191`. Tests: `test_d97_age_gender_lifecycle.py:76` (closed enum), `:86` (AgentSeed unknown gender + bool/non-int/missing birth_tick), `:101` (Agent), `:111` (`_agent_row` + MERGE template), integration `test_d97_age_gender.py:19` (seeded node props; passed in scratch). |
| A2 — worldgen/fixtures | Third stream + `scenarios/scale-20.json` complete and green in scratch; `world/demo_v1.json` blocked | Third salt `_LIFECYCLE_STREAM_SALT = 0xD97` `simulation/worldgen.py:29`, stream `random.Random(seed ^ _LIFECYCLE_STREAM_SALT)` `:315`, draws/adds `:342-360`; adult/elder-only deterministic mix (16 adults + 4 elders at 20 seed 42, 160 + 40 at 200), no children; `scenarios/scale-20.json` regenerated by the generator. `test_d97_age_gender_lifecycle.py:124` proves old fields byte-identical: pre-D97 canonical hash `b0a555289c0e53d127cd9d62f0861f35862effd87678347142f291c71c78b291` equals the pinned pre-gate hash after removing only `gender`/`birth_tick`; pinned RNG values unchanged (`test_d56_worldgen.py` green). `:148` asserts byte-identical `scale-20.json`, 16 adult + 4 elder + 0 child, and the intended demo table (Kael 42 adult, Barris 31 adult, Marta 58 elder). |
| A3 — prompt rendering | Complete and green in scratch; worktree demo-loading pins blocked only by the fixture | `DAY_HEADER_TEMPLATE = "DZIEN %(day)s \| faza=%(phase)s \| godzina=%(hour)s \| noc=%(night)s"` `domain/prompts_pl.py:199`; rendered from derived helpers `orchestrator/context_builder.py:263-279`; AGENT additions only when props present, appended after social/purpose, `plec` `:862`, `wiek`/`etap` `:866-877` (malformed/future `birth_tick` clamped to 0 days via `ValueError` catch `:872-874`). Tests: `test_d97_age_gender_lifecycle.py:181` exact header lines day/night + custom window; `:211` exact `plec/wiek/etap` line; `:232` absent-props pre-D97 line byte-identical + sibling with props changed; `:256` boundaries `15y364d/16y/54y/55y` (`days_per_year=400`); `:267` advancing tick `6399→6400` and `21999→22000`; `:283` future `birth_tick` clamps to `wiek=0l|etap=child`. Existing header pins updated in `test_context_builder.py`, `test_d57_clock_granularity.py`, `test_d74_question_followthrough.py` (prompt hash `2136b08e…`); `test_d96_calendar.py` updated for D97-D3 negative `birth_tick`; D64 golden digests tick 10 (the only ACTIVE prompt turn) re-pinned to `92adefbd…` because `prompt_hash` is digest-covered and the declared prompt change moves it (algorithm unchanged; disclosed). |
| A4 — circadian rule | Complete and green in scratch | `domain/character.py:18-21` night constants; `character_tick` `:42-66` active `-0.03`/resting `+0.06` at night vs `-0.02`/`+0.04` day, `is_night: bool = False` keyword-only default; `character_needs_tick` `:80-111` forwards it; mood/social/purpose untouched. Call site derives `night = is_night(tick_id, ticks_per_day=..., night_start_hour=..., night_end_hour=...)` `orchestrator/tick_world.py:178-183` and passes `is_night=night` `:218`. Tests: `test_d97_age_gender_lifecycle.py:294` (day/night values, mood identical, default False exact), `:347` (needs: only energy differs, social/purpose/mood identical), `:439` (engine call site at tick 0 night `0.47` vs tick 5 day `0.48`). Re-pinned existing night-tick pins disclosed: `tests/unit/test_d39_tick.py` (tick 0 `0.77/0.52/0.96`), `tests/unit/test_d45_tick.py` (`is_night=True`), `tests/integration/test_d39_character.py` (tick 0 `0.77/0.61/0.96`, `0.61`, `0.77`, new AGENT line), `tests/integration/test_d45_needs_tick.py` (new AGENT suffix). No social outcome, mood change, new setting or stored energy rule flag was added. |
| A5 — consistency | Complete and green in scratch | New static check `src/socius_engine/graph/cypher/checks/C16_agent_lifecycle.cypher:1-10` enforces `birth_tick IS NOT NULL`, `birth_tick <= w.tick`, `gender IS NOT NULL`, `gender IN ['female','male']` for every `:Entity:Agent`; `INV-17` with `check="C16"` and `CHECKS` C1..C16 `domain/invariants.py:136-148`; `RULES["C16"]` `orchestrator/consistency.py:36`. Unit `test_d97_age_gender_lifecycle.py:470`; integration `test_d97_age_gender.py:28` (clean graph `[]`; `birth_tick=1` and `gender='other'` both reported); existing count pins updated (`test_d37_graph_units.py`, `test_queries.py`, `test_consistency_check.py`). |
| A6 — manifest + pair | Manifest pair recorded; post arm and mock re-stamp blocked | Base manifest at baseline `19e4a8b` and new manifest generated against the exact intended fixture diff are in `benchmarks/results/external/ab-d97-manifests/{base,new,eligibility}.json`. Eligibility: `verdict: pair_required`, `reasons: ["manifest_hash_changed"]`, `changed_hashes`: `fixture_sha256`, all six `mock_context_sha256.*` (S1+S2 turn/repeat contexts), `system_prompt_sha256`/`action_schema_sha256`/`behaviour_sha256` unchanged; new fixture sha `44ee070555df157fbd248a6d1460eef23a4d237525c7eba51e03b219f39e50d9`. Base-arm artefacts copied from the corrected surviving run-2 path `/tmp/d97-base-arm/ab-armB-d97-base/` into `benchmarks/results/external/ab-armB-d97-base/` (`summary.json`, `base-manifest.json`, `trace.jsonl`; trace force-added): arm `B_D97_base`, commit `19e4a8b`, `dirty=false`, 80 ticks, `reset_verified=true`, `incomplete=false`, degraded `0/88 = 0.0%` (`degraded_reasons {}`, a recorded zero), `conflict_retry=2`, 107 calls, total `700,204` tokens (prompt `603,281` / completion `96,923`), `wall_s=308.86`, resolved model `deepseek-flash`/`DeepSeek-V4.1-Flash`. **Not done (blocked):** `B_D97` post arm at the implementation commit (`--ticks 80 --seed 42 --s2 --system2-every 5 --batch-size 16 --pause 0 --budget-tokens 12000000 --cognitive-budget 8 --capture-rejections --workers 1 --database neo4j` on `:7688`), hence no degraded/answered@5/id_leakage/token/stage-distribution post counts; and the mock re-stamp (bench + ablations) because the demo fixture cannot be loaded. |
| A7 — green gates | Scratch copy green; actual worktree blocked | Scratch results listed in BLOCKED above (`2338 passed, 2 skipped`; `232 passed` integration; lint/format/mypy/test-prompts green). Baseline-fail proof: 21/21 new tests fail at baseline `19e4a8b` (`21 failed in 0.40s`). In this worktree `make test-fast` fails 69 tests only because `world/demo_v1.json` lacks the two new required props; `make audit` was `0 fail, 0 warn, 12 info` before committing this evidence, and the mock re-stamp remains required after the implementation commit (stamped `08bc4f52…` predates non-neutral `src/` additions). |
| A8 — scope proof | Current diff scope-check OK; one unlisted-file disclosure | `bash automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)`. No `examples/**`, `migrations/**`, `automation/**`, `.pi/**`, `tools/**`, `Makefile`, README/TASKS/BACKLOG/AUDIT_REPORT/TECH_DEBT, thesis/DOCX, or dependency change. Disclosed files beyond D97-D1's enumeration: `src/socius_engine/api/engine.py`, `src/socius_engine/cli/commands/run.py` (pass the configured calendar/night window into `ContextBuilder` so the D97-D5 header uses the configured window) and `src/socius_engine/orchestrator/tick_base.py` (two static-typing attributes for mypy strict because `tick_world` reads `self.night_start_hour/night_end_hour`); `src/socius_engine/domain/__init__.py` also re-exports `Gender`. No digest algorithm or `TickReport` field change (D97-D4); `deterministic_digest()` code untouched; golden trace tick 10 moved only because `prompt_hash` is digest-covered and the declared prompt change altered it (disclosed under A3). |

**Feature firing in the recorded sample.** No provider post arm could be run (blocked on the gate
header/fixture), so there is no recorded post sample to count; the manifest pair is
`pair_required` (7 moved hashes). In the deterministic scratch verification, D97 feature firing is
19/19 new unit tests + 2/2 new integration tests passing, with explicit count assertions for
worldgen (16 adult + 4 elder, 0 child at 20 agents), demo table (2 adult + 1 elder, 0 child), and
night/day energy (0.47/0.48 active) — all 21 new tests fail on the pre-gate baseline.

**Files changed in this worktree (commit):** `src/socius_engine/domain/{enums,__init__,ontology,models,day_clock,character,prompts_pl,invariants}.py`,
`src/socius_engine/graph/seed.py`, `src/socius_engine/graph/cypher/checks/C16_agent_lifecycle.cypher`,
`src/socius_engine/orchestrator/{context_builder,tick_world,tick_base,consistency}.py`,
`src/socius_engine/api/engine.py`, `src/socius_engine/cli/commands/run.py`,
`src/socius_engine/simulation/worldgen.py`, `scenarios/scale-20.json`,
`tests/unit/test_d97_age_gender_lifecycle.py`, `tests/integration/test_d97_age_gender.py`,
updated existing pins/fixtures (`tests/unit/test_{models,context_builder,d37_graph_units,d39_tick,d45_tick,d57_clock_granularity,d59_participant,d74_question_followthrough,d79_s2_contract,d96_calendar,queries}.py`,
`tests/integration/test_{consistency_check,d39_character,d45_needs_tick}.py`,
`tests/fixtures/d64/golden_trace_demo.json`), and
`benchmarks/results/external/ab-armB-d97-base/*`, `benchmarks/results/external/ab-d97-manifests/*`.
`world/demo_v1.json` is **not modified** pending the architect's header/sandbox fix.

# socius-engine

Headless multi-agent orchestration core built on a graph database as the
**single source of truth** (SSoT), with a deterministic orchestrator (given world state, events
and seed) and sampled agent decisions (a run is reproducible from its recorded decision log),
topology- and visibility-scoped **GraphRAG** context injection and a **hybrid (System 1 /
System 2)** inference split.

> Celem pracy jest zaprojektowanie i implementacja architektury orkiestracji wieloagentowej,
> wykorzystującej grafową bazę danych jako centralne, spójne źródło prawdy (SSoT) oraz modele
> LLM do autonomicznego wnioskowania.

Documentation map: [`docs/README.md`](docs/README.md). The system design is in [`docs/engineering/ARCHITECTURE.md`](docs/engineering/ARCHITECTURE.md).
Detailed engineering references live in [`docs/engineering/architecture/`](docs/engineering/architecture/).

## What this is (and is not)

- **Core library** (`socius_engine`): implemented — orchestrator skeleton (deterministic given
  world state, events and seed; agent decisions sampled; a run is reproducible from its recorded
  decision log; byte-identical replay only in the replay/mock profile), graph
  repository, GraphRAG retrieval, domain contracts, validators, gatekeeper, executor,
  inference client + capability probe, context builder, System 2 synthesizer, turn pipeline;
  planned (M6–M8) — batching, activation heuristics, consistency checker, CLI/adapter, benchmarks.
- **`socius` CLI**: `db`, `init-world`, `run`, `gen-world`, `conflict-test`, `replay`, `view`
  (implemented); `bench`/ablations are M8.
- **Adapters**: `NullAdapter` for tests (implemented); the scripted zero-player village
  (3 agents / 2 locations) and the procedural 1 000-agent generator are planned (M7).

It is **not** a GUI. The integrator supplies the real environment behind `BaseEnvironmentAdapter`.
The optional viewer is a read-only trace consumer, not a thesis deliverable.

## Status (current working tree)

| Milestone | Scope | State |
|---|---|---|
| M0 | repo, toolchain, compose, migrations, domain models | done |
| M1 | graph repository, GraphRAG retrieval, budget/serializer, seed, checks | done |
| M2 | event queue, tick engine, activation, trace, CLI `db`/`init-world`/`run`, `NullAdapter` | done |
| M3 | validators, gatekeeper (leases, versioning, idempotency ledger), executor, race suite | done (6×20 race + integration green vs Neo4j) |
| M4 | inference client (API-only): retry+overall deadline, streaming TTFT, content-verified probe, `allow_remote`, mode degradation, mock | done — T1–T6 green; 31 unit tests; `docs/engineering/archive/TASKS-HISTORY.md` Round 10 |
| M5 | turn pipeline wired (retrieve→context→infer→validate+repair→commit→dispatch), context builder/budget, System 2 synthesizer, task FSM, separate S2 endpoint | pipeline done — T1–T5 green; System 2 synthesizer wired into `socius run` with per-role provider/key and non-blocking spawn (X2-T1) |
| M6 | selective activation (persisted think clock, scored signals, staggered anti-starvation), batched inference wired into the tick, `gen-world` + `benchmarks/harness/scale.py`, CI jobs for integration/concurrency/audit | done — 1 000×100 in 245 s @ 10.9 % ACTIVE (mock inference); all CI jobs green |
| M7 | `ScriptedAdapter` reference world, `socius replay` (digest-verified), `socius view` (text), deterministic 50-tick evidence (`benchmarks/evidence/`, 3 runs identical), CLI/Makefile parity | done — 50-tick evidence on the reference world (24 SPEAK, task lifecycle, MOVE) ×3 identical; `docs/engineering/archive/TASKS-HISTORY.md` Round 18 |
| M8 | `socius consistency-check` (C01–C14), vector/full baselines, benchmark matrix (30 runs + 40 ablation rows, tracked + stamped), thesis tables 4.3–4.6 and ch. 5 | done — T4 blocked and documented (no provider/GPU; WN_01/02 unverified) |
| M9 | submission readiness: thesis claims match the tree, figures replaced by tables/prose, private sessions + `graph/maintenance.py`, `docs/thesis/SUBMISSION.md`, tag `v1.0-thesis` | done — tables renumbered 3.1–3.13 and references verified; DOCX rebuilt; audit 0 fail. See `docs/engineering/archive/TASKS-HISTORY.md` Round 25 |
| X2 | System 2 narrator wired; deterministic repair fixes; rejection diagnostics; 80-tick A/B | accepted — 44.7 % → 22.7 % repairs (single seed, `deepseek-flash`, 1 200-token context; **not < 10 %**), 16 → 0 degraded, 1 task closed; B+S2 `8 calls / 8 committed / 0 rejected`, 3 `E_STALE_SNAPSHOT` (D15 contention, reported); arm B is the recorded `c0cf5d8` sample from a behaviourally identical tree (checksum-only re-stamp; final-tree rerun aborted and not reproduced; fresh pinned-model run → D16). Evidence: `benchmarks/results/external/ab-summary.json` |
| D16 | decision-envelope normaliser (drop unknown keys, hoist a present `rationale`), dropped-key/transport telemetry, resolved model id, strict `schema_repairs` vs `transport_failures` split | accepted — **no measured repair-rate improvement**: `B_x2` 22.7 % → `B_d16` 29.2 % of comparable turns (28.0 % all turns), on a changed resolved model (`DeepSeek-V4.1-Flash`). The gain is robustness to JSON-envelope drift and attributable measurement; the residual class is a missing decision-level `rationale` (D20) |
| D25 | measurement honesty: degeneracy v2 (per speaker/pair, adjacency, prompt-mandated vs engine-key vocabulary), verified outcome vs claimed completion, answerhood, Wilson/bootstrap variance honesty, opt-in prompt capture, blind review sheet | accepted — **instruments only: no behaviour change, no quality claim**; every D20 pooled number is byte-identical; on the D21 pair the 17.03 % “6-gram reuse” resolves to cross-speaker echo (df 2, `barris` 0.2876 vs `kael` 0.0366, 0 self near-duplicates), “engine-vocabulary leakage” to the prompt-mandated word `tick` (`engine_keys = 0`), and `claims_completed_tasks = 1` to `verified_task_closures = 0`; the blind review sheet is emitted but **unrated** (recorded gap). Evidence: [`benchmarks/results/measurement-v2.json`](benchmarks/results/measurement-v2.json) |
| D29 | CI Windows `expand` path test; gate-watch seen-marking on `gate_control` and busy-time coalescing (TD-020) | accepted — Round 56, merged `da80ce7`; cleanup-D29 Round 57, merged `71d6ef2`; `tools/audit_repo.py` 0 fail 0 warn; benchmark-neutral, no re-stamp. Post-merge CI run `50518359301` 10/10 green (A7). Record: `docs/engineering/archive/TASKS-HISTORY.md` |
| D31 | macOS sandbox Docker access without the TCP relay: `network.allowUnixSockets` exact-path Seatbelt rule (`remote unix-socket (path-literal …)`), `DOCKER_HOST=unix://…` on macOS (Windows npipe / WSL2 socket unchanged), `2375` dropped and `tools/docker_tcp_relay.py` deleted | accepted — Round 58, merged `05e2ed8`; cleanup-D31 Round 59, merged `a2e1f02`; kernel probe verified on the macOS CI job; post-merge CI was 9/10 — `workflow-scripts (windows-latest)` red, remediated by D32 (`fd5535e`) and finally closed by D33. Record: `docs/engineering/archive/TASKS-HISTORY.md` |
| D32 | D31 A8 remediation: separator-portable socket-path assertions in `automation/tests/test-workflow.sh` + TD-025 `unix://` strip in `sandbox-config.mjs` | accepted — Rounds 60 (FAIL on `--require-main` precondition only) and 61 PASS, merged `fd5535e`; cleanup-D32 Round 62, merged `fae4efb`; post-merge CI was 9/10 — `workflow-scripts (windows-latest)` failed at step 8, remediated by D33-T0 (`f5dbe87`). Record: `docs/engineering/archive/TASKS-HISTORY.md` |
| D33 | workflow ergonomics: conductor-side `main` sync before each role, role scope delta vs `main` (TD-019/TD-023), `merge-gate` accepts `cleanup-<gate>`, writable offline `make` caches + node-dep warm, README row owned by architect, headless approval wording, per-branch loop state; plus the Windows `test-workflow.sh` fix | accepted — Rounds 63 (PARTIAL on architect-owned preamble), 64 (FAIL `--require-main`), 65 PASS, merged `f5dbe87`; **post-merge CI run `50527371115` 10/10 green** (also closes D32 A6). Record: `docs/engineering/archive/TASKS-HISTORY.md` |
| D30 | D23 agency capability: coin `i_mieszec` + `DEPENDS_ON` `t_seed_debt→f_seed_debt`, deterministic settlement predicate (`domain/settlement.py`, `T10_transfer_item`, `T11_settle_debt`, `T12_task_settled_guard`), `INTERACT_WITH/GIVE` payment channel, value-preserving `i:`/`t:` handle parity, one `SYSTEM_PROMPT` clause, settlement-aware instrument with the D25 legacy path pinned | accepted — Round 67 PASS, merged `65791a0` (audited `a4681aa`, branch tip `9527495`); cleanup-D30 Round 68, merged `182d207` (docs-only, benchmark-neutral), mock summaries re-stamped at `a4291c9` (`dirty=False`, mock only), `measurement-v2.json` unchanged; **no claim that the model pays** (D23's negative result stands verbatim); the pre-existing D25 generator-string test failure is recorded, not fixed. Record: `docs/engineering/archive/TASKS-HISTORY.md` |
| D34 | System 2 reflection identity and honest commit: distinct S2 turn identity (`session:s2:tick:agent`) and lease owner (`s2-worker`), replay no longer counted as `committed` (`system2_replayed` on the report), cumulative `system2_*` counters excluded from `deterministic_digest()` while kept on the report, mock summaries re-stamped at `6c296ad` with zero behavioural diff | accepted — Round 69 PASS, merged `749f5ee` (audited `56d1250`, branch tip `37e3620`); 381 unit/contract/e2e (sole failure: pre-existing D25 generator-string test) + 68 integration/concurrency against real Neo4j 5.26; `make audit` 0 fail 0 warn; **S2 reflections are now really written** (first gate of the slide-truth roadmap); cleanup-D34 Round 70 PASS, merged `9d1067c` (docs-only, benchmark-neutral, TD-031 candidate). Record: `docs/engineering/archive/TASKS-HISTORY.md` |
| D41 | decision-contract robustness: value-preserving normalisers in the turn pipeline (`_rename_action_aliases`, unambiguous missing-`type` inference, single-key action-wrapper unwrap, unknown `SPEAK_TO.tone` → `"neutral"`), diagnostics-only digest-neutral telemetry, and the unsupported-`INTERACT_WITH`-verb guard (`SUPPORTED_INTERACT_VERBS`, `E_VERB_UNSUPPORTED`) pulled forward from D36 | accepted — Round 71 PASS, merged `e3b646e` (audited `1d7d59d`, branch tip `eb12b23`); 26 new unit/pipeline tests; fresh recorded provider pair `B_d41_base` vs `B_d41` (80/80 ticks each, `DeepSeek-V4.1-Flash`, `dirty=false`) with **zero** rejections of the three normalised classes and multi-attempt turns `7 ≤ 8` baseline; **no rate-reduction claim** — the sample emitted none of the three classes, so the class proof rests on A1–A4/A8, not the arm diff; mock summaries re-stamped at `7b50ab3` with zero behavioural diff; `make audit` 0 fail 0 warn. Record: `docs/engineering/TASKS.md` |
| D35 | subjective memory: `memory_proposals` mapped to a real `KNOWS_ABOUT` belief write (`T13_knows_about.cypher`, `learned_tick=$tick`, MERGE-idempotent) with typed refusals for `TRUTH_FACT`/unmapped predicates/unknown targets and graph-key `evidence_event_id`; witness-scoped speech (`T2_speak` records `PARTICIPATED_IN{role:witness}` for co-located agents and the Event gate in `ego_vis_d{1,2,3}` is tightened to participants/perceivers); `assert_fact` refused typed (`T3_assert_fact.cypher` deleted) | accepted — Round 75 PASS, merged `cf39936` (audited `7d7497c`, branch tip `0941dda`); 450 unit/contract/e2e (sole failure: pre-existing D25 generator-string test), 86 integration/concurrency against real Neo4j 5.26, `make audit` 0 fail; mock re-stamped at `d7b4ff2` (`dirty=False`, commit/wall + graphrag context tokens only); **no provider arm**; cleanup-D35 Round 76 PASS, merged `df286de` (docs-only, benchmark-neutral, TD-037 candidate, TD-030/TD-033 refreshed). Record: `docs/engineering/TASKS.md` |
| D38 | relationship dynamics + System 2 long-term memory: per-kind S2 dispatch (no silent collapse: `REFLECTION → reflect`, `RELATIONSHIP_DELTA → change_relation`, `TASK_CREATION`/`GLOBAL_EVENT`/`scope=WORLD` refused typed), `RELATIONSHIP_DELTA` payload `{target_key, trust_delta, affinity_delta, reason}` with target-in-snapshot + C03 guards and `T8` clamps/`last_reason`, `_params` hardening (no `ParameterMissing`), S1 prompt renders outgoing `KNOWS` `trust=`/`aff=` only, S1 never writes `KNOWS` | accepted — Round 77 PASS, merged `ff357ee` (audited `2272eb5`, branch tip `80c251b`); D38 unit `107`, D38 integration `17`, full integration/concurrency `103` against real Neo4j 5.26, unit/contract/e2e `557 passed, 1 failed` (pre-existing D25 only), `make audit` 0 fail; mock re-stamped at `21382ca` (`dirty=False`, commit/wall + graphrag context tokens only); **no provider arm**; cleanup-D38 Round 78 PASS, merged `7c1308e` (docs-only, benchmark-neutral, TD-038/039/040 candidates). Record: `docs/engineering/TASKS.md` |
| D39 | character: `traits=` in the S1 AGENT line; deterministic per-tick mood/energy model (`domain/character.py`, pure) written through `T14_character_tick.cypher` (version-guarded, no Event) by the tick loop via the gatekeeper for every agent (ACTIVE and ASLEEP, own namespace/lease, replay-idempotent); `mood_delta` becomes real so the activation `"mood"` reason fires | accepted — Round 79 PASS, merged `692998b` (audited `cfb003c`, branch tip `d14c253`); unit/contract/e2e `614 passed, 1 failed` (pre-existing D25 only), integration+concurrency `110 passed` against real Neo4j 5.26, repo-backed determinism test green, `make audit` 0 fail; mock re-stamped at `6c8de06` (`dirty=False`, commit/wall/token columns only); **no provider arm**; cleanup-D39 Round 80 PASS, merged `27da65e` (docs-only, benchmark-neutral, TD-041/TD-042 candidates). Record: `docs/engineering/TASKS.md` |
| D37 | product-CLI parity, batching, loadable `gen-world`, honest `bench`, test-gap closure, query parity: `socius run --batch-size` wired to `BatchCoordinator`, `--scenario scale` generated world, `gen-world` dumps `by_alias` and `ScriptedAdapter` honours the fixture, `bench` computes `consistency_ok` (fixture agents, real budget, harness-aware dirty stamp, S2 documented out of scope), D25 `measurement-v2.json` generator label fixed, `CliRunner` smoke tests + named unit gaps, inline Cypher moved out of `repository.py`/`writer.py` into `graph/cypher/**` | accepted — Round 81 PASS, merged `9ba5de9` (audited `6fb0c7a`, branch tip `2701c66`); **unit/contract/e2e `671 passed` (0 failed — the long-standing pre-existing D25 test is now green)**, integration/concurrency `112 passed` on real Neo4j 5.26, `make audit` 0 fail; summaries re-stamped at `d7c4671` (`dirty=false`); **no provider arm**; cleanup-D37 Round 82 PASS, merged `6605b8a` (docs-only, benchmark-neutral, TD-043/TD-044 candidates, TD-017 done). Record: `docs/engineering/TASKS.md` |
| D43 | `memory_proposals` refusals are turn-fatal (post-roadmap provider observation): invalid entries are **dropped and recorded** (predicate/unknown target/evidence/kind) instead of failing the turn, `TRUTH_FACT` stays whole-turn fatal, `predicate` becomes a permissive string whose schema description names `KNOWS_ABOUT` as the only writable predicate, digest-neutral `dropped_proposals` telemetry, commit-time rejection report completed | accepted — Round 83 PASS, merged `6c1faee` (audited `97c32b5`, branch tip `b8bae56`); provider pair `B_d43_base` → `B_d43`: degraded 4 → **0**, multi-attempt 18 → **4** (remaining are `E_VERB_UNSUPPORTED`/`E_TRUNCATED`), unit/contract/e2e `680 passed`, integration/concurrency `112 passed` on real Neo4j 5.26, `make audit` 0 fail. Record: `docs/engineering/TASKS.md` |
| D44 | autonomy roadmap #1 — day clock + deterministic daily plans (promotes D1): `ticks_per_day=20` day/phase derived and rendered (`DZIEN n \| faza=…`), deterministic 0–1 planned task per agent-day (`derive_seed(session_seed, day, agent)`, archetypes talk/visit/free, key `daily:<day>:<agent>:0`, `due_tick` = day end, cap 2 open planned tasks), new `T15_create_task.cypher` through the gatekeeper (`planner`/`planner-worker`), day-boundary planner hook in `TickEngine.run_tick` | accepted — Round 85 PASS, merged `15a9653` (audited `26b67c5`, branch tip `2b046b7`); **provider pair `B_d44_base` → `B_d44`: turns 25 → 32, degraded 6 → 1, `BEGIN_TASK` 2 → 9, `COMPLETE_TASK` 2 → 4** (single seed, single provider); unit/contract/e2e `815 passed`, integration/concurrency `121 passed` on real Neo4j 5.26, `make audit` 0 fail; cleanup-D44 Round 86 PASS, merged `9231a06` (docs-only, benchmark-neutral, TD-047/TD-048 candidates). Record: `docs/engineering/TASKS.md` |
| D45 | autonomy roadmap #2 — needs drive behaviour: `social`/`purpose` needs (default 0.5) with deterministic decay and satisfaction from validated actions (`SPEAK_TO` participation +0.20, `COMPLETE_TASK` +0.30, `BEGIN_TASK` +0.15), written by the extended `T14_character_tick.cypher`, rendered as `social=…|purpose=…` in the AGENT line, and feeding a `need_pressure` activation signal (weight 1.0, reason `"needs"`) | accepted — Round 87 PASS, merged `742cd2f` (audited `08ff892`, branch tip `dc5aa01`); provider pair `B_d45_base` → `B_d45`: turns 26 → 28, degraded 1 → **0**, `SPEAK_TO` 11 → 13, completions 3 → 2 (single seed, single provider); unit/contract/e2e `876 passed`, integration/concurrency `127 passed` on real Neo4j 5.26, `make audit` 0 fail. Record: `docs/engineering/TASKS.md` |
| D46 | autonomy roadmap #3 — stimulus loop + ambient world: a committed `SPEAK_TO` re-enters the event queue as a deterministic next-tick stimulus for its listener(s) and witnesses (`read/event_participants.cypher`), so speech wakes its audience; deterministic fixture-driven ambient beats (`EventKind.AMBIENT`, `world/demo_v1.json`, `T16_ambient_beat.cypher`, every 5 ticks, location-visible via `OCCURRED_AT`, rendered `ZDARZ … swiat: …`, no wake, no agent actor) | accepted — Round 89 PASS, merged `f992262` (audited `d1476a4`, branch tip `c3b4969`); provider pair `B_d46_base` → `B_d46`: turns 33 → **60**, `SPEAK_TO` 13 → **22**, degraded 5 → 4, multi-attempt 11 → 36 (single seed, single provider); integration/concurrency `134 passed` on real Neo4j 5.26, `make audit` 0 fail. Record: `docs/engineering/TASKS.md` |
| D47 | autonomy roadmap #4 — narrator-authored plans + D11/D15 riders + CI cost-hygiene rider: `TASK_CREATION` validated (`title`/`assignee`/`priority`/`due_tick`, horizon ≤ 20 ticks, agent membership) and mapped to `create_task` (`narrator:<tick>:<assignee>`, `created_by="narrator"`, `source="system"`), cap one open narrator task per agent (`E_TASK_CAP_EXCEEDED`), S2 staged and committed at the tick barrier before OBSERVE/planner/turns with `system2_skipped` accounting, D11 wording at all N3 claim sites, CI `workflow_dispatch` + concurrency, `degraded_reasons` merged into `metrics.errors` | accepted — Round 91 PASS, merged `4b95ba7` (audited `3e48d3d`, branch tip `3e48d3d`); provider pair `B_d47_base` → `B_d47`: turns 65 → **75**, degraded 5 → **2**, multi-attempt 26 → 19, transport failures 4 → 0, tick mean 11.7 s → 7.2 s; S2 committed 0 in both arms (sample caveat; path covered by deterministic tests); unit/contract/e2e `963 passed`, integration/concurrency `138 passed` on real Neo4j 5.26, `make audit` 0 fail; cleanup-D47 Round 93 PASS, merged `b0fb8d5` (docs-only, benchmark-neutral: TD-039 done, TD-053/TD-054 candidates). Record: `docs/engineering/archive/TASKS-HISTORY.md` |
| D48 | autonomy roadmap #5 — typed world effects: `INTERACT_WITH` gains `USE` and `DROP`, new `PAY_GOLD` action; item placement (`LOCATED_IN`) with `DROP` releasing `OWNS` and co-location-aware `TAKE`; `USE` bounded observable effect; `Task.deliver_item` + read-only `T21_delivery_guard` (`E_TASK_REQUIREMENT_UNMET`, T12 pattern); `gold` moves only through `T20_transfer_gold` (never settles `MA_DŁUG`); fixture D18 option 3 (`i_ziola`, `t_seed_herbs`→`rynek`, `KNOWS marta→kael`); E11 removed the missing-verb `USE` default | accepted — Round 94 PASS, merged `b61f5b0` (audited `142f332`, branch tip `e072d48`); provider pair `B_d48_base` → `B_d48`: turns 82 → **90**, degraded 4 → **24** (`E_TASK_REQUIREMENT_UNMET` 10, `E_SCHEMA_TYPE` 8, `E_STALE_SNAPSHOT` 5), `PAY_GOLD` **3**, `INTERACT_WITH` 3 → 12, `COMPLETE_TASK` 4 → 16, `t_seed_herbs` not closed in sample, S2 committed 0 (single seed, single provider caveat); unit/contract/e2e `979 passed`, integration/concurrency `149 passed` on real Neo4j 5.26, `make audit` 0 fail; cleanup-D48 Round 95 PASS, merged `5115742` (docs-only, benchmark-neutral: TD-055..TD-057 candidates). Record: `docs/engineering/archive/TASKS-HISTORY.md` |
| D49 | autonomy roadmap #6 — movement realism (promotes D5): `CONNECTS` route edges with validated `travel_ticks` (`world/demo_v1.json`: `karczma ↔ rynek`, 2 ticks) and a deterministic min-tick path (`routes.cypher`, `find_route`, `E_LOCATION_UNREACHABLE`/`E_ALREADY_THERE`/`E_IN_TRANSIT`); `MOVE_TO` is a journey — `T18_move` closes `LOCATED_IN` and sets `moving_to`/`arrival_tick`/`moving_path`, the engine arrival pass (`T19_arrive`, `arrivals.cypher`, `move-worker` lease, `arrival_errors`) lands the agent at `T + travel_ticks` before activation; in-transit agents have no location, visibility or turn (C05 and activation updated); context renders exits with travel time | accepted — Round 96 PASS, merged `93a2338` (audited `b4af883`, branch tip `e24f5de`); provider pair `B_d49_base` → `B_d49`: turns 129 → **73**, degraded 49 → **30** (`E_STALE_SNAPSHOT` 41 → 17, `E_TASK_REQUIREMENT_UNMET` 3 → 13), repairs 52 → **13**, `MOVE_TO` **0 → 8** committed (8 arrivals, 0 in transit at tick 80, 0 `E_IN_TRANSIT`/`E_LOCATION_UNREACHABLE`/`E_ALREADY_THERE`), `COMPLETE_TASK` 6 → 20, `WAIT` 13 → 2 (single seed, single provider caveat); unit/contract/e2e `1014 passed`, integration/concurrency `155 passed` on real Neo4j 5.26, `make audit` 0 fail; cleanup-D49 Round 97 PASS, merged `7cd1801` (docs-only, benchmark-neutral: TD-058..TD-063 candidates). Record: `docs/engineering/archive/TASKS-HISTORY.md` |
| D70 | provider-run efficiency: V1 prompt-diff classifier/manifest/eligibility (`tools/prompt_manifest.py`); V4 bounded matrix workers (`--workers 1..4`, per-arm database, 429/5xx backoff + partial-trace cleanup); V5 summary fields (`usage`, `incomplete`, `degraded_rate`, `degraded_reasons`, `conflict_retry`); V6 eligibility rule + V3 base pre-run in `WORKFLOW.md`; riders R-a (in-turn regenerate on `REGENERATE` conflicts, fresh snapshot, one retry, digest-excluded) and R-b (guard/node/expected/actual rejection detail) | accepted — Round 99 PASS after Round 98 FAIL (uncommitted evidence, invalid dirty treatment pair, real V4 mid-run retry defect — all remediated), merged `450f920` (audited `fefbb82`, branch tip `d1dca16`); manifest pair equal (no prompt/schema change); provider pair base `161de51` → treatment `4e9d3e9`: degraded 33/77 → **14/64 (0.2188)**, `E_STALE_SNAPSHOT` 20 → 6, `conflict_retry` 8, usage 97 calls / 517 763 tokens (single seed, single provider caveat); unit/contract/e2e `1055 passed`, integration/concurrency `152 + 6 passed`; cleanup-D70 Round 100 PASS, merged `3764132` (docs-only, benchmark-neutral: TD-009 done, TD-064/TD-065 candidates). Record: `docs/engineering/archive/TASKS-HISTORY.md` |
| D50 | autonomy roadmap #7 — living-simulation evaluation + dialogue quality (promotes D13/D22/D21-a; riders D17 + degradation target): deterministic `evaluation` block (task completion, non-WAIT rate, moves/arrivals/in-transit, speeches, effect changes + stimulus follow-ups, social threads); 2×2 four-arm matrix (`A_none`/`B_det`/`C_narr`/`D_both`, `--planner/--no-planner`) × 3 seeds = 12 arms; D22 one-sentence + no-restatement prompt clause; D21-a repeat gate window 18 / threshold 0.65 (repairable rejection, `repetitions_blocked`); degradation split (transport excluded, per-reason pooled rate, deterministic/scripted 0, no per-run threshold) | accepted — Round 101 PASS, merged `8c6950d` (audited `686a110`, branch tip `c4fa97c`); V3 base pre-run `3764132` seed 42 `B_det`: 70 turns, 19 degraded (0.2714); 12 arms all `dirty=false`, `reset_verified=true`, 80 ticks; pooled: non-WAIT `866/0.6006`, moves 35, `arrival_errors` 0, in transit at horizon 0, speeches 446, effect changes 6, stimulus follow-ups 438, threads 80 (45 both speakers), verified closures 2 / claims 122 (precision 0.0164); **D22 negative result reported** — `six_gram_reuse` fell (0.1138 → 0.0, pooled max 0.0354) but truncation and `dialogue requires action SPEAK_TO` rejections rose; single-provider 3-seed sample, no clear arm winner (caveat); unit/contract/e2e `1075 passed`, integration `152`, concurrency `6`; cleanup-D50 Round 103 PASS after Round 102 FAIL (unapproved src comment edit reverted, stale audit quote fixed), merged `84caeb5` (TD-066..TD-071 candidates). Record: `docs/engineering/archive/TASKS-HISTORY.md` |
| D36 | knowledge isolation and tick correctness: fail-closed renderer (`_admission_map` empty when the root is absent, edges only between authorised nodes), `PRAWDA`/`PRZEKONANIA` by belief admission with `learn=`/`via=` provenance, `LOCATION` scope in the Cypher filter (a `visibility='LOCATION'` node requires an open `LOCATED_IN` to that location), S2 snapshot no wider than the reflecting agent (no evidence backfill), a failed activation-signal read yields zero turns, real `ASLEEP` state + adapter stimulus summaries in the woken agent's prompt | accepted — Round 73 PASS, merged `6832a01` (audited `687fa06`, branch tip `9af936d`); 852 lines of new tests + updated context/S2/x2 expectations; 426 unit/contract/e2e (sole failure: pre-existing D25 generator-string test), 74 integration/concurrency against real Neo4j 5.26, `make audit` 0 fail; mock re-stamped at `4e96f3f` (`dirty=False`, only commit/wall + graphrag context tokens); **no provider arm** (no model-behaviour claim); cleanup-D36 Round 74 PASS, merged `a02cc5c` (docs-only, benchmark-neutral, TD-034/TD-035/TD-036 candidates). Record: `docs/engineering/TASKS.md` |

See [`docs/engineering/AUDIT_REPORT.md`](docs/engineering/AUDIT_REPORT.md) for the claim-by-claim gap
between this tree and the thesis, and [`docs/engineering/ARCHITECTURE.md`](docs/engineering/ARCHITECTURE.md)
for the target.

**Current work contract:** [`docs/engineering/TASKS.md`](docs/engineering/TASKS.md) — **D51 active** (improvised acts + declarative task conditions — autonomy roadmap #8; open questions answered in the contract; unmet-condition visibility + repairable `E_TASK_REQUIREMENT_UNMET` precheck); the autonomy roadmap continues D51 → D52, then the integration roadmap (D53 → D60) and the post-roadmap queue (D61–D64/D68/D69/D67). Done so far: **D44** (`15a9653`, cleanups `9231a06`), **D45** (`742cd2f`, cleanups `4c81fdf`), **D46** (`f992262`, cleanups `d4838f3`), **D47** (`4b95ba7`, cleanup `b0fb8d5`), **D48** (`b61f5b0`, cleanup `5115742`), **D49** (`93a2338`, cleanup `7cd1801`), **D70** (`450f920`, cleanup `3764132`), **D50** (`8c6950d`, cleanup `84caeb5`).
[`docs/engineering/PROMPT_FIXES.md`](docs/engineering/PROMPT_FIXES.md). Milestones are considered done only when that file's criteria are green.

**Parked ideas:** [`docs/engineering/BACKLOG.md`](docs/engineering/BACKLOG.md) records the deferred day-clock, narrator-plan, world-agency, frontend, 3D and fine-tuning ideas. Nothing there is authorized for implementation until it is promoted into the active gate.

**Known deviation:** a single `neo4j` admin user is used for reads/writes/migrations today; the
`socius_ro`/`socius_rw` two-user split (plan A §1.1) is future work (M5).

## Architecture (one diagram)

```
Environment (adapter)  →  TickEngine / ActivationScheduler / BatchCoordinator
                              │ GraphRAGRetriever · ContextBuilder
                              │ GrammarValidator · SemanticValidator
                              │ TransactionGatekeeper · ActionExecutor
                              ▼
                     Neo4j LPG SSoT (truth · beliefs · tasks · events)
                        ▲                    ▲
                 System 1 (4-bit LLM)   System 2 (narrator, async)
```

Only the deterministic gatekeeper writes to the graph; LLMs emit proposals that are validated,
then committed through a single write path (`graph/writer.py`).

## Quick start

```bash
cp .env.example .env

# 1. Required: the graph SSoT
make up                 # docker compose up -d neo4j

# 2. Initialise the world (applies migrations, seeds the demo village)
make init-world

# 3. Run a 50-tick demo (deterministic WAIT turns until the inference client lands)
make run
```

The core is an **API client**: it does not embed an inference engine. Point
`LLM_BASE_URL` at any OpenAI-compatible endpoint (local llama.cpp/vLLM/Ollama, a gateway, or a
cloud API). The bundled `llama-cpp` service is only the *reference provider* used for
measurements:

```bash
# optional reference providers; require ./models/sys1-q4_k_m.gguf, ./models/sys2-q4_k_m.gguf
# and ./prompts/grammar/decision.gbnf (none are in the repo)
make up-provider

# System 1 and System 2 are separate OpenAI-compatible endpoints:
#   LLM_BASE_URL=http://localhost:8080          (sys1: fast, grammar-constrained)
#   LLM_SYSTEM2_BASE_URL=http://localhost:8081  (sys2: narrator, larger context)
```

The `api`/`ui` services are in the `viewer` profile and are optional (they are not implemented
yet).

## Development

```bash
uv sync                       # install dependencies
make test                     # unit + integration + contract
make test-race                # concurrency suite x20
make lint && make typecheck   # static gates
```

## Layout

- `src/socius_engine/domain/` — Pydantic v2 contracts: entities, action union, invariants, errors.
- `src/socius_engine/graph/` — the only component that speaks Cypher (migrations, seed, repository).
- `src/socius_engine/orchestrator/` — tick engine, gatekeeper, validators, activation, context.
- `src/socius_engine/inference/` — provider-agnostic HTTP client (System 1 / System 2) with
  capability probe + mock backend (M4 core).
- `src/socius_engine/simulation/` — adapter seam + reference village.
- `migrations/` — numbered Cypher DDL.
- `world/` — seed fixtures.

See [`docs/engineering/ARCHITECTURE.md`](docs/engineering/ARCHITECTURE.md) §2–§3 for requirements and
architecture, and `docs/engineering/architecture/part4-sim-eval.md` §4.9 for the full repository map.

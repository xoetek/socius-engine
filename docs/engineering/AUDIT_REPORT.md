# AUDIT_REPORT

Gate: D46
Commit: d1476a472a1da682600f0c5f2daaeeef19a17203
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 89 — independent feature audit of **D46** (stimulus loop + ambient world, autonomy roadmap
> #3) on `feature/d46-stimulus-loop`. Contract read from `main` (`docs/engineering/TASKS.md`:
> `Gate: D46`, `Branch: feature/d46-stimulus-loop`,
> `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d46-stimulus-loop`,
> `Lifecycle: feature`), resolved with `automation/workflow/gate-root.sh --status`. All evidence was
> read and all commands run in the recorded worktree, never from `main`'s older
> `AUDIT_REPORT.md`. Read-only audit: only this file was written and committed; no `src/**`,
> `tests/**`, `benchmarks/**`, `world/**`, `automation/**`, `tools/**`, `Makefile`, DOCX,
> `docs/thesis/**`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `AUDIT_ANSWERS.md` or `README.md` was
> edited; nothing was merged, pushed, repaired or cleaned.

---

## Verdict
PASS

## Evidence

### Tree audited

| Field | Value |
|---|---|
| Worktree | `.worktrees/d46-stimulus-loop` (matches `TASKS.md`; `gate-root.sh --status` rc=0) |
| Branch | `feature/d46-stimulus-loop` (matches `TASKS.md`) |
| Audited commit (branch HEAD before this report) | `d1476a472a1da682600f0c5f2daaeeef19a17203` (`D46-R2: mock re-stamp, fresh provider pair with ambient beats, READY evidence`) |
| Implementation commits | `3bfe0726c18b60a732f976af7a764e70916e84dd` (code + tests), `2bd16844fec0094c6b9272690e20c1fe99d80cfb` (`world/demo_v1.json` beats + fixture tests), `d1476a4` (re-stamp + provider summaries + READY evidence) |
| Contract/base (`main`) | `81fa473418d904e0defea5805bc7887aa3c25366`; `Contains main: yes`, `Clean: yes`, `--require-clean --require-main` rc=0 |
| Evidence status | `AUDIT_ANSWERS.md` `Gate: D46`, `Round: D46-R2`, `Status: READY_FOR_AUDIT` |
| Waiver | none recorded in `TASKS.md` for D46 |
| Benchmark | re-stamped at `2bd16844fec0094c6b9272690e20c1fe99d80cfb` (`dirty=False`) for mock summaries; fresh recorded provider pair `ab-armB-d46-base` / `ab-armB-d46` |

```text
$ automation/workflow/gate-root.sh --status
Gate: D46
Lifecycle: feature
Branch: feature/d46-stimulus-loop
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d46-stimulus-loop
HEAD: d1476a4
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d46-stimulus-loop (write AUDIT_ANSWERS/AUDIT_REPORT/CLEANUP_ANSWERS/TECH_DEBT here)

$ automation/workflow/gate-root.sh --require-clean --require-main
# rc=0
```

### Task-by-task verification

| Task | Verdict | Evidence |
|---|---|---|
| A1 — T1 stimulus construction | PASS | `tick_engine.py:462-514` `_ingest_speech_stimuli` runs after the turn loop and before `seal_tick` (`:329`); only `SpeakTo` actions enqueue; event key `e_<commit_tx_id>:speak:0` matches `T2_speak.cypher:8` (`e_ + $turn_id + ':speak:' + $idx`, speak is base action index 0); targets from `event_participants.cypher:1-6` (`listener`/`witness`, speaker excluded); deterministic `event_id` from `derive_seed(session_seed, tick, "stimulus:"+event_key)` at `:489-492`; summary `dialogue[:200]`; read failure caught (`:479-483`) falls back to named target and appends `stimulus_errors`, never aborts. Tests `tests/unit/test_d46_stimulus.py:116,141,154,174,191` + `tests/unit/test_d46_ambient.py:166`; targeted unit run `37 passed in 0.08s` (also within full `913 passed`). |
| A2 — T1 integration (wake, prompt, non-participant) | PASS | Real Neo4j tests `tests/integration/test_d46_stimulus.py:196,237` verify one next-tick stimulus, targets `("barris","marta")` from listener+witness edges, both wake with `"event"` reason, summary appears in both prompts' `ZDARZENIA`, unrelated `dorian` neither stimulated nor active, replay keeps one stimulus. Targeted integration `7 passed in 0.80s`; full integration+concurrency `134 passed in 13.28s`. |
| A3 — T2 ambient fixture/enum/template/cadence | PASS | `domain/enums.py:107` `EventKind.AMBIENT`; `domain/ontology.py:189-204` `AmbientBeat` (1–120 chars, key validation), `:205-217` `EventSeed` `"ambient"`, `:255-267` `WorldFixture.ambient_beats=[]` + fixture-location validator; `world/demo_v1.json:43-50` has 6 Polish beats, only `karczma`/`rynek`, max length 59, no roster name; `domain/writes.py:40` `ambient_beat`; `T16_ambient_beat.cypher:1-11` MERGE key `ambient:<tick>`, `kind='ambient'`, `visibility='PUBLIC'`, `source='world'`, `OCCURRED_AT` location, no `PARTICIPATED_IN`/actor; `writer.py:243-246,307-333,456,479-480` typed `TurnRejected` validation (`E_REF_UNKNOWN_NODE` on missing location); `tick_engine.py:75-79,516-586` cadence `tick % 5 == 2`, pick `make_rng(derive_seed(session_seed,tick,"ambient"))`, gatekeeper namespace `world`/lease `world-worker`, replay-idempotent, empty list no-op. Tests `tests/unit/test_d46_ambient.py:73-237`, `tests/unit/test_d46_tick.py:79-176`, `tests/integration/test_d46_ambient.py:100,157,172,211` all pass (stored ambient Event, location edge, zero participants, graph_version/audit unchanged on replay, no wake/stimulus, typed rejection). |
| A4 — T3 visibility and world-voice rendering | PASS | `ego_vis_d1.cypher:23-30`, `ego_vis_d2.cypher:23-34,50-53`, `ego_vis_d3.cypher:23-34,50-53,60-61,77-80` keep the dialogue participant/perceiver gate and add ambient admission only via root `LOCATED_IN` → same Location ← `OCCURRED_AT` ambient Event; directional bypass limited to `Location --OCCURRED_AT--> kind='ambient' Event`; `context_builder.py:179-190` suppresses ambient raw `KRAW` edges; `:478-488` renders `ZDARZ t=<tick> swiat: "<summary>"` with ordering unchanged. Tests `tests/unit/test_d46_ambient.py:248`, `tests/integration/test_d46_visibility.py:61`, `tests/unit/test_queries.py:67,84` pass; same-location sees, elsewhere not, moving makes visible, never in `PRAWDA`/`PRZEKONANIA`/`KRAW`, byte-identical re-render. |
| A5 — S5 boundaries | PASS | `git diff main...HEAD -- src tests` has no `FEELS_ABOUT|OWNS|WITNESSED|AT_LOCATION|social_pull`; `activation.py` unchanged (`git diff main...HEAD -- src/socius_engine/orchestrator/activation.py` empty); `ambient_beat` is engine-only (`test_ambient_beat_model_is_not_exposed_in_the_llm_action_schema`) and not in `AgentDecision`; no narrator-authored beats, no D18 option 2, no D44/D45 rule change. |
| A6 — T4 re-stamp and recorded provider pair | PASS | Mock CSV rows: 30/30 `summary.csv` and 40/40 `ablations/summary.csv` carry `commit=2bd16844fec0094c6b9272690e20c1fe99d80cfb, dirty=False`; diff vs main touches 6 benchmark files. Provider summaries: `ab-armB-d46-base/summary.json` `commit=4c81fdf7993d3467fcdc6d0f29082de06d33910d`, `dirty=false`, `provider=deepseek`, endpoint `https://api.deepseek.com`, `model=deepseek-flash`, resolved `DeepSeek-V4.1-Flash`, `ticks_completed=80`, `seed=42`, `capture_rejections=true`, `reset_verified=true`; `ab-armB-d46/summary.json` `commit=2bd16844fec0094c6b9272690e20c1fe99d80cfb`, same provider/seed/ticks/clean/capture flags. Metrics verified from summaries: base/treatment turns `33/60`, degraded `5/4`, attempts `47/114`, multi-attempt `11 (0.3333)/36 (0.6000)`, actions `SPEAK_TO 13/22`; treatment trace recomputation confirms 22 `SPEAK_TO` over 17 ticks, replies within 1 tick `13/22`, within 2 ticks `16/22`. Cadence over 80 ticks (`tick % 5 == 2`) yields exactly 16 ambient commits; integration tests confirm the ambient write path. Single-seed/one-provider caveat is stated in `AUDIT_ANSWERS.md`; base reply metric is trace-derived (base trace is gitignored/absent) and not independently recomputed, but is not a gate criterion and does not contradict the stamped summary. |
| A7 — Regression | PASS | `make audit` → `0 fail, 1 warn, 8 info` (only the documented fresh-worktree DOCX mtime WARN; bench rows report `2bd1684...; only docs/artefacts changed since`). `make lint` → `All checks passed!` / `212 files already formatted`. `make typecheck` → `Success: no issues found in 50 source files`. Unit/contract/e2e → `913 passed in 3.32s`. Integration/concurrency against Neo4j 5.26 on the shared container → `134 passed in 13.28s`; targeted D46 integration → `7 passed in 0.80s`. |
| A8 — Scope boundary | PASS | `git diff --name-status main...HEAD` lists only D46 source (`domain`, `graph`, `orchestrator`), new static Cypher `event_participants.cypher`/`T16_ambient_beat.cypher`, `world/demo_v1.json` beats, D46 tests + query/turn-pipeline test updates, benchmark re-stamp + two provider `summary.json`, and `AUDIT_ANSWERS.md`. Forbidden-path check `git diff --name-only main...HEAD -- automation benchmarks/harness docs/engineering/TASKS.md docs/engineering/BACKLOG.md README.md docs/thesis '*.docx' .github pyproject.toml uv.lock` is empty. No parked D47/D48/D49/D50 work implemented early. |
| A9 — Determinism | PASS | Stimulus id content-derived (`tick_engine.py:489-492`, `test_d46_stimulus.py:191`); ambient pick/decision/context ids via `derive_seed`/`deterministic_uuid` (`tick_engine.py:528-561`, `test_d46_tick.py:107`); integration replay/determinism (`test_d46_ambient.py:100,172`, `test_d46_visibility.py:61`); `tests/e2e/test_determinism.py` green in the `913 passed` run. No wall clock/RNG beyond `derive_seed`/`make_rng` in graph state. |

### Commands run (worktree)

```text
$ make audit
audit: 0 fail, 1 warn, 8 info
WARN thesis             DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
INFO bench              stamped 2bd16844fec0094c6b9272690e20c1fe99d80cfb; only docs/artefacts changed since benchmarks/results/summary.csv
INFO bench              stamped 2bd16844fec0094c6b9272690e20c1fe99d80cfb; only docs/artefacts changed since benchmarks/results/ablations/summary.csv

$ make lint
All checks passed!
212 files already formatted

$ make typecheck
Success: no issues found in 50 source files

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
913 passed in 3.32s

$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 .venv/bin/python -m pytest \
    tests/integration/test_d46_stimulus.py tests/integration/test_d46_ambient.py \
    tests/integration/test_d46_visibility.py -o addopts="" -q -p no:cacheprovider
7 passed in 0.80s

$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 .venv/bin/python -m pytest \
    tests/integration tests/concurrency -o addopts="" -q -p no:cacheprovider
134 passed in 13.28s
```

## Blockers
None.

## Required remediation for this gate
None. The only WARN is the documented checkout-mtime DOCX warning (environment artefact, not a
D46 change). No source, test, benchmark, world, contract, roadmap or evidence-scope defect was
found.

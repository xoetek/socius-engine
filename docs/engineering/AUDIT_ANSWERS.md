Gate: D46
Round: D46-R2
Status: READY_FOR_AUDIT

# D46-R2 — stimulus loop + ambient world (S1–S5)

Implementer handoff for D46 in worktree `.worktrees/d46-stimulus-loop`, branch
`feature/d46-stimulus-loop`, branch base `4c81fdf7993d3467fcdc6d0f29082de06d33910d`.

D46-R1 was **BLOCKED** only on the policy-forbidden demo fixture edit (`world/demo_v1.json`); the
architect triage note in `docs/engineering/TASKS.md` added `world/demo_v1.json` to
`ImplementerWrite`. R2 applies that fixture edit (4–6 beats), adds the fixture/production-path tests,
re-runs the mock re-stamp and the recorded provider pair, and rewrites this evidence to
`READY_FOR_AUDIT`.

**Implementation commits on this branch:**

- `3bfe0726c18b60a732f976af7a764e70916e84dd` — `D46: stimulus loop and ambient world (S1-S5)`
  (domain/graph/orchestrator code + D46 unit/integration tests).
- `2bd16844fec0094c6b9272690e20c1fe99d80cfb` — `D46-R2: add demo ambient beats fixture and
  production-path tests` (`world/demo_v1.json` beats + fixture/default-path assertions).

**Subagents used (with `agentScope="both"`, `confirmProjectAgents=false`):** `impl-graph` (R1 review
of domain/Cypher/writer/repository), `impl-orchestrator` (R1 review of tick engine/context
builder/replay/rendering), `impl-simulation` (R1 fixture schema review and R2 read-only review of
the demo beats + new tests; confirmed clean). All subagent work was read-only; the lead made the
edits and ran the tests/benchmarks.

---

## A1 — T1 stimulus construction (S1) — PASS

- **Claim:** after the turn loop and before `seal_tick`, each committed `SpeakTo` command builds one
  next-tick stimulus `ObservationEvent` (`tick_id = N + 1`, `actor_id = speaker`,
  `target_ids = listeners ∪ witnesses excluding speaker`, `payload={"summary": dialogue[:200]}`)
  and ingests it; non-`speak` commands ingest nothing; a failed participant read falls back to the
  named target and appends a diagnostic to `stimulus_errors`, never aborting the tick; replaying the
  same tick produces one stimulus because the `event_id` is deterministic.
- **Code:** `src/socius_engine/orchestrator/tick_engine.py:329,462-514`
  (`_ingest_speech_stimuli`), deterministic id from
  `derive_seed(session_seed, tick, "stimulus:" + event_key)` at `:491-492`;
  `src/socius_engine/graph/cypher/read/event_participants.cypher:1-6`;
  `src/socius_engine/graph/repository.py:194-202` (`event_participants`).
- **Tests:** `tests/unit/test_d46_stimulus.py:116`
  `test_speak_enqueues_one_next_tick_stimulus_with_participants_and_truncated_summary`, `:141`
  `test_non_speak_command_enqueues_no_stimulus`, `:154`
  `test_participant_read_failure_falls_back_to_named_target_and_records_error`, `:174`
  `test_replaying_the_same_tick_enqueues_only_one_stimulus`, `:191`
  `test_stimulus_id_is_event_key_content_derived`;
  `tests/unit/test_d46_ambient.py:166`
  `test_event_participants_query_excludes_speaker_and_keeps_listeners_witnesses`.
- **Command/output:**

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit/test_d46_stimulus.py tests/unit/test_d46_ambient.py \
    tests/unit/test_d46_tick.py -o addopts="" -q -p no:cacheprovider
37 passed in 0.08s
```

## A2 — T1 integration: target + witness wake next tick, summary in prompt, non-participant unaffected — PASS

- **Claim:** on real Neo4j a committed `SPEAK_TO` at tick 0 (kael → barris, marta moved into karczma
  as witness, dorian created in rynek) enqueues exactly one stimulus with targets
  `("barris", "marta")`; on tick 1 barris and marta activate with an `"event"` reason, the summary
  reaches barris/marta prompts in `ZDARZENIA`, dorian is not stimulated/active; replaying tick 0
  leaves one queued stimulus.
- **Code:** `src/socius_engine/orchestrator/tick_engine.py:329,462-514`;
  `src/socius_engine/graph/cypher/read/event_participants.cypher:1-6`.
- **Tests:** `tests/integration/test_d46_stimulus.py:196`
  `test_committed_speak_stimulates_target_and_witness_next_tick`, `:237`
  `test_replaying_the_same_tick_enqueues_one_stimulus`.
- **Command/output:**

```text
$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 .venv/bin/python -m pytest \
    tests/integration/test_d46_stimulus.py tests/integration/test_d46_ambient.py \
    tests/integration/test_d46_visibility.py -o addopts="" -q -p no:cacheprovider
7 passed in 1.29s
```

## A3 — T2 ambient fixture / enum / template / cadence — PASS

- **Claim:** `EventKind.AMBIENT = "ambient"` and `EventSeed.kind` literal include `"ambient"`;
  `AmbientBeat` (text 1–120 chars + valid location key) and `WorldFixture.ambient_beats` default
  `[]` with fixture-location validation; `world/demo_v1.json` now has **6** short non-agent Polish
  beats at existing locations `karczma`/`rynek` (no roster agent names); `WriteActionKind` includes
  `ambient_beat`; `T16_ambient_beat.cypher` MERGE-creates key `ambient:<tick>`, `kind='ambient'`,
  `visibility='PUBLIC'`, summary, `source='world'`, `OCCURRED_AT` → Location, with no
  `PARTICIPATED_IN` and no agent actor; `Writer._ambient_beat_params` validates typed
  `TurnRejected` and refuses an unknown location as `E_REF_UNKNOWN_NODE`; the engine commits only on
  `tick % 5 == 2` through the gatekeeper under `world`/`world-worker` with deterministic pick
  `make_rng(derive_seed(session_seed, tick, "ambient")).choice(beats)`, replay-idempotent, no wake,
  no stimulus, empty list emits nothing, and the demo fixture beats load on the production default
  path only for the demo roster.
- **Code:** `src/socius_engine/domain/enums.py:107`; `src/socius_engine/domain/ontology.py:189-204,209-216,255-267`;
  `src/socius_engine/domain/writes.py:40`; `src/socius_engine/graph/cypher/write/T16_ambient_beat.cypher:1-11`;
  `src/socius_engine/graph/writer.py:48,243-246,307-333,479-480`;
  `src/socius_engine/orchestrator/tick_engine.py:75-79,85-140,199-205,336,516-586`;
  `world/demo_v1.json:43-50` (6 beats).
- **Tests:** `tests/unit/test_d46_ambient.py:73,90,105,122,134,158,177,191,200,221,237`;
  `tests/unit/test_d46_tick.py:79,107,125,136,158,176`;
  `tests/integration/test_d46_ambient.py:100,157,172,211`.
- **Command/output:**

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit/test_d46_stimulus.py tests/unit/test_d46_ambient.py \
    tests/unit/test_d46_tick.py -o addopts="" -q -p no:cacheprovider
37 passed in 0.08s

$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 .venv/bin/python -m pytest \
    tests/integration/test_d46_stimulus.py tests/integration/test_d46_ambient.py \
    tests/integration/test_d46_visibility.py -o addopts="" -q -p no:cacheprovider
7 passed in 1.29s
```

## A4 — T3 ambient visibility and world-voice rendering (S3) — PASS

- **Claim:** `ego_vis_d{1,2,3}.cypher` admits a `kind='ambient'` Event only when reached via
  `OCCURRED_AT` from a Location the requesting agent is currently at (dialogue Events keep the
  participants/perceivers rule); `_event_lines` renders an ambient Event as
  `ZDARZ t=<tick> swiat: "<summary>"` in deterministic newest-first order; ambient events never
  appear in `PRAWDA`/`PRZEKONANIA`/`KRAW`; render is byte-identical on repeat.
- **Code:** `src/socius_engine/graph/cypher/read/ego_vis_d1.cypher:23-30`,
  `ego_vis_d2.cypher:23-34,50-53`, `ego_vis_d3.cypher:23-34,50-53,60-61,77-80`;
  `src/socius_engine/orchestrator/context_builder.py:179-190,482-485`.
- **Tests:** `tests/unit/test_d46_ambient.py:248`
  `test_context_builder_renders_ambient_event_in_world_voice_not_as_kraw`;
  `tests/integration/test_d46_visibility.py:61`
  `test_ambient_event_is_visible_only_at_its_location_and_renders_in_world_voice`;
  query guard tests `tests/unit/test_queries.py:67,84`.
- **Command/output:** same targeted integration run above (`7 passed in 1.29s`); full unit run
  `913 passed in 3.44s` includes the render/query assertions.

## A5 — S5 boundaries — PASS

- **Claim:** no narrator-authored ambient beats (sampled D14 half), no D18 option-2 social pull, no
  `D35-a` edge kinds (`FEELS_ABOUT`/`OWNS`/`WITNESSED`/`AT_LOCATION`), no activation-weight or
  threshold change, no new LLM action schema kind (`ambient_beat` is engine-only, not in
  `AgentDecision`), no D44/D45 rule changes.
- **Evidence:** `git diff main..HEAD -- src tests | grep -E
  "FEELS_ABOUT|OWNS|WITNESSED|AT_LOCATION|narrator-authored|social_pull"` → no matches;
  `activation.py` unchanged; `tests/unit/test_d46_ambient.py:286`
  `test_ambient_beat_model_is_not_exposed_in_the_llm_action_schema`; `tests/unit/test_d46_ambient.py:294`
  `test_ambient_beat_text_boundary_is_120_chars`.
- **Command/output:** `(no forbidden boundary terms)`.

## A6 — T4 mock re-stamp and recorded provider pair (S4) — PASS

### Mock re-stamp at implementation commit `2bd1684` (`dirty=False`)

- All 30 `benchmarks/results/summary.csv` rows and all 40
  `benchmarks/results/ablations/summary.csv` rows carry
  `commit=2bd16844fec0094c6b9272690e20c1fe99d80cfb`, `dirty=False`. Diff vs `main` baseline `d9ef0c8`:
  6 files changed (`summary.{csv,json}`, `ablations/summary.{csv,json}`, two external provider
  `summary.json` files). Example: graphrag seed 1 / 50 ticks active turns `57→76`, context mean
  `930.8→944.7`; the ambient beats also enter the graphrag rows while rows without the graph engine
  keep their active-turn counts. Commands:

```text
$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 .venv/bin/socius bench \
    --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 \
    --out benchmarks/results
bench complete 30 runs → benchmarks/results/summary.csv

$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 .venv/bin/socius bench \
    --scenarios demo --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 \
    --ablations activation,batching,grammar --out benchmarks/results/ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv

$ git diff --stat main -- benchmarks/results
 benchmarks/results/ablations/summary.csv           |   80 +-
 benchmarks/results/ablations/summary.json          |  500 ++++-----
 .../results/external/ab-armB-d46-base/summary.json |  981 ++++++++++++++++++
 .../results/external/ab-armB-d46/summary.json      | 1073 ++++++++++++++++++++
 benchmarks/results/summary.csv                     |   60 +-
 benchmarks/results/summary.json                    |  278 ++---
 6 files changed, 2513 insertions(+), 459 deletions(-)
```

### Fresh recorded provider pair (80 ticks, seed 42, `deepseek-flash`, `--capture-rejections`, clean)

Both summaries report `provider=deepseek`, `endpoint=https://api.deepseek.com`, `model=deepseek-flash`,
resolved `DeepSeek-V4.1-Flash`, `ticks_completed=80`, `seed=42`, `capture_rejections=true`,
`dirty=false`, `reset_verified=true`, `max_context_tokens=1200`, `max_decision_tokens=1600`,
`retries=2`, `ttft_deadline_ms=30000`, `timeout_ms=60000`: base `ab-armB-d46-base` at `4c81fdf`
(extracted tree from `git archive 4c81fdf` with a HEAD pin so the unmodified harness recorded the
base commit), treatment `ab-armB-d46` at `2bd1684`. Only the two `summary.json` files are committed;
traces stay gitignored.

| Metric | Base `4c81fdf` | Treatment `2bd1684` |
|---|---:|---:|
| turns | 33 | 60 |
| degraded | 5 | 4 |
| attempts | 47 | 114 |
| multi-attempt turns | 11 (0.3333) | 36 (0.6000) |
| actions | `BEGIN_TASK 6, COMPLETE_TASK 2, INTERACT_WITH 3, SPEAK_TO 13, WAIT 9` | `BEGIN_TASK 9, COMPLETE_TASK 3, INTERACT_WITH 3, SPEAK_TO 22, WAIT 23` |
| `SPEAK_TO` utterances / ticks with speech | 13 / 11 | 22 / 17 |
| replies within 1 tick (reverse `SPEAK_TO` at t+1) | 0 / 13 | 13 / 22 |
| replies within 2 ticks (reverse `SPEAK_TO` at t+1..t+2) | 0 / 13 | 16 / 22 |
| ambient events per run | 0 | **16** (`ambient:2 … ambient:77`, every 5 ticks) |

Reply metric definition: from each trace's committed `SPEAK_TO` commands, count utterances
`(tick, speaker → target)` for which the target speaks back to the speaker in tick `t+1` (or
`t+1..t+2`). Ambient count on the treatment run came from the final treatment graph before any reset:

```text
MATCH (e:Event {kind:'ambient'}) OPTIONAL MATCH (e)-[:OCCURRED_AT]->(l:Location)
RETURN count(e) AS ambient_events, collect(DISTINCT l.key) AS locations
→ {'ambient_events': 16, 'locations': ['karczma', 'rynek']}
MATCH (e:Event {kind:'ambient'})<-[r:PARTICIPATED_IN]-() RETURN count(r) AS ambient_participants
→ {'ambient_participants': 0}
```

This is a mechanism observation from **one seed / one provider** (`DeepSeek-V4.1-Flash`; alias
behaviour can change; `capabilities.json_schema=false`), **not** a distribution claim.

## A7 — Regression — PASS

- **Commands/output (worktree; `git merge --no-edit main` → `Already up to date`):**

```text
$ .venv/bin/ruff check .
All checks passed!

$ .venv/bin/ruff format --check .
212 files already formatted

$ MYPY_CACHE_DIR=/tmp/d46-mypy-final .venv/bin/mypy --strict \
    src/socius_engine/domain src/socius_engine/graph \
    src/socius_engine/orchestrator src/socius_engine/inference
Success: no issues found in 50 source files

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
913 passed in 3.44s

$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 .venv/bin/python -m pytest \
    tests/integration tests/concurrency -o addopts="" -q -p no:cacheprovider
134 passed in 14.96s

$ make audit    # worktree, at this evidence commit
audit: 0 fail, 1 warn, 8 info
WARN thesis DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
INFO bench stamped 2bd16844fec0094c6b9272690e20c1fe99d80cfb; only docs/artefacts changed since benchmarks/results/summary.csv
INFO bench stamped 2bd16844fec0094c6b9272690e20c1fe99d80cfb; only docs/artefacts changed since benchmarks/results/ablations/summary.csv
```

The single worktree DOCX WARN is the documented checkout-mtime artefact; the same audit from the
`main` root reports `audit: 0 fail, 0 warn, 8 info`, confirming it is not a D46 finding. The shared
test container was wiped before the final integration/concurrency run (it had stale graph residue
from an earlier run); the suite passed `134 passed` and left the test database empty
(`MATCH (n) RETURN count(n)` → `0`).

## A8 — Scope boundary — PASS

- **Implementation commit `3bfe072`** changed exactly the code/tests listed in the gate's A8 scope:
  `domain/{__init__,enums,ontology,writes}.py`,
  `graph/{repository,writer}.py` + `graph/cypher/read/{ego_vis_d1,ego_vis_d2,ego_vis_d3,event_participants}.cypher`
  + `graph/cypher/write/T16_ambient_beat.cypher`,
  `orchestrator/{context_builder,tick_engine}.py`, and D46 unit/integration test files plus
  `tests/unit/test_queries.py`, `tests/integration/test_turn_pipeline.py`.
- **Implementation commit `2bd1684`** changed exactly `world/demo_v1.json:43-50` (beats only, now
  permitted by the gate header `ImplementerWrite: benchmarks/results, world/demo_v1.json`) and D46
  tests (`tests/unit/test_d46_ambient.py`, `tests/unit/test_d46_tick.py`,
  `tests/integration/test_d46_ambient.py`).
- **Evidence commit adds:** mock re-stamp `benchmarks/results/{summary,ablations/summary}.{csv,json}`,
  `benchmarks/results/external/ab-armB-d46{,-base}/summary.json`, `docs/engineering/AUDIT_ANSWERS.md`.
- **Untouched:** no `automation/**`, `benchmarks/harness/**`, `migrations/**`; no edit to
  `docs/engineering/TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md`,
  thesis/DOCX or dependencies/CI; no second worktree; no merge/push of `main`; traces not committed.

```text
$ git diff --name-only main...HEAD -- automation benchmarks/harness docs/engineering/TASKS.md \
    docs/engineering/BACKLOG.md README.md docs/thesis '*.docx'
(empty)
```

## A9 — Determinism — PASS

- **Claim:** no wall clock/RNG beyond `derive_seed`/`make_rng`; stimulus `event_id` is
  content-derived from `derive_seed(session_seed, tick, "stimulus:" + event_key)`; ambient picks are
  `derive_seed(session_seed, tick, "ambient")` with deterministic world turn ids/keys; rendering is
  byte-identical; deterministic e2e unchanged.
- **Tests:** `tests/unit/test_d46_stimulus.py:191` (`test_stimulus_id_is_event_key_content_derived`),
  `tests/unit/test_d46_tick.py:107,158` (deterministic decisions + production default fixture beats),
  `tests/integration/test_d46_ambient.py:100,172` (deterministic pick/replay at cadence, including
  the demo fixture default path), `tests/integration/test_d46_visibility.py:61` (byte-identical
  render), `tests/e2e/test_determinism.py` (included in the `913 passed` unit/contract/e2e run).

## Open questions

None.

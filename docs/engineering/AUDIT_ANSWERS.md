Gate: D46
Round: D46-R1
Status: BLOCKED_RESOLVED_BY_ARCHITECT — the only blocker was policy (sandbox denyWrite on `world/`);
architect triage in `TASKS.md` (D46 triage note) added `world/demo_v1.json` to `ImplementerWrite` and
restored the contract text; re-run the implementer to add the beats, re-run the provider pair and
rewrite this file to READY_FOR_AUDIT.

# D46-R1 — stimulus loop + ambient world (S1–S5)

Implementer handoff for D46 in worktree `.worktrees/d46-stimulus-loop`, branch
`feature/d46-stimulus-loop`, branch base `4c81fdf` (main `2fad844` contains it and was merged:
`git merge --no-edit main` → `Already up to date`).

**Contract-source note (no contract edit made):** main's `docs/engineering/TASKS.md` contains the
D46 header but not the D46 task text; the full D46 contract (decisions S1–S5, T1–T4, A1–A9) is in
`docs/engineering/archive/TASKS-HISTORY.md:6869-7003` (same architect housekeeping issue as the
D45-opening commit). I implemented against that text and did not touch `TASKS.md`, `BACKLOG.md`,
`AUDIT_REPORT.md` or `TECH_DEBT.md`.

Subagents used (with `agentScope="both"`, `confirmProjectAgents=false`; read-only reviews, no
edits):
- **impl-graph** — reviewed domain/Cypher/writer/repository changes and D46 contract; confirmed the
  Cypher/validation paths clean; flagged the blocked `world/demo_v1.json` fixture gap and the
  demo-fallback leakage risk (the latter was fixed in lead follow-up).
- **impl-orchestrator** — reviewed tick engine/context builder/replay/rendering; confirmed replay,
  no-wake, ordering and rendering clean; flagged the same fixture gap and the fallback leakage
  (fixed).
- **impl-simulation** — reviewed `AmbientBeat`/`WorldFixture`, confirmed schema accepts an empty
  default and future beats, and supplied exact Polish non-agent beat candidates; confirmed
  `world/demo_v1.json` is blocked by the gate header and sandbox denyWrite.
- Lead implementer: implemented code/tests, fixed reviewer findings, ran real-Neo4j integration
  and concurrency, ran lint/format/mypy/audit, re-stamped mock summaries, ran the recorded provider
  pair, and wrote this evidence.

## Tree state

| Field | Value |
|---|---|
| Worktree | `.worktrees/d46-stimulus-loop` (matches `TASKS.md`) |
| Branch | `feature/d46-stimulus-loop` |
| Implementation commit | `3bfe0726c18b60a732f976af7a764e70916e84dd` (`D46: stimulus loop and ambient world (S1-S5)`) |
| Implementation diff | 21 files, `+1640/-23` (code + tests; no `world/`, `automation/`, `benchmarks/harness/`) |
| Mock re-stamp | `benchmarks/results/{summary,ablations/summary}.{csv,json}` stamped `3bfe072…`, `dirty=False` |
| Provider base arm | `benchmarks/results/external/ab-armB-d46-base/summary.json` — commit `4c81fdf`, `dirty=false`, 80/80 ticks, seed 42, `DeepSeek-V4.1-Flash` |
| Provider treatment arm | `benchmarks/results/external/ab-armB-d46/summary.json` — commit `3bfe072`, `dirty=false`, 80/80 ticks, seed 42, `DeepSeek-V4.1-Flash` |
| Baseline arm invocation | extracted tree `git archive 4c81fdf` under `/tmp/d46-base` with a `/tmp/d46-base-git` HEAD pin so the unmodified harness recorded commit `4c81fdf`, `NEO4J_DATABASE=neo4j`; only `summary.json` is committed |

---

## A1 — T1 stimulus construction (S1) — PASS

- **Claim:** after the turn loop and before `seal_tick`, every committed `SpeakTo` command builds one
  next-tick stimulus `ObservationEvent` (`tick_id = N + 1`, `actor_id = speaker`,
  `target_ids = listeners ∪ witnesses excluding speaker`, `payload={"summary": dialogue[:200]}`)
  and ingests it; non-`speak` commands ingest nothing; a failed participant read falls back to the
  named target and appends a diagnostic to `stimulus_errors`, never aborting the tick; replaying the
  same tick produces one stimulus because `event_id` is deterministic.
- **Code:** `src/socius_engine/orchestrator/tick_engine.py:329,462-514` (`_ingest_speech_stimuli`),
  deterministic id from `derive_seed(session_seed, tick, "stimulus:" + event_key)` at `:491-492`;
  `src/socius_engine/graph/cypher/read/event_participants.cypher:1-6`;
  `src/socius_engine/graph/repository.py:194-202` (`event_participants`).
- **Tests:** `tests/unit/test_d46_stimulus.py:116`
  `test_speak_enqueues_one_next_tick_stimulus_with_participants_and_truncated_summary`, `:141`
  `test_non_speak_command_enqueues_no_stimulus`, `:154`
  `test_participant_read_failure_falls_back_to_named_target_and_records_error`, `:174`
  `test_replaying_the_same_tick_enqueues_only_one_stimulus`, `:191`
  `test_stimulus_id_is_event_key_content_derived`;
  `tests/unit/test_d46_ambient.py:151`
  `test_event_participants_query_excludes_speaker_and_keeps_listeners_witnesses`.
- **Command/output:**

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit/test_d46_stimulus.py -o addopts="" -q -p no:cacheprovider
6 passed
```

## A2 — T1 integration: target + witness wake next tick, summary in prompt, non-participant unaffected — PASS

- **Claim:** on real Neo4j a committed `SPEAK_TO` at tick 0 (kael → barris, marta moved into karczma
  as witness, dorian created in rynek) enqueues exactly one stimulus with targets
  `("barris", "marta")`; on tick 1 barris and marta (and speaker kael) activate with an `"event"`
  reason, the summary reaches barris/marta prompts in `ZDARZENIA`, dorian is not stimulated/active;
  replaying tick 0 leaves one queued stimulus.
- **Code:** `src/socius_engine/orchestrator/tick_engine.py:329,462-514`;
  `src/socius_engine/graph/cypher/read/event_participants.cypher:1-6`.
- **Tests:** `tests/integration/test_d46_stimulus.py:196`
  `test_committed_speak_stimulates_target_and_witness_next_tick`, `:237`
  `test_replaying_the_same_tick_enqueues_one_stimulus`.
- **Command/output:**

```text
$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 .venv/bin/python -m pytest \
    tests/integration/test_d46_stimulus.py -o addopts="" -q -p no:cacheprovider
2 passed
```

## A3 — T2 ambient fixture / enum / template / cadence — **BLOCKED for the demo fixture; code PASS**

- **Implemented and verified:**
  - `EventKind.AMBIENT = "ambient"` (`domain/enums.py:107`) and `EventSeed.kind` literal includes
    `"ambient"` (`domain/ontology.py:209-216`); `AmbientBeat` (`text` 1–120 chars + valid location
    key) and `WorldFixture.ambient_beats` default `[]` with fixture-location validation
    (`domain/ontology.py:189-204,255-267`); `AmbientBeat` exported (`domain/__init__.py:104,252`).
  - `WriteActionKind` includes `ambient_beat` (`domain/writes.py:40`); `T16_ambient_beat.cypher`
    MERGE-creates key `ambient:<tick>`, `kind='ambient'`, `visibility='PUBLIC'`, `summary`,
    `source='world'`, `OCCURRED_AT` → Location, no `PARTICIPATED_IN`, no agent actor
    (`graph/cypher/write/T16_ambient_beat.cypher:1-11`); mapped in
    `graph/writer.py:48,243-246,307-333,480` with typed `TurnRejected` validation and
    `E_REF_UNKNOWN_NODE` for an unknown location.
  - Engine cadence is `tick % 5 == 2` (`tick_engine.py:76-79,516-583`), deterministic pick via
    `make_rng(derive_seed(session_seed, tick, "ambient")).choice(beats)`, committed under
    `world`/`world-worker` with `strict_graph_version=False`; replay by turn id + key; rejects are
    recorded on `ambient_errors` and never abort; empty list emits nothing; explicit fixture refs
    without beats mean empty; the demo fallback applies only to the demo roster
    (`tick_engine.py:105-140,199-205`).
- **Tests:** `tests/unit/test_d46_ambient.py:73,90,107,119,143,162,176,185,206,222`;
  `tests/unit/test_d46_tick.py:79,107,125,136,158`;
  `tests/integration/test_d46_ambient.py:99,156,171`.
- **Command/output:**

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit/test_d46_ambient.py tests/unit/test_d46_tick.py -o addopts="" -q -p no:cacheprovider
30 passed

$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 .venv/bin/python -m pytest \
    tests/integration/test_d46_ambient.py -o addopts="" -q -p no:cacheprovider
3 passed
```

- **BLOCKED part:** `world/demo_v1.json` has **no `ambient_beats`** (4–6 short non-agent Polish
  beats required by S2/T2). Main's D46 header declares only `ImplementerWrite: benchmarks/results`;
  the generated sandbox denies `world/**` and `check-role-scope.sh` would reject it. Details in
  **BLOCKED** below. Because the fixture has no beats, `_default_ambient_beats()` resolves to `()`
  for the demo roster, so the recorded provider pair reports **0 ambient events** and the
  `tests/integration/test_turn_pipeline.py:135-137` ambient-commit count is currently 0. The engine,
  template and tests are proven with explicit fixture/`ambient_beats` inputs; once the fixture edit
  is permitted, the production/default path picks the beats up with no code change.

## A4 — T3 ambient visibility and world-voice rendering (S3) — PASS

- **Claim:** `ego_vis_d{1,2,3}.cypher` admits a `kind='ambient'` Event only when it is reached via
  `OCCURRED_AT` from a Location the requesting agent is currently at (plus the existing
  participants/perceivers rule for dialogue); hop-2/3 reverse `OCCURRED_AT` traversal is relaxed
  only for `kind='ambient'`. `_event_lines` renders it exactly as `ZDARZ t=<tick> swiat: "<summary>"`
  in `ZDARZENIA`, newest-first deterministic order, and ambient edges are suppressed from `KRAW`;
  it never appears in `PRAWDA`/`PRZEKONANIA`.
- **Code:** `src/socius_engine/graph/cypher/read/ego_vis_d1.cypher:23-30`,
  `ego_vis_d2.cypher:23-34,50-53`, `ego_vis_d3.cypher:23-34,50-53,60-61,77-80`;
  `src/socius_engine/orchestrator/context_builder.py:179-190,473-485`.
- **Tests:** `tests/unit/test_d46_ambient.py:233`
  `test_context_builder_renders_ambient_event_in_world_voice_not_as_kraw`;
  `tests/integration/test_d46_visibility.py:61`
  `test_ambient_event_is_visible_only_at_its_location_and_renders_in_world_voice` (kael/barris in
  karczma see it, marta in rynek does not, marta moving in at tick 3 sees it at tick 4; byte-identical
  re-render); query guard tests updated in `tests/unit/test_queries.py:66-112`.
- **Command/output:**

```text
$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 .venv/bin/python -m pytest \
    tests/integration/test_d46_visibility.py -o addopts="" -q -p no:cacheprovider
1 passed
```

## A5 — S5 boundaries — PASS

- **Claim:** no narrator-authored ambient beats (sampled D14 half), no D18 option-2 social pull, no
  `D35-a` edge kinds (`FEELS_ABOUT`/`OWNS`/`WITNESSED`/`AT_LOCATION`), no activation-weight or
  threshold change, no new LLM action schema kind (`ambient_beat` is engine-only, not in
  `AgentDecision`), no D44/D45 rule changes.
- **Evidence:** `git diff main..HEAD -- src tests | grep -E "FEELS_ABOUT|OWNS|WITNESSED|AT_LOCATION|narrator-authored|social_pull"`
  → no matches; `activation.py` unchanged (`git diff --name-only` empty);
  `tests/unit/test_d46_ambient.py:271` `test_ambient_beat_model_is_not_exposed_in_the_llm_action_schema`.
- **Command/output:** `(no forbidden boundary terms)`.

## A6 — T4 mock re-stamp and recorded provider pair (S4) — **PARTIAL / BLOCKED for ambient evidence**

### Mock re-stamp at implementation commit `3bfe072` (`dirty=False`)

- All 30 `benchmarks/results/summary.csv` rows and all 40
  `benchmarks/results/ablations/summary.csv` rows carry
  `commit=3bfe0726c18b60a732f976af7a764e70916e84dd`, `dirty=False`. Diff: 4 files changed
  (`summary.{csv,json}`, `ablations/summary.{csv,json}`). GraphRAG demo rows changed (e.g. seed 1/
  50 ticks active turns `57→76`, context mean `930.8→938.2`) because the stimulus loop now wakes
  speech targets/witnesses; rows without the graph engine are unchanged.
- Commands:

```text
$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 .venv/bin/socius bench \
    --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 \
    --out benchmarks/results
bench complete 30 runs → benchmarks/results/summary.csv

$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 .venv/bin/socius bench \
    --scenarios demo --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 \
    --ablations activation,batching,grammar --out benchmarks/results/ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv
```

### Fresh recorded provider pair (80 ticks, seed 42, `deepseek-flash`, `--capture-rejections`, clean)

Both summaries report `provider=deepseek`, `endpoint=https://api.deepseek.com`, `model=deepseek-flash`,
resolved `DeepSeek-V4.1-Flash`, `ticks_completed=80`, `seed=42`, `capture_rejections=true`,
`dirty=false`, `reset_verified=true`: base `ab-armB-d46-base` at `4c81fdf`, treatment `ab-armB-d46`
at `3bfe072`. Traces stay gitignored; only the two `summary.json` files are committed.

| Metric | Base `4c81fdf` | Treatment `3bfe072` |
|---|---:|---:|
| turns | 33 | 70 |
| degraded | 5 | 3 |
| attempts | 55 | 104 |
| multi-attempt turns | 15 (0.4545) | 28 (0.4000) |
| actions | `BEGIN_TASK 5, COMPLETE_TASK 2, SPEAK_TO 14, WAIT 12` | `BEGIN_TASK 9, COMPLETE_TASK 4, INTERACT_WITH 3, SPEAK_TO 39, WAIT 15` |
| `SPEAK_TO` turns | 14 | 39 |
| replies within 1 tick (speech utterance with reverse `SPEAK_TO` at t+1) | 0 / 14 | 27 / 39 |
| replies within 2 ticks (same, t+1..t+2) | 0 / 14 | 28 / 39 |
| ambient events per run | 0 | **0 (blocked: demo fixture has no beats)** |

Reply metric definition: from each trace's committed `SPEAK_TO` commands, count utterances
`(tick, speaker → target)` for which the target speaks back to the speaker in tick `t+1` (or
`t+1..t+2`). Raw counts: base `0/14` at 1 and 2 ticks; treatment `27/39` at 1 tick, `28/39` at 2
ticks. This is a mechanism observation from one seed / one provider (`DeepSeek-V4.1-Flash` alias
behaviour can change; `capabilities.json_schema=false`); **not** a distribution claim. Ambient beat
effects are unobservable in this pair until `world/demo_v1.json` gets its beats — see **BLOCKED**.

## A7 — Regression — PASS

- **Commands/output (worktree; `main` merged, `Already up to date`):**

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
911 passed in 3.32s

$ PYTHONPATH=/tmp/d41-shim D41_NEO4J_TEST_URL=bolt://127.0.0.1:7688 .venv/bin/python -m pytest \
    tests/integration tests/concurrency -o addopts="" -q -p no:cacheprovider
133 passed in 15.32s

$ make lint
All checks passed!
212 files already formatted

$ make typecheck
Success: no issues found in 50 source files

$ make audit    # worktree, at evidence commit
audit: 0 fail, 1 warn, 8 info
WARN thesis DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
INFO bench stamped 3bfe0726c18b60a732f976af7a764e70916e84dd; only docs/artefacts changed since benchmarks/results/summary.csv
INFO bench stamped 3bfe0726c18b60a732f976af7a764e70916e84dd; only docs/artefacts changed since benchmarks/results/ablations/summary.csv
```

The single worktree DOCX WARN is the documented checkout-mtime artefact (confirmed on `main` root:
`0 fail, 0 warn, 8 info`). Note: one local re-run of the full integration suite failed on
`test_consistency_check.py` because a prior non-`seeded` integration test left `daily:2:barris:0` on
the shared test container; after the fixture cleanup the identical suite passed `133 passed` (a
shared-container residue from our provider experiments, not a code defect; fresh containers are
clean).

## A8 — Scope boundary — PASS (except the blocked fixture)

- **Implementation commit `3bfe072` changed exactly:**
  - `src/socius_engine/domain/{__init__,enums,ontology,writes}.py`
  - `src/socius_engine/graph/{repository,writer}.py`,
    `graph/cypher/read/{ego_vis_d1,ego_vis_d2,ego_vis_d3,event_participants}.cypher`,
    `graph/cypher/write/T16_ambient_beat.cypher`
  - `src/socius_engine/orchestrator/{context_builder,tick_engine}.py`
  - `tests/unit/{test_d46_ambient,test_d46_stimulus,test_d46_tick}.py` (new), `tests/unit/test_queries.py`,
    `tests/integration/{test_d46_ambient,test_d46_stimulus,test_d46_visibility}.py` (new),
    `tests/integration/test_turn_pipeline.py`
- **Evidence commit adds:** `benchmarks/results/{summary,ablations/summary}.{csv,json}` re-stamp,
  `benchmarks/results/external/ab-armB-d46{,-base}/summary.json`, `docs/engineering/AUDIT_ANSWERS.md`.
- **Untouched:** no `automation/**`, `benchmarks/harness/**`, `world/**` (blocked), `migrations/**`,
  `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md`, thesis/DOCX or
  dependency/CI change; no second worktree; no merge/push of `main`; traces not committed.

## A9 — Determinism — PASS

- **Claim:** no wall clock/RNG beyond `derive_seed`/`make_rng`; stimulus `event_id` is
  content-derived from `derive_seed(session_seed, tick, "stimulus:" + event_key)` and the ambient
  pick from `derive_seed(session_seed, tick, "ambient")`; ambient turn ids/keys deterministic;
  rendering byte-identical; deterministic e2e unchanged.
- **Tests:** `tests/unit/test_d46_stimulus.py:191`, `tests/unit/test_d46_tick.py:107,158`,
  `tests/integration/test_d46_ambient.py:99` (replay + deterministic pick),
  `tests/integration/test_d46_visibility.py:61` (byte-identical render),
  `tests/e2e/test_determinism.py` (`test_noop_loop_deterministic`, 3 passed in full run).

---

## BLOCKED — D46-T2/S2 demo fixture edit denied by gate header + sandbox

**What is blocked:** `world/demo_v1.json` needs 4–6 `ambient_beats` entries (text ≤ 120 chars,
existing location key, non-agent Polish world colour), per D46 contract S2/T2/A3 and A8's allowed
path `world/demo_v1.json (beats only)`.

**Exact failing command / evidence:**

```text
$ touch world/.d46_write_probe
touch: world/.d46_write_probe: Operation not permitted
```

- `.pi/local-sandbox.json` `filesystem.denyWrite` includes `"world"`.
- `docs/engineering/TASKS.md:60` on main says `ImplementerWrite: benchmarks/results` (no
  `world/demo_v1.json`); `automation/workflow/check-role-scope.sh:99-102` rejects `world/*` unless
  the gate header allows it.
- The required approval-queue request also failed because the sandbox does not allow writing main's
  `.runtime/approvals/`:

```text
$ node automation/workflow/approvals.mjs request --role implementer --blocking \
    --question "D46-T2/S2 requires editing world/demo_v1.json (4-6 ambient beats), but main's TASKS.md header declares only 'ImplementerWrite: benchmarks/results'..." \
    --options "extend-header-to-world-demo,architect-applies-beats,defer" --default "defer"
Error: EPERM: operation not permitted, open
'/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D46.jsonl'
```

**Exact proposed diff (not applied):**

```diff
--- a/world/demo_v1.json
+++ b/world/demo_v1.json
@@
   "items": [
     { "key": "i_noz", "name": "nóż", "kind": "weapon", "value": 2, "portable": true, "owner": "barris" },
     { "key": "i_list", "name": "list gończy", "kind": "tool", "value": 1, "portable": true, "owner": "marta" },
     { "key": "i_mieszec", "name": "mieszek z 20 grzywnami", "kind": "treasure", "value": 20, "portable": true, "owner": "barris" }
+  ],
+  "ambient_beats": [
+    { "text": "Deszcz bębni o dach karczmy, a w kominie cicho huczy ogień.", "location": "karczma" },
+    { "text": "Ktoś przestawia ciężkie ławy w kącie karczmy.", "location": "karczma" },
+    { "text": "Za oknami karczmy przechodzi wolno karawana kupiecka.", "location": "karczma" },
+    { "text": "Kupcy wołają na rynku, przekładając towary z wozów.", "location": "rynek" },
+    { "text": "Wiatr niesie po rynku zapach świeżego chleba.", "location": "rynek" },
+    { "text": "Strażnik miejski obchodzi rynek, nucąc pod nosem.", "location": "rynek" }
   ]
 }
```

(All six texts are ≤ 120 chars, contain no `"`/`|`/newline, use only existing locations
`karczma`/`rynek`, and name no roster agent.)

**Affected files:** `world/demo_v1.json` only; no code change needed (engine already reads the
fixture's beats for the demo roster and validates each beat's location). After the fixture lands,
add a fixture-content assertion (4–6 beats, locations in fixture, no roster names) to
`tests/unit/test_d46_ambient.py` and re-stamp the mock summaries + treatment provider arm so ambient
evidence is non-zero.

**Missing evidence until unblocked:**
1. `world/demo_v1.json` `ambient_beats` (4–6 beats) and A3 demo-fixture assertion.
2. Non-zero ambient-event counts in the recorded provider pair and mock re-stamp (currently both
   arms report 0 ambient events because the fixture list is empty).
3. A3 full PASS (code/unit/integration with explicit beats is green).

**Decision needed from architect:** extend the D46 `ImplementerWrite` header to include
`world/demo_v1.json` (then re-run implementer to apply the diff above), or apply the fixture diff
directly; options `extend-header-to-world-demo`, `architect-applies-beats`, `defer`.

## Open questions

None beyond the BLOCKED fixture/header decision above.

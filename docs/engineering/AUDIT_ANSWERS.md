Gate: D39
Round: D39-R1
Status: READY_FOR_AUDIT

# D39-R1 — Character: traits in context and deterministic mood/energy dynamics (T1–T4)

Implementer handoff for D39 (`docs/engineering/TASKS.md`, contract `main` @ `de43e37`; worktree
`.worktrees/d39-character-dynamics`, branch `feature/d39-character-dynamics`).

Subagents used (both with `agentScope="both"`, `confirmProjectAgents=false`):
- **impl-graph** — T2 graph/domain slice: new `domain/character.py` (pure C2 model),
  `domain/writes.py` (`character_tick` literal), `graph/writer.py` (template/guard maps + typed
  `_character_tick_params` hook), new `graph/cypher/write/T14_character_tick.cypher`, and
  `tests/unit/test_d39_character.py` / `tests/unit/test_d39_storage.py` + registry guard in
  `tests/unit/test_queries.py`.
- **impl-orchestrator** — T1/T3 orchestrator slice: `orchestrator/context_builder.py` (`traits=`
  on the AGENT line) and `orchestrator/tick_engine.py` (per-tick engine-initiated character update
  through the gatekeeper), plus `tests/unit/test_context_builder.py` (traits + budget re-check)
  and `tests/unit/test_d39_tick.py`.
Lead implementer: reviewed both diffs, added the real-Neo4j integration suite
(`tests/integration/test_d39_character.py`), updated the two pre-existing repo-backed graph-version
assertions whose expected write count intentionally grew by the D39 per-tick character commits
(`tests/integration/test_turn_pipeline.py:135`, `tests/integration/test_d35_memory.py:367`), ran
all suites/lint/mypy/audit, and re-stamped the mock benchmark summaries at the implementation
commit.

## Decisions recorded for the auditor

| Decision | Choice in the tree |
|---|---|
| **Pure model location / signature (T2)** | `src/socius_engine/domain/character.py:30-60` exports `character_tick(mood, energy, *, was_active, spoke_target_of_agent, completed_task_by_agent) -> (mood_prime, energy_prime, mood_delta)`. Zero I/O/RNG/clock; keyword-only booleans; all three returned values rounded to 4 dp with `-0.0 → 0.0`. Explicitly the T2-permitted helper (`domain/character.py`); `domain/__init__.py` was not edited. |
| **Lease/think-clock interaction (C3/C4)** | `character_tick` is in `TEMPLATE_BY_KIND`, `_VERSION_GUARDED`, `_GUARD_BY_KIND=("Agent","agent")` and **deliberately not in `_LEASE_GUARDED`** (`writer.py:61-64`): the writer’s lease path also runs L4 think-clock updates, which would advance `last_think_tick` for every ASLEEP agent every tick and disable anti-starvation. The engine still commits through `TransactionGatekeeper.commit_turn(..., turn_namespace="char", lease_owner="char-worker")`; turn key is `{session}:char:{tick}:{agent}` (`gatekeeper.py:69-75`, `:344`). |
| **`_params` range contract (T2)** | Required finite floats: `mood ∈ [-1,1]`, `energy ∈ [0,1]`, `mood_delta ∈ [-2,2]`. Missing/None → `E_SCHEMA_MISSING_FIELD`; bool/wrong type/non-finite/out of range → `E_SCHEMA_TYPE`, before any query (`writer.py:279-296,335-338`). |
| **Engine timing & snapshot (C4)** | After the S1 turn loop and before `writer.seal_tick` (`tick_engine.py:221-223`), sorted over all `self.agents` (ACTIVE and ASLEEP). Each agent reads current props/version via `repository.agent_core(agent_key)` and commits with a minimal `GraphContext` whose `lock_tokens["Agent:<key>"]` carries that current version as `expected_version`; `strict_graph_version=False` lets later per-agent commits in the same tick share the tick snapshot while per-node CAS stays exact. Mood bonus terms come only from the tick’s committed `DispatchCommand` list (`SpeakTo` target via `strip_handle`, `CompleteTask` by `command.agent_id`), never LLM payloads/observations (`tick_engine.py:372-380`). |
| **Rejections / report digest (C7)** | No `TickReport` or trace field was added; `deterministic_digest()` is unchanged. A per-agent `TurnRejected` (e.g. stale-version race) is recorded on the non-report `TickEngine.character_errors` diagnostic list and never aborts the tick (`tick_engine.py:454-455`). |
| **Baseline/other tests intentionally updated** | `tests/unit/test_context_builder.py` kael fixture now carries the fixture traits so the S1 budget truncation test is re-checked with the larger core line; `test_active_turns_commit_not_wait` counts 3 character commits/agent-tick (`+20*3`); the D35 tick test expects `gv+3` (1 S1 + 2 character commits). No activation weights/thresholds changed (C5). |
| **No provider arm** | No provider call; no model-behaviour claim. Mock summaries were re-stamped because prompt/graph content moved (A9). |

## Tree state

| Field | Value |
|---|---|
| Worktree | `.worktrees/d39-character-dynamics` (matches `TASKS.md`; `gate-root.sh --status`: Gate D39, Branch feature/d39-character-dynamics, Contains main: yes, Clean: yes) |
| Branch | `feature/d39-character-dynamics` |
| Contract / base | `main` @ `de43e37` (`git merge main` → `Already up to date`; `git merge-base --is-ancestor main HEAD` rc=0) |
| Implementation commit | `6c8de063c685232bc458215fc68ad57a401f94a4` (`D39: traits in agent context and deterministic character dynamics (T1-T4)`) |
| Mock benchmark stamp | `6c8de063c685232bc458215fc68ad57a401f94a4`, `dirty=False`, `provider=mock`, `model=scripted-inference` |
| Evidence commit | this commit (re-stamped `benchmarks/results/{summary,ablations/summary}.{csv,json}` + this file) |

---

## A1 — T1 `traits` rendering (present/absent, deterministic, budget test) — PASS

- **Claim:** `ContextBuilder._agent_line` appends `traits=<t1>,<t2>` (comma-joined, seed order)
  immediately after `gold=` only when the agent node carries a non-empty `list`/`tuple`; the AGENT
  line stays byte-identical without traits, `mood`/`energy`/`gold` formatting is unchanged, and
  re-render is byte-identical. Kael’s real seeded prompt renders `traits=lojalny,podejrzliwy`.
- **Code:** `src/socius_engine/orchestrator/context_builder.py:352-365` (traits branch `:360-364`).
- **Tests:** `tests/unit/test_context_builder.py:96`
  (`test_traits_render_after_gold_in_seed_order`), `:108`
  (`test_agent_without_traits_renders_byte_identical_to_old_line`), `:67`
  (`test_s1_budget_enforced`, fixture now includes kael traits at `:20`),
  `tests/integration/test_d39_character.py:178`
  (`test_s1_prompt_from_seeded_graph_renders_kael_traits`).
- **Command/output:**

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit/test_d39_character.py tests/unit/test_d39_storage.py tests/unit/test_d39_tick.py \
    tests/unit/test_context_builder.py tests/unit/test_queries.py -o addopts="" -q -p no:cacheprovider
86 passed in 0.08s

$ PYTHONPATH=/tmp/d38-shim D38_NEO4J_URL=bolt://localhost:7688 \
  env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/integration/test_d39_character.py -o addopts="" -q -p no:cacheprovider
7 passed in 1.17s
```

## A2 — T2 pure C2 model rules + `T14` template contract — PASS

- **Claim:** `character_tick` implements all four C2 terms and rounding/clamps: ACTIVE energy
  −0.02 floored 0, ASLEEP/+0.04 capped 1; mood `mood - 0.05*mood`, `+0.15` for SPEAK_TO target,
  `+0.15` for committed COMPLETE_TASK, clamp `[-1,1]`; `mood_delta = mood' - mood`, 4 dp. `T14`
  updates only `a.mood`, `a.energy`, `a.mood_delta`, `a.updated_tick`, bumps `a.version` under
  `WHERE a.version = $expected_version + 1`, returns a row, and writes no Event/Fact/traits.
- **Code:** `src/socius_engine/domain/character.py:13-60`;
  `src/socius_engine/graph/cypher/write/T14_character_tick.cypher:4-9`;
  `src/socius_engine/domain/writes.py:39`;
  `src/socius_engine/graph/writer.py:44,58,84,279-296,335-338`.
- **Tests:** `tests/unit/test_d39_character.py:10,18,26,42,50,58,66,79,93,105,117,133,143,150`
  (every rule, both clamp boundaries, no-event drift, 4dp, negative zero, determinism,
  keyword-only flags); `tests/unit/test_d39_storage.py:63`
  (`test_t14_template_contract`), `:77`
  (`test_t14_template_writes_no_event_fact_or_traits`), `:85`
  (`test_template_and_guard_maps_route_character_tick_to_t14`), `:93`
  (`test_write_action_kind_includes_character_tick`);
  `tests/integration/test_d39_character.py:194`
  (`test_t14_writes_expected_character_values_and_is_version_guarded` — real Neo4j write,
  version bump, no Event/Fact/traits change, stale expected_version → `Conflict(E_STALE_SNAPSHOT)`
  with graph unchanged).
- **Command/output:** unit `60 passed` in the A3 focused run below; integration `7 passed`
  (`test_t14_writes_expected_character_values_and_is_version_guarded` included).

## A3 — T2 `_params` typed refusal + registry guard — PASS

- **Claim:** `_character_tick_params` requires finite in-range numeric `mood`/`energy`/`mood_delta`
  and refuses missing/None with `TurnRejected(E_SCHEMA_MISSING_FIELD)` and bool/string/list/
  nan/inf/out-of-range with `TurnRejected(E_SCHEMA_TYPE)` before touching a transaction, never
  `ParameterMissing`; `TEMPLATE_BY_KIND`/guards route `character_tick` to T14 and the static query
  registry includes `T14_character_tick`.
- **Code:** `src/socius_engine/graph/writer.py:279-296,335-338`;
  `src/socius_engine/domain/writes.py:39`; `tests/unit/test_queries.py:27`.
- **Tests:** `tests/unit/test_d39_storage.py:100,115,124,151,160,169,177,188`;
  `tests/unit/test_queries.py:21`; `tests/integration/test_d39_character.py:194` (missing/non-finite
  through real `Writer.commit_turn` leave state/version unchanged).
- **Command/output:**

```text
$ .venv/bin/python -m pytest tests/unit/test_d39_character.py tests/unit/test_d39_storage.py \
    tests/unit/test_queries.py -o addopts="" -q -p no:cacheprovider
60 passed in 0.05s   (same files also included in the final 86-passed focused run)
```

## A4 — T3 per-tick engine path (all agents, gatekeeper commit, replay) — PASS

- **Claim:** `TickEngine.run_tick` calls `_character_updates` once per tick after S1 turns and
  before `seal_tick` for **all** agents (ACTIVE and ASLEEP, sorted), computing `character_tick`
  from fresh `agent_core` state and the tick’s committed commands, then committing one
  `character_tick` action per agent through `TransactionGatekeeper.commit_turn` with
  `turn_namespace="char"`, `lease_owner="char-worker"`, `strict_graph_version=False`, current
  agent version in `ctx.lock_tokens["Agent:<key>"]`. No `Writer._seal` or direct write, no
  per-turn/S1 write. Re-running the same tick replays every character turn key and changes
  nothing (no props/Events/audit/graph_version movement).
- **Code:** `src/socius_engine/orchestrator/tick_engine.py:50-53,221-223,349-464`;
  gatekeeper commit/namespace path `src/socius_engine/orchestrator/gatekeeper.py:272-308,344`;
  T14 `src/socius_engine/graph/cypher/write/T14_character_tick.cypher:4-9`.
- **Tests:** `tests/unit/test_d39_tick.py:245`
  (`test_character_update_commits_for_all_agents_with_c2_params_and_gatekeeper_contract` — ACTIVE
  `-0.02` / ASLEEP `+0.04`, both command terms, namespace/lease/turn key, lock-token
  `expected_version`, S1→character→seal order), `:344` (deterministic identity), `:369`
  (TurnRejected recorded, tick completes), `:392,:410,:428` (clean no-op harness paths);
  `tests/integration/test_d39_character.py:292`
  (`test_tick_updates_energy_for_active_and_asleep_agents`), `:368`
  (`test_complete_task_agent_gets_mood_bonus_from_committed_command`), `:403`
  (`test_replayed_character_turn_writes_nothing`).
- **Command/output:** full integration/concurrency `110 passed` and focused D39 integration
  `7 passed` (A6/A7 commands below). Key assertions include `kael=0.78, barris=0.59, marta=0.94`
  energy, audit keys `d39:test:char:0:{kael,barris,marta}`, `graph_version_after == 4`, and
  replay leaving `graph_version`, `_TurnAudit`, Event count and every agent prop unchanged.

## A5 — T3 `mood_delta` live in `activation_signals` + `"mood"` reason — PASS

- **Claim:** a committed `SPEAK_TO` target receives `+0.15` and the drift-adjusted delta
  (`barris`: `-0.2*0.95+0.15=-0.04`, `mood_delta=0.16`) is written to `a.mood_delta`; the existing
  `activation_signals.cypher:13` read returns it non-zero and the `ActivationPlan` for a scoring
  barris contains the `"mood"` reason. Activation weights/gate/threshold are untouched (C5).
- **Code:** `src/socius_engine/graph/cypher/write/T14_character_tick.cypher:8`;
  `src/socius_engine/graph/cypher/read/activation_signals.cypher:13`;
  `src/socius_engine/orchestrator/tick_engine.py:372-380,397-403`; `activation.py` unchanged.
- **Tests:** `tests/integration/test_d39_character.py:325`
  (`test_speak_target_mood_bonus_and_mood_activation_reason` — real Neo4j properties, real
  `repository.activation_signals(1)`, recorded `ActivationPlan.reasons["barris"]` contains
  `"mood"`); `tests/unit/test_d39_tick.py:245` (committed SPEAK_TO target term from command).
- **Command/output:** included in `tests/integration/test_d39_character.py` `7 passed` (A1/A6).

## A6 — T4 determinism (repo-backed + existing e2e) — PASS

- **Claim:** two independent repo-backed runs with the same seed over the re-seeded demo fixture
  produce identical per-agent `mood`/`energy`/`mood_delta`/`version`/`updated_tick` and identical
  `TickReport.deterministic_digest()` per tick; the existing no-repository
  `tests/e2e/test_determinism.py` stays green. No `TickReport` field was added (C7).
- **Code:** deterministic model `src/socius_engine/domain/character.py:30-60`; deterministic
  engine identity/order `src/socius_engine/orchestrator/tick_engine.py:385-452`; report digest
  untouched `src/socius_engine/domain/decision.py:324-390`.
- **Tests:** `tests/integration/test_d39_character.py:431`
  (`test_repo_backed_two_runs_have_identical_character_state_and_digest`);
  `tests/e2e/test_determinism.py` three tests unchanged.
- **Command/output:** full unit/contract/e2e run below (`614 passed`, sole pre-existing D25
  generator-string failure) includes all three e2e determinism tests; D39 integration `7 passed`
  includes the repo-backed test.

## A7 — No regression (lint/format/mypy, unit/contract/e2e, integration/concurrency, audit) — PASS

- **Claim:** lint/format/strict mypy are clean; unit/contract/e2e is green except the known
  pre-existing D25 generator-string failure; integration+concurrency are green against real Neo4j
  5.26; `make audit` is `0 fail` with only the documented worktree DOCX mtime WARN.
- **Commands/output:**

```text
$ .venv/bin/ruff check .
All checks passed!

$ .venv/bin/ruff format --check .
189 files already formatted

$ MYPY_CACHE_DIR=/tmp/d39-mypy-final .venv/bin/mypy --strict \
    src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference
Success: no issues found in 49 source files

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
1 failed, 614 passed in 3.05s
# sole failure: tests/unit/test_d25_measurement.py::test_tracked_table_is_reproducible_and_labels_indistinguishable
#   pre-existing generator-string mismatch (bench/measurement_v2.py vs benchmarks/harness/measurement_v2.py),
#   unchanged by D39.

$ PYTHONPATH=/tmp/d38-shim D38_NEO4J_URL=bolt://localhost:7688 \
  env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/integration tests/concurrency -o addopts="" -q -p no:cacheprovider
110 passed in 14.26s

$ make audit UV_CACHE_DIR=$PWD/.venv/.cache/uv RUFF_CACHE_DIR=$PWD/.venv/.cache/ruff \
    MYPY_CACHE_DIR=$PWD/.venv/.cache/mypy
audit: 0 fail, 1 warn, 6 info
WARN thesis  DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
# (before this evidence commit, so the bench stamp equalled HEAD and emitted no bench INFO row).
# After this evidence commit the same command reports `audit: 0 fail, 1 warn, 8 info` with both
# bench rows `INFO bench stamped 6c8de063...; only docs/artefacts changed since`.

$ PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tools/audit_repo.py   # in main checkout (read-only)
audit: 0 fail, 0 warn, 8 info
```

The integration/concurrency run used the same temporary out-of-repo
`PYTHONPATH=/tmp/d38-shim` sitecustomize shim as D38, routing testcontainers’
`Neo4jContainer` to a local `neo4j:5.26-community` container on sandbox-allowed port 7688
(`D38_NEO4J_URL=bolt://localhost:7688`); no repository file was changed for the shim. The main
checkout audit `0 warn` confirms the worktree DOCX WARN is the documented checkout-mtime artefact.

## A8 — Scope boundary — PASS

- **Claim:** the implementation diff touches only the D39 declared paths:
  `domain/{character,writes}.py` (new pure T2 helper + `WriteActionKind`), `graph/writer.py`,
  `graph/cypher/write/T14_character_tick.cypher`, `orchestrator/{context_builder,tick_engine}.py`,
  `tests/**`, `benchmarks/results/**` re-stamp (declared `ImplementerWrite: benchmarks/results`),
  and this `docs/engineering/AUDIT_ANSWERS.md`. No `automation/**`, `world/**`,
  `benchmarks/harness/**`, `domain/{errors,models}.py`, `orchestrator/{activation,gatekeeper}.py`,
  `TASKS.md`, `BACKLOG.md`, `README.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, thesis or DOCX edit.
- **Commands/diff (implementation commit `6c8de06`; evidence commit adds only the four summary
  files + `AUDIT_ANSWERS.md`):**

```text
$ git diff --name-status de43e37..6c8de06
M	src/socius_engine/domain/writes.py
A	src/socius_engine/domain/character.py
M	src/socius_engine/graph/writer.py
A	src/socius_engine/graph/cypher/write/T14_character_tick.cypher
M	src/socius_engine/orchestrator/context_builder.py
M	src/socius_engine/orchestrator/tick_engine.py
M	tests/integration/test_d35_memory.py
A	tests/integration/test_d39_character.py
M	tests/integration/test_turn_pipeline.py
M	tests/unit/test_context_builder.py
A	tests/unit/test_d39_character.py
A	tests/unit/test_d39_storage.py
A	tests/unit/test_d39_tick.py
M	tests/unit/test_queries.py

$ git diff --check de43e37..6c8de06
# clean (rc=0)
```

No waiver, no BLOCKED section.

## A9 — Mock re-stamp diff — PASS (re-stamped, no provider arm)

- **Claim:** the mock matrix (30 rows) and ablations (40 rows) were re-stamped at implementation
  commit `6c8de063c685232bc458215fc68ad57a401f94a4` with `dirty=False`, `provider=mock`,
  `model=scripted-inference`. Only `commit`, `wall_s` and context-size columns moved:
  - **GraphRAG (`summary` 10 rows, all `ablations` 40 rows):** `context_tokens_mean` rose by the
    new AGENT-line traits suffix (e.g. `869.7→877.1`, `978.5→985.8`; ablations include the same
    shift plus batching/activation variants), `context_tokens_max` rose correspondingly
    (`1136→1142`, `1178→1184`; ablations `1136→1142`, `1153→1159`, `1178→1184`).
  - **Vector / Full baselines (`summary` 20 rows):** tokens rose because their generic sorted
    node props now include the written `mood_delta` property (`summary` mean changes:
    `934.2→945.0`, `936.1→947.6`, `1130.7→1140.8`, `1144.4→1150.7`; max changes
    `1126→1139`, `1194→1199`).
  - **Behavioural columns unchanged on every row:** `active_turns`, `agent_ticks`,
    `activation_ratio`, `calls_per_tick`, `degraded`, `batched`, `activation_selective`,
    `structured_mode`, `notes`, `consistency_ok`, `provider`, `model`, `hardware`; keys/row
    ordering unchanged. `benchmarks/results/external/**` and `measurement-v2.json` untouched.
- **Commands:** `PYTHONPATH=/tmp/d38-shim D38_NEO4J_URL=bolt://localhost:7688 .venv/bin/socius
  bench --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 --out
  benchmarks/results` and `... socius bench --scenarios demo --configs graphrag --seeds
  1,2,3,4,5 --horizons 50,200 --ablations activation,batching,grammar --out
  benchmarks/results/ablations` (mock provider; local Neo4j 5.26 via the temporary shim; no repo
  file modified during the run).
- **Diff check (`old` = HEAD `6c8de06~1`, `new` = `6c8de06`):**

```text
== summary rows 30 30
keys equal True
commit 30 all rows: 21382ca516d2a0ed60819c3e89fe2df32b7e0217 -> 6c8de063c685232bc458215fc68ad57a401f94a4
dirty ['False']  provider/model unchanged (mock/scripted-inference)
context_tokens_mean 30 changed: graphrag 869.7->877.1 / 978.5->985.8 (10 rows),
  vector/full 934.2->945.0, 936.1->947.6, 1130.7->1140.8, 1144.4->1150.7 (20 rows)
context_tokens_max  25 changed: 1136->1142, 1178->1184, 1126->1139, 1194->1199
other deterministic columns changed: none (only wall_s + commit)
== ablations rows 40 40
keys equal True
commit 40 all rows: 21382ca5... -> 6c8de063c685232bc458215fc68ad57a401f94a4
dirty ['False']
context_tokens_mean 40 changed (e.g. 869.7->877.1, 870.7->878.0, 875.4->881.9, 962.8->969.4)
context_tokens_max  40 changed (1136->1142, 1153->1159, 1178->1184)
other deterministic columns changed: none (only wall_s + commit)
```

No provider arm was run; no new model-behaviour claim.

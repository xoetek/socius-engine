Gate: D38
Round: D38-R1
Status: READY_FOR_AUDIT

# D38-R1 — Relationship dynamics and System 2 long-term memory (T1–T6)

Implementer handoff for D38 (`docs/engineering/TASKS.md`, contract `main` @ `8e9ac0a`; worktree
`.worktrees/d38-relationship-dynamics`, branch `feature/d38-relationship-dynamics`).

Subagents used (both with `agentScope="both"`, `confirmProjectAgents=false`):
- **impl-graph** — T2/T4 graph/domain edits: `domain/decision.py` (`RelationshipDelta.affinity_delta`),
  `graph/writer.py` (`change_relation` required-param/self-loop guard and optional binds),
  `graph/cypher/write/T8_change_relation.cypher` (`last_reason`, comment accuracy), and
  `tests/unit/test_d38_graph.py`.
- **impl-orchestrator** — T1/T2/T3/T5 orchestrator edits: `orchestrator/synthesizer.py`
  (context-aware kind dispatch, `RELATIONSHIP_DELTA` payload validation → `change_relation`, typed
  refusals and refusal accounting), `orchestrator/context_builder.py` (outgoing `KNOWS` prop
  rendering), and `tests/unit/test_d38_s2.py` / `tests/unit/test_d38_render.py`.
Lead implementer: reviewed/amended the combined diff (including the render contract's `a:<key>`
target on outgoing prop lines while keeping every bare `KRAW` line byte-identical), wrote the real-
Neo4j integration tests (`tests/integration/test_d38_relationships.py`), reconciled the architecture
note, ran all suites/lint/mypy/audit, and re-stamped the mock benchmark artefacts at the clean
implementation commit.

## Decisions recorded for the auditor

| Decision | Choice in the tree |
|---|---|
| **Refusal code mapping (T3/R4)** | `TASK_CREATION`, `GLOBAL_EVENT`, any unknown kind, and `scope=="WORLD"` → `TurnRejected(ErrorCode.E_UNSUPPORTED_KIND)`; `TRUTH_FACT` → `E_TRUTH_FACT_FORBIDDEN`; `proposal.agent_id` set and `!= agent_key` → `E_REF_UNKNOWN_AGENT`. All are raised before a decision/turn is constructed or committed. |
| **T2 payload validation codes** | Missing/None required field (`target_key`, `trust_delta`, `affinity_delta`, `reason`) → `E_SCHEMA_MISSING_FIELD`; wrong type / bool / non-finite / out-of-`[-1,1]` delta / reason >400 chars / empty target → `E_SCHEMA_TYPE`; unknown, out-of-slice or non-`Agent` target → `E_REF_UNKNOWN_AGENT`; self target → `E_SELF_TARGET` (C03). `reason` is required at the S2 layer; the writer keeps it optional/None so the unchanged conflict-suite `trust_delta` scenario stays green. |
| **Rendering target form** | `ContextBuilder._edge_line` leaves **every bare line byte-identical** (`KRAW src|type|target`, raw keys) when props are absent or the edge is not the asking agent's outgoing `KNOWS`. When appending props to an outgoing `KNOWS`, the target Agent is rendered as `a:<key>` and props are appended `trust=<v>|aff=<v>` in fixed order, matching the contract's seeded line `KRAW kael|KNOWS|a:barris|trust=0.3|aff=0.4`. Incoming `KNOWS` from another agent stays bare (no `trust`/`aff`). Formatting trims trailing zeros deterministically (`0.3`, `0.4`, float noise `0.30000000000000004` → `0.3`). Applies to S1/S2 builds via the same renderer. |
| **T8 reason + no `expected_version`** | T8 persists `r.last_reason = $reason`, keeps clamps trust `[-1,1]` / affinity `[0,1]`, `version+1`, `last_interaction_tick`, `valid_to_tick=NULL`, and emits **no Event**. No `expected_version` guard is added: trust/affinity deltas commute (`trust+Δ1+Δ2`), so applying them serially cannot lose an update; the conflict-suite `trust_delta` scenario pins this (`0.3+0.1+0.1=0.5`). |
| **Architecture note reconciliation** | `docs/engineering/architecture/part1-data-layer.md:375` now describes T8's actual contract (commutable clamped `SET`, `last_reason`, `version+1`, self-loop refused, `_TurnAudit` idempotency, no Event, no `expected_version` guard) instead of the unimplemented event key/version conflict. |
| **Reflecting agent (R4)** | Unchanged: `TickEngine` still spawns S2 for `agents[0]` (`tick_engine.py:244`, signature pinned by `tests/unit/test_tick_engine.py:36`); the S2 dispatch refuses `scope=="WORLD"` and a mismatched `agent_id`, and accepts unset/equal `agent_id`. `tick_engine.py` needed no edit. |
| **No provider arm** | No provider call; no model-behaviour claim. Mock benchmark summaries were re-stamped because the S1 prompt token counts moved (see A9). |

## Tree state

| Field | Value |
|---|---|
| Worktree | `.worktrees/d38-relationship-dynamics` |
| Branch | `feature/d38-relationship-dynamics` |
| Contract / base | `main` @ `8e9ac0a` (`Contains main: yes`; `git merge-base --is-ancestor main HEAD` rc=0) |
| Implementation commit | `21382ca516d2a0ed60819c3e89fe2df32b7e0217` (`D38: S2 relationship dynamics, T8 hardening and relation rendering (T1-T6)`) |
| Mock benchmark stamp | `21382ca516d2a0ed60819c3e89fe2df32b7e0217`, `dirty=False`, `provider=mock`, `model=scripted-inference` |
| Evidence commit | this commit (re-stamped `benchmarks/results/{summary,ablations/summary}.{csv,json}` + this file) |

---

## A1 — T1 dispatch by kind (`REFLECTION` unchanged; no collapse) — PASS

- **Claim:** `validated_actions_for(proposal, *, ctx, agent_key)` dispatches by kind:
  `REFLECTION → reflect` byte-identically; `RELATIONSHIP_DELTA → change_relation`;
  `TASK_CREATION`/`GLOBAL_EVENT` → typed refusal; nothing silently becomes `reflect`. The committed
  S2 turn uses the validated action list (`T8` for a delta), and the trace/observability records the
  real proposal kind.
- **Code:** `src/socius_engine/orchestrator/synthesizer.py:231-237` (dispatch before turn construct;
  refusal counted/returns before commit), `:254-261` (gatekeeper gets the dispatched `actions`),
  `:279-285` (`last_committed` keeps `kind=<actual>`), `:388-421` (`validated_actions_for`).
- **Tests:** `tests/unit/test_d38_s2.py:93` (`test_reflection_action_is_byte_identical`), `:101`
  (`test_relationship_delta_maps_to_change_relation_not_reflect`), `:128`
  (`test_task_creation_and_global_event_are_refused_typed`), `:398`
  (`test_valid_relationship_delta_commits_change_relation`), `:430`
  (`test_replayed_relationship_delta_is_not_counted_committed`),
  `tests/integration/test_d38_relationships.py:142`
  (`test_s2_relationship_delta_changes_knows_edge_and_replays_noop`).
- **Command/output:**

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit/test_d38_graph.py tests/unit/test_d38_render.py tests/unit/test_d38_s2.py \
    -o addopts="" -q -p no:cacheprovider
107 passed in 0.09s

$ PYTHONPATH=/tmp/d38-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/integration/test_d38_relationships.py -o addopts="" -q -p no:cacheprovider
17 passed in 2.17s
```

## A2 — T2 `RELATIONSHIP_DELTA` end-to-end (edge values, clamp, `last_reason`, replay idempotent) — PASS

- **Claim:** a valid S2 `RELATIONSHIP_DELTA` payload `{target_key, trust_delta, affinity_delta,
  reason}` maps to one `change_relation` action and T8 changes `KNOWS.trust`/`affinity`
  deterministically and clamped (`trust` 0.3→0.55, `affinity` 0.4→0.6), sets `last_reason`, bumps
  `version`, emits no Event, and the same S2 turn key replays as a no-op (no second write, replay
  counted, not committed). `affinity_delta` is also added to the `RelationshipDelta` model.
- **Code:** `src/socius_engine/orchestrator/synthesizer.py:348-420` (payload parsing/validation →
  `ValidatedAction(kind="change_relation", params={...})`),
  `src/socius_engine/graph/cypher/write/T8_change_relation.cypher:1-14` (clamped `SET` + `last_reason`
  + `version+1`, no Event / no `expected_version`), `src/socius_engine/domain/decision.py:116-125`
  (`RelationshipDelta.affinity_delta`).
- **Tests:** `tests/integration/test_d38_relationships.py:142`
  (`test_s2_relationship_delta_changes_knows_edge_and_replays_noop`), `:190`
  (`test_s2_relationship_delta_clamps_to_bounds`), `tests/unit/test_d38_graph.py:56`
  (`test_t8_template_persists_reason_and_keeps_commutable_semantics`), `:207`
  (`test_relationship_delta_accepts_affinity_delta_and_existing_fields`).
- **Command/output:** integration run above (`17 passed`); the end-to-end test asserts
  `trust==0.55`, `affinity==0.6`, `last_reason`, `version==2`, `_TurnAudit` +1, Event count
  unchanged, `graph_version +1`, then replay leaves all of them unchanged.

## A3 — T2 guards (unknown/out-of-slice/self target, out-of-range delta; graph unchanged; no MERGE pair) — PASS

- **Claim:** `target_key` must be a different `Agent` in the S2 snapshot (`ctx`); missing/invalid
  fields and non-finite/out-of-`[-1,1]` deltas are typed refusals. Refusals happen before commit, so
  nothing is written, `graph_version`/`_TurnAudit`/`KNOWS` are unchanged, and an unknown/absent
  target never MERGE-creates a `KNOWS` pair.
- **Code:** `src/socius_engine/orchestrator/synthesizer.py:348-385` (delta/reason/target guards),
  `:404-420` (target check before action build), `:233-237` (refusal before commit).
- **Tests:** `tests/unit/test_d38_s2.py:165,176,201,221,240,249,258,269,278,287` (all payload/target
  guard cases), `tests/integration/test_d38_relationships.py:245`
  (`test_relationship_delta_guard_refusals_leave_graph_unchanged`: ghost, unlinked existing Agent
  `outsider`, self `kael`, non-Agent `f_seed_debt`, `trust_delta=1.5`, `affinity_delta=-1.5`), `:266`
  (`test_unknown_target_never_merges_a_knows_pair`: `KNOWS` count unchanged and no kael→ghost edge).
- **Command/output:** integration run above (`17 passed`; all six parametrized guard cases pass).

## A4 — T3 explicit refusals (`TASK_CREATION`, `GLOBAL_EVENT`, `scope=WORLD`, mismatched `agent_id`) counted and never committed — PASS

- **Claim:** each unsupported kind/scope/mismatched-agent proposal returns a typed code, increments
  `rejected`/`rejection_reasons` (and `TickReport.system2_rejected`), writes nothing, and is never
  recorded as committed. `scope=AGENT` with unset or equal `agent_id` stays accepted.
- **Code:** `src/socius_engine/orchestrator/synthesizer.py:231-237` (typed refusal path),
  `:262-264` (typed gatekeeper `TurnRejected` recorded with its own code), `:392-403` (scope/kinds).
  Reconciliation: `tests/unit/test_rejection_diagnostics.py:251-269` still holds (all kind tokens
  remain in `S2_CONTRACT_HINT`, so no expectation change was required).
- **Tests:** `tests/unit/test_d38_s2.py:128,134,140,147,155,373,386,450`
  (`test_task_creation_and_global_event_are_refused_typed`, `test_truth_fact_is_refused_typed`,
  `test_world_scope_is_refused_typed`, `test_mismatched_agent_id_is_refused_typed`,
  `test_unset_or_equal_agent_id_is_accepted`, `test_run_refusal_writes_nothing_and_counts`,
  `test_gatekeeper_turn_rejected_records_typed_code`,
  `test_tick_report_counts_refusal_and_never_claims_it_committed`),
  `tests/integration/test_d38_relationships.py:302`
  (`test_explicit_s2_refusals_write_nothing_and_are_counted`: TASK_CREATION, GLOBAL_EVENT,
  REFLECTION/WORLD, RELATIONSHIP_DELTA/WORLD, REFLECTION/agent_id=barris,
  RELATIONSHIP_DELTA/agent_id=barris).
- **Command/output:** unit/integration runs above; report test asserts
  `system2_rejected==1`, `system2_rejection_reasons=={"E_UNSUPPORTED_KIND": 1}`,
  `system2_committed==0`, `system2_last_committed is None`.

## A5 — T4 `T8`/`_params` hardening and C03 — PASS

- **Claim:** `_params` binds `trust_delta`/`affinity_delta`/`reason` (and validates them before any
  query runs), raising typed `TurnRejected` rather than Neo4j `ParameterMissing`; self-loop
  `target_key == agent_key` is refused at both the S2 dispatch and writer level with `E_SELF_TARGET`
  (C03); `reason` ≤400 is persisted as `last_reason`; no `expected_version` guard is added because
  deltas commute (see decision table); the conflict-suite `trust_delta` scenario remains green.
  `docs/engineering/architecture/part1-data-layer.md:375` is reconciled with the tree.
- **Code:** `src/socius_engine/graph/writer.py:242-271` (`_change_relation_params`),
  `:285-309` (optional binds + guard before query), `:59-80` (`change_relation` lease-guarded, not
  version/CAS guarded), `src/socius_engine/graph/cypher/write/T8_change_relation.cypher:1-14`,
  `docs/engineering/architecture/part1-data-layer.md:375`.
- **Tests:** `tests/unit/test_d38_graph.py:56,71,81,90,112,120,136,145,158,175,182,193` (required
  param/missing/None/invalid delta, self-loop before write, template map/no version guard, params
  normalisation), `tests/concurrency/test_conflict_suite.py::test_race_scenario[trust_delta]`
  (passed in the full integration+concurrency run below).
- **Command/output:**

```text
$ PYTHONPATH=/tmp/d38-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/integration tests/concurrency -o addopts="" -q -p no:cacheprovider
103 passed in 21.14s
```

## A6 — T5 prompt rendering (`trust=`/`aff=` outgoing only, bare incoming, deterministic) — PASS

- **Claim:** `ContextBuilder._edge_line` appends `trust=<v>` then `aff=<v>` only on an outgoing
  `KNOWS` edge (`edge.source == agent_key`) whose prop is present; incoming `KNOWS` from another
  agent and bare edges stay untouched. The seeded kael→barris edge renders
  `KRAW kael|KNOWS|a:barris|trust=0.3|aff=0.4` in kael's prompt; barris's prompt shows the incoming
  edge bare (`KRAW kael|KNOWS|barris`); re-render is byte-identical with the same `prompt_hash`.
  `tests/unit/test_context_builder.py:268` stays green.
- **Code:** `src/socius_engine/orchestrator/context_builder.py:469-498` (`_edge_line`),
  `:175-176` (agent key + node labels passed from `build`), `:46-54` (`_format_relation_value`).
- **Tests:** `tests/unit/test_d38_render.py:50,66,78,92,117,126,141,155,171` (exact outgoing line,
  raw seeded key target `a:barris`, float-noise trimming, incoming bare both directions, empty-props
  bare line, single prop, deterministic hash, non-KNOWS bare, S2 same renderer),
  `tests/integration/test_d38_relationships.py:323`
  (`test_s1_prompt_renders_outgoing_knows_props_and_incoming_stays_bare` over real seeded Neo4j).
- **Command/output:** unit (`107 passed` in 0.09s) and integration (`17 passed`) runs above.

## A7 — T6 regression (S1 never changes `KNOWS`) + no regression — PASS

- **Claim:** no S1 action mapping writes `KNOWS`; an S1 turn sequence covering speak, give (interact),
  TAKE/get (interact), BEGIN_TASK, COMPLETE_TASK, MOVE_TO and WAIT leaves `KNOWS.trust`/`affinity`/
  `version` and the edge count unchanged, and no mapped S1 action is `change_relation`. Lint/format/
  mypy are clean; unit/contract/e2e has only the pre-existing D25 generator-string failure; full
  integration/concurrency is green against real Neo4j 5.26; `make audit` is 0 fail.
- **Code:** S1 mapping `src/socius_engine/orchestrator/gatekeeper.py` unchanged (no `KNOWS` write
  path); `src/socius_engine/orchestrator/synthesizer.py:404-420` is the only new `change_relation`
  producer (S2).
- **Tests:** `tests/integration/test_d38_relationships.py:365`
  (`test_s1_actions_never_change_knows`), plus full suites below.
- **Commands/output:**

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e \
    -o addopts="" -q -p no:cacheprovider
1 failed, 557 passed in 3.28s
# sole failure: tests/unit/test_d25_measurement.py::test_tracked_table_is_reproducible_and_labels_indistinguishable
#   pre-existing generator-string mismatch (bench/measurement_v2.py vs benchmarks/harness/measurement_v2.py),
#   already recorded in the Round-75/76 audits; untouched by D38.

$ PYTHONPATH=/tmp/d38-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/integration tests/concurrency -o addopts="" -q -p no:cacheprovider
103 passed in 21.14s

$ .venv/bin/python -m ruff check .
All checks passed!

$ .venv/bin/python -m ruff format --check .
184 files already formatted

$ MYPY_CACHE_DIR=/tmp/d38-mypy-final2 .venv/bin/python -m mypy --strict \
    src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference
Success: no issues found in 48 source files

$ make audit UV_CACHE_DIR=$PWD/.venv/.cache/uv RUFF_CACHE_DIR=$PWD/.venv/.cache/ruff MYPY_CACHE_DIR=$PWD/.venv/.cache/mypy
audit: 0 fail, 1 warn, 6 info
WARN thesis  DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
# before the evidence commit (benchmark stamp == HEAD 21382ca, so no bench INFO row yet). The WARN is the
# documented checkout-mtime artefact (TD-010); on main the same check reports 0 fail / 0 warn.
# After this evidence commit, the stamp 21382ca is an ancestor and `make audit` reports 0 fail, 1 warn,
# 8 info with both bench rows "stamped 21382ca...; only docs/artefacts changed since".
```

The integration/concurrency run used a temporary out-of-repo `sitecustomize` shim
(`PYTHONPATH=/tmp/d38-shim`) mapping `testcontainers.neo4j.Neo4jContainer` to a local
`neo4j:5.26-community` container on the sandbox-allowed loopback port 7688 (the direct
testcontainers Reaper/random-port path is blocked by this sandbox's loopback rule with
`PermissionError: [Errno 1] Operation not permitted`, the same environment limitation recorded in
D35/D36/D41). No repository file was changed for the shim.

## A8 — Scope boundary — PASS

- **Claim:** the code/test diff touches only the declared D38 paths:
  `domain/decision.py` (the allowed `affinity_delta` model change), `graph/writer.py`,
  `graph/cypher/write/T8_change_relation.cypher`, `orchestrator/{synthesizer,context_builder}.py`,
  `tests/**`, the reconciled `docs/engineering/architecture/part1-data-layer.md:375`,
  `benchmarks/results/**` re-stamp, and this `docs/engineering/AUDIT_ANSWERS.md`. No `automation/**`,
  `world/**`, `benchmarks/harness/**`, `domain/errors.py`, `orchestrator/{tick_engine,gatekeeper,
  validators}.py`, `TASKS.md`, `BACKLOG.md`, `README.md`, `AUDIT_REPORT.md`, thesis or DOCX change.
  `ImplementerWrite: benchmarks/results` is declared in the active gate header.
- **Commands:**

```text
$ git diff --name-status 8e9ac0a..21382ca
M  docs/engineering/architecture/part1-data-layer.md
M  src/socius_engine/domain/decision.py
M  src/socius_engine/graph/cypher/write/T8_change_relation.cypher
M  src/socius_engine/graph/writer.py
M  src/socius_engine/orchestrator/context_builder.py
M  src/socius_engine/orchestrator/synthesizer.py
A  tests/integration/test_d38_relationships.py
A  tests/unit/test_d38_graph.py
A  tests/unit/test_d38_render.py
A  tests/unit/test_d38_s2.py
# plus the evidence commit: docs/engineering/AUDIT_ANSWERS.md and the four mock benchmark summary files
$ git diff --check 8e9ac0a..21382ca
# clean
```

No waiver, no blocked section.

## A9 — Mock re-stamp diff — PASS (re-stamped, no provider arm)

- **Claim:** the mock matrix (30 rows) and ablations (40 rows) were re-stamped at implementation
  commit `21382ca516d2a0ed60819c3e89fe2df32b7e0217` with `dirty=False`, `provider=mock`,
  `model=scripted-inference`. Only `context_tokens_mean` moved, on the graphrag rows that render the
  new outgoing `KNOWS` line (e.g. `864.9→869.7`, `973.7→978.5`; ablations include the same shift and
  batching variants). `context_tokens_max`, every behavioural/deterministic column
  (`active_turns`, `agent_ticks`, `activation_ratio`, `calls_per_tick`, `degraded`, `batched`,
  `activation_selective`, `structured_mode`, `notes`, `consistency_ok`, provider/model/hardware) and
  all keys/row ordering are unchanged; only `commit`, `wall_s` and the intended graphrag context
  token columns changed. `benchmarks/results/external/**` and `measurement-v2.json` are untouched.
- **Commands:** `PYTHONPATH=/tmp/d38-shim .venv/bin/socius bench --scenarios demo --configs
  graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 --out benchmarks/results` and
  `PYTHONPATH=/tmp/d38-shim .venv/bin/socius bench --scenarios demo --configs graphrag --seeds
  1,2,3,4,5 --horizons 50,200 --ablations activation,batching,grammar --out
  benchmarks/results/ablations` (mock provider; local Neo4j 5.26 via the temporary shim; no repo
  file modified during the run).
- **Diff check (`old` = HEAD `d7b4ff2…`, `new` = `21382ca…`):**

```text
== benchmarks/results/summary.csv rows 30 30
keys equal True
commit 30 all rows: d7b4ff26... -> 21382ca516d2a0ed60819c3e89fe2df32b7e0217
context_tokens_mean 10 changed: 864.9->869.7, 973.7->978.5 (graphrag rows only)
context_tokens_max  0 changed
other deterministic columns changed: none (only wall_s + commit)
commit values ['21382ca516d2a0ed60819c3e89fe2df32b7e0217'] dirty ['False']

== benchmarks/results/ablations/summary.csv rows 40 40
keys equal True
commit 40 all rows: d7b4ff26... -> 21382ca516d2a0ed60819c3e89fe2df32b7e0217
context_tokens_mean 40 changed (graphrag rows only; e.g. 864.9->869.7, 873.6->875.4, 961.1->962.8)
context_tokens_max  0 changed
other deterministic columns changed: none (only wall_s + commit)
commit values ['21382ca516d2a0ed60819c3e89fe2df32b7e0217'] dirty ['False']
```

No provider arm was run; no new model-behaviour claim.

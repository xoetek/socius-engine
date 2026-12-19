Gate: D36
Round: D36-R1
Status: READY_FOR_AUDIT

# D36-R1 — Knowledge isolation and tick correctness

Implementer handoff for D36 (`docs/engineering/TASKS.md`, contract `main` @ `5ce55bb`,
worktree `.worktrees/d36-knowledge-isolation`, branch `feature/d36-knowledge-isolation`).

Subagents used (all with `agentScope="both"`):
- **impl-graph** — D36-T3 (`graph/cypher/read/ego_vis_d{1,2,3}.cypher`, `tests/unit/test_queries.py`,
  `tests/integration/test_d36_location.py`).
- **impl-orchestrator** — D36-T1/T2/T4/T5/T6 (`orchestrator/{context_builder,activation,tick_engine,synthesizer,turn}.py`
  and their unit tests).
- **impl-tooling** — workflow-only `git merge main --no-edit` (no file edits).
Lead implementer: reviewed/amended the combined diff, added the T4 integration test and T6
adapter-to-prompt test, fixed the legacy `test_x2_closeout` truth-split expectation, re-stamped the
mock benchmarks and wrote this evidence.

## Tree state

| Field | Value |
|---|---|
| Worktree | `.worktrees/d36-knowledge-isolation` |
| Branch | `feature/d36-knowledge-isolation` |
| Contract | `main` @ `5ce55bb` (`Gate: D36`, `ImplementerWrite: benchmarks/results`) |
| Contains `main` | yes (`git merge main` fast-forwarded to `5ce55bb`; `git merge-base --is-ancestor main HEAD` rc=0) |
| Implementation commit | `4e96f3f` (`D36: knowledge isolation and tick correctness (T1-T6)`) |
| Mock benchmark stamp | `4e96f3f85b9b2008118c5e90ad4c1957de71ff8f`, `dirty=False` |
| Evidence commit | this commit (adds re-stamped `benchmarks/results/{summary,ablations/summary}.{csv,json}` and this file) |

## A1 — T1 renderer fails closed — PASS

- **Claim:** `_authorised`/`_admission_map` returns an empty authorised set when the root agent is
  absent from the slice; KRAW edge lines, hop depth and the location line use only edges whose two
  endpoints are in the authorised set, so a withheld node key cannot appear in the rendered raw text.
- **Code:** `src/socius_engine/orchestrator/context_builder.py:190-192` (missing root -> `{}`),
  `:103-110` (authorised node keys and endpoint-filtered edges), `:165` (edge lines from filtered
  edges), `:349-382` (location line over filtered edges).
- **Tests:** `tests/unit/test_context_builder.py:227`
  (`test_missing_root_fails_closed_no_node_lines`), `:254`
  (`test_edge_to_withheld_node_never_appears_in_raw_text`). The `SECRET` node and its edge key are
  asserted absent from `built.text`, not just from node lines.
- **Command/output:**

```text
$ .venv/bin/python -m pytest tests/unit/test_context_builder.py -o addopts="" -q -p no:cacheprovider
...
83 passed in 0.37s   # combined D36 unit/determinism run below
```

## A2 — T2 PRAWDA/PRZEKONANIA by belief admission + provenance — PASS

- **Claim:** a Fact renders under `PRZEKONANIA` only when its sole admission reason is a root
  `KNOWS_ABOUT`/`PERCEIVED` edge with `learned_tick <= tick`; `PUBLIC`, `owner_id == agent_key` and
  `LOCATION` admissions render under `PRAWDA`. `fact.truth` is no longer consulted for the split.
  `_prov` keeps `vis=|src=|t=` order, appends `learn=<learned_tick>|via=<KNOWS_ABOUT|PERCEIVED>`
  for belief admission, and otherwise appends `via=PUBLIC|OWNER|GROUP|self`.
- **Choice recorded:** T2's via enumeration has no `LOCATION` token, so a LOCATION-admitted node
  uses `via=PUBLIC` while retaining `vis=LOCATION`; no other prompt-contract text changed.
- **Code:** `src/socius_engine/orchestrator/context_builder.py:205-236` (deterministic belief edge
  selection and admission map), `:132-134` (section choice), `:314-340` (`_via_label`, `_prov`).
- **Tests:** `tests/unit/test_context_builder.py:340`
  (`test_believed_secret_fact_is_przekonanie_with_belief_provenance`), `:365`
  (`test_missing_learned_tick_is_zero_and_edge_choice_is_deterministic`), `:385`
  (`test_fact_sections_follow_admission_not_truth`), `:84` updated provenance assertion;
  `tests/unit/test_x2_closeout.py:320-328` updated for a believed `SECRET` fact and the legend.
  Byte determinism: `tests/unit/test_context_builder.py:79` and `:340` (`again.text == built.text`).
- **Command/output:** same 83-passed run; targeted
  `test_believed_secret_fact_is_przekonanie_with_belief_provenance` / `test_render_is_deterministic`
  passed (`5 passed in 0.06s` together with the e2e determinism tests below).

## A3 — T3 LOCATION scope in the Cypher visibility filter — PASS

- **Claim:** every ego query admits a `visibility='LOCATION'` node iff the root agent has a
  tick-valid `LOCATED_IN` edge to a `Location` whose `key` equals the node's `location_key`.
  `LOCATION` is exclusive: it is not admitted through `$allowed_visibility` or a belief edge when
  off-location (even though the test facts carry root `KNOWS_ABOUT` edges). The Fact and Event
  guards allow on-location `LOCATION` nodes. `turn.py` still uses `allowed_visibility=("PUBLIC",)`;
  no group_keys plumbing changed.
- **Code:** `graph/cypher/read/ego_vis_d1.cypher:12-19`, `ego_vis_d2.cypher:9-16,31-38`,
  `ego_vis_d3.cypher:9-16,31-38,53-60`; `orchestrator/context_builder.py:195-226` mirrors the
  location admission in the defence-in-depth renderer so on-location LOCATION nodes actually render.
- **Tests:** `tests/unit/test_queries.py:61` (`test_ego_queries_scope_location_at_every_hop`);
  integration against real Neo4j 5.26: `tests/integration/test_d36_location.py:143`
  (`test_location_scope_admits_on_location_and_rejects_off_location`), `:159`
  (`test_moving_agent_hides_old_location_and_renders_only_new_location`), `:176`
  (`test_location_validity_boundary_switches_at_the_matching_tick`), `:192`
  (`test_missing_located_in_hides_every_location_scoped_node`), `:203`
  (`test_hop2_location_scope_is_enforced_on_the_second_hop`). The prompt assertions check both the
  on-location Fact/Item keys in `ContextBuilder` text and the absence of every hidden key.
- **Command/output:**

```text
$ PYTHONPATH=/tmp/d36-shim .venv/bin/python -m pytest tests/integration/test_d36_location.py \
    tests/integration/test_d36_s2_acl.py -o addopts="" -q -p no:cacheprovider
6 passed in 1.20s
```

(`/tmp/d36-shim` is a temporary out-of-repo `sitecustomize` mapping testcontainers' `Neo4jContainer`
to a local `neo4j:5.26-community` container at loopback port 7688; the direct testcontainers Reaper
is blocked by this sandbox's loopback rule with `PermissionError: [Errno 1] Operation not permitted`,
the same limitation recorded in D41. No repository file was changed.)

## A4 — T4 S2 snapshot never wider than the reflecting agent — PASS

- **Claim:** `MemorySynthesizer.run` retrieves with the reflecting agent's ACL:
  `allowed_visibility=("PUBLIC",)`, `group_keys=()`, dropping the old
  `["PUBLIC","LOCATION","GROUP"]` widening. (`group_keys` is explicitly empty because the tree has
  no group-membership source and S1 `TurnRunner` passes the same; the S2 slice is therefore a
  subset of the S1 slice.) When the model cites no `evidence_keys`, the proposal carries **empty
  evidence**; there is no backfill to snapshot Fact/Event keys. This keeps
  `validate_system2_proposal`'s contract (empty tuple is valid).
- **Code:** `src/socius_engine/orchestrator/synthesizer.py:186-193` (ACL), `:217-223` (no backfill;
  `validate_system2_proposal(raw, evidence_keys=claimed)`).
- **Tests:** `tests/unit/test_synthesizer.py:227`
  (`test_s2_retrieves_with_agent_acl_and_no_group_or_location_widening`), `:259`
  (`test_uncited_proposal_carries_empty_evidence_not_the_whole_snapshot`), existing cited-evidence
  tests `:183,:196,:208`; integration `tests/integration/test_d36_s2_acl.py:65`
  (`test_s2_slice_is_subset_of_reflecting_agent_slice`), which creates an on-location and an
  off-location LOCATION fact for kael and asserts the S2 node keys are a subset of the S1 slice,
  the on-location node is present, and the off-location node is absent from both.
- **Command/output:** unit synthesis tests in the 83-passed run; integration 6-passed run above.

## A5 — T5 a signal read error fails closed — PASS

- **Claim:** when a repository is attached and `activation_signals(tick)` raises, `_signals` records
  the error in `signal_errors` and returns `None`; `run_tick` uses
  `ActivationScheduler.fail_closed_plan` (empty active tuple, all agents deferred ASLEEP, reason
  `signal_read_error`), producing zero turns. `repository is None` still returns `{}` and takes the
  documented default all-ACTIVE harness plan.
- **Code:** `src/socius_engine/orchestrator/tick_engine.py:320-334`,
  `:136-142`; `src/socius_engine/orchestrator/activation.py:145-164` (`fail_closed_plan`).
- **Tests:** `tests/unit/test_d36_tick.py:124`
  (`test_repository_none_keeps_harness_default_all_active`), `:137`
  (`test_signal_read_error_fails_closed_to_zero_turns`); existing
  `tests/e2e/test_determinism.py:45` and `tests/unit/test_activation.py:33-37` remain green.
- **Command/output:** both tests in the 83-passed run below.

## A6 — T6 real activation state + stimulus reaches the prompt — PASS

- **Claim (state):** `TickEngine.run_tick` persists `self._states = dict(plan.state)` every tick.
  In the signals-present branch the scheduler sets `ACTIVE` for selected agents and `ASLEEP` for
  every deferred agent, so the ASLEEP gate engages on the next tick; the anti-starvation deadline
  still forces the agent awake. The `_turn` ROUTINE branch is preserved and is reached through
  `run_tick` with an `ActivationPlan` carrying ROUTINE state (covered by a test).
- **Claim (stimulus):** adapter rows carry `summary` into `ObservationEvent.payload["summary"]`,
  normalised `target_ids`, and `location_id`; each row is built/ingested inside a per-row `try` so
  an absent/empty `agent_id` or malformed row never aborts `run_tick`. The tick's frozen events
  are passed to `TurnRunner.prepare/run`; only observations where the agent is actor or target are
  merged into that agent's `ZDARZENIA` lines with their summary.
- **Code:** `src/socius_engine/orchestrator/activation.py:126-130` (deferred -> ASLEEP),
  `src/socius_engine/orchestrator/tick_engine.py:142` (state persistence), `:32-52,104-132`
  (target normalisation + per-row guarded ingest with summary/targets/location),
  `:158,313` (frozen events to prepare/run); `src/socius_engine/orchestrator/turn.py:507-540`
  (observe filter + `obs:` event rows) and `:749-758` (`run(..., observations=)`).
- **Tests:** `tests/unit/test_d36_tick.py:155`
  (`test_deferred_agent_is_asleep_and_wakes_at_silence_deadline`), `:184`
  (`test_routine_branch_is_reachable_through_run_tick`), `:201`
  (`test_adapter_ingestion_carries_stimulus_and_targets_and_skips_malformed`), `:243`
  (`test_tick_engine_passes_frozen_observations_to_serial_run`), `:323`
  (`test_observation_reaches_involved_agent_prompt_only`), `:444`
  (`test_adapter_row_summary_reaches_woken_agent_prompt_not_uninvolved`).
- **Command/output:**

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
  tests/unit/test_context_builder.py tests/unit/test_synthesizer.py tests/unit/test_d36_tick.py \
  tests/unit/test_queries.py tests/unit/test_activation.py tests/unit/test_activation_signals.py \
  tests/unit/test_x2_closeout.py tests/e2e/test_determinism.py -o addopts="" -q -p no:cacheprovider
83 passed in 0.37s
```

## A7 — No regression — PASS (one known pre-existing D25 failure excluded)

```text
$ .venv/bin/ruff check .
All checks passed!
$ .venv/bin/ruff format --check .
176 files already formatted
$ .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference
Success: no issues found in 48 source files
```

Unit / contract / e2e (`LLM_API_KEY`/`LLM_SYSTEM2_API_KEY` unset to avoid the real main `.env`):

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
1 failed, 426 passed in 2.91s
FAILED tests/unit/test_d25_measurement.py::test_tracked_table_is_reproducible_and_labels_indistinguishable
```

The sole failure is the known pre-existing D25 generator-string mismatch
(`bench/measurement_v2.py` vs `benchmarks/harness/measurement_v2.py`), reproduced on `main` in the
D41 audit (Round 71) and unchanged by this branch (no `benchmarks/harness/**` change).

Integration / concurrency against real Neo4j 5.26 (same temporary loopback shim as A3):

```text
$ PYTHONPATH=/tmp/d36-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration tests/concurrency -o addopts="" -q -p no:cacheprovider
74 passed in 13.99s
```

`make audit` from the worktree:

```text
$ make audit UV_CACHE_DIR=/tmp/d36-uv RUFF_CACHE_DIR=/tmp/d36-ruff MYPY_CACHE_DIR=/tmp/d36-mypy
audit: 0 fail, 1 warn, 9 info
WARN thesis DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
INFO bench stamped 4e96f3f85b9b2008118c5e90ad4c1957de71ff8f; only docs/artefacts changed since benchmarks/results/summary.csv
INFO bench stamped 4e96f3f85b9b2008118c5e90ad4c1957de71ff8f; only docs/artefacts changed since benchmarks/results/ablations/summary.csv
```

The WARN is the documented TD-010 DOCX checkout-mtime artefact; confirmed on `main`:
`audit: 0 fail, 0 warn, 9 info`.

## A8 — Scope boundary + mock re-stamp — PASS

- **Scope:** only the allowed source paths changed since `main`: `graph/cypher/read/ego_vis_d{1,2,3}.cypher`,
  `orchestrator/{context_builder,activation,tick_engine,synthesizer,turn}.py`, plus tests. No
  `benchmarks/harness/**`, `automation/**`, `world/**`, `domain/**`, `graph/queries.py`,
  `docs/thesis/**`, DOCX, `TASKS.md`, `BACKLOG.md`, `README.md`, `AUDIT_REPORT.md` edit.
  `git diff --name-status 5ce55bb..4e96f3f` lists exactly those 8 source files and 7 test files.
- **Prompt/contract text:** only the T2 provenance fields (`learn=`, `via=`) and the T6 stimulus
  `ZDARZENIA` lines were added; no `SYSTEM_PROMPT` / `_structured_hint` / action-contract text
  changed (`turn.py` diff touches only observation plumbing).
- **Mock re-stamp:** ran `make bench bench-ablations` at clean `4e96f3f` with the same temporary
  loopback shim (no provider calls). Both summaries stamp `4e96f3f...`, `dirty=False`, 70 rows.
  Field diff versus the previous D41 stamp (`7b50ab3`):
  - `benchmarks/results/summary.json` (30 rows): `commit` 30, `wall_s` 30, plus intended
    `context_tokens_mean`/`context_tokens_max` on the 10 `graphrag` rows (732.9→763.3 mean,
    886→913 max); no other field changed.
  - `benchmarks/results/ablations/summary.json` (40 rows): `commit` 40, `wall_s` 39, plus intended
    `context_tokens_mean`/`context_tokens_max` on all 40 `graphrag` rows; no other field changed.
  The context-token delta is the intended D36 provenance (`via=`/`learn=`) and stimulus-summary
  prompt change; activation counts and all other metrics are identical to the old stamp.

## A9 — Determinism — PASS

- **Claim:** `tests/e2e/test_determinism.py` is green and the same seed produces identical
  `deterministic_digest()` values across two runs; `ContextBuilder` rendering is byte-identical
  across two builds of the same snapshot (`prompt_hash` stable).
- **Tests:** `tests/e2e/test_determinism.py:30` (`test_noop_loop_deterministic`), `:34`, `:38`;
  `tests/unit/test_context_builder.py:79`, `:340`.
- **Command/output:**

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
  tests/e2e/test_determinism.py \
  tests/unit/test_context_builder.py::test_believed_secret_fact_is_przekonanie_with_belief_provenance \
  tests/unit/test_context_builder.py::test_render_is_deterministic \
  -o addopts="" -q -p no:cacheprovider
5 passed in 0.06s
```

## Open questions

None.

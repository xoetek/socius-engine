Gate: D35
Round: D35-R1
Status: READY_FOR_AUDIT

# D35-R1 — Subjective memory: belief/perception write surface and witness-scoped speech

Implementer handoff for D35 (`docs/engineering/TASKS.md`, contract `main` merged into the feature
branch @ `f7d1d2e`, worktree `.worktrees/d35-subjective-memory`, branch
`feature/d35-subjective-memory`).

Subagents used (both with `agentScope="both"`, `confirmProjectAgents=false`):
- **impl-graph** — D35-T1/T2/T3 in `domain/{actions,errors,writes,invariants}.py`,
  `graph/writer.py`, `graph/cypher/{write,read}/**` and their unit tests.
- **impl-orchestrator** — D35-T1/T2/T3/T4 in `orchestrator/{gatekeeper,validators,turn}.py` and the
  new unit/integration tests.
Lead implementer: reviewed the combined diff, fixed the multi-action same-node optimistic-version
accounting in `Writer._params` (found by the orchestrator integration run: `WAIT + knows_about` and
two proposals in one turn each bump `Agent.version`), ran all test suites/lint/mypy/audit, re-stamped
the mock benchmark summaries at the implementation commit, and wrote this evidence.

## Decisions recorded for the auditor

| Decision | Choice in the tree |
|---|---|
| **D1 witness edge type** | `PARTICIPATED_IN {role: 'witness'}` (not `PERCEIVED`), alongside the speaker's `role:'actor'` and the named target's `role:'listener'`; `OCCURRED_AT` links the Event to the speaker's open Location at `$tick`. |
| **C1 `assert_fact`** | Kept declared in `WriteActionKind` but removed from the producer surface: no `TEMPLATE_BY_KIND` entry, `T3_assert_fact.cypher` deleted. Any template-less kind (including `assert_fact`, `promote_fact`, `retract_fact`, `create_task`) is refused with `TurnRejected(ErrorCode.E_UNSUPPORTED_KIND)` in `Writer._apply` before `_params`; the gatekeeper's residual fallback raises the same typed error. |
| **A1 proposal mapping** | `BELIEF`/`OBSERVATION` + `predicate=="KNOWS_ABOUT"` + target in snapshot + `evidence_event_id` naming an `Event`/`Fact` in snapshot → `ValidatedAction(kind="knows_about")`; `stance="believe"` for `BELIEF`, `"observation"` for `OBSERVATION`; `source="llm"`; `confidence` from the proposal. |
| **A1 refusal codes** | `TRUTH_FACT` → `E_TRUTH_FACT_FORBIDDEN`; kind other than `BELIEF`/`OBSERVATION` → `E_UNSUPPORTED_KIND`; predicate other than `KNOWS_ABOUT` → `E_PREDICATE_NOT_ALLOWED`; unknown target / absent-or-unknown `evidence_event_id` / evidence not `Event|Fact` → `E_REF_UNKNOWN_NODE`. Each is a repairable `SemanticValidator` failure in the TurnRunner attempt loop **and** a typed `TurnRejected` in `to_validated_actions`; never dropped. |
| **B1 `evidence_event_id`** | `MemoryProposal.evidence_event_id: NonEmpty | None` — a graph key string (`f_…`/`e_…`), validated against the snapshot; the S1 schema no longer emits a UUID format. |
| **D36 precedence kept** | `PUBLIC` admission still wins over a root belief edge in `ContextBuilder._admission_map`; a PUBLIC fact renders as `PRAWDA`/`via=PUBLIC` even with a `KNOWS_ABOUT` edge, while non-public belief-admitted facts render under `PRZEKONANIA` with `learn=<tick>|via=KNOWS_ABOUT`. Documented here and pinned by the T4 test. |

## Tree state

| Field | Value |
|---|---|
| Worktree | `.worktrees/d35-subjective-memory` |
| Branch | `feature/d35-subjective-memory` |
| Contract | `main` merged into branch; `git merge-base --is-ancestor main HEAD` rc=0 (HEAD before evidence commit `d7b4ff2`) |
| Implementation commit | `d7b4ff26ca29de98ad7a5fc33786ad685e0dc092` (`D35: belief writes and witness-scoped speech (T1-T4)`) |
| Mock benchmark stamp | `d7b4ff26ca29de98ad7a5fc33786ad685e0dc092`, `dirty=False` |
| Evidence commit | this commit (adds re-stamped `benchmarks/results/{summary,ablations/summary}.{csv,json}` and this file) |

## A1 — T1 belief write (edge committed, idempotent, `learned_tick`) — PASS

- **Claim:** a valid `memory_proposals` entry is no longer dropped: the gatekeeper maps it to a
  `knows_about` action and the new static template `T13_knows_about.cypher` MERGEs
  `(Agent)-[r:KNOWS_ABOUT]->(target)` with `learned_tick=$tick`, `source`, `confidence`, `stance`,
  `valid_from_tick` (on create), `version=1`, and creates no Fact or Event. Re-proposing keeps one
  edge.
- **Code:** `src/socius_engine/orchestrator/gatekeeper.py:86-112` (`to_validated_actions` appends
  one `knows_about` action per valid proposal), `src/socius_engine/domain/writes.py:23-27`
  (`knows_about` kind), `src/socius_engine/graph/writer.py:31-79` (template/guard registration),
  `src/socius_engine/graph/cypher/write/T13_knows_about.cypher:1-15` (belief-only MERGE template).
  `src/socius_engine/graph/queries.py:39-47` loads every `cypher/write/*.cypher` file, so
  `T13_knows_about` is registered without a hand-written list.
  `src/socius_engine/graph/writer.py:273-290` advances `expected_version` for later actions in one
  turn that guard the same `(label, key)` so a base action + proposal(s) commit atomically.
- **Tests:** `tests/unit/test_d35_graph.py:26` (`test_writer_template_map_reflects_d35`), `:37`
  (`test_t13_is_belief_only`), `tests/unit/test_d35_memory.py:198`
  (`test_belief_and_observation_map_to_knows_about`), `:221`
  (`test_multiple_proposals_preserve_order`), `tests/integration/test_d35_memory.py:176`
  (`test_belief_write_end_to_end_and_t13_is_belief_only`), `:226`
  (`test_reproposing_the_same_belief_is_idempotent`). The integration test asserts the committed
  props `learned_tick=3`, `source=llm`, `confidence=0.8`, `stance=believe`, `valid_from_tick=3`,
  `version=1`, a direct `Writer` commit of only `knows_about` leaves Fact and Event counts
  unchanged, C11/C13 are clean after sealing the tick, and re-proposal at tick 2 keeps one edge.
- **Command/output:** see A6 integration run (`12 passed` for the D35 integration files; `86 passed`
  for all integration+concurrency).

## A2 — T1 refusals and `evidence_event_id` graph-key contract (B1) — PASS

- **Claim:** every non-mappable proposal is refused with a typed error before any write; the refusal
  is visible in the attempt loop/telemetry; `TRUTH_FACT` stays refused on S1 (typed
  `E_TRUTH_FACT_FORBIDDEN`) and S2 (`synthesizer.py:80-81` unchanged); `evidence_event_id` accepts a
  graph key string validated against the snapshot (`Event`/`Fact`) and refuses unknown/absent keys,
  including the exact D41 payload shape `not-a-uuid`.
- **Code:** `src/socius_engine/domain/actions.py:100-115` (`evidence_event_id: NonEmpty | None`),
  `src/socius_engine/orchestrator/validators.py:44-102` (`memory_proposal_rejection`, all typed
  rules + pointers), `:326-348` (`SemanticValidator` rejects inside the attempt loop),
  `:228-249` (`GrammarValidator` maps S1 `TRUTH_FACT` schema refusal to `E_TRUTH_FACT_FORBIDDEN`),
  `src/socius_engine/orchestrator/gatekeeper.py:95-99` (typed `TurnRejected` at commit),
  `src/socius_engine/orchestrator/turn.py:744-747` (json_object-only hint names `memory_proposals`
  and graph-key `evidence_event_id`, not UUID).
- **Tests:** `tests/unit/test_d35_memory.py:129`
  (`test_schema_accepts_graph_key_and_has_no_uuid_format` — schema has no UUID format, `f_seed_debt`
  accepted, `not-a-uuid` refused `E_REF_UNKNOWN_NODE` at
  `/memory_proposals/0/evidence_event_id`), `:154` (`test_known_graph_key_passes_grammar_and_semantic`),
  `:162` (`test_unknown_evidence_graph_key_is_refused_typed`), `:177`
  (`test_grammar_truth_fact_proposal_is_typed_forbidden`), `:241`
  (`test_invalid_proposal_is_refused_by_validator_and_gatekeeper` — `FEELS_ABOUT`, unknown target,
  absent evidence, non-Fact/Event evidence), `:260`
  (`test_truth_fact_proposal_is_refused_even_when_schema_bypassed`), `:337`
  (`test_json_object_hint_mentions_memory_proposals_and_graph_key`);
  `tests/integration/test_d35_memory.py:269`
  (`test_refused_proposal_does_not_write_and_degrades_cleanly` — all four cases leave graph_version
  and edge/fact counts unchanged, report carries the typed code), `:321`
  (`test_tick_engine_commits_both_agents_when_one_proposal_is_refused` — the tick still commits both
  agents and the other agent's turn is not degraded).
- **Command/output:** unit run below (`96 passed` focused; full unit+contract+e2e `450 passed`,
  only pre-existing D25 failure); D35 integration `12 passed`.

## A3 — T2 witness scoping and tightened Event gate — PASS

- **Claim:** `T2_speak` snapshots the speaker (`actor`), named target (`listener`), and every
  tick-valid co-located other agent (`PARTICIPATED_IN {role: 'witness'}`), excluding duplicates,
  plus `OCCURRED_AT` to the speaker's open Location. `ego_vis_d{1,2,3}` admit an `Event` only when
  `n.tick <= $tick AND EXISTS { MATCH (root)-[:PARTICIPATED_IN|PERCEIVED]->(n) }` — plain
  visibility and `LOCATION` bypasses for Events are removed at every hop. `recent_events.cypher` is
  unchanged and remains participant-scoped.
- **Code:** `src/socius_engine/graph/cypher/write/T2_speak.cypher:1-38`; Event gates at
  `src/socius_engine/graph/cypher/read/ego_vis_d1.cypher:25-26`,
  `ego_vis_d2.cypher:21-22,42-43`, `ego_vis_d3.cypher:21-22,42-43,63-64`.
- **Tests:** `tests/unit/test_queries.py:81`
  (`test_ego_queries_tighten_event_gate_at_every_hop` — each hop requires
  `PARTICIPATED_IN|PERCEIVED`, contains no `$allowed_visibility`/`LOCATION` in the Event guard, and
  the old visibility bypass is absent), `tests/unit/test_d35_graph.py:46`
  (`test_t2_records_witnesses_and_location`);
  `tests/integration/test_d35_witness.py:173` (`test_witness_snapshot_and_visibility_scope` — kael
  speaks to barris in karczma with marta present and dorian absent: roles kael=actor, barris=listener,
  marta=witness, dorian absent, `OCCURRED_AT`=karczma; barris and marta retrieve/render the utterance
  in `ZDARZENIA`, dorian cannot), `:213`
  (`test_non_witness_reaching_the_location_cannot_see_the_event` — dorian moves into karczma and has
  a real depth-2 graph path to the PUBLIC Event, yet the Event is absent from his slice and prompt and
  no witness edge was added), `:243`
  (`test_moving_away_and_back_does_not_change_the_witness_snapshot` — marta leaving/returning keeps
  her witness edge; dorian moving in/out never gains one).
- **Command/output:** full integration+concurrency `86 passed in 18.76s` against Neo4j 5.26
  (see A6).

## A4 — T3 `assert_fact` typed refusal and docstring/invariant reconciliation — PASS

- **Claim:** `assert_fact` cannot write: `T3_assert_fact.cypher` is deleted, no template/lease/guard
  mapping exists, and any template-less action kind raises typed `TurnRejected(E_UNSUPPORTED_KIND)`
  in `Writer._apply` before `_params`; the gatekeeper's residual fallback also raises typed
  `TurnRejected(E_UNSUPPORTED_KIND)` instead of `NotImplementedError`. No Fact with
  `origin='llm_claim'` can be created through the product path. Stale gatekeeper/writer/invariant
  docstrings are reconciled.
- **Code:** `src/socius_engine/domain/errors.py:59` (`E_UNSUPPORTED_KIND`),
  `src/socius_engine/graph/writer.py:210-216` (typed refusal before `_params`; `assert_fact` absent
  from `TEMPLATE_BY_KIND` at `:31-43` and from `_LEASE_GUARDED` at `:59-67`),
  `src/socius_engine/orchestrator/gatekeeper.py:1-11` (updated docstring), `:202-204` (typed
  fallback), `src/socius_engine/domain/invariants.py:29-36` (INV-02), `:109-116` (INV-15);
  `T3_assert_fact.cypher` deleted.
- **Tests:** `tests/unit/test_d35_graph.py:55` (`test_invariants_reconciled_with_tree`), `:72`
  (`test_validated_action_knows_about_and_refused_assert_fact`), `tests/unit/test_d35_memory.py:292`
  (`test_unmapped_action_falls_back_to_typed_unsupported_kind`), `:315`
  (`test_assert_fact_is_refused_before_params` — `_params` monkeypatched to fail if reached),
  `tests/integration/test_d35_memory.py:374`
  (`test_assert_fact_is_refused_typed_and_never_binds_params` — real Writer raises
  `TurnRejected(E_UNSUPPORTED_KIND)`, not `ParameterMissing`, and `origin='llm_claim'` count is 0),
  `tests/unit/test_queries.py:21` (`T3_assert_fact` absent from loaded write queries).
- **Command/output:** focused unit `96 passed`; D35 integration `12 passed`.

## A5 — T4 belief write visible to the asking agent (renderer end-to-end) — PASS

- **Claim:** after a T1 `KNOWS_ABOUT` commit, the next turn's rendered prompt shows a non-public
  target under `PRZEKONANIA` with `learn=<tick>|via=KNOWS_ABOUT`; a `PUBLIC` fact still renders
  under `PRAWDA` with `vis=PUBLIC` and `via=PUBLIC` (no `learn=`), keeping D36 precedence. Rendering
  is byte-deterministic.
- **Code:** `src/socius_engine/orchestrator/context_builder.py` (D36 admission/provenance unchanged;
  `_admission_map` PUBLIC branch at `:227-229` before belief at `:233-236`, `_prov` `:338-340`),
  `src/socius_engine/graph/cypher/write/T13_knows_about.cypher:10-13` (stamps `learned_tick=$tick`).
- **Tests:** `tests/integration/test_d35_memory.py:433`
  (`test_belief_renders_under_przekonania_and_public_fact_stays_prawda`) — two-turn `TurnRunner`
  run: tick 1 commits beliefs to `f_d35_secret` (`SECRET`, pre-existing belief edge `learned_tick=0`)
  and `f_seed_debt` (`PUBLIC`); tick 2 `prepare("kael", 2)` asserts the `PRZEKONANIA` line
  `FAKT f_d35_secret|…learn=1|via=KNOWS_ABOUT`, the `PRAWDA` line `FAKT f_seed_debt|…vis=PUBLIC…`
  with `via=PUBLIC` and no `learn=`, and two renders produce identical text and prompt hash. Removing
  the write leaves `learn=0` (fails); removing the renderer link removes `PRZEKONANIA`/`learn=`
  (fails). Unit provenance coverage remains green in `tests/unit/test_context_builder.py:340-415` and
  `tests/unit/test_x2_closeout.py`.
- **Command/output:** integration run below (`12 passed`, includes this test); determinism unit/e2e
  `21 passed in 0.07s` (`tests/e2e/test_determinism.py`, `tests/unit/test_context_builder.py`).

## A6 — No regression — PASS

- **Claim:** lint/format/mypy clean; unit/contract/e2e green except the known pre-existing D25
  generator-string failure; integration+concurrency green against real Neo4j 5.26 (86 passed);
  `make audit` 0 fail, 1 WARN (DOCX checkout mtime artefact; confirmed same check clean on `main`).
- **Commands/output (in this worktree @ `d7b4ff2` before the evidence commit unless noted):**

```text
$ .venv/bin/python -m ruff check .
All checks passed!

$ .venv/bin/python -m ruff format --check .
180 files already formatted

$ MYPY_CACHE_DIR=/tmp/d35-mypy .venv/bin/python -m mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference
Success: no issues found in 48 source files

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
1 failed, 450 passed in 2.88s
# sole failure: tests/unit/test_d25_measurement.py::test_tracked_table_is_reproducible_and_labels_indistinguishable
#   pre-existing generator-string mismatch (bench/measurement_v2.py vs benchmarks/harness/measurement_v2.py),
#   same as recorded in the D36/cleanup-D36 audits; unrelated to D35.

$ # integration/concurrency: sandbox blocks testcontainers' random loopback port, so a temporary
$ # (reverted, not in the diff) conftest fixture pointed the seeded fixture at the local
$ # neo4j:5.26-community compose service on bolt://localhost:7687 (password testpass).
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration tests/concurrency -o addopts="" -q -p no:cacheprovider
86 passed in 18.76s
# includes tests/integration/test_d35_memory.py (9) + tests/integration/test_d35_witness.py (3) = 12 passed

$ .venv/bin/python tools/audit_repo.py
audit: 0 fail, 1 warn, 6 info
WARN thesis             DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
# (the worktree DOCX-mtime WARN is a checkout artefact; on `main` the same command reports 0 fail, 0 warn)
```

After this evidence commit, `make audit` reports the same 0 fail / 1 DOCX checkout WARN and both
benchmark rows as valid (`stamped d7b4ff2…; only docs/artefacts changed since`, src/tests unchanged).

## A7 — Scope boundary — PASS

- **Claim:** the diff touches only the declared D35 paths: `domain/{actions,errors,writes,invariants}.py`,
  `orchestrator/{gatekeeper,validators,turn}.py`, `graph/writer.py`, `graph/cypher/{write,read}/**`
  (new `T13_knows_about.cypher`, deleted `T3_assert_fact.cypher`), `tests/**`,
  `benchmarks/results/{summary,ablations/summary}.{csv,json}`, and this
  `docs/engineering/AUDIT_ANSWERS.md`. No `automation/**`, `world/**`, `benchmarks/harness/**`,
  `domain/decision.py`, `orchestrator/context_builder.py`, `TASKS.md`, `BACKLOG.md`, `README.md`,
  `AUDIT_REPORT.md`, thesis or DOCX change. `graph/queries.py` needed no edit because it auto-loads
  all `.cypher` files (`queries.py:39-47`), pinned by `tests/unit/test_queries.py:21`.
- **Commands:**

```text
$ git diff --name-status f7d1d2e..d7b4ff2
M  src/socius_engine/domain/actions.py
M  src/socius_engine/domain/errors.py
M  src/socius_engine/domain/invariants.py
M  src/socius_engine/domain/writes.py
M  src/socius_engine/graph/cypher/read/ego_vis_d1.cypher
M  src/socius_engine/graph/cypher/read/ego_vis_d2.cypher
M  src/socius_engine/graph/cypher/read/ego_vis_d3.cypher
M  src/socius_engine/graph/cypher/write/T2_speak.cypher
D  src/socius_engine/graph/cypher/write/T3_assert_fact.cypher
M  src/socius_engine/graph/writer.py
M  src/socius_engine/orchestrator/gatekeeper.py
M  src/socius_engine/orchestrator/turn.py
M  src/socius_engine/orchestrator/validators.py
A  src/socius_engine/graph/cypher/write/T13_knows_about.cypher
M  tests/unit/test_decision.py
M  tests/unit/test_queries.py
A  tests/unit/test_d35_graph.py
A  tests/unit/test_d35_memory.py
A  tests/integration/test_d35_memory.py
A  tests/integration/test_d35_witness.py
# plus the evidence commit: docs/engineering/AUDIT_ANSWERS.md and the 4 mock benchmark summary files
```

No waiver, no blocked section.

## A8 — Determinism — PASS

- **Claim:** `tests/e2e/test_determinism.py` remains green; the T4 prompt re-render produces
  byte-identical text and the same `prompt_hash` across two `prepare()` calls at the same tick.
- **Tests:** `tests/e2e/test_determinism.py` (`test_noop_loop_deterministic`,
  `test_different_seed_differs`, `test_trace_is_valid_jsonl_with_ten_ticks`),
  `tests/integration/test_d35_memory.py:463-466` (byte-identical re-render assertions),
  `tests/unit/test_context_builder.py:79,178,340,361` (deterministic render/hash).
- **Command/output:**

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/e2e/test_determinism.py tests/unit/test_context_builder.py -o addopts="" -q -p no:cacheprovider
21 passed in 0.07s
```

## A9 — Mock re-stamp diff — PASS (re-stamped, no provider arm)

- **Claim:** the mock benchmark matrix and ablations were re-stamped at implementation commit
  `d7b4ff2` with `dirty=False` (`provider=mock`, `model=scripted-inference`, 30 + 40 rows). The
  prompt content changed only because dialogue Events now carry `OCCURRED_AT`/witness edges in the
  graphrag slice, so `context_tokens_mean/max` moved for graphrag rows; every deterministic
  behavioural column (`active_turns`, `agent_ticks`, `activation_ratio`, `calls_per_tick`,
  `degraded`, `batched`, `activation_selective`, `structured_mode`, `consistency_ok`, provider/model)
  is byte-identical to the previous stamp. No provider arm was run; no new model-behaviour claim.
- **Command:** `socius bench --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5
  --horizons 50,200 --out benchmarks/results` and `socius bench --scenarios demo --configs graphrag
  --seeds 1,2,3,4,5 --horizons 50,200 --ablations activation,batching,grammar --out
  benchmarks/results/ablations` (mock provider; local Neo4j 5.26 compose via a temporary `PYTHONPATH`
  shim for testcontainers' blocked loopback port; no repo file modified during the run).
- **Diff check (`old` = `4e96f3f`, `new` = `d7b4ff2`):**

```text
== benchmarks/results/summary.csv rows 30 30
commit 30 all rows: 4e96f3f... -> d7b4ff26ca29de98ad7a5fc33786ad685e0dc092
wall_s 30 changed (timing only)
context_tokens_mean 10 changed: 763.3->864.9, 850.9->973.7 (graphrag rows only)
context_tokens_max  10 changed: 913->1136, 938->1178 (graphrag rows only)
non-intended diffs: [] count 0
== benchmarks/results/ablations/summary.csv rows 40 40
commit 40 all rows: 4e96f3f... -> d7b4ff2...
wall_s 40 changed (timing only)
context_tokens_mean 40 changed (graphrag rows only)
context_tokens_max  40 changed (graphrag rows only)
non-intended diffs: [] count 0
```

`benchmarks/results/external/**` and `benchmarks/results/measurement-v2.json` are untouched.

## Open questions

None. No gate-policy blocker; `TRUTH_FACT`/`assert_fact` refusals, graph-key evidence, witness
scoping, and PUBLIC precedence are implemented and pinned by tests.

# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; D36 accepted and merged; cleanup-D36 merged; D35 accepted and merged; cleanup-D35 merged; D38 accepted and merged; cleanup-D38 merged; no active gate.** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **D36** (knowledge isolation and tick correctness) merged `6832a01` (Round 73 PASS, audited `687fa06`, branch tip `9af936d`); **cleanup-D36** merged `a02cc5c` (Round 74 PASS, docs-only, benchmark-neutral; TD-034/TD-035/TD-036 candidates); **D35** (subjective memory: belief/perception write surface + witness-scoped speech) merged `cf39936` (Round 75 PASS, audited `7d7497c`, branch tip `0941dda`); **cleanup-D35** merged `df286de` (Round 76 PASS, docs-only, benchmark-neutral; TD-037 candidate, TD-030/TD-033 refreshed); **D38** (relationship dynamics + System 2 long-term memory) merged `ff357ee` (Round 77 PASS, audited `2272eb5`, branch tip `80c251b`); **cleanup-D38** merged `7c1308e` (Round 78 PASS, docs-only, benchmark-neutral; TD-038/TD-039/TD-040 candidates, TD-031/TD-034/TD-036 refreshed); **no active gate** (architect decisions R1–R7 under the owner's standing delegation; **D39 → D37** follow in order, then one quick provider run). Post-merge CI on the D30 baseline was run `50533279616` 10/10 green on `aac3206`; post-merge CI for D41 (`e3b646e`), cleanup-D41 (`06bdf2e`) and the D36 opening commits was **green 10/10** (audit, concurrency, integration, lint, shellcheck, typecheck, unit, workflow-scripts macos/ubuntu/windows) — owner-supplied job list on 2026-12-19; the Actions run id was not captured in the architect sandbox. Post-merge CI for D36 (`6832a01`), cleanup-D36 (`a02cc5c`) and the housekeeping commits was also **green** (owner report 2026-12-19: "CI all passed"). Earlier closed gates (M4–M9, X1/X2, D16, D20, D21, D23, D25, D27–D29, D31–D33 and their cleanups) are recorded in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) and the gate-history index below. Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

**Owner standing delegation (2026-12-19):** the owner granted the architect standing permission to close the remaining slide-truth roadmap gates (D35 → D38 → D39 → D37, plus each gate's cleanup) autonomously — record the human merge approval citing this delegation, merge/push after `merge-gate --require-human-approval`, and when opening a new roadmap gate choose the architect's recommended option. **Stop and wait for the owner** on anything unexpected: an auditor FAIL/PARTIAL that needs a scope change, a `BLOCKED` handoff needing a waiver/defer/revert, a merge conflict, a gate outside the recorded roadmap, a new owner decision not covered by the recorded recommended options, or a missing-evidence situation.

**Post-roadmap provider check (owner decision 2026-12-19, reaffirmed):** when **D37 and cleanup-D37** close, the next action is **one quick provider run** — a fresh recorded pair on a clean tree (`deepseek-flash`, 80 ticks, seed 42, resolved model id captured, `dirty=false`), an observability check of the gates just shipped, **not** a gate claim (single seed, single provider). Record the pair in `BACKLOG.md` § D17 and in the D37 merge record; do **not** close the roadmap without it.

---

## Slide-truth roadmap (owner decision, 2026-12-19 — top priority)

The owner asked that the claims made on the project slides ("czym ma być / po co / jak działa") become
**true in the tree**, not just designed. The 2026-12-19 source survey ([`SRC_SURVEY.md`](SRC_SURVEY.md))
identified the gaps and they are split into six ordered gates. **One gate is active at a time**; each
feature gate is followed by its cleanup gate; nothing after the active gate is authorized until the
architect promotes it into this file. Briefs for the queued gates live in
[`BACKLOG.md`](BACKLOG.md) § "Slide-truth roadmap".

| Order | Gate | Slide claim it makes true | Brief |
|---|---|---|---|
| 1 | **D34** (merged `749f5ee`; cleanup-D34 merged `9d1067c`) | Slajd 3.5 — System 2 asynchronously tidies memory | S2's commit is real and honestly counted (was a silent no-op: turn-id collision with S1) |
| 2 | **D36** (merged `6832a01`; cleanup-D36 merged `a02cc5c`) | Slajd 2.3 — agent knows only what it saw/heard; Slajd 3.1 — only stimulated agents wake (reworded per D42/B-a: stimulated agents wake first; a silence ceiling guarantees liveness) | knowledge-isolation correctness (fail-closed renderer, belief provenance, `LOCATION` scope, S2 ACL parity) + activation/stimulus correctness |
| 3 | **D35** (merged `cf39936`; cleanup-D35 merged `df286de`) | Slajd 1.3 — subjective memory: facts vs beliefs, mistakes, lies, gossip | belief write surface (`memory_proposals` → `KNOWS_ABOUT`), `evidence_event_id` as graph key, witness-scoped `SPEAK_TO`, explicit `assert_fact` refusal |
| 4 | **D38** (merged `ff357ee`; cleanup-D38 merged `7c1308e`) | Slajd 3.5 — System 2 updates long-term relations; Slajd 1.2 — relations matter | S2 kind dispatch (`RELATIONSHIP_DELTA` → `change_relation`), `T8` hardening, explicit refusals for `TASK_CREATION`/`GLOBAL_EVENT`, relations rendered in the S1 prompt |
| 5 | D39 | Slajd 1.2 — personalities, needs, relations drive decisions | `traits` in the agent context + deterministic needs/mood/energy dynamics |
| 6 | D37 | Slajd 2.4 — computational scalability | product-CLI batching parity, loadable `gen-world`, benchmark honesty, test-gap closure |


**Owner decision (2026-12-19):** **D41** (decision-contract robustness — fix the measured degradation classes from the
2026-12-19 probe, with a fresh recorded provider pair) ran **before** the six roadmap gates below; D41 (`e3b646e`) and
cleanup-D41 (`06bdf2e`) are closed and archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). The roadmap
continues in the recorded order (D36 → D35 → D38 → D39 → D37); D41 follow-ups and one slide-wording decision are parked in
[`BACKLOG.md`](BACKLOG.md) (§ D41-a, § D42).
**Known wording exception (not code):** the slide's "Event Sourcing" is not what the tree does — it
records an event log plus deterministic replay from the recorded trace, and state is a mutable
versioned graph, not a fold of events. Recommended: reword the slide to "dziennik zdarzeń +
deterministyczny replay". Optional **D40** in `BACKLOG.md` if proper event sourcing is ever wanted.

---

Gate: cleanup-D38 (merged)
Worktree: none — merged at `7c1308e` and removed
Branch: chore/d38
Contract root: main (this file and BACKLOG.md)
Evidence root: main (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md; the chore worktree was removed after merge)
Lifecycle: merged
Merge commit: 7c1308e
Closed: 2026-12-20 — cleanup-D38 accepted and merged; no active gate
ImplementerWrite: —
Baseline: main `7c1308e` (D38 `ff357ee` + cleanup-D38 `7c1308e` merged; D35 `cf39936` + cleanup-D35 `df286de` merged; survey 2026-12-20 @ `243624d`)



---

# D38 (active) — Relationship dynamics and System 2 long-term memory

**Decisions (architect, 2026-12-20, under the owner's standing delegation — recorded explicitly, not
silent):** D38 is slide-truth roadmap position 4 (Slajd 3.5 "System 2 updates long-term relations";
Slajd 1.2 "relations matter"). **R1 delta transport** — a `RELATIONSHIP_DELTA` proposal carries its
data in `System2Proposal.payload` (`decision.py:403`, already validated, ≤16 keys) as
`{target_key, trust_delta, affinity_delta, reason}`; deltas must be finite numbers in `[-1, 1]`
(out-of-range refused typed), the resulting edge values stay clamped by `T8` (trust `[-1,1]`,
affinity `[0,1]`). **R2 dispatch** — `validated_actions_for` becomes context-aware
(`(proposal, *, ctx, agent_key)`) and dispatches by kind with **no silent collapse**: `REFLECTION →
reflect` (unchanged), `RELATIONSHIP_DELTA → change_relation{...}`, `TASK_CREATION` and `GLOBAL_EVENT` →
**explicit typed refusal** (`E_UNSUPPORTED_KIND`, never `reflect`). **R3 target guard** —
`target_key` must be an `Agent` **in the S2 snapshot** and must differ from the reflecting agent
(C03); otherwise refused typed, never committed and never MERGE-created. **R4 reflecting agent** —
S2 keeps reflecting on `agents[0]` (documented in the contract, signature unchanged:
`tests/unit/test_tick_engine.py:36`), and a proposal whose `scope == "WORLD"` or whose `agent_id`
names a different agent is **refused typed** (no world snapshot exists). **R5 S1 relations** —
relations change **only** through S2 in D38 (no S1 verb writes `KNOWS`); a regression test pins that
S1 never alters `KNOWS`. **R6 rendering** — the S1 prompt renders `trust=`/`affinity=` **only for
outgoing `KNOWS` edges** (those authored by the asking agent, `edge.source == agent_key`) and only
when the prop is present, appended to the existing `KRAW src|type|target` line (bare line unchanged —
`tests/unit/test_context_builder.py:268` stays green). **R7 `T8` hardening** — self-loop refused
before the write (C03), `trust_delta`/`affinity_delta` required-param checked with a typed
`TurnRejected` (never `ParameterMissing`), and `reason` (≤400 chars) persisted on the edge
(`r.last_reason`). `T8` keeps its commutable-delta semantics (no `expected_version` guard — no lost
update by design).

## Where this gate starts (read from the tree, 2026-12-20, `main` @ `243624d`, survey in [`SRC_SURVEY.md`](SRC_SURVEY.md))

- **S2 kind collapse.** `orchestrator/synthesizer.py:334-336` `validated_actions_for` returns
  `ValidatedAction(kind="reflect", params={"summary": …})` for every kind; `scope`/`agent_id`/`payload`
  are unread (`decision.py:389-403`). `ab-armB-s2-final/summary.json:49,55` records two
  `RELATIONSHIP_DELTA` proposals committed with no `KNOWS` write.
- **`T8_change_relation.cypher:1-11`** — `MERGE (a)-[r:KNOWS]->(b)` with `trust=0.0, affinity=0.5` on
  create, clamps, `r.version+1`, `last_interaction_tick`; params `$agent_key,$target_key,$trust_delta,
  $affinity_delta,$tick`; no self-loop guard; no reason sink; no Event; in `_LEASE_GUARDED`
  (`writer.py:59-66`), not in `_VERSION_GUARDED`/`_GUARD_BY_KIND`.
- **`_params` gap** (`writer.py:255-270`): `trust_delta`/`affinity_delta` are not in the optional bind
  list — a `change_relation` action must supply them or Neo4j raises `ParameterMissing` (not
  `TurnRejected`).
- **`RelationshipDelta`** (`decision.py:116-122`) lacks `affinity_delta`; `T8` has no `reason` sink.
- **S2 always reflects `agents[0]`** (`tick_engine.py:244`); commit decision uses `agent_id=agent_key`
  (`synthesizer.py:233`); `scope="WORLD"` has no snapshot.
- **`TASK_CREATION` has no template** (`create_task` in `writes.py:31`, absent from
  `TEMPLATE_BY_KIND` `writer.py:31-43` → typed `E_UNSUPPORTED_KIND` at `writer.py:211-215`);
  `GLOBAL_EVENT` has no writer.
- **Relations invisible to S1.** `ContextBuilder._edge_line` (`context_builder.py:458-459`) renders
  `KRAW src|type|target` only; `trust`/`affinity` are in `GraphEdge.props` (`repository.py:135-143`)
  but unrendered; `graph/serializer.py:205-227` (dead on the product path) keys `"aff"` while the
  graph stores `"affinity"`. `KNOWS` is bidirectional in retrieval (`predicates.py:52,70-72`).
- **No S1 path changes `KNOWS`**; the only T8 exerciser is `conflict_suite.py:169-196`.

## D38-T1. S2 dispatch by kind with context (`validated_actions_for` + `REFLECTION` unchanged)

- Widen `validated_actions_for` to accept the snapshot + reflecting agent key and dispatch by
  `proposal.kind`: `REFLECTION → reflect` (byte-identical to today; keeps
  `tests/unit/test_d34_s2_reflection.py:215` and the integration reflection-Event tests green);
  `RELATIONSHIP_DELTA → change_relation` (T2); `TASK_CREATION`/`GLOBAL_EVENT` → typed refusal (T3).
- The proposal's `kind` must survive into the committed turn's audit/trace honestly: no proposal may be
  recorded as committed when it was refused, and no kind may silently become `reflect`.
- Tests: `RELATIONSHIP_DELTA` commits a `change_relation` action (not `reflect`); a refusal increments
  the rejection counters (`system2_rejected`, `rejection_reasons`) and writes **nothing**; `REFLECTION`
  behaviour unchanged.

## D38-T2. `RELATIONSHIP_DELTA` → `change_relation` with guards (`R1`, `R3`)

- Payload contract: `{target_key: str, trust_delta: float, affinity_delta: float, reason: str}` read
  from `System2Proposal.payload`; missing/invalid fields, non-finite or out-of-`[-1,1]` deltas → typed
  refusal. The `ValidatedAction(kind="change_relation", params={target_key, trust_delta,
  affinity_delta, reason})` is committed through `T8`.
- Target guard: `target_key` must be an `Agent` node in the S2 snapshot (`ctx`) and must not equal the
  reflecting agent; otherwise typed refusal (`E_REF_UNKNOWN_NODE`/`E_REF_UNKNOWN_AGENT` for unknown,
  C03 refusal for self) — **no MERGE-created pair**.
- `T8_change_relation.cypher` persists `reason` (≤400) on the edge (`r.last_reason`) and keeps the
  clamp semantics; the action is replay-idempotent through the S2 turn key (replay writes nothing).
- Tests (integration, real Neo4j): a `RELATIONSHIP_DELTA` from S2 changes `KNOWS.trust`/`affinity`
  deterministically, clamped at the bounds, `last_reason` set, replayed turn writes nothing;
  out-of-slice target, self-target and out-of-range delta are refused typed and leave the graph
  unchanged; a new `KNOWS` edge is never created for an unknown/absent target.

## D38-T3. Explicit refusals, no silent collapse (`R2`, `R4`)

- `TASK_CREATION` and `GLOBAL_EVENT` are refused with a typed error code (`E_UNSUPPORTED_KIND` or a
  dedicated code stated in `AUDIT_ANSWERS.md`) — never `reflect`, never dropped.
- `scope == "WORLD"` or a `proposal.agent_id` that is set and differs from the reflecting agent →
  typed refusal (no world snapshot exists). `scope == "AGENT"` with `agent_id` unset or equal to the
  reflecting agent is accepted; `agents[0]` stays the documented reflecting agent.
- Tests: each refusal returns its typed code, writes nothing, is counted in the S2 rejection counters;
  the trace/report never claims a refused proposal as committed.
- `tests/unit/test_rejection_diagnostics.py:263-265` is updated deliberately if its expectations
  change.

## D38-T4. `T8` and `writer` hardening (`R7`)

- Add `trust_delta`/`affinity_delta` (and `reason`) to `writer.py:255-270` `_params` or a
  required-param check that raises `TurnRejected` before the query runs — `ParameterMissing` must never
  escape as a commit failure.
- Self-loop refusal also at the writer/gatekeeper level (`target_key == agent_key` → typed rejection,
  C03).
- Reconcile `docs/engineering/architecture/part1-data-layer.md:375` (it describes a T8 event key and
  `expected_version` conflict that are not implemented) with the tree — or note it for the cleaner.
- Tests: unit test for the required-param guard; the conflict-suite `trust_delta` scenario stays green;
  no `expected_version` guard is added (state why in `AUDIT_ANSWERS.md`).

## D38-T5. Relations rendered in the S1 prompt (`R6`)

- `ContextBuilder._edge_line` appends `trust=<v>|aff=<v>` (fixed order, deterministic formatting) for
  a `KNOWS` edge **only when `edge.source == agent_key`** (outgoing = the agent's own stance) and the
  prop is present; the bare `KRAW src|type|target` line is byte-identical when no props/not outgoing.
  Incoming `KNOWS` edges from other agents stay bare (their stance is not surfaced — recorded decision).
- Tests: a seeded `kael → barris` `KNOWS` edge renders `KRAW kael|KNOWS|a:barris|trust=0.3|aff=0.4` in
  kael's prompt; barris's prompt shows the incoming edge bare (no trust/aff); `test_context_builder.py:268`
  (empty props) stays green; re-render is byte-identical.
- Mock re-stamp if the prompt digest moves (`dirty=False`, diff shown: commit/wall + expected token
  changes only).

## D38-T6. S1 never changes `KNOWS` (`R5`)

- Documented decision: in D38 relations change only through S2. A regression test asserts that an S1
  turn (speak/move/interact/get/give/task actions) leaves `KNOWS.trust`/`affinity` unchanged in the
  graph.
- Note: `D36-a` (committed `SPEAK` stimulating co-located listeners) stays parked; if a later gate adds
  an S1-side relation path it must re-scope against this decision.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` must answer **A1–A9** with `file:line` + test name + command and
output: **A1** T1 dispatch by kind (`REFLECTION` unchanged; no collapse),
**A2** T2 `RELATIONSHIP_DELTA` end-to-end (edge values, clamp, `last_reason`, replay idempotent),
**A3** T2 guards (unknown target, self-target, out-of-range delta refused typed, graph unchanged,
no MERGE-created pair), **A4** T3 explicit refusals (`TASK_CREATION`, `GLOBAL_EVENT`, `scope=WORLD`,
mismatched `agent_id`) counted and never committed, **A5** T4 `T8`/`_params` hardening and C03,
**A6** T5 prompt rendering (`trust=`/`aff=` outgoing only, bare incoming, deterministic),
**A7** T6 regression (S1 never changes `KNOWS`) + no regression (lint/format/mypy, unit/contract/e2e,
integration/concurrency, `make audit`), **A8** scope boundary (only
`orchestrator/{synthesizer,tick_engine,context_builder,gatekeeper,validators}.py`,
`graph/writer.py`, `graph/cypher/write/T8_change_relation.cypher`, `domain/{errors,decision}.py` if the
model gains `affinity_delta`, `tests/**`, `benchmarks/results` re-stamp, `docs/engineering/AUDIT_ANSWERS.md`,
the architecture note reconciliation; no `automation/**`, `world/**`, `benchmarks/harness/**`,
`TASKS.md`, `BACKLOG.md`, `README.md` edit), **A9** mock re-stamp diff (or an explicit statement that
prompt content did not move).

No provider arm: D38 makes no model-behaviour claim.

## Out of scope

- **D39** traits/needs/mood/energy; **D37** CLI/batching parity; **D36-a**/`D36-b`/`D41-a`.
- An S1-side relation path (`SPEAK_TO`/`FEELS_ABOUT`-driven deltas) — relations are S2-only in D38;
  `FEELS_ABOUT` stays a refused predicate (D35-a parked).
- `TASK_CREATION` tasks written, `GLOBAL_EVENT` writes, `System2Reflection` as an output shape,
  `Contradiction`/INV-15, `promote_fact`/`retract_fact`.
- `neighbours_s2`/`agent_core` dead readers, `graph/serializer.py` promotion, `api/__init__`,
  `inference/grammar.py` — cleanup candidates for `TECH_DEBT.md`, not this gate.
- S2 context selection beyond refusing `scope=WORLD`/mismatched `agent_id`; no activation-based
  reflecting-agent choice in D38.
- No provider run; no new benchmark claim; no new agent action type; no `KNOWS` version guard.

## Definition of done

A1–A9 hold; every task has a test that fails if the fix is removed; a `RELATIONSHIP_DELTA` proposal
changes `KNOWS.trust`/`affinity` deterministically and clamped (or is refused typed), unsupported kinds
are refused not collapsed, `T8` never leaks `ParameterMissing`, the S1 prompt shows the agent's own
`trust`/`affinity` on outgoing `KNOWS` edges while incoming edges stay bare, and S1 never writes
`KNOWS`; `make audit` 0 fail; the auditor's PASS is the only thing that closes D38.

---

## D38 acceptance and merge record (architect, Round 77)

**Auditor verdict.** `AUDIT_REPORT.md` Round 77 (`Gate: D38`), audited commit
`2272eb5756e5ef1e018419bb138be032b591c86f`, branch tip `80c251bf56215e0219357f5974bd722723e385c2`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`.
`Benchmark: mock re-stamp at 21382ca516d2a0ed60819c3e89fe2df32b7e0217 (dirty=False); no provider run`.
Branch based on `3d6c3b8`; clean; `contains main=yes`.

**What shipped.** Relationship dynamics and S2 long-term memory (decisions R1–R7):
- **T1 dispatch by kind, no silent collapse** — `orchestrator/synthesizer.py:231-237` calls
  `validated_actions_for(proposal, ctx=ctx, agent_key=agent_key)` before building/committing the turn;
  `:388-421` maps `REFLECTION → reflect` byte-identically (keeps the D34 reflection-Event tests green),
  `RELATIONSHIP_DELTA → change_relation`, and refuses everything else via `_reject` + `return None`.
- **T2 `RELATIONSHIP_DELTA` end-to-end** — `synthesizer.py:348-420` validates
  `{target_key, trust_delta, affinity_delta, reason}` from `System2Proposal.payload` and builds
  `ValidatedAction(kind="change_relation", params={...})`; `T8_change_relation.cypher:1-14` clamps
  trust `[-1,1]` / affinity `[0,1]` and sets `r.last_reason = $reason`.
- **T2 guards** — `synthesizer.py:348-385` finite numeric deltas in `[-1,1]` (bool/non-number refused);
  `:388-403` `scope`/`agent_id`/kind guards; `:404-420` `_target_from_payload` requires a **different
  `Agent` in the snapshot** (no MERGE-invented pairs, C03 enforced).
- **T3 explicit refusals** — `scope != "AGENT"` → `E_UNSUPPORTED_KIND`; mismatched non-None `agent_id` →
  `E_REF_UNKNOWN_AGENT`; `TASK_CREATION`/`GLOBAL_EVENT` → `E_UNSUPPORTED_KIND`; `TRUTH_FACT` →
  `E_TRUTH_FACT_FORBIDDEN`; refusals counted, nothing committed.
- **T4 `T8`/`_params` hardening** — `graph/writer.py:242-271` `_change_relation_params` validates
  `target_key`, finite deltas in `[-1,1]`, optional `reason` ≤400 and refuses a self-loop with
  `E_SELF_TARGET`; called from `_params` at `:305-309`; no `expected_version` guard (commutable
  deltas, recorded); architecture note `part1-data-layer.md` reconciled.
- **T5 prompt rendering** — `orchestrator/context_builder.py:469-498` `_edge_line` returns the bare
  `KRAW src|type|target` unchanged unless the edge is **outgoing `KNOWS`** with a present prop; then
  renders the target as `a:<key>` and appends `trust=<v>` then `aff=<v>` (incoming edges stay bare).
- **T6 S1 never writes `KNOWS`** — `tests/integration/test_d38_relationships.py:365`
  (`test_s1_actions_never_change_knows`) runs SPEAK_TO/GIVE/BEGIN_TASK/COMPLETE_TASK and asserts the
  edge is unchanged.

Source files: `domain/decision.py` (`affinity_delta`), `graph/writer.py`,
`graph/cypher/write/T8_change_relation.cypher`, `orchestrator/{synthesizer,context_builder}.py`,
`docs/engineering/architecture/part1-data-layer.md`. Tests: `tests/unit/test_d38_s2.py`,
`tests/unit/test_d38_graph.py`, `tests/unit/test_d38_render.py`,
`tests/integration/test_d38_relationships.py`. Gate numbers: D38 unit `107 passed`, D38 integration
`17 passed`, full integration/concurrency `103 passed` against real Neo4j 5.26, unit/contract/e2e
`557 passed, 1 failed` (pre-existing D25 generator-string only), ruff/format/`mypy --strict` clean,
`make audit` `0 fail` (fresh-worktree DOCX mtime WARN only). Mock re-stamp at `21382ca`
(`dirty=False`): 30 + 40 rows, only `commit`, `wall_s` and `context_tokens_mean` on graphrag rows
changed (`864.9→869.7` etc. — the intended prompt-content change). **No provider arm.**

**Human approval.** `approvals.mjs merge-approve` record `M-mxv2lc7z-0fcf` (`--gate D38`), approved by
**human** under the **standing owner delegation of 2026-12-19**, bound to
`feature/d38-relationship-dynamics@80c251bf56215e0219357f5974bd722723e385c2`;
`merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `ff357ee4de59a683093ece9eb431af9561b24b85`
(`--no-ff` of `feature/d38-relationship-dynamics` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d38-relationship-dynamics^{tree}
fd38c6e9a6e2dbd6c0748ded9451380ac26a0ac1  (merge tree == branch tree)
fd38c6e9a6e2dbd6c0748ded9451380ac26a0ac1
$ git diff --name-only 2272eb5 80c251b
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `8e9ac0a..ff357ee`. **Post-merge CI: pending
verification** (owner to supply; previous green stacks: D41, D36, D35).

**Post-merge.** `.worktrees/d38-relationship-dynamics` removed; branch
`feature/d38-relationship-dynamics` merged and deleted; `.worktrees/chore-d38` (branch `chore/d38`)
created; **cleanup-D38 opened**. D38 closed; the next roadmap gate **D39** (character: traits in
context + needs/mood/energy dynamics) promoted.

---

## cleanup-D38 acceptance and merge record (architect, cleanup Round 78)

**Auditor verdict.** `AUDIT_REPORT.md` Round 78 (`Gate: cleanup-D38`), audited commit
`4b9555517bda1fb4fdba3b90fa699e5e537519de`, branch tip `ee2664f72f75d2cedb21be6e4d68be54fd4d476b`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`,
`Benchmark: neutral — no re-stamp`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.
Branch based at `c4dfe08`; clean; `contains main=yes` (architect did not touch `main` during the audit).

**Cleanup scope.** Docs-only: `TECH_DEBT.md` (+**TD-038** unreachable final
`TurnRejected(E_UNSUPPORTED_KIND)` in `synthesizer.validated_actions_for:421`; +**TD-039** stale
"never a direct write" comment at `synthesizer.py:239`; +**TD-040** duplicated relationship-delta
validation between `synthesizer.py:348-385` and `writer.py:243-271`; **TD-031/TD-034/TD-036**
refreshed with D38 line numbers) and `CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`,
`Waiver: none`), plus `AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`,
`automation/**`, `tools/**`, `Makefile`, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md` change; no
cleanup deletion or refactor.

**Human approval.** `approvals.mjs merge-approve` record `M-mxv2oo9b-7253` (`--gate cleanup-D38`),
approved by **human** under the **standing owner delegation of 2026-12-19**, bound to
`chore/d38@ee2664f72f75d2cedb21be6e4d68be54fd4d476b`;
`merge-gate.sh --require-human-approval chore/d38` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `7c1308ec1bd94011e6ed48feba4815e4e38be8a5`
(`--no-ff` of `chore/d38` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d38^{tree}
3ce05fece90863fd12d177bbe6e00545b2218dea  (merge tree == branch tree)
3ce05fece90863fd12d177bbe6e00545b2218dea
$ git diff --name-only 4b95555 ee2664f
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `c4dfe08..7c1308e`. **Post-merge CI: pending
verification** (owner to supply; previous green stacks: D41, D36, D35).

**Post-merge.** `.worktrees/chore-d38` removed; branch `chore/d38` merged and deleted. **No active
gate.** Next roadmap gate **D39** (character: traits in context + needs/mood/energy dynamics) promoted.

---

## Gate history index

Full text (D35/cleanup-D35, D36/cleanup-D36, D41/cleanup-D41, D34/cleanup-D34, D30/cleanup-D30, D33/cleanup-D33, D32/cleanup-D32, D31/cleanup-D31, D29/cleanup-D29,
D28/cleanup-D28, D27/cleanup-D27, D23, D25, D21, D20, D16, the X2/X1 gates, M9–M4) is in
[`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). This table is the index; it is not a contract.

| Gate | Verdict round | Outcome | Where |
|---|---|---|---|
| M4 inference client (API-only) | Round 10 | accepted | archive |
| M5 turn pipeline, S2 endpoint | Round 13 | accepted | archive |
| M6 activation, batching, scale, CI | Round 16 | accepted | archive |
| M7 replay, view, 50-tick evidence | Round 18 | accepted | archive |
| M8 consistency checker, baselines, matrix | Round 23 | accepted | archive |
| M9 submission readiness | Round 25 | accepted | archive |
| X1 external provider pilot | Round 26 | delivered post-submission; archived | archive |
| X2 narrator + repair A/B | Rounds 30–41 | accepted; merged `5b49a3e` | archive |
| cleanup-X2 | cleanup audits 1–2 | accepted; merged `79374c5` | archive |
| D16 decision-envelope normalisation | Round 44 | accepted; merged `99ef2b2` — no measured improvement | archive |
| D20 technical soundness | Round 46 | accepted; merged `a4c1d2a` — classes classified, degeneracy not improved | archive |
| D21 prompt-contract clarity | Round 48 | accepted; merged `5e1d837` — mechanism confirmed, ambiguity moved | archive |
| D25 measurement honesty | Round 49 | accepted; merged `1bfdbb6` — **no run ever changed the world**; A13 review gap | archive |
| D23 settleable debt | Round 51 | accepted as **negative result; not merged** (A15 `merge nothing`) | archive |
| D27 benchmark/test runtime | Round 52 | accepted; merged `8610093` — one-row bench 5.2 s, re-stamp 8.8 min, 0 diffs | archive |
| cleanup-D27 | cleanup Round 53 | accepted; merged `ce06d95` — docs-only, benchmark-neutral | archive |
| D28 CI green + notification hygiene | Round 54 | accepted; merged `96f0d29` — CI 9/10 (Windows `expand` test) | archive |
| cleanup-D28 | cleanup Round 55 | accepted; merged `753f61a` — docs-only, benchmark-neutral | archive |
| D29 CI Windows green + gate-watch hardening | Round 56 | accepted; merged `da80ce7` — A7 verified run `50518359301` 10/10 | archive |
| cleanup-D29 | cleanup Round 57 | accepted; merged `71d6ef2` — docs-only, benchmark-neutral | archive |
| D31 Docker socket without the TCP relay | Round 58 | accepted; merged `05e2ed8` — A8 RED run `50521434284` 9/10 (Windows `test-workflow.sh`) | archive |
| cleanup-D31 | cleanup Round 59 | accepted; merged `a2e1f02` — docs-only, benchmark-neutral | archive |
| D32 D31 A8 remediation | Rounds 60–61 | accepted; merged `fd5535e` — socket assertions + TD-025; A6 RED again (run `50524046958` 9/10, Windows step 8) | archive |
| cleanup-D32 | cleanup Round 62 | accepted; merged `fae4efb` — docs-only (TD-024/TD-025 done), benchmark-neutral | archive |
| D33 workflow ergonomics + Windows `test-workflow.sh` fix | Rounds 63/64/65 | accepted; merged `f5dbe87` — conductor sync, scope delta, cleanup naming, offline caches, README owner, riders; **A9 10/10 green** run `50527371115` (closes D32 A6) | archive |
| cleanup-D33 | cleanup Round 66 | accepted; merged `3461482` — docs-only (TD-028 done), benchmark-neutral | archive |
| D30 D23 agency capability (payment channel + settlement + handle parity) | Round 67 | accepted; merged `65791a0` — coin + `T10`/`T11`/`T12`, `i:`/`t:` handle parity, one prompt clause, mock re-stamp; **no claim the model pays**; pre-existing D25 generator-string test failure excluded | archive |
| cleanup-D30 | Round 68 | accepted; merged `182d207` — docs-only (TD-030 candidate), benchmark-neutral | archive |
| D34 System 2 reflection identity and honest commit | Round 69 | accepted; merged `749f5ee` — S2 identity (`:s2:`) + lease split, replay not counted as committed, digest S2-independent, mock re-stamp 0 behavioural diff | archive |
| cleanup-D34 | Round 70 | accepted; merged `9d1067c` — docs-only (TD-031 candidate), benchmark-neutral | archive |
| D41 decision-contract robustness | Round 71 | accepted; merged `e3b646e` — alias rename, unambiguous type inference, wrapper unwrap, `tone` coercion, `E_VERB_UNSUPPORTED` guard, provider pair `B_d41_base`/`B_d41`; **no rate-reduction claim** (sample emitted none of the three classes) | archive |
| cleanup-D41 | Round 72 | accepted; merged `06bdf2e` — docs-only (TD-032/TD-033 candidates), benchmark-neutral | archive |
| D36 knowledge isolation and tick correctness | Round 73 | accepted; merged `6832a01` — fail-closed renderer, belief provenance, `LOCATION` scope, S2 ACL parity, fail-closed signal read, real activation state + stimulus to prompt | archive |
| cleanup-D36 | Round 74 | accepted; merged `a02cc5c` — docs-only (TD-034/TD-035/TD-036 candidates), benchmark-neutral | archive |
| D35 subjective memory (belief writes + witness-scoped speech) | Round 75 | accepted; merged `cf39936` — `memory_proposals` → `KNOWS_ABOUT` write, graph-key evidence ids, `PARTICIPATED_IN` witnesses + tightened Event gate, `assert_fact` typed refusal | archive |
| cleanup-D35 | Round 76 | accepted; merged `df286de` — docs-only (TD-037 candidate, TD-030/TD-033 refreshed), benchmark-neutral | archive |
| D38 relationship dynamics + S2 long-term memory | Round 77 | accepted; merged `ff357ee` — per-kind S2 dispatch (no collapse), `RELATIONSHIP_DELTA` → `change_relation` with target/delta guards, explicit refusals, `T8` hardening, outgoing `trust=`/`aff=` in the prompt, S1 never writes `KNOWS` | this file |
| cleanup-D38 | Round 78 | accepted; merged `7c1308e` — docs-only (TD-038/TD-039/TD-040 candidates; TD-031/TD-034/TD-036 refreshed), benchmark-neutral | this file |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

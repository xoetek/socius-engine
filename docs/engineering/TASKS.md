# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; D36 accepted and merged; cleanup-D36 merged; D35 accepted and merged; cleanup-D35 merged; no active gate.** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **D36** (knowledge isolation and tick correctness) merged `6832a01` (Round 73 PASS, audited `687fa06`, branch tip `9af936d`); **cleanup-D36** merged `a02cc5c` (Round 74 PASS, docs-only, benchmark-neutral; TD-034/TD-035/TD-036 candidates); **D35** (subjective memory: belief/perception write surface + witness-scoped speech) merged `cf39936` (Round 75 PASS, audited `7d7497c`, branch tip `0941dda`); **cleanup-D35** merged `df286de` (Round 76 PASS, docs-only, benchmark-neutral; TD-037 candidate, TD-030/TD-033 refreshed); **no active gate** (owner decisions A1/B1/C1/D1; **D38 → D39 → D37** follow in order, then one quick provider run). Post-merge CI on the D30 baseline was run `50533279616` 10/10 green on `aac3206`; post-merge CI for D41 (`e3b646e`), cleanup-D41 (`06bdf2e`) and the D36 opening commits was **green 10/10** (audit, concurrency, integration, lint, shellcheck, typecheck, unit, workflow-scripts macos/ubuntu/windows) — owner-supplied job list on 2026-12-19; the Actions run id was not captured in the architect sandbox. Post-merge CI for D36 (`6832a01`), cleanup-D36 (`a02cc5c`) and the housekeeping commits was also **green** (owner report 2026-12-19: "CI all passed"). Earlier closed gates (M4–M9, X1/X2, D16, D20, D21, D23, D25, D27–D29, D31–D33 and their cleanups) are recorded in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) and the gate-history index below. Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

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
| 4 | D38 | Slajd 3.5 — System 2 updates long-term relations; Slajd 1.2 — relations matter | relationship dynamics + S2 kind dispatch (`RELATIONSHIP_DELTA` → `T8`) |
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

Gate: cleanup-D35 (merged)
Worktree: none — merged at `df286de` and removed
Branch: chore/d35
Contract root: main (this file and BACKLOG.md)
Evidence root: main (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md; the chore worktree was removed after merge)
Lifecycle: merged
Merge commit: df286de
Closed: 2026-12-19 — cleanup-D35 accepted and merged; no active gate
ImplementerWrite: —
Baseline: main `df286de` (D35 `cf39936` + cleanup-D35 `df286de` merged; D36 `6832a01` + cleanup-D36 `a02cc5c` merged; survey 2026-12-19 @ `1c5cb86`)


---

# D35 (active) — Subjective memory: belief/perception write surface and witness-scoped speech

**Owner decisions (2026-12-19):** D35 is slide-truth roadmap position 3 (Slajd 1.3 — "subiektywna
pamięć: fakty kontra przekonania; agenci mogą się mylić, kłamać i przekazywać plotki"). Four decisions
bound this gate: **(A1)** `memory_proposals` maps **only** `KNOWS_ABOUT` to a belief write; the other
four declared predicates (`FEELS_ABOUT|OWNS|WITNESSED|AT_LOCATION`) are **explicitly refused** with a
typed error code, never silently dropped; **(B1)** `evidence_event_id` accepts a **graph key** (`f_…`/
`e_…`) validated against the snapshot (the D41 provider arms recorded `UUID` rejections on exactly this
field), not a `UUID`; **(C1)** `assert_fact` is **explicitly rejected** — S1 writes beliefs and speech
Events, objective `Fact` nodes stay system/world truth; **(D1)** `T2_speak` records the co-located
witnesses deterministically and the Event gate in `ego_vis_d{1,2,3}` is tightened to
participants/perceivers **in the same change** (a `PUBLIC` speech Event must not become world-readable
when witness edges appear).

## Where this gate starts (read from the tree, 2026-12-19, `main` @ `1c5cb86`, survey in [`SRC_SURVEY.md`](SRC_SURVEY.md))

- **`memory_proposals` is in the S1 schema and silently dropped.** It appears in the decision schema
  (`orchestrator/turn.py:815`), is validated (`domain/decision.py:240,249-258`) and token-scanned
  (`orchestrator/validators.py:109-112,262`) — and `orchestrator/gatekeeper.py:80-171`
  `to_validated_actions` has **no branch** for it and never raises: a proposal is neither written,
  refused nor counted. `MemoryProposal.kind` (`domain/actions.py:94-98`) is `BELIEF|OBSERVATION` (S1)
  and `TRUTH_FACT` (refused for S1 at `decision.py:252-255`, for S2 at `synthesizer.py:82-83`);
  `predicate` (`actions.py:105`) allows `KNOWS_ABOUT|FEELS_ABOUT|OWNS|WITNESSED|AT_LOCATION` of which
  only `KNOWS_ABOUT` has an edge type; `evidence_event_id` is typed `UUID | None` (`actions.py:109`).
- **Recorded provider failures on that field.** `benchmarks/results/external/ab-armB-d41/summary.json:122`
  (×2) and `ab-armB-d41-base/summary.json:104` (×3): `Input should be a valid UUID …
  [memory_proposals.0.evidence_event_id]` — the model sends graph keys.
- **Belief edges are seed-only.** `KNOWS_ABOUT` is created only by `graph/seed.py:414-430`
  (`learned_tick=0`, `stance='believe'`); `PERCEIVED` is created nowhere in `src/`. So `C11`/`C13`
  (`graph/cypher/checks/C11_knowledge_temporal.cypher:3-4`, `C13_belief_integrity.cypher:2-3`) and
  `INV-09`/`INV-14` (`domain/invariants.py:71-76,101-106`) are exercised only by seed data today.
- **After D36 the renderer is ready and fail-closed.** `context_builder.py:190-237` `_admission_map`
  classifies every node; edges are filtered to authorised endpoints (`:105-108`); `_prov` emits
  `vis=|src=|t=|learn=|via=` (`:313-339`). Note: `PUBLIC` is admitted at `:227-229` before the belief
  branch, so a belief about a `PUBLIC` fact renders as `PRAWDA`/`via=PUBLIC` — that precedence is
  **kept** in D35 (a public fact is public knowledge; `PRZEKONANIA` is for non-public belief-material).
- **No witness scoping.** `graph/cypher/write/T2_speak.cypher:7` writes `visibility='PUBLIC'`;
  participants at `:10-13` are speaker + the single named target (`gatekeeper.py:95-105` passes
  exactly one); no `OCCURRED_AT`, no `PERCEIVED`/`PARTICIPATED_IN{role:'witness'}` for co-located
  listeners. `recent_events.cypher:2-5` is participant-scoped, while `context_builder.build` also
  merges Event nodes from the slice (`:137-150`) — and the Event gate in `ego_vis_d{1,2,3}`
  (`ego_vis_d1.cypher:25-26`) admits a `PUBLIC` Event via `visibility IN $allowed_visibility`, so a
  witness edge without tightening that gate would widen speech to the whole ego graph.
- **`assert_fact` is registered-but-broken.** In `domain/writes.py:26`, `writer.py:36`
  (`TEMPLATE_BY_KIND`) and `:62` (`_LEASE_GUARDED`), but no gatekeeper producer, no
  `_VERSION_GUARDED`/`_GUARD_BY_KIND` entry, and `writer.py:238-272` `_params` binds **none** of
  `T3_assert_fact.cypher`'s ~17 required parameters (`ParameterMissing`); `T3` also violates **C12**
  (its Event has no `visibility`, `T3_assert_fact.cypher:20-23`) and creates no
  `Contradiction`/`CONFLICTS_WITH` (**INV-15**; `invariants.py:107-112` describes code that does not
  exist). `promote_fact`/`retract_fact`/`create_task` are declared with no template (`writer.py:208-212`
  raises `NotImplementedError`).
- **S2 post-D36** retrieves `allowed_visibility=("PUBLIC",)`, `group_keys=()`, no evidence backfill
  (`synthesizer.py:191-223`) and still collapses every allowed kind to `ValidatedAction(kind="reflect")`
  (`:334-336`) — unchanged by this gate.
- **New-write-kind blast radius:** `domain/writes.py:23-38`, `writer.py:30-75,238-272`,
  `gatekeeper.to_validated_actions`/`validated_actions_for`. An unknown kind raises
  `NotImplementedError` (`writer.py:208-212`), **not `TurnRejected`** — a mapping gap would abort a
  turn/run.

## D35-T1. `memory_proposals` becomes a real belief write (owner decisions A1, B1)

- `orchestrator/gatekeeper.py` `to_validated_actions` must map each `memory_proposals` entry of
  `kind in {BELIEF, OBSERVATION}` with `predicate == "KNOWS_ABOUT"` to a `ValidatedAction` that `Writer`
  commits through a **new static template** (e.g. `graph/cypher/write/T13_knows_about.cypher`,
  registered in `graph/queries.py` + `TEMPLATE_BY_KIND`): a `(agent)-[KNOWS_ABOUT]->(target)` edge with
  `learned_tick=$tick`, `source`, `confidence`, `stance`, `valid_from_tick`, `version=1`, MERGE on the
  pair (re-assert idempotent). No Fact/Event is created by this template (belief write only).
- **Explicit refusal, never a drop** (A1): any proposal whose predicate is not `KNOWS_ABOUT`, whose
  `kind` is not `BELIEF`/`OBSERVATION`, or whose target is not in the agent's snapshot is refused with a
  typed `TurnRejected(ErrorCode.…)` — the run continues (attempt loop), the refusal is visible in the
  report/telemetry. `TRUTH_FACT` stays refused (S1 and S2).
- `evidence_event_id` (B1) accepts a **graph key string** validated against the snapshot (Event/Fact
  in `ctx`); unknown or absent ids are refused, not dropped. Update `domain/actions.py:109` and the
  schema hint/test accordingly; add a unit test for the exact D41 rejection payload shape (`f_…` key
  accepted, `not-a-uuid` naming an unknown key refused).
- Tests: a proposal writes a `KNOWS_ABOUT` edge with `learned_tick = tick` (integration, real Neo4j);
  an unmapped predicate / unknown target / `TRUTH_FACT` is refused with the error code and does **not**
  write; re-proposing is idempotent; `tests/unit/test_d23_settlement.py:265-278` (pinned
  `AgentDecision.model_fields`) stays green or is updated deliberately.

## D35-T2. Witness-scoped speech (owner decision D1)

- `graph/cypher/write/T2_speak.cypher`: a committed `SPEAK_TO` records the **witnesses**
  deterministically — speaker, named target, and every agent with an open `LOCATED_IN` edge to the
  speaker's location at `$tick` (excluding the speaker/target duplicates) get
  `PARTICIPATED_IN` (role `witness` where the template supports a role, otherwise documented) or
  `PERCEIVED` — pick one edge type and state it in `AUDIT_ANSWERS.md`.
- **Tighten the Event gate in the same change:** in `graph/cypher/read/ego_vis_d{1,2,3}.cypher` an
  Event is admitted only to participants/perceivers (`EXISTS { MATCH (root)-[:PARTICIPATED_IN|PERCEIVED]->(n) }`)
  — drop plain `visibility IN $allowed_visibility` for `:Event`. `recent_events.cypher` stays
  participant-scoped.
- Tests (integration, real Neo4j): A speaks to B in a location with C present and D absent → B and C
  retrieve the utterance and render it in `ZDARZENIA`; **D cannot**; a non-witness in the same ego
  graph cannot reach the Event; moving away/back does not retroactively add or remove witnesses.

## D35-T3. `assert_fact` is explicitly rejected (owner decision C1)

- Remove `assert_fact` from the producer surface or guard it with a typed
  `TurnRejected(ErrorCode.E_UNSUPPORTED_KIND)` (choose one and state it) — a `ValidatedAction(kind=
  "assert_fact")` must never reach `writer._params` and raise `ParameterMissing`. Delete
  `T3_assert_fact.cypher` or keep it pinned by a test that nothing reaches it; reconcile
  `domain/invariants.py:32,110` and the stale `gatekeeper.py:8-9,169-171` / `writer.py:209-211`
  docstrings with what the tree does. Residual `NotImplementedError` escapes in
  `writer.py:208-212` / `gatekeeper.py:169-171` become typed rejections where reachable.
- Tests: a decision carrying `assert_fact` is refused with the typed code and the run continues; no
  `Fact` node with `origin='llm_claim'` can be created through the product path.

## D35-T4. Belief write is visible to the asking agent (renderer end-to-end)

- After an agent commits a `KNOWS_ABOUT` belief (T1), the next turn's rendered prompt shows the target
  under `PRZEKONANIA` with `learn=<tick>|via=KNOWS_ABOUT` (per D36-T2's provenance); a `PUBLIC` fact
  still renders as `PRAWDA`/`via=PUBLIC` (the D36 precedence is kept, documented).
- Test: a two-turn integration test through `TurnRunner` (stub inference) asserts the rendered prompt
  line after the belief commit; a revert test fails if the write or the renderer link is removed.

## D35-T5. No regression, scope boundary, mock re-stamp

- `ruff check .`, `ruff format --check .`, `mypy --strict src/socius_engine/{domain,graph,orchestrator,inference}` clean;
  unit/contract/e2e green except the known pre-existing D25 generator-string failure; integration+
  concurrency green against real Neo4j 5.26 (74+); `make audit` 0 fail.
- Mock summaries re-stamped if prompt content changes (`dirty=False`, diff shown: commit/wall plus the
  intended fields only). **No provider arm** — no model-behaviour claim.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` must answer **A1–A9** with `file:line` + test name + command and
output: **A1** T1 belief write (edge committed, idempotent, `learned_tick`), **A2** T1 refusals
(unmapped predicate, unknown target, `TRUTH_FACT`) and `evidence_event_id` graph-key contract (B1),
**A3** T2 witness scoping (witness sees, non-witness does not) + the tightened Event gate,
**A4** T3 `assert_fact` typed refusal and docstring/invariant reconciliation, **A5** T4 prompt
rendering after a belief commit, **A6** no regression (lint/format/mypy, unit/contract/e2e,
integration/concurrency, `make audit`), **A7** scope boundary (only
`domain/{actions,errors,writes,invariants}.py`, `orchestrator/{gatekeeper,validators,turn}.py`,
`graph/writer.py`, `graph/queries.py`, `graph/cypher/{write,read}/**`, `tests/**`,
`benchmarks/results` re-stamp if needed, `docs/engineering/AUDIT_ANSWERS.md`; no `automation/**`,
`world/**`, `benchmarks/harness/**`, `TASKS.md`, `BACKLOG.md`, `README.md` edit), **A8** determinism
(`tests/e2e/test_determinism.py` + byte-identical re-render), **A9** mock re-stamp diff (or explicit
statement that no prompt content changed).

## Out of scope

- **D38** relationship dynamics / S2 kind dispatch; **D39** traits/needs/mood/energy; **D37** CLI/batching
  parity.
- **D36-a** (committed `SPEAK` re-entering the event queue), **D36-b** (tick-plumbing riders),
  **D41-a** (`turn.py` follow-ups).
- `FEELS_ABOUT`/`OWNS`/`WITNESSED`/`AT_LOCATION` edge modelling (they are refused, not built);
  `Contradiction`/`CONFLICTS_WITH` (INV-15) modelling beyond the docstring reconciliation in T3;
  `promote_fact`/`retract_fact`/`create_task`; `SECRET` visibility semantics; S2 kind dispatch.
- No provider run; no new benchmark claim; no new agent action type.

## Definition of done

A1–A9 hold; every task has a test that fails if the fix is removed; a `memory_proposals` entry writes
a real `KNOWS_ABOUT` edge with `learned_tick` or is refused with a typed error; `evidence_event_id`
accepts graph keys; witness-scoped speech keeps a non-witness out of the utterance; `assert_fact` is
refused with a typed error and never reaches `writer._params`; `make audit` 0 fail; the auditor's PASS
is the only thing that closes D35.

---

## D35 acceptance and merge record (architect, Round 75)

**Auditor verdict.** `AUDIT_REPORT.md` Round 75 (`Gate: D35`), audited commit
`7d7497c48ea5668c11c799ef3f0b104b58366d0b`, branch tip `0941dda78bda0bea543d95a4dbdbdaa785bcd16f`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`. Branch based on `f7d1d2e`; clean; `contains main=yes`.

**What shipped.** Subjective memory: belief writes and witness-scoped speech.
- **T1 `memory_proposals` → belief write (A1)** — `orchestrator/gatekeeper.py:86-112` maps
  `BELIEF`/`OBSERVATION` + `predicate == "KNOWS_ABOUT"` to `ValidatedAction(kind="knows_about")` in
  proposal order, committed through the new `graph/cypher/write/T13_knows_about.cypher`
  (`learned_tick=$tick`, `source`, `confidence`, `stance`, MERGE-idempotent, no Fact/Event).
  `orchestrator/validators.py:44-102` `memory_proposal_rejection` returns typed error codes for
  `TRUTH_FACT` and unmapped predicates / unknown targets — refusals are visible, never silent drops.
- **T1 evidence key (B1)** — `domain/actions.py:109` types `evidence_event_id: NonEmpty | None`; an
  Event/Fact graph key validated against the snapshot is accepted, unknown ids refused. The D41
  rejection payload shape (`f_…` key) is pinned by a unit test.
- **T2 witness-scoped speech (D1)** — `T2_speak.cypher:1-38` records the actor, listener(s) and
  tick-valid co-located witnesses (`PARTICIPATED_IN {role:'witness'}`, the recorded decision);
  `ego_vis_d{1,2,3}.cypher` tightened in the same change so an Event is admitted only to
  participants/perceivers. A non-witness cannot retrieve the utterance (integration, real Neo4j).
- **T3 `assert_fact` typed refusal (C1)** — kept in `WriteActionKind`, removed from the producer and
  template surface; `T3_assert_fact.cypher` deleted; `graph/writer.py:31-43,59-67` has no
  `assert_fact` template; a `assert_fact` action is refused typed before `_params`; stale docstrings
  and `domain/invariants.py` reconciled.
- **T4 belief visible to the asking agent** — `ContextBuilder._admission_map` keeps the D36 PUBLIC
  precedence (`context_builder.py:227-229` before belief `:233-236`); `_prov` emits `learn=`/`via=`
  (`:313-339`); the next prompt renders the belief under `PRZEKONANIA`. End-to-end integration test
  `tests/integration/test_d35_memory.py:463-466` asserts byte-identical re-render + equal `prompt_hash`.

Source files: `domain/{actions,errors,invariants,writes}.py`, `orchestrator/{gatekeeper,validators,turn}.py`,
`graph/writer.py`, `graph/cypher/read/ego_vis_d{1,2,3}.cypher`, `graph/cypher/write/T13_knows_about.cypher`
(new), `T2_speak.cypher`, `T3_assert_fact.cypher` (deleted). Tests added: `tests/unit/test_d35_memory.py`,
`tests/unit/test_d35_graph.py`, `tests/integration/test_d35_memory.py`, `tests/integration/test_d35_witness.py`,
plus `tests/unit/test_decision.py`, `tests/unit/test_queries.py`. unit/contract/e2e `450 passed, 1 failed`
(the known pre-existing D25 generator-string failure); integration+concurrency `86 passed` against real
Neo4j 5.26; ruff/format/`mypy --strict` clean. Mock re-stamp at `d7b4ff2` (`dirty=False`): 30 + 40 rows,
only `commit`, `wall_s` and `context_tokens_mean/max` on graphrag rows changed. **No provider arm.**

**Human approval.** `approvals.mjs merge-approve` record `M-mxv1qx3u-9606` (`--gate D35`), approved by
**human** under the **standing owner delegation of 2026-12-19** ("merge the roadmap gates
autonomously"), bound to
`feature/d35-subjective-memory@0941dda78bda0bea543d95a4dbdbdaa785bcd16f`;
`merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `cf399364a9e60d0df92322a3e6a37533f0e5f500`
(`--no-ff` of `feature/d35-subjective-memory` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d35-subjective-memory^{tree}
6104f8c33a6c7efda93a52a579fb810a58deb3c4  (merge tree == branch tree)
6104f8c33a6c7efda93a52a579fb810a58deb3c4
$ git diff --name-only 7d7497c 0941dda
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
19
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `f7d1d2e..cf39936`. **Post-merge CI: pending
verification** (owner to supply; previous green: D41/cleanup-D41 and D36/cleanup-D36 stacks).

**Post-merge.** `.worktrees/d35-subjective-memory` removed; branch
`feature/d35-subjective-memory` merged and deleted; `.worktrees/chore-d35` (branch `chore/d35`)
created; **cleanup-D35 opened**. D35 closed; the next roadmap gate **D38** (relationship dynamics +
System 2 long-term memory) stays parked in `BACKLOG.md` until promoted.

---

## cleanup-D35 acceptance and merge record (architect, cleanup Round 76)

**Auditor verdict.** `AUDIT_REPORT.md` Round 76 (`Gate: cleanup-D35`), audited commit
`8300d49dec671c82d56cc7a0a528594ec4c3655c`, branch tip `d271df7e350db88b583d622c9d8e7874bdd746be`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`,
`Benchmark: neutral — no re-stamp`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.
Branch based at `566ecd5`; clean; `contains main=yes` (the architect did not touch `main` during the
audit this time).

**Cleanup scope.** Docs-only: `TECH_DEBT.md` (+**TD-037** candidate — redundant second kind guard in
`validators.py:64-69` `memory_proposal_rejection` after D35's typed refusals; **TD-030** refreshed —
`gatekeeper._current_location` docstring claim corrected; **TD-033** refreshed — `to_validated_actions`
now has an explicit typed `TurnRejected(E_UNSUPPORTED_KIND)` fallback) and `CLEANUP_ANSWERS.md`
(`Verdict: READY`, `Benchmark: neutral`, `Waiver: none`), plus `AUDIT_REPORT.md`. No `src/**`,
`tests/**`, `benchmarks/**`, `world/**`, `automation/**`, `tools/**`, `Makefile`, thesis/DOCX,
`README.md`, `TASKS.md` or `BACKLOG.md` change; no cleanup deletion or refactor.

**Human approval.** `approvals.mjs merge-approve` record `M-mxv1vz07-c57a` (`--gate cleanup-D35`),
approved by **human** under the **standing owner delegation of 2026-12-19**, bound to
`chore/d35@d271df7e350db88b583d622c9d8e7874bdd746be`; `merge-gate.sh --require-human-approval chore/d35`
-> `OK`.

**Merge record (no post-merge audit).** Merge commit `df286dec13b5ec5fc335e456ffceeb1639fb6fe2`
(`--no-ff` of `chore/d35` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d35^{tree}
f982ed23615162f57c6c672c5c53b0728738892c  (merge tree == branch tree)
f982ed23615162f57c6c672c5c53b0728738892c
$ git diff --name-only 8300d49 d271df7
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `566ecd5..df286de`. **Post-merge CI: pending
verification** (owner to supply; previous green stacks: D41/cleanup-D41, D36/cleanup-D36).

**Post-merge.** `.worktrees/chore-d35` removed; branch `chore/d35` merged and deleted. **No active
gate.** Next roadmap gate **D38** (relationship dynamics and System 2 long-term memory) promoted.

---

## Gate history index

Full text (D36/cleanup-D36, D41/cleanup-D41, D34/cleanup-D34, D30/cleanup-D30, D33/cleanup-D33, D32/cleanup-D32, D31/cleanup-D31, D29/cleanup-D29,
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
| D35 subjective memory (belief writes + witness-scoped speech) | Round 75 | accepted; merged `cf39936` — `memory_proposals` → `KNOWS_ABOUT` write, graph-key evidence ids, `PARTICIPATED_IN` witnesses + tightened Event gate, `assert_fact` typed refusal | this file |
| cleanup-D35 | Round 76 | accepted; merged `df286de` — docs-only (TD-037 candidate, TD-030/TD-033 refreshed), benchmark-neutral | this file |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

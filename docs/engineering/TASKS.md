# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; D36 accepted and merged; cleanup-D36 merged; D35 accepted and merged; cleanup-D35 merged; D38 accepted and merged; cleanup-D38 merged; D39 accepted and merged; cleanup-D39 merged; no active gate.** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **D36** (knowledge isolation and tick correctness) merged `6832a01` (Round 73 PASS, audited `687fa06`, branch tip `9af936d`); **cleanup-D36** merged `a02cc5c` (Round 74 PASS, docs-only, benchmark-neutral; TD-034/TD-035/TD-036 candidates); **D35** (subjective memory: belief/perception write surface + witness-scoped speech) merged `cf39936` (Round 75 PASS, audited `7d7497c`, branch tip `0941dda`); **cleanup-D35** merged `df286de` (Round 76 PASS, docs-only, benchmark-neutral; TD-037 candidate, TD-030/TD-033 refreshed); **D38** (relationship dynamics + System 2 long-term memory) merged `ff357ee` (Round 77 PASS, audited `2272eb5`, branch tip `80c251b`); **cleanup-D38** merged `7c1308e` (Round 78 PASS, docs-only, benchmark-neutral; TD-038/TD-039/TD-040 candidates, TD-031/TD-034/TD-036 refreshed); **D39** (character: traits in context + needs/mood/energy dynamics) merged `692998b` (Round 79 PASS, audited `cfb003c`, branch tip `d14c253`); **cleanup-D39** merged `27da65e` (Round 80 PASS, docs-only, benchmark-neutral; TD-041/TD-042 candidates, TD-005/TD-035 refreshed); **no active gate** (architect decisions C1–C7 under the owner's standing delegation; **D37** follows, then one quick provider run). Post-merge CI on the D30 baseline was run `50533279616` 10/10 green on `aac3206`; post-merge CI for D41 (`e3b646e`), cleanup-D41 (`06bdf2e`) and the D36 opening commits was **green 10/10** (audit, concurrency, integration, lint, shellcheck, typecheck, unit, workflow-scripts macos/ubuntu/windows) — owner-supplied job list on 2026-12-19; the Actions run id was not captured in the architect sandbox. Post-merge CI for D36 (`6832a01`), cleanup-D36 (`a02cc5c`) and the housekeeping commits was also **green** (owner report 2026-12-19: "CI all passed"). Earlier closed gates (M4–M9, X1/X2, D16, D20, D21, D23, D25, D27–D29, D31–D33 and their cleanups) are recorded in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) and the gate-history index below. Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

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
| 5 | **D39** (merged `692998b`; cleanup-D39 merged `27da65e`) | Slajd 1.2 — personalities, needs, relations drive decisions | `traits` in the agent context + deterministic per-tick mood/energy dynamics through a static template with a real `mood_delta` |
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

Gate: cleanup-D39 (merged)
Worktree: none — merged at `27da65e` and removed
Branch: chore/d39
Contract root: main (this file and BACKLOG.md)
Evidence root: main (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md; the chore worktree was removed after merge)
Lifecycle: merged
Merge commit: 27da65e
Closed: 2026-12-20 — cleanup-D39 accepted and merged; no active gate
ImplementerWrite: —
Baseline: main `27da65e` (D39 `692998b` + cleanup-D39 `27da65e` merged; D38 `ff357ee` + cleanup-D38 `7c1308e` merged; survey 2026-12-20 @ `da57f04`)




---

# D39 (active) — Character: traits in the agent context and deterministic mood/energy dynamics

**Decisions (architect, 2026-12-20, under the owner's standing delegation — recorded explicitly):**
D39 is slide-truth roadmap position 5 (Slajd 1.2 "personalities, needs, relations drive decisions").
**C1 traits in the prompt** — `ContextBuilder._agent_line` appends `traits=<t1>,<t2>` (comma-joined,
seed order, only when the agent has traits) after `gold=`; nothing else on the AGENT line changes.
**C2 the character model (precise)** — for every agent, every tick, a pure deterministic function of
`(mood, energy, this tick's committed actions, this tick's activation state)`:
- `energy`: an `ASLEEP`/deferred agent → `min(1.0, energy + 0.04)`; an `ACTIVE` (turned) agent →
  `max(0.0, energy - 0.02)`.
- `mood`: `base = mood - 0.05 * mood` (5 % drift toward 0); `+0.15` if the agent was the **named target
  of a committed `SPEAK_TO`** this tick; `+0.15` if the agent **committed a `COMPLETE_TASK`** this tick;
  then clamped to `[-1.0, 1.0]`.
- `mood_delta = mood' - mood` — written to the graph as `a.mood_delta` so the existing activation read
  (`activation_signals.cypher:13`) becomes live. No RNG, no wall clock, no floating-point
  non-determinism beyond IEEE-754 doubles; rounding to 4 decimals before storing.
**C3 storage** — one new static template `graph/cypher/write/T14_character_tick.cypher` updates
`a.mood`, `a.energy`, `a.mood_delta`, `a.updated_tick` and bumps `a.version` under an
`expected_version` guard (mirroring `T9_idle`/`T13_knows_about`), plus a `WriteActionKind` literal
(e.g. `character_tick`), `TEMPLATE_BY_KIND`, `_VERSION_GUARDED`/`_GUARD_BY_KIND` entries and a `_params`
hook; it writes **no Event**, no Fact, no trait change. **C4 engine-initiated, per tick** — the update
runs once per tick from `TickEngine.run_tick` for **all** agents (ACTIVE and ASLEEP) through the
gatekeeper (`commit_turn(..., actions=…)` with its own `turn_namespace`/`lease_owner`, e.g.
`char`/`char-worker`) — never a direct `Writer._seal`-style bypass, never per-turn; replay-idempotent
through the commit turn key (a replayed character turn writes nothing). **C5 activation arithmetic
unchanged** — `SIGNAL_WEIGHTS["mood_delta"] = 1.0`, gate `abs(delta) >= 0.1`,
`DEFAULT_THRESHOLD = 1.0` stay as they are; the contract states the consequence: the C2 model produces
deltas around ±0.15 on event ticks (enough to fire the "mood" reason and contribute to the score), but
mood alone still cannot reach the wake threshold (needs |delta| ≥ 1.0) — no threshold tuning in D39.
**C6 `goal_summary` stays unwired** (never seeded; recorded as a cleanup candidate, not this gate);
`worldgen` `traits: []` and the `gen-world` CLI bug are D37 scope. **C7 determinism** — two runs with
the same seed on the same repo-backed fixture produce identical agent props and identical
`TickReport.deterministic_digest()`; any new report/trace field is digest-reviewed (diagnostics-only
counters must be excluded explicitly).

## Where this gate starts (read from the tree, 2026-12-20, `main` @ `da57f04`, survey in [`SRC_SURVEY.md`](SRC_SURVEY.md))

- Character fields seeded and never written: `domain/models.py:88-91` (`mood -1..1`, `energy 0..1`,
  `gold`, `traits` ≤6), `domain/ontology.py:98-107`, `graph/seed.py:61-64,175-183`,
  `world/demo_v1.json:4-6`; **zero** write templates touch mood/energy/gold/traits/mood_delta
  (`grep` over `graph/cypher/` → only the read `activation_signals.cypher:13`).
- `mood_delta` permanently 0.0: read at `activation_signals.cypher:13`, mapped at
  `tick_engine.py:341`, weighted at `activation.py:25,214-216` (gate `|delta| >= 0.1`, weight 1.0,
  `DEFAULT_THRESHOLD = 1.0`).
- `traits` rendered nowhere: `context_builder.py:352-360` `_agent_line` (core bucket `:124-129`);
  other-agent lines `_node_line` (`:425`); `graph/serializer.py:146-150` off the product path.
- Write-path mechanics: `domain/writes.py:19-35` `WriteActionKind`; `writer.py:32-44` `TEMPLATE_BY_KIND`,
  `:47-58` `_VERSION_GUARDED`, `:60-68` `_LEASE_GUARDED`, `:70-79` `_GUARD_BY_KIND`, `:273-331` `_params`;
  engine-authored precedent `synthesizer.py:239-262` + `gatekeeper.py:56-60,255-306`; static templates
  auto-load (`queries.py:47`).
- Per-tick hook: `tick_engine.run_tick` (`:87-237`) after ACTIVATE (`:120-130`) / the turn loop and
  before/after `writer.seal_tick` (`:187-189`); ASLEEP agents get no turn (`:253-262`);
  `writer.py:167-176` L4 think clock is per *turn*; `_seal` (`writer.py:110-114`) bypasses
  gatekeeper/lease/audit.
- Determinism: `domain/decision.py:324-390` digest + `replay.py:54-56`; `tests/e2e/test_determinism.py`
  runs without a repository, so a repo-backed determinism test is needed.

## D39-T1. `traits` reach the S1 prompt (`C1`)

- `context_builder.py:352-360` `_agent_line`: append `traits=<t1>,<t2>` (seed order, comma-joined)
  **only when** the agent node carries a non-empty `traits` tuple; the line stays byte-identical for an
  agent without traits; `mood=`/`energy=`/`gold=` rendering unchanged.
- Tests: kael's prompt line contains `traits=lojalny,podejrzliwy` (fixture `world/demo_v1.json:4-6`);
  an agent with no traits renders the old line; re-render byte-identical; the S1 budget truncation test
  (`tests/unit/test_context_builder.py:47-64`) is re-checked/updated deliberately (core line grew).

## D39-T2. The character model in a pure function + a static template (`C2`, `C3`)

- Implement the C2 model as a pure, importable function (e.g. `domain/character.py` or an orchestrator
  helper — implementer's choice, documented) returning `(mood', energy', mood_delta)` per agent from
  `(mood, energy, was_active, spoke_target_of_agent, completed_task_by_agent)`, rounding to 4 dp and
  clamping; add unit tests for each rule, the clamp boundaries, and the "no events" drift case.
- Add `graph/cypher/write/T14_character_tick.cypher` (writes `a.mood`, `a.energy`, `a.mood_delta`,
  `a.updated_tick`, `a.version + 1` under `WHERE a.version = $expected_version + 1`, `RETURN` a row;
  no Event/Fact/traits write) + the `WriteActionKind` literal + `TEMPLATE_BY_KIND` +
  `_VERSION_GUARDED` + `_GUARD_BY_KIND` (`("Agent","agent")`) + a `_params` hook validating the numeric
  params (finite, in range) with a typed `TurnRejected`, never `ParameterMissing`.
- Tests (unit + integration, real Neo4j): the template writes the expected values and bumps `version`;
  stale `expected_version` → `Conflict(E_STALE_SNAPSHOT)` (version-guarded); a non-finite / missing
  param is refused typed; `tests/unit/test_queries.py` registry guard includes the new template.

## D39-T3. Engine-initiated per-tick update for every agent (`C4`)

- `TickEngine.run_tick` runs the character update **once per tick** for **all** agents (ACTIVE and
  ASLEEP) through `TransactionGatekeeper.commit_turn(..., actions=…)` with its own
  `turn_namespace` (e.g. `"char"`) and `lease_owner` (e.g. `"char-worker"`), using the agent's current
  version as `expected_version`; no `Writer._seal` bypass; no character write inside `TurnRunner`.
- The update reads the tick's committed actions to compute the `+0.15` terms (named target of a
  committed `SPEAK_TO`; committed `COMPLETE_TASK`) — from the tick's committed commands, not from the
  LLM payloads.
- Tests: after one tick, `energy` decayed by 0.02 for a turned agent and rose by 0.04 for an ASLEEP
  agent (integration, real Neo4j); a `SPEAK_TO` target's `mood` rises by the expected amount and
  `mood_delta` is written; a replayed character turn writes nothing (idempotent via the turn key);
  `mood_delta` becomes non-zero in `activation_signals` and `reasons[agent]` contains `"mood"` in
  `ActivationPlan`.

## D39-T4. Determinism and no regression (`C7`)

- A repo-backed determinism test (integration): two identical runs over the seeded fixture with the
  same seed produce identical agent `mood`/`energy`/`mood_delta`/`version` and identical
  `TickReport.deterministic_digest()`; the existing no-repo `tests/e2e/test_determinism.py` stays green.
- If a `TickReport` field is added (e.g. a count of character updates), it is digest-reviewed: state
  explicitly whether it is in or out of the digest; diagnostics-only counters are excluded.
- Lint/format/`mypy --strict` clean; unit/contract/e2e green except the pre-existing D25
  generator-string failure; integration+concurrency green against real Neo4j 5.26; `make audit` 0 fail;
  mock re-stamp if prompt content moved (`dirty=False`, diff shown: commit/wall + expected token
  changes only). **No provider arm** — no model-behaviour claim.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` must answer **A1–A9** with `file:line` + test name + command and
output: **A1** T1 `traits` rendering (present/absent, deterministic, budget test deliberately updated),
**A2** T2 pure model rules (all four terms, clamps, round) + `T14` template contract (params, version
guard, no Event/traits write), **A3** T2 `_params` hook typed refusal + registry guard, **A4** T3 per-tick
engine path (all agents, ACTIVE and ASLEEP, gatekeeper commit with own namespace/lease, replay
idempotent), **A5** T3 `mood_delta` live in `activation_signals` + `"mood"` reason in the activation
plan, **A6** T4 determinism (repo-backed + existing e2e), **A7** A6-style no regression (lint/format/
mypy, unit/contract/e2e, integration/concurrency, `make audit`), **A8** scope boundary (only
`domain/{models?,writes,errors}.py` if needed, `orchestrator/{context_builder,activation,tick_engine,
gatekeeper}.py`, `graph/{writer,queries}.py`, `graph/cypher/write/T14_character_tick.cypher`,
`tests/**`, `benchmarks/results` re-stamp, `docs/engineering/AUDIT_ANSWERS.md`; no `automation/**`,
`world/**`, `benchmarks/harness/**`, `TASKS.md`, `BACKLOG.md`, `README.md` edit), **A9** mock re-stamp
diff (or explicit statement that prompt content did not move).

## Out of scope

- **D37** CLI/batching parity (`gen-world`, `by_alias` bug, `traits: []` in `worldgen` stays);
  **D36-a**/`D36-b`/`D41-a`/`D35-a`.
- `goal_summary` seeding/rendering; `gold` dynamics (transfers stay in `T10`/`T11`); trait mutation;
  needs beyond mood/energy; activation threshold/gate tuning (C5 keeps the arithmetic); S1/S2 relation
  writes (D38 done); `neighbours_s2`/serializer dead readers (cleanup candidates).
- No new agent action type exposed to the LLM; no provider run; no new benchmark claim; no Event
  created by the character template.

## Definition of done

A1–A9 hold; every task has a test that fails if the fix is removed; `traits` render in the AGENT line;
the C2 model is a pure tested function; one static `T14_character_tick.cypher` template writes the
clamped `mood`/`energy`/`mood_delta` under a version guard from the tick loop for all agents through
the gatekeeper (replay-idempotent); `mood_delta` is non-zero and produces the `"mood"` activation
reason; repo-backed determinism is pinned; `make audit` 0 fail; the auditor's PASS is the only thing
that closes D39.

---

## D39 acceptance and merge record (architect, Round 79)

**Auditor verdict.** `AUDIT_REPORT.md` Round 79 (`Gate: D39`), audited commit
`cfb003c2309f959424949054707fd495f08fdfc0`, branch tip `d14c2537c976bced198a00d86b7fb98a22caf227`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`. Branch based on `de43e37`; clean;
`contains main=yes`.

**What shipped.** Character: traits in the agent context + deterministic mood/energy dynamics
(decisions C1–C7):
- **T1 traits (C1)** — `orchestrator/context_builder.py:352-365` `_agent_line` keeps the existing
  `AGENT`/name/role/`mood`/`energy`/`gold` construction and appends `traits=<t1>,<t2>` (comma-joined,
  seed order) only for a non-empty traits list; the line is unchanged for trait-less agents
  (`tests/unit/test_context_builder.py`, budget test re-checked).
- **T2 pure model (C2)** — `domain/character.py:30-60` `character_tick(mood, energy, *, was_active,
  spoke_target_of_agent, completed_task_by_agent)`: energy `-0.02` active / `+0.04` asleep (floors/caps),
  mood drift `mood - 0.05*mood`, `+0.15` named `SPEAK_TO` target, `+0.15` committed `COMPLETE_TASK`,
  clamp `[-1,1]`, 4-dp rounding, `mood_delta` returned — pure, zero I/O.
- **T2 storage (C3)** — new `graph/cypher/write/T14_character_tick.cypher:8` writes `a.mood`,
  `a.energy`, `a.mood_delta`, `a.updated_tick`, `a.version + 1` under `WHERE a.version =
  $expected_version + 1`; `WriteActionKind` literal + `TEMPLATE_BY_KIND` + `_VERSION_GUARDED` +
  `_GUARD_BY_KIND` + `_params` validation (`graph/writer.py:279-296`: finite `mood ∈ [-1,1]`,
  `energy ∈ [0,1]`, `mood_delta ∈ [-2,2]`; missing → `E_SCHEMA_MISSING_FIELD`, bad → `E_SCHEMA_TYPE`,
  typed `TurnRejected`, never `ParameterMissing`); no Event/Fact/traits write.
- **T3 engine path (C4)** — `orchestrator/tick_engine.py:221-223,349-464`: once per tick after the S1
  turn loop and before `writer.seal_tick`, sorted over all `self.agents` (ACTIVE **and** ASLEEP),
  computed from fresh `repository.agent_core` props and the tick's **committed** commands, committed
  through `TransactionGatekeeper.commit_turn(..., actions=…)` with its own namespace/lease owner
  (`char`/`char-worker`), replay-idempotent.
- **T3 mood weight live (C5)** — `activation.py` unchanged (weights/gate/threshold stay:
  `SIGNAL_WEIGHTS["mood_delta"]=1.0`, `abs ≥ 0.1`, `DEFAULT_THRESHOLD=1.0`); the existing read
  `activation_signals.cypher:13` now returns real deltas and `reasons[agent]` contains `"mood"` on
  event ticks (real-Neo4j integration test).
- **T4 determinism + no regression (C7)** — `tests/integration/test_d39_character.py:431` reseeds and
  runs two independent seeded runs: identical `mood`/`energy`/`mood_delta`/`version`/`updated_tick` for
  all agents and identical `deterministic_digest()` per tick; no `TickReport` field added.

Source files: `domain/character.py` (new), `domain/writes.py`, `graph/writer.py`,
`graph/cypher/write/T14_character_tick.cypher` (new), `orchestrator/{context_builder,tick_engine}.py`.
Tests: `tests/unit/test_d39_character.py`, `tests/unit/test_d39_storage.py`, `tests/unit/test_d39_tick.py`,
`tests/integration/test_d39_character.py`, plus `tests/unit/test_context_builder.py`, `tests/unit/test_queries.py`,
`tests/integration/test_turn_pipeline.py`, `tests/integration/test_d35_memory.py`. Gate numbers:
D39 focused unit selection `…`; full integration+concurrency `110 passed` against real Neo4j 5.26;
unit/contract/e2e `614 passed, 1 failed` (pre-existing D25 generator-string only); ruff/format/`mypy
--strict` clean (49 source files); `make audit` `0 fail` (fresh-worktree DOCX mtime WARN only). Mock
re-stamp at `6c8de06` (`dirty=False`): 30 + 40 rows, only commit/wall/token columns changed (the
intended prompt-content change). **No provider arm.**

**Human approval.** `approvals.mjs merge-approve` record `M-mxv3hcqf-cc20` (`--gate D39`), approved by
**human** under the **standing owner delegation of 2026-12-19**, bound to
`feature/d39-character-dynamics@d14c2537c976bced198a00d86b7fb98a22caf227`;
`merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `692998bdd4563ba12c38811868f784b006db133d`
(`--no-ff` of `feature/d39-character-dynamics` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d39-character-dynamics^{tree}
9be681ef73d4a32f0e329678c850e9be6419d5b3  (merge tree == branch tree)
9be681ef73d4a32f0e329678c850e9be6419d5b3
$ git diff --name-only cfb003c d14c253
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `de43e37..692998b`. **Post-merge CI: pending
verification** (owner to supply; previous green stacks: D41, D36, D35, D38).

**Post-merge.** `.worktrees/d39-character-dynamics` removed; branch
`feature/d39-character-dynamics` merged and deleted; `.worktrees/chore-d39` (branch `chore/d39`)
created; **cleanup-D39 opened**. D39 closed; the last roadmap gate **D37** (product-CLI parity,
batching, test-gap closure, query parity) promoted.

---

## cleanup-D39 acceptance and merge record (architect, cleanup Round 80)

**Auditor verdict.** `AUDIT_REPORT.md` Round 80 (`Gate: cleanup-D39`), audited commit
`638a9b8c38556145c90a35d175582bf583c15594`, branch tip `06e8ba24ec2d7e977a0a4684001f3ff7f0f3ff24`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`,
`Benchmark: neutral — no re-stamp`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.
Branch based at `7039ff7`; clean; `contains main=yes`.

**Cleanup scope.** Docs-only: `TECH_DEBT.md` (+**TD-041** unused `repo` binding in
`tests/integration/test_d39_character.py:196,286`; +**TD-042** D39 integration module header omits
the T1 seeded-prompt test at `:178`; **TD-005** refreshed — `run_tick(..., deadline_ms=5000)` still
never read, now at `tick_engine.py:121`; **TD-035** refreshed — `obs:{uuid4}` same-tick ordering note
now at `tick_engine.py:142`) and `CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`,
`Waiver: none`), plus `AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`,
`automation/**`, `tools/**`, `Makefile`, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md` change; no
cleanup deletion or refactor.

**Human approval.** `approvals.mjs merge-approve` record `M-mxv3lg0s-8623` (`--gate cleanup-D39`),
approved by **human** under the **standing owner delegation of 2026-12-19**, bound to
`chore/d39@06e8ba24ec2d7e977a0a4684001f3ff7f0f3ff24`; `merge-gate.sh --require-human-approval chore/d39`
-> `OK`.

**Merge record (no post-merge audit).** Merge commit `27da65e29140d4ead9a696e844e0ef366bb926bc`
(`--no-ff` of `chore/d39` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d39^{tree}
d8a3bb7f9ce605949c4f9bd945f9f63a441c55d2  (merge tree == branch tree)
d8a3bb7f9ce605949c4f9bd945f9f63a441c55d2
$ git diff --name-only 638a9b8 06e8ba2
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `7039ff7..27da65e`. **Post-merge CI: pending
verification** (owner to supply; previous green stacks: D41, D36, D35, D38).

**Post-merge.** `.worktrees/chore-d39` removed; branch `chore/d39` merged and deleted. **No active
gate.** Last roadmap gate **D37** (product-CLI parity, batching, test-gap closure, query parity)
promoted.

---

## Gate history index

Full text (D38/cleanup-D38, D35/cleanup-D35, D36/cleanup-D36, D41/cleanup-D41, D34/cleanup-D34, D30/cleanup-D30, D33/cleanup-D33, D32/cleanup-D32, D31/cleanup-D31, D29/cleanup-D29,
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
| D38 relationship dynamics + S2 long-term memory | Round 77 | accepted; merged `ff357ee` — per-kind S2 dispatch (no collapse), `RELATIONSHIP_DELTA` → `change_relation` with target/delta guards, explicit refusals, `T8` hardening, outgoing `trust=`/`aff=` in the prompt, S1 never writes `KNOWS` | archive |
| cleanup-D38 | Round 78 | accepted; merged `7c1308e` — docs-only (TD-038/TD-039/TD-040 candidates; TD-031/TD-034/TD-036 refreshed), benchmark-neutral | archive |
| D39 character (traits in context + deterministic mood/energy dynamics) | Round 79 | accepted; merged `692998b` — `traits=` in the AGENT line, pure `character_tick` model, `T14_character_tick.cypher` under version guard, per-tick gatekeeper update for all agents, `mood_delta` live in activation | this file |
| cleanup-D39 | Round 80 | accepted; merged `27da65e` — docs-only (TD-041/TD-042 candidates; TD-005/TD-035 refreshed), benchmark-neutral | this file |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

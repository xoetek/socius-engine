# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; D36 accepted and merged; cleanup-D36 merged; D35 accepted and merged; cleanup-D35 merged; D38 accepted and merged; cleanup-D38 merged; D39 accepted and merged; cleanup-D39 merged; D37 accepted and merged; cleanup-D37 merged; D43 accepted and merged; cleanup-D43 open.** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **D36** (knowledge isolation and tick correctness) merged `6832a01` (Round 73 PASS, audited `687fa06`, branch tip `9af936d`); **cleanup-D36** merged `a02cc5c` (Round 74 PASS, docs-only, benchmark-neutral; TD-034/TD-035/TD-036 candidates); **D35** (subjective memory: belief/perception write surface + witness-scoped speech) merged `cf39936` (Round 75 PASS, audited `7d7497c`, branch tip `0941dda`); **cleanup-D35** merged `df286de` (Round 76 PASS, docs-only, benchmark-neutral; TD-037 candidate, TD-030/TD-033 refreshed); **D38** (relationship dynamics + System 2 long-term memory) merged `ff357ee` (Round 77 PASS, audited `2272eb5`, branch tip `80c251b`); **cleanup-D38** merged `7c1308e` (Round 78 PASS, docs-only, benchmark-neutral; TD-038/TD-039/TD-040 candidates, TD-031/TD-034/TD-036 refreshed); **D39** (character: traits in context + needs/mood/energy dynamics) merged `692998b` (Round 79 PASS, audited `cfb003c`, branch tip `d14c253`); **cleanup-D39** merged `27da65e` (Round 80 PASS, docs-only, benchmark-neutral; TD-041/TD-042 candidates, TD-005/TD-035 refreshed); **D37** (product-CLI parity, batching, loadable `gen-world`, benchmark honesty, test-gap closure, query parity) merged `9ba5de9` (Round 81 PASS, audited `6fb0c7a`, branch tip `2701c66`); **cleanup-D37** merged `6605b8a` (Round 82 PASS, docs-only, benchmark-neutral; TD-043/TD-044 candidates, TD-017 done); **D43** (`memory_proposals` refusals are turn-fatal — owner decision 2026-12-20: promote; architect decisions M1–M6 below) merged `6c1faee` (Round 83 PASS, audited `97c32b5`, branch tip `b8bae56`); **cleanup-D43** is the open cleanup gate. **Owner decision 2026-12-20:** an **autonomy roadmap** (agents that act on their own, without predefined tasks) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Autonomy roadmap" — ordered gates D44 (day clock + deterministic daily plans, promotes D1) → D45 (needs drive behaviour) → D46 (stimulus loop + ambient world, promotes D36-a/D14) → D47 (narrator-authored plans, promotes D2/D12) → D48 (typed world effects, promotes D3/D18 option 3/D4 slice) → D49 (movement realism, promotes D5) → D50 (living-sim evaluation + dialogue quality, promotes D13/D22/D21-a). **Nothing after D43 is authorized** until the architect promotes each gate into this file. The slide-truth roadmap (D34 → D36 → D35 → D38 → D39 → D37, plus D41) is complete; **the post-roadmap provider check has been executed** (2026-12-20, `B_d37`, clean `main` `81bc09e`, 80/80 ticks, `DeepSeek-V4.1-Flash`, `dirty=False`; artefact `benchmarks/results/external/ab-armB-d37/summary.json` untracked on `main`; numbers and caveats in `BACKLOG.md` § D17; new parked item **D43** for the turn-fatal `memory_proposals` refusals). Post-merge CI on the D30 baseline was run `50533279616` 10/10 green on `aac3206`; post-merge CI for D41 (`e3b646e`), cleanup-D41 (`06bdf2e`) and the D36 opening commits was **green 10/10** (audit, concurrency, integration, lint, shellcheck, typecheck, unit, workflow-scripts macos/ubuntu/windows) — owner-supplied job list on 2026-12-19; the Actions run id was not captured in the architect sandbox. Post-merge CI for D36 (`6832a01`), cleanup-D36 (`a02cc5c`) and the housekeeping commits was also **green** (owner report 2026-12-19: "CI all passed"). Earlier closed gates (M4–M9, X1/X2, D16, D20, D21, D23, D25, D27–D29, D31–D33 and their cleanups) are recorded in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) and the gate-history index below. Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

**Owner standing delegation (2026-12-19):** the owner granted the architect standing permission to close the remaining slide-truth roadmap gates (D35 → D38 → D39 → D37, plus each gate's cleanup) autonomously — record the human merge approval citing this delegation, merge/push after `merge-gate --require-human-approval`, and when opening a new roadmap gate choose the architect's recommended option. **Stop and wait for the owner** on anything unexpected: an auditor FAIL/PARTIAL that needs a scope change, a `BLOCKED` handoff needing a waiver/defer/revert, a merge conflict, a gate outside the recorded roadmap, a new owner decision not covered by the recorded recommended options, or a missing-evidence situation.

**Owner standing delegation — autonomy roadmap (2026-12-20):** the owner granted the architect the same standing permission for the **autonomy roadmap** (D44 → D45 → D46 → D47 → D48 → D49 → D50, plus each gate's cleanup): run the full cycle autonomously — record the human merge approval citing this delegation, merge/push after `merge-gate --require-human-approval`, and when opening a new roadmap gate choose the architect's recommended option recorded in `BACKLOG.md` § "Autonomy roadmap". **Stop and wait for the owner** on anything unexpected: an auditor FAIL/PARTIAL needing a scope change, a `BLOCKED` handoff needing a waiver/defer/revert, a merge conflict, a gate outside the recorded autonomy roadmap, a new owner decision not covered by the recorded defaults, or a missing-evidence situation.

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
| 6 | **D37** (merged `9ba5de9`; cleanup-D37 merged `6605b8a`) | Slajd 2.4 — computational scalability | product-CLI batching parity (`--batch-size`, `--scenario`), loadable `gen-world` (alias dump + adapter honours the fixture), honest `bench` (consistency computed, agents from fixture, harness in the dirty stamp), D25 label fix, CLI/unit test gaps, query parity for `repository`/`writer` |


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

Gate: D43
Worktree: .worktrees/chore-d43
Branch: chore/d43
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/chore-d43 (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md)
Lifecycle: cleanup
Merge commit: 6c1faee
Closed: 2026-12-20 — D43 accepted and merged (Round 83 PASS); cleanup-D43 now open
ImplementerWrite: —
Baseline: main `6c1faee` (D43 merged; autonomy roadmap `8053018` recorded; D37 `9ba5de9` + cleanup-D37 `6605b8a` merged; survey 2026-12-20 @ `b3bc07d`)






---

# D43 (active) — `memory_proposals` refusals are turn-fatal (post-roadmap provider observation)

**Owner decision (2026-12-20):** promote D43 (proposed by the architect from the post-roadmap
provider run `B_d37`; `BACKLOG.md` § D43) and proceed with the recommended shape. **Decisions
(architect, recorded explicitly):**
- **M1 (option a — drop, don't fail the turn).** An invalid `memory_proposals` entry is **dropped and
  recorded**, and the rest of the decision commits normally. Drop-eligible codes:
  `E_PREDICATE_NOT_ALLOWED` (predicate ≠ `KNOWS_ABOUT`), `E_REF_UNKNOWN_NODE` on `target_id` or
  `evidence_event_id`, `E_UNSUPPORTED_KIND` (a kind outside `BELIEF`/`OBSERVATION`). **`TRUTH_FACT`
  stays a whole-turn refusal** (`E_TRUTH_FACT_FORBIDDEN`) — a model attempting an objective-truth write
  is a policy signal and must not be silently swallowed. This **replaces the enforcement half of
  D35-A1** (which refused the whole turn); the writable set is unchanged (only `KNOWS_ABOUT`).
- **M2 (option b — the schema tells the truth, refined after the survey).** The `json_object` hint
  *already* says `predicate tylko "KNOWS_ABOUT"` (`turn.py:744-746`); the lie is the **JSON-schema
  enum** at `domain/actions.py:105`, which still advertises five predicates. Narrowing that enum to
  `Literal["KNOWS_ABOUT"]` would make a wrong predicate a *schema* error (E_SCHEMA_ENUM → whole-turn
  rejection, worse than today). So: `MemoryProposal.predicate` becomes a **permissive non-empty
  string** whose JSON-schema **description** names `KNOWS_ABOUT` as the only writable predicate, and
  the writable set stays single — a wrong predicate now parses, is dropped (M1) and is counted.
- **M3 (no extra predicates).** `FEELS_ABOUT`/`OWNS`/`WITNESSED`/`AT_LOCATION` are **not** mapped
  (D35-a stays parked); `assert_fact` unchanged.
- **M4 (telemetry, digest-neutral).** New diagnostics-only counters on `AgentTurnReport`:
  `dropped_proposals` (int) and `dropped_proposal_reasons` (dict `code → count`), added to the nested
  digest-exclusion set (`domain/decision.py:346-361`) exactly like the D41 fields; reuse the
  `test_d41_decision_contract.py:524-567` digest-neutrality pattern.
- **M5 (rider, small).** The commit-time `TurnRejected` report builder (`turn.py:1090-1114`) drops
  `rejected_attempts`, `events_*` and `transport_cause` — fill them in like the other builders so the
  recorded rejection is visible on the report.
- **M6 (evidence — a recorded provider pair).** Base arm on the branch base commit and treatment arm
  on the implementation commit, same harness/params as `B_d37` (`ab_external.py --arm … --ticks 80
  --seed 42 --capture-rejections`, `deepseek-flash`, clean tree). Target: no turn degraded or
  multi-attempt because of a drop-eligible `memory_proposals` code; multi-attempt turns not worse than
  the base arm; `TRUTH_FACT` refusals (if any) still visible. Single seed, single provider — no
  distribution claim.

## Where this gate starts (read from the tree 2026-12-20, `main` @ `b3bc07d`, survey in [`SRC_SURVEY.md`](SRC_SURVEY.md))

- **One shared refusal function, two callers, no drop path.** `orchestrator/validators.py:44-102`
  `memory_proposal_rejection(proposal, ctx, *, index)` returns `(code, pointer, hint)` for:
  `TRUTH_FACT` (`:58-63`), kind not BELIEF/OBSERVATION (`:64-69`, unreachable through the pydantic
  model), predicate ≠ `KNOWS_ABOUT` (`:70-76`), unknown/absent `target_id` (`:77-85`),
  missing/unknown `evidence_event_id` (`:86-101`). Callers: `SemanticValidator.validate`
  (`validators.py:326-350`, repairable failure → an attempt is spent) and
  `to_validated_actions` (`gatekeeper.py:96-99`, `raise TurnRejected(rejection[0])` → degraded turn).
- **Whole-turn fatality.** `MAX_ATTEMPTS = 3` (`turn.py:59`); after three rejections the decision is
  discarded and the report is `degraded=True, action_type="WAIT"` (`turn.py:1052-1077`); a commit-time
  `TurnRejected` is caught at `turn.py:1088-1114` and also degrades the turn.
- **The schema advertises five predicates.** `domain/actions.py:105` `predicate:
  Literal["KNOWS_ABOUT","FEELS_ABOUT","OWNS","WITNESSED","AT_LOCATION"]`, handed to the provider at
  `turn.py:817-822` (and `tick_engine.py:197`); the `json_object` hint at `turn.py:744-747` already
  says `KNOWS_ABOUT` only.
- **`TRUTH_FACT` at schema level** is `AgentDecision._consistency` (`decision.py:254-257`) surfaced by
  `GrammarValidator` as `E_TRUTH_FACT_FORBIDDEN` (`validators.py:42,234-236`); >4 proposals is a schema
  failure (`decision.py:258-259`).
- **Measured cost (`B_d37`, 2026-12-20 @ `81bc09e`, 80 ticks, `deepseek-flash`).**
  `E_PREDICATE_NOT_ALLOWED [/memory_proposals/0/predicate]` 10, `E_REF_UNKNOWN_NODE
  [/memory_proposals/0/target_id]` 4, `…/evidence_event_id` 3 → 17 of 51 attempts, 18/24
  multi-attempt turns, 5 degraded; repair outcomes: `E_PREDICATE_NOT_ALLOWED` 7 recovered / 3
  degraded, `E_REF_UNKNOWN_NODE` 4 recovered / 2 degraded.
- **Tests that pin whole-turn fatality and must be rewritten deliberately:**
  `tests/integration/test_d35_memory.py:253-280,340-366` (`degraded is True`, `decision is None`, no
  writes) and `tests/unit/test_d35_memory.py:233-256` (`to_validated_actions` raises `TurnRejected`
  for all four invalid cases). The hint test `tests/unit/test_d35_memory.py:340-353` constrains the
  hint text.
- **Digest surface.** `AgentTurnReport` diagnostics `decision.py:147-174`; digest exclusion nested
  block `decision.py:346-361`; several tests recompute digests over recorded traces
  (`tests/unit/test_ab_external.py:72`, `test_replay_view.py:32`, `test_tick_engine.py:64`).

## D43-T1. Drop, don't fail the turn (M1)

- `SemanticValidator.validate` no longer fails on the drop-eligible memory codes (predicate, target,
  evidence, kind) — those checks stay in `memory_proposal_rejection` for the mapping stage (and for
  `TRUTH_FACT`, which keeps failing the turn at schema level).
- `gatekeeper.to_validated_actions` maps only valid proposals to `knows_about` and **drops** the
  invalid ones, recording `(index, code)` for telemetry; it no longer raises `TurnRejected` for a
  drop-eligible code. `TRUTH_FACT` refusal stays where it is.
- Tests: a decision with a valid action + an invalid proposal (`FEELS_ABOUT`, unknown target, unknown
  evidence) **commits the action**, writes no `KNOWS_ABOUT` for the bad entry, and reports
  `degraded=False`; two proposals (one valid, one invalid) → the valid one writes and the invalid one
  is dropped; `TRUTH_FACT` still refuses the turn (`E_TRUTH_FACT_FORBIDDEN`); the D35 integration tests
  `:253-280,340-366` are rewritten to the new contract (not deleted).

## D43-T2. The schema tells the truth (M2)

- `domain/actions.py:105`: `predicate: NonEmpty` (permissive) with `Field(description=…)` naming
  `KNOWS_ABOUT` as the only writable predicate; the JSON-schema output is asserted in a test (no
  five-value enum, the description present). `turn.py:744-747` hint stays as it is (it already says
  `KNOWS_ABOUT` only) — a test pins both.
- `memory_proposal_rejection` keeps the predicate check (now reachable for any non-`KNOWS_ABOUT`
  string) and its typed code `E_PREDICATE_NOT_ALLOWED`.
- Tests: `MemoryProposal(predicate="FEELS_ABOUT")` and `predicate="WHATEVER"` both parse; the
  decision is accepted with the proposal dropped (T1); the schema handed to the model has no enum of
  five predicates and carries the `KNOWS_ABOUT`-only description.

## D43-T3. Telemetry counters (M4)

- `AgentTurnReport` gains `dropped_proposals: int = Field(0, ge=0)` and
  `dropped_proposal_reasons: dict[str, int] = Field(default_factory=dict)`; both added to the nested
  digest-exclusion set (`decision.py:346-361`); every report builder (`turn.py:846-857,877-888,
  1052-1077,1090-1114,1126-1145`) passes them.
- Tests: a turn with one dropped proposal reports `dropped_proposals=1` and
  `dropped_proposal_reasons={"E_PREDICATE_NOT_ALLOWED": 1}`; the digest is unchanged by the counters
  (D41 template `test_d41_decision_contract.py:524-567`); recorded-trace digest tests stay green.

## D43-T4. Commit-time rejection report completeness (M5)

- `turn.py:1090-1114`: the `TurnRejected`-at-commit report builder fills `rejected_attempts`,
  `events_kept`/`events_dropped`, `transport_cause` (like the other builders); one test pins that a
  commit-time refusal is visible on the report.

## D43-T5. Recorded provider pair (M6)

- Base arm on the branch base commit and treatment arm on the implementation commit, clean
  (`dirty=false`), same command shape as `B_d37` (80 ticks, seed 42, `deepseek-flash`,
  `--capture-rejections`); commit both `summary.json` files under
  `benchmarks/results/external/ab-armB-d43-base/` and `…/ab-armB-d43/` (traces stay gitignored).
- Report in `AUDIT_ANSWERS.md`: base vs treatment turns/degraded/multi-attempt, rejection-detail
  counts for the drop-eligible codes (base: 17 of 51 attempts), `TRUTH_FACT` count, and the honest
  single-seed/single-provider caveat. Target: **zero degraded turns and zero multi-attempt turns
  caused by a drop-eligible memory code** in the treatment; multi-attempt turns not worse than base.

## D43-T6. No regression and scope boundary

- `ruff check .`, `ruff format --check .`, `mypy --strict src/socius_engine/{domain,graph,orchestrator,inference}`
  clean; unit/contract/e2e green (currently `671 passed`); integration/concurrency green against real
  Neo4j 5.26 (112+); `make audit` 0 fail; mock summaries re-stamped only if prompt/schema content
  moved (state which).

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` must answer **A1–A9**: **A1** T1 drop semantics (valid action
commits, invalid proposal dropped, no write for it, `degraded=False`), **A2** T1 `TRUTH_FACT` still
turn-fatal, **A3** T2 schema permissive + description / hint pinned, **A4** T3 telemetry counters +
digest neutrality + report builders, **A5** T4 commit-time report completeness, **A6** T5 provider
pair (numbers + caveat), **A7** no regression (lint/format/mypy, unit/contract/e2e,
integration/concurrency, `make audit`), **A8** scope boundary (only
`orchestrator/{validators,gatekeeper,turn}.py`, `domain/{actions,decision}.py`,
`benchmarks/results/external/ab-armB-d43*/summary.json`, `tests/**`, `docs/engineering/AUDIT_ANSWERS.md`;
no `automation/**`, `world/**`, `benchmarks/harness/**`, `TASKS.md`, `BACKLOG.md`, `README.md` edit),
**A9** determinism (`tests/e2e/test_determinism.py` + recorded-trace digest tests green).

## Out of scope

- Mapping the four non-writable predicates to real edges (D35-a); `assert_fact`; S2 proposal paths
  (S2 passes explicit actions and never hits the memory mapping); the `MAX_ATTEMPTS`/budget policy;
  `dialogue requires action SPEAK_TO` schema class (measured 6× in `B_d37` — separate, not this gate);
  `max_tokens` truncations; activation/character/relations/CLI changes.
- No prompt rewrite beyond the schema description; no new action type; no digest-affecting field.

## Definition of done

A1–A9 hold; an invalid `memory_proposals` entry is dropped and counted, never a turn failure, while
`TRUTH_FACT` still fails the turn; the schema and hint both name `KNOWS_ABOUT` as the only writable
predicate; the counters are digest-neutral and visible on the report; the commit-time rejection report
is complete; the recorded provider pair shows the drop-eligible classes no longer degrading turns;
`make audit` 0 fail; the auditor's PASS is the only thing that closes D43.

---

## D43 acceptance and merge record (architect, Round 83)

**Auditor verdict.** `AUDIT_REPORT.md` Round 83 (`Gate: D43`), audited commit
`97c32b5073f51885f2054e60ce240dbd4edeb2cf`, branch tip `b8bae56987ae611574f9395c22cf60dc4562b147`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`. Branch based on `b26151f`; clean;
`contains main=no` by main-side docs commits only.

**What shipped.** `memory_proposals` refusals are no longer turn-fatal (decisions M1–M6):
- **T1 drop, don't fail (M1)** — `orchestrator/validators.py:327-352` `SemanticValidator.validate`
  refuses only `TRUTH_FACT`; `orchestrator/gatekeeper.py:90-125` `to_validated_actions` **drops** every
  non-`TRUTH_FACT` rejection, records `(index, code)` and still maps the valid proposals;
  `TransactionGatekeeper.commit_turn` collects drops and resets them on conflict regenerate.
- **T1 `TRUTH_FACT` still whole-turn fatal** — schema consistency unchanged (`decision.py:254-257`),
  semantic refusal kept (`validators.py:330-352`), `TurnRejected(E_TRUTH_FACT_FORBIDDEN)`
  (`gatekeeper.py:105-109`); tests pin `attempts == 3, degraded=True`.
- **T2 truthful schema (M2)** — `domain/actions.py:105-107` `MemoryProposal.predicate` is a `NonEmpty`
  string whose JSON-schema description names `"KNOWS_ABOUT"` as the only writable predicate (no enum);
  `E_PREDICATE_NOT_ALLOWED` still fires for any other string (`validators.py:71-77`).
- **T3 telemetry (M4)** — `AgentTurnReport` gains `dropped_proposals` + `dropped_proposal_reasons`
  (`decision.py:171-174`), both in the nested digest-exclusion set (`:350-368`), passed by all five
  report builders, digest-neutrality pinned.
- **T4 commit-rejection report (M5)** — the `except TurnRejected` builder now carries
  `rejected_attempts`, `events_kept/dropped`, `transport_cause` (`turn.py:1096-1128`).
- **T5 recorded provider pair (M6)** — base `B_d43_base` at `b26151f` / treatment `B_d43` at `6d4ac90`,
  both `dirty=false`, 80/80 ticks, seed 42, `DeepSeek-V4.1-Flash`:

| | turns | degraded | multi-attempt | attempts |
|---|---|---|---|---|
| `B_d43_base` | 23 | 4 (1 `E_PREDICATE_NOT_ALLOWED`, 1 `E_SCHEMA_TYPE`, 1 `E_CYPHER_LEAK`, 1 `E_STALE_SNAPSHOT`) | 18 | 48 |
| `B_d43` | 19 | **0** | **4** | 23 |

  Base memory-proposal rejections: 11 `E_PREDICATE_NOT_ALLOWED`, 4 `E_REF_UNKNOWN_NODE`
  (target/evidence). Treatment: those classes gone from the failure column; the 4 remaining
  multi-attempt turns are `E_VERB_UNSUPPORTED` ×3 + `E_TRUNCATED` ×1 (not memory-code caused).
  Single seed, single provider — no distribution claim.

Source files: `domain/{actions,decision}.py`, `orchestrator/{gatekeeper,turn,validators}.py`.
Tests: `tests/unit/test_d43_memory_proposals.py` (new), `tests/unit/test_d35_memory.py` and
`tests/integration/test_d35_memory.py` rewritten to the new contract. Gate numbers: unit/contract/e2e
`680 passed` (0 failed), integration/concurrency `112 passed` against real Neo4j 5.26,
ruff/format/`mypy --strict` clean (49 files), `make audit` `0 fail`. Mock re-stamped; the two
`ab-armB-d43*/summary.json` are tracked.

**Human approval.** `approvals.mjs merge-approve` record `M-mxvookmc-098e` (`--gate D43`), approved by
**human**, bound to `feature/d43-memory-proposals@b8bae56987ae611574f9395c22cf60dc4562b147`
("explicit human approval (chat: merge and begin the roadmap)");
`merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `6c1faee96c55f20345aeaba29c85b04961aa6b83`
(`--no-ff` of `feature/d43-memory-proposals` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d43-memory-proposals^{tree}
a2905a94cb03dcc090f2320d4ca59e3d040e92c9  (merge tree)
b2941945c751b934a954a8ffeaec5b680efa560e  (branch tree — differs by main-side docs only)
$ git diff --name-only feature/d43-memory-proposals HEAD
docs/engineering/BACKLOG.md   # autonomy roadmap 8053018 (main-side, +99 lines)
docs/engineering/TASKS.md     # autonomy pointer 8053018 (main-side, 1 line)
$ git diff --name-only 97c32b5 b8bae56
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `8053018..6c1faee`. **Post-merge CI: pending
verification** (owner to supply).

**Post-merge.** `.worktrees/d43-memory-proposals` removed; branch `feature/d43-memory-proposals`
merged and deleted; `.worktrees/chore-d43` (branch `chore/d43`) created; **cleanup-D43 opened**. D43
closed; **autonomy roadmap** (owner decision 2026-12-20, `BACKLOG.md` § "Autonomy roadmap") begins with
**D44** (day clock + deterministic daily plans, promoting D1) after cleanup-D43.

---

## Gate history index

Full text (D37/cleanup-D37, D39/cleanup-D39, D38/cleanup-D38, D35/cleanup-D35, D36/cleanup-D36, D41/cleanup-D41, D34/cleanup-D34, D30/cleanup-D30, D33/cleanup-D33, D32/cleanup-D32, D31/cleanup-D31, D29/cleanup-D29,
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
| D39 character (traits in context + deterministic mood/energy dynamics) | Round 79 | accepted; merged `692998b` — `traits=` in the AGENT line, pure `character_tick` model, `T14_character_tick.cypher` under version guard, per-tick gatekeeper update for all agents, `mood_delta` live in activation | archive |
| cleanup-D39 | Round 80 | accepted; merged `27da65e` — docs-only (TD-041/TD-042 candidates; TD-005/TD-035 refreshed), benchmark-neutral | archive |
| D37 product-CLI parity, batching, gen-world, bench honesty, D25 label, query parity | Round 81 | accepted; merged `9ba5de9` — `--batch-size` wired, `scale` scenario, loadable `gen-world`, computed `consistency_ok`, D25 generator label fixed (unit suite fully green), CLI smoke tests, no inline Cypher in repository/writer | archive |
| cleanup-D37 | Round 82 | accepted; merged `6605b8a` — docs-only (TD-043/TD-044 candidates; TD-017 done), benchmark-neutral | archive |
| D43 `memory_proposals` refusals turn-fatal | Round 83 | accepted; merged `6c1faee` — drop+record invalid proposals, truthful `predicate` schema, digest-neutral drop telemetry, commit-rejection report, provider pair (base 4 degraded/18 multi → treatment 0/4) | this file |
| cleanup-D43 | — | open (cleanup gate) | this file |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; D36 accepted and merged; cleanup-D36 merged; no active gate.** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **D36** (knowledge isolation and tick correctness) merged `6832a01` (Round 73 PASS, audited `687fa06`, branch tip `9af936d`); **cleanup-D36** merged `a02cc5c` (Round 74 PASS, docs-only, benchmark-neutral; TD-034/TD-035/TD-036 candidates); **no active gate** (owner decision: **D35 → D38 → D39 → D37** follow in order, then one quick provider run). Post-merge CI on the D30 baseline was run `50533279616` 10/10 green on `aac3206`; post-merge CI for D41 (`e3b646e`), cleanup-D41 (`06bdf2e`) and the D36 opening commits was **green 10/10** (audit, concurrency, integration, lint, shellcheck, typecheck, unit, workflow-scripts macos/ubuntu/windows) — owner-supplied job list on 2026-12-19; the Actions run id was not captured in the architect sandbox. Earlier closed gates (M4–M9, X1/X2, D16, D20, D21, D23, D25, D27–D29, D31–D33 and their cleanups) are recorded in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) and the gate-history index below. Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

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
| 3 | D35 | Slajd 1.3 — subjective memory: facts vs beliefs, mistakes, lies, gossip | belief/perception write surface (`memory_proposals`, `T3`/`T7`), witness-scoped speech |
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

Gate: cleanup-D36 (merged)
Worktree: none — merged at `a02cc5c` and removed
Branch: chore/d36
Contract root: main (this file and BACKLOG.md)
Evidence root: main (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md; the chore worktree was removed after merge)
Lifecycle: merged
Merge commit: a02cc5c
Closed: 2026-12-19 — cleanup-D36 accepted and merged; no active gate
ImplementerWrite: —
Baseline: main `a02cc5c` (D36 `6832a01` + cleanup-D36 `a02cc5c` merged; D41 `e3b646e` + cleanup-D41 `06bdf2e` merged; survey 2026-12-19 @ `a4780e8`)

---

# D36 (active) — Knowledge isolation and tick correctness

**Owner decisions (2026-12-19):** D36 is slide-truth roadmap position 2. Three decisions bound this
gate: **(A1)** location scope is implemented in the Cypher visibility filter — a `visibility='LOCATION'`
node is admitted only when the agent has an open `LOCATED_IN` edge to that location; **(B-a)** the
anti-starvation floor stays (it is the engine's liveness guarantee) and slide 3.1 is reworded to
"stimulated agents wake first; a silence ceiling guarantees liveness" (recorded in `BACKLOG.md` § D42);
**(C)** the tick-plumbing riders from the earlier D36 brief (`stage_ms`/`conflicts`/`commit_tx_id`,
`on_tick_end`, batched-branch guard, `expected_graph_version`, `T7` `owner_id`) are parked explicitly
as **D36-b** in `BACKLOG.md`, not silently dropped.

## Where this gate starts (read from the tree, 2026-12-19, `main` @ `a4780e8`, survey in [`SRC_SURVEY.md`](SRC_SURVEY.md))

- **Renderer fails open twice.** `context_builder.py:156-157` `_authorised` returns `list(ctx.nodes)`
  **unfiltered** when `agent_key` is absent from the slice; `context_builder.py:108,121` builds `KRAW`
  edge lines from the **raw** `ctx.edges` while `_authorised` filters nodes only. The only
  `_authorised` coverage is the positive path (`tests/unit/test_context_builder.py:110-120`).
- **Section choice is not a knowledge split.** `context_builder.py:97-102` picks `PRAWDA` vs
  `PRZEKONANIA` from `fact.truth` alone; `_prov` (`:248-256`) emits `vis=/src=/t=` with no belief
  provenance. `graph/serializer.py:79-121,192-199` (the only renderer with `learn=`/belief class) is
  off the product path (`graph/retriever.py:55-60` has no callers).
- **No location scope exists.** No `LOCATION` branch in `graph/cypher/read/ego_vis_d{1,2,3}.cypher`
  (`queries.py:70-95` `ego_subgraph_params` has no location parameter); `turn.py:479` fixes
  `allowed_visibility=("PUBLIC",)`. `location_key` already exists on graph entities
  (`domain/models.py:156,172`, set in `graph/seed.py:131,147,215,224`), and agents' positions are
  open `LOCATED_IN` edges (`graph/seed.py:281-288`), so the filter needs no new schema.
- **S2 retrieves wider than any agent.** `synthesizer.py:186-187` uses
  `allowed_visibility=["PUBLIC","LOCATION","GROUP"]` with **no** `group_keys`; `synthesizer.py:210-212`
  backfills evidence to **all** Fact/Event keys in the snapshot when the model cites none (up to 16).
- **Activation fails open on a read error.** `tick_engine.py:276-281` swallows a raising
  `activation_signals` read into `signal_errors` and returns `{}`; `activation.py:78-80` then falls
  into `_default_plan`, whose `default_state = CognitiveState.ACTIVE` (`activation.py:55`) makes
  **every** agent wake. `repository is None` (harness) takes the same path.
- **State never advances.** `tick_engine.py:67,104` passes `self._states` (always `{}`), so
  `plan.state` is ACTIVE for everyone, the `ASLEEP` gate (`activation.py:93-99`) is unreachable and the
  `ROUTINE` branch (`tick_engine.py:242-252`) never executes; `mood_delta` is never written (out of
  scope here, recorded in the survey).
- **Stimulus text is dropped on ingest.** `tick_engine.py:84-98` builds
  `ObservationEvent(kind="SYSTEM", source="adapter", actor_id=str(raw.get("agent_id") or ""))` —
  `raw["summary"]` is lost, `target_ids`/`location_id` are not carried, and an empty `actor_id`
  violates the `NonEmpty` field (`domain/decision.py:44-65`) outside the try. The prompt's `ZDARZENIA`
  comes only from `repository.recent_events` (`turn.py:512`), so a woken agent never sees why.
- **Owner-decided wording.** Slide 3.1 as written ("only stimulated agents wake") is false because
  `activation.py:208-213` forces a wake at `max_silence_ticks + _stagger(agent)` (10–19 ticks) and
  `activation.py:81-83` counts an event's actor as stimulated. Decision **B-a**: keep the floor, reword
  the slide (no code change in this gate).
- **D41 already landed** the unsupported-`INTERACT_WITH`-verb guard (`SUPPORTED_INTERACT_VERBS`,
  `E_VERB_UNSUPPORTED`) — do not re-specify it. See `SRC_SURVEY.md` finding 8 for the D41 symbol map.

## D36-T1. The renderer fails closed (missing root, unfiltered edges)

- `orchestrator/context_builder.py:150-171` `_authorised`: when `agent_key` is not in `ctx.nodes`, the
  authorised node set is **empty**. Delete the `list(ctx.nodes)` fallback at `:156-157`.
- `context_builder.py:108,121` (`KRAW` / `_edge_line`): render an edge only when **both** endpoints are
  in the authorised node set.
- Tests: (a) `ContextBuilder.build` on a slice that lacks the root renders **no** node line and never
  the `SECRET` node in that slice; (b) an edge from an authorised node to a withheld node never
  appears in the rendered text (assert on the raw text, not just node lines).

## D36-T2. `PRAWDA`/`PRZEKONANIA` by belief edge, with `learn=`/`via=` provenance

- A Fact renders under `PRZEKONANIA` when the **only** reason it is in the slice is a
  `KNOWS_ABOUT`/`PERCEIVED` edge from the root (`learned_tick <= tick`); facts admitted by `PUBLIC`
  visibility or `owner_id == agent_key` render under `PRAWDA`. The `fact.truth`-only split
  (`context_builder.py:97-102`) is **replaced**, not added to.
- `_prov` (`context_builder.py:248-256`) keeps `vis=/src=/t=` and appends `learn=<learned_tick>` +
  `via=<KNOWS_ABOUT|PERCEIVED>` when the node is reached by a belief edge, and `via=<PUBLIC|OWNER|GROUP|self>`
  otherwise, in that fixed order. No other prompt-text change.
- Tests: a believed `SECRET` fact renders under `PRZEKONANIA` with `learn=` and `via=KNOWS_ABOUT`; a
  `PUBLIC` fact is unchanged in `PRAWDA`; the existing `test_context_builder.py:84` provenance
  assertion is updated to the new format; rendering stays byte-deterministic across two builds.

## D36-T3. `LOCATION` scope in the visibility filter (owner decision A1)

- Add a `LOCATION` branch to `graph/cypher/read/ego_vis_d{1,2,3}.cypher` at **both** hop levels: a node
  with `visibility = 'LOCATION'` is admitted iff the agent has an open `LOCATED_IN` edge to a
  `Location` whose `key` equals the node's `location_key` (same tick-validity rules the other branches
  use: `valid_from_tick <= $tick`, `valid_to_tick IS NULL OR > $tick`).
- `turn.py:479` keeps `allowed_visibility=("PUBLIC",)`; this is a visibility-driven branch, not an ACL
  widening. No change to `group_keys` plumbing.
- Integration tests against real Neo4j 5.26: a `LOCATION` fact/item at the agent's current location is
  visible in the retrieved slice **and** in the rendered prompt; the same node is invisible when the
  agent's `LOCATED_IN` points to another location (or is absent); the hidden node never appears in
  the prompt text. `tests/unit/test_queries.py` guards the registry.

## D36-T4. S2's snapshot is never wider than the reflecting agent's

- `orchestrator/synthesizer.py:186-187`: retrieve with the reflecting agent's ACL —
  `allowed_visibility=("PUBLIC",)` plus that agent's `group_keys`; drop the unconditional
  `"LOCATION"`/`"GROUP"` widening (a `LOCATION` node is admitted only via D36-T3's location branch).
- `synthesizer.py:210-212`: when the model cites no `evidence_keys`, do **not** backfill to every
  Fact/Event key in the snapshot; an uncited proposal carries empty evidence (or is rejected — the
  implementer picks the one that keeps `validate_system2_proposal`'s contract, and says which in
  `AUDIT_ANSWERS.md`).
- Tests: on the same repository state, the S2 slice's node keys are a subset of the reflecting agent's
  slice (including a `LOCATION` node that is off-location for that agent); a proposal with no cited
  keys does not carry the whole snapshot as evidence.

## D36-T5. A signal read error fails closed

- `tick_engine.py:276-281` `_signals` → `activation.py:78-80`: when the repository is present and
  `activation_signals` raises, the tick's plan must be **empty** (zero turns, error recorded in
  `signal_errors`), never `_default_plan` all-ACTIVE.
- `repository is None` keeps the documented harness default (all ACTIVE); add an explicit test naming
  that path so the distinction is pinned rather than accidental. Existing
  `tests/e2e/test_determinism.py:45` and `tests/unit/test_activation.py:33-37` stay valid.
- Test: a repository whose `activation_signals` raises → `engine.run_tick` produces zero agent turns
  and a non-empty `signal_errors`.

## D36-T6. Activation state is real and the stimulus reaches the agent

- `tick_engine.py:104-105`: persist `self._states` from `plan.state` each tick; an agent not selected
  for a turn is recorded `ASLEEP` (or the implementer reports BLOCKED in `AUDIT_ANSWERS.md` — do not
  leave the `ASLEEP` gate and the `ROUTINE` branch dead). Tests: an agent deferred at tick N is
  `ASLEEP` at N+1 and is forced awake at the silence deadline; the `ROUTINE` branch is covered by a
  test that reaches it.
- `tick_engine.py:84-98`: keep the stimulus text — carry `raw["summary"]` into `ObservationEvent`
  (`payload={"summary": ...}` or a dedicated field, implementer's choice, documented) and carry
  `target_ids`; guard an absent/empty `agent_id` **inside** the try so `run_tick` never raises on a
  malformed adapter row.
- `orchestrator/turn.py` `prepare` (`:506-525`) + `context_builder.py` `_event_lines` (`:352-366`):
  this tick's frozen observation events that concern the agent (actor or target) must reach the
  prompt's `ZDARZENIA` with their summary. Test: an adapter row with `summary="…"` waking agent A puts
  that summary in A's rendered prompt, and not in an uninvolved agent's prompt.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` must answer **A1–A9** with `file:line` + test name + the command
and its output: **A1** T1 fail-closed renderer (both paths), **A2** T2 sections + provenance, **A3** T3
`LOCATION` scope (visible on-location / hidden off-location, integration), **A4** T4 S2 ACL parity +
no backfill, **A5** T5 signal-read fail-closed with the harness `None` path pinned, **A6** T6 state
(`ASLEEP`/`ROUTINE`) + stimulus summary in the prompt + empty-`actor_id` guard, **A7** no regression
(`ruff check`, `ruff format --check`, `mypy --strict src/socius_engine/{domain,graph,orchestrator,inference}`,
unit/contract/e2e with only the known pre-existing D25 generator-string failure, integration+concurrency
against real Neo4j 5.26, `make audit` 0 fail), **A8** scope boundary (no `src/**`/`tests/**` file outside
orchestrator context/activation/tick/synthesizer/turn, `graph/cypher/read/ego_vis_d*.cypher`,
`graph/queries.py`; no prompt/contract text change beyond the provenance fields; no `benchmarks/harness/**`,
no `automation/**`, no `TASKS.md`/`BACKLOG.md`/`README.md` edit; mock summaries re-stamped if the prompt
digest changes, with the diff shown to be commit/wall-time only beyond the intended change), **A9**
determinism (`tests/e2e/test_determinism.py` green, digest stable across two runs of the same seed).

No provider arm: D36 makes **no model-behaviour claim** — it is an isolation/activation correctness gate.

## Out of scope

- **D35** (belief writes: `KNOWS_ABOUT`/`PERCEIVED` emission, `memory_proposals`, `T3`/`T7`) — D36 reads
  provenance; it does not create it.
- **D38** relationship dynamics, **D39** traits/needs, **D37** CLI/batching parity.
- **D36-b** (parked in `BACKLOG.md`): `stage_ms`/`conflicts`/`commit_tx_id` hard-coded,
  `on_tick_end` never invoked, batched-branch skip when the runner lacks `prepare`,
  `expected_graph_version` never passed (`E_CONTEXT_STALE` unreachable), `T7_item_claim` not setting
  `owner_id`.
- **D36-a** (parked in `BACKLOG.md`): a committed `SPEAK` re-stimulating co-located listeners (needs
  the D35 witness model).
- No activation-threshold tuning, no `mood_delta` write path, no `deadline_ms` enforcement
  (reserved per TD-005), no `E_LOCATION_UNREACHABLE` validation, no deletion of dead renderers
  (`graph/serializer.py` stays; cleanup candidates go to `TECH_DEBT.md` via the cleaner).
- No provider run and no benchmark-number claim; no slide/DOCX edit in this gate (the D42 wording is
  an owner-side slide edit recorded in `BACKLOG.md`).

## Definition of done

A1–A9 hold; every task has a test that fails if the fix is removed; the renderer can no longer widen
the slice, `LOCATION` nodes are location-scoped, S2 sees no more than the agent, a failed signal read
wakes nobody, the activation state advances and the stimulus reaches the prompt; `make audit` 0 fail;
the auditor's PASS is the only thing that closes D36.

---

## D36 acceptance and merge record (architect, Round 73)

**Auditor verdict.** `AUDIT_REPORT.md` Round 73 (`Gate: D36`), audited commit
`687fa064659578d9b3d70a6fa644882910a37dec`, branch tip `9af936d9496f2a43e0e4ce9eb3251fee988fc074`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`. Branch based on contract commit `5ce55bb`; clean;
`contains main=yes`.

**What shipped.** Knowledge isolation and tick correctness:
- **T1 fail-closed renderer** — `_admission_map` returns `{}` when the agent root is absent
  (`orchestrator/context_builder.py:190-193`, replacing the `list(ctx.nodes)` fallback); edges render
  only between authorised nodes (`:101-109`).
- **T2 belief split + provenance** — `PRZEKONANIA` only for belief admission (`:131-134`, `fact.truth`
  no longer read); `_prov` emits `vis=|src=|t=|learn=<n>|via=<…>` (`:313-339`); determinism preserved.
- **T3 `LOCATION` scope (owner decision A1)** — exclusive `LOCATION` branch at every hop of
  `graph/cypher/read/ego_vis_d{1,2,3}.cypher` (`d1:11-25`, `d2:8-45`, `d3:8-70`), gated on an open
  `LOCATED_IN` edge whose `Location.key` equals the node's `location_key` with tick validity; the
  non-LOCATION branch is gated `visibility <> 'LOCATION'`; `turn.py:480` keeps `("PUBLIC",)`.
- **T4 S2 ACL parity** — `orchestrator/synthesizer.py:185-193` retrieves `PUBLIC` only with
  `group_keys=()` (exact S1 parity: no group-membership source exists in the tree); uncited proposals
  carry empty evidence, no snapshot backfill (`:214-223`).
- **T5 signal reads fail closed** — a raising `activation_signals` yields a zero-turn plan with
  `signal_errors` recorded (`orchestrator/tick_engine.py:320-332`,
  `orchestrator/activation.py:145-164`); `repository is None` keeps the documented harness all-ACTIVE.
- **T6 real state + stimulus** — `_states` persists per tick (`tick_engine.py:142`), deferred agents
  become `ASLEEP` (`activation.py:125-129`), the silence deadline still forces a wake; adapter rows
  carry `summary`/`target_ids`/`location_id` inside a per-row `try` (`tick_engine.py:32-52,106-131`);
  this tick's observations reach only the involved agent's prompt (`turn.py:507-541`).

Tests added/updated: `tests/unit/test_d36_tick.py` (485 lines), `tests/integration/test_d36_location.py`
(215), `tests/integration/test_d36_s2_acl.py` (90), `tests/unit/test_context_builder.py` (+212),
`tests/unit/test_synthesizer.py` (+65), `tests/unit/test_queries.py` (+16),
`tests/unit/test_x2_closeout.py` (truth-split expectation replaced). unit/contract/e2e
`426 passed, 1 failed` (the known pre-existing D25 generator-string failure, reproduced on `main`);
integration+concurrency `74 passed` against real Neo4j 5.26; ruff/format/`mypy --strict` clean. Mock
re-stamp at `4e96f3f` (`dirty=False`): 30 + 40 rows, only `commit`, `wall_s` and `context_tokens_*`
on the graphrag rows (the intended prompt-content change). **No provider arm** (D36 makes no
model-behaviour claim).

**Non-blocking observations carried to cleanup-D36** (for `TECH_DEBT.md`, not remediation):
(a) injected observation rows key `obs:<uuid4>` (`turn.py:527`) — same-tick adapter rows for one
agent could order by random UUID in a live run; (b) `group_keys=()` matches S1 but no
group-membership source exists (`GROUP` visibility effectively unused); (c) the `ROUTINE` branch is
reached only via an injected scheduler in the test; (d) renderer treats a missing `learned_tick` as
`0` while the Cypher filter excludes null (manually supplied slices only).

**Human approval.** `approvals.mjs merge-approve` record `M-mxv0j2h8-532f` (`--gate D36`), approved by
**human**, bound to `feature/d36-knowledge-isolation@9af936d9496f2a43e0e4ce9eb3251fee988fc074`
("explicit human approval (chat: Ok, merge)"); `merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `6832a0105eb26d361ca611b9cf0eeafe084171eb`
(`--no-ff` of `feature/d36-knowledge-isolation` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d36-knowledge-isolation^{tree}
57e18f06ecc0b2dd1d44b0f776f6e9d77b20f8b9  (merge tree == branch tree)
57e18f06ecc0b2dd1d44b0f776f6e9d77b20f8b9
$ git diff --name-only 687fa06 9af936d
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
19
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `5ce55bb..6832a01`. **Post-merge CI: pending
verification** (owner to supply the job list; previous green: 10/10 on the D41/cleanup-D41 stack).

**Post-merge.** `.worktrees/d36-knowledge-isolation` removed; branch
`feature/d36-knowledge-isolation` merged and deleted; `.worktrees/chore-d36` (branch `chore/d36`)
created; **cleanup-D36 opened**. D36 closed; the next roadmap gate **D35** (subjective memory:
belief/perception writes + witnesses) stays parked in `BACKLOG.md` until promoted. **Owner decision
(2026-12-19):** one quick provider run after the prompt-affecting roadmap gates land — recorded in
`BACKLOG.md` § D17.

---

## cleanup-D36 acceptance and merge record (architect, cleanup Round 74)

**Auditor verdict.** `AUDIT_REPORT.md` Round 74 (`Gate: cleanup-D36`), audited commit
`4f56cd54730f7ef81fc683707a261abf31b61045`, branch tip `74463b790cabdd05af8a3a26bc263b91d0522f0d`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`,
`Benchmark: neutral — no re-stamp`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.
Branch based at `2b67374`; clean; `contains main=yes` at audit start (`main` later advanced by the
architect's one-line `Lifecycle: cleanup-audit` commit `9fb7ce2`).

**Cleanup scope.** Docs-only: `TECH_DEBT.md` (+**TD-034** `context_builder._authorised:180-188` is
now a test-only wrapper over `_admission_map`; +**TD-035** `turn.py:527`/`tick_engine.py:115-117`
injected observations key `obs:{uuid4}` while `_event_lines` tie-breaks on that key, so same-tick
adapter rows can order by random UUID; +**TD-036** `context_builder.py:209-210` defaults a missing
`learned_tick` to `0` while the Cypher filter requires `learned_tick <= $tick`; all `candidate`,
register-only, no source edit) and `CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`,
`Waiver: none`), plus `AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`,
`automation/**`, `tools/**`, `Makefile`, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md` change;
no cleanup deletion or refactor. Auditor verified all three findings and that every new D36 helper is
referenced (`_int_or`, `_edge_valid_at`, `_Admission`, `_admission_map`, `_via_label`,
`_normalise_target_ids`, `fail_closed_plan`); non-blocking note: TD-035's cited
`tick_engine.py:115` is `:117` for `event_id=uuid4()`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxv0nqh4-6c3e` (`--gate cleanup-D36`),
approved by **human**, bound to `chore/d36@74463b790cabdd05af8a3a26bc263b91d0522f0d`
("explicit human approval (chat: Yes.)"); `merge-gate.sh --require-human-approval chore/d36` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `a02cc5cc3505c899a6bbe8a354c19f04548a70ee`
(`--no-ff` of `chore/d36` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d36^{tree}
9c2aaddf4b857b3a337c6f4888a1e3e969a1065c  (merge tree)
8bc0377fb13429612b9c7ef6622cee2bf0daffc4  (branch tree — differs by the main-side Lifecycle line only)
$ git diff --name-only chore/d36 HEAD
docs/engineering/TASKS.md  (main-side Lifecycle: cleanup-audit commit 9fb7ce2)
$ git diff --name-only 4f56cd5 74463b7
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
19
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `9fb7ce2..a02cc5c`. **Post-merge CI: pending
verification** (owner to supply the job list; previous green 10/10 on the D41/cleanup-D41 stack).

**Post-merge.** `.worktrees/chore-d36` removed; branch `chore/d36` merged and deleted. **No active
gate.** Next roadmap gate **D35** (subjective memory: belief/perception writes + witnesses) stays
parked in `BACKLOG.md` until promoted; a quick provider run is queued after the prompt-affecting
roadmap gates (owner decision, `BACKLOG.md` § D17).

---

## Gate history index

Full text (D41/cleanup-D41, D34/cleanup-D34, D30/cleanup-D30, D33/cleanup-D33, D32/cleanup-D32, D31/cleanup-D31, D29/cleanup-D29,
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
| D36 knowledge isolation and tick correctness | Round 73 | accepted; merged `6832a01` — fail-closed renderer, belief provenance, `LOCATION` scope, S2 ACL parity, fail-closed signal read, real activation state + stimulus to prompt | this file |
| cleanup-D36 | Round 74 | accepted; merged `a02cc5c` — docs-only (TD-034/TD-035/TD-036 candidates), benchmark-neutral | this file |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

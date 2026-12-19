# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged.** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); **no active gate**. Post-merge CI on the D30 baseline was run `50533279616` 10/10 green on `aac3206`. Earlier closed gates (M4–M9, X1/X2, D16, D20, D21, D23, D25, D27–D29, D31–D33 and their cleanups) are recorded in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) and the gate-history index below. Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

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
| 2 | D36 | Slajd 2.3 — agent knows only what it saw/heard; Slajd 3.1 — only stimulated agents wake | knowledge-isolation correctness (fail-closed renderer, provenance, location scope) + tick riders |
| 3 | D35 | Slajd 1.3 — subjective memory: facts vs beliefs, mistakes, lies, gossip | belief/perception write surface (`memory_proposals`, `T3`/`T7`), witness-scoped speech |
| 4 | D38 | Slajd 3.5 — System 2 updates long-term relations; Slajd 1.2 — relations matter | relationship dynamics + S2 kind dispatch (`RELATIONSHIP_DELTA` → `T8`) |
| 5 | D39 | Slajd 1.2 — personalities, needs, relations drive decisions | `traits` in the agent context + deterministic needs/mood/energy dynamics |
| 6 | D37 | Slajd 2.4 — computational scalability | product-CLI batching parity, loadable `gen-world`, benchmark honesty, test-gap closure |

**Known wording exception (not code):** the slide's "Event Sourcing" is not what the tree does — it
records an event log plus deterministic replay from the recorded trace, and state is a mutable
versioned graph, not a fold of events. Recommended: reword the slide to "dziennik zdarzeń +
deterministyczny replay". Optional **D40** in `BACKLOG.md` if proper event sourcing is ever wanted.

---

Gate: cleanup-D34 (merged)
Worktree: none — merged at `9d1067c` and removed
Branch: chore/d34
Contract root: main (this file and BACKLOG.md)
Evidence root: main (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md; the chore worktree was removed after merge)
Lifecycle: merged
Merge commit: 9d1067c
Closed: 2026-12-19 — cleanup-D34 accepted and merged; no active gate
ImplementerWrite: —
Baseline: main `80d2e85` (D30 `65791a0` + cleanup-D30 `182d207` merged; survey 2026-12-19 @ `80d2e85`)

---

# D34 (active) — System 2 reflection identity and honest commit

**Owner decision (2026-12-19):** first gate of the slide-truth roadmap. Slajd 3.5 claims System 2
(`MemorySynthesizer`) works asynchronously and tidies memories. Today the S2 commit collides with S1's
turn identity and silently writes nothing while being counted as committed. **This gate makes the S2
commit real, observable and honestly counted.** It makes **no** claim about what a reflection
contains and adds no new behaviour beyond that.

## Where this gate starts (read from the tree, 2026-12-19, `main` @ `80d2e85`)

- **Turn identity collides with S1.** `src/socius_engine/orchestrator/gatekeeper.py:261` builds
  `turn_id = f"{decision.session_id}:{decision.tick_id}:{decision.agent_id}"`; the S1 `TurnRunner`
  and the S2 `MemorySynthesizer` are both constructed with `session_id=f"run:{seed}"`
  (`src/socius_engine/cli/commands/run.py:87,99`); the S2 gatekeeper also shares the default
  `lease_owner="worker-0"`. `src/socius_engine/orchestrator/tick_engine.py:201-211` spawns S2 for
  `self.agents[0]` after `seal_tick`.
- **The collision is a silent no-op.** `src/socius_engine/graph/writer.py:122-128` checks
  `_TurnAudit.turn_key` first (unique constraint `migrations/V008_turn_idempotency.cypher:3`) and
  returns `WriteOutcome(replayed=True)` without writing. `src/socius_engine/orchestrator/synthesizer.py:226-236`
  discards the `TurnResult`, sets the proposal `VALIDATED`, appends it to `self.committed` and sets
  `last_committed`. The `system2_committed` counter (`run.py` → `TickReport`) therefore counts a
  no-op.
- **The commit path is untested.** `tests/unit/test_synthesizer.py:26-37` stubs the gatekeeper to
  raise/return `None`; no test commits an S2 proposal through a real `TransactionGatekeeper`/`Writer`
  and no test asserts that a `reflection` Event exists.
- **S2 digest accounting is timing-dependent.** `tick_engine.py:203-208` reads `system2_*` counters
  right after `create_task` (before the async body runs), and those counters are inside
  `TickReport.deterministic_digest()` (`src/socius_engine/domain/decision.py:312-349` excludes only
  the `system2_last_*` fields).
- **S2 version policy.** S2 runs after the tick's `seal_tick`, so a legitimate S2 commit using the
  default `strict_graph_version=True` (`gatekeeper.py:213` → `writer.py:131-141`) can be rejected
  with `E_STALE_SNAPSHOT` once the graph has advanced.
- **Benchmark stamp.** `socius bench` constructs no `MemorySynthesizer`
  (`src/socius_engine/cli/commands/bench.py:153-237`), so the mock matrix should be behaviour-neutral,
  but any `src/` change trips `tools/audit_repo.py::check_bench_artifacts` (stamp `a4291c9`), so a
  deterministic mock re-stamp is required (T6).

## D34-T1. Distinct System 2 turn identity and lease owner

- Give S2 commits a distinct turn-key namespace that cannot collide with an S1 turn for the same
  `(session, tick, agent)` — e.g. `f"{session}:s2:{tick}:{agent}"`. The exact form is the
  implementer's choice; record it in `AUDIT_ANSWERS.md`. **S1 turn ids stay byte-identical** (no
  behaviour change on the S1 path).
- The idempotency ledger must still deduplicate the *same* S2 turn: committing the same S2 turn key
  twice yields one write and one `replayed=True`.
- S2's gatekeeper must not share the S1 lease owner (distinct `lease_owner`, e.g. `s2-worker`), so
  S1 and S2 do not serialize or conflict on the agent lease for the same agent/tick.

## D34-T2. Honest System 2 commit accounting

- `MemorySynthesizer.run` inspects the `TurnResult`/`WriteOutcome`:
  - `replayed is False` on a successful commit → the proposal is `VALIDATED`, appended to
    `committed`, `last_committed` set, and `WriteOutcome`/ledger evidence recorded for the audit;
  - `replayed is True` → **not** committed: keep it out of `committed`, do not set `last_committed`,
    and record it explicitly (e.g. a `replayed` counter and a short rejection code `E_S2_REPLAYED`;
    add the `ErrorCode` only if a code is needed — a plain counter is acceptable if documented);
  - a rejected/conflict commit (`TurnRejected`/`Conflict`/exception) keeps the existing
    `rejected`/`errors` accounting and never counts as committed.
- `system2_committed` in `TickReport` reflects **real writes only**.

## D34-T3. S2 commit must not fail on the tick's graph_version; digest must not depend on S2 timing

- Make a legitimate S2 write succeed after the tick sealed and the graph advanced: choose an explicit
  policy (e.g. fresh snapshot + `strict_graph_version=False`, or a snapshot taken inside the S2 task
  and CAS-guarded per node) and state it in `AUDIT_ANSWERS.md`. The policy must keep per-node
  optimistic guards intact — no removal of `expected_version` checks.
- `TickReport.deterministic_digest()` must be independent of S2 task completion timing. Choose one
  and pin it with a test: (a) sample the `system2_*` counters from state that is stable for the tick
  being reported, or (b) move them to the tick report that owns the completed task, or (c) exclude
  them from the digest the way `system2_last_*` is excluded (`decision.py:342-349`) while keeping
  them on the report. Do not drop the counters from `TickReport`.

## D34-T4. Tests (must fail if the change is reverted)

- **Unit — identity:** an S1 turn and an S2 turn for the same `(session, tick, agent)` produce
  different `_TurnAudit.turn_key`s (call the mapping/turn construction directly; do not hard-code the
  string in the assertion beyond the chosen namespace).
- **Unit — honest accounting:** synthesizer with a stub gatekeeper returning a `TurnResult` with
  `replayed=True` → `committed == []`, replay recorded, `last_committed is None`; with
  `replayed=False` → committed recorded (complement). `system2_committed` (or its source property)
  counts only the real write.
- **Unit — digest stability:** two identical mock sessions (deterministic mock inference) produce
  the same `deterministic_digest()` with the synthesizer enabled regardless of when the S2 task
  completes.
- **Integration (real Neo4j; CI `integration` job is the verifier if Docker is unreachable):** a
  short run with the synthesizer enabled commits a `reflection` Event (`kind='reflection'`,
  `summary`, `actor_key`, `tick`) for the S2 turn with `WriteOutcome.replayed is False`; committing
  the same S2 turn key again replays (`replayed=True`) and creates no second Event.

## D34-T5. Evidence format (binding for D34)

```text
claim
file:line
test name
command + output
```

Plus: the chosen S2 turn-key form and `lease_owner`; the `AUDIT_ANSWERS.md` statement of which
policy was chosen for T3; the mock re-stamp `git diff --stat`; proof that
`benchmarks/results/measurement-v2.json` is unchanged; and the reproduction of the pre-existing D25
generator-string failure on `main`.

## D34-T6. Deterministic mock re-stamp

Run `make bench bench-ablations` on the implementation commit with a **clean** tree (`dirty=false`)
so `benchmarks/results/summary.{csv,json}` and `benchmarks/results/ablations/**` are stamped with the
gate commit. Record `git diff --stat` and confirm only mock `ScriptedInference` ran: no provider
calls, no external arms, no `benchmarks/results/external/**` change. Because `socius bench` does not
construct a `MemorySynthesizer`, record the diff and state whether it is empty (expected) or why not.

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | The S2 reflection is really written | integration test: synthesizer-enabled run → `MATCH (e:Event {kind:'reflection'})` returns the S2 event with the proposal summary; `WriteOutcome.replayed is False`; a unit/stub test pins the accounting |
| A2 | S2 and S1 identities never collide; same-turn idempotency preserved | unit test: S1 and S2 turn keys differ for the same `(session, tick, agent)`; second commit of the *same* S2 turn key → `replayed=True`, one Event |
| A3 | Honest counters | unit test: `replayed=True` → not in `committed`, `last_committed is None`, `system2_committed` unchanged; `replayed=False` → counted |
| A4 | Lease split | test or assertion: S2 gatekeeper `lease_owner` differs from S1's; no lease conflict between S1 and S2 for the same agent/tick |
| A5 | Digest independent of S2 timing | unit test: identical mock sessions → identical `deterministic_digest()` with S2 enabled; chosen mechanism stated |
| A6 | Mechanical gates | `make audit` 0 fail; `ruff check` + `ruff format --check`; strict `mypy`; unit/contract/e2e green **except** the pre-existing D25 tracked-table generator-string failure (`test_tracked_table_is_reproducible_and_labels_indistinguishable`, reproduced identically on `main`, recorded with its output; do **not** edit `measurement-v2.json`); integration/concurrency green where Docker is reachable, otherwise BLOCKED with the exact error and the CI `integration`/`concurrency` jobs named as verifier |
| A7 | Mock re-stamp | mock summaries re-stamped at the implementation commit (`dirty=false`), `git diff --stat` recorded; no provider calls; no `benchmarks/results/external/**` change; `benchmarks/results/measurement-v2.json` byte-identical |
| A8 | Scope boundary | only `src/socius_engine/orchestrator/{gatekeeper.py,synthesizer.py,tick_engine.py}`, `src/socius_engine/domain/{decision.py,errors.py}` (digest/accounting and a code only if needed), `src/socius_engine/cli/commands/run.py` (wiring only if needed), `tests/**`, `benchmarks/results/summary.{csv,json}`, `benchmarks/results/ablations/**`, `docs/engineering/AUDIT_ANSWERS.md`; **no** prompt/world/migration change, **no** S2 kind dispatch or relationship writes (D38), no `action` schema change, no thesis/DOCX, no `automation/**`, no `README.md`/`TASKS.md`/`BACKLOG.md` |

**BLOCKED, not FAIL, when:** the integration suite cannot reach Neo4j (record the exact error and name
the CI `integration` job as the verifier); no provider credentials are needed — this gate makes **no**
provider calls.

## Out of scope (explicit)

- **S2 kind dispatch and long-term relations (D38):** `RELATIONSHIP_DELTA` → `change_relation`/`T8`,
  `TASK_CREATION`, `GLOBAL_EVENT`, and choosing a real S2 context (WORLD scope or the proposal's
  `agent_id` instead of `self.agents[0]`).
- **Subjective memory (D35):** `memory_proposals`, beliefs/`KNOWS_ABOUT`/`PERCEIVED`, witness-scoped
  speech, `assert_fact`/`T3`, `T7` `owner_id`.
- **Isolation and tick riders (D36):** `_authorised` fail-closed, edge filtering, `PRAWDA`/
  `PRZEKONANIA` provenance, `expected_graph_version`, external-event ingest, batched-branch skip,
  `stage_ms`/`conflicts`, `on_tick_end`; `deadline_ms` timing enforcement stays reserved (TD-005).
- **Character state (D39):** `traits` in the prompt, needs/mood/energy dynamics.
- **CLI/batching/test gaps (D37):** `--batch-size`/`--scenario scale`, `BatchCoordinator` from
  `socius run`, `gen-world` loading, CLI tests, `bench` honesty, the pre-existing D25
  generator-string failure (recorded, not fixed here).
- No change to `make audit`, the replay contract, gate verdict semantics or the merge-authority
  rules; no cleanup deletion or refactor; no thesis/DOCX change; no provider arm.

## Definition of done

A1–A8 hold; the S2 reflection is written through the real gatekeeper/writer with a test that fails if
the identity/accounting change is reverted; `make audit` 0 fail with the mock summaries re-stamped;
the auditor's PASS is the only thing that closes D34.

---

## D34 acceptance and merge record (architect, Round 69)

**Auditor verdict.** `AUDIT_REPORT.md` Round 69 (`Gate: D34`), audited commit
`56d125046e8161a5bd490f36a04bf10e71e567f8`, branch tip `37e3620d874a83ac0a1a58dcf355928835dae51c`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`. Branch based on `main` `cb4467b`; clean;
`contains main=yes`.

**What shipped.** System 2's commit is real and honestly counted: `turn_id_for`
(`gatekeeper.py:62-73`) gives S2 `session:s2:tick:agent` and leaves S1 unchanged; S2 uses its own
`S2_LEASE_OWNER='s2-worker'` (`gatekeeper.py:50-52`, `synthesizer.py:241-243`, `run.py:86-91`);
`MemorySynthesizer.run` inspects the `WriteOutcome` — a replayed commit increments
`replayed`/`system2_replayed` and is never counted as `committed` (`synthesizer.py:249-263`,
`decision.py:295`); cumulative `system2_*` counters are excluded from
`TickReport.deterministic_digest()` while kept on the report (`decision.py:348-360`); the mock
summaries were re-stamped at `6c296ad` with **zero behavioural diff** (30 + 40 rows, `dirty=false`,
provider `mock`; `socius bench` builds no synthesizer). Tests: `tests/unit/test_d34_s2_reflection.py`
(370 lines), `tests/integration/test_d34_s2_reflection.py` (249 lines); 381 unit/contract/e2e passed
(the sole failure is the pre-existing D25 generator-string test, reproduced identically on `main`),
integration+concurrency 68 passed against a real Neo4j 5.26.

**Human approval.** `approvals.mjs merge-approve` record `M-mxuwkjvf-5e04`, approved by **human**,
bound to `feature/d34-s2-reflection-identity@37e3620d874a83ac0a1a58dcf355928835dae51c`
("explicit human approval (chat: y)"); `merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `749f5eea09c3f12cb21fe31c032544decefc867c`
(`--no-ff` of `feature/d34-s2-reflection-identity` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d34-s2-reflection-identity^{tree}
c477eab5c3e525c9988b3a8729238dc7101969b4  (merge tree == branch tree)
c477eab5c3e525c9988b3a8729238dc7101969b4
$ git diff --stat 56d1250..HEAD
docs/engineering/AUDIT_REPORT.md | 292 +++++-----  (audit artefact only)
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
17
$ python3 tools/audit_repo.py
audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `80d2e85..749f5ee`. **Post-merge CI: pending
verification** — the architect sandbox allowlists only `api.deepseek.com`, so the GitHub Actions run
on `749f5ee` could not be read here; the next host-capable session records the run id and job count
(previous green baseline: run `50533279616`, 10/10 on `aac3206`).

**Post-merge.** `.worktrees/d34-s2-reflection-identity` removed; branch
`feature/d34-s2-reflection-identity` merged and deleted; `.worktrees/chore-d34` (branch `chore/d34`)
created; **cleanup-D34 opened**. D34 closed; the next roadmap gate **D36** (knowledge isolation and
tick correctness) stays parked in `BACKLOG.md` until promoted.

---

## cleanup-D34 acceptance and merge record (architect, cleanup Round 70)

**Auditor verdict.** `AUDIT_REPORT.md` Round 70 (`Gate: cleanup-D34`), audited commit
`05c3b216292a5ee166a8d9b649634bb788953b9e`, branch tip `7ce8f2ae7f334f7266ca1f2605aa51103f5a9d2b`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`,
`Benchmark: neutral — no re-stamp`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.
Branch based at `b335c18` (current `main`); clean; `contains main=yes`.

**Cleanup scope.** Docs-only: `TECH_DEBT.md` (+**TD-031** candidate — `synthesizer.py:316-317` inside
private `_commit_outcome` is provably unreachable; register-only, no source edit) and
`CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`, `Waiver: none`), plus
`AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `automation/**`, `tools/**`,
`Makefile`, `migrations/**`, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md` change; no cleanup
deletion or refactor.

**Human approval.** `approvals.mjs merge-approve` record `M-mxux0w32-1253` (`--gate cleanup-D34`),
approved by **human**, bound to `chore/d34@7ce8f2ae7f334f7266ca1f2605aa51103f5a9d2b`
("explicit human approval (chat: Merge)"); `merge-gate.sh --require-human-approval chore/d34` -> `OK`.
(A first attempt recorded the approval under the wrong gate `D34` (`M-mxux0uha-4352`); the effective
gate for a `chore/*` branch is `cleanup-D34` and that record is the one that authorized the merge.)

**Merge record (no post-merge audit).** Merge commit `9d1067c5d1cfc01b79114deaf7ac606991e64371`
(`--no-ff` of `chore/d34` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d34^{tree}
6d268f363ca28597913f2e74fd23bdf422a4505f  (merge tree == branch tree)
6d268f363ca28597913f2e74fd23bdf422a4505f
$ git diff --stat 05c3b21..HEAD
docs/engineering/AUDIT_REPORT.md | 319 +++++-----  (audit artefact only)
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
17
$ python3 tools/audit_repo.py
audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `b335c18..9d1067c`. **Post-merge CI: pending
verification** — the architect sandbox allowlists only `api.deepseek.com`; the next host-capable
session records the run id and job count on `9d1067c` (D34 feature merge `749f5ee` and this cleanup
push are both unverified on CI for the same reason).

**Post-merge.** `.worktrees/chore-d34` removed; branch `chore/d34` merged and deleted. D34 +
cleanup-D34 closed; **no active gate**. The next roadmap gate **D36** stays parked in `BACKLOG.md`
until promoted; a degradation-fix proposal (schema/enum/transport classes from the 2026-12-19 probe
trace) is parked as **D41** in `BACKLOG.md`.

---

## Gate history index

Full text (D30/cleanup-D30, D33/cleanup-D33, D32/cleanup-D32, D31/cleanup-D31, D29/cleanup-D29,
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
| D34 System 2 reflection identity and honest commit | Round 69 | accepted; merged `749f5ee` — S2 identity (`:s2:`) + lease split, replay not counted as committed, digest S2-independent, mock re-stamp 0 behavioural diff | this file |
| cleanup-D34 | Round 70 | accepted; merged `9d1067c` — docs-only (TD-031 candidate), benchmark-neutral | this file |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

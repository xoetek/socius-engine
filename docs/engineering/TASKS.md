# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence); the README milestone/status row is written by the architect in housekeeping with the gate's merge record (D33-T5). History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates through D30 accepted; slide-truth roadmap gate 1 (D34) accepted and merged; D41 accepted and merged; cleanup-D41 merged; D36 accepted and merged; cleanup-D36 merged; D35 accepted and merged; cleanup-D35 merged; D38 accepted and merged; cleanup-D38 merged; D39 accepted and merged; cleanup-D39 merged; D37 accepted and merged; cleanup-D37 merged; D43 accepted and merged; cleanup-D43 merged; D44 accepted and merged; cleanup-D44 merged; D45 accepted and merged; cleanup-D45 merged; D46 accepted and merged; cleanup-D46 merged; D47 active (owner pass 2026-12-20).** D30 (D23 agency capability) merged `65791a0` (Round 67 PASS); cleanup-D30 merged `182d207` (Round 68 PASS, docs-only, benchmark-neutral). **D34** (System 2 reflection identity and honest commit) merged `749f5ee` (Round 69 PASS, audited `56d1250`, branch tip `37e3620`); **cleanup-D34** merged `9d1067c` (Round 70 PASS, docs-only, benchmark-neutral; TD-031 candidate); both archived in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). **D41** (decision-contract robustness: fix the measured degradation classes + a recorded provider pair) merged `e3b646e` (Round 71 PASS, audited `1d7d59d`, branch tip `eb12b23`); **cleanup-D41** merged `06bdf2e` (Round 72 PASS, docs-only, benchmark-neutral; TD-032/TD-033 candidates); **D36** (knowledge isolation and tick correctness) merged `6832a01` (Round 73 PASS, audited `687fa06`, branch tip `9af936d`); **cleanup-D36** merged `a02cc5c` (Round 74 PASS, docs-only, benchmark-neutral; TD-034/TD-035/TD-036 candidates); **D35** (subjective memory: belief/perception write surface + witness-scoped speech) merged `cf39936` (Round 75 PASS, audited `7d7497c`, branch tip `0941dda`); **cleanup-D35** merged `df286de` (Round 76 PASS, docs-only, benchmark-neutral; TD-037 candidate, TD-030/TD-033 refreshed); **D38** (relationship dynamics + System 2 long-term memory) merged `ff357ee` (Round 77 PASS, audited `2272eb5`, branch tip `80c251b`); **cleanup-D38** merged `7c1308e` (Round 78 PASS, docs-only, benchmark-neutral; TD-038/TD-039/TD-040 candidates, TD-031/TD-034/TD-036 refreshed); **D39** (character: traits in context + needs/mood/energy dynamics) merged `692998b` (Round 79 PASS, audited `cfb003c`, branch tip `d14c253`); **cleanup-D39** merged `27da65e` (Round 80 PASS, docs-only, benchmark-neutral; TD-041/TD-042 candidates, TD-005/TD-035 refreshed); **D37** (product-CLI parity, batching, loadable `gen-world`, benchmark honesty, test-gap closure, query parity) merged `9ba5de9` (Round 81 PASS, audited `6fb0c7a`, branch tip `2701c66`); **cleanup-D37** merged `6605b8a` (Round 82 PASS, docs-only, benchmark-neutral; TD-043/TD-044 candidates, TD-017 done); **D43** (`memory_proposals` refusals are turn-fatal — owner decision 2026-12-20: promote; architect decisions M1–M6 below) merged `6c1faee` (Round 83 PASS, audited `97c32b5`, branch tip `b8bae56`); **cleanup-D43** merged `853b878` (Round 84 PASS, docs-only, benchmark-neutral; TD-011 done, TD-045/TD-046 candidates); **D44** (day clock + deterministic daily plans — promotes D1) merged `15a9653` (Round 85 PASS, audited `26b67c5`, branch tip `2b046b7`); **cleanup-D44** merged `9231a06` (Round 86 PASS, docs-only, benchmark-neutral; TD-047/TD-048 candidates); **D45** (needs drive behaviour) merged `742cd2f` (Round 87 PASS, audited `08ff892`, branch tip `dc5aa01`); **cleanup-D45** merged `4c81fdf` (Round 88 PASS, docs-only, benchmark-neutral; TD-049 candidate); **D46** (stimulus loop + ambient world) merged `f992262` (Round 89 PASS, audited `d1476a4`, branch tip `c3b4969`); **cleanup-D46** merged `d4838f3` (Round 90 PASS, docs-only, benchmark-neutral; TD-050/TD-051/TD-052 candidates); **D47** (narrator-authored plans + D11/D15 riders + CI cost-hygiene rider) merged `4b95ba7` (Round 91 PASS, audited `3e48d3d`, branch tip `3e48d3d`); **cleanup-D47** merged `b0fb8d5` (Round 93 PASS, docs-only, benchmark-neutral; Round 92 FAIL was the architect's `main` advance mid-audit, remediated by conductor sync + Round 93); **D48** (typed world effects — autonomy roadmap #5, promotes D3/D18 option 3/D4 slice) merged `b61f5b0` (Round 94 PASS, audited `142f332`, branch tip `e072d48`); **cleanup-D48** merged `5115742` (Round 95 PASS, docs-only, benchmark-neutral; TD-055..TD-057 candidates); **D49** (movement realism — autonomy roadmap #6, promotes D5) merged `93a2338` (Round 96 PASS, audited `b4af883`, branch tip `e24f5de`); **cleanup-D49** merged `7cd1801` (Round 97 PASS, docs-only, benchmark-neutral; TD-058..TD-063 candidates); **D70** (provider-run efficiency — V1 prompt-diff classifier, V4 matrix workers, V5 budgets + degraded-rate reporting, V6 eligibility rule, V3 pre-run procedure, riders R-a/R-b) merged `450f920` (Round 99 PASS, audited `fefbb82`, branch tip `d1dca16`); **cleanup-D70** is the active cleanup gate; the autonomy roadmap continues D50 → D51 → D52. Roadmaps so far: D44 ✅, D45 ✅, D46 ✅, D47 ✅, D48 ✅, D49 ✅, D70 ✅ (plus cleanups). **Owner direction 2026-12-21:** an **integration roadmap** (external engines, embedding vectors, dual-mode drivers) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Integration roadmap" — ordered gates D53 → D54 → D55 → D56 → D57 → D58 → D59 → D60, **executed after the autonomy roadmap**; nothing in it is authorized until the architect promotes each gate into this file. **Owner decision 2026-12-20:** an **autonomy roadmap** (agents that act on their own, without predefined tasks) is recorded in [`BACKLOG.md`](BACKLOG.md) § "Autonomy roadmap" — ordered gates D44 (day clock + deterministic daily plans, promotes D1) → D45 (needs drive behaviour) → D46 (stimulus loop + ambient world, promotes D36-a/D14) → D47 (narrator-authored plans, promotes D2/D12) → D48 (typed world effects, promotes D3/D18 option 3/D4 slice) → D49 (movement realism, promotes D5) → D50 (living-sim evaluation + dialogue quality, promotes D13/D22/D21-a). **Nothing after D44 is authorized** until the architect promotes each gate into this file. The slide-truth roadmap (D34 → D36 → D35 → D38 → D39 → D37, plus D41) is complete; **the post-roadmap provider check has been executed** (2026-12-20, `B_d37`, clean `main` `81bc09e`, 80/80 ticks, `DeepSeek-V4.1-Flash`, `dirty=False`; artefact `benchmarks/results/external/ab-armB-d37/summary.json` untracked on `main`; numbers and caveats in `BACKLOG.md` § D17; new parked item **D43** for the turn-fatal `memory_proposals` refusals). Post-merge CI on the D30 baseline was run `50533279616` 10/10 green on `aac3206`; post-merge CI for D41 (`e3b646e`), cleanup-D41 (`06bdf2e`) and the D36 opening commits was **green 10/10** (audit, concurrency, integration, lint, shellcheck, typecheck, unit, workflow-scripts macos/ubuntu/windows) — owner-supplied job list on 2026-12-19; the Actions run id was not captured in the architect sandbox. Post-merge CI for D36 (`6832a01`), cleanup-D36 (`a02cc5c`) and the housekeeping commits was also **green** (owner report 2026-12-19: "CI all passed"). Earlier closed gates (M4–M9, X1/X2, D16, D20, D21, D23, D25, D27–D29, D31–D33 and their cleanups) are recorded in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md) and the gate-history index below. Round labels for a feature gate are `D<n>-R1`, `D<n>-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

**Owner hold (2026-12-21): LIFTED 2026-12-21** — the owner gave the pass ("Alright, so I am going to sleep and you may start doing your job"); the standing delegation below resumes for **D70 → D50 → D51 → D52 → D53–D60 → D61–D64/D68/D69/D67** (plus each cleanup). Recorded while held (owner decision 2026-12-21, under the standing delegation): the D70 brief carries the V5 degraded-rate/per-reason reporting fields and **riders R-a** (in-turn regenerate on `REGENERATE`-class `Conflict` with a fresh snapshot + one capped retry) and **R-b** (rejection detail: guard/node/expected/actual); the degradation placement names D50 (ceiling on reducible reasons + multi-seed protocol — **no 10 % per-run threshold**: owner dropped that number 2026-12-21), D51 (unmet-condition visibility), D52 (affordances gate closure) and D62 (deep `conflicts` truth).

**Owner standing delegation (2026-12-19):** the owner granted the architect standing permission to close the remaining slide-truth roadmap gates (D35 → D38 → D39 → D37, plus each gate's cleanup) autonomously — record the human merge approval citing this delegation, merge/push after `merge-gate --require-human-approval`, and when opening a new roadmap gate choose the architect's recommended option. **Stop and wait for the owner** on anything unexpected: an auditor FAIL/PARTIAL that needs a scope change, a `BLOCKED` handoff needing a waiver/defer/revert, a merge conflict, a gate outside the recorded roadmap, a new owner decision not covered by the recorded recommended options, or a missing-evidence situation.

**Owner direction (2026-12-20, recorded — not started):** the **action-channel split** (world-state typed effects vs shared-observation improv events vs private beliefs vs engine-internal state) and two new roadmap gates — **D51** (improvised acts + declarative task conditions) and **D52** (affordances + intent resolution) — are recorded in [`BACKLOG.md`](BACKLOG.md) § "Autonomy roadmap" (with the routing rule and open questions). Nothing is authorized or started.

**Owner hold (2026-12-20): LIFTED 2026-12-20** — the owner gave the pass ("Ok, you may now continue") and the delegation below resumes for D47–D52.

**Owner standing delegation — autonomy roadmap (2026-12-20):** the owner granted the architect the same standing permission for the **autonomy roadmap** (D44 → D45 → D46 → D47 → D48 → D49 → D50, plus each gate's cleanup): run the full cycle autonomously — record the human merge approval citing this delegation, merge/push after `merge-gate --require-human-approval`, and when opening a new roadmap gate choose the architect's recommended option recorded in `BACKLOG.md` § "Autonomy roadmap". **Stop and wait for the owner** on anything unexpected: an auditor FAIL/PARTIAL needing a scope change, a `BLOCKED` handoff needing a waiver/defer/revert, a merge conflict, a gate outside the recorded autonomy roadmap, a new owner decision not covered by the recorded defaults, or a missing-evidence situation.

**Owner standing delegation — all roadmaps (2026-12-21):** the owner granted the architect standing
permission to run **all three recorded roadmaps** autonomously to completion — the remainder of the
**autonomy roadmap** (D49 → D50 → D51 → D52), the **integration roadmap** (D53 → D54 → D55 → D56 →
D57 → D58 → D59 → D60), and the **post-roadmap + maintainability queue** (D61 → D62 → D63 → D64 →
D68 → D69 → D67; D66 is a pointer), **plus each gate's cleanup**. For every gate: promote it into
this file with the architect's recommended option recorded in [`BACKLOG.md`](BACKLOG.md) (and for
D51/D52 answer the recorded open questions with the architect's recommended default, recorded
explicitly in the gate's decisions at promotion), run implementer → auditor → remediation via the
conductor, record the human merge approval citing this delegation, run
`merge-gate.sh --require-human-approval`, merge/push `main`, do the contract housekeeping, open the
cleanup worktree and the next gate. **Stop and wait for the owner** on anything unexpected: an
auditor FAIL/PARTIAL needing a scope change, a `BLOCKED` handoff needing a waiver/defer/revert, a
merge conflict, a new owner decision not covered by the recorded defaults, or missing evidence.
The three roadmaps execute strictly in order; nothing outside them is authorized.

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




---

Gate: D70
Worktree: .worktrees/chore-d70
Branch: chore/d70
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/chore-d70 (CLEANUP_ANSWERS.md, TECH_DEBT.md, AUDIT_REPORT.md)
Lifecycle: cleanup
ImplementerWrite: —
Merge commit: 450f920
Closed: 2026-12-22 — D70 accepted and merged (Round 99 PASS); cleanup-D70 now open
Baseline: main `450f920` (D70 merged; cleanup-D49 `7cd1801` merged; D50 is the next gate after cleanup-D70; integration roadmap D53–D60, post-roadmap queue D61–D64/D68/D69/D67 and product-readiness riders recorded in `BACKLOG.md` — not authorized)

---

---

---

# D70 (active) — Provider-run efficiency harness (V1/V4/V5/V6 + V3 procedure + riders R-a/R-b)

**Owner decision (2026-12-21):** the provider-run efficiency track (external review, architect +
surveyor triaged, `BACKLOG.md` § "Provider-run efficiency track") is promoted as its own gate —
**D70** — immediately after cleanup-D49 and **before D50**, so the prompt-diff classifier, the
bounded matrix workers and the evidence rules speed up D50 and every prompt-affecting gate after
it. **Decisions (architect):**

- **V1 — standalone prompt-diff classifier + manifest + eligibility helper.** A deterministic tool
  under `tools/` (no network, no repo mutation) that fingerprints the prompt-affecting surface into
  a manifest: `system_prompt_sha256` (S1 `SYSTEM_PROMPT`, `turn.py:181-194`),
  capability-conditional `_structured_hint` (`turn.py:740-783`), the action JSON schema
  (`AgentDecision.model_json_schema(mode="validation")`), the S2 `S2_SYSTEM_PROMPT` +
  `_contract_hint` (`synthesizer.py:44,239`) and its proposal schema, the repair texts
  (`turn.py:443-454,1049-1059`), the fixture hash (`world/demo_v1.json`), the context/decision
  budgets (`max_context_tokens=1200`, `max_decision_tokens=1600`) and `tick`/mode (`--s2`).
  Deterministic mock-run contexts (scripted model, no provider) produce the manifest. An
  **eligibility helper** turns two manifests into the recorded verdict: a pair is mandatory iff a
  manifest hash moved, or the feature has no prior recorded activation, or it is a measurement
  gate, or digest/dispatch semantics changed (otherwise mock re-stamp with the manifest pair as
  justification).
- **V4 — bounded matrix workers in `benchmarks/harness/ab_external.py`.** `--workers` 2–4 (default
  serial), each arm on its own `NEO4J_DATABASE` (the harness has no `--database` flag today;
  derive a per-arm database name), 429/5xx backoff, deterministic sorted assembly of the
  `--assemble` output regardless of completion order, failed/incomplete arms recorded with a
  reason (never silently dropped); the serial path output is unchanged.
- **V5 — budgets and stop-rule fields in the summaries.** `summary.json` gains machine-readable
  fields: call/attempt counts, token usage **where the provider reports it** (no fabricated
  estimates), wall-clock, an `incomplete` flag with reason, and the **degraded rate + per-reason
  breakdown** (`degraded/turns`, `degraded_reasons`, `conflict_retry` when R-a is present). Report
  only — the harness does not fail an individual run on a rate; the budgets themselves are declared
  by the D50/D56 contracts. Existing summary keys keep their names and meaning.
- **V6 — eligibility rule text + V3 procedure in `WORKFLOW.md`.** Add the eligibility rule (above)
  and the gate evidence-format entry (manifest pair + activation counts; a zero activation count is
  a negative result); **V3** — the architect pre-runs the base arm from the branch-base commit on
  the host during implementer work and records base commit + manifest in the gate evidence, falling
  back to a serial pair with the reason recorded if the base drifts.
- **R-a — in-turn regenerate on `REGENERATE`-class commit `Conflict` (owner decision 2026-12-21,
  degradation).** Today a `TurnRejected` from `commit_turn` returns immediately
  (`turn.py:1114-1124`), even though `E_STALE_SNAPSHOT` carries `ConflictPolicy.REGENERATE`. On a
  `REGENERATE`-class refusal: re-prepare the turn from a **fresh snapshot** (re-read context /
  routes / versions), append the refusal detail as the repair note, and allow **one** retry within
  the same turn; no commit happened, so the turn key/idempotency must stay safe (pinned by test).
  Count `conflict_retry` separately (digest-excluded, like `system2_*`/`arrival_errors`); keep
  `TickReport.deterministic_digest()` unchanged for a no-conflict tick. **`E_TASK_REQUIREMENT_UNMET`
  is `REJECT` policy and is NOT retried** — its prevention is D51/D52.
- **R-b — rejection detail.** The rejection record names the guard that fired (global `G3`
  graph-version equality vs per-node CAS), the node key and `expected`/`actual` — `Conflict`
  already carries them (`domain/errors.py:113-141`) and `turn.py:1116` throws them away. Diagnostic
  only, digest-neutral.
- **No prompt/schema change.** R-a/R-b are orchestrator behaviour, not prompt/schema text: the V1
  manifest must show **no prompt/schema hash moved**. Because the gate is behaviour-affecting,
  recorded-pair evidence applies: **one provider pair** (base = branch base `161de51`, treatment =
  the implementation commit, 80 ticks, seed 42, `deepseek-flash`, `--s2 --capture-rejections`,
  `dirty=false`, `reset_verified=true`) reporting `E_STALE_SNAPSHOT`/degraded before→after; mock
  summaries re-stamped only if the manifest/scripted behaviour actually changed.

## Where this gate starts (read from the tree 2026-12-21, `main` @ `161de51`)

- `tools/` has `audit_repo.py`, `pages_to_docx.py`, `watch_trace.py` — the V1 classifier is a new
  standalone tool there; harness tests live at the repo root (`tests/test_ab_external.py`,
  `tests/test_ab_metrics.py`, `tests/test_d37_bench.py`).
- `ab_external.py` flags: `--arm --ticks(80) --seed(42) --s2 --capture-rejections --context-tokens
  --pause --out --force --assemble --restamp`; **no `--database`**, no `--workers`; the summary has
  no hardware / harness version / fixture hash / config / token fields; `dirty` excludes
  `benchmarks/**`; `model_resolved.id` is the alias and `.name` is the resolved model.
- `prompt_hash` is the per-turn context-text SHA-256 (`context_builder.py:76-86`) and is **inside
  `deterministic_digest()`** — do not add manifest or activation fields to
  `AgentTurnReport`/`TickReport`; a `conflict_retry` counter must be digest-excluded like
  `system2_*`/`arrival_errors`.
- `Conflict` carries `policy`, `expected`, `actual`, `holder` (`domain/errors.py:113-141`);
  `gatekeeper.commit_turn` maps `Conflict` → `TurnRejected` (`gatekeeper.py:396-413`);
  `E_STALE_SNAPSHOT` is `REGENERATE` (the `Conflict` default); `E_TASK_REQUIREMENT_UNMET` is raised
  with `ConflictPolicy.REJECT` (`writer.py`, D48-E5).
- `make audit` checks stamps only on `benchmarks/results/summary.csv` + `ablations/summary.csv`
  (`tools/audit_repo.py:352,388`) — it does not verify `external/**` stamps; `.gitignore:42-44`
  ignores raw traces under `benchmarks/results/external/*/*`.

## D70-T1. V1 classifier, manifest and eligibility helper

Standalone tool + manifest schema; deterministic mock-run manifest; eligibility helper; tests: a
prompt-string change moves the verdict, a schema-only change moves the verdict, a neutral refactor
does not; the manifest covers every field listed in V1; no network, no repo mutation.

## D70-T2. V4 bounded matrix workers

`ab_external.py` `--workers 2..4`, per-arm unique `NEO4J_DATABASE`, 429/5xx backoff, deterministic
sorted assembly, failed/incomplete arms recorded with reason; tests: parallel mock run == serial
assembly; backoff; incomplete arm recorded; serial path unchanged.

## D70-T3. V5 summary fields

`summary.json` gains call/attempt counts, token usage where available, wall-clock, `incomplete` +
reason, `degraded/turns`, `degraded_reasons`, `conflict_retry` (R-a); existing keys keep their
meaning; tests updated in `tests/test_ab_external.py` / `tests/test_ab_metrics.py`.

## D70-T4. V6 + V3 in `WORKFLOW.md`

Eligibility rule text + evidence-format entry (manifest pair, activation counts, zero = negative);
V3 pre-run procedure; docs cross-links.

## D70-T5. R-a + R-b (orchestrator)

Fresh-snapshot regenerate on `REGENERATE`-class `Conflict`, one capped retry, `conflict_retry`
counter (digest-excluded), rejection detail (guard/node/expected/actual, digest-neutral);
`E_TASK_REQUIREMENT_UNMET` never retried. Unit tests (retry succeeds, counter, no double write,
REJECT not retried, digest unchanged) + integration on real Neo4j (two-agent contention retried to
commit; retry exhausted degrades once).

## D70-T6. Evidence and regression

Provider pair (base `161de51` vs implementation commit, 80 ticks, seed 42, `deepseek-flash`, `--s2
--capture-rejections`, `dirty=false`, `reset_verified=true`) with the degraded before→after and the
single-seed caveat; V1 manifest pair proving no prompt/schema change; mock re-stamp at the
implementation commit only if the manifest/scripted behaviour changed; unit/contract/e2e +
integration/concurrency on real Neo4j; lint/format/`mypy --strict`; `make audit` 0 fail.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` answers **A1–A10**: **A1** V1 classifier + manifest schema +
deterministic mock-run contexts (field list, test names); **A2** eligibility helper (manifest diff →
verdict; tests: prompt change, schema-only change, neutral refactor); **A3** V4 matrix workers
(workers, per-arm DB, backoff, deterministic sorted assembly, failed/incomplete recorded); **A4** V5
summary fields (calls/tokens where available/wall-clock/incomplete + degraded rate + per-reason +
`conflict_retry`; existing keys unchanged); **A5** R-a regenerate (fresh snapshot, one retry cap,
`conflict_retry` counted, no double write, digest unchanged, `E_TASK_REQUIREMENT_UNMET` not retried
— unit + integration evidence); **A6** R-b rejection detail (guard/node/expected/actual recorded,
digest-neutral); **A7** V6/V3 docs (`WORKFLOW.md` rule + evidence format + procedure); **A8**
evidence: prompt manifest unchanged, mock re-stamp (or why not), recorded pair with degraded
before→after and caveat; **A9** no regression (lint/format/mypy, unit/contract/e2e,
integration/concurrency, `make audit`); **A10** scope boundary (only `tools/`,
`benchmarks/harness/**`, `benchmarks/results/**`, `docs/engineering/{WORKFLOW,AUDIT_ANSWERS}.md`,
`src/socius_engine/orchestrator/{turn,gatekeeper}.py`,
`src/socius_engine/domain/decision.py` + necessary companion edits disclosed, `tests/**`; no
`TASKS.md`, `BACKLOG.md`, `README.md`, `docs/thesis/**`, DOCX edit; no prompt/schema change; no world
behaviour; no digest-contract change).

**BLOCKED clause.** `BLOCKED` only for external causes: the provider unreachable after the harness
retries, or a policy block (a file outside `ImplementerWrite`). Record the exact command, trace
excerpt and commit; do not edit generated artefacts or weaken a check.

## Out of scope

**V2 arm reuse** (deferred to D56 if the scale matrix needs it); any digest-contract change; any
prompt/schema/world-behaviour change; an `E_TASK_REQUIREMENT_UNMET` retry (D51/D52); D50 metrics or
a degradation **threshold** (the rate is reported, not enforced — owner dropped the 10 % per-run
idea 2026-12-21); D51/D52/D62 work; the integration roadmap (D53–D60) and the post-roadmap queue.

## Definition of done

A1–A10 hold; the V1 classifier + manifest + eligibility helper, V4 matrix workers, V5 summary fields
(incl. degraded rate + per-reason + `conflict_retry`), V6/V3 in `WORKFLOW.md`, and riders R-a/R-b
(in-turn regenerate on `REGENERATE` conflicts + rejection detail, digest-neutral, `REJECT` never
retried) are implemented and test-pinned; the prompt manifest shows no prompt/schema change; the
recorded pair and (if applicable) mock re-stamp are committed; `make audit` 0 fail; the auditor's
PASS is the only thing that closes D70.

---

## D70 acceptance and merge record (architect, Round 99)

**Auditor verdict.** `AUDIT_REPORT.md` Round 99 (`Gate: D70`), audited commit
`fefbb823230d32d534a7fe3dbc80822fd1275f5b`, branch tip
`d1dca16d808363cb0a5dc7aa7631833d5ed77a8c` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.

**What shipped.** Provider-run efficiency harness (decisions V1/V4/V5/V6/V3 + riders R-a/R-b):
- **V1** `tools/prompt_manifest.py` — manifest of the prompt-affecting surface (S1 prompt +
  capability-conditional hint, action schema, S2 prompt + contract hint + proposal schema, repair
  texts, fixture SHA-256, budgets 1200/1600, ticks/mode) + deterministic mock-run contexts +
  eligibility helper; committed manifest pair `base.json == new.json` (content SHA `d0be97ac…`) —
  no prompt/schema hash moved; eligibility `pair_required: true` (`no_prior_activation`).
- **V4** `ab_external.py` `--workers 1..4`, `--matrix` per-arm `NEO4J_DATABASE` derivation, bounded
  semaphore, 429/5xx transient detection + capped deterministic backoff, failed-attempt
  partial-trace cleanup before retry (`_retry_transient(before_retry=…)`), pre-existing-output
  guard preserved, deterministic arm-sorted assembly, failed/incomplete arms recorded.
- **V5** `summary.json` + `metrics_from_reports`: `usage` (calls/attempts/provider-reported
  tokens/wall), `incomplete`/`incomplete_reason`, `degraded`, `turns`, `degraded_rate`,
  `degraded_reasons`, `conflict_retry`, `database`; existing serial keys unchanged.
- **V6/V3** `WORKFLOW.md:714-768` — eligibility rule, gate evidence-format entry (manifest pair,
  activation count, zero = negative), V3 base pre-run procedure with serial-fallback reason.
- **R-a/R-b** `turn.py` one fresh-snapshot regenerate on `REGENERATE`-class `Conflict` (restores
  speech reference, caps at one, `conflict_retry` digest-excluded, `REJECT` never retried);
  `Conflict`/`TurnRejected` carry `guard`/`node`/`expected`/`actual`/`holder`,
  `G6_read_node_version.cypher`, `_conflict_detail` recorded.
- **Evidence** — mock re-stamp at `4e9d3e9` (30/30 + 40/40 rows, 0 non-commit/wall/dirty diffs vs
  main, `dirty=False`); recorded `--s2` pair base `161de51` vs treatment `4e9d3e9`, both 80/80,
  seed 42, `DeepSeek-V4.1-Flash`, `dirty=false`, `reset_verified=true`, transport failures 0:
  degraded 33/77 (0.4286) → **14/64 (0.2188)**, `E_STALE_SNAPSHOT` 20 → 6, `conflict_retry` 8,
  treatment `usage` calls 97 / attempts 109 / tokens 403 928 + 113 835 = 517 763. Single seed,
  single provider — observability only.

**Checks (auditor round, clean tree).** `make audit` 0 fail / 1 documented DOCX-mtime WARN;
ruff/format clean (221 formatted); `mypy --strict` clean (50 files); unit/contract/e2e
**1055 passed**; targeted D70 tests 62 passed; real-Neo4j integration **152 passed** + concurrency
**6 passed**; manifest re-run byte-identical for both base and new; `--workers 5` parser error rc=2.

**Incidents recorded (no waiver).** First implementer run hit the 30-min per-role timeout (exit
143) after committing `e1998c2` and launching the treatment arm with the evidence file still
modified; the orphaned arm finished `dirty=true` with 149 `ConnectError` transport failures.
Auditor Round 98 → **FAIL** (B1 uncommitted evidence/stale stamp, B2 invalid pair, B3 real V4
mid-run retry defect on the existing-`trace.jsonl` guard, B4 missing V3 fallback record); the
auditor's post-run write-scope check then false-positived on the implementer's pre-existing
uncommitted files and stopped the loop at `scope_violation` (architect resumed with `timeout=5400`;
both sandbox PyPI requests denied per minimal-host policy). Remediation commits `4e9d3e9` (B3 fix)
and `fefbb82` (clean pair + evidence) → Round 99 PASS. **V3 deviation on me:** the architect did
not pre-run the base arm (one shared Neo4j Community DB; the implementer ran the base serially
from `/private/tmp/d70-base` at `161de51`); the serial-fallback reason is recorded in
`AUDIT_ANSWERS.md` header/A7/A8 — the architect base pre-run applies from D50's contract.

**Human approval.** `approvals.mjs merge-approve` record `M-mxxygx86-a101`, `--by human`, note:
standing owner delegation 2026-12-21 (all three roadmaps + each cleanup); D70 Round 99 PASS.
`merge-gate.sh --require-human-approval feature/d70-provider-run-efficiency` → `OK`.

**Merge record (no post-merge audit).** Merge commit
`450f9203cd9829516ef74dd6864457567bd77b90` (`--no-ff` of `feature/d70-provider-run-efficiency` into
`main`).

```text
$ git rev-parse HEAD^{tree} feature/d70-provider-run-efficiency^{tree}
64cea898fbd462016e85e192fbfbde7dc4dd7b4e  (merge tree == branch tree)
64cea898fbd462016e85e192fbfbde7dc4dd7b4e
$ git diff --name-only fefbb82..450f920
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
38
$ git ls-files benchmarks/results/external | grep d70
benchmarks/results/external/ab-armB-d70-base/summary.json
benchmarks/results/external/ab-armB-d70/summary.json
benchmarks/results/external/ab-d70-manifests/base.json
benchmarks/results/external/ab-d70-manifests/eligibility.json
benchmarks/results/external/ab-d70-manifests/new.json
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `d0dcf98..450f920`.

**Post-merge.** `.worktrees/d70-provider-run-efficiency` removed; branch
`feature/d70-provider-run-efficiency` deleted; `.worktrees/chore-d70` (branch `chore/d70`)
created; **cleanup-D70 opened**.

---

## Gate history index

Full text (D49/cleanup-D49, D48/cleanup-D48, D47/cleanup-D47, D46/cleanup-D46, D45/cleanup-D45, D44/cleanup-D44, D43/cleanup-D43, D37/cleanup-D37, D39/cleanup-D39, D38/cleanup-D38, D35/cleanup-D35, D36/cleanup-D36, D41/cleanup-D41, D34/cleanup-D34, D30/cleanup-D30, D33/cleanup-D33, D32/cleanup-D32, D31/cleanup-D31, D29/cleanup-D29,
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
| D43 `memory_proposals` refusals turn-fatal | Round 83 | accepted; merged `6c1faee` — drop+record invalid proposals, truthful `predicate` schema, digest-neutral drop telemetry, commit-rejection report, provider pair (base 4 degraded/18 multi → treatment 0/4) | archive |
| cleanup-D43 | Round 84 | accepted; merged `853b878` — docs-only (TD-011 done, TD-045/TD-046 candidates), benchmark-neutral | archive |
| D44 day clock + deterministic daily plans (autonomy roadmap #1, promotes D1) | Round 85 | accepted; merged `15a9653` — `DZIEN` line, deterministic 0–1 daily plan, `T15_create_task` write, day-boundary planner; provider pair: turns 25→32, degraded 6→1, tasks begun 2→9, completed 2→4 | archive |
| cleanup-D44 | Round 86 | accepted; merged `9231a06` — docs-only (TD-047/TD-048 candidates), benchmark-neutral | archive |
| D45 needs drive behaviour (autonomy roadmap #2) | Round 87 | accepted; merged `742cd2f` — `social`/`purpose` needs (pure model, `T14` write, AGENT render, `"needs"` activation signal); provider pair: turns 26→28, degraded 1→0, speech 11→13, completions 3→2 | archive |
| cleanup-D45 | Round 88 | accepted; merged `4c81fdf` — docs-only (TD-049 candidate), benchmark-neutral | archive |
| D46 stimulus loop + ambient world (autonomy roadmap #3, promotes D36-a/D14) | Round 89 | accepted; merged `f992262` — committed `SPEAK_TO` stimulates target+witnesses next tick (`event_participants.cypher`), deterministic ambient beats (`EventKind.AMBIENT`, `T16_ambient_beat.cypher`, location-visible, no wake); provider pair turns 33→60, `SPEAK_TO` 13→22, degraded 5→4 | archive |
| cleanup-D46 | Round 90 | accepted; merged `d4838f3` — docs-only (TD-050/TD-051/TD-052 candidates), benchmark-neutral | archive |
| D47 narrator-authored plans + D11/D15 riders + CI cost-hygiene rider | Round 91 | accepted; merged `4b95ba7` — narrator `TASK_CREATION` validated + capped (`created_by`), S2 commits at the tick barrier, D11 wording at all N3 sites, CI `workflow_dispatch` + concurrency, `errors` aggregation fix; provider pair turns 65→75, degraded 5→2, S2 committed 0 in sample (caveat) | archive |
| cleanup-D47 | Round 93 | accepted; merged `b0fb8d5` — docs-only (TD-039 done, TD-053/TD-054 candidates), benchmark-neutral; Round 92 FAIL was the architect's `main` advance mid-audit | archive |
| D48 typed world effects (autonomy roadmap #5, promotes D3/D18 option 3/D4 slice) | Round 94 | accepted; merged `b61f5b0` — `DROP`/`USE`/`PAY_GOLD`, item placement, `T21_delivery_guard`, E11 verb-default removal, `i_ziola` fixture; provider pair turns 82→90, degraded 4→24 (10 `E_TASK_REQUIREMENT_UNMET`, 8 `E_SCHEMA_TYPE`, 5 stale), `PAY_GOLD` 3, no committed completion of `t_seed_herbs` in sample | archive |
| cleanup-D48 | Round 95 | accepted; merged `5115742` — docs-only (TD-055..TD-057 candidates, line refs), benchmark-neutral | archive |
| D49 movement realism (autonomy roadmap #6, promotes D5) | Round 96 | accepted; merged `93a2338` — `CONNECTS` routes + `travel_ticks` validation, deterministic min-tick path, `MOVE_TO` journey (`T18_move`), engine arrival pass (`T19_arrive`, `move-worker`, `arrival_errors`), in-transit isolation (C05 + activation), context exit list; provider pair turns 129→73, degraded 49→30, `MOVE_TO` 0→8 (8 arrivals, 0 in transit at tick 80) | archive |
| cleanup-D49 | Round 97 | accepted; merged `7cd1801` — docs-only (TD-058..TD-063 candidates, line refs), benchmark-neutral | archive |
| D70 provider-run efficiency (V1 prompt-diff classifier, V4 matrix workers, V5 budgets + degraded-rate/reason reporting, V6 eligibility rule, V3 pre-run procedure, riders R-a/R-b) | Round 99 | accepted; merged `450f920` — V1 manifest+eligibility (manifest pair equal, no prompt change), V4 `--workers`/per-arm DB/backoff/recovery, V5 `usage`/`incomplete`/`degraded_rate`/`degraded_reasons`/`conflict_retry`, V6+V3 in `WORKFLOW.md`, R-a regenerate + R-b guard/node/expected/actual; pair base 161de51 → 4e9d3e9: degraded 33/77 → 14/64, `E_STALE_SNAPSHOT` 20 → 6, `conflict_retry` 8 | this file |
| cleanup-D70 | — | active | this file |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

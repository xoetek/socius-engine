# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence, thesis), README status row updated in it. History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates accepted (M0–M9)**; submission artefact `v1.0-thesis`. P0-2 event injection is accepted (Round 31, `4386cac`). X2 accepted (Round 41, merged `5b49a3e`); cleanup-X2 (merged `79374c5`); **D16 accepted (Round 44, merged `99ef2b2`) — no measured repair-rate improvement**; **D20 accepted (Round 46, merged `a4c1d2a`) — classes classified, repeat gate wired, degeneracy measured as non-improving**; **D21 accepted (Round 48, merged `5e1d837`) — `rationale` advertised once, ambiguity moved not eliminated** (full records in `archive/TASKS-HISTORY.md`). Optional post-submission extension: **X1 — external provider experiment**. **Active gate: D25 — measurement honesty (outcome, answerhood, degeneracy v2).** **D25 round labels:** number answers `D25-R1`, `D25-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

Gate: D25
Worktree: .worktrees/d25-measurement
Branch: feature/d25-measurement
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/d25-measurement (AUDIT_ANSWERS.md, AUDIT_REPORT.md)
Lifecycle: implementing
Baseline: none — this gate adds **no** behaviour and runs **no** new provider arms; it recomputes from the stored D16/D20/D21 traces

---

# D25 (active) — measurement honesty: outcome, answerhood, degeneracy v2

Three gates (D16, D20, D21) worked the decision envelope and produced **no measured quality
improvement**, while the diagnostics that were supposed to reveal quality got worse and were correctly
refused as claims. The reason is now specific: the instruments cannot separate the hypotheses they are
used to argue about. This gate fixes the instruments. It changes **no** behaviour, **no** prompt, **no**
world, and runs **no** new provider arm.

## Where this gate starts (measured, from the D21 pair)

| what the current block reports | what the trace actually contains |
|---|---|
| 6-gram reuse 2.73 % → 17.03 % | `max_document_frequency = 2` in **both** arms: no gram appears in more than two lines, so the 17 % is many *different* pairwise overlaps — cross-speaker echo — not a recycled stock phrase (D20's `B_d20` had df = 6 for one excuse, a different phenomenon collapsed into the same number) |
| engine-vocabulary leakage 0 → 0.3571 | every match is `tick` ×5, and `SYSTEM_PROMPT` **requires** tick-based time (“Czas wyrażaj wyłącznie w tickach”): the metric charges the agent for obeying the prompt |
| distinct-opener ratio 0.4167 → 0.1429 | 5 of 14 lines begin with the vocative `Kael` — a naming habit, not a content signal |
| `completed_tasks = 1` | `sum(1 for turns if action_type == "COMPLETE_TASK")` — a **claim**, not a verified state change; the debt cannot be settled at all (no coin `Item`, `gold` immutable) |
| `events_kept` 103 → 117, `events_dropped` 0 → 14 | the dialogue log is the only memory (S2 off ⇒ `s2_committed = 0`), and long lines crowd it out of a 1 200-token budget (`context_tokens_max` 1 199/1 200) |

The block is also **pooled across speakers, addressees and time**, has **no interval**, and gives no
speaker-level view — so “the model loops”, “the memory is starved” and “the goal is unsatisfiable” all
produce the same shape. This gate makes them distinguishable before any behaviour change is attempted.

## D25-T1. Degeneracy v2 — per speaker, adjacency-aware, split vocabulary, with intervals

In `bench/metrics.py` (`degeneracy_from_reports` and helpers):

1. keep every existing pooled key **byte-identical in name and value** (old summaries must keep
   rendering; a regression test recomputes the D21 pooled block and must reproduce
   `six_gram_reuse.reused_ratio = 0.1703`, `max_document_frequency = 2`, `mattr_50 = 0.8506` exactly);
2. add `by_speaker` and `by_pair` (speaker → addressee) sub-blocks carrying the same statistics, so
   self-repetition and echo are separable;
3. add adjacency-aware repetition: for each utterance, is it a near-duplicate
   (`difflib` ratio ≥ 0.85 on the existing normalisation) of the **same speaker's** previous utterance
   within 5 and within 15 ticks — reported as counts and ratios, not just pooled df;
4. split `engine_vocabulary` into `prompt_mandated_time` (`tick`, `ticks`) and `engine_keys`
   (the JSON/field words), reported as two counters plus the existing pooled ratio;
5. report **counts + n + a Wilson 95 % interval** next to every ratio, and keep
   `max_document_frequency` prominent (it is the only field that separates a stock phrase from echo).

## D25-T2. Outcome metric — verified effects, not claims

Add a deterministic per-arm summary of what the **engine committed**, distinct from what the model
claimed:

- `claims_completed_tasks` = the existing count (`COMPLETE_TASK` actions), kept and renamed in the
  report so nobody reads it as completion;
- `verified_task_closures` = tasks whose status actually transitioned to a closed state **as committed
  by the gatekeeper**, not as proposed by an agent;
- `verified_effect_changes` = the scenario's intended effects that actually changed: `f_seed_debt`
  mutation, `t_seed_debt` closure, any `Item.owner` change;
- each with `n` (number of tasks/facts/items examined) so a zero is interpretable.

How it reads the committed state is the implementer's call (a replay of the stored trace against a fresh
graph, or a small digest-excluded `effects` block in `TickReport`); it must be reproducible from a stored
trace and must not change any committed decision (see A7).

**Acceptance-critical fact this must expose:** on `B_d21` and `B_d21_base`,
`claims_completed_tasks = 1` while `verified_task_closures = 0` — the single `COMPLETE_TASK` did not
close anything. If the measurement cannot show that, it is not finished.

## D25-T3. Answerhood — did the question get an answer

Deterministic, from the trace only: for each `SPEAK_TO` whose dialogue is question-shaped, did the
**addressed** agent emit a `SPEAK_TO` back to the asker within `k = 5` ticks (and within 15 as a
secondary figure)? Report `questions`, `answered_5`, `answered_15`, the ratio with a Wilson interval, and
`unanswered_examples` (tick, asker → addressee) capped at 5 entries. Kael asks for a concrete tick six
times in the D21 arms; today no instrument can state whether he ever got an answer.

## D25-T4. Prompt capture, so a probe can exist later

Add an opt-in `--capture-prompts` to `bench/ab_external.py` that persists the **assembled prompt text**
per turn to a gitignored sidecar next to the trace (mirroring `--capture-rejections`). Constraints:

- never written into tracked artefacts and never into `deterministic_digest()` or the tick digest;
- replay of an existing trace must still verify with capture off **and** on;
- no prompt content is added to `summary.json`.

This is the only prerequisite for the parked temperature × context probe (D26); it is not used by
D25's own measurement.

## D25-T5. Recompute over the stored traces and commit the derived table

Run the new metrics over the stored arms (`B_d16`, `B_d20`, `B_d20_s2`, `B_d21_base`, `B_d21`; the raw
traces are gitignored and live in `traces/` and the retained worktrees) and commit the result as one
tracked derived artefact (e.g. `benchmarks/results/measurement-v2.json`). No provider calls, no
re-stamping of existing artefacts. The table is the gate's product: it must show, per arm, the
per-speaker split, the adjacency counts, the vocabulary split and the outcome counts.

## D25-T6. Variance honesty — every number says how thin it is

Every ratio currently describes **one greedy rollout** of 12–22 utterances. Make that explicit and
quantified, without spending a provider call:

1. alongside the Wilson interval (T1.5), report a **bootstrap** over utterances (1 000 resamples,
fixed seed, 5–95 % band) for the three headline ratios — 6-gram reuse, opener ratio, vocabulary split;
2. put a `notes` field in the derived table stating the limitation verbatim: *the numbers describe a
single sample at `temperature=0`, not the system's behaviour distribution; for the sampling dimension
see D26*;
3. record the measured **run-to-run noise floor** in the same table: two runs of the identical base
config in D21 differed by `attempts` 21 → 22, `truncated` 0 → 1, `degraded` 0 → 1,
`hoisted_keys.rationale` 3 → 2, so any per-arm comparison smaller than that is not a difference;
4. a ratio whose interval spans the other arm's point estimate must be labelled `indistinguishable` in
the derived table rather than left for a reader to work out.

## D25-T7. A blind review sheet — the only instrument that can see relevance

Every metric in this repo is blind to whether a line *answers* the previous one or moves the situation
forward. Add the smallest honest instrument for that:

- `bench/review_sample.py` (or an `--review-sample` mode) emits a gitignored sheet with **10 rows per
  arm**, arm labels stripped, row order shuffled with a recorded seed, each row showing the previous
  committed utterance and a candidate line;
- two yes/no questions per row: *(a) does the candidate respond to the previous line?* *(b) does it move
the situation forward (new information, a decision, a concrete commitment)?*
- the sheet carries a one-line answer key in a separate file so the rater cannot see the arm;
- **no LLM judge, no scoring model** — the human owner and the architect fill it in, ~10 minutes, and the
  filled sheet is committed **verbatim, with attribution**, in `AUDIT_ANSWERS.md`.
- the result is reported as a qualitative appendix, explicitly **not** a benchmark metric and **not** a
gate on its own.

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | Pooled degeneracy keys unchanged | regression test recomputes the D21 pooled block from the stored trace and matches `0.1703 / df 2 / 0.8506` exactly |
| A2 | Per-speaker and per-pair sub-blocks exist and differ from the pooled number | test with a two-speaker fixture where one speaker repeats and the other does not: pooled > 0, one speaker 0 |
| A3 | Adjacency-aware repetition counts, 5- and 15-tick windows | test with a known repeat at both distances |
| A4 | Vocabulary split separates prompt-mandated time words from engine keys | on the D21 trace, `prompt_mandated_time` ≥ 5 and `engine_keys = 0` |
| A5 | Intervals reported everywhere a ratio is reported | test for the Wilson formula on a known (k, n) |
| A6 | Outcome metric separates claim from effect | on both D21 arms: `claims_completed_tasks = 1`, `verified_task_closures = 0`, with `n` recorded |
| A7 | **No behaviour change** | `git diff main..HEAD -- src` touches no decision path; if T4 adds a telemetry field it is digest-excluded and a test proves a recorded run's `deterministic_digest` is identical with capture off and on; `socius replay --verify-checksums` still passes on all five stored traces |
| A8 | Answerhood computed from the trace | on the D21 arms: questions / answered-5 / ratio + interval; the unanswered examples quote real ticks |
| A9 | Derived table committed and reproducible | `benchmarks/results/measurement-v2.json` regenerated by a recorded command; byte-identical on a second run |
| A10 | Mechanical gate | `make audit` 0 fail, ruff check+format, mypy strict, unit/contract/e2e + integration + concurrency green |
| A11 | Honest reporting | the gate states that it improves **no** behaviour and produces **no** quality claim; it names at least one place where the old pooled number misled (D21: df = 2 echo reported as “reuse”, `tick` counted as leakage) |
| A12 | Variance honesty | bootstrap band reproducible from a fixed seed; the derived table's `notes` states the single-sample limitation and carries the D21 run-to-run noise floor; at least one ratio is labelled `indistinguishable` where the interval spans the other arm |
| A13 | Blind review sheet | 20 rows (10 per arm), no arm labels in the sheet, answer key separate, shuffle seed recorded; the filled replies committed verbatim with attribution. If the sheet comes back unrated, the gate records that as a **gap**, not a pass — it does not block the other items |

**BLOCKED, not FAIL, when:** a stored trace needed for T5 is missing and cannot be recovered from the
retained worktrees.

## Evidence format (binding for D25)

```text
claim
file:line
test name
command + output
```

Plus the derived table `benchmarks/results/measurement-v2.json` (tracked) and the same table in
`AUDIT_ANSWERS.md`. A number without a tracked artefact and a command is not evidence.

## Out of scope (explicit — each of these is its own gate)

- **Any behaviour change.** No prompt edit, no decoding/temperature change, no world change, no
  threshold change. `engine/` semantics, `SYSTEM_PROMPT`, `_structured_hint`, `_repeated_dialogue`'s
  window or threshold, `world/**` — all untouched.
- **Live resampling of the model** — that is D26, parked, and it is the *only* way to measure the
  sampling dimension. D25 builds its prerequisite (T4) and the instruments it would read; it must not
  start sampling here, which would turn a measurement-only gate into a provider-spending experiment.
- **An LLM judge.** T7 is a human blind rating of 20 rows, not a model scoring prose. Any judge is its
  own gate with calibration against those human ratings.
- **The temperature × context probe** (D26, parked): D25 only builds its prerequisite (T4) and the
  instruments it would read.
- **Repair-rate work.** No new rejection classes, no new error codes, no retry changes.
- New provider arms, new seeds, new model ids, re-stamping of existing benchmark artefacts.
- D21-a (gate recalibration), D22 (brevity), D23 (settleability), D24 (PDF), D18 (off-stage agents).
- Any quality/LLM-judge claim. A judge, if ever wanted, is its own gate with calibration.
- Weakening `make audit`, the replay contract or any existing check.

## Definition of done

A1–A11 hold; the pooled numbers are unchanged; the new blocks exist with tests that fail when removed;
the derived table is committed and reproducible; `make audit` 0 fail; replay still verifies every stored
trace. The auditor's PASS is the only thing that closes D25.

## Gate history index

Full text (acceptance and merge records, D16, D20, D21, the X2/X1 gates, M9–M4) is in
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
| X2 narrator + repair A/B | Rounds 30–41 | accepted; merged `5b49a3e` (Round 42 re-audit, later retired) | archive |
| cleanup-X2 | cleanup audits 1–2 | accepted; merged `79374c5` | archive |
| D16 decision-envelope normalisation | Round 44 | accepted; merged `99ef2b2` — **no measured improvement** | archive |
| D20 technical soundness: repair rate + degeneracy | Round 46 | accepted; merged `a4c1d2a` — classes classified, gate wired, degeneracy **not** improved | archive |
| D21 prompt-contract clarity: `rationale` once | Round 48 | accepted; merged `5e1d837` — mechanism confirmed, ambiguity **moved not eliminated** | archive |
| **D25 measurement honesty: outcome, answerhood, degeneracy v2** | — | **active, this file** | — |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

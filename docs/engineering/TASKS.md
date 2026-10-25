# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence, thesis), README status row updated in it. History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates accepted (M0–M9)**; submission artefact `v1.0-thesis`. P0-2 event injection (Round 31, `4386cac`). X2 (Round 41, merged `5b49a3e`); cleanup-X2 (`79374c5`); **D16** (Round 44, `99ef2b2`) — no measured repair-rate improvement; **D20** (Round 46, `a4c1d2a`) — classes classified, repeat gate wired, degeneracy not improved; **D21** (Round 48, `5e1d837`) — `rationale` advertised once, ambiguity moved not eliminated; **D25** (Round 49, `1bfdbb6`) — the instruments are now honest and they say **no run has ever changed the world** (full records in `archive/TASKS-HISTORY.md`). Optional post-submission extension: **X1**. **Active gate: D23 — settleable debt.** **D23 round labels:** `D23-R1`, `D23-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

Gate: D23
Worktree: .worktrees/d23-settleable-debt
Branch: feature/d23-settleable-debt
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/d23-settleable-debt (AUDIT_ANSWERS.md, AUDIT_REPORT.md)
Lifecycle: implementing
Baseline: **`B_d23_base`, a fresh arm at the D23 gate commit, before any world/prompt edit** — the D16/D20/D21 arms are history, not prompt baselines

---

# D23 (active) — settleable debt: make the payment expressible and the closure verifiable

This is the first gate since X2 that is allowed to change **what can happen in the world** instead of
how the decision envelope is shaped. D25 produced the evidence that this is where the ceiling is.

## Where this gate starts (measured by D25, `benchmarks/results/measurement-v2.json`)

| arm | `claims_completed_tasks` | `verified_task_closures` | `verified_effect_changes` |
|---|---|---|---|
| `B_d16` | 0 | **0 / 3** | **0 / 4** |
| `B_d20` | 1 | **0 / 3** | **0 / 4** |
| `B_d20_s2` | 1 | **0 / 3** | **0 / 4** |
| `B_d21_base` | 1 | **0 / 3** | **0 / 4** |
| `B_d21` | 1 | **0 / 3** | **0 / 4** |

Five arms, three tracked tasks and four intended effects per arm, **zero** committed state changes. The
one `COMPLETE_TASK` in the D20/D21 arms closed nothing. Meanwhile `by_speaker` for `B_d21` puts the
6-gram reuse at **barris 0.2876 vs kael 0.0366**: the agent who **owes** the debt is the one recycling
phrases, with zero self near-duplicates — rephrasing a commitment he cannot execute.

**Why he cannot execute it** (read from the tree, not inferred):

- `world/demo_v1.json` → `f_seed_debt` (barris owes kael 20 grzywien), `t_seed_debt` (`due_tick: 60`);
- the world's only items are `i_noz` and `i_list` — **there is no coin object**;
- `gold` is a numeric agent property with **no action that mutates it**;
- `INTERACT_WITH/GIVE` needs a `target_object_id`, i.e. a real `Item`;
- `SYSTEM_PROMPT` (`orchestrator/turn.py:108-110`) tells the model *not* to promise transfers
  (“transakcje są poza zakresem symulacji”) while the task asks it to settle one.

So the dialogue is a negotiation about a payment that the action space cannot express. D20/D21 tried to
fix the *wording* of that negotiation; this gate makes the payment channel exist.

**One instrument caveat carried into this gate (D25's A13 appendix, `archive/TASKS-HISTORY.md`).** The
blind review of the D21 pair scored forward movement **7/10 in the treatment vs 2/10 in the base** while
pooled 6-gram reuse simultaneously got *worse* (2.73 % → 17.03 %). n = 10 and one rater, so it is a hint,
not a result — but it means **`six_gram_reuse` must not be read as a quality proxy in either direction**
here, and A7's loop numbers are reported, not optimized.

## D23-T1. Make the payment expressible in the world

In `world/demo_v1.json` (and the loader, if it validates item shapes):

1. add coin/money `Item`(s) owned by `barris` with a `value` that is **consistent with the debt** — the
   model must not be asked to settle 20 grzywien with 3 coins of unstated value; either give barris
   enough to pay in one transfer or state the denomination explicitly in the fact's `statement`;
2. keep `portable: true` and the existing `Item` schema (`key`, `name`, `kind`, `value`, `owner`);
3. **no new item types, no new fields, no new verbs.** `INTERACT_WITH/GIVE` already exists and must be the
   only mechanism used.

## D23-T2. Make the closure an engine fact, not a model claim

Today `t_seed_debt` can only be "closed" by a `COMPLETE_TASK` proposal, and nothing checks it. Add a
**deterministic settlement predicate**:

1. when the committed graph satisfies the debt (the coins are owned by `kael`, or the fact's `amount`
   reaches 0), the engine transitions `t_seed_debt` to a closed state **as part of the commit**, and
   records the transition;
2. a `COMPLETE_TASK` proposal **alone never closes it** — if the predicate is unsatisfied the turn is
   rejected with the existing illegal-transition error path (no new error code; if a new code is
   genuinely needed, say so in `AUDIT_ANSWERS.md` and justify it);
3. the predicate must be recomputable by `socius replay` from the recorded decisions: no wall-clock, no
   randomness, no LLM in the loop;
4. `f_seed_debt.amount` must be decremented by the same commit when a payment happens, so the fact and the
   ownership agree (otherwise the world has two contradictory records).

## D23-T3. The one prompt clause that becomes false

`SYSTEM_PROMPT` currently says transfers are out of scope. Once T1/T2 land, that sentence is wrong, and a
model that obeys it will never use the new channel. Change **exactly that clause** to state that held
items can be transferred with `INTERACT_WITH/GIVE` to a co-located agent. Nothing else in
`SYSTEM_PROMPT`, `_structured_hint`, the hint trigger or `context_builder.py` changes — this gate must
not become a prompt rewrite. Because it is a prompt change, the arms are re-baselined (T4).

## D23-T4. Measure with the D25 instruments, on a fresh pair

Same design as D21-T3 (80 ticks, 3 agents, `demo-42`, seed 42, `json_object`, 1 200-token context,
`MAX_DECISION_TOKENS=1600`, S2 off, fresh graph, fresh output directory, recorded command):

- **`B_d23_base`** — run first at the **gate commit, before any edit**, `dirty=false`;
- **`B_d23`** — run after T1–T3 are committed, `dirty=false`;
- if the resolved model id differs between the runs, treat the pair as invalid and re-run the baseline in
  the same window;
- report per arm: the full D25 block (`verified_task_closures`, `verified_effect_changes`,
  `claims_completed_tasks`, `by_speaker`/`by_pair` degeneracy with intervals, `answerhood`), plus the
  repair class, transport, `events_kept/dropped`, context tokens and TTFT — through
  `bench/measurement_v2.py` / `ab-summary.json`, not by hand.

## D23-T5. Blind review of the pair

Reuse D25-T7: emit the 20-row blinded sheet for `B_d23_base` vs `B_d23`, and get it **rated** (human
owner + architect, ~10 minutes). D25 shipped the instrument; this is the first gate that can use it on a
deliberate change. If it comes back unrated, A12 records a gap — it does not block.

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | A payment is expressible and transfers ownership | an integration test that `INTERACT_WITH/GIVE` of a coin to a co-located agent changes `Item.owner` in the committed graph |
| A2 | Closure is an engine fact | test: satisfied predicate → `t_seed_debt` closed by the commit; unsatisfied predicate + `COMPLETE_TASK` proposal → rejected/unchanged, with the existing error path |
| A3 | Fact and ownership stay consistent | test: after a payment `f_seed_debt.amount` reflects it; no state where coins moved and the fact says otherwise |
| A4 | Determinism preserved | `socius replay --verify-checksums` verifies every new trace; the predicate is pure over the committed graph |
| A5 | Scope of the contract | no new action type, no new verb, no new decision field; the diff outside `world/`, `SYSTEM_PROMPT`'s single clause, the settlement predicate, tests and docs is empty |
| A6 | **The measured outcome** | treatment `verified_task_closures ≥ 1` and `verified_effect_changes ≥ 1`; if the model never chooses to pay, that is a **negative result to report**, not something to tune mid-gate |
| A7 | Loop and answerhood reported | `by_speaker` reuse for barris with numbers + intervals; `answerhood` for the pair; `indistinguishable` stays labelled as such; no claim smaller than the recorded noise floor |
| A8 | No repair-class regression | `schema_repairs` ≤ base, `truncated` ≤ base, transport reported separately; the ±1-turn band is the floor |
| A9 | Prompt scope | exactly one clause of `SYSTEM_PROMPT` changed (`git diff` shows it); `_structured_hint`, its trigger and `context_builder.py` byte-identical |
| A10 | Fresh, attributable arms | both 80/80, `dirty=false`, same resolved model, commands recorded, traces replay-verify |
| A11 | Blind review | sheet emitted for the pair; rated, or recorded as a gap |
| A12 | Mechanical gate | `make audit` 0 fail, ruff check+format, mypy strict, unit/contract/e2e + integration + concurrency green |
| A13 | Honest reporting | the outcome is stated with its direction; a settlement that needs many ticks, or that never happens, is reported as such; **no quality claim about prose** |

**BLOCKED, not FAIL, when:** fewer than 15 admissible turns in either arm, or the provider cannot finish a
run.

## Evidence format (binding for D23)

```text
claim
file:line
test name
command + output
```

Plus the per-arm block in `benchmarks/results/external/ab-summary.json` (tracked) and the D25 derived table
regenerated for the pair. A number without a tracked artefact and a command is not evidence.

## Out of scope (explicit)

- **An economy.** No prices, no wages, no taxes, no second debt, no trade negotiation. One debt, one
  payment channel.
- **New actions, verbs, fields or error codes** beyond what A2 allows, and no relaxation of the decision
  contract (`rationale` stays required; do not remove the hoists).
- **Prompt work beyond T3's single clause.** Brevity/variety is D22; the sampling question is D26.
- **Repeat-gate recalibration** (D21-a), off-stage agents (D18), PDF (D24), human input, narrator powers.
- Extra seeds, extra providers, a second scenario, or re-sampling any historical arm.
- Any quality claim, any LLM judge, any change to `make audit` or the replay contract.

## Definition of done

A1–A13 hold; a fresh pair exists with the D25 instruments reporting it; `verified_effect_changes ≥ 1` or
the negative result is reported honestly; the contract and the loop are unchanged in scope; `make audit`
0 fail. The auditor's PASS is the only thing that closes D23.

## Gate history index

Full text (acceptance and merge records, D25, D21, D20, D16, the X2/X1 gates, M9–M4) is in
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
| **D23 settleable debt** | — | **active, this file** | — |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

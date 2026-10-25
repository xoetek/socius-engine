# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence, thesis), README status row updated in it. History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates accepted (M0–M9)**; submission artefact `v1.0-thesis`. P0-2 event injection is accepted (Round 31, `4386cac`). X2 accepted (Round 41, merged `5b49a3e`); cleanup-X2 accepted (merged `79374c5`); **D16 accepted (Round 44, merged `99ef2b2`) — no measured repair-rate improvement**; **D20 accepted (Round 46, merged `a4c1d2a`) — repair classes classified, repeat gate wired, degeneracy measured as non-improving** (full record in `archive/TASKS-HISTORY.md`). Optional post-submission extension: **X1 — external provider experiment**. **Active gate: D21 — prompt-contract clarity (`rationale` advertised once).** **D21 round labels:** number answers `D21-R1`, `D21-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

Gate: D21
Worktree: .worktrees/d21-prompt-contract
Branch: feature/d21-prompt-contract
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/d21-prompt-contract (AUDIT_ANSWERS.md, AUDIT_REPORT.md)
Lifecycle: planned
Baseline: **`B_d21_base`, a fresh run in the same window at the worktree's initial HEAD** (D20/D16 arms are code-history baselines, not prompt baselines)

---

# D21 (active) — prompt-contract clarity: advertise `rationale` once

D20 fixed the *symptom* of an ambiguous prompt. This gate tests the *cause* with one variable and one
counter that already exists. No new features, no world changes, no prompt rewrite — one hint block.

## Why this gate exists (measured)

`_structured_hint` (`orchestrator/turn.py:529-560`) is concatenated to `SYSTEM_PROMPT` whenever the
provider cannot enforce a schema (`deepseek-flash`: `json_schema=False`, `json_object=True`). It shows
`rationale` **twice**:

```text
{"…","action":<AKCJA>,"rationale":"<powod>"}            ← decision level (required)
WAIT:     {"type":"WAIT","duration_ticks":1,"rationale":"..."}   ← action level (also a real field)
SPEAK_TO: {"type":"SPEAK_TO",…,"rationale":"..."}        ← action level
```

Only the decision level is required (`domain/decision.py:233`, `min_length=1`); `action.<TYPE>.rationale`
is a separate field of each action model. A model reading the hint has two legitimate places for one
required string, and D16 measured it choosing the action level in **6 of 6** `E_SCHEMA_MISSING_FIELD
[rationale]` rejections. D20 then hoisted the value in code (`turn.py:197-205`) and its telemetry
records the residual ambiguity rate: `hoisted_key_histogram.rationale` = **2 / 23** turns in `B_d20`
and **3 / 25** in `B_d20_with_s2`.

`SYSTEM_PROMPT` (`turn.py:101-110`) never names `rationale`, and `context_builder.py` does not either —
so the hint block is the **only** prompt text that can be responsible, and the single variable of this
gate.

The programme-level motivation, stated honestly: the only large move in repair rate came with a prompt
rewrite (**A → B: 60.7 % → 29.2 %**), while three gates with a frozen prompt produced none
(D16: 22.7 % → 29.2 %; D20: 29.2 % → 0 % on a different sample; B+S2: 17.4 % → 16.0 %). A → B is
confounded (`MAX_DECISION_TOKENS` 700 → 1600, X2 context rewrite, normaliser). This gate does not
inherit that claim; it isolates **one** prompt variable and measures it.

## D21-T1. The hint advertises `rationale` exactly once

In `orchestrator/turn.py::_structured_hint`:

1. keep the decision-level `"rationale":"<powod>"` in the envelope line;
2. remove `rationale` from every action shape in the hint;
3. every action shape must still list the fields its model requires (WAIT `duration_ticks`; SPEAK_TO
   `target_agent_id`, `dialogue`, `tone`; MOVE_TO `target_location_id`; INTERACT_WITH
   `target_object_id`, `verb`; BEGIN_TASK/COMPLETE_TASK `task_id`, plus `outcome`), so no other field
   loses its only instruction;
4. the wording rules stay: identifiers from the context only, no fields outside the contract, tick-only
   time, `BEGIN_TASK` only for `open` tasks, and the existing "no transfers" clause.

**Amendment, 2026-10-25 (architect).** Point 3 and point 2 were in tension for one field, and the
implementer resolved it the way point 2 demands: `rationale` is **required on every action**
(`domain/actions.py:37`, `ActionBase.rationale = Field(min_length=1)`, `extra="forbid"`), and the hint
no longer advertises it there. That is deliberate, and it is safe only because the D16 decision → action
hoist (`turn.py:206-211`) copies the decision-level value into the action **before validation**. Two
consequences, both binding on this gate:

- the treatment must show `hoisted_key_histogram.action.rationale` at or near **100 % of turns** (measured:
  22/22, up from 1/21 in the base), because the request would otherwise be schema-invalid. A10 must
  state that inversion explicitly: the prompt ambiguity was moved, not eliminated, and total hoists rise
  (15 → 36). No "hoists eliminated" claim is admissible — only "action → decision `rationale` = 0".
- **coupling to record:** `action.rationale` is now supplied by the normaliser on every turn, so the hint
  and the D16 down-hoist cannot be changed independently. Any future gate that removes or narrows that
  hoist must re-advertise `action.rationale` in the hint first, or every request fails validation.

`SYSTEM_PROMPT`, `_structured_hint`'s trigger condition and `context_builder.py` stay **byte-identical**
except for the removals in (2). This is a hint edit, not a prompt redesign.

## D21-T2. A test pins the invariant and the safety net

`tests/unit/test_d21_prompt_contract.py`:

- exactly one occurrence of the string `rationale` as a JSON key in the assembled hint (decision level);
- each of the six action shapes carries its required fields and no `rationale`;
- a payload with `rationale` **only** inside the action still validates (the D20 hoist is not removed
  and must keep working);
- a payload with `rationale` nowhere is still rejected with `E_SCHEMA_MISSING_FIELD` (no relaxation);
- removing the edit makes at least one named test fail (report the mutation).

## D21-T3. Two arms, one window, one variable

Same design as D20-T6: 80 ticks, 3 agents, `demo-42`, seed 42, `json_object`, 1 200-token context,
`MAX_DECISION_TOKENS=1600`, S2 **off**, fresh graph per arm, fresh output directory, recorded command.

- **`B_d21_base`** — run first, at the worktree's **initial HEAD** (equal to `main` at this gate commit,
  before any edit), `dirty=false`. Do not re-use the D16/D20 arms: they answered different questions
  on different code.
- **`B_d21`** — run after `D21-T1`/`T2` are committed, `dirty=false`, at the commit that carries the
  hint change.
- If the resolved model id differs between the two runs, treat the pair as invalid and re-run the
  baseline in the same window. Never attribute a cross-model delta to the prompt.
- If fewer than 15 admissible turns complete in either arm, the gate is **BLOCKED, not FAIL**: record
  the abort and hand back.
- **Recorded 2026-10-25 — the invalid base arm was re-measured; nothing is pending.** The first
  `ab-armB-d21-base` (17:02, commit `39ea820`) was stamped `dirty=true` because the architect's runtime
  probe left an untracked `uv.toml` in the worktree. It was replaced by a clean re-run at the **same
  commit** (17:07, `dirty=false`, 80/80). Both files are in `benchmarks/results/external/ab-armB-d21-base/`,
  and the discarded one is gone — the implementer's “a re-run is not needed” is true only in the sense
  that it is **already done**.
- **Why the dirty arm was not interchangeable** (same config, same seed, ~5 minutes apart): attempts
  21 → 22, `truncated` 0 → 1, `degraded` 0 → 1, `hoisted_keys.rationale` 3 → 2. So the honest noise band
  for the base is `rationale` hoists ∈ {2, 3}, and **any acceptance comparison of ±1 turn is noise**.
  A4 (a binary 0) is the real test; A5 must not be read as a repair-rate improvement.
- **`dirty` means “any uncommitted or untracked path outside `benchmarks/`, `traces/`, `.runtime/`”**
  (`bench/ab_external.py:258-267`). A stray file at the worktree root is enough to invalidate an arm, so
  keep the tree clean for the whole run, not just while committing.

## D21-T4. Report both arms with the existing instruments

Per arm: `commit`, `dirty`, `command`, resolved `model` id, `ticks_completed`, `reset_verified`, and
the metric block: turns, attempts, `multi_attempt_turns`, strict `schema_repairs`, `transport_failures`,
`E_EMPTY_RESPONSE`, `truncated`, every error code, **`hoisted_keys` + `hoisted_key_histogram`**,
`decision_rationale_missing_rejections`, `dropped_keys`, `repetitions_blocked`, `repair_outcomes`,
the degeneracy block, actions, `completed_tasks`, events kept/dropped, context tokens, TTFT p50/p95.
Add the pair to the tracked `benchmarks/results/external/ab-summary.json` and the same table to
`AUDIT_ANSWERS.md`.

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | The hint advertises `rationale` once, at the decision level | `test_hint_advertises_rationale_once`; `file:line` |
| A2 | Every action shape still lists its required fields | `test_hint_lists_every_action_field` |
| A3 | The hoist still works and nothing is relaxed | `test_action_only_rationale_still_validates`; `test_missing_rationale_everywhere_is_still_rejected` |
| A4 | **The measured effect**: treatment `hoisted_key_histogram.rationale == 0` (this key is the **action → decision** hoist, `turn.py:199-203`; the reverse `action.rationale` key is D16 and irrelevant here) | both arm summaries. Base is 2–3, so the effect is "2–3 → 0". If it is not 0, the hypothesis is **refuted on this model** and must be reported as refuted — no tuning, no second prompt edit in this gate |
| A5 | No repair-class regression, read against the noise floor | treatment `schema_repairs` ≤ base and `truncated` ≤ base, but a ±1-turn difference in `attempts`/`truncated`/`degraded` is **noise** (measured: two runs of the identical base config differed by exactly that), so no repair-rate claim may be made from it; transport is reported separately |
| A6 | Degeneracy block reported, not claimed | treatment 6-gram reuse / opener ratio / leakage / MATTR-50 next to base; a worse number is reported, not hidden |
| A7 | Prompt scope | only the action shapes inside `_structured_hint` changed; `SYSTEM_PROMPT` and `context_builder.py` byte-identical (`git diff main..HEAD` evidence) |
| A8 | Fresh, attributable arms | both 80/80, `dirty=false`, same resolved model, recorded command, traces replay-verify |
| A9 | Mechanical gate | `make audit` 0 fail, ruff check+format, mypy strict, unit/contract/e2e + integration + concurrency green |
| A10 | Honest reporting | the base→treatment delta is stated with its direction; zero hoists is a mechanism claim, not a quality claim; no `< 10 %` claim unless measured |

**BLOCKED, not FAIL, when:** fewer than 15 admissible turns in either arm, or the provider cannot finish
a run.

## Evidence format (binding for D21)

```text
claim
file:line
test name
command + output
```

Plus the per-arm block in `benchmarks/results/external/ab-summary.json` (tracked) and the same table in
`AUDIT_ANSWERS.md`. A number without a tracked artefact and a command is not evidence.

## Out of scope (explicit — changing any of these moves the variable)

- **Any other prompt change.** One hint block, one variable. `SYSTEM_PROMPT`, the "no transfers" clause,
  tone vocabulary, dialogue length and the context builder are untouched. Adding a brevity or
  "do not repeat yourself" rule is **D22** (parked), not this gate.
- **Removing the hoist.** It stays; D21 measures whether it becomes redundant, it does not delete it.
- **The repeat-gate policy.** Window (`_REPEAT_WINDOW_TICKS`) and threshold
  (`DIALOGUE_SIMILARITY_THRESHOLD`) are unchanged; recalibration is parked (D21-a).
- **World/scenario affordances.** No coin item, no transferable `gold`, no change to `t_seed_debt` or
  `f_seed_debt`; the settleability question is D23 (parked).
- **Model, budget, structured mode, retries, timeouts, seeds, providers.** No `json_schema` switch.
- **New features, new telemetry, new error codes.** The counters already exist.
- Any quality claim about prose, agency or task success.

## Definition of done

A1–A10 hold on a clean tree; both arms completed in one window with `dirty=false`; the treatment's
`rationale` hoist count is zero **or** the hypothesis is reported as refuted; no repair-class regression;
`make audit` 0 fail. The auditor's PASS is the only thing that closes D21.

## Gate history index

Full text (acceptance and merge records, the X2/X1 gates, M9–M4, D16 and D20) is in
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
| **D21 prompt-contract clarity: `rationale` once** | — | **active, this file** | — |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

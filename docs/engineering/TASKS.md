# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence, thesis), README status row updated in it. History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates accepted (M0–M9)**; submission artefact `v1.0-thesis`. P0-2 event injection is accepted (Round 31, `4386cac`). **X2 is accepted (Round 41), merged at `5b49a3e` (post-merge re-check Round 42, now retired as a rule).** **cleanup-X2 is accepted and merged at `79374c5`.** **Active gate: D16 — decision-envelope normalisation and a fresh, attributable A/B.** Optional post-submission extension: **X1 — external provider experiment**. M9/M8… are archived. **D16 round labels:** number answers `D16-R1`, `D16-R2`, … in `AUDIT_ANSWERS.md`; the plain `Round N` namespace is shared by the auditor and already reached 42, so it must not be reused.

Gate: D20
Worktree: .worktrees/d20-repair
Branch: feature/d20-repair
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/d20-repair (AUDIT_ANSWERS.md, AUDIT_REPORT.md)
Lifecycle: implementing
Baseline: `main` at the D20 gate commit; the read-only baseline arm is `B_d16` (D16, Round 44)

---

# D20 (active) — repair rate: close the two measured classes

D16 shipped a normaliser and a metric split, and measured **no repair-rate improvement** (22.7 % →
29.2 % of comparable turns). But it also produced the diagnosis this gate needs: of the 8 rejections in
`B_d16`, **6 are a missing decision-level `rationale` while `action.<TYPE>.rationale` is present**, and
2 are `E_JSON_PARSE` on a string cut mid-value. Both are addressable without touching the prompt.

## Where this gate starts (measured)

From `benchmarks/results/external/ab-armB-d16/trace.jsonl` (25 turns, 7 repair turns, 8 rejections):

| Turn | Agent | Action | Rejections |
|---|---|---|---|
| t12 | barris | `SPEAK_TO` | `E_SCHEMA_MISSING_FIELD: Field required [rationale]` |
| t15 | kael | `SPEAK_TO` | `E_SCHEMA_MISSING_FIELD: Field required [rationale]` |
| t15 | marta | `WAIT` | `E_SCHEMA_MISSING_FIELD: Field required [rationale]` |
| t45 | marta | `WAIT` | `E_SCHEMA_MISSING_FIELD: Field required [rationale]` |
| t61 | kael | `SPEAK_TO` | `E_JSON_PARSE: Unterminated string at line 1 column 39` |
| t64 | kael | `SPEAK_TO` | `E_SCHEMA_MISSING_FIELD: Field required [rationale]` |
| t72 | barris | `SPEAK_TO` | both classes in one turn (attempts=3) |
| t59 | barris | `WAIT` | `InferenceClientError: RetryableError: empty response` (transport, not a repair) |

`E_SCHEMA_MISSING_FIELD` uses the JSON pointer `/rationale` — the **decision-level** field — and the
thesis already records that `action.rationale` was filled in all 6 cases (`docs/thesis/ch5.md:161-162`,
6/6 in B and 3/3 in B+S2). D16's normaliser only hoists **decision → action** and reported
`hoistable_rationale_rejections = 0`, i.e. it looked the wrong way. The two `E_JSON_PARSE` payloads are
cut mid-string, which is truncation-shaped, but the rejection record does not say why.

**Promoted from BACKLOG D20 with a correction:** the parked idea proposed making `rationale` optional
for `WAIT`. The evidence says the class is not a missing value at all — the value exists one level up —
so relaxing the contract would have removed a justification from the audit trail for nothing. This gate
does the reverse hoist instead and changes no domain contract.

## D20-T1. Hoist in both directions (pure, value-preserving)

Extend the D16 normaliser (`orchestrator/turn.py`, `normalise_decision_payload` and its helpers):

1. keep the existing **decision → action** hoist for `rationale`/`dialogue`;
2. add the **action → decision** hoist: if decision-level `rationale` is absent/empty and
   `action.<TYPE>.rationale` is a non-empty string, copy it up; same for `dialogue` when the action is
   `SPEAK_TO`;
3. one pass, idempotent; never overwrite a present value; never invent (both absent → the same
   rejection as today);
4. record the hoist in the same telemetry channel as dropped keys (`hoisted_keys` count/histogram,
   digest-excluded) so a future contract drift is visible rather than silent.

## D20-T2. Classify the JSON-parse class instead of guessing

- Put `finish_reason` (and `completion_tokens` when known) into the `E_JSON_PARSE` rejection detail.
- If `finish_reason == "length"`: the existing truncation path must take over — retry at the larger
  decision budget and record `E_TRUNCATED`, not `E_JSON_PARSE`.
- If `finish_reason` is `stop`/absent: record one `E_JSON_PARSE` and do **not** add a retry; it is a
  model failure, and the trace must say so.
- Do **not** raise the base `MAX_DECISION_TOKENS` in this gate; report `completion_tokens` so the next
  gate can decide with data.

## D20-T3. Re-measure, with the D16 arm as the read-only baseline

Same design as D16: 80 ticks, 3 agents, `demo-42`, seed 42, `json_object`, 1 200-token context,
`MAX_DECISION_TOKENS=1600`, S2 off in the A/B, fresh graph per arm, fresh output directory.

- **`B_d16` is the baseline and is not re-sampled** (`benchmarks/results/external/ab-armB-d16`,
  25 turns, model `DeepSeek-V4.1-Flash`).
- **`B_d20`** is a fresh 80-tick run at the gate commit, `dirty=false`, recorded command.
- **`B_d20_s2`** is the B+S2 confirmation (same S2 settings as D16).
- Record the **resolved model id** per arm. `deepseek-flash` is the vendor's documented alias and
  stays as the configured name — do **not** pin an undocumented snapshot. But if the resolved id
  differs from `B_d16`'s, **re-run the baseline arm in the same window** (one extra 80-tick run) and
  compare like with like; report both ids. A cross-model delta is never attributed to the code.
- Report per arm: turns, attempts, strict `schema_repairs` (T3 rule), `multi_attempt_turns`,
  `transport_failures`, every error code, `hoisted_keys`, `dropped_keys`, `missing_rationale`
  rejections, `unterminated_json` rejections, actions, task completion, events kept/dropped, context
  tokens, TTFT p50/p95, tick duration.

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | Action→decision hoist works for `rationale` | `test_action_rationale_is_hoisted_to_the_decision_level`; a payload with `action.rationale` and no decision-level `rationale` is accepted on attempt 1 with no rejection |
| A2 | …and for `dialogue` | `test_dialogue_is_hoisted_when_only_the_action_carries_it` |
| A3 | Hoisting never invents or overwrites | `test_missing_rationale_everywhere_is_still_rejected`; `test_hoist_does_not_overwrite_a_present_value` |
| A4 | One pass, idempotent, one rejection max | `test_hoist_is_idempotent`; the X2 de-dup test stays green |
| A5 | Hoists are visible and digest-neutral | `test_hoisted_keys_are_counted_and_do_not_change_the_digest` |
| A6 | Parse failures are attributable | `test_truncated_json_is_retried_with_the_larger_budget` (`finish_reason="length"` → `E_TRUNCATED`, accepted); `test_broken_json_at_stop_is_one_rejection` (`stop` → `E_JSON_PARSE`, no `E_TRUNCATED`); the rejection detail carries the reason |
| A7 | Fresh measurement | 80/80 in **`B_d20`** and **`B_d20_s2`** at the gate commit, `dirty=false`, `reset_verified=true`, command + resolved model id recorded; both traces replay-verify |
| A8 | The number is reported honestly | `ab-summary.json` + `AUDIT_ANSWERS.md`: **zero** `E_SCHEMA_MISSING_FIELD [rationale]` in the fresh arms; every `E_JSON_PARSE` classified; transport separate; strict repair rate with its denominator; no `< 10 %` claim unless measured |
| A9 | Mechanical gate | `make audit` 0 fail, ruff check+format, mypy strict, unit/contract/e2e + integration + concurrency green |

**BLOCKED, not FAIL, when:** fewer than 15 admissible turns in `B_d20`, or the provider cannot finish
the run. Record the abort and hand back; the architect decides waiver/defer/revert.

## Evidence format (binding for D20)

```text
claim
file:line
test name
command + output
```

Plus the per-arm block in `benchmarks/results/external/ab-summary.json` (tracked): `arm`, 40-char
`commit`, `dirty`, `command`, resolved `model` id, timeout/retries/context/decision budget,
`ticks_completed`, `reset_verified`, trace path and the metric block above — and the same table in
`AUDIT_ANSWERS.md`. A number without a tracked artefact and a command is not evidence.

## Out of scope (explicit — changing any of these invalidates the comparison)

- **Prompt changes.** `SYSTEM_PROMPT`, `_structured_hint`, `context_builder.py` and the JSON contract
  hint stay byte-identical (`git diff main..HEAD` empty for them).
- **Switching to `json_schema`/strict mode.** Probe and record the capability only; the mode switch is
  its own gate (it changes the `structured_mode` claim).
- **Raising `MAX_DECISION_TOKENS`** or the context budget; **tuning timeouts/retries**. Report them.
- **Changing the domain contract**: `rationale` stays required; no field becomes optional; no action
  type is added or removed.
- D15 (S2 contention), D17 (seeds/second provider), D18 (off-stage agents), D19 (degeneracy), narrator
  authority, world effects, economy, movement, frontends.
- Re-sampling `B_d16`, extra seeds, extra providers.
- Claiming `< 10 %`, WN_01/WN_02, or any quality/agency improvement.
- Editing `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md` outside the role that owns them.

## Definition of done

A1–A9 hold on a clean tree; the fresh arms complete and the rationale class is **zero**; every parse
failure is classified; the thesis/README carry only measured numbers with the single-seed and
cross-model caveats; `make audit` 0 fail. The auditor's PASS is the only thing that closes D20.

## Gate history index

Full text (acceptance and merge records, the X2/X1 gates and M9–M4) is in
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
| **D20 repair-rate: close the two measured classes** | — | **active, this file** | — |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.


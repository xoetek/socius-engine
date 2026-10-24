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

# D20 (active) — technical soundness: repair rate and dialogue degeneracy

D16 shipped a normaliser and a metric split, and measured **no repair-rate improvement** (22.7 % →
29.2 % of comparable turns). It did leave a diagnosis: 6 of 8 rejections are a missing **decision-level**
`rationale` while `action.<TYPE>.rationale` is present, 2 are `E_JSON_PARSE` on a value cut mid-string,
and one turn degraded on an empty provider response. Separately, the older traces show a degeneracy
problem (34/48 utterances reusing a stock phrase) that the engine has a gate for but never wired.

This gate fixes the technical surface **before any new feature**: no world effects, no new agency, no
narration powers. Four code changes, each with its own counter, and one re-measurement.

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
| t72 | barris | `SPEAK_TO` | both classes in one turn (`attempts=3`) |
| t59 | barris | `WAIT` | `InferenceClientError: RetryableError: empty response` (transport, degraded) |

`/rationale` is the **decision-level** pointer; the thesis records that `action.rationale` was filled in
all 6 cases (`docs/thesis/ch5.md:161-162`, 6/6 in B, 3/3 in B+S2). D16 hoists only decision → action and
reported `hoistable_rationale_rejections = 0`: it looked the wrong way. The two `E_JSON_PARSE` payloads
are cut mid-string (truncation-shaped), but the rejection record does not say why. Degeneracy evidence:
`traces/demo-42/trace.jsonl` repeats a stock 6-gram in 34/48 utterances (21 × “jeszcze dziś idę ze
księgami do starszyzny”); `orchestrator/turn.py:317 _repeated_dialogue` and
`ErrorCode.E_REPEATED_DIALOGUE` exist but are never called (TD-011).

**Promoted from BACKLOG D20/D19 with corrections.** The parked D20 idea proposed making `rationale`
optional; the evidence says the value exists one level down, so relaxing the contract would remove a
justification from the audit trail for nothing. The parked D19 idea proposed measuring degeneracy;
this gate also *acts* on it with the gate that already exists.

## D20-T1. Hoist in both directions (pure, value-preserving)

In `orchestrator/turn.py` (the D16 normaliser, `normalise_decision_payload` and helpers):

1. keep the existing **decision → action** hoist for `rationale`/`dialogue`;
2. add **action → decision**: when decision-level `rationale` is absent/empty and
   `action.<TYPE>.rationale` is a non-empty string, copy it up; likewise `dialogue` for `SPEAK_TO`;
3. one pass, idempotent, never overwrite a present value, never invent (both absent → same rejection);
4. record it in the D16 telemetry channel (`hoisted_keys` count + histogram, digest-excluded).

## D20-T2. Classify the parse/empty failures instead of guessing

- Put `finish_reason` and `completion_tokens` (when known) into the `E_JSON_PARSE` rejection detail.
- `finish_reason == "length"` → the existing truncation path retries at the larger decision budget and
  records `E_TRUNCATED`, not `E_JSON_PARSE`.
- **Empty content** (`RetryableError: empty response`, t59) → retry once at **2× the decision budget**
  in the same turn; if it is still empty, record a new `ErrorCode.E_EMPTY_RESPONSE` instead of a generic
  `InferenceClientError`, and degrade once (adding the code is not a contract relaxation: no action or
  field changes). Reasoning models can spend the whole budget before emitting a
  token; today that looks like a network failure.
- `finish_reason` `stop`/absent with broken JSON → one `E_JSON_PARSE`, no extra retry.

## D20-T3. Make the repair message actionable

On a validation failure the repair prompt currently repeats the error code and a generic hint. Add the
offending **JSON pointer** and the **field list of the requested action type** (from the same models
that generate the JSON schema — not hand-written), so the second attempt has a target. This is the
repair message, **not** `SYSTEM_PROMPT`/`_structured_hint`, which stay byte-identical.

## D20-T4. Wire the repeat-dialogue gate (degeneracy)

- Call the existing `_repeated_dialogue` policy before commit for `SPEAK_TO`.
- Exact repeat within 5 ticks stays blocked; add normalisation (casefold, collapse whitespace, strip
  punctuation) so “Barris, dość” and “barris dość!” are one phrase, and a deterministic similarity
  threshold for near-duplicates of the agent's own last utterance (constant in code, test-pinned).
- On a hit: reject with `E_REPEATED_DIALOGUE` + a repair hint (“you already said this — say something
  new or act”), allow the normal repair budget, and count `repetitions_blocked`.
- This can *raise* the repair count; that is expected and must be reported, not hidden. The purpose is
  to keep degenerate lines out of events and memory.

## D20-T5. Telemetry and degeneracy metrics

Add to `bench/metrics.py` (and the arm block): `hoisted_keys`, `repetitions_blocked`,
`E_EMPTY_RESPONSE`, `truncated`, and `repair_outcomes` (recovered on attempt 2 vs degraded) per class.
Add a read-only degeneracy block computed from `commands[].action.dialogue`: verbatim duplicates,
distinct-opener ratio, 6-gram document-frequency reuse, engine-vocabulary leakage, MATTR-50. All of it
is diagnostic; none of it is a quality claim.

## D20-T6. Re-measure against `B_d16`

Same design as D16: 80 ticks, 3 agents, `demo-42`, seed 42, `json_object`, 1 200-token context,
`MAX_DECISION_TOKENS=1600`, S2 off in the A/B, fresh graph per arm, fresh output directory.

- **`B_d16` is the baseline and is not re-sampled** (`ab-armB-d16`, 25 turns, resolved
  `DeepSeek-V4.1-Flash`). If the resolved id differs at run time, **re-run the baseline in the same
  window** (one extra 80-tick run) and compare like with like; never attribute a cross-model delta to
  the code. `deepseek-flash` stays the configured name — it is the vendor's documented alias.
- **`B_d20`** is a fresh 80-tick run at the gate commit (`dirty=false`, recorded command).
- **`B_d20_s2`** is the B+S2 confirmation with the D16 S2 settings.
- Report per arm: turns, attempts, strict `schema_repairs`, `multi_attempt_turns`,
  `transport_failures`, `E_EMPTY_RESPONSE`, every error code, `hoisted_keys`, `dropped_keys`,
  `repetitions_blocked`, repair outcomes, the degeneracy block, actions, task completion, events
  kept/dropped, context tokens, TTFT p50/p95, tick duration.

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | Action→decision hoist for `rationale` | `test_action_rationale_is_hoisted_to_the_decision_level`; accepted on attempt 1 with no rejection |
| A2 | …and for `dialogue` | `test_dialogue_is_hoisted_when_only_the_action_carries_it` |
| A3 | Never invents or overwrites | `test_missing_rationale_everywhere_is_still_rejected`; `test_hoist_does_not_overwrite_a_present_value` |
| A4 | One pass, idempotent | `test_hoist_is_idempotent`; X2 de-dup tests stay green |
| A5 | Hoists visible and digest-neutral | `test_hoisted_keys_are_counted_and_do_not_change_the_digest` |
| A6 | Parse failures attributable | `test_truncated_json_is_retried_with_the_larger_budget`; `test_broken_json_at_stop_is_one_rejection`; the detail carries `finish_reason` |
| A7 | Empty responses are retried, then named | `test_empty_response_is_retried_at_a_double_budget`; `test_persistent_empty_response_is_E_EMPTY_RESPONSE_and_degrades_once` |
| A8 | Repair message is actionable | `test_repair_prompt_names_the_pointer_and_the_action_fields` (two actions, not a hardcoded list) |
| A9 | Repeat-dialogue gate is wired | `test_exact_repeat_within_window_is_rejected`; `test_normalised_repeat_is_rejected`; `test_different_dialogue_passes`; `test_repeat_counts_as_one_rejection_and_can_recover`; mutation → the named test fails |
| A10 | Telemetry and degeneracy block | `test_ab_metrics_reports_repair_outcomes_and_degeneracy`; keys present in the arm summary |
| A11 | Fresh measurement | 80/80 in `B_d20` and `B_d20_s2` at the gate commit, `dirty=false`, `reset_verified=true`, command + resolved model id recorded; traces replay-verify |
| A12 | Honest reporting | zero `E_SCHEMA_MISSING_FIELD [rationale]`; every parse/empty failure classified; `repetitions_blocked` and the degeneracy block reported; transport separate; no `< 10 %` claim unless measured |
| A13 | Mechanical gate | `make audit` 0 fail, ruff check+format, mypy strict, unit/contract/e2e + integration + concurrency green |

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

- **New features.** No world effects, economy, movement, plans, narrator powers, frontends, human input.
- **Prompt changes.** `SYSTEM_PROMPT`, `_structured_hint`, `context_builder.py` and the contract hint
  stay byte-identical (`git diff main..HEAD` empty for them). Only the **repair message** changes.
- **`json_schema`/strict mode** — probe and record the capability only; switching mode is its own gate.
- **Domain contract relaxation**: `rationale`/`dialogue` stay required; no field becomes optional; no
  action type is added or removed.
- **Raising `MAX_DECISION_TOKENS` or the context budget**; tuning timeouts/retries. The 2× retry for
  empty/truncated content is the only budget change allowed, and it is per-attempt, not the base.
- D15 (S2 contention), D17 (seeds/second provider), D18 (off-stage agents), D19 as a *quality claim*
  (this gate measures degeneracy, it does not claim prose quality).
- Re-sampling `B_d16`, extra seeds, extra providers.
- Claiming `< 10 %`, WN_01/WN_02, or any agency/quality improvement.

## Definition of done

A1–A13 hold on a clean tree; the fresh arms complete; the rationale class is **zero**; every parse/empty
failure is classified; the repeat gate blocks and counts what it blocks; the degeneracy block and repair
outcomes are reported; thesis/README carry only measured numbers with the single-seed and cross-model
caveats; `make audit` 0 fail. The auditor's PASS is the only thing that closes D20.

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
| **D20 technical soundness: repair rate + degeneracy** | — | **active, this file** | — |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.


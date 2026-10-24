# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence, thesis), README status row updated in it. History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates accepted (M0–M9)**; submission artefact `v1.0-thesis`. P0-2 event injection is accepted (Round 31, `4386cac`). **X2 is accepted (Round 41), merged at `5b49a3e` (post-merge re-check Round 42, now retired as a rule).** **cleanup-X2 is accepted and merged at `79374c5`.** **Active gate: D16 — decision-envelope normalisation and a fresh, attributable A/B.** Optional post-submission extension: **X1 — external provider experiment**. M9/M8… are archived. **D16 round labels:** number answers `D16-R1`, `D16-R2`, … in `AUDIT_ANSWERS.md`; the plain `Round N` namespace is shared by the auditor and already reached 42, so it must not be reused.

Gate: D16
Worktree: .worktrees/d16-normalise
Branch: feature/d16-normalise
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/d16-normalise (AUDIT_ANSWERS.md, AUDIT_REPORT.md)
Lifecycle: accepted
Baseline: `main` at `4eeee9b` (D16 opened at `b586591`); the measured "before" arm stays `4386cac`

---

# D16 (active) — decide the envelope, then re-measure

The X2 gate left one number and one debt. The number: **22.7 % repairs** (5/22 turns) on the recorded
`c0cf5d8` arm B. The debt: X2 measured a *frozen* prompt and validator, so the two remaining
rejectable shapes were documented and deferred (BACKLOG D16, and the Round-39 waiver). The final-tree
rerun then failed for exactly that deferred reason — see “Where this gate starts”.

This gate has one purpose: **make the engine indifferent to JSON-envelope drift, prove it
deterministically, and re-measure the A/B so the number is attributable to that change alone.** The
prompt, the context budget, the model and the decision budget stay frozen; only the pre-validation
normaliser and the diagnostics change.

## Where this gate starts (measured, 2026-10-23)

The final-tree arm-B attempt (`benchmarks/results/external/aborted-attempts.json`, 40 ticks,
80/80 turns degraded, 223 attempts) failed in four separable ways:

| Turns | Cause | Evidence |
|---|---|---|
| 31 | **extra keys on every attempt** | `E_SCHEMA_TYPE` 101 of 147 rejections: `target` 17, `type` 33, `task_id` 30, `target_id` 16, `agent` 4, `due_in_ticks` 1 |
| 31 | provider never answered within the 60 s deadline | `InferenceClientError` ×31, median 80 s for those ticks; TTFT p50 3.8 s, so generation, not prompt |
| 13 | required field absent | `action.SPEAK_TO.dialogue` ×23, `action.*.rationale` ×11 (7 with a top-level `rationale` present) |
| 5 | no action type at all | `E_UNKNOWN_ACTION: unknown action type None` |

Context was never the constraint: **mean 342 / max 416 tokens of 1 200**. The decisions were
substantively correct — a valid `BEGIN_TASK` with a valid `rationale`, plus a top-level `target`/`rationale`
and `task_ref`. `extra="forbid"` rejected the packaging (`domain/actions.py:34`, `domain/decision.py:207`).
The existing pre-validation stages only handle the *missing* `action` shape
(`orchestrator/turn.py:231 _coerce_action_shape`) and the derived `task_ref` (`:282`), so a valid
action dict with extra siblings passes through untouched (`:441`).

Raw payloads from that attempt are **not recoverable**: the aborted trace was untracked and the
worktree is gone. The fixtures in T3 must therefore be reconstructed from the tracked
`aborted-attempts.json` `error_details` histogram above; state that provenance in the test docstring.

## D16-T1. Normalise the decision envelope before validation

Extend the pure, pre-validation normaliser (`orchestrator/turn.py`, beside `normalise_decision_payload`
and `_coerce_action_shape`). **Two rules only**, both deterministic and value-preserving:

1. **Drop unknown keys.** At the decision level, keep only the fields of `AgentDecision`; inside
   `action`, keep only the fields of the concrete action model. This removes `target`, `target_id`,
   `type`/`task_id` at the wrong level, `agent`, `due_in_ticks`, and `tone` on `WAIT` (the exact case
   X2-T2.2 deferred). Dropping is not mapping: a value is discarded, never relocated on a guess.
2. **Hoist an explicitly present required string.** If `action.<TYPE>.rationale` is absent and the
   decision level carries a non-empty `rationale`, move it into the action. Same for
   `action.SPEAK_TO.dialogue` only when a decision-level `dialogue` exists (it did not in the measured
   payloads, so this is defensive, not the fix). Hoisting must never fabricate a value.

Constraints:

- **No alias mapping beyond what already exists.** `target` is ambiguous between agent/location/task
  and must be dropped, not renamed; `_coerce_action_shape` stays the only place that renames, and only
  for the missing-`action` shape it already handles.
- **Missing values stay missing.** After dropping, a payload without `action.task_id` must still fail
  the same way it does today. Normalisation must never turn a missing required field into a pass.
- **One record per provider attempt stays true** (X2-T2d): the normaliser must not create a second
  rejection for the same response.
- **Diagnostics only.** Dropped keys are telemetry (T3); they stay out of `deterministic_digest()`.

## D16-T2. Make failures attributable

1. **Transport cause.** `InferenceClientError` already carries `cause=` (`inference/client.py:373-376`)
   but the turn path stores only `"inference failed after 3 attempts"` (`orchestrator/turn.py:391-393`,
   `_record_rejection(..., None)`). Record the cause class and a bounded, redacted message on the
   `AgentTurnReport` and the rejection record — timeout vs 429 vs 5xx must be distinguishable from the
   trace alone.
2. **Run configuration per arm.** `bench/ab_external.py` records `timeout_ms`/`ttft_deadline_ms` but
   not the model id, retries, context budget or decision budget. Record all of them, plus the resolved
   provider model identifier from `GET /models` when the provider exposes one (the `deepseek-flash`
   alias can be repointed by the vendor; a sample without the resolved id is not comparable).

## D16-T3. Dropped-key telemetry (so the fix cannot hide drift)

- Per-turn count and per-field histogram of dropped keys on `AgentTurnReport`, excluded from the
  digest, serialised in the trace.
- Aggregated per arm in `bench/metrics.py` (`metrics_from_reports`), split into
  `schema_repairs` (attempts>1 with a non-transport rejection) and `transport_failures`
  (`fallback_reason` = `InferenceClientError`/`CapabilityError`), so `repair_rate` is no longer one
  number with two meanings.

## D16-T4. Fresh A/B and B+S2 at this gate

Same design as X2-T3, **unchanged parameters** so the delta is attributable: 80 ticks, 3 agents,
`demo-42`, seed 42, `json_object`, 1 200-token context, `MAX_DECISION_TOKENS=1600`, S2 off in both
arms, fresh graph per arm (`socius init-world --reset`, tick 0 verified), fresh output directory.

- **Arm A is not re-sampled.** It stays the documented `4386cac` run (`benchmarks/results/external/ab-armA`).
- **Arm B is a fresh run at the gate commit**, `dirty=false`, recorded command.
- **B+S2** is a fresh 80-tick confirmation with the same S2 settings as X2.
- Report per arm: turns, attempts, `schema_repairs`/`transport_failures` with their own denominators,
  every error code, actions, task completion, events kept/dropped, context tokens, `finish_reason`
  histogram, TTFT p50/p95, tick duration, dropped-key histogram, transport-cause histogram, run config.
- **No "< 10 %" claim.** Report the measured number; state single seed and provider instability.
- If the provider cannot complete 80 ticks, record the abort in
  `benchmarks/results/external/aborted-attempts.json` and hand back **BLOCKED** with the exact error —
  do not report a partial arm and do not re-label a historical trace as this gate's measurement.

## Acceptance (binding)

Each test must fail if the behaviour is removed; name it in `AUDIT_ANSWERS.md` with `file:line`.

| # | Requirement | Evidence |
|---|---|---|
| A1 | Extra keys are dropped, not rejected | `test_extra_decision_keys_are_dropped_before_validation` (the captured shape: `target`, `task_ref`, top-level `rationale`) is accepted on attempt 1 with no rejection; `test_extra_action_keys_are_dropped` (`tone` on `WAIT`); `test_normalisation_does_not_map_ambiguous_target` |
| A2 | Hoisting is present-value-only | `test_top_level_rationale_is_hoisted_into_the_action` (commits) and `test_missing_rationale_is_still_rejected` (nowhere to hoist from → same failure as today) |
| A3 | Dropping cannot mask a missing value | `test_dropping_extra_keys_does_not_satisfy_required_fields` (`task_id` dropped → still `E_SCHEMA_MISSING_FIELD`) |
| A4 | One rejection per provider attempt survives | existing de-dup test stays green; `test_normalisation_adds_no_second_rejection` |
| A5 | Dropped keys are visible | `test_dropped_keys_are_counted_and_do_not_change_the_digest` (count + histogram present; digest identical); metrics test in `tests/unit/test_ab_metrics.py` splits schema repairs from transport |
| A6 | Failures are attributable | `test_transport_failure_records_the_cause` (timeout cause visible in the trace); `test_arm_summary_records_run_config` (model id, timeout, retries, context, decision budget) |
| A7 | Fresh measurement | 80/80 ticks in **both** arms B and B+S2 at the gate commit, `dirty=false`, `reset_verified=true`, recorded command; new traces replay-verify |
| A8 | The number is reported honestly | `ab-summary.json` + `AUDIT_ANSWERS.md` carry the split (schema repair rate with transport excluded), zero extra-key rejections, zero "hoistable rationale" rejections, and the `dialogue`-missing residual counted separately (not fixed here) |
| A9 | Mechanical gate | `make audit` 0 fail, ruff check+format, mypy strict, unit/contract/e2e + integration + concurrency green; no `benchmarks/**` artefact edited by hand |

**BLOCKED, not FAIL, when:** fewer than 15 admissible B turns (sample too small), or the provider cannot
finish the run. Hand back with the error and the recorded abort; the architect decides waiver/defer/revert.

## Evidence format (binding for D16)

```text
claim
file:line
test name
command + output
```

Plus, for T4: the per-arm block in `benchmarks/results/external/ab-summary.json` (git-tracked) with
`arm`, 40-char `commit`, `dirty`, `command`, `model` + resolved id, `timeout_ms`, `retries`,
`max_context_tokens`, `max_decision_tokens`, `ticks_completed`, `reset_verified`, trace path, and the
metric block above — and the same table pasted in `AUDIT_ANSWERS.md`. A number without a tracked
artefact and a command is not evidence.

## Out of scope (explicit — changing any of these invalidates the comparison)

- **Any prompt change.** `SYSTEM_PROMPT`, `_structured_hint` and the context builder stay byte-identical
  **for this gate**: `git diff main..HEAD -- src/socius_engine/orchestrator/context_builder.py` and the
  prompt constants must be empty. *(Reconciled after Round 44: the earlier wording checked
  `4386cac..HEAD`, which cannot be empty — arm A predates the X2 prompt/context rewrite and ran with
  `MAX_DECISION_TOKENS=700`. The A→B delta is therefore the combined X2+D16 effect; the D16-only
  comparison is `B_x2 → B_d16`, and `ab-summary.d16_normalisation` records this.)*
- **Switching to `json_schema`/strict mode**, even if the provider now supports it — that is a separate
  experiment with its own hypothesis.
- **Fixing the missing `action.SPEAK_TO.dialogue`** (23 attempts): not normalisable without inventing
  content. Measure it, report it, leave it.
- **Tuning transport:** no timeout/retry/budget changes, no `MAX_DECISION_TOKENS` increase, no context
  increase above 1 200. Report transport failures; do not optimise them here.
- D15 (S2/turn contention), D18 (off-stage agents), D19 (dialogue degeneracy), D17 (seeds/repetitions/
  second provider), any narrator authority, world effects, economy, movement, frontends.
- Re-sampling arm A, changing the seed, or adding a second provider/model.
- Claiming `< 10 %`, WN_01/WN_02, or any quality improvement.
- Editing `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md` outside the role that owns them.

## Definition of done

A1–A9 hold on a clean tree; the fresh B and B+S2 runs complete with the split reported; the two
measured normalisation-fixable classes are zero and the residual (`dialogue`) is named; the thesis and
README carry only measured numbers with the single-seed caveat; `make audit` 0 fail. The auditor's PASS
is the only thing that closes D16.

---


## D16 acceptance record (architect, Round 44)

**Verdict.** `AUDIT_REPORT.md` Round 44: **PASS**, `Ready for merge: yes`, audited commit `e1b2b1b`,
no waiver. 277 unit/contract/e2e + 45 integration + 6 concurrency, ruff `145 files`, mypy strict 47.
`make audit` is `0 fail, 0 warn` on `main`; the worktree's `2 fail, 1 warn` are the documented
fresh-worktree link artefacts plus the stale DOCX (rebuilt post-merge).

**The mechanism works; the metric did not improve.** Both are true and both are recorded:

| Arm | Turns | Multi-attempt | Strict `schema_repairs` | Degraded | Transport |
|---|---|---|---|---|---|
| A `4386cac` (pre-X2, `MAX_DECISION_TOKENS=700`) | 38 | 17 | 0 decidable (17 unclassified — no rejection records) | 16 | 10 |
| `B_x2` (X2 sample, historical schema) | 22 | 5 (22.7 %) | — | 0 | — |
| **`B_d16` (fresh at the gate)** | 25 | **7 (29.2 % of 24; 28.0 % of 25)** | **7** | 1 | 1 |
| `B_d16_with_s2` | 23 | 4 (17.4 %) | **3 (13.0 %)** | 2 (`E_STALE_SNAPSHOT`, ticks 61/71 — D15) | 0 |

- **The normaliser never fired in the fresh runs:** `dropped_keys=0`, `extra_key_rejections=0`,
  `hoistable_rationale_rejections=0`, `missing_dialogue_rejections=0`. The envelope-drift class that
  produced 101/147 rejections on 2026-10-23 **did not recur**, so the mechanism is proven by tests and
  mutation, not by this sample.
- **The residual is model-side, not envelope-side:** 7 repair turns / 8 rejections in `B_d16`
  (6 × `E_SCHEMA_MISSING_FIELD` — a decision-level `rationale` omitted with nothing to hoist — and
  2 × `E_JSON_PARSE`; tick 72 carries both). No validator rule can invent those values.
- **The provider moved under us:** the live model resolved to `DeepSeek-V4.1-Flash`, not the model
  behind the X2 sample. `B_x2 → B_d16` is therefore a different-model comparison and is labelled as
  such; no `< 10 %` claim, no "D16 improved the repair rate" claim.

**Consequences (recorded, not silently dropped).**
- The gate's product goal (lower repair pressure) is **not** demonstrated; it is measured as flat-to-worse
  on this sample. What D16 delivers is robustness to envelope drift and a metric that can tell a schema
  repair from a provider timeout.
- `resolve_model_id` + `prompt_changed_relative_to_arm_A` are now part of every arm's provenance.
- Carry to the backlog: the required-field omission class (D20) and model-pinned comparison (D17).

**Post-merge actions (architect).** Rebuild the DOCX (`ch5.md` changed) and ask the auditor for the
D16 README row; no code change follows the audited commit.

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
| **D16 decision-envelope normalisation** | Round 44 | **accepted — merge pending** | this file |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.


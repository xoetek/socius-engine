# TASKS gate history (archived)

**Provenance only — do not implement from this file.** Moved verbatim out of
[`../TASKS.md`](../TASKS.md) on 2026-10-23 when D16 was opened, so the active contract stays
readable. Round numbers, commits and verdicts inside are historical; the authoritative verdict log is
[`../AUDIT_REPORT.md`](../AUDIT_REPORT.md).

---

# D16 — decision-envelope normalisation (accepted, Round 44) — decide the envelope, then re-measure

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


---

## Round 41 acceptance and merge record (architect, 2026-10-23)

**Verdict.** [`AUDIT_REPORT.md`](../AUDIT_REPORT.md) Round 41: **PASS**, `Ready for merge: yes`, audited tree
`015f882`. Branch tip `513ca8a` differs from the audited tree only by `README.md` and `AUDIT_REPORT.md`
(auditor-owned). Merged with `git merge --no-ff` into `main` as **`5b49a3e`**.

**Accepted numbers.** A/B `44.7 % → 22.7 %` repairs, 16 → 0 degraded turns, 1 task closed
(`ab-armB-final`, `deepseek-flash`, seed 42, 1 200-token context, single sample, **not < 10 %**); B+S2
`8 calls / 72 skipped / 8 committed / 0 rejected`, `stale_snapshot=3` (ticks 12/31/71, D15 contention,
reported not fixed). Mechanical: `audit` 0 fail/0 warn, 250 unit/contract/e2e + 45 integration + 6
concurrency, mypy strict 47 files, every trace replay-verified.

**Merge-gate exception (one-off, recorded).** `scripts/merge-gate.sh` could not pass as written:
run from `main` it read `main`'s stale Round-32 report; run from the feature worktree it rejected
`branch HEAD 513ca8a != audited commit 015f882`. The auditor must add the README row on PASS, so HEAD
necessarily moves past the audited SHA — the equality check was unsatisfiable. Before merging, the
gate's checks were verified by hand: `main` is an ancestor of the branch, the branch was not merged,
both worktrees were clean, no source/test/bench delta, and
`git diff --stat 015f882..513ca8a` contained only `README.md` and `docs/engineering/AUDIT_REPORT.md`.

**Structural fix (already on `main`).** `d384307`, `92f61a8`, `37ee595`: the gate now reads
`AUDIT_REPORT.md` from the active feature worktree, accepts HEAD equal to the audited commit *or* a
descendant whose post-audit diff is limited to `README.md` / `docs/engineering/AUDIT_REPORT.md` /
`docs/engineering/TASKS.md`, and tolerates a `main`-side delta limited to `scripts/merge-gate.sh`,
`scripts/preflight.sh` and `docs/engineering/WORKFLOW.md`. `scripts/preflight.sh` accepts the same
tooling delta. Verified before the merge: `preflight: 0 fail, 0 warn`; `merge-gate: OK`. No further
exception should be needed for the next gate.

**Carried forward.** The Round-39 waiver items are now **D16 acceptance criteria** (fresh B/B+S2 on a
pinned model, transport-failure `cause`, dropped-key counter, and the re-measured A/B). D15 (S2/turn
contention), D16, D18 (off-stage agents) and D19 (dialogue degeneracy) remain parked; none is
authorized by this merge.

**Post-merge re-check (Round 42, PASS) — the last such round.** The auditor re-audited `main` at `a407eb7`: audit 0/0, ruff
and mypy strict clean, 250 + 45 + 6 tests green, tracked postfix and 3×50-tick evidence replay-verified,
and every task PASS on the merged tree. Two notes from that round:

- The raw A/B traces are gitignored by policy and are **not** in `main`; the tracked A/B artefact is
  `benchmarks/results/external/ab-summary.json`, consistent with the thesis and README.
- A stale ignored local copy at `benchmarks/results/external/ab-armA` no longer verifies with
  `socius replay`; that is a developer-machine hygiene item for the cleaner, not a tree defect.

Cleanup worktree: `.worktrees/chore-x2-s2-contract` on `chore/x2-s2-contract` (created after the
re-check; `.vscode/tasks.json` default points at it).

---

## Cleanup-X2 acceptance and merge record (architect, 2026-10-23)

**Verdict.** `AUDIT_REPORT.md` (cleanup-X2): **PASS**, `Ready for merge: yes`, audited commit `7a2108d`,
`Benchmark: neutral (no re-stamp)`, `Waiver: none`. Branch tip `9f5d7be` differs from the audited commit
only by the audit report itself.

**Independently re-verified in `.worktrees/chore-x2-s2-contract`** (the architect check, not the audit):

- `make audit` → `0 fail, 1 warn, 8 info`; the single WARN is the DOCX mtime check and the DOCX sha256
  (`49140a76…`) is identical to `main` — a checkout-order artefact, not a content change.
- ruff `All checks passed!` / `143 files already formatted`; mypy strict 47 files; **252** unit/contract/e2e,
  **45** integration, **6** concurrency; targeted `-k "ab_external or synthesizer or prompt_fixes or turn"`
  → 29.
- Removed symbols (`build_turn`, `_turn_id`, `_unused`, `_validator`, `fallback_decision`,
  `build_messages`, `context_tokens_of`) have **0** references in `src/tests/bench`; the `src/` diff is
  pure deletion, the single added import is `from uuid import uuid4` (unused `UUID` dropped).
- `bench/ab_external.py` diff is the one-line `_assemble` dedupe; `git diff main..HEAD` shows **no** change
  under `benchmarks/`, `traces/`, `world/` or `docs/thesis/`.
- Benchmark-neutral classification is legitimate, not a bypass: the post-stamp delta is deletions plus
  additive tests, and no generated artefact was rewritten (`audit` reports INFO, not FAIL).
- `scripts/preflight.sh` from `main`: `0 fail, 0 warn`, `worktree contains main`.

**Merge.** `git merge --no-ff chore/x2-s2-contract` → **`79374c5`**. Two workflow files were uncommitted on
`main` at merge time (`scripts/gate-root.sh`, `scripts/role.sh`); they were parked in stashes so the gate
could pass and restored byte-identically afterwards, then committed separately as `f2bba7e` / `cbc65e6`.
Nothing of that WIP is folded into this merge.

**Carried forward (not authorized by this merge).** From `TECH_DEBT.md`: TD-009 (`TraceWriter` error-path
close), TD-011 (P1-5 repeat-dialogue gate unwired — overlaps parked **D19**, the likely owner),
TD-014/TD-015 (`ScriptedAdapter` unwired helpers, require an owning feature change). `D15`, `D16`,
`D18`, `D19` remain parked; the next gate is **D16** if promoted.

**Merge integrity — no post-merge audit.** The merged tree *is* the audited tree by construction: the
branch contained `main` at merge time and `--no-ff` produced `79374c5^{tree}` = `9f5d7be^{tree}`
(`070e86d7…`); `git diff 7a2108d..79374c5` is `AUDIT_REPORT.md` only; the tracked evidence
(`ab-summary.json`, `aborted-attempts.json`, the two arm summaries) is present in `main`; `make audit`
on `main` is `0 fail, 0 warn`. [`WORKFLOW.md`](../WORKFLOW.md) no longer requires a post-merge audit
(the Round-42 re-check was the last one, kept for provenance). The merged chore worktree was removed
after this record; the branch remains in history.

---

Round 39 (`AUDIT_REPORT.md`) accepted the metric work and left two blockers. This section resolves the first;
the second (process/README) closes at PASS. The X2-T3 row in the status table below and the X2-T5.5 “B arm is
79 ticks” text are **superseded** by this section.

### Waiver — arm B is the recorded `c0cf5d8` sample (X2-T3, X2-T5.5)

- **Arm B** is the recorded 80-tick run produced at `c0cf5d8`, kept byte-identical except `recorded_digest`
  (checksum-only restamp after the nested `rejected_attempts` digest exclusion).
- **Justification (verified at Round 39):** `git diff c0cf5d8..HEAD -- src/` touches only two files and neither
  changes a turn: `domain/decision.py` (the `deterministic_digest()` exclusion set,
  `"agents": {"__all__": {"rejected_attempts"}}` — hashing only) and `orchestrator/turn.py` (`error_detail`
  gains the JSON pointer, `"Field required [rationale]"` — diagnostic text only). The prompt, acceptance
  rules, activation, ordering and commit path are unchanged, so the recorded run is behaviourally identical to
  the close-out tree.
- **The final-tree rerun is recorded as aborted, not as an arm:**
  `benchmarks/results/external/aborted-attempts.json` (40 ticks, 80/80 turns degraded, 223 attempts; provider
  JSON-envelope drift plus 60 s deadline exhaustion). It must be named as such in `ab-summary.json`, the thesis
  and the README.
- **Required wording:** arm B is “the recorded sample from a tree behaviourally identical to the close-out
  tree; the final-tree rerun was aborted and is not reproduced”. No document may describe B as a run of the
  close-out tree.
- **Void condition:** if any behavioural `src/**` change lands after this point, this waiver lapses and B must
  be re-run.
- **Not dropped:** a fresh B/B+S2 run on a **pinned** model, the transport-failure `cause` in the diagnostics,
  and a dropped-unknown-key counter are **required acceptance items of the next gate (D16)**, together with the
  re-measured A/B.

### Process

- A single close-out commit cannot be reconstructed without rewriting history, which the workflow forbids. The
  split history (`8172211` metric reconciliation, `0de6037` artefact refresh, plus the earlier T5 commits) is
  **accepted as the gate’s history**; the artefact stamp at `8172211` stands because no `src/tests/bench`
  change followed it.
- `README.md` (X2 row, stale M5 row) remains auditor-owned and is updated only on PASS.
- The thesis provenance paragraph must add one sentence: the only `src/` changes after the B run are the digest
  exclusion and the `error_detail` pointer, with the `git diff c0cf5d8..HEAD -- src/` check named.

---

# X2 (archived) — narrator wired, repair measured, 80-tick A/B closed

Baseline for the "before" arm: `4386cac` (P0-2 event merge). X2 is **closed**: accepted in Round 41 and merged
into `main` at `5b49a3e` (see the Round 41 acceptance record in this archive). The branch recorded in the header carried
the gate; the waiver in the Round-39 reconciliation remains the binding explanation of why arm B is the
recorded `c0cf5d8` sample. The table below is the Round-32 snapshot, kept for provenance.

X2 commits for provenance: `ad34fed` (gate), `471eb0c` (T1/T2 provider factory, S2 wiring, repair
fixes), `6163b00`/`832abe0`/`10272bf`/`b7c2eef`/`05b969c` (T2b), `7cd4a24` (gate), `a010974`/
`10632db` (T2c/T2d), `7491cde` (artefacts). "One commit per gate" is reconciled here: X2 is one
**close-out** commit on top of these; the auditor audits the final tree, not a squash.

## Where X2 stands (implementer-reported; each item still needs the audit)

| Task | Reported | Verified by this review (`file:line`) | Still open |
|---|---|---|---|
| **T1** S2 live | `build_inference(settings, role)`; `socius run --system2/--no-system2`; counters on `TickReport`; 80-tick S2 run `calls=8 skipped=72 committed=7 rejected=1` | `inference/factory.py`, `cli/commands/run.py:48-88`, `orchestrator/tick_engine.py:200-225`, `domain/decision.py:275-286`; `tests/unit/test_provider_roles.py` (3), `test_synthesizer.py` (truth-fact refusal, non-blocking spawn) | skip-vs-call test; accepted proposal in the trace; "no tick delayed" evidence ← **T5.1** |
| **T2.1** server identity | identity overwritten before validation | `orchestrator/turn.py:83-99`, applied at `:436` | **no test** that a model-supplied `decision_id`/`tick_id` is ignored without a repair ← **T5.2** |
| **T2.2** full action contract | hint lists all six actions, `tone`/`verb`/`outcome`, "no extra fields" | `orchestrator/turn.py:318-345` | test asserts only 5 action names, no enum literals ← **T5.2**; deterministic extra-field dropping **deferred** (see T2.2 note, D16) |
| **T2.3** actionable tasks | `ZASADA: BEGIN_TASK tylko dla zadań ze statusem open…` + `startable=yes|no` per task | `orchestrator/context_builder.py:296-317` | zero occurrences of `startable` in `tests/` ← **T5.2** |
| **T2.4** readable events | `LEGENDA` lines; `ZDARZ t=<tick> <actor>-><target>: "<summary>"`; newest-first; `events_kept/dropped` | `orchestrator/context_builder.py:190-196, 322-333`; recency test `tests/unit/test_prompt_fixes.py:31` | **no current-location/co-location line** in the code; no legend/actor-target test ← **T5.2** |
| **T2b** rejection diagnostics | `RejectedAttempt`, redaction, bound, digest exclusion; `system2_last_rejection`, histogram | `domain/diagnostics.py`, `domain/decision.py:282`, `.env.example:31-32`, `config/settings.py:56-57`, `run.py:90-102`; 12 tests in `test_rejection_diagnostics.py` | no `TraceWriter` round-trip test; `socius bench` not wired; single remaining `E_COMMIT_REJECTED` unexplained ← **T5.3** |
| **T2c** S2 contract | hint only for `json_object`; `ACTION_PROPOSAL` refused; 30-tick `3/3` committed, 80-tick `7/8` | `orchestrator/synthesizer.py`, `validate_system2_proposal`; 4 tests | accepted proposal is not in the trace (counters only) ← **T5.1** |
| **T2d** truncation/dedup | `finish_reason`/`completion_tokens`; budget retry; `E_TRUNCATED`; one rejection per attempt | `orchestrator/turn.py:418-445`, `inference/client.py:350-358`; `test_one_rejection_per_provider_attempt_after_parse_failure` | **no test** for the `finish_reason="length"` retry, `E_TRUNCATED`, or `payload_source` ← **T5.4** |
| **T3** 80-tick A/B | 44.7 % → **22.7 %** repairs, 16 → 0 degraded, 0 `E_TASK_ILLEGAL_TRANSITION`, 1 task closed | `benchmarks/results/external/ab-summary.json` (tracked); Round 39 verification | **Superseded by the Round 39 waiver** in the Round-39 reconciliation in this archive: B is the recorded `c0cf5d8` sample (checksum restamp; `src/` diff is digest + `error_detail` pointer only) and the final-tree rerun is recorded as aborted. Fresh run on a pinned model → D16 |
| **T4** housekeeping | artefacts re-stamped at `10632db` (`dirty=false`), `make audit` clean | `benchmarks/results/summary.csv`, `ablations/summary.csv`, `scale.json`; audit INFO "only docs/artefacts changed since" | thesis ch. 5 §5.7 still quotes the **30-tick** run (6 turns, 50 % repairs) and has no A/B; ch. 4 has no A/B; no README X2 row ← **T5.6** |

The earlier `44.7 % → 13.6 %` figure (Round 30) is **superseded** by Round 32 and must not be cited.

---

## X2-T1. System 2 must actually run (separate from the A/B)

`llm_system2_base_url` / `llm_system2_model_alias` / `llm_system2_api_key` were read only by
`Settings`, and `MemorySynthesizer` was instantiated only in tests. That is dead configuration, not an
optional feature.

- One provider factory, `build_inference(settings, role: Literal["s1","s2"])`, selecting the matching
  base URL, model alias and key. S1 and S2 must never share a key by accident.
- `MemorySynthesizer` constructed with the S2 client in the `socius run` path and scheduled from the
  tick loop (`maybe_spawn`, cadence 10 ticks / facts threshold). It must never block the tick.
- Existing policy kept: S2 proposals go through `validate_system2_proposal` and the gatekeeper; no
  `TRUTH_FACT` write path; the S2 context budget is 3 200, not the S1 1 200.
- `system2_calls`, `system2_committed`, `system2_rejected`, `system2_errors` recorded in the trace and
  the run summary. A misconfigured S2 endpoint fails visibly; no silent fallback to the S1 key.

**Acceptance:** MockTransport tests prove S1 sends `Authorization: Bearer $LLM_API_KEY`, S2 sends
`$LLM_SYSTEM2_API_KEY`, each uses its own base URL/model, and S1 never receives the S2 key; a remote
S2 without a key raises `ProviderConfigError`. An 80-tick real-provider run with S2 enabled reports at
least one S2 call and no tick delayed by the synthesizer; a `TRUTH_FACT` proposal is still refused
with 0 gatekeeper writes.

**Status:** reported done (`tests/unit/test_provider_roles.py`, `test_synthesizer.py`); the
accepted-proposal trace field and the tick-delay evidence are in **T5.1**.

## X2-T2. Deterministic repair fixes (the B arm)

Each needs a test that fails if the change is removed.

1. **Server-owned identity fields.** `decision_id`, `session_id`, `tick_id`, `agent_id` and
   `context_id` are overwritten with authoritative values before validation. The model must not mint
   UUIDs. *Test:* a provider payload with `decision_id: "run-1"` and a wrong `tick_id` succeeds on
   attempt 1, records no rejected attempt, and never produces `E_SCHEMA_TYPE` for a UUID.
2. **Complete action contract in `json_object` mode.** The exact shape of every allowed action, the
   exact enum values (`tone`, `verb`, `outcome`), and "no additional fields"; compact, not the full
   pydantic schema. *Test:* the hint contains **all six** action names and every enum literal, and a
   `json_schema` provider gets no hint.
   **Reconciled (architect, after reviewing HEAD):** the clause "an extra `tone`/`outcome` field is
   either normalised away or rejected by a deterministic rule, not a model retry" is **deferred**, not
   silently dropped. Verified: `domain/actions.py:34` sets `extra="forbid"`, so `tone` on `WAIT` is
   still a validation failure → one repair. The final 80-tick B arm recorded **zero** extra-field
   rejections (5/5 residuals were `E_SCHEMA_MISSING_FIELD`), so the failure mode this rule targets is
   unmeasured; adding it now would also change the prompt/validator under measurement. Parked as
   **D16**; X2 keeps the prompt-level prohibition plus the completeness test.
3. **Actionable task state.** Tasks render with status and the rule: `BEGIN_TASK` only for
   `status=open`; `in_progress` means continue/`COMPLETE_TASK`/`WAIT`, never re-begin. The rule sits
   with the task lines, not only in the validator. *Test:* an `in_progress` task is labelled
   non-startable and the rendered `ZADANIA` block contains the rule; a `BEGIN_TASK` on it stays
   rejected by the validator with no write.
4. **Readability without losing events.** A one-line legend for `PRAWDA` (objective facts) vs
   `PRZEKONANIA` (beliefs), a **current-location/co-location line**, and event lines
   `t=<tick> <actor>-><target>: "<summary>"`, deterministic and newest-first. *Test:* a dialogue Event
   renders with actor/target and survives the 1 200-token budget; the prompt states where the agent is
   and who is co-located; no kept event is older than a dropped one.

**Do not** dump raw Neo4j records or a full JSON graph. If a readability change evicts events, revert
it; the event budget wins.

**Status:** 2.1/2.2/2.3/2.4 are in the tree but under-tested, and the co-location line is **missing**
(`context_builder.py` renders `MIEJSCE`/`LOCATED_IN` only through the generic slice). Closing in
**T5.2**.

## X2-T2b. Rejected-response diagnostics (blocking S2 sign-off)

The clean S2 confirmation reported rejections but stored neither the refused payload nor the reason;
"59 rejected" was not diagnosable (and was later found to be a counter bug).

Bounded, redacted rejection telemetry — **observability, not a model change**.

- Frozen `RejectedAttempt`: `attempt`, `error_code`, `error_detail`, `payload_sha256`,
  `payload_bytes`, `payload_excerpt`, `truncated`.
- `AgentTurnReport.rejected_attempts`: one record per failed S1 attempt (JSON parse, grammar/semantic
  validation, transport failure, gatekeeper rejection). The final accepted action and `attempts` stay
  as they are.
- `TickReport`: `system2_last_error`, `system2_rejection_reasons` (histogram),
  `system2_last_rejection`. S2 records the reason on every path: JSON parse, unresolved evidence,
  schema/policy rejection, gatekeeper rejection.
- **Default:** `error_code`, `error_detail`, `payload_sha256`, `payload_bytes`; **no excerpt**.
  `CAPTURE_REJECTIONS=false` and `REJECTION_EXCERPT_CHARS=2048` (`0..8192`) in `Settings` and
  `.env.example`. When enabled, a redacted, truncated excerpt; never full prompts, headers or keys.
- Redact at least `Bearer …`, `sk-…`, `AKIA…` and `api_key/token/secret/password = …`. Hash and byte
  count always describe the **raw** content; only the excerpt is redacted.
- Diagnostic fields excluded from `deterministic_digest()`.
- `capture_rejections` / `rejection_excerpt_chars` wired from settings into `socius run` (S1 and S2)
  **and `socius bench`**; defaults keep existing traces replay-stable.

**Acceptance:** tests fail if capture is removed. Cover: redaction + truncation; default has hash but
no excerpt; opt-in has excerpt; S1 bad response captured with the expected error code; S2 truth-fact
and unresolved-evidence rejections record a reason and last payload; **`TraceWriter` serialises the
nested `RejectedAttempt` record and the field survives a read-back**; diagnostics do not change the
digest. Then report the **reason histogram** of the final S2 run plus one sanitised excerpt — including
an explanation of the one remaining `E_COMMIT_REJECTED`.

**Status:** capture is implemented and tested; trace round-trip, `socius bench` wiring and the final
rejection explanation are open in **T5.3**.

## X2-T2c. S2 contract-in-prompt (blocking S2 sign-off)

The S2 prompt never stated the `System2Proposal` contract, so the narrator invented
`{"type":"System2Proposal","kind":"ACTION_PROPOSAL",…}` and every call was rejected. Fix it exactly as
P0-1 fixed S1.

- In `json_object` mode, append a compact contract to the S2 system prompt: one valid full example,
  the closed `kind` set (`REFLECTION`, `GLOBAL_EVENT`, `TASK_CREATION`, `RELATIONSHIP_DELTA`),
  required fields (`proposal_id`, `session_id`, `produced_at_tick`, `model_id`, `scope`, `confidence`,
  `summary`), exact field names, "no additional fields".
- Do not map `ACTION_PROPOSAL`/`WAIT` to `REFLECTION`: the narrator must not control an agent. Reject
  and record the reason. Normalise only an unambiguous harmless alias (`type`, `agent`, `t`), never
  invent an action.
- Evidence keys stay optional; if supplied they must resolve in the snapshot. `TRUTH_FACT` stays
  forbidden. The commit path stays `reflect`; **no** task creation or world effects in this gate.
- `system2_calls` / `system2_skipped` / `system2_rejected` stay separate, with a reason per rejected
  call.

**Acceptance:** a 30-tick real S2 run reports at least one committed reflection
(`system2_committed >= 1`) with call/skip/reject counts and a reason histogram; the accepted proposal
is visible in the trace as a **sanitised** record (proposal id, kind, redacted summary excerpt); a
`json_object`-only mock proves the contract is sent; a `json_schema` provider gets no hint;
`TRUTH_FACT` is still refused with 0 gatekeeper writes.

**Status:** reported done (`3/3` in 30 ticks, `7/8` in 80). The trace currently carries counters only —
see **T5.1**.

## X2-T2d. S1 truncation and rejection de-duplication

The captured S1 responses were coherent Polish prose cut mid-JSON (`E_JSON_PARSE: Unterminated string`).

- `finish_reason` and completion-token usage in the inference outcome and trace. If the provider
  reports `length`, retry with a larger decision budget, not as a schema error.
- Raise or derive `MAX_DECISION_TOKENS` so a full 1 200-character dialogue plus rationale cannot be
  truncated; alternatively cap dialogue length in the contract and test the boundary.
- **One** rejection per provider attempt. After `E_JSON_PARSE`, the identity-only fallback is not a
  second `E_UNKNOWN_ACTION`.
- The trace distinguishes raw provider content from a server-normalised fallback (`payload_source`).

**Acceptance:** a clean 30-tick run has zero `Unterminated string` errors; a full-length dialogue is
not truncated; `len(rejected_attempts)` equals the number of failed provider responses; a test fails
if the duplicate fallback record returns; a `finish_reason="length"` mock is retried with a larger
budget and recorded as `E_TRUNCATED`.

**Status:** implementation and the de-dup test are in; `finish_reason` retry, `E_TRUNCATED` and
`payload_source` tests are open in **T5.4**.

## X2-T3. 80-tick A/B (required)

Exactly **80 ticks**, 3 agents, scenario `demo-42`, seed `42`, model `deepseek-flash`, `json_object`,
fresh graph before each arm (`socius init-world --reset`; verify tick 0 and a clean graph version).
S2 is **disabled in both arms**. Arm **A** = `4386cac`; arm **B** = the close-out tree.

Use separate output directories; record the exact command, provider, model, **full** commit hash, seed,
tick count, `dirty` flag and reset verification. Do not reuse a run directory or append to an old
trace. Do not re-sample arm A: the provider is non-deterministic, so a rerun adds noise, not
information; A stays as the documented `4386cac` baseline.

**Metrics per arm:** turns, degraded, attempts, repairs (`attempts > 1`), every error code, actions,
`events_kept`/`events_dropped`, context tokens mean/max, TTFT p50/p95, task transitions, and whether
any task closes. Add a short qualitative dialogue excerpt (does the Kael–Barris thread remember the
previous line?).

**Acceptance:** both arms complete **80** ticks with a recorded command; the table is in
`docs/engineering/AUDIT_ANSWERS.md` and in the tracked
`benchmarks/results/external/ab-summary.json`; B's repair rate is lower than A's; B has no
`E_SCHEMA_TYPE` UUID error; the residual B error (`E_SCHEMA_MISSING_FIELD` in the current run) is
named from the captured diagnostics and explained; the report does **not** claim < 10 % unless
measured. If a provider error aborts an arm, restart it from a fresh graph and record the aborted
attempt separately — do not report a partial arm as complete.

After the A/B, one **80-tick B + S2** confirmation, reporting `system2_*`, the committed reflection,
and the `E_STALE_SNAPSHOT` count. If the remote provider rate-limits or fails, mark the task failed
with the exact error; do not silently degrade.

**Status:** Round 39 accepted the A/B numbers (44.7 % → 22.7 %, 0 degraded, 1 task closed, B beats A) and the
`E_STALE_SNAPSHOT` reporting (`stale_snapshot=3`, ticks 12/31/71). The “arm B must be a run of the close-out
tree” clause is **waived** in the Round 39 reconciliation in the Round-39 reconciliation in this archive: B is the recorded `c0cf5d8`
sample from a behaviourally identical tree, and the final-tree rerun is recorded as aborted. A fresh run on a
pinned model moves to the D16 gate.

## X2-T4. Housekeeping and thesis

- Rebuild `summary.csv` / `ablations/` / `scale.json` / `evidence` when source **or tests** changed;
  the stamp must be clean (`dirty=false`, `make audit` **0 fail, 0 warn**).
- Update `docs/engineering/AUDIT_ANSWERS.md` with claim + `file:line` + test + command/output for
  X2-T1…T3.
- Update ch. 4/5 only with the measured A/B numbers; keep WN_01/WN_02 unverified. If S2 runs, state
  which model/key/provider is used; never publish secrets. Rebuild the DOCX.
- One close-out commit (code + tests + evidence + thesis), README status row updated in the same
  commit.

**Status:** artefacts are currently clean at `10632db`, but any test/code change in T5 invalidates
that stamp; the thesis still quotes the 30-tick run → **T5.6**.

---

## X2-T5. Close-out (required before the auditor can sign X2)

Bounded: no new mechanism beyond the items below, and every item is a requirement that already
existed in T1/T2/T2b/T2c/T2d/T3/T4 or is a test for code already in the tree.

### X2-T5.1 Observability for the accepted S2 proposal (from T1/T2c)

- `TickReport.system2_last_committed: str | None` — the validated `proposal_id`, `kind` and a
  redacted summary excerpt (≤ 512 chars). Excluded from `deterministic_digest()`; serialised in the
  trace.
- Tests: the field appears in the written trace and survives a read-back; it does not change the
  digest; a cadence-skip tick increments `system2_skipped` and not `system2_calls`.
- Report, for the final B+S2 run: one committed reflection (id/kind/excerpt), the counter block, and
  tick-duration evidence that no tick waited on the synthesizer (`tick_duration_ms` max/mean for
  B+S2 vs B, plus the existing `maybe_spawn` non-blocking test).

### X2-T5.2 The tests X2-T2 already requires (from T2.1/T2.2/T2.3/T2.4)

- `test_model_supplied_identity_is_overwritten` — `decision_id: "run-1"`, wrong `tick_id`,
  `agent_id: "a:impostor"`, missing `context_id` → accepted on attempt 1, no rejected attempt, stored
  ids are authoritative. Must fail if `normalise_decision_payload` is removed.
- `test_json_object_hint_is_complete` — all six action names, `tone`/`verb`/`outcome` literals, and
  the "no extra fields" rule present; `json_schema` provider → `""`.
- `test_in_progress_task_is_not_startable` — the `ZADANIA` block carries the rule and
  `startable=no`; the validator still refuses the transition with no write.
- `test_event_line_has_actor_and_target` + legend assertion — `ZDARZ t=<tick> <actor>-><target>` for a
  dialogue event; `LEGENDA` for `PRAWDA`/`PRZEKONANIA`; the recency property test stays green.
- **T2.4 remainder**: a deterministic current-location/co-location line in `AGENT` (e.g.
  `LOKALIZACJA l:<key>|wspolobecni=a:…,a:…`, sorted), budgeted, with a test; verified not to evict
  events (compare `events_dropped` before/after at 1 200 tokens).

### X2-T5.3 Diagnostics round-trip, bench wiring, last S2 rejection (from T2b)

- `TraceWriter` test: a `TickReport` with `rejected_attempts`, `system2_last_rejection` and
  `system2_last_committed` round-trips through JSONL; the excerpt is truncated/redacted as configured.
- Wire `capture_rejections` / `rejection_excerpt_chars` into `socius bench` (today only `socius run`
  passes them: `cli/commands/run.py:90-102`; `cli/commands/bench.py` does not).
- Report the final S2 histogram and a sanitised excerpt of the **one** `E_COMMIT_REJECTED`
  (`system2_rejected=1` in the tracked `ab-summary.json`) and explain whether it is a stale snapshot,
  a lease conflict or a policy rejection. If the excerpt cannot answer that, say so; do not guess.

### X2-T5.4 Truncation and payload-source tests (from T2d)

- Mock SSE/provider returning `finish_reason="length"`: the turn retries with a larger decision budget,
  records `E_TRUNCATED`, and does not record `E_SCHEMA_*`.
- A ~1 200-character dialogue plus rationale is not truncated at the default budget (or the contract
  caps the dialogue and the boundary is asserted).
- `payload_source` is `normalised` for the fallback and `raw` for provider content, and one response
  never yields two records.

### X2-T5.5 A/B rerun and provenance (from T3)

- Rerun **arm B** to 80 ticks after T5.1–T5.4 land (the 79-tick run is not a complete arm): fresh
  graph, `socius init-world --reset`, verified tick 0, S2 off, 1 200-token context, recorded command.
  Write it to a **new** output directory (e.g. `ab-armB-final`); keep the 79-tick `ab-armB` and the
  previous `ab-armB-s2` for the record — do not overwrite or append.
- `benchmarks/results/external/ab-summary.json` must carry, per arm: `arm`, full `commit` (40 chars,
  no placeholders), `dirty`, `command`, `ticks_completed`, the metric block, `reset_verified`, and the
  trace path. Arm A keeps `4386cac` and is not re-sampled; state that explicitly in the file.
- Name the missing field behind the residual `E_SCHEMA_MISSING_FIELD` from `rejected_attempts`
  (`error_detail`), and state whether the hint covers it. Do not fix it in this gate (D16 covers the
  follow-up).
- Re-paste the dialogue excerpt from the **final** B run.
- Rerun the 80-tick **B+S2** confirmation unconditionally: T5.1 adds `system2_last_committed` to the
  trace, so the previous run cannot supply that evidence. Report counters, the committed reflection
  (id/kind/excerpt), tick durations vs B, and `E_STALE_SNAPSHOT` (parked as D15, not fixed here).

**Waived (architect, Round 39):** the “rerun arm B to 80 ticks at the final tree” clause is replaced by the
recorded `c0cf5d8` sample under the waiver in the Round-39 reconciliation in this archive. Everything else in this section stands
(full 40-char provenance per arm, the residual field named in `error_detail` — now reachable through
`benchmarks/evidence/postfix-rationale/trace.jsonl`, the dialogue excerpt, and the B+S2 confirmation). The
fresh run, the pinned model and the closed transport diagnostics move to the D16 gate.

### X2-T5.6 Thesis, README, artefacts (from T4)

- Regenerate `summary.csv`, `ablations/`, `scale.json`, `evidence` after the T5 test/code changes;
  verify `dirty=false` and an ancestor stamp with no `src/`/`tests/`/`bench/` changes since.
- ch. 5 (and ch. 4 where the measurement belongs): replace the 30-tick §5.7 paragraph with the
  80-tick A/B table, labelled as a single-seed remote-provider comparison; state 44.7 % → the final B
  value, **not** < 10 %; state the S2 counters and that S2 is excluded from the A/B; keep WN_01/WN_02
  unverified; state the 3-agent / 1 200-token / `deepseek-flash` conditions. Rebuild the DOCX.
- README: X2 status row with the final numbers and the honest caveats (no < 10 % claim, S2 contention
  parked, single seed).
- `make audit` **0 fail, 0 warn**; full suite green (unit/contract/e2e, integration, concurrency).

---

## Evidence format (binding for X2-T5)

Every claim:

```text
claim
file:line
test name
command + output
```

Additionally, for this gate:

- **A/B block** — `benchmarks/results/external/ab-summary.json` (tracked) with the per-arm fields in
  T5.5, and the same table pasted in `docs/engineering/AUDIT_ANSWERS.md`. A number without a tracked
  artefact and a command is not evidence.
- **Diagnostics** — the reason histogram, the sanitised excerpt, and the redaction proof (the excerpt
  contains no `Bearer`/`sk-`/key material).
- **S2** — counters, one committed reflection (id/kind/excerpt), and the tick-duration comparison.
- **Tests** — each required test named above must exist and fail when the behaviour is removed.
  "Implemented without a test" stays **partial** in the audit report.

Commands the auditor will run on the close-out tree:

```bash
uv run pytest tests/unit tests/contract tests/e2e -q
uv run pytest tests/integration -q
uv run pytest tests/concurrency -q
uv run ruff check . && uv run ruff format --check .
uv run mypy --strict src/socius_engine/{domain,graph,orchestrator,inference}
python3 tools/audit_repo.py
git ls-files benchmarks/results/external/ab-summary.json
```

## Out of scope (explicit — changing any of these invalidates the A/B or the gate)

- Any prompt/contract experiment beyond T2.2/T2c/hint completeness; no chasing < 10 % repair in X2.
- Deterministic normalisation/dropping of extra action fields (D16), and any fix for
  `E_SCHEMA_MISSING_FIELD` beyond naming it.
- S2 ↔ agent-turn snapshot contention (`E_STALE_SNAPSHOT`) — documented, parked as D15; S2 stays
  outside the A/B.
- Narrator authority expansion: `GLOBAL_EVENT` writes, task creation, world effects, ambient beats,
  `ACTION_PROPOSAL`/agent steering (D12/D14).
- Frontends, spectator mode, human interaction, coordinates, movement adjacency/travel time,
  economy/`TRANSFER`, day plans, narrator plans, fine-tuning (D1–D11, D13).
- Re-sampling arm A, additional seeds, or a second provider for this gate.
- Claiming WN_01/WN_02, LLM-judge quality metrics, or an S2 quality improvement.
- Committing a `SecretStr`, `.env`, full prompts, headers or keys into traces/docs; CI must not run
  with a real key on PRs.
- Touching `TASKS.md`, `AUDIT_REPORT.md`, `BACKLOG.md` from the implementer/auditor sessions (owner
  rules in [`WORKFLOW.md`](../WORKFLOW.md)).

## Definition of done

S2 runs or is explicitly disabled with a failing-config test; every T5.2–T5.4 test exists and fails
without its behaviour; a complete 80-tick A/B with full provenance is tracked and B beats A; the
stateful conversation is preserved; the thesis and README carry only measured numbers; `audit`
**0 fail, 0 warn**; no expansion features. The auditor's PASS is the only thing that closes X2.

---

# X1 (optional) — external provider experiment

**Status: delivered in Round 26 (post-submission). Archived; not part of X2.** The remote-provider
numbers live in `benchmarks/results/external/pilot.json` and thesis §5.7. The text below is kept as
the record of what was required; do not re-open it as work unless the owner promotes a new gate.

Goal: use a remote OpenAI-compatible provider (DeepSeek) to measure what the local environment could
not: quality metrics (RQ1/RQ2) and a remote-latency datapoint. **It does not verify WN_02 (VRAM) and
does not replace the local WN_01 reference measurement.**

## X1-T0. Verify the key is actually configured (done in Round 26)

The working tree's `.env` (32 lines) contains no `LLM_API_KEY`/`LLM_SYSTEM2_API_KEY`; only
`LLM_BASE_URL=https://api.deepseek.com`, `LLM_MODEL_ALIAS=deepseek-flash`,
`LLM_SYSTEM2_BASE_URL=https://api.deepseek.com`, `ALLOW_REMOTE=false`. Even if the keys existed,
nothing would read them: `Settings` has no `llm_api_key` field and `run.py` constructs
`InferenceClient` without `api_key`. Verify the keys are saved (locally), then:

- set `ALLOW_REMOTE=true` (the client refuses non-loopback URLs otherwise);
- confirm the model id against `GET /v1/models` (`deepseek-chat` is the documented one; verify
  `deepseek-flash` exists before using it).

## X1-T1. Secrets and settings

Add `llm_api_key` / `llm_system2_api_key` as `SecretStr` to `Settings`, env names
`LLM_API_KEY`/`LLM_SYSTEM2_API_KEY`; ensure `repr`/logs mask them; add empty placeholders to
`.env.example` (never real values); keep `.env` git-ignored.

**Acceptance:** a test asserts the client receives an `Authorization: Bearer …` header (MockTransport)
and that `Settings.__repr__` does not contain the secret.

## X1-T2. Wire run/bench

Pass `base_url`, `model`, `api_key`, `allow_remote` from settings to `InferenceClient` in
`cli/commands/run.py`; wire `bench/scale.py --real-provider` and `socius bench --provider` instead of
the current `SystemExit`. Record `provider=deepseek`, `hardware=remote` in every row.

**Acceptance:** a 5-turn pilot against the real endpoint succeeds; transcript pasted; no key in logs.

## X1-T3. Structured output on the provider (DeepSeek = JSON-object mode)

DeepSeek’s API documents JSON output as `response_format={"type": "json_object"}` — **not**
`json_schema`. The current client sends only `json_schema`, so against DeepSeek it would either be
rejected or degrade to `none`.

Implement a fourth mode, `json_object`:

- payload: `response_format={"type":"json_object"}` (never `json_schema` on this provider);
- the prompt must contain the word “json” (DeepSeek’s documented requirement) and `max_tokens` must
  be large enough — JSON mode can return empty/truncated content otherwise;
- negotiation order: `json_schema` (if advertised) → `json_object` (if advertised) → `grammar` →
  `none`; `InferenceOutcome.mode` must report `json_object` and the trace must record it;
- schema enforcement stays in `GrammarValidator`/`SemanticValidator`: JSON-object mode guarantees
  syntax only, so the repair rate is the metric that matters;
- capability probe: a canary with `response_format=json_object` (and a prompt containing “json”),
  not an endpoint-presence guess; DeepSeek exposes `/v1/models`, so verify the model id there.

**Acceptance:** pilot (5 turns) against DeepSeek with `mode=json_object`: non-empty JSON content,
schema-valid rate and repair rate reported, `max_tokens` documented; a MockTransport test proves
`json_schema` is never sent to a JSON-object-only provider, and that the request carries
`response_type=json_object` plus the “json” prompt. If `seed` is rejected by the endpoint, retry
without it and record the deviation.

## X1-T4. Quality metrics and judge

Run a sampled matrix (state the sample size; full 30 runs is acceptable but costly — start with
`demo`/`scale-200`, 5 seeds, 50 ticks) and a separate judge pass with a fixed rubric. Do not let the
same model judge itself without stating the bias; prefer `deepseek-chat` for generation and
`deepseek-reasoner` (or a different provider) for judging.

**Acceptance:** `benchmarks/results/external/` with tracked CSV/JSON, cost per run, provider/model
version; false-match / semantic-validity / hallucination rates derived from the judge outputs.

## X1-T5. Thesis

Add a clearly labelled “wariant zdalny” subsection/table: remote TTFT, quality metrics, token cost,
privacy/retention caveat. Keep table 4.3 (local TTFT) and WN_02 as unverified; do not merge remote
numbers into the local reference rows. Rebuild the DOCX; `make audit` 0 fail.

**Out of scope:** CI must not run with the key on PRs; if scheduled, use a repository secret and a
manual workflow. Do not commit `.env` or any token.

---

## Archive — M9 gate (accepted in Round 25)

Entry condition: M8 accepted. This is the last gate; it is about the submitted artefact, not new features.

### M9-T1. Thesis claims match the tree

- Audit ch. 4–5 sentence by sentence against the code: no “zaimplementowano” for anything absent; WN_01/WN_02 explicitly **unverified** with the hardware reason; scale numbers explicitly mock-only.
- State the two design deviations where the thesis describes mechanisms: per-node CAS with `strict_graph_version` only for the first turn of a tick; vector baseline uses a hashing embedder.
- No `[Do uzupełnienia]`/“miejsce na wyniki” anywhere; tables 4.3–4.6 consistent with `benchmarks/`.

**Acceptance:** a grep for the placeholder phrases returns nothing; each number in ch. 4.7 maps to a tracked file.

### M9-T2. Figures

The DOCX still contains six dashed placeholders: Rys. 2.2 (activity), 3.1–3.4 (layers, ontology, FSM, race), 4.1 (CLI). Replace each with a real figure **or** remove the figure and rewrite the reference into prose/table. A placeholder is not submittable.

**Acceptance:** `docs`/DOCX contains no “miejsce na rysunek”; every `Rys.` reference resolves; **table captions are unique and in document order** (the figure→table replacement introduced three duplicate numbers), and in-text references are updated.

### M9-T3. Carry-forwards that the thesis claims

- `GraphRepository.session()` / `Writer.session()` public → make private or enforce `socius_ro`/`socius_rw`; or rewrite thesis 4.2 (“no generic query API”) to match reality.
- maintenance Cypher in `cli/commands/{common,bench}.py`, `orchestrator/conflict_suite.py` → move to `graph/` or document as test/maintenance deviation.
- optional viewer paths in compose → remove the `viewer` profile services or document them as future.

**Acceptance:** `make audit` warnings for `write-path`/compose are gone or explicitly justified in the thesis; ch. 4.2 matches the enforcement.

### M9-T4. Delivery

- Final DOCX rebuilt from the sources; TOC/fields updated; PDF export if required by the faculty.
- Final `make audit` → 0 fail; full test suite green; CI green (paste the run URL if possible).
- Clean tree: no untracked files that matter; README status rows all `done`; tag `v1.0-thesis`.
- One-page `docs/thesis/SUBMISSION.md`: hardware, provider, commands to reproduce each table/figure, known limitations.

**Acceptance:** tag created; `SUBMISSION.md` exists; audit 0 fail; DOCX and (optional) PDF present.

## Archive — M8 gate (accepted in Round 23)

Entry condition: M7 accepted. This gate produces the numbers and tables in ch. 4.7–5. Same evidence format; **no fabricated measurements** — if hardware/provider is missing, say so and stop.

### M8-T1. `socius consistency-check`

Implement the command: load a run (trace + graph), execute every rule `C01–C14` via the repository checks, plus the LLM-judge cross-check where configured, and write `consistency.json` + a short Markdown report. Exit non-zero on any violation; `--rules`, `--run`, `--json`, `--fail-on` flags.

**Acceptance:** on the evidence run → 0 violations, exit 0; on an injected corruption (e.g. a goal edge removed, `last_think_tick` regressed) → non-zero with the rule id named. Add an integration test for both.

### M8-T2. Baselines

Implement the two baselines behind the same prompt/context budget accounting:

- `vector`: embeddings (`all-MiniLM-L6-v2` or equivalent), top-k chunks from the same facts/dialogue, Chroma/FAISS or a local numpy index;
- `full`: all facts + complete dialogue, truncated to the model window.

They must be selected only by the benchmark harness (never in the product path) and reuse `ContextBuilder`’s token accounting so comparisons are fair.

**Acceptance:** unit/integration test that each baseline produces a context under the same budget; a documented one-paragraph description of each for ch. 4.7.

### M8-T3. Benchmark matrix and cost model

Enable `socius bench` (currently gated to M8): 3 configs (`graphrag`, `vector`, `full`) × 5 seeds × 2 horizons `{50, 200}` = **30 runs**, plus one-factor-off ablations (activation, batching, grammar) = 15 runs. Write `benchmarks/results/summary.csv` (one row per run), a cost-model table (wall clock, tokens, GPU-hours, local $0) and the aggregation script/figures.

**Acceptance:** the matrix runs unattended; CSV + figures are **tracked in git** (`.gitignore` must not swallow them); every row records the **commit that produced it** (today the CSV says `a18669f`, which predates the M8 code), seed, config, hardware, provider, model and `dirty=false`; rerun on a clean HEAD. The grammar ablation is recorded as unmeasurable with the mock backend (no fabricated effect). Re-run `make audit` afterwards.

### M8-T4. Real-provider TTFT / VRAM

WN_01 and WN_02 need a real provider measurement, not the mock.

- If `LLM_BASE_URL` is reachable: measure TTFT p50/p95/p99 at batch 1/8/16, peak VRAM, tokens/turn; write `benchmarks/results/ttft.csv`.
- If no provider/GPU is available: **do not invent numbers**; record the blocker in `AUDIT_ANSWERS.md` and the thesis as an explicit limitation. The gate can still pass on T1–T3, but WN_01/WN_02 remain unverified and ch. 5 must not claim them.

### M8-T5. Thesis evidence and final state

Fill ch. 4.7 tables (4.3–4.6) and the ch. 5 verdicts with the measured values; update the CI URL; rebuild the DOCX; run `make audit`. Rewrite the remaining “target” claims in ch. 4/5 so they match the tree at submission (or implement the missing items).

**Acceptance:** no placeholders **and no stale “miejsce na wyniki”/“zostały zaplanowane” sentences**; every number traceable to a tracked CSV/JSON; the hashing-embedder deviation for the vector baseline is stated in ch. 4.7.6/5.4; README M8 row; audit 0 fail; DOCX rebuilt.

## Carry-forward (blocking ch. 4.2 only) — **resolved in M9-T3**

- `GraphRepository.session()` / `Writer.session()` public → made private (`_session()`) in M9-T3.
- maintenance Cypher in `cli/commands/common.py` / `orchestrator/conflict_suite.py` → moved to
  `graph/maintenance.py` in M9-T3.

Kept as the historical record; both items are closed and `make audit` reports no `write-path` warning.

## Archive — M7 gate (accepted in Round 18)

Entry condition: M6 accepted. Required for M7 done; same evidence format.

### M7-T1. `ScriptedAdapter` (the reference environment)

Implement `simulation/scripted.py`: the deterministic 3-agent / 2-location world (Kael, Barris, Marta; Karczma, Rynek) with scripted external events (e.g. tick 10 rumour, tick 20 debt due), no wall-clock, seeded substreams. It must implement every `BaseEnvironmentAdapter` method and pass the existing conformance suite parametrised over `NullAdapter` and `ScriptedAdapter`.

**Acceptance:** adapter conformance tests run against both adapters; world init is idempotent; the same seed yields identical observations.

### M7-T2. `socius replay`

`Makefile` already references `socius replay` (registered command missing). Implement it:

- load a trace (`trace.jsonl`), verify `TickReport.deterministic_digest()` against the recorded values (`--verify-checksums`), accept `--from-tick`/`--to-tick`;
- replay is read-only (no graph writes, no dispatch) unless `--into-session` is explicitly requested;
- a corrupted/modified trace must fail with a non-zero exit and a precise message.

**Acceptance:** replaying a 50-tick demo trace reproduces all digests; a one-field mutation fails; command transcript pasted.

### M7-T3. `socius view` (trace viewer, TUI or text)

Implement the read-only viewer: tick list, per-agent report (action, attempts, degraded, context tokens, latency), commands, graph-version before/after. A minimal TUI/text renderer is enough; no web UI.

**Acceptance:** runs against the demo trace non-interactively (`--limit`, `--tick`, `--json`), exits 0, renders the requested tick; snapshot/screenshot in the thesis appendix optional.

### M7-T4. Deterministic 50-tick evidence

Run the scripted scenario 3× with the same seed and mock inference; assert byte-identical `deterministic_digest()` per tick and identical command payloads. Commit the artefact set under `benchmarks/evidence/` (or `traces/` is gitignored — use a tracked path) and a `Makefile` target (`make evidence`).

**Acceptance:** `make evidence` produces the artefacts; the three runs match; `consistency_violations == 0`; **the run must use `ScriptedAdapter`** (today `bench/evidence.py` builds `NullAdapter` and its own event stream, so the reference world’s scripted events are never exercised), and the decision script must be context-aware: today 49/50 turns are `WAIT` and the single `SPEAK_TO` beyond tick 0 is rejected as `E_REF_UNKNOWN_NODE` and repaired to `WAIT`. Assert a minimum action mix (e.g. ≥3 SPEAK/MOVE) and no repaired-to-WAIT dominance. README M7 row updated.

### M7-T5. CLI truth

Makefile targets and README command list must match registered commands exactly (`db`, `init-world`, `run`, `gen-world`, `conflict-test`, `replay`, `view`). Remove or gate `bench`/`bench-ablations` until M8. Update the README CLI reference and `docs/engineering/AUDIT_REPORT.md` gaps.

### M7-T6. Gate hygiene

Full suite (`unit`, `contract`, `e2e`, `integration`, `concurrency`), ruff, mypy (domain/graph/orchestrator/inference), `audit` 0 fail, README M7 row, one commit, CI run URL (the owner must paste it; private repo).

**Carry forward:** `session()` privacy + DB roles before ch. 4.2 is final; maintenance Cypher into `graph/`; real-provider benchmark in M8; thesis ch. 4/5 still describe the target, not current state.

## Archive — M6 gate (accepted in Round 16)

Entry condition: M5 accepted. Required for M6 done; same evidence format.

### M6-T1. Selective activation

`ActivationScheduler` still only promotes agents with events (`orchestrator/activation.py`). Implement the planned score:

- inputs: event priority, task due proximity, mood/relationship delta, proximity to other agents, ticks since last decision;
- `next_think_tick` scheduling and an anti-starvation floor (`max_silence_ticks`);
- deterministic ordering and a recorded reason per agent;
- caps: `cognitive_budget` (160) and `max_silence_ticks` from settings;
- **persist `last_think_tick` (and `next_think_tick`) on every committed turn** — today neither is written by the gatekeeper/templates, so `activation_signals` always reads `0`, silence grows without bound and anti-starvation forces the whole budget (16 % of 1 000) every tick. That is budget saturation, not selective activation.

**Acceptance:** unit tests for each signal, anti-starvation, determinism (same input → same ACTIVE set), and budget capping; **an integration test that commits turns and then reads the stored signal back**; and a low-event scenario (e.g. 100 agents, 5 events) where the ACTIVE ratio is well below the budget (proves selectivity, not saturation). `TickReport` exposes the ratio and deferred count.

### M6-T2. Batched inference

Add the batch scheduler (`orchestrator/batching.py` or in `turn.py`): collect `AgentDecision` requests for the tick, sort by `agent_id`, send them in chunks of `batch_size`, map results by `request_id` (never by index), handle partial failures/timeouts, and preserve per-agent repair loops.

**Acceptance:** the coordinator must be **wired into the tick** (not just exported): `TickEngine` uses it for `ACTIVE` turns, `TickReport.batch_ids`/`batch_partial_failures` come from real batches (no hardcoded `0`/`()`), and a pipeline-level test shows `batched(tick) == serial(tick)` for a fixed seed. **The batched request must carry the same `json_schema` as the serial path** (`AgentDecision`), and a test must assert that the batched payload contains it — today `BatchRequest` is created without it, so batched generation loses grammar/schema enforcement and only the validator catches it afterwards.

### M6-T3. Scale world and measurement

- `gen-world` CLI (procedural 1 000 agents, roles, routine state machines) — `socius gen-world --agents 1000 --seed 42`;
- `--profile scale` (1 000 agents, 100 passes, batch 16, `cognitive_budget=160`);
- measure: wall clock for 100 passes, `calls/tick`, `ACTIVE` ratio, p95 tick, degraded turns, peak VRAM.

**Acceptance:** `socius run --profile scale --agents 1000 --ticks 100` must exist and run end-to-end (today `run` has no `--agents`/`--profile`; the 371 s figure came from an ad-hoc script). Commit the bench script and its CSV/trace artefact, rerun **after** the T1 signal fix (otherwise the activation ratio is just the budget), and paste hardware + numbers. Mock-only measurements must be labelled as orchestration cost, not LLM latency.

### M6-T4. CI must cover the real gates

Current `.github/workflows/ci.yml` runs only `lint`, `typecheck`, `unit` — green checks do not cover integration, concurrency or docs drift.

Add jobs:

- `integration`: `uv sync --frozen` + `uv run pytest tests/integration -q` (ubuntu runners have Docker; testcontainers works);
- `concurrency`: `uv run pytest tests/concurrency -q` (6 × 20);
- `audit`: `python3 tools/audit_repo.py`.

Mark them required in branch protection. Update the stale comment in `ci.yml`.

**Acceptance:** a run URL where all jobs execute and pass on `main`.

### M6-T5. Gate hygiene

Full suite (`unit`, `contract`, `e2e`, `integration`, `concurrency`), ruff, mypy (domain/graph/orchestrator/inference), `audit` 0 fail, README M6 row, one commit. Keep `session()` privacy and maintenance-Cypher items on the list (they are ch. 4.2 claims).

## Archive — M5 gate (accepted in Round 13)

Entry condition: M4 accepted. Everything below is required to mark M5 done. Same evidence format.

### M5-T1. Wire the turn pipeline into `TickEngine`

`TickEngine._turn` still raises `NotImplementedError` for an `ACTIVE` agent when an inference port is present (`orchestrator/tick_engine.py:131`), and `socius run` attaches no repository/writer.

Implement, per `ACTIVE` agent, in the tick's deterministic order:

1. `GraphRAGRetriever.retrieve` with the agent's allowed visibility (public + group/owner as configured);
2. `ContextBuilder` render under the 1 200-token budget (M5-T2);
3. `InferenceClient.generate` (System 1) with the negotiated structured mode;
4. `GrammarValidator` + `SemanticValidator` (M3 code) including the repair loop (≤2);
5. `TransactionGatekeeper` commit (lease/version/idempotency) and **`ActionExecutor.to_command` dispatch** — `TickReport.commands` must carry one command per committed turn and the adapter must receive it;
6. on exhausted retries **or an inference/transport failure** (`InferenceClientError`, `CapabilityError`): deterministic `WAIT`, `degraded=true`, **no graph write**, tick continues;
7. the inference seed must include the agent key, not only the tick.

`ROUTINE`/`ASLEEP` agents stay non-LLM. `socius run` must attach repository + writer so the demo writes to Neo4j.

**Acceptance (integration, Neo4j):** 20-tick demo with a mock inference backend: every `ACTIVE` turn ends in COMMIT (not `WAIT`), `consistency_violations == 0`, replay of a tick is a no-op, one invalid decision produces one repair then succeeds, two invalid produce `WAIT` + `degraded` and leave the graph byte-identical. Paste the trace summary.

### M5-T2. Context builder and budget

Add `orchestrator/context_builder.py`: deterministic rendering of the retrieved subgraph into sections `AGENT`, `RELACJE`, `PRAWDA`, `PRZEKONANIA`, `ZADANIA`, `ZDARZENIA`, with provenance (`vis=`, `src=`, `tick=`). Ordering and truncation priority must be deterministic.

**Acceptance:** unit tests with a synthetic oversized graph: rendered `estimate_tokens ≤ 1200` for S1 and `≤ 3200` **on the actual S2 path** (the synthesizer must not use its own unbounded 60-node renderer); truncation drops farthest/stalest first; two runs produce byte-identical context; no `SECRET`/unauthorised fact appears (visibility test). Record the token count in `AgentTurnReport`/trace.

### M5-T3. System 2 narrator

`orchestrator/synthesizer.py` + a worker: every `n` ticks (config) or after `k` new facts, run System 2 on a **snapshot**, produce a `System2Proposal` (reflection/task proposal), validate it with the same validators, commit it through the gatekeeper (never direct writes). The tick loop must never await it.

**Acceptance:** test proving the tick wall time is unchanged when S2 runs; S2 proposal rejected if it tries a world-truth write; cadence test; **single in-flight S2** (second `maybe_spawn` while one runs is skipped, not a second task); task exceptions are caught/logged (no “Task exception was never retrieved”); the committed action is the reflection/`validated_actions_for(proposal)`, not a synthetic `WAIT`; **the evidence keys supplied by the proposal must be checked against the snapshot** (`E_EVIDENCE_UNRESOLVED` on a missing key, no commit), and the model's keys must not be silently replaced by the snapshot's own key list.

### M5-T4. Task lifecycle

Ensure `BEGIN_TASK`/`COMPLETE_TASK`/claim map to T5/T6 with `open → in_progress → done`, invalid transitions rejected (`domain/task_fsm.py` + validator), and the graph transition is attributable to a `turn_id`.

**Acceptance:** unit FSM tests + one integration test per transition; illegal transition → `E_TASK_TRANSITION` (or documented code), no write.

### M5-T5. System 2 endpoint and provider config

`.env.example` points System 2 at the same `:8080` with a different model alias; one llama.cpp process serves one model.

**Decision required:** either a second provider endpoint/service on `:8081`, or document the same-model fallback and set `LLM_SYSTEM2_MODEL_ALIAS` accordingly. Whichever you choose, the config, compose, README and thesis 3.8 must agree.

### M5-T6. Gate hygiene

- `uv run pytest tests/unit tests/contract tests/e2e tests/integration -q` green (Docker via `DOCKER_HOST`), concurrency suite unchanged.
- `ruff`, `ruff format --check`, `mypy --strict` (domain, graph, orchestrator, inference) green.
- `python3 tools/audit_repo.py` → 0 fail.
- README M5 row updated; one commit; paste the evidence.

**Still open from earlier gates (do not lose):** private `session()` or DB roles before ch. 4.2 is final; maintenance Cypher moved into `graph/`; M6 batching/activation; M7 CLI/adapter; M8 benchmarks.

---

## Archive — M4 gate (accepted in Round 10)

### T1. Retry and timeout policy

`max_retries` is currently stored and never used (`src/socius_engine/inference/client.py:32,45`).

Implement and test:

- retry only on connect errors, `429`, `5xx` and TTFT/attempt timeout; never on `4xx` validation or grammar-compile errors;
- max 2 retries (3 attempts), jittered backoff (≈100/300 ms), sharing one **overall** deadline (the current code retries each attempt with the full `timeout_ms`, so worst-case latency is ~3× the tick budget);
- **two distinct budgets**, not one: a *first-token* deadline (`ttft_deadline_ms`, default 1 500 ms) that aborts **only until the first content chunk arrives**, and an *attempt/overall* deadline (`timeout_ms` / `remaining`) that bounds the rest of the generation. The first-token budget must also cover the wait for **response headers** (wrap `client.send(...)` with `wait_for`, not only the line iterator); otherwise a server that buffers headers can exceed the TTFT budget silently;
- expose the outcome (`attempts`, final error class) so the orchestrator can mark a turn degraded.

**Acceptance:** `tests/unit/test_inference.py` (or a new `test_inference_retry.py`) with `httpx.MockTransport` covering: success after one 503, give-up after 3 failures, no retry on 400, no retry on a schema/grammar error, timeout → retry → success. No `sleep` in the test (inject the sleep/clock).

### T2. TTFT — measure it or stop calling it TTFT

There is no streaming today; `warmup_ttft_ms` (`client.py:133-141`) measures a complete 1-token request.

Pick one and make it true:

- **A (preferred):** stream (`stream: true`, SSE), timestamp the first content chunk as TTFT, record it per call; keep total latency separately.
- **B:** rename to `warmup_latency_ms`, document "time to full 1-token response", and remove any TTFT claim from M4 code/docs until streaming lands.

**Acceptance:** a test that asserts the field's meaning (first-chunk vs total) with a fake streaming/non-streaming transport; thesis/plan must not claim WN_01 from M4 unless A is done.

### T3. Warm-up must verify, not just ping

`warmup()` (`client.py:117-141`) ignores the generated content; the docstring says it "verifies structured output".

**Acceptance:** parse the warm-up response; raise `CapabilityError` on non-JSON. Schema conformance may live in the orchestrator's `GrammarValidator` (M5) rather than in the client, but there must be **one** validator contract: either it raises, or it returns an error object that `warmup` inspects — not “the test wraps it to raise while production calls it directly”. Test with the **real** `validate_decision_json` (no local wrapper): 200 + malformed JSON → `CapabilityError`; 200 + `{}` → `CapabilityError`.

### T4. Capability probe must be evidence-based

`probe()` (`client.py:91-115`) infers `supports_json_schema=True` from `/v1/models` returning 200. With both `/v1/models` and `/health` present it reports `provider=llama_cpp` **and** `supports_json_schema=True` (verified with a mock transport). llama.cpp serves `/v1/models`, so the current heuristic over-reports.

**Acceptance:**

- probe with a canary structured request that **verifies the content**, not just a 200: grammar must return the exact expected token sequence, json_schema must parse against a minimal schema; allow enough `max_tokens` for the canary (1 is not enough);
- negative tests where the provider ignores `grammar`/`response_format` and returns plain text → the flag must be `False`;
- define and test precedence when both endpoints exist;
- test: both endpoints 200 → documented flags; `/v1/models` only → documented flags; neither → `CapabilityError`.

### T5. Enforce `allow_remote`

`allow_remote` exists in `settings.py:33` and `.env.example` but is never read.

**Acceptance:** a client/startup check that refuses non-loopback `base_url` when `allow_remote=False`; test with `http://localhost` (allowed), `https://api.openai.com` (refused), and `allow_remote=True` (allowed). Error must name the setting.

### T6. Structured-output mode: one explicit decision

Today both `json_schema` and `grammar` can be sent together (`client.py:75-81`); capability checks live only in `warmup()`; there is no `grammar: none` fallback path.

**Acceptance:**

- the client selects exactly one mode from capabilities: `json_schema` → `grammar` → `none` (validator + repair); it must **degrade** to the next supported mode when the requested one is absent, not raise — but degradation must never substitute a dummy/canary constraint for the caller's intent. If a faithful conversion is impossible, degrade to `none` and let the validator decide;
- passing both explicitly raises a validation error;
- `generate()` consults the negotiated capabilities, not only `warmup()`;
- tests: json_schema provider, grammar provider, provider with neither (fallback mode), both args → error.

### T7. Wire it into the tick loop (was deferred; now M5-T1)

Wiring inference into `TickEngine` was explicitly out of the M4 gate and is now **M5-T1**.

### T8. Tests, audit, docs

- `uv run pytest tests/unit/test_inference.py -q` green; new error-path tests included.
- `uv run ruff check . && uv run ruff format --check .` and `uv run mypy --strict src/socius_engine/{domain,graph,orchestrator}` green (add `inference` to the mypy target once it is strict-clean).
- `python3 tools/audit_repo.py` → 0 fail (warnings are allowed, list them in the answer).
- README M4 row: `partial` → `done` only when T1–T6 are green, with the evidence line.
- One commit; message names the gate and what was verified.


---

## Open repo-wide items (not M6 blockers, do not lose them)

| Item | Where | Owner action |
|---|---|---|
| `GraphRepository.session()` / `Writer.session()` public | `graph/repository.py:27`, `graph/writer.py:58` | make private or enforce `socius_ro`/`socius_rw`; thesis 4.2 claims "no generic query API" |
| direct Cypher outside `graph/` | `cli/commands/common.py`, `orchestrator/conflict_suite.py` | move maintenance queries into `graph/seed.py` |
| System 2 shares `:8080` with System 1 | `.env.example:12-13`, `settings.py:28-29` | separate endpoint/model or document same-model fallback |
| M4+ CLI commands absent | `cli/main.py` | `gen-world` (M6), `replay`/`view` (M7), `bench` (M8); remove or guard Makefile targets until then |
| plan/thesis drift | `docs/engineering/architecture/part4-sim-eval.md` §4.9 | keep budget 160 consistent (fixed in `57a4177`); re-check after each change |

## How this is audited

The auditor will: re-run T1–T6 tests and the full suite on Python 3.11 with `uv sync --frozen`; diff the claimed `file:line` against the tree; check `make audit`; and update `docs/engineering/AUDIT_REPORT.md` with a pass/fail line per task. If a task is reported done without a test, it stays "partial".


---

## Round 6 audit (commit `6b34787`)

Re-ran on 3.11: 20 inference tests, 120 unit/contract/e2e, `ruff`/`mypy` (inference included) clean, `audit` 0 fail.

| Task | Verdict | Evidence |
|---|---|---|
| T1 retry/timeout | **partial** | retries + backoff + `429`/`5xx`/connect handling are correct and tested; **no overall deadline**; `ttft_deadline_ms` is checked only after the first chunk arrives (it does not abort the attempt); `httpx.RemoteProtocolError` is not retried |
| T2 TTFT | **pass** | SSE streaming; `ttft_ms` measured at the first content chunk; test uses an injected clock |
| T3 warm-up verify | **partial** | rejects non-JSON, but `json.loads` only: `{}` passed a schema requiring `"must"` (reproduced) |
| T4 evidence probe | **partial** | canaries exist, but: provider that ignores `grammar` and returns text → `supports_grammar=True` (reproduced); json canary uses `max_tokens=1`, so `{` → `supports_json_schema=False` on a capable provider (reproduced); precedence is only asserted in a test |
| T5 allow_remote | **pass** | constructor guard + loopback allowlist + three tests |
| T6 mode negotiation | **partial** | both args rejected and capabilities consulted, but no fallback to the next supported mode — it raises `CapabilityError` instead of degrading |
| T8 tests/audit/docs | **partial** | tests/audit green, but README marked M4 done before T1/T3/T4/T6 were green |

**Required before M4 can be marked done:** fix the four partial items above, add the negative canary tests and the schema-invalid decision test, then update the README row and paste the new evidence.


---

## Round 7 audit (commit `e1d1cc4`)

Re-ran on 3.11: 26 inference tests, 126 unit/contract/e2e, `ruff`/`mypy` (inference included) clean, `audit` 0 fail.

| Task | Verdict | Reproduced evidence |
|---|---|---|
| T1 overall deadline | **partial** | overall budget + `RemoteProtocolError` retry are in; but a provider that stalls before the first byte is not aborted: with `ttft_deadline_ms=100` the call returned after **0.302 s** (`InferenceClientError`), because the deadline is checked only when a line arrives. Wrap the iterator in `asyncio.wait_for` (or set the transport read timeout to the deadline). |
| T3 schema-verified warm-up | **partial** | `validate_decision_json` **returns** a `ValidationError`; `warmup` catches exceptions only, so `warmup(..., validator=validate_decision_json)` **accepts `{}`** (reproduced). The test passes only because it wraps the validator in a local raising adapter. |
| T4 content-verified probe | **pass** | provider ignoring `grammar` → `supports_grammar=False`; truncated json canary (`{`) → `supports_json_schema=False` (both reproduced). |
| T6 mode degradation | **fail** | requesting `json_schema` on a grammar-only provider sends `CANARY_GRAMMAR` (the literal `{"canary":"ok"}` grammar) and returns `{"canary":"ok"}` as the decision (reproduced). The test asserts only that `grammar` is in the payload, not what it constrains. Degrading must fall back to `none` (validator/repair), never to a canary. |

**Before M4 is done:** fix T1 stall abort, unify the validator contract (one of raise/return, tested with the real function), and make degradation intent-preserving. Add a test that the degraded payload does **not** contain the canary literal.


---

## Round 8 audit (commit `4e7ee1a`)

| Task | Verdict | Reproduced evidence |
|---|---|---|
| T1 | **partial — regression** | stall before first byte now aborts at 0.101 s for a 100 ms deadline (fixed). But a stream that emits its first token immediately and finishes at 0.5 s is **killed at 0.201 s**: `wait_for` wraps the entire `_read_stream`, so `ttft_deadline_ms` is silently a *total generation* deadline. At 1 500 ms and ~30 tok/s, a 420-token decision can never complete. Split the first-token wait from the rest-of-stream wait; add a test “fast first token, slow tail → success”. |
| T3 | **pass** | `warmup(..., validator=validate_decision_json)` rejects `{}` with the real function (reproduced) |
| T4 | **pass** | `grammar` ignored → `False`; truncated json canary → `False` (Round 7 verified, unchanged) |
| T5 | **pass** | loopback guard + tests |
| T6 | **pass** | json_schema on grammar-only → `mode=none`, no `grammar`/`response_format` in payload, no canary content (reproduced) |

28 inference tests / 128 total pass; ruff/mypy/audit clean. **M4 remains open on T1 only.**


---

## Round 9 audit (commit `2b03f53`)

| Task | Verdict | Reproduced evidence |
|---|---|---|
| T1 two-phase | **partial** | fast first token + 0.5 s tail now succeeds (0.502 s, 1 attempt — fixed); body stall aborts at 0.101 s (fixed). **But response-header wait is outside the TTFT budget**: a handler that delays headers by 0.5 s with `ttft_deadline_ms=100` returned after **0.502 s**. Wrap `client.send(...)` in `wait_for` and add a “delayed headers” test. |
| T3/T4/T5/T6 | **pass** | unchanged from Round 8, re-verified in the suite |

29 inference tests / 129 total pass; ruff/mypy/audit clean. One narrow T1 gap remains.


---

## Round 10 audit (commit `344ef09`)

| Task | Verdict | Evidence |
|---|---|---|
| T1 three-phase | **pass** | delayed headers abort at 0.101 s for a 100 ms budget (was 0.502 s); body stall 0.101 s; fast first token + 0.5 s tail succeeds in 0.502 s |
| T2–T6 | **pass** | unchanged; 31 inference / 131 total tests; ruff/mypy/audit clean |

**M4 accepted.** M5 gate is now the active contract.


---

## Round 11 audit (commit `983f621`)

Re-ran on 3.11 with Docker: 143 unit/contract/e2e, 32 integration, 6 concurrency (120 runs), ruff/mypy/audit clean.

| Task | Verdict | Evidence |
|---|---|---|
| M5-T1 turn pipeline | **partial** | pipeline commits and degrades correctly (integration tests), but `TurnRunner.executor` is **never used** — no `DispatchCommand`, `TickReport.commands` empty, adapter receives nothing; `InferenceClientError`/`CapabilityError` are not caught, so a provider outage aborts the tick; inference seed is `tick_id` only (same for every agent) |
| M5-T2 context budget | **partial** | S1 ≤1200 enforced and tested; `mode="S2"` does not change the budget (constructor only), and the synthesizer bypasses `ContextBuilder` entirely with `_render` (60 nodes, no token check), so the 3 200 budget is not enforced on the real S2 path; no SECRET/OWNER leakage test in the builder |
| M5-T3 System 2 | **partial** | cadence/TRUTH_FACT refusal/non-blocking spawn are tested, but: no busy guard (overlapping S2 tasks possible); `create_task(_run_silently)` swallows nothing — exceptions are unretrieved; the commit path builds a synthetic `WAIT` decision instead of the reflection action (`validated_actions_for`/`build_turn` unused); `proposal_evidence_resolves` returns `bool(keys)` without checking the graph |
| M5-T4 task FSM | **pass** | open→in_progress commit; illegal transition rejected with no write (integration) |
| M5-T5 S2 endpoint | **pass** | `:8081` service, env, compose, README, thesis 3.8 + DOCX updated |

**M5 stays partial.** The dispatch gap alone means the environment never receives an action, regardless of what is committed to the graph.


---

## Round 12 audit (commit `f3cf908`)

| Task | Verdict | Evidence |
|---|---|---|
| M5-T1 dispatch/outage/seed | **pass** | `TickReport.commands` filled, adapter receives `WorldCommand`s (integration), replayed turns not re-dispatched; `InferenceClientError`/`CapabilityError` → degraded turn, tick COMMITs; per-agent `derive_seed(session, tick, agent)` |
| M5-T2 budget/builder/leakage | **pass** | `budget_for(mode)` (S1 1200 / S2 3200, explicit override honoured); S2 uses `ContextBuilder`; `_authorised` drops unowned/non-public nodes; unit tests for S2 budget and SECRET |
| M5-T3 single-flight/actions | **partial** | busy guard, done-callback and `validated_actions_for` commit verified. **Evidence is still a stub**: `_evidence_resolves(keys)` returns `bool(keys)` and the proposal's `evidence_keys` are overwritten by the snapshot's key list, so `E_EVIDENCE_UNRESOLVED` can never fire; the Round-12 answer's “exercised in test_s2_context…” is inaccurate (that test covers the budget) |
| M5-T4/T5 | **pass** | unchanged |

148 unit/contract/e2e, 34 integration, 6 concurrency pass; ruff/mypy/audit clean. **M5 remains partial on T3 evidence only.**

Residual (not an M5 blocker, note for M6/outbox): dispatch runs before `seal_tick` and its failure is unhandled — a raising adapter aborts the tick after per-turn commits, leaving graph ahead of the environment.


---

## Round 13 audit (commit `5355a39`)

| Task | Verdict | Evidence |
|---|---|---|
| T3 evidence | **pass** | model `evidence_keys` preserved; `_evidence_resolves(keys, ctx)` checks every key against snapshot nodes; missing key → `E_EVIDENCE_UNRESOLVED`, 0 gatekeeper calls, no commit; empty claim falls back to snapshot evidence |
| Dispatch ordering | **pass** | `seal_tick` before dispatch; adapter failure → `dispatch_failures=3`, `degraded=True`, tick still COMMITs |
| Regression | **pass** | 151 unit/contract/e2e, 35 integration, 6 concurrency (120 runs), ruff/mypy/audit clean |

**M5 accepted.** M6 gate (activation, batching, scale, CI) is now the active contract. Open residual: dispatch failure has no retry/outbox (counted and degraded only).


---

## Round 14 audit (commit `17878f0`)

167 unit/contract/e2e, 37 integration, 6 concurrency pass; ruff/mypy/audit clean.

| Task | Verdict | Evidence |
|---|---|---|
| M6-T1 activation | **fail** | scoring, stagger, budget cap and reasons exist, and unit tests inject signals — but nothing writes `last_think_tick`/`next_think_tick` (grep: only the read query and the seed’s `next_think_tick=0`; no template/gatekeeper update). The signal is therefore always `0`, silence grows forever, anti-starvation forces the whole budget every tick (160/1 000 = 16 %), and the measured “14.9 %” is saturation, not selectivity. |
| M6-T2 batching | **partial** | `BatchCoordinator` + 6 unit tests exist, but it is exported only: no `TickEngine`/`TurnRunner` call, `TickReport.batch_ids=()` and `batch_partial_failures=0` are hardcoded. The scale run is serial. |
| M6-T3 scale | **partial** | 1 000 × 100 measured (371 s) with mock inference — the caveat is honest — but it is not reproducible from the repo: no `run --profile scale`/`--agents`, no committed bench script/artefact, and the only automated scale test is 40 agents. |
| M6-T4 CI | **pass (structural)** | `integration`, `concurrency`, `audit` jobs added; a GitHub run URL is still needed to confirm the runner executes them |
| M6-T5 hygiene | — | pending the above |

**M6 stays partial.** Fix the signal persistence first; otherwise the scale evidence and the thesis’s activation claim are invalid.


---

## Round 15 audit (commit `6634b19`)

167 unit/contract/e2e, 39 integration, 6 concurrency pass; ruff/mypy/audit clean.

| Task | Verdict | Evidence |
|---|---|---|
| M6-T1 think clock | **pass** | `L4_think_clock` writes `last_think_tick`/`next_think_tick` in the commit tx; `test_think_clock_advances` reads it back (0→3); bench ratio falls 14.9 %→10.9 %, below the 16 % budget cap |
| M6-T2 batching | **partial** | wired into `TickEngine` (`batch_ids`/`batch_partial_failures` real, batched tick test); **but `BatchRequest` is created without `json_schema`**, so the batched path sends no `response_format` while the serial path does — `batched == serial` is tested with a mock that ignores the schema, so the inequality is invisible |
| M6-T3 scale | **pass** | `bench/scale.py` + `make bench-scale` + committed `benchmarks/scale.json`; 1 000×100 = 244.6 s at 10.9 % ACTIVE, mock-only caveat stated and `--real-provider` explicitly deferred to M8 |
| M6-T4 CI | **pass (structural)** | integration/concurrency/audit jobs added; a GitHub run URL is still required after the push |
| M6-T5 hygiene | — | pending T2 |

Note (design, not a blocker): `strict_graph_version` makes only the first turn of a tick require an exact `graph_version`; later turns accept `>=`, relying on per-node `expected_version`. This differs from the plan’s literal C4 guard and should be stated in ch. 4.4.

**M6 stays partial on T2 only.** Fix the batched `json_schema` and add the payload-equivalence assertion.


---

## Round 16 audit (commit `81d8332`)

| Task | Verdict | Evidence |
|---|---|---|
| M6-T2 batched payload | **pass** | `BatchRequest` now carries `AgentDecision.model_json_schema(mode="validation")`; unit tests assert the schema/seed reach `generate` unchanged and the batched payload equals the serial one; integration test inspects the engine’s batched calls |
| M6-T5 hygiene | **pass** | 169 unit/contract/e2e, 40 integration, 6 concurrency; ruff/mypy/audit clean; clean-clone audit fixed by unlinking the untracked `.pages`/`.pdf` |
| M6-T4 CI | **accepted with provenance note** | all six jobs owner-reported green; clean-clone simulation reproduces every job locally; run URL still not recorded (private repo, unauthenticated API) |

**M6 accepted.** M7 gate is the active contract. Design deviation recorded: only the first turn of a tick requires an exact `graph_version`; later turns accept `>=` with per-node CAS (thesis ch. 3 updated, DOCX rebuilt).


---

## Round 17 audit (commit `6df242b`)

186 unit/contract/e2e, 40 integration, 6 concurrency pass; ruff/mypy/audit clean; CLI warnings dropped to 0.

| Task | Verdict | Evidence |
|---|---|---|
| M7-T1 ScriptedAdapter | **pass** | deterministic 3-agent/2-location adapter, conformance suite parametrised over `NullAdapter` + `ScriptedAdapter` (10) plus 7 unit tests |
| M7-T2 replay | **pass** | `socius replay --verify-checksums` → 50 ticks verified; tampered trace → exit **4** with a precise digest mismatch; filters work |
| M7-T3 view | **pass** | text renderer for tick/agents/commands/batch; `--tick`, `--limit` work |
| M7-T4 evidence | **partial** | artefacts committed and 3 runs identical, **but `bench/evidence.py` uses `NullAdapter`**, not the reference `ScriptedAdapter`, and the traces are 49 WAIT + 1 SPEAK; from tick 5 the SPEAK target is rejected (`E_REF_UNKNOWN_NODE`) and repaired to WAIT. So the evidence does not exercise the reference world, its scripted events, or the SPEAK fix to any meaningful degree. |
| M7-T5 CLI truth | **pass** | `db/init-world/run/gen-world/conflict-test/replay/view` registered; `bench*` exits 2 with an M8 message; audit CLI warnings 0 |
| M7-T6 hygiene | **pass with CI-URL caveat** | owner-reported green; run URL still missing (private repo) |

**M7 stays partial on T4 only.** The evidence must be rebuilt on `ScriptedAdapter` with a context-aware decision script and an action-mix assertion.


---

## Round 18 audit (commit `2c8f367`)

| Task | Verdict | Evidence |
|---|---|---|
| M7-T4 evidence on reference world | **pass** | `bench/evidence.py` uses `ScriptedAdapter` + its scripted events and a context-aware `ScriptedInference`; 3 × 50 ticks identical; actions `SPEAK_TO 24, BEGIN_TASK 1, COMPLETE_TASK 1, MOVE_TO 1, WAIT 28`; 0 degraded; `consistency_violations=0`; replay verifies 50 digests |
| M7-T1/T2/T3/T5 | **pass** | unchanged from Round 17; replay tamper → exit 4; view renders the new ticks; CLI parity |
| M7-T6 | **pass with caveat** | CI owner-reported green; run URL still missing (private repo) |

186 unit/contract/e2e, 40 integration, 6 concurrency pass; ruff/mypy/audit clean (4 warnings: optional viewer paths + two maintenance-Cypher locations).

**M7 accepted.** M8 gate (consistency checker, baselines/matrix, real-provider TTFT, thesis evidence) is the active contract.


---

## Round 22 audit (commit `d7b7dfe`)

192 unit/contract/e2e, 44 integration, 6 concurrency pass; ruff/mypy/audit clean.

| Task | Verdict | Evidence |
|---|---|---|
| M8-T1 consistency | **pass** | `socius consistency-check` over C01–C14 + trace findings; clean graph → 0 violations, injected `LOCATED_IN`/`visibility` → exit 5 naming C05/C12; integration tests |
| M8-T2 baselines | **pass with deviation** | `FullContextBaseline` + `VectorBaseline` packed through the same `estimate_tokens`/1200 budget and wired via `TurnRunner.context_renderer`; no product import of `adapters` (tested). The vector embedder is a deterministic hashing bag-of-words because `all-MiniLM` was unavailable — now stated in ch. 4.7.6/5.4 |
| M8-T3 matrix | **partial** | 30 matrix rows (3 configs × 5 seeds × 2 horizons) + 40 ablation rows (incl. control) exist, but `benchmarks/results/` is **gitignored**, so the CSV/JSON cited by the thesis are untracked, and the rows record **`commit=a18669f`** — a commit that predates the M8 bench code. `grammar` ablation correctly marked unmeasurable |
| M8-T4 real provider | **blocked (accepted as documented)** | no provider on :8080/:8081 and no discrete VRAM; no `ttft.csv`; WN_01/WN_02 marked unverified in the thesis (tables say “brak pomiaru”) — acceptable per gate |
| M8-T5 thesis | **partial** | tables 4.4–4.6 filled from artefacts and DOCX rebuilt, but ch. 4.7.4–4.7.6 and ch. 5 still contain “Tabela … zawiera miejsce na wyniki” / “zostały zaplanowane” sentences; ch. 5 RQ3 said “dla 200 i 1000” while listing 50 too. Fixed in the text; requires rebuild |

**M8 stays partial on T3/T5 traceability.** Track the results, rerun the matrix at a clean HEAD, and the numbers become citable.


---

## Round 23 audit (CI green recorded; M8-T3/T5 still open)

**CI provenance.** The project owner reports that after pushing, **all GitHub checks are green**. This is recorded as owner-confirmed evidence; the run URL is still not pasted (private repo), so it is not first-hand in this document.

**What CI green does not cover.** The audit job (until now) did not check whether the numbers cited by the thesis come from *tracked* artefacts. I added that check:

- every `benchmarks/results/...` path cited in `docs/thesis/*.md` must exist **and be tracked**;
- benchmark summaries must be stamped with one commit and `dirty=false`.

Result on the current tree:

```
FAIL bench  thesis cites an untracked benchmark artefact  benchmarks/results/summary.csv
WARN bench  stamped a18669f, HEAD 9300eda…; rerun at a clean HEAD
```

So M8 remains open on the same two items:

1. rerun `socius bench` and `bench/scale.py` at a clean HEAD (stamp the current commit, `dirty=false`);
2. commit `benchmarks/results/summary.csv`, `summary.json`, `ablations/summary.csv` (the directory is now trackable), then rebuild the thesis artefacts/DOCX if any number changes.


---

## Round 23 audit (accept M8)

- `benchmarks/results/{summary,ablations/summary}.csv` are **tracked**, 30 + 40 rows, `commit=bbd474f1…`, `dirty=False`; `benchmarks/scale.json` has 50/200/1000 rows with 15.6/51.8/272.8 s and `dirty=False`.
- The stamp-vs-HEAD warning was a genuine audit-rule bug: a run cannot be stamped with the commit that contains its own results. The audit now accepts an **ancestor** stamp when `src/`, `tests/`, `bench/` are unchanged since it; code changes after the stamp still fail.
- Thesis: no stale “miejsce na wyniki”/“zaplanowane” sentences; tables 4.4/4.5 and ch. 5 RQ3 match the artefacts (272.8 s, 109.4 calls/tick, 10.9 % ACTIVE, 0 degraded); DOCX rebuilt.
- T4 remains a documented hardware blocker: no provider/VRAM, WN_01/WN_02 unverified — accepted per the M8 gate.
- Tests: 192 unit/contract/e2e, 44 integration, 6 concurrency; ruff/mypy clean; `audit` 0 fail, 5 warn.

**M8 accepted. M9 (submission readiness) is the active gate.**


---

## Round 24 audit (commit `27a207d`)

| Task | Verdict | Evidence |
|---|---|---|
| M9-T1 claims | **pass** | no placeholders/“miejsce na…” in md or DOCX; numbers map to tracked artefacts; WN_01/WN_02 marked unverified; CAS + hashing-embedder deviations stated |
| M9-T2 figures | **partial** | six placeholders gone; 3.1–3.4/4.1 replaced by tables/prose/real CLI output; **but ch. 3 now has duplicate table numbers 3.4, 3.5 and 3.6 and the captions are out of order** (new tables inserted at the top without renumbering). Audit `tables` → 3 FAIL + 1 WARN |
| M9-T3 carry-forwards | **pass** | `_session()` private; `graph/maintenance.py` backs CLI/bench/conflict/evidence; no `write-path` warning; viewer compose profile removed; audit warns 0 |
| M9-T4 delivery | **partial** | `docs/thesis/SUBMISSION.md`, DOCX, tag `v1.0-thesis` exist, but the tagged tree still has the duplicate table numbering; move the tag after the fix and rebuild |
| Tests | **pass** | 192 unit/contract/e2e, 44 integration, 6 concurrency; ruff/mypy clean |

The bench stamp rule was also fixed as proposed (`ancestor` + no `src/tests/bench` changes since), and correctly caught the M9 code change before the rerun.

**M9 stays partial on table numbering.** Renumber ch. 3 captions in document order, update every `Tabela 3.x` reference, rebuild the DOCX/PDF, re-run `make audit`, and move the tag.


---

## Round 25 audit (accept M9 — final)

- Ch. 3 tables now run **3.1–3.13 in document order**, duplicates removed (the redundant ontology summary was dropped); `audit` `tables` check passes.
- Manual reference pass found three stale cross-references left by the renumbering — `tabela 3.6` (visibility → **3.7**), `tabela 3.8` (conflict policies → **3.10**), and ch. 5 “sprzęcie z tabeli 3.11” (→ **4.7.2**). Fixed; DOCX rebuilt.
- `audit` → **0 fail, 0 warn, 8 info**; 192 unit/contract/e2e, 44 integration, 6 concurrency; ruff/mypy clean.
- Tag `v1.0-thesis` moved to the corrected commit, so the tagged tree contains the fixed thesis and DOCX.
- Remaining limitation is substantive, not editorial: WN_01/WN_02 are unverified (no provider/VRAM); this is stated in table 4.3, ch. 5 and `docs/thesis/SUBMISSION.md`.

**M9 accepted. All milestones done.**

## Archive — D20 gate (accepted Round 46, merged `a4c1d2a`)

Closed 2026-10-25. Body below is the contract as it stood at acceptance; only the heading lost the
word "(active)". The auditor's report is `docs/engineering/AUDIT_REPORT.md` at `53b729f`
(audited commit `f8f4645`; Round 45 was PARTIAL on the A12 attribution and Round 46 re-audited the
docs-only remediation).

**Merge record (architect, no post-merge audit).**

| Check | Result |
|---|---|
| Merge commit | `a4c1d2ab47ac50ca721d930e9478e371a33d6494` (`--no-ff`, no conflicts) |
| Tree equality | `a4c1d2a^{tree} == feature/d20-repair^{tree}` = `1fa24cf5baad1d102fb0398ee5ff7906599cd542` |
| Delta vs audited commit | `git diff --name-only f8f4645..a4c1d2a` → `docs/engineering/AUDIT_REPORT.md` only |
| Tracked evidence | `git ls-files benchmarks/results/external benchmarks/evidence` → both D20 arm summaries plus the D16/earlier ones |
| `make audit` | `0 fail, 0 warn, 8 info` on `main` after the DOCX rebuild (was `0 fail, 1 warn` — DOCX older than sources — before it) |

**Outcome (measured, for the record).** `B_d20` 23 turns / 0 multi-attempt / 0 strict schema repairs /
0 transport failures / 17 hoists (2 `rationale`, 15 `dialogue`); `B_d20_with_s2` 25 turns / 4
multi-attempt (1 `E_REF_UNKNOWN_NODE`, 3 `E_TRUNCATED`, all recovered on attempt 2) / 4 degraded
(`E_STALE_SNAPSHOT`). The repair rate did not improve where it is comparable (17.4 % → 16.0 %) and
the degeneracy block is worse on 6 of 8 diagnostics (6-gram reuse 2.9 % → 16.0 % in B, 3.9 % → 6.3 % in
B+S2; opener diversity down; `repetitions_blocked = 0` in every arm). The gate's real product is
attribution: every parse/empty/truncation failure is now classified, and the repeat gate is wired,
tested and counted. The auditor verified the hoist's causal bound at 2 of 23 turns and refused a
causal claim for the 15 dialogue hoists.

**Hand-offs recorded at merge:**

1. DOCX rebuilt on `main` with `tools/pages_to_docx.py` at `e0c5487` (never hand-edited).
2. Raw provider traces are gitignored by policy; the D20 copies were preserved outside the worktree
   in `traces/d20/*.trace.jsonl` (main checkout, untracked) and remain in `.worktrees/d20-repair`.
   The worktree was **not** removed, so the re-playable evidence is not lost.
3. `README.md` status row for D20 is still missing — `README.md` is auditor-owned and outside the
   architect's write surface; recorded as an open metadata item, not a merge condition.
4. `cleanup-d20` was **not opened** (human decision at merge time); recorded in
   [`BACKLOG.md`](../BACKLOG.md) as parked housekeeping.

---

# D20 — technical soundness: repair rate and dialogue degeneracy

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



## Archive — D21 gate (accepted Round 48, merged `5e1d837`)

Closed 2026-10-25. Body below is the contract as accepted, including the architect's mid-gate
amendment of the same day; only the heading lost the word "(active)". The auditor's report is
`docs/engineering/AUDIT_REPORT.md` at `2f3ae61` (audited commit `9d5df64`). **Round 47 FAILed** because
the architect amended `TASKS.md` on `main` after the implementer had committed evidence — the branch no
longer contained the binding contract. The implementer merged `main` (`73c4e81`) and aligned the
evidence (`9d5df64`, docs-only), and Round 48 passed. Lesson recorded for the architect: amend the
contract *before* the evidence commit, never mid-gate.

**Merge record (architect, no post-merge audit).**

| Check | Result |
|---|---|
| Merge commit | `5e1d837022898ca94b562fa4dc9a981950c9c43b` (`--no-ff`, no conflicts) |
| Tree equality | `5e1d837^{tree} == feature/d21-prompt-contract^{tree}` = `e100bd32ad88510d0a65fd9ac51b070198f76f3f` |
| Delta vs audited commit | `git diff --name-only 9d5df64..5e1d837` → `docs/engineering/AUDIT_REPORT.md` only |
| Tracked evidence | `git ls-files benchmarks/results/external` → both D21 arm summaries added (14 files total under `external`) |
| `make audit` | `0 fail, 0 warn, 8 info` on `main` after the DOCX rebuild |

**Outcome (measured).** `B_d21_base` (`39ea820`, `dirty=false`) 21 turns / 22 attempts / 1 multi-attempt /
1 truncated / 1 degraded; `B_d21` (`329ef3b`, `dirty=false`) 22 / 22 / 0 / 0 / 0. The gate's mechanism
result holds: action → decision `rationale` hoists **2–3 → 0**. The cost is now explicit — because
`ActionBase.rationale` is required (`domain/actions.py:37`), the reverse D16 hoist fires on **22/22**
turns (base 1/21), so total hoists rose **15 → 36**: the prompt ambiguity was moved, not eliminated.
No repair-rate claim (0 → 0 strict schema repairs; the ±1-turn deltas are the recorded noise band), and
the degeneracy block worsened on all four pooled statistics (opener ratio 0.4167 → 0.1429, 6-gram reuse
2.73 % → 17.03 %, engine vocabulary 0 → 0.3571, MATTR-50 0.9354 → 0.8506), reported as diagnostics.

**Hand-offs recorded at merge:**

1. DOCX rebuilt on `main` with `tools/pages_to_docx.py` at this merge (466 blocks, 5 figures; D21 added
   a `ch5.md` measurement paragraph).
2. Raw traces are gitignored by policy; the D21 copies were preserved in `traces/d21/*.trace.jsonl`
   (main checkout, untracked) and remain in `.worktrees/d21-prompt-contract`. The worktree was **not**
   removed, so the re-playable evidence is not lost.
3. `README.md` still has no D21 row and line 49 still reads "D20 (active)" — auditor-owned, outside the
   architect's write surface; remains an open metadata item.
4. The measurement question D21 exposed is promoted straight into the next gate (D25) rather than parked:
   the pooled degeneracy block cannot separate self-repetition from cross-speaker echo, and it counts
   prompt-mandated `tick` as leakage.

---

# D21 — prompt-contract clarity: advertise `rationale` once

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



## Archive — D25 gate (accepted Round 49, merged `1bfdbb6`)

Closed 2026-10-25. Body below is the contract as accepted; only the heading lost the word "(active)".
The auditor's report is `docs/engineering/AUDIT_REPORT.md` at `0809a69` (audited commit `27ba0ac`).
**A13 is a recorded gap**: the 20-row blind review sheet was emitted and is unrated, which the contract
allowed ("does not block the other items"). It stays open for the human owner and the architect.

**Merge record (architect, no post-merge audit).**

| Check | Result |
|---|---|
| Merge commit | `1bfdbb618251b1562ecddaf1ba56d31e92e11c54` (`--no-ff`, no conflicts) |
| Tree equality | `1bfdbb6^{tree} == feature/d25-measurement^{tree}` = `58d0b1bcc59cc562ea708e6099f7e76ac1d06008` |
| Delta vs audited commit | `git diff --name-only 27ba0ac..1bfdbb6` → `README.md`, `docs/engineering/AUDIT_REPORT.md` (both merge-gate–allowed metadata) |
| Tracked evidence | `benchmarks/results/measurement-v2.json` added; arm summaries untouched (no re-stamp, measurement-only gate) |
| `make audit` | `0 fail, 0 warn, 8 info` on `main` |

**Outcome (measured, and this is the gate's real product).**

| arm | `claims_completed_tasks` | `verified_task_closures` | `verified_effect_changes` |
|---|---|---|---|
| `B_d16` | 0 | **0 / 3** | **0 / 4** |
| `B_d20` | 1 | **0 / 3** | **0 / 4** |
| `B_d20_s2` | 1 | **0 / 3** | **0 / 4** |
| `B_d21_base` | 1 | **0 / 3** | **0 / 4** |
| `B_d21` | 1 | **0 / 3** | **0 / 4** |

No run in the project's history has ever changed the world it negotiates about. The other corrections:

- **"engine-vocabulary leakage" was prompt compliance**: `engine_keys = 0.0` in every arm; the ratio was
  entirely `tick`/`ticks`, which `SYSTEM_PROMPT` mandates. It is now reported separately as
  `prompt_mandated_time`.
- **The D21 17.03 % "reuse" is `barris` repeating himself**, not echo: `by_speaker` gives barris
  **0.2876** vs kael **0.0366** (`max_document_frequency = 2`, self near-duplicates = 0). The agent who
  owes the debt is the one recycling phrases — the signature of an agent with no action to take.
  *(Note: the `README.md` row added after the audit describes this as "cross-speaker echo"; the
  per-speaker data contradicts that wording. README is auditor-owned, so it is flagged here, not
  edited.)*
- **Answerhood** is now measurable and thin: D21 0.375 within 5 ticks, Wilson [0.137, 0.694].
- Variance honesty is live: the derived table labels comparisons `distinguishable` /
  `indistinguishable` and carries the measured run-to-run noise floor.

**Hand-offs recorded at merge:**

1. DOCX not rebuilt — D25 touched no `docs/thesis/ch*.md`; `make audit` reports no DOCX warning.
2. No new traces; the gate recomputed from the stored arms. Raw traces remain in `traces/d16|d20|d21`
   and in the retained worktrees.
3. `README.md` is stale: it gained a D25 row after the audit (allowed metadata) but still has **no D20 or
   D21 row**, its D25 row calls the repetition "cross-speaker echo" (contradicted above), and
   "Current work contract" now points at D25 while D23 is active. Auditor-owned, outside the architect's
   write surface.
4. A13 (blind review) was **completed post-merge** by the architect — see the appendix below. It is
   *not* audit evidence for this gate (the audit had already closed with the gap recorded); it is
   recorded here because it belongs to D25's record and informs D23. The sheet and its separate key
   remain gitignored artefacts (`benchmarks/results/measurement-v2-review-{sheet,key}.md`).

### A13 appendix — blind review, completed 2026-10-25 (architect, post-merge)

Method: the sheet was read and rated **before** the key was opened. Two yes/no questions per row, 20 rows,
10 per arm, seed 25. Nothing was scored automatically.

| arm | rows | (a) responds | (b) moves the situation forward |
|---|---|---|---|
| `B_d21` (hint advertises `rationale` once) | 10 | 10/10 | **7/10** |
| `B_d21_base` (old hint) | 10 | 10/10 | **2/10** |

Rows judged *not* forward-moving: base R01, R02, R03, R05, R08, R12, R17, R19 (8) and treatment R07, R11,
R13 (3).

**What this says, and what it does not.**

- It is the first human read that contradicts the metrics: D21's pooled 6-gram reuse went **2.73 % →
  17.03 %** (worse) while forward movement went **2/10 → 7/10** on the same pair. Plausible explanation:
  the base's lines are short procedural deferrals (“chodźmy za zaplecze”, R01/R02/R03/R12/R19), while the
  treatment's long, repetitious lines are *commitments* (“trzy sztuki złota odkładam wieczorem”, R14) —
  i.e. phrase reuse can rise while the negotiation advances. That is a direct warning against reading
  `six_gram_reuse` as a quality proxy in either direction.
- It is **not** a result. n = 10 per arm, one rater, and the rater could partly infer the arm from style
  (treatment lines are longer and contain “przy szynkwasie”), so blinding was imperfect.
- Question **(a) has no discriminating power** as applied: 20/20 for both arms. Either every line really
  does take up the previous one, or the question is too lenient. Next time it should be “does it answer
  the *specific question or request*”, not “does it respond in any sense”.
- Therefore A13's honest summary is: **the instrument works and produced a signal; the signal is a hint,
  not a verdict, and it should be re-run with two raters and length-matched sampling before anyone cites
  it.**

---

# D25 — measurement honesty: outcome, answerhood, degeneracy v2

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

---

# D23 (closed) — settleable debt: make the payment expressible and the closure verifiable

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

## D23-T3a. Amendment 2026-10-25 (architect) — handle normalisation is part of the channel

**The finding.** `B_d23`'s contract-compliant arm at `09d995b` shows the model *choosing to pay* —
`GIVE` attempts at ticks 35, 36, 60 and 72 — and every attempt rejected as `E_REF_UNKNOWN_NODE` on
`/action/target_object_id` because it wrote **`i:i_mieszec`**. That is not a model error: the context
renderer prints items as `ITEM i:{key}` (`orchestrator/context_builder.py`, `_node_line`), agents as
`AGENT a:{key}` and places as `MIEJSCE l:{key}`, and the engine already strips the `a:`/`l:` prefixes
(`gatekeeper.strip_handle`) — but not `i:`. The engine teaches three prefixes and accepts two.

**The decision.** Value-preserving handle normalisation for the identifier fields is **part of T1**:
`i:` on `target_object_id` and `t:` on `task_id` are stripped exactly as `a:`/`l:` already are. This is
the same class as D16/D20 normalisation, not a relaxation: no value is invented, no required field
becomes optional, no action/verb/field is added, and a handle that is unknown *after* normalisation is
still rejected.

**Why now, and why this is not goal-post moving.** The asymmetry is visible in `main` without any arm:
the renderer emits `i:`, the validator strips only `a:`/`l:`. D23 did not create it; D23 made it
observable. Two samples already exist and **both are inadmissible as gate evidence**:

- `/tmp/d23-treatment-fixed-normaliser/` (`035eeaa`) — produced under a rule the auditor had already
  ruled out of A5, and it *wins*; adopting it now would be selection on the outcome. It is retained for
  the record and must not appear in the gate table.
- `09d995b` — the contract-compliant negative, which stays the record of what the unamended contract
  does.

The amended contract therefore requires **fresh evidence**: one new treatment arm at the commit that
carries this normalisation, with the same baseline (`B_d23_base`, `af0eec8`, still valid — the
amendment changes no baseline behaviour, because `af0eec8` predates the GIVE mapping entirely).

**Void condition (binding, A15).** If the fresh arm does not clear A6 *and* A8, the normalisation is
**reverted** (`git revert`), D23 is recorded as a **negative result** with the `09d995b` numbers, and
nothing is merged. The amendment buys exactly one attempt, measured, not a pass.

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
| A5 | Scope of the contract | no new action type, no new verb, no new decision field; the diff outside `world/`, `SYSTEM_PROMPT`'s single clause, the settlement predicate, the T3a handle normalisation, tests and docs is empty |
| A6 | **The measured outcome** | treatment `verified_task_closures ≥ 1` and `verified_effect_changes ≥ 1`; if the model never chooses to pay, that is a **negative result to report**, not something to tune mid-gate |
| A7 | Loop and answerhood reported | `by_speaker` reuse for barris with numbers + intervals; `answerhood` for the pair; `indistinguishable` stays labelled as such; no claim smaller than the recorded noise floor |
| A8 | No repair-class regression | `schema_repairs` ≤ base, `truncated` ≤ base, transport reported separately; the ±1-turn band is the floor |
| A9 | Prompt scope | exactly one clause of `SYSTEM_PROMPT` changed (`git diff` shows it); `_structured_hint`, its trigger and `context_builder.py` byte-identical |
| A10 | Fresh, attributable arms | both 80/80, `dirty=false`, same resolved model, commands recorded, traces replay-verify |
| A11 | Blind review | sheet emitted for the pair; rated, or recorded as a gap |
| A12 | Mechanical gate | `make audit` 0 fail, ruff check+format, mypy strict, unit/contract/e2e + integration + concurrency green |
| A13 | Honest reporting | the outcome is stated with its direction; a settlement that needs many ticks, or that never happens, is reported as such; **no quality claim about prose** |
| A14 | Handle-normalisation parity | tests: `i:i_mieszec` and `t:t_seed_debt` are accepted by the same `strip_handle` path as `a:kael`; an unknown key stays `E_REF_UNKNOWN_NODE` **after** normalisation; an unprefixed key is still accepted; the decision contract (`AgentDecision`, `domain/actions.py`) is byte-identical to `main` |
| A15 | The amendment's void condition | fresh treatment arm clears A6 (`verified_task_closures ≥ 1`, `verified_effect_changes ≥ 1`) **and** A8 (`schema_repairs ≤ base`, `truncated ≤ base`). If either fails: revert the normalisation, record D23 as a negative result with the `09d995b` numbers, merge nothing |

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

## Decisions on the implementer's open questions (D23-R4 §9)

1. **Engine settlement and the FSM — accepted as implemented.** The engine may close a *debt* task from
   `open`/`blocked`/`in_progress` inside the settlement transaction, because the closure is a fact about
   the world, not a proposal; the `UPDATES` event recording the **actual** previous status is the
   audit trail, and T12 keeps model-driven `COMPLETE_TASK` on `ALLOWED_TRANSITIONS`. No two-event step:
   it would add a state nobody reads. A test must pin the recorded previous status.
2. **Denominators — accepted.** Every effect table states `verified_effect_changes_n` (base 4,
   treatment 5) next to the counts. Never compare 0/4 with 0/5 as if they were the same denominator.
3. **`DEPENDS_ON` visibility — deferred, not added.** Widening the ego hop map is a context change with
   its own cost; the model already infers the fact→task link. If the amended arm still fails to settle,
   salience of the purse/link is the *next* hypothesis, not something to bolt on inside D23.
4. **A11 (blind review) — open for the architect and the human owner.** The sheet and key exist
   (`benchmarks/results/external/review-d23-sheet.md`). It is rated jointly; unrated is a recorded gap,
   exactly as in D25.
5. **One sample — acknowledged.** The pair is not a distribution; `six_gram_reuse` is not a quality
   measure (D25-A13). The sampling axis stays queued as D26.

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

## D23 acceptance record (architect, Round 51 — negative result, not merged)

**Auditor verdict.** `AUDIT_REPORT.md` Round 51, `Commit: 3ca01b5ea562bd24e0906787b6d8f500ca90a004`,
`Verdict: PASS`, `Ready for merge: no` (deliberate), `Waiver: none`. A1–A13 verified and A15 applied.

**Outcome.** D23 is accepted as an honestly reported negative result. T1/T2/T3 work and are tested, but
the fresh amended treatment arm (`B_d23` at `6a0c2ae`, 80/80, `dirty=false`, resolved model
`deepseek-flash`) recorded `verified_task_closures 0/3`, `verified_effect_changes 0/5`,
`claims_completed_tasks 0`, and regressed the repair classes (`schema_repairs` 3 vs base 1,
`truncated` 2 vs base 1, transport 0 both). That fails A6 and A8, so the binding A15 void condition
applied: the `i:`/`t:` handle normalisation is reverted in `b74e063`, D23 is recorded as a negative
result with the `09d995b` known numbers, and **nothing is merged**.

**Pair (tracked on the branch).** `B_d23_base` at `1264bdd` (source/world identical to gate commit
`af0eec8`; the `af0eec8` rerun cannot complete because pre-D23 non-`TAKE` `INTERACT_WITH` raises
`NotImplementedError`) and `B_d23` at `6a0c2ae`: both 80/80, `dirty=false`, same resolved model
(`deepseek-flash`), traces replay-verified. Derived table: `benchmarks/results/measurement-v2.json`.
The A11 blind-review sheet is emitted but unrated — recorded gap, as in D25.

**Disposition.** Branch tip `3ca01b5` (evidence commits `6af7121`, `e78886e`, `f7b2a19`) remains
**unmerged** on `feature/d23-settleable-debt`; the worktree `.worktrees/d23-settleable-debt` is
retained for provenance. No cleanup gate follows (nothing was merged). The gate text and this record
move to `archive/TASKS-HISTORY.md` when the next gate opens.

---

# D27 (active) — runtime: drive the benchmark and test harnesses without the Neo4j notification flood

The benchmark re-stamp and integration harness are slow in the sandboxed role environment for a
tooling reason, not because of the simulation or the model. With the mock `ScriptedInference`,
`graphrag seed=1 horizons=50` took **49.6 s**; with the notification flood suppressed the identical
command took **6.0 s**, and the full 30-row matrix + 40-row ablations re-stamp (sum `wall_s` 184.6 s +
352.5 s) completed in ~10 min instead of the projected ~1.8 h. This gate fixes that in the repo and
proves no measured number changed.

## Where this gate starts (measured during D23)

- `src/socius_engine/graph/connection.py:18` already creates its driver with
  `notifications_min_severity="OFF"`, but the benchmark/test paths build raw drivers without it:
  `src/socius_engine/cli/commands/bench.py:152`,
  `benchmarks/harness/scale.py:157`, `benchmarks/harness/ab_external.py:206`,
  `benchmarks/harness/evidence.py:140`, `benchmarks/harness/external_pilot.py:87`,
  `tests/conftest.py:39`, `tests/integration/test_d25_prompt_capture.py:127`.
- Every Neo4j statement produces a server notification that the driver serializes and logs via the
  `neo4j.notifications` logger (`neo4j/_async/work/result.py`); the D23 role environment printed
  ~16 000 lines / ~38 MB for 13 runs. The temporary D23 workaround
  (`/tmp/d23_fast_support/sitecustomize.py`, `notifications_min_severity="OFF"` + WARNING logging
  disabled) is not committed and must not be depended on.
- The earlier stamp on `main` (`920a48a`) was produced on a different environment; the comparison
  target is the deterministic column values of the tracked rows, not a single absolute timing.

## D27-T1. One shared async driver factory

Add one shared factory in `src/socius_engine/graph/connection.py` (exported via
`socius_engine.graph`) that opens the async Neo4j driver with `notifications_min_severity="OFF"`
(matching `Neo4jConnection`) and accepts the usual `auth`/config kwargs. Replace every raw
`AsyncGraphDatabase.driver(...)` call in the repo with the factory:

- `src/socius_engine/cli/commands/bench.py:152`
- `benchmarks/harness/scale.py:157`
- `benchmarks/harness/ab_external.py:206`
- `benchmarks/harness/evidence.py:140`
- `benchmarks/harness/external_pilot.py:87`
- `tests/conftest.py:39`
- `tests/integration/test_d25_prompt_capture.py:127`

After the change, `AsyncGraphDatabase.driver(` appears only inside the factory module (the
`Neo4jConnection` may delegate to it). Do not change any call's connection URL, auth or database
behaviour.

## D27-T2. Silence only the notification logger

Make the shared boundary keep `neo4j.notifications` at ERROR/off (for example via a small helper
called by the factory or module setup) without a global `logging.disable(...)` that hides unrelated
warnings/errors. Other loggers keep their normal levels.

## D27-T3. Re-stamp and prove the numbers are identical

Run the two benchmark commands at the final clean gate commit (record the exact commands):

```text
uv run --no-sync socius bench --scenarios demo --configs graphrag,vector,full \
    --seeds 1,2,3,4,5 --horizons 50,200 --out benchmarks/results
uv run --no-sync socius bench --scenarios demo --configs graphrag \
    --seeds 1,2,3,4,5 --horizons 50,200 \
    --ablations activation,batching,grammar --out benchmarks/results/ablations
```

Commit the regenerated `benchmarks/results/summary.{csv,json}` and
`benchmarks/results/ablations/summary.{csv,json}` (all rows same commit, `dirty=false`; gitignored
traces under `benchmarks/results/traces/**` are not committed). In the sandboxed role environment the
existing env-only connectivity shim for Neo4j is permitted, but it must not patch the driver or
logging (connectivity only).

Diff the deterministic columns against the pre-D27 tracked rows for the same config/seed/horizon:
`config`, `ablation`, `scenario`, `seed`, `ticks`, `active_turns`, `agent_ticks`, `activation_ratio`,
`calls_per_tick`, `context_tokens_mean`, `context_tokens_max`, `degraded`, `batched`,
`activation_selective`, `structured_mode`, `notes`, `consistency_ok`, `provider`, `model` must be
identical. Only `commit`, `wall_s` and `hardware` may differ. Record the diff evidence in
`AUDIT_ANSWERS.md`.

## D27-T4 (conditional only). Per-tick Neo4j session/query reduction

**Only if A4 or A5 fails with T1+T2 alone.** Then, and only then, reduce the per-tick round trips
(example: collapse the N+1 `activation_signals` reads into one query, or reuse a session for
retrieval/commit instead of session-per-query), with proof that behaviour is byte-identical
(deterministic trace digests/replay and deterministic benchmark columns unchanged). If T1+T2 meet A4
and A5, T4 is **not implemented** and is recorded as not needed.

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | Shared factory sets `notifications_min_severity="OFF"` | unit test with monkeypatched `AsyncGraphDatabase.driver` that fails if the flag is removed |
| A2 | Every driver site uses the factory | repo-shape test that fails if any raw `AsyncGraphDatabase.driver(` exists outside the factory module (`bench.py`, harnesses, `tests/conftest.py`, ...) |
| A3 | Notification logger silenced safely | unit test: `neo4j.notifications` is at ERROR/off; an unrelated logger at WARNING is unaffected (no global disable) |
| A4 | One-row speed measured | timed `socius bench --scenarios demo --configs graphrag --seeds 1 --horizons 50 --out <fresh dir>` in the gate role environment: ≤ 10 s, command + output recorded (pre-fix baseline 49.6 s; workaround 6.0 s) |
| A5 | Full re-stamp is fast **and** the numbers are unchanged | 30-row matrix + 40-row ablations complete in ≤ 15 min total; all rows same commit, `dirty=false`; deterministic columns identical per T3 with diff evidence; `summary.{csv,json}` and `ablations/summary.{csv,json}` committed |
| A6 | Integration suite green | integration tests pass (env-only connectivity shim allowed); wall time recorded, not thresholded |
| A7 | Mechanical gate | `make audit` 0 fail, ruff check+format, mypy strict, unit/contract/e2e + integration + concurrency green |
| A8 | Honest scope | no metric/definition/world/prompt/inference change; improvement is described as wall-time tooling only, with no behaviour or quality claim |

**BLOCKED, not FAIL, when:** the environment has no Docker/Neo4j and no env-only connectivity path
can be established to run the re-stamp or integration suite.

## Gate-scoped write allowance (binding)

The implementer may write only these generated paths in addition to normal `src/**`, `tests/**`,
`benchmarks/harness/**` work: `benchmarks/results/summary.csv`,
`benchmarks/results/summary.json`, `benchmarks/results/ablations/summary.csv`,
`benchmarks/results/ablations/summary.json`, and gitignored outputs under
`benchmarks/results/traces/**` (for the re-stamp). Nothing else under `benchmarks/results/**`,
`benchmarks/evidence/**` or `world/**`; no `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`,
`TECH_DEBT.md`, README status row or DOCX edits.

## Evidence format (binding for D27)

```text
claim
file:line
test name
command + output
```

Plus the exact timed commands with their environment, the before/after deterministic-column diff, and
the re-stamped benchmark files.

## Out of scope (explicit)

- No change to metrics, metric definitions, seeds, horizons, config definitions, world fixtures,
  prompts, inference/model/provider, or any gate verdict. No new provider calls or network.
- No parallelisation of benchmark runs, no testcontainers/container-lifecycle redesign, no change to
  `make audit`, CI workflows or `tools/**`.
- No per-tick session/query redesign unless the T4 condition above triggers.
- No change to D23's retained branch/evidence or to the queued D28 scope.
- No thesis/DOCX change.

## Definition of done

A1–A8 hold; the deterministic benchmark columns are unchanged; the matrix and ablations are re-stamped
at the gate commit; `make audit` 0 fail; the auditor's PASS is the only thing that closes D27.

## D27 acceptance and merge record (architect, Round 52)

**Auditor verdict.** `AUDIT_REPORT.md` Round 52, audited commit
`bfa48f82424f2197570c5e441f2278420cb2ed77`, `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`.
Branch tip at audit: `394c82f1386c72c290a2c6c268e4e626827bd8a0` (adds only `AUDIT_REPORT.md`).
All acceptance items A1–A8 verified independently; no remediation required.

**Human approval.** `approvals.mjs merge-approve` record `M-mxu9y1xb-e19a`, approved by **human**,
bound to `feature/d27-bench-runtime@394c82f1386c72c290a2c6c268e4e626827bd8a0`
("explicit human approval in chat"); `merge-gate.sh --require-human-approval` → `OK`.

**Merge record (no post-merge audit).** Merge commit `8610093` (`--no-ff` of
`feature/d27-bench-runtime` into `main`), pushed (`origin/main` `d1de5d3..8610093`).

```text
$ git rev-parse 8610093^{tree} 394c82f^{tree}
e7f21de6a1fe3a20ab688647d096f055b8ee7309  (merge tree == audited branch tree)
e7f21de6a1fe3a20ab688647d096f055b8ee7309
$ git diff --name-only bfa48f8..8610093
docs/engineering/AUDIT_REPORT.md        (audit artefacts only)
$ git ls-files benchmarks/results/external benchmarks/evidence   # tracked inventory, unchanged
(8 external arm summaries + ab-summary.json + pilot/aborted/pipeline JSON; 4 evidence files)
$ python3 tools/audit_repo.py
audit: 0 fail, 1 warn (DOCX mtime), 8 info
  bench summary.csv / ablations/summary.csv: stamped b15a2d4; only docs/artefacts changed since
```

**What shipped.** One shared async driver factory (`graph/connection.py`, exported via `graph`)
forcing `notifications_min_severity="OFF"`; all seven driver sites migrated (bench, 4 harnesses,
2 test fixtures); only the `neo4j.notifications` logger kept at ERROR; four pre-existing global
`logging.disable(WARNING)` lines removed; new `tests/unit/test_d27_driver_factory.py`. Independent
auditor timing: one-row bench **5.20 s** (vs 49.6 s baseline), matrix 199.7 s + ablations 328.1 s
= **8.80 min**, **0 deterministic-column diffs** across all 70 rows. T4 (session/query redesign)
was correctly not implemented. D23's branch `feature/d23-settleable-debt` (negative result, not
merged) is untouched; D28 is queued in `BACKLOG.md`.

## cleanup-D27 acceptance and merge record (architect, cleanup Round 53)

**Auditor verdict.** `AUDIT_REPORT.md` Round 53 (`Gate: cleanup-D27`), audited commit
`3fd5c13e283e83c740be8441d4d043543d8b5a67`, branch tip
`8d2208b20272f569ff136ef3ad5b22eec0ded2b7` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Benchmark: neutral — no re-stamp`, `Waiver: none`. No remediation required.

**Cleanup scope.** Documentation-only: `docs/engineering/TECH_DEBT.md` (recorded review decisions;
new **TD-017** as a `candidate` — pre-existing `simulation/scripted.py:121` event-tick unpack defect
and strict-mypy failure, not fixed in cleanup) and `docs/engineering/CLEANUP_ANSWERS.md` (`READY`).
No `src/`, `tests/`, `benchmarks/`, `world/`, thesis/DOCX or contract edits. Auditor checks: ruff
check+format clean; unit/contract/e2e 350 passed + 1 skipped; integration 46 passed; concurrency 6
passed; `audit_repo.py` 0 fail, 1 DOCX-mtime warn, 8 info; bench rows remain valid (stamped
`b15a2d4`, only docs/artefacts since).

**Human approval.** `approvals.mjs merge-approve` record `M-mxuajj6j-4df9`, approved by **human**,
bound to `cleanup-D27` / `chore/d27@8d2208b20272f569ff136ef3ad5b22eec0ded2b7`; `merge-gate.sh
--require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `ce06d95` (`--no-ff` of `chore/d27` into
`main`), pushed (`origin/main` `d6ea200..ce06d95`). NOTE: the branch did not contain the two
main-side housekeeping doc commits made after its last merge (`195019d`, `d6ea200`: TASKS/BACKLOG
only), so the merge tree differs from the branch tree by those docs; the merge-gate workflow delta
check accepted them as allowed workflow/doc tooling. Integrity checks:

```text
$ git diff --name-only 3fd5c13..ce06d95
docs/engineering/AUDIT_REPORT.md   (audit artefact)
docs/engineering/BACKLOG.md        (main-side housekeeping: TD-018/TD-019 renumber)
docs/engineering/TASKS.md          (main-side: cleanup gate naming + cleanup-audit lifecycle)
$ python3 tools/audit_repo.py
audit: 0 fail, 1 warn (DOCX mtime), 8 info
  bench summary.csv / ablations/summary.csv: stamped b15a2d4; only docs/artefacts changed since
```

**Post-merge cleanup.** `.worktrees/chore-d27` removed; branch `chore/d27` merged. D23's unmerged
branch/worktree (`feature/d23-settleable-debt`, `f7b2a19`) retained. D27 and cleanup-D27 are closed;
no active gate. **D28** (ship the D23 agency capability + handle parity) is queued in `BACKLOG.md`;
**TD-017** (pre-existing `ScriptedAdapter` event-tick unpack bug) needs an owning feature gate;
**TD-018**/**TD-019** (worktree `.venv` provisioning, `check-role-scope` false positive) are queued
tooling follow-ups.

---

# D28 (active) — CI green and notification hygiene

Two small pre-D29 fixes requested by the human owner: every push to `main` currently fails 6 of the 10
CI jobs and emails failure notices, and the role/gate notifications duplicate after a role finishes.

## Where this gate starts (measured on `main` at `3e1eef5`, GitHub Actions run `50477901475`)

| CI job | Result | Cause (from the run logs) |
|---|---|---|
| `unit`, `integration`, `concurrency` | fail (8–11 s) | GitHub runner selects **Python 3.14** for `uv sync --frozen` (`requires-python >=3.11`), and importing `neo4j` under 3.14 raises `DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated` inside `tests/conftest.py:23 -> graph/connection.py:12 -> neo4j`; `pyproject.toml` sets `filterwarnings = ["error"]`, so pytest aborts at conftest import |
| `workflow-scripts` (ubuntu, macos) | fail (6–14 s) | `automation/tests/test-workflow.sh:293`: direct execution of `automation/workflow/run-role.sh` → `Permission denied`; the file has git mode **100644** (committed from Windows), so Linux/macOS checkouts lack `+x` |
| `workflow-scripts` (windows) | fail (~1 m) | `npx --yes tsx automation/tests/test-sandbox.ts` → `Cannot find module 'typebox'` from `.pi/extensions/gate-watch.ts`; `typebox` is only installed later in the strict-TypeScript step |
| `lint`, `typecheck`, `shellcheck`, `audit` | pass | — |

Duplicate-notification findings (read from the tree, reproduces in the D23/D27 sessions):

1. `.pi/extensions/role-notify.ts` fires on `agent_settled` for the interactive `PI_ROLE=architect`
   session on **every** architect response, with the hardcoded text `architect: gate ready for review`
   (it means "architect turn finished", not gate status), and fires again after each gate-watch
   injection.
2. Conductor-spawned roles notify twice for the same finish: `role-notify.ts` sends
   `implementer/auditor/cleaner` ("implementation pass finished" / "audit verdict written" / "cleanup
   pass finished") and `gate-loop.sh` separately sends its own `notify` for the audit verdict / cleanup
   ready / merge ready / blocked state.
3. `gate-loop.sh` sends two notifications for one auditor PASS: `notify "socius-engine: audit PASS"`
   (`gate-loop.sh:474`) and then, on the next iteration, `notify "socius-engine: merge ready"`
   (`gate-loop.sh:370`); a PASS with `ready=no` sends `audit PASS` then `gate blocked`.
4. `.pi/extensions/gate-watch.ts` resets `lastEventCount = 0` whenever the `Gate:` string in `TASKS.md`
   changes (`if (gate !== previousGate) lastEventCount = 0`). A gate rename/re-read (e.g.
   `D27` → `cleanup-D27`, or a transient header text) replays the whole `events.jsonl` attention history
   and re-injects old `scope_violation` / `audit_verdict` / `merge_ready` messages.

## D28-T1. Pin CI Python to 3.11

Add a repository `.python-version` with `3.11` so `uv` selects the interpreter this project is tested on
(3.11.x; mypy already targets 3.11). In `.github/workflows/ci.yml`, make every Python job (`lint`,
`typecheck`, `unit`, `integration`, `concurrency`) run `uv sync --frozen`/`uv run` under Python 3.11
(e.g. `astral-sh/setup-uv` with `python-version: "3.11"` and/or `UV_PYTHON: "3.11"`). Do **not** relax
`filterwarnings` or drop tests to hide 3.14 behaviour; the supported interpreter is 3.11.

## D28-T2. Executable git modes for automation shell scripts

Fix the git index mode so scripts invoked directly are executable on Linux/macOS checkouts:
`git update-index --chmod=+x automation/workflow/run-role.sh` and make all
`automation/workflow/*.sh`, `automation/runtime/*.sh`, `automation/tests/*.sh` consistent (`100755`).
`test-workflow.sh:293` must be able to execute `run-role.sh` directly. Script contents change only if
needed for the tests; the mode fix is the requirement.

## D28-T3. Install extension test dependencies before the sandbox/extension tests

In `.github/workflows/ci.yml` `workflow-scripts`, ensure `typebox` (and the other npm deps used by the
typecheck step: `typescript@7.1.2`, `@types/node@26.6.12`, `typebox@1.3.27`) is installed **before**
`npx --yes tsx automation/tests/test-sandbox.ts` (and before the `esbuild`/`tsc` steps), without adding a
tracked `package-lock.json` or leaving `node_modules` tracked. Keep the existing test steps; do not
delete or skip them. If a root `package.json` is the cleanest way to make local `make test-sandbox` and
CI agree, it is allowed (add `private: true` and pin the dev deps), but `node_modules/` stays ignored.

## D28-T4. One notification per event; no replay; no architect self-notify

1. `role-notify.ts`: never notify for the `architect` role (remove/repair the misleading
   `gate ready for review` architect entry); keep real notifications for standalone
   `implementer`/`auditor`/`cleaner` sessions.
2. Single source under the conductor: when `gate-loop.sh` launches `run-role.sh`, mark the child session
   (e.g. export `PI_CONDUCTOR=1` on that invocation) and have `role-notify.ts` suppress its
   OS/UI notification when `PI_CONDUCTOR=1`; conductor-driven notifications stay in `gate-loop.sh` /
   `gate-watch.ts`, so one transition produces one notification. Standalone role sessions still notify.
3. `gate-loop.sh`: at most one notification per transition. A PASS that becomes `merge-ready` must
   notify once (not `audit PASS` + `merge ready`); a PASS with `ready=no` that becomes `blocked` must
   notify once; FAIL/PARTIAL remediation still notifies once; `cleanup READY` still notifies once.
   Events emitted (`audit_verdict`, `merge_ready`, `blocked`, ...) must remain unchanged.
4. `gate-watch.ts`: never replay historical attention events when the `Gate:` string changes/renames or
   when the events file target changes; baseline `lastEventCount` to the current file length on target
   change (and on session_start, as today), reset only when the file is truncated. Genuinely new
   attention events are still injected once; ordinary events stay silent; non-architect roles do not
   watch.

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | CI Python pinned to 3.11 | `.python-version` contains `3.11`; `.github/workflows/ci.yml` Python jobs use 3.11; `pyproject.toml` `filterwarnings` unchanged; local `tests/unit`, `tests/integration` (env-only tunnel allowed), `tests/concurrency` pass under Python 3.11 with commands + outputs recorded |
| A2 | Executable script modes | `git ls-files -s automation/workflow/*.sh automation/runtime/*.sh automation/tests/*.sh` shows `100755` for every shell script invoked directly (at minimum `run-role.sh`); `bash automation/tests/test-workflow.sh` passes including the `line 293` direct-execution case |
| A3 | workflow-scripts dependency order | `.github/workflows/ci.yml` installs `typebox` (and `typescript`/`@types/node`) before `test-sandbox.ts`; `node automation/tests/test-prompt-consistency.mjs`, `bash automation/tests/test-workflow.sh` and extension typecheck pass locally; the exact commands are recorded (if the local sandbox cannot fetch npm packages, record what was verified and mark the registry-dependent step for the CI run) |
| A4 | Notification regressions covered by tests | automated tests prove: architect role produces no notification; `PI_CONDUCTOR=1` suppresses role-notify while a standalone role still notifies; gate-loop sends one notification per transition (PASS→merge-ready, PASS→blocked, FAIL, cleanup READY); gate-watch does not replay attention events after a gate rename/target change and still injects a new attention event once. Tests live in `.pi`/`automation` test suites and fail if the fixes are removed |
| A5 | Mechanical gate | `ruff check .` + `ruff format --check .`, `mypy --strict` on the CI typecheck paths, `pytest tests/unit tests/contract tests/e2e`, `pytest tests/integration`, `pytest tests/concurrency` (Python 3.11), `shellcheck -S error automation/workflow/*.sh automation/runtime/*.sh automation/tests/*.sh`, `npx tsc -p automation/tests/tsconfig.types.json` (with deps installed), `python3 tools/audit_repo.py` 0 fail |
| A6 | Scope | only `.github/workflows/ci.yml`, `.python-version`, `automation/**` scripts/tests, `.pi/extensions/role-notify.ts`, `.pi/extensions/gate-watch.ts`, plus `Makefile`/`docs/engineering/WORKFLOW.md` if required; **no** `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `docs/thesis/**`, DOCX or contract edits; benchmark stamps remain valid without a re-stamp |
| A7 | Honest scope | changes are CI/notification tooling only; no product/behaviour/measurement claim; no test step, check or warning filter weakened; no CI job removed |
| A8 | Post-merge CI verification | after the merge push, all 10 jobs on `main` (including `workflow-scripts` on ubuntu/macos/windows and the three Python test jobs) conclude success; the architect records the run id/URL in the merge record (if any job is red, treat it as remediation, not a pass) |

**BLOCKED, not FAIL, when:** the implementer environment cannot reach the npm registry to install the
extension-test packages; record the exact missing step and continue with every static/local check.

## Evidence format (binding for D28)

```text
claim
file:line
test name
command + output
```

Plus the CI job failure excerpts that motivated T1–T3 and the notification reproduction notes for T4.

## Out of scope (explicit)

- D23/D29 agency work, the retained `feature/d23-settleable-debt` branch, **TD-017** (`scripted.py:121`
  pre-existing unpack/mypy defect), **TD-018** (worktree `.venv` provisioning / per-platform uv cache),
  **TD-019** (`check-role-scope` false positive), D26 sampling probe.
- No changes to workflow semantics beyond notification dedupe/replay/pinning the interpreter/modes/deps;
  no weakening of `make audit`, shellcheck, ruff, mypy, pytest warnings, or CI checks.
- No branch-protection changes; no force-push; no post-merge audit.

## Definition of done

A1–A8 hold; CI on `main` is fully green after the merge push; the notification fixes are covered by
tests that fail when removed; `make audit` 0 fail; the auditor's PASS is the only thing that closes D28.

## D28 acceptance and merge record (architect, Round 54)

**Auditor verdict.** `AUDIT_REPORT.md` Round 54, audited commit
`3cb27fd86575c05692d86345ab0add93c6228c81`, branch tip
`603e0cb83a7cf5c3caf1c41a2c60d84d3a06de09` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`. A1–A7 verified; A8 is the post-merge CI check.

**Human approval.** `approvals.mjs merge-approve` record `M-mxubji4z-aeeb`, approved by **human**,
bound to `feature/d28-ci-notify@603e0cb83a7cf5c3caf1c41a2c60d84d3a06de09` ("explicit human approval
in chat (Do it)"); `merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `96f0d29` (`--no-ff` of
`feature/d28-ci-notify` into `main`), pushed (`origin/main` `595ec66..96f0d29`).

```text
$ git rev-parse 96f0d29^{tree} 603e0cb^{tree}
0e569d4532912aadd5e63962688e2d3db301ba97  (merge tree == audited branch tree)
0e569d4532912aadd5e63962688e2d3db301ba97
$ git diff --name-only 3cb27fd..96f0d29
docs/engineering/AUDIT_REPORT.md        (audit artefacts only)
$ python3 tools/audit_repo.py
audit: 0 fail, 1 warn (DOCX mtime), 8 info
```

**What shipped.** `.python-version` = 3.11 + `ci.yml` `UV_PYTHON`/setup-uv Python 3.11 on all
Python jobs; all 12 automation shell scripts mode `100755`; `workflow-scripts` installs
`typescript@7.1.2 @types/node@26.6.12 typebox@1.3.27` before `test-sandbox.ts`/`esbuild`/`tsc`;
`role-notify.ts` suppresses architect + `PI_CONDUCTOR=1`; `gate-loop.sh` one notification per
transition (single `PI_CONDUCTOR=1` source); `gate-watch.ts` baselines on target/file change (no
gate-rename replay); regression tests added in `test-sandbox.ts` and `test-workflow.sh`.

**A8 post-merge CI check (honest status: NOT YET CLEAN).** GitHub Actions run `50480439778` on
`96f0d297`: **9/10 jobs success** (`unit`, `integration`, `concurrency`, `lint`, `typecheck`,
`shellcheck`, `audit`, `workflow-scripts` ubuntu + macos all green); `workflow-scripts
(windows-latest)` fails at `automation/tests/test-sandbox.ts:176` — `expand("sub/file", "/tmp/base")`
returns `D:\tmp\base\sub\file` while the test expects `join("/tmp/base", ...)` = `\tmp\base\sub\file`.
That Windows path assertion is pre-existing and was previously hidden because the job failed earlier
on the missing `typebox`. Per A8 this is **remediation, not a pass**: D29 fixes the Windows test/path
semantics and verifies all 10 jobs green before the agency gate; D28's other fixes remain shippable.

**Known residual (notification UX, queued for D29):** `gate-watch.ts` still queues a follow-up
(`pi.sendMessage` while busy) for each attention event, so events already handled by the architect via
`gate_control status/resume` can still arrive after the turn (approval_needed + merge_ready burst).
D28 fixed historical replay on gate rename and OS-notification duplicates; D29 adds seen-marking on
`gate_control` calls + busy-time coalescing.

**Post-merge cleanup.** `feature/d28-ci-notify` worktree removed; cleanup worktree `chore-d28` created
for the docs/dead-code pass. D23's unmerged branch/worktree retained.

## cleanup-D28 acceptance and merge record (architect, cleanup Round 55)

**Auditor verdict.** `AUDIT_REPORT.md` Round 55 (`Gate: cleanup-D28`), audited commit
`9dcbe3c3f232ef6ae66a1ff8a5185b4f5be796dc`, branch tip
`28ca1838825883efd38d9f54e4a04571f56e956c` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Benchmark: neutral — no re-stamp`, `Waiver: none`. No remediation required.

**Cleanup scope.** Documentation-only: `docs/engineering/TECH_DEBT.md` (review decisions; new
**TD-020** busy-time gate-watch follow-up and **TD-021** Windows `test-sandbox.ts:176` path
assertion, both `candidate`, queued as D29) and `docs/engineering/CLEANUP_ANSWERS.md` (`READY`,
`Main merge: befa731`, `contains main=yes`). No `src/`, `tests/`, `benchmarks/`, `world/`,
thesis/DOCX, contract or CI edit. Auditor checks: `audit_repo.py` 0 fail / 1 DOCX-mtime warn /
8 info; ruff check+format, mypy strict (47 files), unit/contract/e2e 350 passed + 1 skipped,
integration 46 passed, concurrency 6 passed, workflow-script 23 cases, sandbox 19 tests, `tsc` OK,
`bash -n` OK, all 12 automation scripts `100755`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxucbl0m-84ff`, approved by **human**,
bound to `cleanup-D28` / `chore/d28@28ca1838825883efd38d9f54e4a04571f56e956c`; `merge-gate.sh
--require-human-approval` -> `OK`. (As the auditor noted, the open gate was renamed
`Gate: cleanup-D28` in `900a05d` before `merge-gate`; same convention as cleanup-D27.)

**Merge record (no post-merge audit).** Merge commit `753f61a` (`--no-ff` of `chore/d28` into
`main`), pushed (`origin/main` `900a05d..753f61a`; first push attempt timed out on the host network,
retry succeeded).

```text
$ git diff --name-only 9dcbe3c..753f61a
docs/engineering/AUDIT_REPORT.md   (audit artefact)
docs/engineering/TASKS.md          (main-side 900a05d: cleanup gate naming; tolerated workflow delta)
$ python3 tools/audit_repo.py
audit: 0 fail, 1 warn (DOCX mtime), 8 info
$ git worktree list  # chore-d28 removed after merge; main = 753f61a; d23 retained
```

**CI note.** The cleanup merge is docs-only; the Windows `workflow-scripts` job is still expected red
until D29 lands the `test-sandbox.ts:176` fix (D28 A8 outstanding). D29 also covers TD-020
(gate-watch busy-time seen-marking/coalescing).

**Post-merge.** `.worktrees/chore-d28` removed; branch `chore/d28` merged. D28 + cleanup-D28 closed;
no active gate at this record; D29 (next) and D30 (D23 agency) queued in `BACKLOG.md` (D29 opened
immediately after this record).


# D29 (active) — CI Windows green + gate-watch delivery hardening

Two follow-ups discovered during D28: one remaining red CI job on `main`, and the residual
“duplicate-feel” gate-watch injection the human owner pointed out (D28 fixed historical replay on
gate rename and OS-notification duplicates, not busy-time follow-up delivery).

## Where this gate starts (measured at D28 merge `96f0d29`, run `50480439778`)

1. **Windows `workflow-scripts` is red.** 9 of 10 jobs pass (`unit`, `integration`, `concurrency`,
   `lint`, `typecheck`, `shellcheck`, `audit`, `workflow-scripts` ubuntu + macos). The Windows job now
   reaches `npx --yes tsx automation/tests/test-sandbox.ts` (it previously died earlier on the missing
   `typebox`) and fails at `automation/tests/test-sandbox.ts:176`:

   ```text
   assert.equal(expand("sub/file", "/tmp/base"), join("/tmp/base", "sub/file"));
   actual:   'D:\\tmp\\base\\sub\\file'
   expected: '\\tmp\\base\\sub\\file'
   ```

   `expand()` (`expandPosixOnWindows` applies to `p` but not a POSIX-flavoured `cwd`; then
   `resolvePath(cwd, p)`) resolves relative to the current drive, while the test used POSIX `join` on
   Windows. The assertion is pre-existing; it is now reachable. Fix the test and/or the `expand()`
   semantics to match the documented rules in `.pi/extensions/local-sandbox/lib/policy.ts`
   (POSIX-flavoured config paths map onto native Windows paths; relative paths resolve from `cwd`),
   and cover both win32 and posix expectations in `test-sandbox.ts`.

2. **Gate-watch still delivers already-handled events after the turn (TD-020).**
   `gate-watch.ts` sends a follow-up (or `triggerTurn` message) for every attention event fresh in the
   event file. When the architect handles a burst through `gate_control status/resume` (observed in
   D28: `audit_verdict` at 11:06:46, `approval_needed` at 11:06:47, answered; `merge_ready` at
   11:06:57 after the architect resumed the loop), the queued messages still arrive after the turn —
   looking like duplicates/replays of a state already reported. D28's target-change baseline fixed
   historical replay on gate rename only.

## D29-T1. Make the Windows workflow-scripts job green

Fix the Windows path semantics/assertion above so `automation/tests/test-sandbox.ts` passes on
ubuntu-latest, macos-latest and windows-latest. Prefer fixing the test to exercise the documented
platform-neutral policy behaviour (and add a Windows-specific case for `expand("/tmp/...")`-style
mapping), or fix `expand()` to map a POSIX-flavoured `cwd` consistently with `policy.ts`'s comment if
the implementer judges that the right product semantics — state the choice in `AUDIT_ANSWERS.md`.
Do not skip the test or weaken the job. Keep all existing steps in `.github/workflows/ci.yml`.

## D29-T2. Gate-watch delivery hardening: seen-marking and busy-time coalescing

In `.pi/extensions/gate-watch.ts`:

1. **Seen-marking on `gate_control` tool execution.** Whenever the `gate_control` tool runs (any
   action: `status`, `events`, `start`, `resume`, `pause`, `stop` — especially `status`/`resume`),
   mark the current events file length as seen and clear any buffered/pending attention events, so an
   event the architect has already observed or acted on through the tool is never injected later as a
   queued follow-up.
2. **Coalesce/buffer while busy.** While the architect session is busy, buffer fresh attention events
   instead of queueing one `pi.sendMessage` per poll; flush **at most one combined** injection when the
   session becomes idle, dropping anything covered by the seen marker. Keep the existing
   target-change baseline (no historical replay on gate rename/file change; reset only on truncation),
   ordinary events silent, and non-architect roles not watching.
3. The `gate_loop` events and `gate_control` tool behaviour stay unchanged.

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | Windows path test fixed; cross-platform suite green | `automation/tests/test-sandbox.ts` updated (including a win32/posix-appropriate assertion for `expand`/POSIX mapping); local `test-sandbox.ts` passes (using the cached `tsx` at `~/.npm/_npx/.../node_modules/tsx/dist/cli.mjs` if the registry is unreachable — record the exact command); no test skipped and no CI step removed |
| A2 | Seen-marking on `gate_control` | test in `test-sandbox.ts`: an attention event appears while the session is busy, the architect handles it via `gate_control(status)`/`resume` during the turn, then when idle **no** follow-up message is injected for that event; a genuinely new event arriving after that is still injected once |
| A3 | Busy-time coalescing | test: two attention events arriving while busy produce at most **one** combined injected message when idle (not one per event); ordinary events still stay silent; gate-rename/file-change baseline still prevents replay; truncation still resets |
| A4 | Existing notification tests preserved | all D28 tests remain green (role-notify architect/conductor suppression, gate-loop one-notify-per-transition, gate-watch baseline/new-event/truncation); `bash automation/tests/test-workflow.sh` all cases pass |
| A5 | Mechanical gate | `node automation/tests/test-prompt-consistency.mjs`, `bash automation/tests/test-workflow.sh`, `test-sandbox.ts`, `tsc -p automation/tests/tsconfig.types.json` (with pinned deps), `bash -n` on automation scripts, ruff check+format, mypy strict on the CI paths, pytest unit/contract/e2e + integration + concurrency under Python 3.11, `python3 tools/audit_repo.py` 0 fail |
| A6 | Scope | only `.pi/extensions/gate-watch.ts`, `.pi/extensions/local-sandbox/lib/policy.ts` (if T1 requires it), `automation/tests/test-sandbox.ts` (and `test-workflow.sh` if needed), `docs/engineering/AUDIT_ANSWERS.md`; **no** `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `docs/thesis/**`, DOCX, contract edits, CI step removal or warning-filter weakening; benchmark stamps remain valid without a re-stamp |
| A7 | Post-merge CI verification | after the merge push, **all 10** GitHub Actions jobs on `main` (ubuntu/macos/windows `workflow-scripts` included) conclude success; the architect records the run id/URL in the merge record (any red job = remediation, not a pass) |

**BLOCKED, not FAIL, when:** the implementer environment cannot reach the npm registry for `tsx`/deps
and no cached copy exists; record the exact limitation and continue with the cached/static checks — the
CI run is the final verifier for A7.

## Evidence format (binding for D29)

```text
claim
file:line
test name
command + output
```

Plus the failing Windows CI excerpt (run `50480439778`) and the busy-time notification reproduction
notes (D28 audit handoff: approval_needed at 11:06:47 while busy; merge_ready at 11:06:57 after resume).

## Out of scope (explicit)

- D23/D30 agency work, `feature/d23-settleable-debt`, TD-017 (`scripted.py:121` unpack/mypy defect),
  TD-018 (worktree `.venv` provisioning/per-platform uv cache), TD-019 (`check-role-scope` main-side
  contract false positive), D26 sampling probe.
- No changes to workflow notification semantics beyond gate-watch seen-marking/coalescing and the
  Windows path test/semantics; no CI job or test step removed; no `make audit`/shellcheck/ruff/mypy/
  pytest-warnings weakening; no product behaviour change; no branch-protection changes.

## Definition of done

A1–A7 hold; CI on `main` is **10/10 green** after the merge push; notification regression tests fail on
the old behaviour; `make audit` 0 fail; the auditor's PASS is the only thing that closes D29.

## D29 acceptance and merge record (architect, Round 56)

**Auditor verdict.** `AUDIT_REPORT.md` Round 56, audited commit
`9bf884fec11ff2bb2d92ca8b885d17a0fca165d4`, branch tip
`644827917326a3f0e524b1a962b4c8ac491e1cc5` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`. A1–A6 verified; A7 is the post-merge CI check. No remediation
required. Environment-only gaps recorded per the gate's BLOCKED clause: npm registry denied (no `tsx`/
`tsc` locally), Docker relay down for `tests/integration`/`tests/concurrency`, sandbox loopback bind
`EPERM` for the full `test-sandbox.ts` (a temp copy excluding only environment-bound tests passed all
15, including both new gate-watch tests).

**Human approval.** `approvals.mjs merge-approve` record `M-mxup8pvc-8800`, approved by **human**,
bound to `feature/d29-notify-ci@644827917326a3f0e524b1a962b4c8ac491e1cc5` ("Ok, add the relay change as
next gate and merge current gate"); `merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `da80ce7603c7663fbe5f7d8572c7257f70627f32`
(`--no-ff` of `feature/d29-notify-ci` into `main`), pushed (`origin/main` `d217092..da80ce7`).

```text
$ git rev-parse HEAD^{tree} feature/d29-notify-ci^{tree}
e5d5d78733ede86887af04ee91606b9bb1f976f0  (merge tree == audited branch tree)
e5d5d78733ede86887af04ee91606b9bb1f976f0
$ git diff --stat 9bf884f..da80ce7
docs/engineering/AUDIT_REPORT.md | 214 +++++-----  (audit artefact only)
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
17                                          (untouched)
$ .venv/bin/python tools/audit_repo.py
audit: 0 fail, 0 warn, 8 info
```

**What shipped.** `automation/tests/test-sandbox.ts` (Windows/posix `expand` assertions without POSIX
`join` on Windows; new gate-watch seen-marking and busy-coalescing regression tests),
`.pi/extensions/gate-watch.ts` (`markCurrentEventsSeen()` on every `gate_control` action;
`pendingAttention` buffer flushed as at most one combined `triggerTurn` message when idle; target-change
baseline and truncation reset preserved); `policy.ts` unchanged; `AUDIT_ANSWERS.md` evidence. No
`src/**`, `tests/**`, `benchmarks/**`, `world/**`, thesis/DOCX, CI or contract edit; benchmark stamps
remain valid without a re-stamp.

**A7 post-merge CI check (VERIFIED, 2026-12-19).** GitHub Actions run **`50518359301`** on `da80ce7`
(<https://github.com/xoetek/socius-engine/actions/runs/50518359301>) — **10/10 jobs success**: `lint`,
`unit`, `typecheck`, `shellcheck`, `audit`, `concurrency`, `integration`, and `workflow-scripts` on
`ubuntu-latest`, `macos-latest` and `windows-latest`. The Windows job is the win32 verifier for A1.
(Reading the run required the GitHub API with the git credential helper token; `api.github.com`
returns 404 unauthenticated for this private repo.)

**Post-merge cleanup.** `feature/d29-notify-ci` worktree and branch removed; cleanup worktree
`chore-d29` (branch `chore/d29`) created for the docs/dead-code pass. D23's unmerged branch retained.

## cleanup-D29 blocked-handoff triage (architect, 2026-12-19)

**Handoff.** `CLEANUP_ANSWERS.md` (cleanup commit `a837b45`, SHA record `c03d6aa`) reported
`Verdict: BLOCKED` for one mechanical reason: the cleaner sandbox `filesystem.denyWrite` protects
`docs/engineering/TASKS.md` and `docs/engineering/BACKLOG.md`, so the required `git merge main`
(`main` had advanced to `1076acf`) failed with `unable to unlink old ...: Operation not permitted`.
No content conflict. The docs-only cleanup work was complete on the branch (`TECH_DEBT.md`: TD-020 and
TD-021 `done`, TD-022 `candidate`); no source, test, benchmark, contract or audit file touched.

**Decision: resolve, not waiver.** This is not an external blocker under WORKFLOW "Waivers — external
exceptions only"; it is a sandbox/workflow friction the architect clears with a git operation.
Commit range under review: `da80ce7..c03d6aa` (cleaner commits `a837b45`, `c03d6aa`).

**Resolution.**

- Architect merged `main` into `chore/d29` (merge commit `388fc45`, then a second sync commit carrying
  this triage record); `git merge-base --is-ancestor main HEAD` rc=0.
- The stale `BLOCKED` handoff file was removed from the branch (content preserved in history at
  `c03d6aa`) so the conductor re-runs the cleaner; the cleaner re-verifies on the synced tree and
  rewrites `CLEANUP_ANSWERS.md` with `Verdict: READY`, `Main merge: <sha>`, `contains main=yes`.
- Missing evidence to produce: the synced-tree `CLEANUP_ANSWERS.md` (`Verdict: READY` + merge SHA) and
  the auditor's cleanup PASS.
- Void condition: if the synced tree changes anything beyond the docs-only delta
  (`docs/engineering/TECH_DEBT.md`, `docs/engineering/CLEANUP_ANSWERS.md`) plus the synced `main`
  contract files, or if the re-run checks fail, this triage is void and the auditor treats the
  handoff as FAIL.
- Recurring friction (also seen in cleanup-D28) recorded as **TD-023** in `BACKLOG.md`.

## cleanup-D29 acceptance and merge record (architect, cleanup Round 57)

**Auditor verdict.** `AUDIT_REPORT.md` Round 57 (`Gate: cleanup-D29`), audited commit
`eaa1975bb1563f34a0e9ebe5f9e74d66b3d0219c`, branch tip
`8e1d22a01d16398c7d5ee10f96093f373c5e0f18` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Benchmark: neutral — no re-stamp`, `Waiver: none`. No remediation required.
Regression check on `main`: `eaa1975` contains substantive main `02f5c81`; main advanced afterwards by
`5419d4f` (one advisory `Lifecycle:` line in `TASKS.md`), tolerated as a workflow delta.

**Cleanup scope.** Documentation-only: `docs/engineering/TECH_DEBT.md` (TD-020 and TD-021 marked
`done` via merged D29 `da80ce7`; new **TD-022** `gate-watch.ts:178` always-true `action !== "wait"`,
`candidate`; cleanup-D29 review record) and `docs/engineering/CLEANUP_ANSWERS.md` (`Gate: cleanup-D29`,
`Verdict: READY`, `Cleanup commit: 525e5a5`, `Main merge: 9fd0c0d`, benchmark neutral, waiver none). No
code cleanup edit was applied — the merged D29 diff has no dead code. Auditor checks: `audit_repo.py`
0 fail / 1 DOCX-mtime warn / 8 info (main `0 fail, 0 warn, 8 info`); ruff check+format, mypy strict
(47 files), unit/contract/e2e `1 failed, 350 passed` (sole failure is the pre-existing D25
tracked-table generator-string mismatch, identical on `main`), workflow-script tests, prompt
consistency, `bash -n`; integration/concurrency and full `test-sandbox.ts` environment-blocked
(Docker relay down, sandbox loopback `EPERM`).

**Human approval.** `approvals.mjs merge-approve` record `M-mxupqtja-0160`, approved by **human**,
bound to `cleanup-D29` / `chore/d29@8e1d22a01d16398c7d5ee10f96093f373c5e0f18` ("y");
`merge-gate.sh --require-human-approval` -> `OK`. (Open gate renamed `Gate: cleanup-D29` in `42727fd`
before `merge-gate`; same convention as cleanup-D27/cleanup-D28.)

**Merge record (no post-merge audit).** Merge commit `71d6ef237f60247954e0011b266dc36bc76fb011`
(`--no-ff` of `chore/d29` into `main`), pushed (`origin/main` `42727fd..71d6ef2`).

```text
$ git diff --stat eaa1975..71d6ef2
docs/engineering/AUDIT_REPORT.md | 217 +++++-----  (audit artefact)
docs/engineering/TASKS.md        |   4 +-          (main-side 42727fd cleanup gate naming)
$ git diff --stat chore/d29..71d6ef2
docs/engineering/TASKS.md | 4 ++--                  (main-side only; merge tree = branch tree + that delta)
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
17                                                  (untouched)
$ .venv/bin/python tools/audit_repo.py
audit: 0 fail, 0 warn, 8 info
```

**CI note.** The cleanup merge is docs-only. D29's A7 is verified: run `50518359301` on `da80ce7` is
10/10 green (recorded in the D29 merge record above); the cleanup merge `71d6ef2` run `50519742750`
also concluded success.

**Post-merge.** `.worktrees/chore-d29` removed; branch `chore/d29` merged and deleted. D29 +
cleanup-D29 closed. **D31** (Docker daemon access without the TCP relay, owner decision 2026-12-19)
opened as the next active gate; **D30** (D23 agency capability) stays queued behind it.


# D31 (active) — Docker daemon access without the TCP relay (macOS Seatbelt)

Human-owner decision 2026-12-19 (at the D29 merge boundary): the relay workaround is the next gate.
Goal: a sandboxed role on macOS reaches Docker Desktop's real Unix socket through the Seatbelt policy,
with no relay process running and no unauthenticated Docker TCP API on loopback.

## Where this gate starts (read from the tree)

1. `tools/docker_tcp_relay.py:1-9` — Docker Desktop 4.x removed the “expose on
   `tcp://localhost:2375`” checkbox; the daemon socket is `~/.docker/run/docker.sock`. The relay binds
   `127.0.0.1:2375` and forwards to that socket; it must be started by hand on the host and kept
   running.
2. `.pi/extensions/local-sandbox/lib/backends/seatbelt.ts:66-84` — `buildSeatbeltProfile()` in
   `proxy` mode emits `(deny network*)` and then only
   `(allow network-outbound (remote tcp "localhost:<port>"))` per `policy.allowLoopbackPorts`. A
   Unix-domain socket `connect()` is `network-outbound` too, so Seatbelt denies it — that is the whole
   reason the relay exists.
3. `automation/workflow/prepare-worktree-sandbox.py:29,157-166,213` —
   `DEFAULT_LOOPBACK_PORTS = [2375, 7687, 7474, 7688]` becomes `network.allowLoopbackPorts` in the
   generated `.pi/local-sandbox.json`; `.pi/extensions/local-sandbox/index.ts:95,126,197,213-214,456-460`
   parses it and adds the proxy port; `.pi/extensions/local-sandbox/lib/backends/types.ts:17-35` is
   `SandboxPolicy`. `automation/workflow/sandbox-config.mjs:111` writes the same field for the
   user-level config.
4. `automation/workflow/_common.sh:277-289` `default_docker_host()` — Windows native
   `npipe:////./pipe/docker_engine`, WSL2 `unix:///var/run/docker.sock` when present, **else**
   `tcp://localhost:2375`. `automation/workflow/role.sh:323-326` exports
   `DOCKER_HOST=${DOCKER_HOST:-$(default_docker_host)}`; `automation/workflow/preflight.sh:65-95`
   probes the endpoint and lines 72-75 say the relay is a macOS workaround (“no relay required” on
   Windows).
5. Measured cost of the workaround: roles blocked whenever the manual daemon is not running
   (`AUDIT_ANSWERS.md:1198-1201`, `:2738`; D29 audit Round 56 again found the relay down), and a fixed
   unauthenticated root-equivalent Docker API on `127.0.0.1:2375` reachable by every local process for
   as long as the relay runs (the real socket is owner-only — `srwxr-xr-x` on the owner's macOS host).
6. `docs/engineering/WORKFLOW.md:582-589` documents the relay as the macOS default;
   `docs/REPO_MAP.md:12` lists `tools/docker_tcp_relay.py`.

## D31-T1. Probe first: prove the Seatbelt Unix-socket allow rule (macOS)

The architect could not verify the SBPL syntax from a pi session: a nested `sandbox-exec` fails with
`sandbox_apply: Operation not permitted`, and a Unix-socket `bind` from the sandboxed shell fails with
`EPERM` (measured 2026-12-19). Do not write product policy on an unverified operator.

Deliverable: a **committed** test in `automation/tests/test-sandbox.ts` that
- builds the profile through `buildSeatbeltProfile()` for an allowlisted socket path and asserts the
  emitted rule text (pure function; runs everywhere);
- on macOS, when `sandbox-exec` and a Unix socket can actually be used (i.e. not inside an outer
  Seatbelt), starts a throwaway Unix-domain socket server under the temp dir, applies the generated
  profile to a probe process, and asserts **both** the successful `connect()` to the allowlisted socket
  **and** the denial of a second, non-allowlisted socket. `workflow-scripts (macos-latest)` in CI is the
  kernel-level verifier;
- when the apply cannot run (nested sandbox: `sandbox_apply: Operation not permitted` or `listen EPERM`),
  it reports that as an explicit, named environment-blocked skip — never a silent pass.

Record in `AUDIT_ANSWERS.md` which SBPL operator works on the owner's macOS version — modern
`(allow network-outbound (remote unix-socket (path-literal "<path>")))` or the older
`(allow network-outbound (literal "<path>"))` — with the probe command and its output.

## D31-T2. Policy field, config wiring and Seatbelt emission

Add an explicit socket allowlist to the sandbox policy (suggested name `network.allowUnixSockets:
string[]`, default `[]`; a Docker-specific field is acceptable if the implementer argues it is
narrower, state the choice):

- `SandboxPolicy` (`lib/backends/types.ts`) and the config parser (`index.ts`) with the same
  `expand`/`realPath` treatment as the filesystem paths, so `~` and symlinks resolve once;
- `buildSeatbeltProfile()` proxy branch emits the allow rule for exactly those paths, in addition to
  the existing allowed TCP ports; `deny` mode still emits `(deny network*)` only; `allow` mode is
  unchanged;
- `automation/workflow/prepare-worktree-sandbox.py` emits the macOS Docker socket path (resolved, not
  hardcoded — see T3) into the generated `.pi/local-sandbox.json`, plus an env override following the
  `PI_SANDBOX_*` convention;
- the bubblewrap backend's behaviour is unchanged (`--unshare-net` + the proxy Unix-socket relay).

Fail-closed is binding: an empty allowlist must emit no socket rule, and a non-allowlisted socket must
stay denied (A3/A5 below).

## D31-T3. Host default `DOCKER_HOST` on macOS and the relay retirement

- `_common.sh:default_docker_host()` returns `unix://<socket>` on macOS when `DOCKER_HOST` is unset,
  resolving the socket in this order: `DOCKER_SOCKET` env → `docker context inspect` (if `docker` is on
  PATH) → `~/.docker/run/docker.sock`; Windows npipe and WSL2 Unix-socket defaults stay exactly as
  they are.
- `preflight.sh` understands the `unix://` value (checks the socket exists instead of a TCP connect)
  and keeps the Windows/WSL2 branches.
- Retire the relay: remove `2375` from `DEFAULT_LOOPBACK_PORTS` and delete
  `tools/docker_tcp_relay.py` (with the `WORKFLOW.md`/`REPO_MAP.md` references). If the implementer
  judges a fallback is still needed for non-Docker-Desktop runtimes, stop and ask the architect before
  keeping it — do not leave a silent manual daemon in the default path.

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | SBPL rule proven, not guessed | test in `automation/tests/test-sandbox.ts` asserting the emitted rule text, plus a macOS kernel-level probe (allowlisted socket connects; non-allowlisted socket denied) that runs for real in `workflow-scripts (macos-latest)`; the exact operator recorded in `AUDIT_ANSWERS.md` with command + output; a nested-sandbox skip is explicit and named, never a silent pass |
| A2 | Policy field + config wiring | `SandboxPolicy` + parser + generated worktree policy carry the socket allowlist; a policy test asserts config → policy → profile for `~`-relative and symlinked paths |
| A3 | Seatbelt emission is narrow | profile text for a policy with one allowed socket contains exactly one allow rule for that path; with an empty allowlist it contains none; `deny` mode still denies all network; `allow` mode unchanged; a test fails if the rule were widened (e.g. bug `(allow network-outbound (remote unix-socket))` without a path filter, or allow-all) |
| A4 | macOS default `DOCKER_HOST` is the socket | `_common.sh` test (in `test-workflow.sh` or a policy test) covering macOS → `unix://<resolved socket>`, `DOCKER_SOCKET` override, Windows npipe and WSL2 `/var/run/docker.sock` unchanged; `preflight.sh` handles the `unix://` value |
| A5 | Relay retired | `2375` gone from `DEFAULT_LOOPBACK_PORTS` (no profile allows `localhost:2375`); `tools/docker_tcp_relay.py` deleted (or an explicit architect-approved fallback); `WORKFLOW.md`/`REPO_MAP.md` updated to the socket path |
| A6 | Scope | only `.pi/extensions/local-sandbox/**`, `automation/workflow/{_common.sh,role.sh,preflight.sh,prepare-worktree-sandbox.py,sandbox-config.mjs}`, `automation/tests/{test-sandbox.ts,test-workflow.sh}`, `tools/docker_tcp_relay.py`, `docs/REPO_MAP.md`, `docs/engineering/{WORKFLOW.md,AUDIT_ANSWERS.md}`, `README.md` status row; **no** `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `docs/thesis/**`, DOCX, `TASKS.md`/`BACKLOG.md`, CI step removal or warning/shellcheck/ruff/mypy weakening; benchmark stamps remain valid without a re-stamp |
| A7 | Mechanical gate | `node automation/tests/test-prompt-consistency.mjs`, `bash automation/tests/test-workflow.sh`, `test-sandbox.ts`, `bash -n` on automation scripts, ruff check+format, mypy strict, pytest unit/contract/e2e (Docker-dependent integration/concurrency only if a daemon/socket is reachable), `python3 tools/audit_repo.py` 0 fail |
| A8 | Post-merge CI verification | after the merge push, **all 10** GitHub Actions jobs on `main` (ubuntu/macos/windows `workflow-scripts` included) conclude success; the architect records the run id/URL in the merge record (any red job = remediation, not a pass) |

**BLOCKED, not FAIL, when:** the role sandbox cannot apply a nested Seatbelt profile or bind a Unix
socket (`sandbox_apply: Operation not permitted`, `listen EPERM`); record the exact error and the
committed probe, and let `workflow-scripts (macos-latest)` in CI be the kernel verifier. If the probe
shows the SBPL operator is unsupported on the owner's macOS version, stop and report the output — the
architect then chooses the documented fallback (a per-session ephemeral bridge inside the extension,
mirroring `linux-netns-relay.mjs`, killing the manual fixed-port daemon) before more code is written.

## Evidence format (binding for D31)

```text
claim
file:line
test name
command + output
```

Plus the probe output (SBPL rule + connect/deny result) and, for A3, the exact profile lines emitted
before and after the change.

## Out of scope (explicit)

- D30 agency work, `feature/d23-settleable-debt`, D26 sampling probe, TD-017 (scripted.py unpack
  defect), TD-018 (worktree `.venv`/uv cache), TD-019 (`check-role-scope` main-side false positive),
  TD-022 (`gate-watch.ts:178` always-true condition), TD-023 (cleaner main-sync sandbox denyWrite).
- No widening of the sandbox: the allow rule is per-path, loopback TCP stays as it is for
  Neo4j/Browser/proxy, no domain or port allowlisted beyond today, no `allow` network mode by default.
- No Windows npipe / WSL2 behaviour change beyond keeping the existing defaults green; no provider
  calls, benchmark re-stamp, thesis or DOCX change.

## Definition of done

A1–A8 hold; a sandboxed macOS role reaches Docker through the socket path with no relay process
running; the non-allowlisted socket stays denied by a test that fails if the rule is removed or
widened; Windows/WSL2 defaults unchanged; CI on `main` is 10/10 green after the merge push; the
auditor's PASS is the only thing that closes D31.

---

## D31 acceptance and merge record (architect, Round 58)

**Auditor verdict.** `AUDIT_REPORT.md` Round 58, audited commit
`e7198448a5a0d93613fcb84bec6b2b4be3aa393b`, branch tip
`fc319302e39c6f9401978d044dd066ff9953393f` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`. A1–A7 verified; A8 is the post-merge CI check. Environment-only
gaps per the gate's BLOCKED clause: nested-Seatbelt kernel probe (`sandbox_apply: Operation not
permitted`, `listen EPERM`) — the committed probe runs for real in `workflow-scripts (macos-latest)`;
Docker integration/concurrency daemon-gated. Non-blocking observation left out of A6 scope:
`.pi/roles/implementer.md:25`, `docs/guides/local-sandbox.example.json:14`,
`docs/engineering/AUTONOMY_PLAN.md:60` still mentioned the old relay/2375 (fixed by the architect after
this merge, commit `…`).

**Human approval.** `approvals.mjs merge-approve` record `M-mxuqbq34-3fde`, approved by **human**,
bound to `feature/d31-docker-socket@fc319302e39c6f9401978d044dd066ff9953393f` ("y, try reaching github
again"); `merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `05e2ed8c9a2578301897b1e6b3cba38866ad85df`
(`--no-ff` of `feature/d31-docker-socket` into `main`), pushed (`origin/main` `f0bb5b4..05e2ed8`).

```text
$ git rev-parse HEAD^{tree} feature/d31-docker-socket^{tree}
4a012be23d5a8364261c2c2ca8000d6a9e8dba16  (merge tree == audited branch tree)
4a012be23d5a8364261c2c2ca8000d6a9e8dba16
$ git diff --stat e719844..05e2ed8
docs/engineering/AUDIT_REPORT.md | 224 +++++-----  (audit artefact only)
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
17                                          (untouched)
$ .venv/bin/python tools/audit_repo.py
audit: 0 fail, 0 warn, 8 info
```

**What shipped.** `.pi/extensions/local-sandbox/lib/backends/seatbelt.ts` proxy branch emits one
`(allow network-outbound (remote unix-socket (path-literal "<resolved>")))` per allowlisted socket;
`SandboxPolicy.allowUnixSockets` + config parse/default (`index.ts`), `buildSandboxPolicy()`, generated
worktree policy (`prepare-worktree-sandbox.py`, env `PI_SANDBOX_ALLOW_UNIX_SOCKETS`) and
`sandbox-config.mjs`; `_common.sh` resolves the macOS socket (`DOCKER_SOCKET` → `docker context
inspect` → `~/.docker/run/docker.sock`) and `default_docker_host()` returns `unix://…` on Darwin
(Windows npipe / WSL2 Unix socket unchanged); `preflight.sh` handles `unix://`; `2375` removed from
`DEFAULT_LOOPBACK_PORTS`/extension defaults; `tools/docker_tcp_relay.py` deleted; tests in
`test-sandbox.ts` (exact rule text + fail-closed widening guards + macOS kernel probe) and
`test-workflow.sh`; docs updated. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`, thesis/DOCX,
CI or contract edit; benchmark stamps remain valid without a re-stamp.

**A8 post-merge CI check (RED — remediation required, not a pass).** GitHub Actions run
**`50521434284`** on `05e2ed8` (<https://github.com/xoetek/socius-engine/actions/runs/50521434284>)
concluded **failure: 9/10 jobs success**. Green: `unit`, `integration`, `concurrency`, `lint`,
`typecheck`, `shellcheck`, `audit`, `workflow-scripts` ubuntu + **macos** (the macOS job is the kernel
verifier for the new Unix-socket probe — it passed). Red: **`workflow-scripts (windows-latest)`**,
step 8 `bash automation/tests/test-workflow.sh`; steps 9–11 (`tsx test-sandbox.ts`, `esbuild`, `tsc`)
were skipped.

Most likely cause (the job log is unreachable from the architect sandbox — the log URL redirects to
`productionresultssa7.blob.core.windows.net`, which the proxy cannot reach, `curl` -> timeout): the new
D31 assertion `automation/tests/test-workflow.sh:225-229` checks
`net.allowUnixSockets.some((p) => p.endsWith("/d31-extra.sock"))`, but
`prepare-worktree-sandbox.py:unix_sockets()` emits `os.path.realpath(...)`, which on Windows returns
`C:\...\d31-extra.sock` (backslashes). Proof of the logic:
`["C:\\tmp\\tmp.X\\d31-extra.sock"].some(p => p.endsWith("/d31-extra.sock")) === false`, while the
same path with `endsWith("d31-extra.sock")` is true; the companion `every()` check in the same block is
already drive-letter/separator aware. **Unconfirmed until the exact `FAIL ...` line from the Windows
log is pasted by the owner.**

**Remediation.** Queued as **D32** in `BACKLOG.md` (next gate after cleanup-D31): make the D31
socket-path assertions separator-portable (and cover a Windows-style path explicitly), re-run the
workflow tests, and verify **10/10** CI on `main` after the fix merge.

**Post-merge cleanup.** `feature/d31-docker-socket` worktree and branch removed; cleanup worktree
`chore-d31` (branch `chore/d31`) created for the docs/dead-code pass. D23's unmerged branch retained.

## cleanup-D31 blocked-handoff triage (architect, 2026-12-19)

**Handoff.** `CLEANUP_ANSWERS.md` (cleanup commits `102e896`, `da92e67`) reported `Verdict: BLOCKED`
for the known **TD-023** friction: the cleaner sandbox `denyWrite` protects
`docs/engineering/TASKS.md`, so the required `git merge main` (`main` at `4d6243e`) failed with
`unable to unlink old ...: Operation not permitted`. No content conflict; the docs-only cleanup work
is complete on the branch (`TECH_DEBT.md`: TD-024/TD-025 candidate; `TECH_DEBT.md` + `CLEANUP_ANSWERS.md`
replaced D28-derived content with the D31 review).

**Decision: resolve, not waiver.** Not an external blocker; the architect performs the `main` sync.
Commit range under review: `05e2ed8..da92e67` (cleaner commits `102e896`, `da92e67`).

**Resolution.**

- Architect merges `main` (carrying the A8 RED record and this triage) into `chore/d31`;
  `git merge-base --is-ancestor main HEAD` rc=0.
- The stale `BLOCKED` handoff file is removed from the branch (content preserved in history at
  `da92e67`) so the conductor re-runs the cleaner; the cleaner re-verifies on the synced tree and
  rewrites `CLEANUP_ANSWERS.md` with `Verdict: READY`, `Main merge: <sha>`, `contains main=yes`.
- Missing evidence to produce: the synced-tree `CLEANUP_ANSWERS.md` (`Verdict: READY` + merge SHA) and
  the cleanup auditor's PASS.
- Void condition: if the synced tree changes anything beyond the docs-only delta
  (`docs/engineering/TECH_DEBT.md`, `docs/engineering/CLEANUP_ANSWERS.md`) plus the synced `main`
  files, or if the re-run checks fail, this triage is void and the auditor treats the handoff as FAIL.
- Note: D31's A8 CI is red on Windows (above). The cleanup merge is docs-only and does not fix it; its
  own CI run will show the same Windows red until **D32** lands. That is expected and recorded, not a
  cleanup failure.

## cleanup-D31 acceptance and merge record (architect, cleanup Round 59)

**Auditor verdict.** `AUDIT_REPORT.md` Round 59 (`Gate: cleanup-D31`), audited commit
`6e08c8838c5f0fdff37f7b9ab96aa8eb2e22a678`, branch tip
`29b1a42960429b47a262cdae042b5e43d8fe9d10` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`. Benchmark policy `neutral — no re-stamp`. No remediation
required. Branch contains main (`95820e6` merged `9262d0b`).

**Cleanup scope.** Documentation-only: `docs/engineering/TECH_DEBT.md` (new **TD-024** — stale
`tools/docker_tcp_relay.py` reference in `.pi/agents/impl-tooling.md:11`; new **TD-025** —
`automation/workflow/sandbox-config.mjs:104-114` `add(item)` does not strip a leading `unix://` while
`prepare-worktree-sandbox.py:203-208` and `sandbox-config.mjs:84` do; both `candidate`; cleanup-D31
review record) and `docs/engineering/CLEANUP_ANSWERS.md` (`Gate: cleanup-D31`, `Verdict: READY`,
`Cleanup commit: 8a86274`, `Main merge: 95820e6`, benchmark neutral, waiver none). No code cleanup
edit applied — the merged D31 diff has no dead code. Auditor checks: `make audit` `0 fail, 1 warn,
8 info` (DOCX checkout-mtime artefact; main `0 fail, 0 warn, 8 info`), ruff check+format, mypy strict
(47 files), prompt consistency, `test-workflow.sh` green (incl. the D31 test), `bash -n` +
`node --check`, unit/contract/e2e `1 failed, 350 passed` (pre-existing D25 tracked-table mismatch,
identical on `main`), D31 pure sandbox tests PASS with the named nested-Seatbelt SKIP for the kernel
probe.

**Human approval.** `approvals.mjs merge-approve` record `M-mxuqnuac-4ea9`, approved by **human**,
bound to `cleanup-D31` / `chore/d31@29b1a42960429b47a262cdae042b5e43d8fe9d10` ("Merge");
`merge-gate.sh --require-human-approval` -> `OK`. (Open gate renamed `Gate: cleanup-D31` in `9f8b5a6`
before `merge-gate`; same convention as cleanup-D27/D28/D29.)

**Merge record (no post-merge audit).** Merge commit `a2e1f02b1e3dda7763ec439d4640419bc879698d`
(`--no-ff` of `chore/d31` into `main`), pushed (`origin/main` `9f8b5a6..a2e1f02`).

```text
$ git diff --stat 6e08c88..a2e1f02
docs/engineering/AUDIT_REPORT.md | 179 +++++-----  (audit artefact)
docs/engineering/TASKS.md        |   4 +-        (main-side 9f8b5a6 cleanup gate naming)
$ git diff --stat chore/d31..a2e1f02
docs/engineering/TASKS.md | 4 ++--              (main-side only; merge tree = branch tree + that delta)
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
17                                              (untouched)
$ .venv/bin/python tools/audit_repo.py
audit: 0 fail, 0 warn, 8 info
```

**CI note.** The cleanup merge is docs-only. D31's A8 remains **RED** (run `50521434284` on `05e2ed8`,
9/10 — `workflow-scripts (windows-latest)` failed at `bash automation/tests/test-workflow.sh`); the
cleanup merge's own run shows the same Windows red until **D32** lands. That is recorded, not masked.

**Post-merge.** `.worktrees/chore-d31` removed; branch `chore/d31` merged and deleted. D31 +
cleanup-D31 closed. **D32** (D31 A8 remediation) opened as the next active gate; D30 stays queued
behind it. TD-024 was fixed by the architect in the same housekeeping commit that opened D32
(`.pi/agents/impl-tooling.md:11`); TD-025 stays `candidate`, in D32 scope as a rider.


# D32 (active) — D31 A8 remediation: Windows `workflow-scripts` green

D31's post-merge CI is **red, 9/10** (GitHub Actions run `50521434284` on merge `05e2ed8`). Per D31
A8 a red job is remediation, not a pass. This gate fixes the failure, closes two cheap follow-ups from
the D31 cleanup, and verifies **10/10** on `main` after the merge push.

## Where this gate starts (measured on `main` at the D31/cleanup-D31 merges)

1. **Red job.** Run `50521434284`, job `workflow-scripts (windows-latest)` (job id `155887461985`),
   failed at step 8 `bash automation/tests/test-workflow.sh`; steps 9–11 (`npx --yes tsx
   automation/tests/test-sandbox.ts`, `esbuild`, `tsc`) were skipped. Green in the same run: `unit`,
   `integration`, `concurrency`, `lint`, `typecheck`, `shellcheck`, `audit`, and `workflow-scripts` on
   `ubuntu-latest` and `macos-latest` (the macOS job is the kernel verifier for D31's new Unix-socket
   probe — it passed).
2. **Confirmed cause (owner-pasted Windows CI log, 2026-12-19; the CI log bytes are unreachable from
the architect sandbox — GitHub redirects the log to `productionresultssa7.blob.core.windows.net`,
which the proxy denies).** `workflow-scripts (windows-latest)` step 8 prints:

   ```text
   FAIL  D31 allowUnixSockets override missing or not resolved
   ```

   That is the message attached to the node assertions D31 added in
   `automation/tests/test-workflow.sh` inside the `prepare-worktree-sandbox.py` block:

   ```js
   if (!net.allowUnixSockets.some((p) => p.endsWith("/d31-extra.sock"))) process.exit(1);
   if (!net.allowUnixSockets.some((p) => p.endsWith("/d31-other.sock"))) process.exit(1);
   ```

   while `automation/workflow/prepare-worktree-sandbox.py:unix_sockets()` emits
   `os.path.realpath(os.path.expanduser(raw))`. On Windows that is `C:\...\d31-extra.sock` (backslash),
   so `endsWith("/d31-extra.sock")` is false. Verified as a logic bug on macOS with node:
   `["C:\\tmp\\t\\d31-extra.sock"].some(p => p.endsWith("/d31-extra.sock")) === false`, while the
   companion `every()` check in the same block (`p.startsWith("/") || /^[A-Za-z]:[\\/]/.test(p)`) is
   already drive-letter/separator aware. The A1 evidence may quote this owner-pasted excerpt; if the
   implementer finds a second failure in the same block or in `test-sandbox.ts`, fix that too and say so
   in `AUDIT_ANSWERS.md`.
3. **Riders from cleanup-D31 (`docs/engineering/TECH_DEBT.md`):**
   - **TD-025** — `automation/workflow/sandbox-config.mjs:104-114` `add(item)` calls
     `expandUnixSocketPath(value)` without stripping a leading `unix://`, whereas
     `prepare-worktree-sandbox.py:203-208` and `sandbox-config.mjs:84` do strip it. (TD-024 — the stale
     `tools/docker_tcp_relay.py` mention in `.pi/agents/impl-tooling.md:11` — was already fixed by the
     architect in the housekeeping commit that opened this gate; nothing to do.)

## D32-T1. Make `automation/tests/test-workflow.sh` pass on windows-latest

Find the failing assertion from the actual Windows run, then make the D31-added socket-path checks
**separator-portable**: compare normalized paths (replace `\\` with `/` before the suffix check) or
compare the basename, and add a node-only cross-platform case that feeds both POSIX and Windows-style
paths through the same predicate. Audit the rest of the D31 additions in `test-workflow.sh` for the
same class of bug (`grep -n 'endsWith("' automation/tests/test-workflow.sh`; the
`endsWith("/d31-docker.sock")` check is inside the `uname -s == Darwin` branch, so it is safe, but say
so explicitly). Do **not** weaken any assertion, skip the block on Windows, or drop a CI step.

## D32-T2. Close TD-025 (strip `unix://` in `sandbox-config.mjs`)

Make `sandbox-config.mjs`'s `add(item)` strip an optional `unix://` prefix exactly like
`prepare-worktree-sandbox.py:203-208`, so `PI_SANDBOX_ALLOW_UNIX_SOCKETS=unix:///x.sock` and
`/x.sock` normalize identically. Add an assertion to `test-workflow.sh` covering the `unix://` form for
`sandbox-config.mjs` (the D31 test only passes a plain path there).

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | Windows `workflow-scripts` failure diagnosed from the real log | the failing step's output quoted in `AUDIT_ANSWERS.md` — the owner-pasted excerpt `FAIL  D31 allowUnixSockets override missing or not resolved` from run `50521434284` job `155887461985` step 8 is in this contract ("Confirmed cause"); if the implementer finds an additional failure in the same block or in `test-sandbox.ts`, the actual cause is stated and fixed |
| A2 | `test-workflow.sh` separator-portable | the offending assertion(s) fixed; a node-only predicate check covering both `/tmp/x.sock` and `C:\tmp\x.sock` forms; no assertion weakened, no block skipped on Windows, no CI step removed |
| A3 | TD-025 closed | `sandbox-config.mjs` strips `unix://`; `test-workflow.sh` asserts the `unix://` form for `sandbox-config.mjs`; `TECH_DEBT.md` untouched by this gate (the next cleanup marks it `done`) |
| A4 | Mechanical gate | `bash automation/tests/test-workflow.sh` all green locally, `node automation/tests/test-prompt-consistency.mjs`, `bash -n` on automation scripts, `node --check automation/workflow/sandbox-config.mjs`, ruff check+format, mypy strict, pytest unit/contract/e2e (Docker-dependent integration/concurrency only if the daemon socket is reachable), `python3 tools/audit_repo.py` 0 fail |
| A5 | Scope | only `automation/tests/test-workflow.sh`, `automation/workflow/sandbox-config.mjs` (and `automation/tests/test-sandbox.ts` if a pure predicate test belongs there), `docs/engineering/AUDIT_ANSWERS.md`; **no** `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `docs/thesis/**`, DOCX, `TASKS.md`/`BACKLOG.md`/`TECH_DEBT.md`, CI step removal or warning/shellcheck/ruff/mypy weakening; benchmark stamps remain valid without a re-stamp |
| A6 | Post-merge CI verification | after the merge push, **all 10** GitHub Actions jobs on `main` (ubuntu/macos/**windows** `workflow-scripts` included) conclude success; the architect records the run id/URL in the merge record (any red job = remediation, not a pass) |

**BLOCKED, not FAIL, when:** the Windows runner cannot be reproduced locally (it cannot — the
implementer runs macOS/Linux); the fix is proven cross-platform by the node-only predicate check plus
the CI `workflow-scripts (windows-latest)` job, which is the final verifier. If the actual Windows log
shows a cause that needs a file outside A5, stop and record it as `BLOCKED` with the log excerpt.

## Evidence format (binding for D32)

```text
claim
file:line
test name
command + output
```

Plus the quoted failing Windows step output (A1) and the exact predicate check output for both path
forms (A2).

## Out of scope (explicit)

- D30 agency work, `feature/d23-settleable-debt`, D26 sampling probe, TD-017, TD-018, TD-019, TD-022
  (`gate-watch.ts:178`), TD-023 (cleaner main-sync sandbox denyWrite), TD-024 (already fixed in
  housekeeping).
- No change to the D31 sandbox policy semantics (allowlist rules, ports, `DOCKER_HOST` defaults);
  this gate only fixes the test assertions and the `unix://` normalization in `sandbox-config.mjs`.
- No product behaviour change, no benchmark re-stamp, no thesis/DOCX change, no CI job/step removed.

## D32 scope-violation triage (architect, 2026-12-19)

**Trigger.** The loop stopped after `implementer/implement` with
`check-role-scope: implementer has out-of-scope changes since 52ac7cc: docs/engineering/TASKS.md`.

**Verified (in `.worktrees/d32-a8-remediation`, HEAD `020ea4b`).** That is the known **TD-019** false
positive: the implementer merged current `main` as WORKFLOW requires, and `main` had advanced to
`5d399ed` (the architect's owner-pasted Windows CI excerpt, `docs/engineering/TASKS.md` only). The
contract file is main's own blob — `git diff main..HEAD -- docs/engineering/TASKS.md` is **empty**.
The real implementer delta is exactly the in-scope set:

```text
$ git diff --name-status main..HEAD
M	automation/tests/test-workflow.sh
M	automation/workflow/sandbox-config.mjs
M	docs/engineering/AUDIT_ANSWERS.md
$ git merge-base --is-ancestor main HEAD   # rc=0
```

**Decision: no remediation; resume to audit.** Implementer evidence status is `READY_FOR_AUDIT`
(commit `020ea4b`). TD-019 stays open in `BACKLOG.md`; this note is the architect record the auditor
will confirm (`git diff main..HEAD -- docs/engineering/TASKS.md` empty).

**Second occurrence — remediation round (2026-12-19, Round 60 FAIL → `implementer/remediate`, commit
`6d3e345` above merge `87816ee`).** The auditor correctly FAILed round 60 on the `--require-main`
precondition only: `main` had moved to `c4e3203` (this triage note) after the branch's sync. The
remediation merged `main` (`87816ee`) and re-verified the mechanical gate (`6d3e345`), and the loop
again flagged `docs/engineering/TASKS.md` in the pre-remediation delta (`8a371da..HEAD`) — same TD-019
pattern, not a role edit. Verified: `git diff main..HEAD` = `automation/tests/test-workflow.sh`,
`automation/workflow/sandbox-config.mjs`, `docs/engineering/AUDIT_ANSWERS.md`, `AUDIT_REPORT.md`;
`git diff main..HEAD -- docs/engineering/TASKS.md` empty; `git merge-base --is-ancestor main HEAD`
rc=0. The implementer's `git update-index --skip-worktree docs/engineering/TASKS.md` workaround left
the on-disk contract stale; the architect cleared the flag and restored the file to the branch HEAD
blob (`disk == main`), tree clean. Decision: no remediation; resume to re-audit. Recorded as **TD-026**
(skip-worktree/stale-contract hazard) and queued with the rest in **D33**.

---

## Definition of done

A1–A6 hold; `bash automation/tests/test-workflow.sh` passes on all three OSes; TD-025 is closed; CI on
`main` is **10/10 green** after the merge push (run id/URL recorded); the auditor's PASS is the only
thing that closes D32.

---

## D32 acceptance and merge record (architect, Rounds 60–61)

**Auditor verdict.** `AUDIT_REPORT.md` Round 60 on `020ea4b`: **FAIL**, but only on the mechanical
`--require-main` precondition (`main` had moved to `c4e3203` after the branch's sync; A1–A5 all passed
on the audited bytes). After the implementer/remediate synced `main` (`87816ee`, `6d3e345`) and the
architect triaged a second TD-019 scope false positive (`skip-worktree` workaround cleared, on-disk
`TASKS.md` restored, main synced `3cf780e`), Round 61 at `3cf780eed04ed0af6cb33e5c2b4ea5592fa15d1a`:
**PASS**, `Ready for merge: yes`, `Waiver: none`; branch tip `3779183` adds only `AUDIT_REPORT.md`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxur78qy-46c0`, approved by **human**,
bound to `feature/d32-a8-remediation@37791830f1b4e3c9cc4f1cba2fcd0a161adeec26` ("Y");
`merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `fd5535ea9b8ebc3f3ffc018986dd59be85d1dc22`
(`--no-ff` of `feature/d32-a8-remediation` into `main`), pushed (`origin/main` `7e66383..fd5535e`).

```text
$ git rev-parse HEAD^{tree} feature/d32-a8-remediation^{tree}
2dfd881abdd5636107d7ff5b5dfb63cbaedb9459  (merge tree == audited branch tree)
2dfd881abdd5636107d7ff5b5dfb63cbaedb9459
$ git diff --stat 3cf780e..fd5535e
docs/engineering/AUDIT_REPORT.md | 164 +++++-----  (audit artefact only)
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
17                                          (untouched)
$ .venv/bin/python tools/audit_repo.py
audit: 0 fail, 0 warn, 8 info
```

**What shipped.** `automation/tests/test-workflow.sh`: the D31 socket-path assertions normalize
`\` → `/` before the suffix check and the drive-letter test accepts `C:/...`; a node-only
cross-platform predicate case (POSIX + Windows paths, plus negative cases) added. TD-025:
`automation/workflow/sandbox-config.mjs` strips a leading `unix://` in `add(item)`, with a
`test-workflow.sh` case asserting the `unix://` and plain forms normalize identically. No product,
benchmark, thesis, CI or contract change; stamps valid.

**A6 post-merge CI check — CLOSED 2026-12-19 by D33.** Run `50527371115` on **`f5dbe87`** (D33
merge) is **10/10 green**, including `workflow-scripts (windows-latest)`; recorded in the D33 merge
record in `TASKS.md`. The red run below was 9/10 at merge time.

**A6 post-merge CI check (RED at merge time — 9/10).** GitHub Actions run **`50524046958`** on `fd5535e`
(<https://github.com/xoetek/socius-engine/actions/runs/50524046958>): green `lint`, `unit`, `typecheck`,
`shellcheck`, `audit`, `integration`, `concurrency`, `workflow-scripts` ubuntu + macos; **red:
`workflow-scripts (windows-latest)`**, step 8 `bash automation/tests/test-workflow.sh`, steps 9–11
skipped. The log download is blocked for the architect (GitHub redirects to
`productionresultssa7.blob.core.windows.net`, proxy denies; `curl` -> `000`), and the check-run
annotation only reports exit code 1, so the exact `FAIL ...` line is not yet identified. The prior
known failure (`FAIL  D31 allowUnixSockets override missing or not resolved`) is fixed by this gate,
so the remaining failure is a **later** assertion in the same script (the D31 host-resolution or D32
`unix://` block are the candidates). Recorded honestly as RED; the fix is folded into **D33** as
its T0 task.

**Post-merge cleanup.** `feature/d32-a8-remediation` worktree and branch removed after the merge;
cleanup worktree `chore-d32` (branch `chore/d32`) created for the docs/dead-code pass. D23's unmerged
branch retained.

## cleanup-D32 acceptance and merge record (architect, cleanup Round 62)

**Auditor verdict.** `AUDIT_REPORT.md` Round 62 (`Gate: cleanup-D32`), audited commit
`b22d9a3885f27f4b27778e9f2ec48fd1e81d35a1`, branch tip
`6f06ad3d241c231268cfd1a90b92004e9d546256` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Benchmark: neutral — no re-stamp`, `Waiver: none`. No remediation required.
Branch contains `main` (`dd80564`); no `skip-worktree`; `TASKS.md` blob == `main` (`392625c`).

**Cleanup scope.** Documentation-only: `docs/engineering/TECH_DEBT.md` (TD-024 and TD-025 → `done`;
TD-024 fixed in architect housekeeping `52ac7cc`, TD-025 fixed in merged D32 `fd5535e`; cleanup-D32
review record) and `docs/engineering/CLEANUP_ANSWERS.md` (`Gate: cleanup-D32`, `Verdict: READY`,
`Cleanup commit: 8aeb6e9`, `Branch base: dd80564`, `contains main=yes`, benchmark neutral, waiver none).
No code cleanup edit applied; remaining `candidate` TDs untouched. Auditor checks: `make audit`
`0 fail, 1 warn, 8 info` (DOCX checkout-mtime artefact; main `0 fail, 0 warn, 8 info`), ruff
check+format, mypy strict (47 files), prompt consistency, `test-workflow.sh` green, `bash -n`,
unit/contract/e2e `1 failed, 350 passed` (pre-existing D25 tracked-table mismatch), D31/D32 pure
sandbox tests PASS with the named nested-Seatbelt SKIP.

**Human approval.** `approvals.mjs merge-approve` record `M-mxurl04p-e11f`, approved by **human**,
bound to `cleanup-D32` / `chore/d32@6f06ad3d241c231268cfd1a90b92004e9d546256` ("y");
`merge-gate.sh --require-human-approval` -> `OK`. (Open gate renamed `Gate: cleanup-D32` in `13a1ce1`
before `merge-gate`; same convention as cleanup-D27/D28/D29/D31.)

**Merge record (no post-merge audit).** Merge commit `fae4efbb43d9dc60c9139b03f6c20379255a8927`
(`--no-ff` of `chore/d32` into `main`), pushed (`origin/main` `13a1ce1..fae4efb`).

```text
$ git diff --stat b22d9a3..fae4efb
docs/engineering/AUDIT_REPORT.md | 189 +++++-----  (audit artefact)
docs/engineering/TASKS.md        |   4 +-        (main-side 13a1ce1 cleanup gate naming)
$ git diff --stat chore/d32..fae4efb
docs/engineering/TASKS.md | 4 ++--              (main-side only; merge tree = branch tree + that delta)
$ .venv/bin/python tools/audit_repo.py
audit: 0 fail, 0 warn, 8 info
```

**CI note.** The cleanup merge is docs-only; D32's A6 remains RED (run `50524046958` on `fd5535e`,
9/10 — `workflow-scripts (windows-latest)` fails at `bash automation/tests/test-workflow.sh` step 8 on
an as-yet unidentified later assertion). The cleanup merge's own CI shows the same Windows red until
**D33-T0** lands; recorded, not masked.

**Post-merge.** `.worktrees/chore-d32` removed; branch `chore/d32` merged and deleted. D32 +
cleanup-D32 closed. **D33** (workflow ergonomics + remaining Windows `test-workflow.sh` fix) opened as
the next active gate; D30 stays queued behind it.

---

# D33 (closed) — workflow ergonomics + remaining Windows `test-workflow.sh` fix

Owner decision 2026-12-19 ("Queue the workflow improvements as next gate"). The D29–D32 session hit
the same structural workflow mismatches repeatedly; this gate removes them, and finishes the one
Windows CI failure D32 could not diagnose (T0) so `main` returns to 10/10.

## Where this gate starts (measured in the D29–D32 session)

1. **D32 A6 still red (T0).** Run `50524046958` on `fd5535e`: 9/10; `workflow-scripts (windows-latest)`
   step 8 `bash automation/tests/test-workflow.sh` fails; steps 9–11 skipped. The earlier known
   failure (`FAIL  D31 allowUnixSockets override missing or not resolved`, line ~226 in the D31 block)
   is fixed by D32, so this is a **later** assertion in the same script. The architect cannot read the
   log bytes (GitHub redirects to `productionresultssa7.blob.core.windows.net`, proxy denies; check-run
   annotation only says exit code 1). Candidates: the D31 host-resolution tests
   (`test-workflow.sh` ~355-420: `d31_mac_default`/`d31_mac_override`/`d31_mac_context`/`d31_win`/
   `d31_wsl`, `preflight_unix` grep) and the D32 TD-025 block (`cfg_sock_plain`/`cfg_sock_unix` JSON
   strings passed as argv to `node -e`, which MSYS may path-convert). **Diagnose from real output
   first** (owner runs `bash automation/tests/test-workflow.sh` on Windows or pastes the `FAIL ...`
   line); do not guess-fix.
2. **TD-023 — "merge current `main`" vs `denyWrite` on contract files.** WORKFLOW requires implementer
   and cleaner to merge `main` before their final commit/audit; `prepare-worktree-sandbox.py:31-65`
   (`ROLE_DENY_WRITE`) denies writing `docs/engineering/TASKS.md`/`BACKLOG.md` for both. When `main`
   moved those files mid-gate the merge failed (`unable to unlink old ...: Operation not permitted`) →
   role `BLOCKED` → architect synced by hand. Occurrences: cleanup-D28, cleanup-D29, cleanup-D31; the
   D32 implementer worked around it with `git update-index --skip-worktree docs/engineering/TASKS.md`
   and left the on-disk contract stale (**TD-026**, cleared by the architect).
3. **TD-019 — `check-role-scope.sh` counts `main`'s own commits as role edits.** The loop calls
   `check-role-scope.sh <role> <pre-run-head>`; `check-role-scope.sh:58` takes
   `git merge-base "<base>" HEAD`, so a main-side contract commit merged into the branch appears in the
   delta. Hit in D27 and **twice** in D32 (`scope_violation` after `020ea4b` and after remediation
   `6d3e345`), both times `git diff main..HEAD -- docs/engineering/TASKS.md` empty.
4. **Cleanup gate-name dance.** The cleanup auditor writes `Gate: cleanup-<gate>`;
   `merge-gate.sh:69-75` requires the report gate to match TASKS.md's `Gate:`, so the architect renames
   `Gate: D28|D29|D31|D32` → `cleanup-…` before every cleanup merge (and then `gate_control`'s default
   gate id no longer finds the loop state dir). `gate-loop.sh:50-64` already accepts the `cleanup-`
   prefix for `CLEANUP_ANSWERS.md`; `merge-gate.sh` should mirror it.
5. **Roles cannot run the mechanical gate first try.** Bare `make audit/lint/typecheck` fail on the
   read-only `.runtime/cache` (`Could not acquire lock ... Operation not permitted`) so every role
   rediscovers `UV_CACHE_DIR=/tmp/...`; no `tsx`/`typebox`/`typescript` exists locally and the registry
   is denied (auditors fell back to temp copies with stubs); loopback-bind tests and the D31 kernel
   probe cannot run in the role Seatbelt (correctly CI-only, but WORKFLOW never says so).
6. **README status row has no owner with scope.** The preamble above puts "README status row updated in
   it" in the gate commit; `check-role-scope.sh:95-99` names only the auditor as a README writer;
   per-gate A5/A6 lists (D29, D32) exclude `README.md`; in practice the architect wrote every row in
   housekeeping.
7. **Headless approval queue offers `allow | deny` where `allow` is a no-op**
   (`local-sandbox/lib/headless-approvals.ts:8-11`: "The queue answer does not silently grant network
   access"). Five entries in the session, all answered `deny`.
8. **Loop state mixes feature and cleanup runs** (`.runtime/gate-loop/<gate>/` is one dir for both
   phases), which let `gate-watch` deliver an already-triaged `cleanup_result BLOCKED` after a resume.

## D33-T0. Finish the Windows `workflow-scripts` fix

**Confirmed failure (owner ran `bash automation/tests/test-workflow.sh` on Windows, 2026-12-19).**
After `PASS  role-specific sandbox policies`, `PASS  D32 socket suffix predicate portable across
POSIX and Windows paths`, `PASS  kernel-sandbox guard refuses unsandboxed runs and honors explicit
override`, it stops at:

```text
FAIL  sandbox-config unix:// form does not normalize identically to the plain path
Error: Process completed with exit code 1.
```

That is the D32/TD-025 block in `automation/tests/test-workflow.sh` (~lines 358-369): two
`sandbox-config.mjs` runs, `PI_SANDBOX_ALLOW_UNIX_SOCKETS="$tmp/d32-cfg.sock"` (plain) vs
`"unix://$tmp/d32-cfg.sock"` (unix form), compared with `JSON.stringify(a) !== JSON.stringify(b)`
(exit 2) before the suffix checks. **Mechanism (Git Bash/MSYS):** when bash launches native
`node.exe`, MSYS converts a POSIX-looking env value to a Windows path — the plain value
`/tmp/tmp.X/d32-cfg.sock` becomes `C:\Users\…\AppData\Local\Temp\tmp.X\d32-cfg.sock`, while
`unix:///tmp/tmp.X/d32-cfg.sock` is not recognised as a path list and reaches node verbatim, so after
`unix://` is stripped `expandUnixSocketPath()` resolves `/tmp/...` against the current drive
(`D:\tmp\…\d32-cfg.sock`). `sandbox-config.mjs`'s `unix://` strip (TD-025) works; the test's **exact
JSON equality** is what is not Windows-portable. The earlier D31 block and the D32 predicate test both
pass on this run — they are not the problem.

Fix the test, not the assertion's intent: compare what the contract actually promises — both forms
produce a list whose single entry has the `d32-cfg.sock` basename (separator-normalized), neither
entry contains `unix:` — instead of raw path equality across an MSYS conversion boundary (or pin the
env conversion with `MSYS2_ENV_CONV_EXCL`/`MSYS_NO_PATHCONV` for those two invocations if the
implementer prefers exact equality; state the choice). Then confirm
`bash automation/tests/test-workflow.sh` is green on ubuntu-latest, macos-latest **and**
windows-latest; record the diagnosis + the exact `FAIL ...` excerpt above in `AUDIT_ANSWERS.md`. Do not
weaken/skip an assertion, do not drop a CI step. If the real cause needs a file outside A8, stop and
report `BLOCKED` with the excerpt.

## D33-T1. Conductor-side `main` sync (kills the TD-023/TD-026 class)

`automation/workflow/gate-loop.sh` runs as the conductor (outside the role sandbox): before starting
any role step (`run-implementer`, `run-remediate`, `run-auditor`, `run-cleaner`,
`run-cleanup-remediate`, `run-cleanup-auditor`), if `main` is not an ancestor of the worktree HEAD,
run `git -C <workdir> merge main --no-edit -m "Merge branch 'main' into <branch> (conductor sync)"`.
- dirty worktree or a real merge conflict → write `blocked` state + `blocked` event with the git
  output, stop the loop (never resolve conflicts);
- emit one event per sync (e.g. `main_sync`);
- never run for the architect worktree (only the loop's recorded `workdir`);
- `--dry-run` must report the sync it would do without touching the tree.

Tests (`automation/tests/test-workflow.sh`, throwaway repo + fake role runner): main moves a contract
file → loop syncs before the role → the role's tree contains main and the role is not blocked; a
conflicting main commit → loop stops `blocked` with the conflict message; already-contained main → no
extra commit.

## D33-T2. Role delta against `main` (closes TD-019)

`automation/workflow/check-role-scope.sh`: exclude paths whose current blob equals `main`'s blob (the
same rule `merge-gate.sh` uses for post-audit deltas) so a main-side contract commit merged into the
branch is never counted as a role change — while a role edit to the same path is still flagged.
Keep the `ImplementerWrite:` allowance and untracked-file handling. Test: main moves `TASKS.md`, role
merges main → `OK`; role edits `TASKS.md` → flagged.

## D33-T3. `merge-gate.sh` accepts `cleanup-<gate>` for `chore/*` branches

When `TASKS.md Branch:` starts with `chore/`, the effective gate is `cleanup-<Gate:>`: use it for the
report-gate match (`AUDIT_REPORT.md` `Gate: cleanup-<gate>`), the pending-approval query
(`approvals.mjs pending --gate …`), the human-approval check (`merge-check --gate …`) and the printed
`merge-approve` hint. No `Gate:` header rename before cleanup merges. Test in `test-workflow.sh`:
`chore/*` branch + report `Gate: cleanup-D33` + approval bound to `cleanup-D33` → OK while TASKS.md
still says `Gate: D33`; a stale report from another gate still fails.

## D33-T4. Offline deps, writable caches, and the CI-only list

- `Makefile`: `audit`/`lint`/`typecheck` must work first try in a role sandbox — default
  `UV_CACHE_DIR`/`RUFF_CACHE_DIR`/`MYPY_CACHE_DIR` to a writable per-worktree path (e.g.
  `$(CURDIR)/.cache/...`) or fall back when `.runtime/cache` is read-only; keep honouring explicit
  overrides.
- `automation/workflow/worktree.sh`: warm the extension test deps from a shared cache if one exists
  (the set CI installs: `typescript@7.1.2 @types/node@26.6.12 typebox@1.3.27 tsx`) into the worktree's
  `node_modules`, non-fatal and offline-safe like the `.venv` warm (link/copy from
  `.runtime/node-toolchain` or an explicit env cache dir; print the one-time host command that fills
  it). Do not add a standing network allowlist.
- `docs/engineering/WORKFLOW.md`: one short "CI-only verifications" subsection — loopback-bind tests
  (`test-sandbox.ts` proxy suite), the nested-Seatbelt kernel probe, and Windows-only runner behaviour
  are verified by `workflow-scripts` in CI; a role that cannot run them on its host records the named
  skip and the exact error.

## D33-T5. One owner for the README status row

The **architect** owns the README milestone row (written in housekeeping with the gate's merge
record). Align: the preamble sentence above, `check-role-scope.sh` (architect may write `README.md`,
auditor may not), and the role prompts that mention it.

## D33-T6. Riders

- `local-sandbox/lib/headless-approvals.ts`: the queued option that cannot grant anything is renamed
  (e.g. `acknowledge` alongside `deny`) so the architect is not offered a no-op `allow`; keep the
  fail-closed behaviour and the queue schema/`approvals.mjs` compatibility.
- Per-branch loop state: `.runtime/gate-loop/<gate>-<feature|cleanup>` (or an equivalent suffix) so
  feature and cleanup runs do not share `events.jsonl`/`status.json`; keep `gate-supervisor.mjs status`
  / `events` and `gate-watch` working for both phases.

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | Windows failure diagnosed from real output and fixed | the failing `FAIL ...` line quoted in `AUDIT_ANSWERS.md` (this contract's "Confirmed failure" excerpt: `FAIL  sandbox-config unix:// form does not normalize identically to the plain path`); the TD-025 test fixed to be Windows-portable while keeping its intent; no assertion weakened, no block skipped on Windows, no CI step removed; the D31/D32 socket assertions still present and passing locally |
| A2 | Conductor-side `main` sync | T1 implemented in `gate-loop.sh`; `test-workflow.sh` cases: sync-before-role, conflict → `blocked`, already-contained → no-op, `--dry-run` reports without writing; a run in which the loop's own worktree was behind main shows the sync commit in the branch log |
| A3 | Scope delta excludes main-side blobs | T2 implemented in `check-role-scope.sh`; tests: main-side contract commit + role merge → `OK`; role edit of `TASKS.md` → flagged; `ImplementerWrite:` still honoured |
| A4 | Cleanup naming without a header rename | T3 implemented; tests: `chore/*` + `Gate: cleanup-D33` report + `cleanup-D33` approval → OK while TASKS says `Gate: D33`; foreign/stale report → fail; feature-branch behaviour unchanged |
| A5 | Mechanical gate runs first try offline | `make audit/lint/typecheck` succeed in a fresh worktree without env overrides (or with the documented default), `worktree.sh` offline warm is non-fatal and documented, WORKFLOW "CI-only verifications" present |
| A6 | README ownership aligned | preamble + `check-role-scope.sh` + prompts agree (architect owns the row); a scope test covers architect/auditor README handling |
| A7 | Riders | headless approval options updated with a test (`test-sandbox.ts` or `test-workflow.sh`); per-branch loop state implemented with `test-workflow.sh` coverage of feature vs cleanup state dirs |
| A8 | Scope | only `automation/workflow/**`, `automation/tests/{test-workflow.sh,test-sandbox.ts}`, `automation/runtime/**`, `Makefile`, `.pi/extensions/local-sandbox/lib/headless-approvals.ts`, `.pi/prompts/**`, `.pi/roles/**`, `docs/engineering/WORKFLOW.md`, `docs/engineering/AUDIT_ANSWERS.md`; **no** `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `docs/thesis/**`, DOCX, `TASKS.md`/`BACKLOG.md`, CI step removal or warning/shellcheck/ruff/mypy weakening; benchmark stamps remain valid without a re-stamp |
| A9 | Post-merge CI verification | after the merge push, **all 10** GitHub Actions jobs on `main` (ubuntu/macos/**windows** `workflow-scripts` included) conclude success; the architect records the run id/URL in the merge record — this also closes D32's outstanding A6 (any red job = remediation, not a pass) |

**BLOCKED, not FAIL, when:** the Windows runner cannot be reproduced locally (it cannot — the
implementer runs macOS/Linux) and the owner cannot paste the failing line; record the exact limitation
and leave the committed test/CI run as the verifier. Loopback-bind and kernel-probe checks stay
CI-only per T4.

## Evidence format (binding for D33)

```text
claim
file:line
test name
command + output
```

Plus the Windows `FAIL ...` excerpt (A1), and for A2/A3/A4 the `test-workflow.sh` case names and their
output.

## Out of scope (explicit)

- D30 agency work, `feature/d23-settleable-debt`, D26 sampling probe, TD-017, TD-018, TD-019/TD-023
  (closed by T2/T1), TD-022 (`gate-watch.ts:178`), TD-024/TD-025 (done), TD-026 (closed by T1).
- No change to gate verdict semantics, to what counts as PASS/FAIL, or to the merge-authority rules;
  no widening of the sandbox allowlist; no product behaviour, benchmark, thesis or DOCX change.
- Optional follow-up parked as **TD-027** in `BACKLOG.md`: a generic dead-reference check in
  `tools/audit_repo.py` (do not implement it here).

## Definition of done

A1–A9 hold; a role that merges a moved `main` never blocks or false-flags; cleanup merges need no
`Gate:` header rename; `make` works first try offline in a worktree; `test-workflow.sh` passes on all
three OSes; CI on `main` is **10/10 green** after the merge push (run id/URL recorded); the auditor's
PASS is the only thing that closes D33.

---

## D33 acceptance and merge record (architect, Rounds 63–65)

**Auditor verdict.** Round 63 on `d097b89`: **PARTIAL** — A1–A5, A7, A8 PASS; A6 blocked on the
architect-owned `TASKS.md` preamble (README row ownership) which the implementer cannot edit. Architect
reconciled the preamble on `main` (`24826f4`). Round 64 on `7a173b9`: **FAIL** only on the
`--require-main` precondition (`main` had moved to `24826f4`; the conductor-side sync from D33-T1 is
not yet in the running loop's code). Architect synced `main` into the branch (`3b3ce05`), remediation
`0843e3d` → Round 65 at `0843e3df9d8cbec1a3f4a77b771287db2a61b78c`: **PASS**, `Ready for merge: yes`,
`Waiver: none`; branch tip `6be4161` adds only `AUDIT_REPORT.md`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxuscq47-870d`, approved by **human**,
bound to `feature/d33-workflow-ergonomics@6be4161d5049f269a8e147372625411b01023fc6` ("y, and are there
any fixes for the stale replaying notifications?"); `merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `f5dbe877c39ba6c2b2f6a7fe87028066871018ac`
(`--no-ff` of `feature/d33-workflow-ergonomics` into `main`), pushed (`origin/main` `24826f4..f5dbe87`).

```text
$ git rev-parse HEAD^{tree} feature/d33-workflow-ergonomics^{tree}
3ac0b1e3e50907faec445cdd431daf03abe7f227  (merge tree == audited branch tree)
3ac0b1e3e50907faec445cdd431daf03abe7f227
$ git diff --stat 0843e3d..f5dbe87
docs/engineering/AUDIT_REPORT.md | 162 +++++-----  (audit artefact only)
$ .venv/bin/python tools/audit_repo.py
audit: 0 fail, 0 warn, 8 info
```

**What shipped.** `gate-loop.sh` conductor-side `main` sync before each role (`sync_main_before_role`:
no-op/blocked-conflict/`--dry-run`/`main_sync` event); `check-role-scope.sh` excludes paths whose blob
equals `main`'s (TD-019); `merge-gate.sh` derives `effective_gate=cleanup-<Gate:>` for `chore/*`
branches (no `Gate:` rename); `Makefile` writable per-worktree cache defaults + `worktree.sh`
offline-safe node-dep warm + WORKFLOW "CI-only verifications"; README milestone/status row owned by
the architect (preamble + `check-role-scope.sh` + prompts + WORKFLOW); headless approvals emit
`["acknowledge","deny"]`; per-branch loop state dirs; `test-workflow.sh` TD-025 assertion made
Windows-portable (D33-T0) so the Windows job passes. No product/benchmark/DOCX/CI change.

**A9 post-merge CI check (VERIFIED — 10/10).** GitHub Actions run **`50527371115`** on `f5dbe87`
(<https://github.com/xoetek/socius-engine/actions/runs/50527371115>) — **10/10 jobs success**: `lint`,
`unit`, `typecheck`, `shellcheck`, `audit`, `integration`, `concurrency`, and `workflow-scripts` on
`ubuntu-latest`, `macos-latest` and **`windows-latest`**. This also closes D32's outstanding A6.

**Post-merge cleanup.** `feature/d33-workflow-ergonomics` worktree and branch removed; cleanup
worktree `chore-d33` (branch `chore/d33`) created. D23's unmerged branch retained.

---

## cleanup-D33 acceptance and merge record (architect, cleanup Round 66)

**Auditor verdict.** `AUDIT_REPORT.md` Round 66 (`Gate: cleanup-D33`), audited commit
`866456e48eacc60db6f330e64ea7cdf51db0eb46` (cleanup commit `afd6e2a`), branch tip
`e6b374cfc8f86c5241c5f7fcbed3fccef4be1512` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Benchmark: neutral — no re-stamp`, `Waiver: none`. No remediation required.
Branch based at `3334bf4` = current `main`; clean; `contains main=yes`.

**Cleanup scope.** Text/docs only: **TD-028 (done)** — `.pi/agents/impl-docs.md:19` (README row is
architect-owned), `.pi/roles/auditor.md:67-69` (removes the stale "two `FAIL link` entries" claim;
describes the real DOCX checkout-mtime WARN + shallow-clone bench-stamp caveat),
`automation/workflow/merge-gate.sh:114-115` (**comment-only**, executable bytes identical), plus
`docs/engineering/TECH_DEBT.md` (TD-028 done + cleanup-D33 review) and `CLEANUP_ANSWERS.md`
(`Verdict: READY`, `Benchmark: neutral`, `Waiver: none`). No `src/**`, `tests/**`, extensions, CI,
benchmark, thesis or DOCX change; stamps valid, no re-stamp. Architect fixed the one stale phrase
outside cleaner scope (`docs/engineering/BACKLOG.md` "README wording (auditor-owned)" → architect).

**Human approval.** `approvals.mjs merge-approve` record `M-mxusn478-80d1`, approved by **human**,
bound to `cleanup-D33` / `chore/d33@e6b374cfc8f86c5241c5f7fcbed3fccef4be1512` ("y");
`merge-gate.sh --require-human-approval` -> `OK`. **No `Gate:` header rename was needed** — D33-T3's
`effective_gate=cleanup-<Gate:>` for `chore/*` branches worked on the first cleanup merge.

**Merge record (no post-merge audit).** Merge commit `34614824d2aebc16177058b1ebab808ad4eaf22d`
(`--no-ff` of `chore/d33` into `main`), pushed (`origin/main` `3334bf4..3461482`).

```text
$ git rev-parse HEAD^{tree} chore/d33^{tree}
2e52be2ea01da8241f98f390402a99cc981dd498  (merge tree == branch tree)
2e52be2ea01da8241f98f390402a99cc981dd498
$ git diff --stat chore/d33..3461482
(empty — no main-side delta during the cleanup)
$ .venv/bin/python tools/audit_repo.py
audit: 0 fail, 0 warn, 8 info
```

**Post-merge.** `.worktrees/chore-d33` removed; branch `chore/d33` merged and deleted. D33 +
cleanup-D33 closed; **no active gate**. D30 (D23 agency capability) is queued in `BACKLOG.md` for
promotion; TD-029 (gate-watch residuals: re-validate before `sendMessage`, debounce idle, mark seen on
approvals-file change) is a candidate awaiting owner decision.

---

---

# D30 (active) — ship the D23 agency capability (payment channel + settlement + handle parity)

**Owner decision (2026-12-19, restated at promotion):** D23 added and tested the ability that should be
implemented anyway — more agency of agents over the simulation — independent of D23's negative measured
outcome on the prompt arm. D23's own contract closed with A15 `merge nothing`; the capability therefore
ships under its own gate. **D30 makes no claim that the model chooses to pay**, and D23's negative
result stays recorded verbatim.

## Where this gate starts (read from the tree, 2026-12-19)

- **The retained branch is 140 commits behind `main` and must be ported, not merged.**
  `feature/d23-settleable-debt` @ `fd8879f` holds the tested code: `7a46d10` = T1 coin `i_mieszec`,
  T2 settlement predicate + `T10`/`T11`/`T12` + validator guard, T3 single prompt clause; `fd8879f` =
  T3a handle normalisation (A14). The branch also carries D23 **experiment** artefacts
  (`bench/ab_external.py`, `bench/trace_lookup.py` `D23_ARM_DIRS`, `bench/measurement_v2.py` arm
  assembly, `benchmarks/results/external/ab-armB-d23*/**`, `measurement-v2-d23.json`, the blind-review
  sheet) that are **not** part of this gate. The SHAs quoted in the archived D23 record
  (`6a0c2ae`, `b74e063`, `f7b2a19`, `3ca01b5`) are **not resolvable in this clone's history** (the D23
  branch history was rewritten before retention); `7a46d10` + `fd8879f` are the real code commits.
- **Current `main` state (surveyed 2026-12-19, `SRC_SURVEY.md`):** `gatekeeper.strip_handle` strips
  only `a:`/`l:` (`src/socius_engine/orchestrator/gatekeeper.py:44-45`); `to_validated_actions` maps
  `INTERACT_WITH/TAKE` and raises `NotImplementedError` for every other verb (`gatekeeper.py:82-102`);
  `writer.TEMPLATE_BY_KIND` has no `transfer_item`/`settle_debt`
  (`src/socius_engine/graph/writer.py:22-33`); `world/demo_v1.json` has two items (`i_noz`, `i_list`)
  and no `DEPENDS_ON` edge (`world/demo_v1.json:12-40`); `graph/seed.py` materialises only
  `LOCATED_IN`/`KNOWS`; `SYSTEM_PROMPT` (`src/socius_engine/orchestrator/turn.py:105`) declares
  transfers out of scope.
- **Benchmark stamp.** `benchmarks/results/summary.csv` and `ablations/summary.csv` are stamped
  `b15a2d4` with current `src/`; any `src/` change re-triggers `check_bench_artifacts`
  (`tools/audit_repo.py:352-389`), so this gate re-stamps the **deterministic mock** matrix (no
  provider calls).
- **D25 record depends on the fixture.** `tests/unit/test_d25_measurement.py` rebuilds the tracked D25
  table from `world/demo_v1.json` and asserts byte equality with
  `benchmarks/results/measurement-v2.json`; adding a coin changes the D25 effect denominators. The D25
  tests must keep using the **pre-D23 fixture** (D23's `_legacy_world()` pattern), so the recorded
  table is untouched.

## D30-T1. Coin in the world (D23-T1)

- `world/demo_v1.json`: add `i_mieszec` (`name` "mieszek z 20 grzywnami", `kind` `"treasure"`,
  `value` 20, `portable: true`, `owner` `"barris"`) and the edge
  `{ "type": "DEPENDS_ON", "from": "t_seed_debt", "to": "f_seed_debt", "since_tick": 0 }`.
- `src/socius_engine/graph/seed.py`: materialise `DEPENDS_ON` (Task → Fact) from the fixture, and
  close every open `OWNS` edge before re-seeding owned items (`MERGE (a)-[r:OWNS {since_tick: 0}]->(i)`)
  so a re-seed after a payment never leaves two open owners.
- **No new item type, no new field, no new verb.** `INTERACT_WITH/GIVE` is the only payment channel.

## D30-T2. Settlement predicate as an engine fact (D23-T2)

Port the D23 code onto current `main`:

1. `src/socius_engine/domain/settlement.py` (`Debt`, `Payment`, `MONEY_ITEM_KIND = "treasure"`,
   `SETTLEABLE_TASK_STATUSES = {"open","in_progress","blocked"}`, `settle`,
   `resolve_give_recipient`, `payment_for`) + `domain/__init__.py` exports.
2. `src/socius_engine/domain/writes.py`: `WriteActionKind` gains `"settle_debt"` — an internal write
   kind, **not** a new action, verb or decision field.
3. Cypher templates `src/socius_engine/graph/cypher/write/T10_transfer_item.cypher`,
   `T11_settle_debt.cypher`, `T12_task_settled_guard.cypher`, plus the `T5_update_task.cypher`
   comment. `T10` is the only channel that moves an owned item and checks co-location against the
   committed graph; `T11` runs in the same transaction, pays `min(item.value, fact.amount)`, decrements
   `fact.amount` **and** `i.value` (so a returned coin cannot pay twice), maintains the materialised
   `` `MA_DŁUG` `` edge, and closes the `DEPENDS_ON` task when the amount reaches zero, recording the
   actual `UPDATES.from_status`; `T12` is the read-only guard for a model `COMPLETE_TASK`.
4. `src/socius_engine/graph/writer.py`: `transfer_item` → `T10`, `settle_debt` → `T11`;
   `transfer_item` in `_VERSION_GUARDED`, `_LEASE_GUARDED` and `_GUARD_BY_KIND` (`("Item",
   "item_key")`); `requires_settled` defaults to `False` in `_params`; in `_apply`, an `update_task`
   with `requires_settled` runs `T12_task_settled_guard` in the same transaction first and raises
   `Conflict(ErrorCode.E_TASK_ILLEGAL_TRANSITION, ConflictPolicy.REJECT)` when it returns a row — so a
   stale task version still surfaces as `E_STALE_SNAPSHOT`.
5. `src/socius_engine/orchestrator/gatekeeper.py`: `InteractWith(GIVE)` maps to the pair
   `transfer_item` + `settle_debt`; the recipient is resolved deterministically from the committed
   slice (`_give_recipient`: co-located **Agent** nodes sharing the actor's open `LOCATED_IN` target;
   an active unpaid `MA_DŁUG` creditor wins, otherwise the single other co-located agent; ambiguous or
   alone → `TurnRejected(E_REF_UNKNOWN_AGENT)` **before any write**); `CompleteTask` sets
   `requires_settled = (outcome == "SUCCESS")`.
6. A model `COMPLETE_TASK` alone **never** closes a debt-linked task while `f.amount > 0`; no negative
   amount is ever written; the predicate is pure (no clock, randomness, IO or model).

## D30-T3. The one prompt clause (D23-T3)

Replace exactly the `SYSTEM_PROMPT` sentence that declares transfers out of scope with the D23 clause
(`src/socius_engine/orchestrator/turn.py:105`: "trzymane przedmioty możesz przekazać współobecnemu
agentowi akcją INTERACT_WITH z verb GIVE."). `git diff main -- src/socius_engine/orchestrator/turn.py`
shows **exactly one changed line**; `_structured_hint`, its trigger and `context_builder.py` are
byte-identical to `main`.

## D30-T4. Handle-normalisation parity (D23-T3a / A14)

- `gatekeeper.strip_handle` strips `i:` and `t:` as well as `a:`/`l:`.
- `validators.strip_task_key` accepts `t:`; `validators.resolve_handle` accepts `i:`/`t:` (no label
  restriction for items/tasks, matching the renderer's `ITEM i:…` / `TASK t:…`).
- Value-preserving only: no invented value, no optional field, an unknown key is still
  `E_REF_UNKNOWN_NODE` **after** normalisation, unprefixed keys still accepted.
- `src/socius_engine/domain/actions.py` and the `AgentDecision` field set are byte-identical to
  `main`.

## D30-T5. Shipped instrument + test alignment on current `main`

- Port `benchmarks/harness/metrics.py` (the module moved there in `d16f425`; `bench/` does not exist
  on current `main`): `scenario_effects` adds the `settlement` block **only** when the fixture
  declares a Task→debt `DEPENDS_ON`, and `outcome_from_reports` replays settlement through the same
  `socius_engine.domain.settlement` helpers; the legacy path for a pre-D23 world stays **byte-identical**
  to `main`'s output (pin it with a test).
- Port the D23 tests that belong to the capability:
  `tests/unit/test_d23_settlement.py`, `tests/integration/test_d23_settlement.py`, and the
  instrument cases of `tests/unit/test_d23_measurement.py` (the D23-arm assembly / blind-review cases
  may be dropped if `bench/measurement_v2.py` and `bench/trace_lookup.py` stay untouched).
- `tests/unit/test_d25_measurement.py`: pin the pre-D23 fixture (`_legacy_world()` pattern) for the
  recorded arms and the tracked table; **`benchmarks/results/measurement-v2.json` stays
  byte-identical**.
- Align the existing assertions the fixture/prompt change touches: `tests/unit/test_ontology.py`
  (3 items), `tests/integration/test_migrations.py` (Item count 3),
  `tests/unit/test_prompt_fixes.py` (the channel clause replaces the "economics out of scope" test).

## D30-T6. Deterministic mock re-stamp

Run `make bench bench-ablations` on the implementation commit with a **clean** tree
(`dirty=false`) so `benchmarks/results/summary.{csv,json}` and `benchmarks/results/ablations/**` are
stamped with the gate commit. Record `git diff --stat` and confirm only mock `ScriptedInference` ran:
no provider calls, no external arms, no `benchmarks/results/external/**` change, no
`measurement-v2-d23.json`.

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | A payment is expressible and transfers ownership (D23 A1) | integration test: `INTERACT_WITH/GIVE` of `i_mieszec` to a co-located creditor changes the open `OWNS` edge to the creditor in the committed graph |
| A2 | Closure is an engine fact (D23 A2) | integration tests: satisfied predicate → `t_seed_debt` closed by the commit with the actual `UPDATES.from_status`; `COMPLETE_TASK` SUCCESS while `f_seed_debt.amount > 0` → `E_TASK_ILLEGAL_TRANSITION`, state unchanged (existing error path, no new code) |
| A3 | Fact and ownership stay consistent (D23 A3) | integration tests: partial payment decrements `f_seed_debt.amount`; a weapon does not pay; a returned coin cannot pay twice; re-seed leaves exactly one open `OWNS`; no negative amount |
| A4 | Determinism and replayability (D23 A4) | `socius replay --verify-checksums` verifies the settlement trace (integration test); the predicate is pure; the instrument's settlement replay agrees with the committed graph |
| A5 | Contract scope (D23 A5) | no new action type, no new verb, no new decision field: `git diff main -- src/socius_engine/domain/actions.py src/socius_engine/domain/decision.py` empty; the only `src/` surfaces touched are the settlement predicate + its writer/seed/gatekeeper/validators wiring and the T3a handle normalisation; `test_other_verbs_do_not_gain_a_write_path` passes |
| A6 | Handle-normalisation parity (D23 A14) | tests: `i:i_mieszec` and `t:t_seed_debt` resolve through the same path as `a:kael`; an unknown key stays `E_REF_UNKNOWN_NODE` **after** normalisation; unprefixed keys still accepted; decision contract byte-identical to `main` |
| A7 | Prompt scope (D23 A9) | `git diff main -- src/socius_engine/orchestrator/turn.py` shows exactly one changed line (the clause); `_structured_hint`, its trigger and `context_builder.py` byte-identical |
| A8 | D25 record intact | `git diff main -- benchmarks/results/measurement-v2.json` empty; a test pins the legacy `scenario_effects`/`outcome_from_reports` output for the pre-D23 fixture; the settlement/legacy oracle cases of `tests/unit/test_d25_measurement.py` pass. **Pre-existing, excluded:** `test_tracked_table_is_reproducible_and_labels_indistinguishable` fails on untouched `main` too because the tracked artefact records `"generator": "bench/measurement_v2.py"` while the module moved to `benchmarks/harness/measurement_v2.py` in `d16f425` — do **not** edit the tracked artefact for it; record the reproduction on `main` in `AUDIT_ANSWERS.md` |
| A9 | Mechanical gate and stamps | `make audit` 0 fail; ruff check+format; strict mypy; unit/contract/e2e + integration + concurrency green **except** the pre-existing D25 tracked-table generator-string failure (reproduced identically on `main`, named in `AUDIT_ANSWERS.md` with its output); mock summaries re-stamped at the implementation commit (`dirty=false`) with `git diff --stat` recorded; no external-arm, thesis or DOCX change |
| A10 | Negative result preserved | `git diff main -- docs/engineering/archive/TASKS-HISTORY.md` empty (D23 record untouched); `AUDIT_ANSWERS.md` states explicitly that D30 makes no claim that the model pays, and cites the retained D23 pair (`feature/d23-settleable-debt` @ `fd8879f`) as provenance |
| A11 | Scope boundary | only `src/socius_engine/domain/{settlement.py,__init__.py,writes.py}`, `src/socius_engine/graph/{writer.py,seed.py,cypher/write/T10_transfer_item.cypher,T11_settle_debt.cypher,T12_task_settled_guard.cypher,T5_update_task.cypher}`, `src/socius_engine/orchestrator/{gatekeeper.py,turn.py,validators.py}`, `world/demo_v1.json`, `benchmarks/harness/metrics.py`, `tests/**`, `benchmarks/results/summary.{csv,json}`, `benchmarks/results/ablations/**`, `docs/engineering/AUDIT_ANSWERS.md`; **no** `automation/**`, `TASKS.md`/`BACKLOG.md`/`README.md`, `docs/thesis/**`, DOCX, `migrations/**`, `benchmarks/results/external/**`, or cleanup deletions |

**BLOCKED, not FAIL, when:** the integration suite cannot reach Neo4j (record the exact error and name
the CI `integration` job as the verifier); no provider credentials are needed — this gate makes **no**
provider calls.

## Architect triage (D30-R1 BLOCKED, 2026-12-19)

The implementer stopped `BLOCKED` (evidence commit `fa7fcb3`, code `af514b2`): the gate header lacked
the machine-readable write allowance, so the generated sandbox denied `world/demo_v1.json` and
`benchmarks/results` even though A11 lists them, and the approval request could not be queued
(`.runtime/approvals` is outside the worktree `allowWrite`). **Resolved in this contract commit:**

1. `ImplementerWrite: world/demo_v1.json, benchmarks/results` added to the gate header (the sandbox
   is regenerated on the next role launch from main's header; `check-role-scope.sh` reads the same
   line).
2. Path correction: the settlement instrument lives at `benchmarks/harness/metrics.py` (moved in
   `d16f425`), not `bench/metrics.py`; T5 and A11 fixed. Everything else in the port stands
   (`measurement_v2.py`, `trace_lookup.py`, `review_sample.py` untouched).
3. A8/A9 reconciled: the D25 tracked-table generator-string failure is **pre-existing on `main`**
   (recorded since the repo split) and is excluded from the green requirement; `measurement-v2.json`
   must not be edited for it. Record the `main` reproduction in `AUDIT_ANSWERS.md`.
4. The stale `BLOCKED` handoff is preserved in the gate branch history (`fa7fcb3`) and cleared so the
   loop can re-run the implementer on the amended contract.

Still to do (unchanged from the R1 handoff): apply the D30-T1 fixture diff (`i_mieszec` +
`DEPENDS_ON`), re-run the fixture-dependent unit/integration tests, run the D30-T6 mock re-stamp on a
clean tree, and write the `READY_FOR_AUDIT` answers.

## Evidence format (binding for D30)

```text
claim
file:line
test name
command + output
```

Plus the mock re-stamp `git diff --stat`, the `measurement-v2.json` unchanged proof, and the explicit
sentence that the D23 negative result stands and no claim is made that the model pays.

## Out of scope (explicit)

- **D23's experiment record** stays on the retained branch: `bench/ab_external.py`, the
  `bench/measurement_v2.py` / `bench/trace_lookup.py` D23-arm plumbing,
  `benchmarks/results/external/ab-armB-d23*/**`, `measurement-v2-d23.json`, the blind-review sheet —
  and **no new provider arm** (owner decision).
- **The rest of the write/action surface (D35):** `INTERACT_WITH` verbs other than `TAKE`/`GIVE`,
  `promote_fact`/`retract_fact`/`create_task` templates, `T3_assert_fact` parameter binding,
  `memory_proposals`/INV-14, moving inline Cypher out of `repository.py`/`writer.py`.
- **Other backlog items:** D34 (S2 turn identity/`replayed`), D36 (tick/context riders), D37 (CLI
  parity + CLI tests), D26 sampling probe, D21-a repeat-gate recalibration, D22 brevity, D18
  off-stage agents, D24 PDF, TD-029.
- **An economy:** no prices, wages, taxes, second debt or trade negotiation; no `DEPENDS_ON`
  salience/hop-map change (D23 decision 3); no new error codes; no relaxation of `rationale`/hoists.
- No change to `make audit`, the replay contract, gate verdict semantics or the merge-authority rules;
  no cleanup deletion or refactor; no thesis/DOCX change.

## Definition of done

A1–A11 hold; the capability is on the feature branch with tests that fail if it is removed; D23's
negative result is untouched and no claim is made that the model pays; `make audit` 0 fail with the
mock summaries re-stamped; the auditor's PASS is the only thing that closes D30.

---

## D30 acceptance and merge record (architect, Round 67)

**Auditor verdict.** `AUDIT_REPORT.md` Round 67 (`Gate: D30`), audited commit
`a4681aaf8caacc3db0bb120446dafcddda8241b8`, branch tip `95274958e4e178b5be51730241a437c7f39e54e9`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`. A1–A11 all PASS. Branch contained `main`
(`52034fe`); worktree clean.

**What shipped.** The D23 agency capability, ported (not merged) from
`feature/d23-settleable-debt` @ `fd8879f`: coin `i_mieszec` (`treasure`, value 20) + `DEPENDS_ON`
`t_seed_debt→f_seed_debt` in `world/demo_v1.json` with seed materialisation and re-seed `OWNS`
closure; pure `domain/settlement.py`; `T10_transfer_item` + `T11_settle_debt` + `T12_task_settled_guard`
(+ `T5` comment) wired through `writer.py` (`requires_settled` guard → `E_TASK_ILLEGAL_TRANSITION` before
T5) and `gatekeeper.py` (`GIVE → transfer_item + settle_debt`, deterministic `_give_recipient`, no
write on ambiguity); value-preserving `i:`/`t:` handle parity in `gatekeeper.py`/`validators.py`;
the single `SYSTEM_PROMPT` clause (`turn.py:108`); settlement-aware instrument in
`benchmarks/harness/metrics.py` with the pre-D23 legacy path byte-identical; D25 tracked artefact
untouched (`measurement-v2.json` diff empty); D23's negative result preserved verbatim with the
explicit no-payment-claim statement. 27 files changed; no `automation/**`, thesis/DOCX, `migrations/**`,
external arm or `TASKS.md`/`BACKLOG.md`/`README.md` change in the branch.

**Re-stamp.** Mock summaries (`summary.{csv,json}`, `ablations/summary.{csv,json}`) re-stamped at
`a4291c9`, `dirty=False`, `mock`/`scripted-inference`, 30 + 40 rows; no `benchmarks/results/external/**`
change; `git ls-files benchmarks/results/external benchmarks/evidence` = 17 tracked files (unchanged).

**Excluded pre-existing failure (recorded, not fixed).**
`tests/unit/test_d25_measurement.py::test_tracked_table_is_reproducible_and_labels_indistinguishable`
fails on untouched `main` too: the tracked artefact records `"generator": "bench/measurement_v2.py"`
while the module moved to `benchmarks/harness/measurement_v2.py` in `d16f425`. Per A8/A9 the tracked
artefact was **not** edited; the auditor reproduced the same failure on `main`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxuu2cl2-545c`, approved by **human**,
bound to `feature/d30-agency@95274958e4e178b5be51730241a437c7f39e54e9` ("Y");
`merge-gate.sh --require-human-approval feature/d30-agency` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `65791a0416133451d892d07912869af9bf3947ab`
(`--no-ff` of `feature/d30-agency` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d30-agency^{tree}
0bdd1c52c44d80c7222a73c0fdc707ac1662c79d  (merge tree == branch tree)
0bdd1c52c44d80c7222a73c0fdc707ac1662c79d
$ git diff --stat a4681aa..65791a0
docs/engineering/AUDIT_REPORT.md | 275 +++++-----  (audit artefact only)
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
17
$ python3 tools/audit_repo.py
audit: 0 fail, 0 warn, 8 info
```

**Push status (architect sandbox).** `git push origin main` cannot complete from the architect
sandbox: the local-sandbox proxy allowlist is `api.deepseek.com` only, so `github.com` / `api.github.com`
CONNECT is dropped (`curl -m 12 https://github.com` → timeout, no proxy denial entry). The local merge
is final on `main`; the **push must be run on the host** (`git push origin main`, fast-forward
`52034fe..65791a0` + the post-merge records) and the post-merge CI run recorded here when available.

**Post-merge.** `feature/d30-agency` worktree removed and branch deleted; cleanup worktree
`.worktrees/chore-d30` (branch `chore/d30`) created; cleanup-D30 opened. D23's retained branch
`feature/d23-settleable-debt` is untouched.

---

## cleanup-D30 acceptance and merge record (architect, cleanup Round 68)

**Auditor verdict.** `AUDIT_REPORT.md` Round 68 (`Gate: cleanup-cleanup-D30`), audited commit
`ddc54af5485c63559828920d911e8c76d6ad84eb`, branch tip `79ae6c73a3ee90df658c1ae12044aea93f18e322`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`,
`Benchmark: neutral — no re-stamp`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.
Branch based at `2d489df` (current `main`); clean; `contains main=yes`.

**Cleanup scope.** Docs-only: `TECH_DEBT.md` (+TD-030 candidate — `gatekeeper.py:141`
`_current_location` docstring still says "used by the speak template" though D30's `_give_recipient`
also calls it; comment-only, no change applied) and `CLEANUP_ANSWERS.md` (`Verdict: READY`,
`Benchmark: neutral`, `Waiver: none`), plus `AUDIT_REPORT.md`. No `src/**`, `tests/**`,
`benchmarks/**`, `world/**`, `automation/**`, `tools/**`, `Makefile`, `migrations/**`, thesis/DOCX,
`README.md`, `TASKS.md` or `BACKLOG.md` change; no cleanup deletion or refactor.

**Naming note (for the next gate's housekeeping).** `TASKS.md` carried `Gate: cleanup-D30` while
cleanup was open, so `merge-gate`'s `effective_gate=cleanup-<Gate:>` produced the doubled string
`cleanup-cleanup-D30`; cleaner, auditor and approval record all used it consistently and the merge
passed. Keep `Gate: <id>` (e.g. `Gate: D30`) while cleanup is open (as D33 did) so the effective gate
is `cleanup-<id>`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxuuflz9-5a62` (`--gate
cleanup-cleanup-D30`), approved by **human**, bound to `chore/d30@79ae6c73a3ee90df658c1ae12044aea93f18e322`
("y, now you can access github"); `merge-gate.sh --require-human-approval chore/d30` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `182d2076b932284d386cefdef95811ab6240e36e`
(`--no-ff` of `chore/d30` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d30^{tree}
83113605b63f23bcb5e4984d3291e8fd4bad9e4f  (merge tree == branch tree)
83113605b63f23bcb5e4984d3291e8fd4bad9e4f
$ git diff --stat ddc54af..182d207
docs/engineering/AUDIT_REPORT.md | 257 +++++-----  (audit artefact only)
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
17
$ python3 tools/audit_repo.py
audit: 0 fail, 0 warn, 8 info
```

**Push and CI (VERIFIED).** `git push origin main` on the host-capable sandbox: `d369e6e..aac3206`
(publishes the D30 merge `65791a0`, its merge record, the cleanup-D30 merge `182d207` and this
record). GitHub Actions run **`50533279616`**
(<https://github.com/xoetek/socius-engine/actions/runs/50533279616>) on `aac3206` — **10/10 jobs
success**: `audit`, `typecheck`, `unit`, `shellcheck`, `lint`, `concurrency`, `integration`, and
`workflow-scripts` on `ubuntu-latest`, `macos-latest`, **`windows-latest`**. The excluded pre-existing
D25 generator-string test skips in CI (raw traces are gitignored), so the `unit` job is clean.

**Post-merge.** `.worktrees/chore-d30` removed; branch `chore/d30` merged and deleted. D30 +
cleanup-D30 closed; **no active gate**. Parked candidates in `BACKLOG.md`: D34–D37 (source survey
2026-12-19), D26, D21-a, D22, D18, D24; `TECH_DEBT.md` holds TD-030 (candidate) plus the older
candidates.

---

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

---

# D41 (active) — Decision-contract robustness: fix the measured degradation classes

**Owner decision (2026-12-19):** D41 runs **before** the rest of the slide-truth roadmap
(D36 → D35 → D38 → D39 → D37 follow in order after D41). The 2026-12-19 probe on current `main`
(80 ticks, real `deepseek-flash`, 34 turns) degraded **16 turns (47 %)**; 14 of them are model-side
shapes the normaliser can repair value-preservingly (alias keys, a missing action `type`, an invalid
`tone`) and 2 are empty provider responses. This gate fixes those classes and proves the effect with
a fresh recorded provider pair — the first provider arm since D23.

## Where this gate starts (read from the tree, 2026-12-19, `main` @ `8411ca3`)

- **Normalisers today.** `normalise_action_envelope`
  (`src/socius_engine/orchestrator/turn.py:150-230`) drops unknown keys and hoists
  `rationale`/`dialogue` both ways; `_coerce_action_shape` (`turn.py:456-503`) renames wrapper-level
  keys (`type`/`action`/`target`/`utterance`…). The residual classes are **inside** a typed action
  and in `tone`. `_ACTION_FIELDS` (`turn.py:71-78`) is the closed per-action field set.
- **Probe evidence (2026-12-19, `socius run` on `main` @ `cb4467b`, 80 ticks, seed 42, S2 off, real
  `deepseek-flash`, `json_object`, 34 turns, 16 degraded):**
  - `E_SCHEMA_MISSING_FIELD` 5 turns — rejection details
    `Field required [action.SPEAK_TO.dialogue]` ×10, `[action.SPEAK_TO.target_agent_id]` ×6,
    `[action.INTERACT_WITH.target_object_id]` ×3;
  - `E_UNKNOWN_ACTION` 5 turns — `unknown action type None [/action/type]` ×10;
  - `E_SCHEMA_ENUM` 4 turns — `tone` outside `neutral|warm|cold|hostile|pleading` ×6;
  - `E_EMPTY_RESPONSE` 2 turns (ticks 51, 66) — empty after D20-T2's 2×-budget retry.
  - Dropped-key histogram over the 16 degraded turns: `target` 10, `type` 9, `agent` 6, `tick` 6,
    `content` 6, `action.target` 5, `due_tick` 3, `message` 3, `verb` 2, `action.text` 2,
    `action.SPEAK_TO` 2, `action.utterance` 1, `action.target_id` 1, `text` 1.
- **`tone` is not stored in the graph.** It is only carried in the executor's `WorldCommand.payload`
  (`orchestrator/executor.py:92`) and listed in the hint (`turn.py:556`); `SpeakTo.tone` is a
  `Literal[...]` with default `"neutral"` (`domain/actions.py:49`).
- **The recording harness.** `benchmarks/harness/ab_external.py` runs one arm and writes
  `summary.json` + gitignored `trace.jsonl` into `--out`; it requires a `dirty=false` tree, probes
  and records `model_resolved`, and resets/seeds the world itself. Raw traces under
  `benchmarks/results/external/*/*` are gitignored; only `summary.json` is tracked
  (`.gitignore:41-43`). `measurement_v2.py` resolves a fixed arm-name set
  (`trace_lookup.DEFAULT_ARM_DIRS`), so the D41 pair is compared from the two `summary.json` files,
  not from the derived D25 table; do **not** edit the harness.

## D41-T1. Alias renaming inside a typed action (value-preserving)

Extend `normalise_action_envelope` (or an adjacent pure helper in `turn.py`): when `action.type` is a
known action, rename **documented aliases** onto the canonical key before validation, with telemetry
`aliased_key_histogram` (e.g. `"action.target" → "target_agent_id"`):
- `target` / `target_id` → the type's target field: `target_agent_id` (`SPEAK_TO`),
  `target_object_id` (`INTERACT_WITH`), `target_location_id` (`MOVE_TO`), `task_id`
  (`BEGIN_TASK`/`COMPLETE_TASK`);
- inside `SPEAK_TO`: `message` / `text` / `utterance` / `content` → `dialogue`.
Never overwrite a present canonical value; when two aliases for the same canonical key are both
present with different values, leave the payload for the validator (no guessing). Record the rename
in the turn report/trace. Any further alias added must be measured in the fresh arms and pinned by a
test; the list above is the contract minimum.

## D41-T2. Unambiguous action-type inference when `type` is absent

Extend `_coerce_action_shape` so an `action` dict **without** `type` is given a type only when
**exactly one** action shape is determined by the present fields:
- `verb` (with or without an object) ⇒ `INTERACT_WITH`;
- `dialogue` (or a dialogue alias) + a target ⇒ `SPEAK_TO`;
- `task_id` + `outcome` ⇒ `COMPLETE_TASK`; `task_id` alone ⇒ `BEGIN_TASK`;
- `target_location_id` ⇒ `MOVE_TO`;
- no action fields, or `duration_ticks` alone ⇒ `WAIT`.
Two or more shapes match (e.g. `verb` + `target_location_id`) or none match ⇒ **do not guess**: leave
it to validation (`E_UNKNOWN_ACTION` stays, as today). Telemetry `inferred_type_histogram`.

## D41-T3. Single-key action wrapper unwrap

Some responses nest the action under its own type key (`action: {"SPEAK_TO": {…}}`; seen as dropped
`action.SPEAK_TO` ×2 in the probe). When `action` is an object with exactly one key that names a known
action type and the value is an object, lift that value and give it `type` from the key; record it
(`unwrapped_action_wrapper` counter/histogram). Anything else (two keys, unknown key, non-object
value) is left untouched.

## D41-T4. `tone` tolerance (frozen decision: coerce to `"neutral"` + telemetry)

`tone` is presentational only (it never reaches the graph; `executor.py:92` puts it in the command
payload). **Decision:** an unknown `tone` value is coerced to `"neutral"` and counted (`tone_unknown`
in the turn report/trace) rather than failing the turn. The five canonical values stay as-is and are
still advertised in `_structured_hint` (`turn.py:556`); an absent `tone` still defaults to
`"neutral"`. Do not widen the field to free text and do not remove the canonical enum from the hint.

## D41-T5. Empty provider responses — out of scope

D20-T2's single 2×-budget retry stays as it is. Two turns (6 % of turns) were empty after it in the
probe; **no** new retry logic, budget or `MAX_ATTEMPTS` change in this gate.

## D41-T6. Recorded provider pair (first provider arm since D23)

Run the harness twice on clean trees (`dirty=false`), 80 ticks, seed 42, `demo` world, S2 off,
`--capture-rejections`:
1. **Baseline, first, at the branch base before any edit:**
   `uv run python benchmarks/harness/ab_external.py --arm B_d41_base --ticks 80 --seed 42 --capture-rejections --out benchmarks/results/external/ab-armB-d41-base`
2. **Treatment, after the implementation commit:**
   `uv run python benchmarks/harness/ab_external.py --arm B_d41 --ticks 80 --seed 42 --capture-rejections --out benchmarks/results/external/ab-armB-d41`

Credentials come from the worktree `.env` (`LLM_BASE_URL=https://api.deepseek.com`,
`LLM_MODEL_ALIAS=deepseek-flash`, `LLM_API_KEY`, `ALLOW_REMOTE=true`, `LLM_TIMEOUT_MS=60000`,
`TTFT_BUDGET_MS=30000`); a reachable Neo4j on `bolt://localhost:7687` is required (the harness
resets and seeds the world). **Environment note:** Neo4j 5.26 Community has only the `neo4j` and
`system` databases (`CREATE DATABASE` is unsupported), so the worktree `.env`'s per-worktree
`NEO4J_DATABASE` name will not exist — export `NEO4J_DATABASE=neo4j` (and `NEO4J_URI`/`NEO4J_USER`/
`NEO4J_PASSWORD` matching the container you start, e.g.
`docker run -d -p 127.0.0.1:7687:7687 -e NEO4J_AUTH=neo4j/<value from .env> neo4j:5.26-community`)
for the harness runs. That is environment setup, not a scope change; never print or commit
credentials. Commit the two tracked `summary.json`
files; the raw `trace.jsonl` stays gitignored. Record in `AUDIT_ANSWERS.md`: both `commit`, `dirty`,
`model_resolved`, `ticks_completed`, and a side-by-side table of degraded turns, degraded-by-reason
counts and repair-class counts from each `summary.json`.

## D41-T7. Unsupported `INTERACT_WITH` verbs must never abort the run (D36 rider pulled forward)

**Why this is in D41.** The D41-R1 treatment arm aborted at `gatekeeper.py:164`
(`NotImplementedError: write mapping for 'INTERACT_WITH' lands in M5`): the schema and the prompt
allow `OPEN|READ|USE|DESTROY`, only `TAKE`/`GIVE` have a write mapping, and D41-T1/T2 make
previously-invalid `INTERACT_WITH` payloads valid so they reach `to_validated_actions`. The abort is
a pre-existing D36 defect; it blocks D41's own provider evidence, so the rider is pulled into this
gate (and removed from the D36 brief).

**Contract.**
- `SemanticValidator` rejects an `InteractWith` verb outside the supported set (`TAKE`, `GIVE`) as a
  normal validation failure **inside the attempt loop**, with a new error code `E_VERB_UNSUPPORTED`
  (`domain/errors.py`), `json_pointer=/action/verb` and a repair hint naming the supported verbs. The
  turn keeps its normal repair budget: a repair returning `TAKE`/`GIVE` commits; if the verb survives
  all attempts the turn degrades with `fallback_reason=E_VERB_UNSUPPORTED`.
- `gatekeeper.to_validated_actions` replaces the `NotImplementedError` for non-`TAKE`/`GIVE` verbs
  with `TurnRejected(ErrorCode.E_VERB_UNSUPPORTED)` as a defence-in-depth backstop (no model decision
  may raise `NotImplementedError` out of the turn). Share one `SUPPORTED_INTERACT_VERBS` constant
  between validator and gatekeeper; do **not** change the action schema, the verb literal or the
  prompt.
- `writer.py`'s `NotImplementedError` kinds (`promote_fact|retract_fact|create_task`) are **not** in
  scope (no product path emits them; D36/D37 remain).

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | Alias renaming works and never guesses | unit tests per alias (`target`/`target_id` for `SPEAK_TO`/`INTERACT_WITH`/`MOVE_TO`/task kinds; `message`/`text`/`utterance`/`content` inside `SPEAK_TO`), no-overwrite rule, conflicting aliases left to the validator, `aliased_key_histogram` counted; each test fails if reverted |
| A2 | Type inference only when unambiguous | unit tests for each single-shape case accepted with the right `type`; a two-shape payload still fails `E_UNKNOWN_ACTION`; empty/`duration_ticks` ⇒ `WAIT`; `inferred_type_histogram` counted |
| A3 | Wrapper unwrap bounded | unit test `action: {"SPEAK_TO": {...}}` unwrapped and validated; two-key / unknown-key / non-object cases untouched |
| A4 | `tone` tolerance | unit test: unknown tone → `"neutral"` + `tone_unknown`; canonical values pass; absent tone defaults; a non-`SPEAK_TO` action with stray `tone` is still dropped as today |
| A5 | No regression | `ruff check` + `ruff format --check`; strict `mypy`; unit/contract/e2e green (sole failure the pre-existing D25 generator-string test, reproduced on `main`; record the passed count); integration/concurrency green (or BLOCKED with the exact error, CI verifier); `make audit` 0 fail; mock re-stamp only if the mock matrix actually changes (`socius bench` never degrades — record the diff or the zero diff) |
| A6 | Recorded provider pair (both arms complete) | both `summary.json` recorded at `dirty=false` with `ticks_completed=80/80`, `reset_verified=true`, resolved model id, S2 off; **treatment `B_d41` has 0 rejections or degraded turns attributable to the three normalised classes** — no `E_SCHEMA_MISSING_FIELD` on `action.SPEAK_TO.dialogue`/`target_agent_id`/`action.INTERACT_WITH.target_object_id`, no `E_UNKNOWN_ACTION: unknown action type None`, no invalid-`tone` `E_SCHEMA_ENUM`; **multi-attempt (repair) turns ≤ the baseline's 8/25**; the per-class table for both arms and the `E_VERB_UNSUPPORTED` count (`B_d41` only) are in `AUDIT_ANSWERS.md`; if the sample emits none of the three classes the pair records that explicitly and the class fixes rest on A1–A4/A8 (no rate-reduction claim); the single-seed / single-provider caveat is stated (D17 remains parked) |
| A7 | Unsupported `INTERACT_WITH` verbs never abort, and are repairable | unit tests: `OPEN`/`READ`/`USE`/`DESTROY` rejected inside the attempt loop with `E_VERB_UNSUPPORTED`, pointer `/action/verb`, hint naming `TAKE`/`GIVE`; a repair returning `TAKE`/`GIVE` commits; all-attempts-unsupported degrades with `fallback_reason=E_VERB_UNSUPPORTED`; a direct `to_validated_actions(InteractWith(verb="OPEN"))` raises `TurnRejected` (never `NotImplementedError`); the treatment arm completes 80/80 (A6) |
| A8 | The three classes commit through the turn pipeline, not only the helper | a `TurnRunner`/`run_prepared` unit test per class (alias-only `SPEAK_TO`, typeless `INTERACT_WITH`/`SPEAK_TO`, invalid `tone`) with a stub inference returning that payload once: the turn commits on attempt 1 (`degraded=False`, no repair) and records the telemetry counter; each fails if the normaliser is removed |
| A9 | Scope boundary | only `src/socius_engine/orchestrator/turn.py` (normalisers; hint text unchanged), `src/socius_engine/orchestrator/validators.py` + `gatekeeper.py` (D41-T7 guard only), `src/socius_engine/domain/{actions.py,errors.py}` (tone handling / `E_VERB_UNSUPPORTED` only), `src/socius_engine/domain/decision.py` + `orchestrator/tick_engine.py` (telemetry fields only if needed), `tests/**`, `benchmarks/results/external/ab-armB-d41-base/summary.json`, `benchmarks/results/external/ab-armB-d41/summary.json`, optional mock summary re-stamp (`benchmarks/results/summary.{csv,json}`, `benchmarks/results/ablations/**`), `docs/engineering/AUDIT_ANSWERS.md`; **no** prompt/hint text change, no action type/verb added or removed, no change to `E_REF_UNKNOWN_NODE`/object-existence checks, no `MAX_ATTEMPTS`/budget/retry change, no provider/model change, no harness code change (`benchmarks/harness/**`), no `automation/**`, no `README.md`/`TASKS.md`/`BACKLOG.md` |

**BLOCKED, not FAIL, when:** the provider or the graph is unreachable from the role sandbox (record
the exact error and do not edit code around it); no repo secret is ever printed or committed. If only
one arm can complete, stop BLOCKED with the recorded evidence rather than asserting a comparison.

## Evidence format (binding for D41)

```text
claim
file:line
test name
command + output
```

Plus the two arm summaries (commit, dirty, model_resolved, ticks), the per-class degraded table and
the explicit note that the pair is a single-seed sample, not a distribution claim.

## Out of scope (explicit)

- The slide-truth roadmap remainder — **D36** (knowledge isolation + tick riders; the
  unsupported-`INTERACT_WITH`-verb guard is pulled forward into D41-T7 and is no longer part of D36),
  **D35** (subjective
  memory), **D38** (relations + S2 dispatch), **D39** (traits/needs), **D37** (CLI/batching/test gaps)
  — promoted one at a time after D41.
- Prompt rewrite (`SYSTEM_PROMPT`, `_structured_hint`, the D20 repair message stay byte-identical);
  no `json_schema`/strict-mode switch; no second provider or seed.
- Empty-response retry/budget changes (D41-T5); no synonym table beyond the measured aliases in
  T1/T3.
- Cleanup/dead-code work (TD-031 etc. stay in `TECH_DEBT.md`); no thesis/DOCX change.

## Architect triage (D41-R1 BLOCKED, 2026-12-19)

The implementer stopped `BLOCKED` (evidence commit `6b256a6`, implementation `af10044`, baseline arm
recorded `5fd292a`): D41-T1–T4, tests, lint/mypy, integration/concurrency (68 passed via the
out-of-repo loopback shim) and the mock re-stamp are complete; the `B_d41` treatment arm aborted at
tick 16 with `NotImplementedError: write mapping for 'INTERACT_WITH' lands in M5` at
`gatekeeper.py:164` (no `summary.json`), and the approval-queue request could not be written from the
role sandbox (`EPERM` on `.runtime/approvals/D41.jsonl` — recorded in `AUDIT_ANSWERS.md`).

**Decision: expand D41 scope minimally to pull the D36 unsupported-verb rider forward (D41-T7) and
rerun the treatment arm.** Reasons: (1) the guard is required for D41's own provider evidence — a
rerun without it is a coin flip because the model demonstrably emits non-`TAKE`/`GIVE`
`INTERACT_WITH` verbs; (2) an allowed model action aborting the tick/run is a real product defect and
the D36 brief already schedules exactly this fix ("unsupported `INTERACT_WITH` verbs degrade to a
validation rejection instead of aborting the tick"); (3) the change is one bounded guard + one error
code + tests, not a redesign. It is removed from the D36 brief so the two gates do not double-work.

**A6 reconciled against the completed baseline (`B_d41_base`, `6a83139`, `dirty=false`, 80/80,
`DeepSeek-V4.1-Flash`):** 25 turns, 24 committed, 1 degraded (`E_TASK_ILLEGAL_TRANSITION`, the
settlement guard), 8 multi-attempt turns (3 `E_SCHEMA_TYPE` on
`memory_proposals.0.evidence_event_id` invalid UUID, 4 `E_TRUNCATED`, 1 empty-response retry), **zero
occurrences of the three normalised classes**. "Strictly fewer degraded turns than the baseline" is
therefore variance-sensitive (the baseline's one degraded turn is a non-normalisable class), so A6 now
requires the treatment to have zero rejections/degraded turns of the three normalised classes and a
multi-attempt count not worse than the baseline's, with the class-zero and turn-pipeline proofs
resting on A1–A4/A8; no rate-reduction claim is made if the sample emits none of the classes.

**Still to do from the R1 handoff:** add D41-T7 + its unit tests (+ the A8 turn-pipeline tests);
rerun `B_d41` on the clean implementation commit and commit the tracked `summary.json`; verify
A1–A9; rewrite `AUDIT_ANSWERS.md` (`READY_FOR_AUDIT`). The stale `BLOCKED` handoff stays in the
branch history (`6b256a6`).

## Definition of done

A1–A9 hold; the normaliser changes are test-pinned and the provider pair shows the measured classes
zeroed in the treatment with fewer degraded turns; `make audit` 0 fail; the auditor's PASS is the only
thing that closes D41.

---

## D41 acceptance and merge record (architect, Round 71)

**Auditor verdict.** `AUDIT_REPORT.md` Round 71 (`Gate: D41`), audited commit
`1d7d59d4273bb6fe50627d7aace8072ca0c8e3cb`, branch tip `eb12b2323f9a18995b99b6d1cc290db8fce5e5a9`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`. Branch based on contract commit `cb57dc9`; clean;
`contains main=no` by exactly one main-side workflow commit (see merge record).

**What shipped.** Decision-contract robustness: `_rename_action_aliases` (`orchestrator/turn.py:214`)
renames alias keys value-preservingly (never guesses, skips a present canonical key, records
`action.<alias>-><canonical>`); `_infer_action_type` (`turn.py:117-165`) infers a missing `type` only
when exactly one shape matches and keeps `E_UNKNOWN_ACTION` otherwise; the single-key action wrapper
is unwrapped only for one known action key whose value is an object (`turn.py:593-605`); unknown
`SPEAK_TO.tone` coerces to `neutral` (`turn.py:313-322`) with `tone_unknown` telemetry; the D41-T7
guard pulls the D36 unsupported-`INTERACT_WITH`-verb fix forward — shared
`SUPPORTED_INTERACT_VERBS = {TAKE, GIVE}` (`orchestrator/validators.py:73`, `gatekeeper.py:113-116`)
and new error `E_VERB_UNSUPPORTED` (`domain/errors.py:60`) raised inside the attempt loop. Telemetry
fields are diagnostics-only and excluded from `deterministic_digest()` (`domain/decision.py:349-361`).
Fresh recorded provider pair `B_d41_base` (`6a83139`) vs `B_d41` (`7b50ab3`), both 80/80 ticks,
`dirty=false`, `DeepSeek-V4.1-Flash`: treatment has **zero** rejections of the three normalised
classes, `E_VERB_UNSUPPORTED = 2` handled without abort, multi-attempt turns `7 <= 8` baseline. No
rate-reduction claim is made: neither arm emitted the three classes (recorded in `AUDIT_ANSWERS.md`
§A6), so the class proof rests on A1–A4/A8. Tests: `tests/unit/test_d41_decision_contract.py`
(26 tests); mock summaries re-stamped at `7b50ab3` with zero behavioural diff (30 + 40 rows).

**Human approval.** `approvals.mjs merge-approve` record `M-mxuz5y1v-4048`, approved by **human**,
bound to `feature/d41-decision-contract@eb12b2323f9a18995b99b6d1cc290db8fce5e5a9`
("explicit human approval (owner: commit main-side workflow edits, then merge)");
`merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `e3b646e` (`--no-ff` of
`feature/d41-decision-contract` into `main`).

```text
$ git rev-parse e3b646e^{tree} feature/d41-decision-contract^{tree}
6836753394499796b19a039e2b31854c504db130  (merge tree)
a189e19ec27929ab74d9bf6db8fd95395bb3412c  (branch tree — NOT equal by design)
$ git diff --name-only feature/d41-decision-contract e3b646e
.gitignore                    # main-side owner edit 0ed6a23 (ignore jarvis/)
automation/workflow/role.sh   # main-side owner edit 51c39d9 (architect personality injection)
$ git diff --name-only 1d7d59d eb12b23
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
19
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

The merge tree differs from the branch tree **only** by two main-side workflow commits (`0ed6a23`
`.gitignore`, `51c39d9` `automation/workflow/role.sh`); the `.pi/roles/architect.md` change in
`0ed6a23` cancels out with its local revert in `51c39d9`. No `src/**`, `tests/**`, `benchmarks/**`
delta vs the audited branch. `make audit` is 0 fail 0 warn on the merged tree.

**Push (VERIFIED).** `git push origin main`: `cb57dc9..e3b646e`. **Post-merge CI: pending
verification** — the architect sandbox allowlists only `api.deepseek.com`, so the GitHub Actions run
on `e3b646e` could not be read here; the next host-capable session records the run id and job count
(previous green baseline: run `50533279616`, 10/10 on `aac3206`).

**Post-merge.** `.worktrees/d41-decision-contract` removed; branch
`feature/d41-decision-contract` merged and deleted; `.worktrees/chore-d41` (branch `chore/d41`)
created; **cleanup-D41 opened**. D41 closed; the next roadmap gate **D36** (knowledge isolation and
tick correctness) stays parked in `BACKLOG.md` until promoted.

---

## cleanup-D41 acceptance and merge record (architect, cleanup Round 72)

**Auditor verdict.** `AUDIT_REPORT.md` Round 72 (`Gate: cleanup-D41`), audited commit
`6ce3b104cc5a483404ef0bfd41c75442cdc74784`, branch tip `5a85fde87fb4903f06bb2302705adb57a761ac9a`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`,
`Benchmark: neutral — no re-stamp`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.
Branch based at `7f0938f`; clean; `contains main=yes` at audit start (`main` later advanced by the
architect's one-line `Lifecycle: cleanup-audit` commit `d552afb`).

**Cleanup scope.** Docs-only: `TECH_DEBT.md` (+**TD-032** `tests/unit/test_d41_decision_contract.py:1-11`
module header names only A1–A4 and omits T7/A8; +**TD-033** `orchestrator/gatekeeper.py:169-171` final
`raise NotImplementedError(...)` now unreachable after D41-T7; both `candidate`, register-only, no
source edit) and `CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`, `Waiver: none`), plus
`AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `automation/**`, `tools/**`,
`Makefile`, `migrations/**`, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md` change; no cleanup
deletion or refactor. The auditor verified both findings and all nine D41 symbols as referenced;
non-blocking note: TD-032's cited line refs are off by one (`:570,699` vs actual `:571,700`).

**Human approval.** `approvals.mjs merge-approve` record `M-mxuzaxv8-2081` (`--gate cleanup-D41`),
approved by **human**, bound to `chore/d41@5a85fde87fb4903f06bb2302705adb57a761ac9a`
("explicit human approval (chat: y)"); `merge-gate.sh --require-human-approval chore/d41` -> `OK`.
(A first record, `M-mxuzawgn-a100`, was made without `--gate` and landed under `D41`; the effective
gate for a `chore/*` branch is `cleanup-D41` and `M-mxuzaxv8-2081` is the authorizing record.)

**Merge record (no post-merge audit).** Merge commit `06bdf2ed63fec592f35f39750853e29932f14044`
(`--no-ff` of `chore/d41` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d41^{tree}
33898340ac017cc630a7d450f48d49a93864707b  (merge tree)
a81be3f403bf8eef79862ad08429e85c808367a0  (branch tree — differs by the main-side Lifecycle line only)
$ git diff --name-only chore/d41 HEAD
docs/engineering/TASKS.md  (main-side Lifecycle: cleanup-audit commit d552afb)
$ git diff --name-only 6ce3b10 5a85fde
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
19
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `d552afb..06bdf2e`. **Post-merge CI: pending
verification** (sandbox cannot read GitHub Actions; previous green baseline run `50533279616`, 10/10
on `aac3206`). The D41 feature merge `e3b646e` CI run is likewise still unverified.

**Post-merge.** `.worktrees/chore-d41` removed; branch `chore/d41` merged and deleted. **No active
gate.** Next roadmap gate **D36** (knowledge isolation and tick correctness) stays parked in
`BACKLOG.md` until promoted; its brief shrinks because D41-T7 pulled the unsupported-`INTERACT_WITH`
verb guard forward.

---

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

## Where this gate starts (read from the tree, 2026-12-19, `main` @ `a4780e8`, survey in [`SRC_SURVEY.md`](../SRC_SURVEY.md))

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

---

# D35 (active) — Subjective memory: belief/perception write surface and witness-scoped speech

**Owner decisions (2026-12-19):** D35 is slide-truth roadmap position 3 (Slajd 1.3 — "subiektywna
pamięć: fakty kontra przekonania; agenci mogą się mylić, kłamać i przekazywać plotki"). Four decisions
bound this gate: **(A1)** `memory_proposals` maps **only** `KNOWS_ABOUT` to a belief write; the other
four declared predicates (`FEELS_ABOUT|OWNS|WITNESSED|AT_LOCATION`) are **explicitly refused** with a
typed error code, never silently dropped; **(B1)** `evidence_event_id` accepts a **graph key** (`f_…`/
`e_…`) validated against the snapshot (the D41 provider arms recorded `UUID` rejections on exactly this
field), not a `UUID`; **(C1)** `assert_fact` is **explicitly rejected** — S1 writes beliefs and speech
Events, objective `Fact` nodes stay system/world truth; **(D1)** `T2_speak` records the co-located
witnesses deterministically and the Event gate in `ego_vis_d{1,2,3}` is tightened to
participants/perceivers **in the same change** (a `PUBLIC` speech Event must not become world-readable
when witness edges appear).

## Where this gate starts (read from the tree, 2026-12-19, `main` @ `1c5cb86`, survey in [`SRC_SURVEY.md`](../SRC_SURVEY.md))

- **`memory_proposals` is in the S1 schema and silently dropped.** It appears in the decision schema
  (`orchestrator/turn.py:815`), is validated (`domain/decision.py:240,249-258`) and token-scanned
  (`orchestrator/validators.py:109-112,262`) — and `orchestrator/gatekeeper.py:80-171`
  `to_validated_actions` has **no branch** for it and never raises: a proposal is neither written,
  refused nor counted. `MemoryProposal.kind` (`domain/actions.py:94-98`) is `BELIEF|OBSERVATION` (S1)
  and `TRUTH_FACT` (refused for S1 at `decision.py:252-255`, for S2 at `synthesizer.py:82-83`);
  `predicate` (`actions.py:105`) allows `KNOWS_ABOUT|FEELS_ABOUT|OWNS|WITNESSED|AT_LOCATION` of which
  only `KNOWS_ABOUT` has an edge type; `evidence_event_id` is typed `UUID | None` (`actions.py:109`).
- **Recorded provider failures on that field.** `benchmarks/results/external/ab-armB-d41/summary.json:122`
  (×2) and `ab-armB-d41-base/summary.json:104` (×3): `Input should be a valid UUID …
  [memory_proposals.0.evidence_event_id]` — the model sends graph keys.
- **Belief edges are seed-only.** `KNOWS_ABOUT` is created only by `graph/seed.py:414-430`
  (`learned_tick=0`, `stance='believe'`); `PERCEIVED` is created nowhere in `src/`. So `C11`/`C13`
  (`graph/cypher/checks/C11_knowledge_temporal.cypher:3-4`, `C13_belief_integrity.cypher:2-3`) and
  `INV-09`/`INV-14` (`domain/invariants.py:71-76,101-106`) are exercised only by seed data today.
- **After D36 the renderer is ready and fail-closed.** `context_builder.py:190-237` `_admission_map`
  classifies every node; edges are filtered to authorised endpoints (`:105-108`); `_prov` emits
  `vis=|src=|t=|learn=|via=` (`:313-339`). Note: `PUBLIC` is admitted at `:227-229` before the belief
  branch, so a belief about a `PUBLIC` fact renders as `PRAWDA`/`via=PUBLIC` — that precedence is
  **kept** in D35 (a public fact is public knowledge; `PRZEKONANIA` is for non-public belief-material).
- **No witness scoping.** `graph/cypher/write/T2_speak.cypher:7` writes `visibility='PUBLIC'`;
  participants at `:10-13` are speaker + the single named target (`gatekeeper.py:95-105` passes
  exactly one); no `OCCURRED_AT`, no `PERCEIVED`/`PARTICIPATED_IN{role:'witness'}` for co-located
  listeners. `recent_events.cypher:2-5` is participant-scoped, while `context_builder.build` also
  merges Event nodes from the slice (`:137-150`) — and the Event gate in `ego_vis_d{1,2,3}`
  (`ego_vis_d1.cypher:25-26`) admits a `PUBLIC` Event via `visibility IN $allowed_visibility`, so a
  witness edge without tightening that gate would widen speech to the whole ego graph.
- **`assert_fact` is registered-but-broken.** In `domain/writes.py:26`, `writer.py:36`
  (`TEMPLATE_BY_KIND`) and `:62` (`_LEASE_GUARDED`), but no gatekeeper producer, no
  `_VERSION_GUARDED`/`_GUARD_BY_KIND` entry, and `writer.py:238-272` `_params` binds **none** of
  `T3_assert_fact.cypher`'s ~17 required parameters (`ParameterMissing`); `T3` also violates **C12**
  (its Event has no `visibility`, `T3_assert_fact.cypher:20-23`) and creates no
  `Contradiction`/`CONFLICTS_WITH` (**INV-15**; `invariants.py:107-112` describes code that does not
  exist). `promote_fact`/`retract_fact`/`create_task` are declared with no template (`writer.py:208-212`
  raises `NotImplementedError`).
- **S2 post-D36** retrieves `allowed_visibility=("PUBLIC",)`, `group_keys=()`, no evidence backfill
  (`synthesizer.py:191-223`) and still collapses every allowed kind to `ValidatedAction(kind="reflect")`
  (`:334-336`) — unchanged by this gate.
- **New-write-kind blast radius:** `domain/writes.py:23-38`, `writer.py:30-75,238-272`,
  `gatekeeper.to_validated_actions`/`validated_actions_for`. An unknown kind raises
  `NotImplementedError` (`writer.py:208-212`), **not `TurnRejected`** — a mapping gap would abort a
  turn/run.

## D35-T1. `memory_proposals` becomes a real belief write (owner decisions A1, B1)

- `orchestrator/gatekeeper.py` `to_validated_actions` must map each `memory_proposals` entry of
  `kind in {BELIEF, OBSERVATION}` with `predicate == "KNOWS_ABOUT"` to a `ValidatedAction` that `Writer`
  commits through a **new static template** (e.g. `graph/cypher/write/T13_knows_about.cypher`,
  registered in `graph/queries.py` + `TEMPLATE_BY_KIND`): a `(agent)-[KNOWS_ABOUT]->(target)` edge with
  `learned_tick=$tick`, `source`, `confidence`, `stance`, `valid_from_tick`, `version=1`, MERGE on the
  pair (re-assert idempotent). No Fact/Event is created by this template (belief write only).
- **Explicit refusal, never a drop** (A1): any proposal whose predicate is not `KNOWS_ABOUT`, whose
  `kind` is not `BELIEF`/`OBSERVATION`, or whose target is not in the agent's snapshot is refused with a
  typed `TurnRejected(ErrorCode.…)` — the run continues (attempt loop), the refusal is visible in the
  report/telemetry. `TRUTH_FACT` stays refused (S1 and S2).
- `evidence_event_id` (B1) accepts a **graph key string** validated against the snapshot (Event/Fact
  in `ctx`); unknown or absent ids are refused, not dropped. Update `domain/actions.py:109` and the
  schema hint/test accordingly; add a unit test for the exact D41 rejection payload shape (`f_…` key
  accepted, `not-a-uuid` naming an unknown key refused).
- Tests: a proposal writes a `KNOWS_ABOUT` edge with `learned_tick = tick` (integration, real Neo4j);
  an unmapped predicate / unknown target / `TRUTH_FACT` is refused with the error code and does **not**
  write; re-proposing is idempotent; `tests/unit/test_d23_settlement.py:265-278` (pinned
  `AgentDecision.model_fields`) stays green or is updated deliberately.

## D35-T2. Witness-scoped speech (owner decision D1)

- `graph/cypher/write/T2_speak.cypher`: a committed `SPEAK_TO` records the **witnesses**
  deterministically — speaker, named target, and every agent with an open `LOCATED_IN` edge to the
  speaker's location at `$tick` (excluding the speaker/target duplicates) get
  `PARTICIPATED_IN` (role `witness` where the template supports a role, otherwise documented) or
  `PERCEIVED` — pick one edge type and state it in `AUDIT_ANSWERS.md`.
- **Tighten the Event gate in the same change:** in `graph/cypher/read/ego_vis_d{1,2,3}.cypher` an
  Event is admitted only to participants/perceivers (`EXISTS { MATCH (root)-[:PARTICIPATED_IN|PERCEIVED]->(n) }`)
  — drop plain `visibility IN $allowed_visibility` for `:Event`. `recent_events.cypher` stays
  participant-scoped.
- Tests (integration, real Neo4j): A speaks to B in a location with C present and D absent → B and C
  retrieve the utterance and render it in `ZDARZENIA`; **D cannot**; a non-witness in the same ego
  graph cannot reach the Event; moving away/back does not retroactively add or remove witnesses.

## D35-T3. `assert_fact` is explicitly rejected (owner decision C1)

- Remove `assert_fact` from the producer surface or guard it with a typed
  `TurnRejected(ErrorCode.E_UNSUPPORTED_KIND)` (choose one and state it) — a `ValidatedAction(kind=
  "assert_fact")` must never reach `writer._params` and raise `ParameterMissing`. Delete
  `T3_assert_fact.cypher` or keep it pinned by a test that nothing reaches it; reconcile
  `domain/invariants.py:32,110` and the stale `gatekeeper.py:8-9,169-171` / `writer.py:209-211`
  docstrings with what the tree does. Residual `NotImplementedError` escapes in
  `writer.py:208-212` / `gatekeeper.py:169-171` become typed rejections where reachable.
- Tests: a decision carrying `assert_fact` is refused with the typed code and the run continues; no
  `Fact` node with `origin='llm_claim'` can be created through the product path.

## D35-T4. Belief write is visible to the asking agent (renderer end-to-end)

- After an agent commits a `KNOWS_ABOUT` belief (T1), the next turn's rendered prompt shows the target
  under `PRZEKONANIA` with `learn=<tick>|via=KNOWS_ABOUT` (per D36-T2's provenance); a `PUBLIC` fact
  still renders as `PRAWDA`/`via=PUBLIC` (the D36 precedence is kept, documented).
- Test: a two-turn integration test through `TurnRunner` (stub inference) asserts the rendered prompt
  line after the belief commit; a revert test fails if the write or the renderer link is removed.

## D35-T5. No regression, scope boundary, mock re-stamp

- `ruff check .`, `ruff format --check .`, `mypy --strict src/socius_engine/{domain,graph,orchestrator,inference}` clean;
  unit/contract/e2e green except the known pre-existing D25 generator-string failure; integration+
  concurrency green against real Neo4j 5.26 (74+); `make audit` 0 fail.
- Mock summaries re-stamped if prompt content changes (`dirty=False`, diff shown: commit/wall plus the
  intended fields only). **No provider arm** — no model-behaviour claim.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` must answer **A1–A9** with `file:line` + test name + command and
output: **A1** T1 belief write (edge committed, idempotent, `learned_tick`), **A2** T1 refusals
(unmapped predicate, unknown target, `TRUTH_FACT`) and `evidence_event_id` graph-key contract (B1),
**A3** T2 witness scoping (witness sees, non-witness does not) + the tightened Event gate,
**A4** T3 `assert_fact` typed refusal and docstring/invariant reconciliation, **A5** T4 prompt
rendering after a belief commit, **A6** no regression (lint/format/mypy, unit/contract/e2e,
integration/concurrency, `make audit`), **A7** scope boundary (only
`domain/{actions,errors,writes,invariants}.py`, `orchestrator/{gatekeeper,validators,turn}.py`,
`graph/writer.py`, `graph/queries.py`, `graph/cypher/{write,read}/**`, `tests/**`,
`benchmarks/results` re-stamp if needed, `docs/engineering/AUDIT_ANSWERS.md`; no `automation/**`,
`world/**`, `benchmarks/harness/**`, `TASKS.md`, `BACKLOG.md`, `README.md` edit), **A8** determinism
(`tests/e2e/test_determinism.py` + byte-identical re-render), **A9** mock re-stamp diff (or explicit
statement that no prompt content changed).

## Out of scope

- **D38** relationship dynamics / S2 kind dispatch; **D39** traits/needs/mood/energy; **D37** CLI/batching
  parity.
- **D36-a** (committed `SPEAK` re-entering the event queue), **D36-b** (tick-plumbing riders),
  **D41-a** (`turn.py` follow-ups).
- `FEELS_ABOUT`/`OWNS`/`WITNESSED`/`AT_LOCATION` edge modelling (they are refused, not built);
  `Contradiction`/`CONFLICTS_WITH` (INV-15) modelling beyond the docstring reconciliation in T3;
  `promote_fact`/`retract_fact`/`create_task`; `SECRET` visibility semantics; S2 kind dispatch.
- No provider run; no new benchmark claim; no new agent action type.

## Definition of done

A1–A9 hold; every task has a test that fails if the fix is removed; a `memory_proposals` entry writes
a real `KNOWS_ABOUT` edge with `learned_tick` or is refused with a typed error; `evidence_event_id`
accepts graph keys; witness-scoped speech keeps a non-witness out of the utterance; `assert_fact` is
refused with a typed error and never reaches `writer._params`; `make audit` 0 fail; the auditor's PASS
is the only thing that closes D35.

---

## D35 acceptance and merge record (architect, Round 75)

**Auditor verdict.** `AUDIT_REPORT.md` Round 75 (`Gate: D35`), audited commit
`7d7497c48ea5668c11c799ef3f0b104b58366d0b`, branch tip `0941dda78bda0bea543d95a4dbdbdaa785bcd16f`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`. Branch based on `f7d1d2e`; clean; `contains main=yes`.

**What shipped.** Subjective memory: belief writes and witness-scoped speech.
- **T1 `memory_proposals` → belief write (A1)** — `orchestrator/gatekeeper.py:86-112` maps
  `BELIEF`/`OBSERVATION` + `predicate == "KNOWS_ABOUT"` to `ValidatedAction(kind="knows_about")` in
  proposal order, committed through the new `graph/cypher/write/T13_knows_about.cypher`
  (`learned_tick=$tick`, `source`, `confidence`, `stance`, MERGE-idempotent, no Fact/Event).
  `orchestrator/validators.py:44-102` `memory_proposal_rejection` returns typed error codes for
  `TRUTH_FACT` and unmapped predicates / unknown targets — refusals are visible, never silent drops.
- **T1 evidence key (B1)** — `domain/actions.py:109` types `evidence_event_id: NonEmpty | None`; an
  Event/Fact graph key validated against the snapshot is accepted, unknown ids refused. The D41
  rejection payload shape (`f_…` key) is pinned by a unit test.
- **T2 witness-scoped speech (D1)** — `T2_speak.cypher:1-38` records the actor, listener(s) and
  tick-valid co-located witnesses (`PARTICIPATED_IN {role:'witness'}`, the recorded decision);
  `ego_vis_d{1,2,3}.cypher` tightened in the same change so an Event is admitted only to
  participants/perceivers. A non-witness cannot retrieve the utterance (integration, real Neo4j).
- **T3 `assert_fact` typed refusal (C1)** — kept in `WriteActionKind`, removed from the producer and
  template surface; `T3_assert_fact.cypher` deleted; `graph/writer.py:31-43,59-67` has no
  `assert_fact` template; a `assert_fact` action is refused typed before `_params`; stale docstrings
  and `domain/invariants.py` reconciled.
- **T4 belief visible to the asking agent** — `ContextBuilder._admission_map` keeps the D36 PUBLIC
  precedence (`context_builder.py:227-229` before belief `:233-236`); `_prov` emits `learn=`/`via=`
  (`:313-339`); the next prompt renders the belief under `PRZEKONANIA`. End-to-end integration test
  `tests/integration/test_d35_memory.py:463-466` asserts byte-identical re-render + equal `prompt_hash`.

Source files: `domain/{actions,errors,invariants,writes}.py`, `orchestrator/{gatekeeper,validators,turn}.py`,
`graph/writer.py`, `graph/cypher/read/ego_vis_d{1,2,3}.cypher`, `graph/cypher/write/T13_knows_about.cypher`
(new), `T2_speak.cypher`, `T3_assert_fact.cypher` (deleted). Tests added: `tests/unit/test_d35_memory.py`,
`tests/unit/test_d35_graph.py`, `tests/integration/test_d35_memory.py`, `tests/integration/test_d35_witness.py`,
plus `tests/unit/test_decision.py`, `tests/unit/test_queries.py`. unit/contract/e2e `450 passed, 1 failed`
(the known pre-existing D25 generator-string failure); integration+concurrency `86 passed` against real
Neo4j 5.26; ruff/format/`mypy --strict` clean. Mock re-stamp at `d7b4ff2` (`dirty=False`): 30 + 40 rows,
only `commit`, `wall_s` and `context_tokens_mean/max` on graphrag rows changed. **No provider arm.**

**Human approval.** `approvals.mjs merge-approve` record `M-mxv1qx3u-9606` (`--gate D35`), approved by
**human** under the **standing owner delegation of 2026-12-19** ("merge the roadmap gates
autonomously"), bound to
`feature/d35-subjective-memory@0941dda78bda0bea543d95a4dbdbdaa785bcd16f`;
`merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `cf399364a9e60d0df92322a3e6a37533f0e5f500`
(`--no-ff` of `feature/d35-subjective-memory` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d35-subjective-memory^{tree}
6104f8c33a6c7efda93a52a579fb810a58deb3c4  (merge tree == branch tree)
6104f8c33a6c7efda93a52a579fb810a58deb3c4
$ git diff --name-only 7d7497c 0941dda
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
19
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `f7d1d2e..cf39936`. **Post-merge CI: pending
verification** (owner to supply; previous green: D41/cleanup-D41 and D36/cleanup-D36 stacks).

**Post-merge.** `.worktrees/d35-subjective-memory` removed; branch
`feature/d35-subjective-memory` merged and deleted; `.worktrees/chore-d35` (branch `chore/d35`)
created; **cleanup-D35 opened**. D35 closed; the next roadmap gate **D38** (relationship dynamics +
System 2 long-term memory) stays parked in `BACKLOG.md` until promoted.

---

## cleanup-D35 acceptance and merge record (architect, cleanup Round 76)

**Auditor verdict.** `AUDIT_REPORT.md` Round 76 (`Gate: cleanup-D35`), audited commit
`8300d49dec671c82d56cc7a0a528594ec4c3655c`, branch tip `d271df7e350db88b583d622c9d8e7874bdd746be`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`,
`Benchmark: neutral — no re-stamp`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.
Branch based at `566ecd5`; clean; `contains main=yes` (the architect did not touch `main` during the
audit this time).

**Cleanup scope.** Docs-only: `TECH_DEBT.md` (+**TD-037** candidate — redundant second kind guard in
`validators.py:64-69` `memory_proposal_rejection` after D35's typed refusals; **TD-030** refreshed —
`gatekeeper._current_location` docstring claim corrected; **TD-033** refreshed — `to_validated_actions`
now has an explicit typed `TurnRejected(E_UNSUPPORTED_KIND)` fallback) and `CLEANUP_ANSWERS.md`
(`Verdict: READY`, `Benchmark: neutral`, `Waiver: none`), plus `AUDIT_REPORT.md`. No `src/**`,
`tests/**`, `benchmarks/**`, `world/**`, `automation/**`, `tools/**`, `Makefile`, thesis/DOCX,
`README.md`, `TASKS.md` or `BACKLOG.md` change; no cleanup deletion or refactor.

**Human approval.** `approvals.mjs merge-approve` record `M-mxv1vz07-c57a` (`--gate cleanup-D35`),
approved by **human** under the **standing owner delegation of 2026-12-19**, bound to
`chore/d35@d271df7e350db88b583d622c9d8e7874bdd746be`; `merge-gate.sh --require-human-approval chore/d35`
-> `OK`.

**Merge record (no post-merge audit).** Merge commit `df286dec13b5ec5fc335e456ffceeb1639fb6fe2`
(`--no-ff` of `chore/d35` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d35^{tree}
f982ed23615162f57c6c672c5c53b0728738892c  (merge tree == branch tree)
f982ed23615162f57c6c672c5c53b0728738892c
$ git diff --name-only 8300d49 d271df7
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `566ecd5..df286de`. **Post-merge CI: pending
verification** (owner to supply; previous green stacks: D41/cleanup-D41, D36/cleanup-D36).

**Post-merge.** `.worktrees/chore-d35` removed; branch `chore/d35` merged and deleted. **No active
gate.** Next roadmap gate **D38** (relationship dynamics and System 2 long-term memory) promoted.

---

---

# D38 (active) — Relationship dynamics and System 2 long-term memory

**Decisions (architect, 2026-12-20, under the owner's standing delegation — recorded explicitly, not
silent):** D38 is slide-truth roadmap position 4 (Slajd 3.5 "System 2 updates long-term relations";
Slajd 1.2 "relations matter"). **R1 delta transport** — a `RELATIONSHIP_DELTA` proposal carries its
data in `System2Proposal.payload` (`decision.py:403`, already validated, ≤16 keys) as
`{target_key, trust_delta, affinity_delta, reason}`; deltas must be finite numbers in `[-1, 1]`
(out-of-range refused typed), the resulting edge values stay clamped by `T8` (trust `[-1,1]`,
affinity `[0,1]`). **R2 dispatch** — `validated_actions_for` becomes context-aware
(`(proposal, *, ctx, agent_key)`) and dispatches by kind with **no silent collapse**: `REFLECTION →
reflect` (unchanged), `RELATIONSHIP_DELTA → change_relation{...}`, `TASK_CREATION` and `GLOBAL_EVENT` →
**explicit typed refusal** (`E_UNSUPPORTED_KIND`, never `reflect`). **R3 target guard** —
`target_key` must be an `Agent` **in the S2 snapshot** and must differ from the reflecting agent
(C03); otherwise refused typed, never committed and never MERGE-created. **R4 reflecting agent** —
S2 keeps reflecting on `agents[0]` (documented in the contract, signature unchanged:
`tests/unit/test_tick_engine.py:36`), and a proposal whose `scope == "WORLD"` or whose `agent_id`
names a different agent is **refused typed** (no world snapshot exists). **R5 S1 relations** —
relations change **only** through S2 in D38 (no S1 verb writes `KNOWS`); a regression test pins that
S1 never alters `KNOWS`. **R6 rendering** — the S1 prompt renders `trust=`/`affinity=` **only for
outgoing `KNOWS` edges** (those authored by the asking agent, `edge.source == agent_key`) and only
when the prop is present, appended to the existing `KRAW src|type|target` line (bare line unchanged —
`tests/unit/test_context_builder.py:268` stays green). **R7 `T8` hardening** — self-loop refused
before the write (C03), `trust_delta`/`affinity_delta` required-param checked with a typed
`TurnRejected` (never `ParameterMissing`), and `reason` (≤400 chars) persisted on the edge
(`r.last_reason`). `T8` keeps its commutable-delta semantics (no `expected_version` guard — no lost
update by design).

## Where this gate starts (read from the tree, 2026-12-20, `main` @ `243624d`, survey in [`SRC_SURVEY.md`](../SRC_SURVEY.md))

- **S2 kind collapse.** `orchestrator/synthesizer.py:334-336` `validated_actions_for` returns
  `ValidatedAction(kind="reflect", params={"summary": …})` for every kind; `scope`/`agent_id`/`payload`
  are unread (`decision.py:389-403`). `ab-armB-s2-final/summary.json:49,55` records two
  `RELATIONSHIP_DELTA` proposals committed with no `KNOWS` write.
- **`T8_change_relation.cypher:1-11`** — `MERGE (a)-[r:KNOWS]->(b)` with `trust=0.0, affinity=0.5` on
  create, clamps, `r.version+1`, `last_interaction_tick`; params `$agent_key,$target_key,$trust_delta,
  $affinity_delta,$tick`; no self-loop guard; no reason sink; no Event; in `_LEASE_GUARDED`
  (`writer.py:59-66`), not in `_VERSION_GUARDED`/`_GUARD_BY_KIND`.
- **`_params` gap** (`writer.py:255-270`): `trust_delta`/`affinity_delta` are not in the optional bind
  list — a `change_relation` action must supply them or Neo4j raises `ParameterMissing` (not
  `TurnRejected`).
- **`RelationshipDelta`** (`decision.py:116-122`) lacks `affinity_delta`; `T8` has no `reason` sink.
- **S2 always reflects `agents[0]`** (`tick_engine.py:244`); commit decision uses `agent_id=agent_key`
  (`synthesizer.py:233`); `scope="WORLD"` has no snapshot.
- **`TASK_CREATION` has no template** (`create_task` in `writes.py:31`, absent from
  `TEMPLATE_BY_KIND` `writer.py:31-43` → typed `E_UNSUPPORTED_KIND` at `writer.py:211-215`);
  `GLOBAL_EVENT` has no writer.
- **Relations invisible to S1.** `ContextBuilder._edge_line` (`context_builder.py:458-459`) renders
  `KRAW src|type|target` only; `trust`/`affinity` are in `GraphEdge.props` (`repository.py:135-143`)
  but unrendered; `graph/serializer.py:205-227` (dead on the product path) keys `"aff"` while the
  graph stores `"affinity"`. `KNOWS` is bidirectional in retrieval (`predicates.py:52,70-72`).
- **No S1 path changes `KNOWS`**; the only T8 exerciser is `conflict_suite.py:169-196`.

## D38-T1. S2 dispatch by kind with context (`validated_actions_for` + `REFLECTION` unchanged)

- Widen `validated_actions_for` to accept the snapshot + reflecting agent key and dispatch by
  `proposal.kind`: `REFLECTION → reflect` (byte-identical to today; keeps
  `tests/unit/test_d34_s2_reflection.py:215` and the integration reflection-Event tests green);
  `RELATIONSHIP_DELTA → change_relation` (T2); `TASK_CREATION`/`GLOBAL_EVENT` → typed refusal (T3).
- The proposal's `kind` must survive into the committed turn's audit/trace honestly: no proposal may be
  recorded as committed when it was refused, and no kind may silently become `reflect`.
- Tests: `RELATIONSHIP_DELTA` commits a `change_relation` action (not `reflect`); a refusal increments
  the rejection counters (`system2_rejected`, `rejection_reasons`) and writes **nothing**; `REFLECTION`
  behaviour unchanged.

## D38-T2. `RELATIONSHIP_DELTA` → `change_relation` with guards (`R1`, `R3`)

- Payload contract: `{target_key: str, trust_delta: float, affinity_delta: float, reason: str}` read
  from `System2Proposal.payload`; missing/invalid fields, non-finite or out-of-`[-1,1]` deltas → typed
  refusal. The `ValidatedAction(kind="change_relation", params={target_key, trust_delta,
  affinity_delta, reason})` is committed through `T8`.
- Target guard: `target_key` must be an `Agent` node in the S2 snapshot (`ctx`) and must not equal the
  reflecting agent; otherwise typed refusal (`E_REF_UNKNOWN_NODE`/`E_REF_UNKNOWN_AGENT` for unknown,
  C03 refusal for self) — **no MERGE-created pair**.
- `T8_change_relation.cypher` persists `reason` (≤400) on the edge (`r.last_reason`) and keeps the
  clamp semantics; the action is replay-idempotent through the S2 turn key (replay writes nothing).
- Tests (integration, real Neo4j): a `RELATIONSHIP_DELTA` from S2 changes `KNOWS.trust`/`affinity`
  deterministically, clamped at the bounds, `last_reason` set, replayed turn writes nothing;
  out-of-slice target, self-target and out-of-range delta are refused typed and leave the graph
  unchanged; a new `KNOWS` edge is never created for an unknown/absent target.

## D38-T3. Explicit refusals, no silent collapse (`R2`, `R4`)

- `TASK_CREATION` and `GLOBAL_EVENT` are refused with a typed error code (`E_UNSUPPORTED_KIND` or a
  dedicated code stated in `AUDIT_ANSWERS.md`) — never `reflect`, never dropped.
- `scope == "WORLD"` or a `proposal.agent_id` that is set and differs from the reflecting agent →
  typed refusal (no world snapshot exists). `scope == "AGENT"` with `agent_id` unset or equal to the
  reflecting agent is accepted; `agents[0]` stays the documented reflecting agent.
- Tests: each refusal returns its typed code, writes nothing, is counted in the S2 rejection counters;
  the trace/report never claims a refused proposal as committed.
- `tests/unit/test_rejection_diagnostics.py:263-265` is updated deliberately if its expectations
  change.

## D38-T4. `T8` and `writer` hardening (`R7`)

- Add `trust_delta`/`affinity_delta` (and `reason`) to `writer.py:255-270` `_params` or a
  required-param check that raises `TurnRejected` before the query runs — `ParameterMissing` must never
  escape as a commit failure.
- Self-loop refusal also at the writer/gatekeeper level (`target_key == agent_key` → typed rejection,
  C03).
- Reconcile `docs/engineering/architecture/part1-data-layer.md:375` (it describes a T8 event key and
  `expected_version` conflict that are not implemented) with the tree — or note it for the cleaner.
- Tests: unit test for the required-param guard; the conflict-suite `trust_delta` scenario stays green;
  no `expected_version` guard is added (state why in `AUDIT_ANSWERS.md`).

## D38-T5. Relations rendered in the S1 prompt (`R6`)

- `ContextBuilder._edge_line` appends `trust=<v>|aff=<v>` (fixed order, deterministic formatting) for
  a `KNOWS` edge **only when `edge.source == agent_key`** (outgoing = the agent's own stance) and the
  prop is present; the bare `KRAW src|type|target` line is byte-identical when no props/not outgoing.
  Incoming `KNOWS` edges from other agents stay bare (their stance is not surfaced — recorded decision).
- Tests: a seeded `kael → barris` `KNOWS` edge renders `KRAW kael|KNOWS|a:barris|trust=0.3|aff=0.4` in
  kael's prompt; barris's prompt shows the incoming edge bare (no trust/aff); `test_context_builder.py:268`
  (empty props) stays green; re-render is byte-identical.
- Mock re-stamp if the prompt digest moves (`dirty=False`, diff shown: commit/wall + expected token
  changes only).

## D38-T6. S1 never changes `KNOWS` (`R5`)

- Documented decision: in D38 relations change only through S2. A regression test asserts that an S1
  turn (speak/move/interact/get/give/task actions) leaves `KNOWS.trust`/`affinity` unchanged in the
  graph.
- Note: `D36-a` (committed `SPEAK` stimulating co-located listeners) stays parked; if a later gate adds
  an S1-side relation path it must re-scope against this decision.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` must answer **A1–A9** with `file:line` + test name + command and
output: **A1** T1 dispatch by kind (`REFLECTION` unchanged; no collapse),
**A2** T2 `RELATIONSHIP_DELTA` end-to-end (edge values, clamp, `last_reason`, replay idempotent),
**A3** T2 guards (unknown target, self-target, out-of-range delta refused typed, graph unchanged,
no MERGE-created pair), **A4** T3 explicit refusals (`TASK_CREATION`, `GLOBAL_EVENT`, `scope=WORLD`,
mismatched `agent_id`) counted and never committed, **A5** T4 `T8`/`_params` hardening and C03,
**A6** T5 prompt rendering (`trust=`/`aff=` outgoing only, bare incoming, deterministic),
**A7** T6 regression (S1 never changes `KNOWS`) + no regression (lint/format/mypy, unit/contract/e2e,
integration/concurrency, `make audit`), **A8** scope boundary (only
`orchestrator/{synthesizer,tick_engine,context_builder,gatekeeper,validators}.py`,
`graph/writer.py`, `graph/cypher/write/T8_change_relation.cypher`, `domain/{errors,decision}.py` if the
model gains `affinity_delta`, `tests/**`, `benchmarks/results` re-stamp, `docs/engineering/AUDIT_ANSWERS.md`,
the architecture note reconciliation; no `automation/**`, `world/**`, `benchmarks/harness/**`,
`TASKS.md`, `BACKLOG.md`, `README.md` edit), **A9** mock re-stamp diff (or an explicit statement that
prompt content did not move).

No provider arm: D38 makes no model-behaviour claim.

## Out of scope

- **D39** traits/needs/mood/energy; **D37** CLI/batching parity; **D36-a**/`D36-b`/`D41-a`.
- An S1-side relation path (`SPEAK_TO`/`FEELS_ABOUT`-driven deltas) — relations are S2-only in D38;
  `FEELS_ABOUT` stays a refused predicate (D35-a parked).
- `TASK_CREATION` tasks written, `GLOBAL_EVENT` writes, `System2Reflection` as an output shape,
  `Contradiction`/INV-15, `promote_fact`/`retract_fact`.
- `neighbours_s2`/`agent_core` dead readers, `graph/serializer.py` promotion, `api/__init__`,
  `inference/grammar.py` — cleanup candidates for `TECH_DEBT.md`, not this gate.
- S2 context selection beyond refusing `scope=WORLD`/mismatched `agent_id`; no activation-based
  reflecting-agent choice in D38.
- No provider run; no new benchmark claim; no new agent action type; no `KNOWS` version guard.

## Definition of done

A1–A9 hold; every task has a test that fails if the fix is removed; a `RELATIONSHIP_DELTA` proposal
changes `KNOWS.trust`/`affinity` deterministically and clamped (or is refused typed), unsupported kinds
are refused not collapsed, `T8` never leaks `ParameterMissing`, the S1 prompt shows the agent's own
`trust`/`affinity` on outgoing `KNOWS` edges while incoming edges stay bare, and S1 never writes
`KNOWS`; `make audit` 0 fail; the auditor's PASS is the only thing that closes D38.

---

## D38 acceptance and merge record (architect, Round 77)

**Auditor verdict.** `AUDIT_REPORT.md` Round 77 (`Gate: D38`), audited commit
`2272eb5756e5ef1e018419bb138be032b591c86f`, branch tip `80c251bf56215e0219357f5974bd722723e385c2`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`.
`Benchmark: mock re-stamp at 21382ca516d2a0ed60819c3e89fe2df32b7e0217 (dirty=False); no provider run`.
Branch based on `3d6c3b8`; clean; `contains main=yes`.

**What shipped.** Relationship dynamics and S2 long-term memory (decisions R1–R7):
- **T1 dispatch by kind, no silent collapse** — `orchestrator/synthesizer.py:231-237` calls
  `validated_actions_for(proposal, ctx=ctx, agent_key=agent_key)` before building/committing the turn;
  `:388-421` maps `REFLECTION → reflect` byte-identically (keeps the D34 reflection-Event tests green),
  `RELATIONSHIP_DELTA → change_relation`, and refuses everything else via `_reject` + `return None`.
- **T2 `RELATIONSHIP_DELTA` end-to-end** — `synthesizer.py:348-420` validates
  `{target_key, trust_delta, affinity_delta, reason}` from `System2Proposal.payload` and builds
  `ValidatedAction(kind="change_relation", params={...})`; `T8_change_relation.cypher:1-14` clamps
  trust `[-1,1]` / affinity `[0,1]` and sets `r.last_reason = $reason`.
- **T2 guards** — `synthesizer.py:348-385` finite numeric deltas in `[-1,1]` (bool/non-number refused);
  `:388-403` `scope`/`agent_id`/kind guards; `:404-420` `_target_from_payload` requires a **different
  `Agent` in the snapshot** (no MERGE-invented pairs, C03 enforced).
- **T3 explicit refusals** — `scope != "AGENT"` → `E_UNSUPPORTED_KIND`; mismatched non-None `agent_id` →
  `E_REF_UNKNOWN_AGENT`; `TASK_CREATION`/`GLOBAL_EVENT` → `E_UNSUPPORTED_KIND`; `TRUTH_FACT` →
  `E_TRUTH_FACT_FORBIDDEN`; refusals counted, nothing committed.
- **T4 `T8`/`_params` hardening** — `graph/writer.py:242-271` `_change_relation_params` validates
  `target_key`, finite deltas in `[-1,1]`, optional `reason` ≤400 and refuses a self-loop with
  `E_SELF_TARGET`; called from `_params` at `:305-309`; no `expected_version` guard (commutable
  deltas, recorded); architecture note `part1-data-layer.md` reconciled.
- **T5 prompt rendering** — `orchestrator/context_builder.py:469-498` `_edge_line` returns the bare
  `KRAW src|type|target` unchanged unless the edge is **outgoing `KNOWS`** with a present prop; then
  renders the target as `a:<key>` and appends `trust=<v>` then `aff=<v>` (incoming edges stay bare).
- **T6 S1 never writes `KNOWS`** — `tests/integration/test_d38_relationships.py:365`
  (`test_s1_actions_never_change_knows`) runs SPEAK_TO/GIVE/BEGIN_TASK/COMPLETE_TASK and asserts the
  edge is unchanged.

Source files: `domain/decision.py` (`affinity_delta`), `graph/writer.py`,
`graph/cypher/write/T8_change_relation.cypher`, `orchestrator/{synthesizer,context_builder}.py`,
`docs/engineering/architecture/part1-data-layer.md`. Tests: `tests/unit/test_d38_s2.py`,
`tests/unit/test_d38_graph.py`, `tests/unit/test_d38_render.py`,
`tests/integration/test_d38_relationships.py`. Gate numbers: D38 unit `107 passed`, D38 integration
`17 passed`, full integration/concurrency `103 passed` against real Neo4j 5.26, unit/contract/e2e
`557 passed, 1 failed` (pre-existing D25 generator-string only), ruff/format/`mypy --strict` clean,
`make audit` `0 fail` (fresh-worktree DOCX mtime WARN only). Mock re-stamp at `21382ca`
(`dirty=False`): 30 + 40 rows, only `commit`, `wall_s` and `context_tokens_mean` on graphrag rows
changed (`864.9→869.7` etc. — the intended prompt-content change). **No provider arm.**

**Human approval.** `approvals.mjs merge-approve` record `M-mxv2lc7z-0fcf` (`--gate D38`), approved by
**human** under the **standing owner delegation of 2026-12-19**, bound to
`feature/d38-relationship-dynamics@80c251bf56215e0219357f5974bd722723e385c2`;
`merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `ff357ee4de59a683093ece9eb431af9561b24b85`
(`--no-ff` of `feature/d38-relationship-dynamics` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d38-relationship-dynamics^{tree}
fd38c6e9a6e2dbd6c0748ded9451380ac26a0ac1  (merge tree == branch tree)
fd38c6e9a6e2dbd6c0748ded9451380ac26a0ac1
$ git diff --name-only 2272eb5 80c251b
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `8e9ac0a..ff357ee`. **Post-merge CI: pending
verification** (owner to supply; previous green stacks: D41, D36, D35).

**Post-merge.** `.worktrees/d38-relationship-dynamics` removed; branch
`feature/d38-relationship-dynamics` merged and deleted; `.worktrees/chore-d38` (branch `chore/d38`)
created; **cleanup-D38 opened**. D38 closed; the next roadmap gate **D39** (character: traits in
context + needs/mood/energy dynamics) promoted.

---

## cleanup-D38 acceptance and merge record (architect, cleanup Round 78)

**Auditor verdict.** `AUDIT_REPORT.md` Round 78 (`Gate: cleanup-D38`), audited commit
`4b9555517bda1fb4fdba3b90fa699e5e537519de`, branch tip `ee2664f72f75d2cedb21be6e4d68be54fd4d476b`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`,
`Benchmark: neutral — no re-stamp`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.
Branch based at `c4dfe08`; clean; `contains main=yes` (architect did not touch `main` during the audit).

**Cleanup scope.** Docs-only: `TECH_DEBT.md` (+**TD-038** unreachable final
`TurnRejected(E_UNSUPPORTED_KIND)` in `synthesizer.validated_actions_for:421`; +**TD-039** stale
"never a direct write" comment at `synthesizer.py:239`; +**TD-040** duplicated relationship-delta
validation between `synthesizer.py:348-385` and `writer.py:243-271`; **TD-031/TD-034/TD-036**
refreshed with D38 line numbers) and `CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`,
`Waiver: none`), plus `AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`,
`automation/**`, `tools/**`, `Makefile`, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md` change; no
cleanup deletion or refactor.

**Human approval.** `approvals.mjs merge-approve` record `M-mxv2oo9b-7253` (`--gate cleanup-D38`),
approved by **human** under the **standing owner delegation of 2026-12-19**, bound to
`chore/d38@ee2664f72f75d2cedb21be6e4d68be54fd4d476b`;
`merge-gate.sh --require-human-approval chore/d38` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `7c1308ec1bd94011e6ed48feba4815e4e38be8a5`
(`--no-ff` of `chore/d38` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d38^{tree}
3ce05fece90863fd12d177bbe6e00545b2218dea  (merge tree == branch tree)
3ce05fece90863fd12d177bbe6e00545b2218dea
$ git diff --name-only 4b95555 ee2664f
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `c4dfe08..7c1308e`. **Post-merge CI: pending
verification** (owner to supply; previous green stacks: D41, D36, D35).

**Post-merge.** `.worktrees/chore-d38` removed; branch `chore/d38` merged and deleted. **No active
gate.** Next roadmap gate **D39** (character: traits in context + needs/mood/energy dynamics) promoted.

---

---

# D39 (active) — Character: traits in the agent context and deterministic mood/energy dynamics

**Decisions (architect, 2026-12-20, under the owner's standing delegation — recorded explicitly):**
D39 is slide-truth roadmap position 5 (Slajd 1.2 "personalities, needs, relations drive decisions").
**C1 traits in the prompt** — `ContextBuilder._agent_line` appends `traits=<t1>,<t2>` (comma-joined,
seed order, only when the agent has traits) after `gold=`; nothing else on the AGENT line changes.
**C2 the character model (precise)** — for every agent, every tick, a pure deterministic function of
`(mood, energy, this tick's committed actions, this tick's activation state)`:
- `energy`: an `ASLEEP`/deferred agent → `min(1.0, energy + 0.04)`; an `ACTIVE` (turned) agent →
  `max(0.0, energy - 0.02)`.
- `mood`: `base = mood - 0.05 * mood` (5 % drift toward 0); `+0.15` if the agent was the **named target
  of a committed `SPEAK_TO`** this tick; `+0.15` if the agent **committed a `COMPLETE_TASK`** this tick;
  then clamped to `[-1.0, 1.0]`.
- `mood_delta = mood' - mood` — written to the graph as `a.mood_delta` so the existing activation read
  (`activation_signals.cypher:13`) becomes live. No RNG, no wall clock, no floating-point
  non-determinism beyond IEEE-754 doubles; rounding to 4 decimals before storing.
**C3 storage** — one new static template `graph/cypher/write/T14_character_tick.cypher` updates
`a.mood`, `a.energy`, `a.mood_delta`, `a.updated_tick` and bumps `a.version` under an
`expected_version` guard (mirroring `T9_idle`/`T13_knows_about`), plus a `WriteActionKind` literal
(e.g. `character_tick`), `TEMPLATE_BY_KIND`, `_VERSION_GUARDED`/`_GUARD_BY_KIND` entries and a `_params`
hook; it writes **no Event**, no Fact, no trait change. **C4 engine-initiated, per tick** — the update
runs once per tick from `TickEngine.run_tick` for **all** agents (ACTIVE and ASLEEP) through the
gatekeeper (`commit_turn(..., actions=…)` with its own `turn_namespace`/`lease_owner`, e.g.
`char`/`char-worker`) — never a direct `Writer._seal`-style bypass, never per-turn; replay-idempotent
through the commit turn key (a replayed character turn writes nothing). **C5 activation arithmetic
unchanged** — `SIGNAL_WEIGHTS["mood_delta"] = 1.0`, gate `abs(delta) >= 0.1`,
`DEFAULT_THRESHOLD = 1.0` stay as they are; the contract states the consequence: the C2 model produces
deltas around ±0.15 on event ticks (enough to fire the "mood" reason and contribute to the score), but
mood alone still cannot reach the wake threshold (needs |delta| ≥ 1.0) — no threshold tuning in D39.
**C6 `goal_summary` stays unwired** (never seeded; recorded as a cleanup candidate, not this gate);
`worldgen` `traits: []` and the `gen-world` CLI bug are D37 scope. **C7 determinism** — two runs with
the same seed on the same repo-backed fixture produce identical agent props and identical
`TickReport.deterministic_digest()`; any new report/trace field is digest-reviewed (diagnostics-only
counters must be excluded explicitly).

## Where this gate starts (read from the tree, 2026-12-20, `main` @ `da57f04`, survey in [`SRC_SURVEY.md`](../SRC_SURVEY.md))

- Character fields seeded and never written: `domain/models.py:88-91` (`mood -1..1`, `energy 0..1`,
  `gold`, `traits` ≤6), `domain/ontology.py:98-107`, `graph/seed.py:61-64,175-183`,
  `world/demo_v1.json:4-6`; **zero** write templates touch mood/energy/gold/traits/mood_delta
  (`grep` over `graph/cypher/` → only the read `activation_signals.cypher:13`).
- `mood_delta` permanently 0.0: read at `activation_signals.cypher:13`, mapped at
  `tick_engine.py:341`, weighted at `activation.py:25,214-216` (gate `|delta| >= 0.1`, weight 1.0,
  `DEFAULT_THRESHOLD = 1.0`).
- `traits` rendered nowhere: `context_builder.py:352-360` `_agent_line` (core bucket `:124-129`);
  other-agent lines `_node_line` (`:425`); `graph/serializer.py:146-150` off the product path.
- Write-path mechanics: `domain/writes.py:19-35` `WriteActionKind`; `writer.py:32-44` `TEMPLATE_BY_KIND`,
  `:47-58` `_VERSION_GUARDED`, `:60-68` `_LEASE_GUARDED`, `:70-79` `_GUARD_BY_KIND`, `:273-331` `_params`;
  engine-authored precedent `synthesizer.py:239-262` + `gatekeeper.py:56-60,255-306`; static templates
  auto-load (`queries.py:47`).
- Per-tick hook: `tick_engine.run_tick` (`:87-237`) after ACTIVATE (`:120-130`) / the turn loop and
  before/after `writer.seal_tick` (`:187-189`); ASLEEP agents get no turn (`:253-262`);
  `writer.py:167-176` L4 think clock is per *turn*; `_seal` (`writer.py:110-114`) bypasses
  gatekeeper/lease/audit.
- Determinism: `domain/decision.py:324-390` digest + `replay.py:54-56`; `tests/e2e/test_determinism.py`
  runs without a repository, so a repo-backed determinism test is needed.

## D39-T1. `traits` reach the S1 prompt (`C1`)

- `context_builder.py:352-360` `_agent_line`: append `traits=<t1>,<t2>` (seed order, comma-joined)
  **only when** the agent node carries a non-empty `traits` tuple; the line stays byte-identical for an
  agent without traits; `mood=`/`energy=`/`gold=` rendering unchanged.
- Tests: kael's prompt line contains `traits=lojalny,podejrzliwy` (fixture `world/demo_v1.json:4-6`);
  an agent with no traits renders the old line; re-render byte-identical; the S1 budget truncation test
  (`tests/unit/test_context_builder.py:47-64`) is re-checked/updated deliberately (core line grew).

## D39-T2. The character model in a pure function + a static template (`C2`, `C3`)

- Implement the C2 model as a pure, importable function (e.g. `domain/character.py` or an orchestrator
  helper — implementer's choice, documented) returning `(mood', energy', mood_delta)` per agent from
  `(mood, energy, was_active, spoke_target_of_agent, completed_task_by_agent)`, rounding to 4 dp and
  clamping; add unit tests for each rule, the clamp boundaries, and the "no events" drift case.
- Add `graph/cypher/write/T14_character_tick.cypher` (writes `a.mood`, `a.energy`, `a.mood_delta`,
  `a.updated_tick`, `a.version + 1` under `WHERE a.version = $expected_version + 1`, `RETURN` a row;
  no Event/Fact/traits write) + the `WriteActionKind` literal + `TEMPLATE_BY_KIND` +
  `_VERSION_GUARDED` + `_GUARD_BY_KIND` (`("Agent","agent")`) + a `_params` hook validating the numeric
  params (finite, in range) with a typed `TurnRejected`, never `ParameterMissing`.
- Tests (unit + integration, real Neo4j): the template writes the expected values and bumps `version`;
  stale `expected_version` → `Conflict(E_STALE_SNAPSHOT)` (version-guarded); a non-finite / missing
  param is refused typed; `tests/unit/test_queries.py` registry guard includes the new template.

## D39-T3. Engine-initiated per-tick update for every agent (`C4`)

- `TickEngine.run_tick` runs the character update **once per tick** for **all** agents (ACTIVE and
  ASLEEP) through `TransactionGatekeeper.commit_turn(..., actions=…)` with its own
  `turn_namespace` (e.g. `"char"`) and `lease_owner` (e.g. `"char-worker"`), using the agent's current
  version as `expected_version`; no `Writer._seal` bypass; no character write inside `TurnRunner`.
- The update reads the tick's committed actions to compute the `+0.15` terms (named target of a
  committed `SPEAK_TO`; committed `COMPLETE_TASK`) — from the tick's committed commands, not from the
  LLM payloads.
- Tests: after one tick, `energy` decayed by 0.02 for a turned agent and rose by 0.04 for an ASLEEP
  agent (integration, real Neo4j); a `SPEAK_TO` target's `mood` rises by the expected amount and
  `mood_delta` is written; a replayed character turn writes nothing (idempotent via the turn key);
  `mood_delta` becomes non-zero in `activation_signals` and `reasons[agent]` contains `"mood"` in
  `ActivationPlan`.

## D39-T4. Determinism and no regression (`C7`)

- A repo-backed determinism test (integration): two identical runs over the seeded fixture with the
  same seed produce identical agent `mood`/`energy`/`mood_delta`/`version` and identical
  `TickReport.deterministic_digest()`; the existing no-repo `tests/e2e/test_determinism.py` stays green.
- If a `TickReport` field is added (e.g. a count of character updates), it is digest-reviewed: state
  explicitly whether it is in or out of the digest; diagnostics-only counters are excluded.
- Lint/format/`mypy --strict` clean; unit/contract/e2e green except the pre-existing D25
  generator-string failure; integration+concurrency green against real Neo4j 5.26; `make audit` 0 fail;
  mock re-stamp if prompt content moved (`dirty=False`, diff shown: commit/wall + expected token
  changes only). **No provider arm** — no model-behaviour claim.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` must answer **A1–A9** with `file:line` + test name + command and
output: **A1** T1 `traits` rendering (present/absent, deterministic, budget test deliberately updated),
**A2** T2 pure model rules (all four terms, clamps, round) + `T14` template contract (params, version
guard, no Event/traits write), **A3** T2 `_params` hook typed refusal + registry guard, **A4** T3 per-tick
engine path (all agents, ACTIVE and ASLEEP, gatekeeper commit with own namespace/lease, replay
idempotent), **A5** T3 `mood_delta` live in `activation_signals` + `"mood"` reason in the activation
plan, **A6** T4 determinism (repo-backed + existing e2e), **A7** A6-style no regression (lint/format/
mypy, unit/contract/e2e, integration/concurrency, `make audit`), **A8** scope boundary (only
`domain/{models?,writes,errors}.py` if needed, `orchestrator/{context_builder,activation,tick_engine,
gatekeeper}.py`, `graph/{writer,queries}.py`, `graph/cypher/write/T14_character_tick.cypher`,
`tests/**`, `benchmarks/results` re-stamp, `docs/engineering/AUDIT_ANSWERS.md`; no `automation/**`,
`world/**`, `benchmarks/harness/**`, `TASKS.md`, `BACKLOG.md`, `README.md` edit), **A9** mock re-stamp
diff (or explicit statement that prompt content did not move).

## Out of scope

- **D37** CLI/batching parity (`gen-world`, `by_alias` bug, `traits: []` in `worldgen` stays);
  **D36-a**/`D36-b`/`D41-a`/`D35-a`.
- `goal_summary` seeding/rendering; `gold` dynamics (transfers stay in `T10`/`T11`); trait mutation;
  needs beyond mood/energy; activation threshold/gate tuning (C5 keeps the arithmetic); S1/S2 relation
  writes (D38 done); `neighbours_s2`/serializer dead readers (cleanup candidates).
- No new agent action type exposed to the LLM; no provider run; no new benchmark claim; no Event
  created by the character template.

## Definition of done

A1–A9 hold; every task has a test that fails if the fix is removed; `traits` render in the AGENT line;
the C2 model is a pure tested function; one static `T14_character_tick.cypher` template writes the
clamped `mood`/`energy`/`mood_delta` under a version guard from the tick loop for all agents through
the gatekeeper (replay-idempotent); `mood_delta` is non-zero and produces the `"mood"` activation
reason; repo-backed determinism is pinned; `make audit` 0 fail; the auditor's PASS is the only thing
that closes D39.

---

## D39 acceptance and merge record (architect, Round 79)

**Auditor verdict.** `AUDIT_REPORT.md` Round 79 (`Gate: D39`), audited commit
`cfb003c2309f959424949054707fd495f08fdfc0`, branch tip `d14c2537c976bced198a00d86b7fb98a22caf227`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`. Branch based on `de43e37`; clean;
`contains main=yes`.

**What shipped.** Character: traits in the agent context + deterministic mood/energy dynamics
(decisions C1–C7):
- **T1 traits (C1)** — `orchestrator/context_builder.py:352-365` `_agent_line` keeps the existing
  `AGENT`/name/role/`mood`/`energy`/`gold` construction and appends `traits=<t1>,<t2>` (comma-joined,
  seed order) only for a non-empty traits list; the line is unchanged for trait-less agents
  (`tests/unit/test_context_builder.py`, budget test re-checked).
- **T2 pure model (C2)** — `domain/character.py:30-60` `character_tick(mood, energy, *, was_active,
  spoke_target_of_agent, completed_task_by_agent)`: energy `-0.02` active / `+0.04` asleep (floors/caps),
  mood drift `mood - 0.05*mood`, `+0.15` named `SPEAK_TO` target, `+0.15` committed `COMPLETE_TASK`,
  clamp `[-1,1]`, 4-dp rounding, `mood_delta` returned — pure, zero I/O.
- **T2 storage (C3)** — new `graph/cypher/write/T14_character_tick.cypher:8` writes `a.mood`,
  `a.energy`, `a.mood_delta`, `a.updated_tick`, `a.version + 1` under `WHERE a.version =
  $expected_version + 1`; `WriteActionKind` literal + `TEMPLATE_BY_KIND` + `_VERSION_GUARDED` +
  `_GUARD_BY_KIND` + `_params` validation (`graph/writer.py:279-296`: finite `mood ∈ [-1,1]`,
  `energy ∈ [0,1]`, `mood_delta ∈ [-2,2]`; missing → `E_SCHEMA_MISSING_FIELD`, bad → `E_SCHEMA_TYPE`,
  typed `TurnRejected`, never `ParameterMissing`); no Event/Fact/traits write.
- **T3 engine path (C4)** — `orchestrator/tick_engine.py:221-223,349-464`: once per tick after the S1
  turn loop and before `writer.seal_tick`, sorted over all `self.agents` (ACTIVE **and** ASLEEP),
  computed from fresh `repository.agent_core` props and the tick's **committed** commands, committed
  through `TransactionGatekeeper.commit_turn(..., actions=…)` with its own namespace/lease owner
  (`char`/`char-worker`), replay-idempotent.
- **T3 mood weight live (C5)** — `activation.py` unchanged (weights/gate/threshold stay:
  `SIGNAL_WEIGHTS["mood_delta"]=1.0`, `abs ≥ 0.1`, `DEFAULT_THRESHOLD=1.0`); the existing read
  `activation_signals.cypher:13` now returns real deltas and `reasons[agent]` contains `"mood"` on
  event ticks (real-Neo4j integration test).
- **T4 determinism + no regression (C7)** — `tests/integration/test_d39_character.py:431` reseeds and
  runs two independent seeded runs: identical `mood`/`energy`/`mood_delta`/`version`/`updated_tick` for
  all agents and identical `deterministic_digest()` per tick; no `TickReport` field added.

Source files: `domain/character.py` (new), `domain/writes.py`, `graph/writer.py`,
`graph/cypher/write/T14_character_tick.cypher` (new), `orchestrator/{context_builder,tick_engine}.py`.
Tests: `tests/unit/test_d39_character.py`, `tests/unit/test_d39_storage.py`, `tests/unit/test_d39_tick.py`,
`tests/integration/test_d39_character.py`, plus `tests/unit/test_context_builder.py`, `tests/unit/test_queries.py`,
`tests/integration/test_turn_pipeline.py`, `tests/integration/test_d35_memory.py`. Gate numbers:
D39 focused unit selection `…`; full integration+concurrency `110 passed` against real Neo4j 5.26;
unit/contract/e2e `614 passed, 1 failed` (pre-existing D25 generator-string only); ruff/format/`mypy
--strict` clean (49 source files); `make audit` `0 fail` (fresh-worktree DOCX mtime WARN only). Mock
re-stamp at `6c8de06` (`dirty=False`): 30 + 40 rows, only commit/wall/token columns changed (the
intended prompt-content change). **No provider arm.**

**Human approval.** `approvals.mjs merge-approve` record `M-mxv3hcqf-cc20` (`--gate D39`), approved by
**human** under the **standing owner delegation of 2026-12-19**, bound to
`feature/d39-character-dynamics@d14c2537c976bced198a00d86b7fb98a22caf227`;
`merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `692998bdd4563ba12c38811868f784b006db133d`
(`--no-ff` of `feature/d39-character-dynamics` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d39-character-dynamics^{tree}
9be681ef73d4a32f0e329678c850e9be6419d5b3  (merge tree == branch tree)
9be681ef73d4a32f0e329678c850e9be6419d5b3
$ git diff --name-only cfb003c d14c253
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `de43e37..692998b`. **Post-merge CI: pending
verification** (owner to supply; previous green stacks: D41, D36, D35, D38).

**Post-merge.** `.worktrees/d39-character-dynamics` removed; branch
`feature/d39-character-dynamics` merged and deleted; `.worktrees/chore-d39` (branch `chore/d39`)
created; **cleanup-D39 opened**. D39 closed; the last roadmap gate **D37** (product-CLI parity,
batching, test-gap closure, query parity) promoted.

---

## cleanup-D39 acceptance and merge record (architect, cleanup Round 80)

**Auditor verdict.** `AUDIT_REPORT.md` Round 80 (`Gate: cleanup-D39`), audited commit
`638a9b8c38556145c90a35d175582bf583c15594`, branch tip `06e8ba24ec2d7e977a0a4684001f3ff7f0f3ff24`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`,
`Benchmark: neutral — no re-stamp`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.
Branch based at `7039ff7`; clean; `contains main=yes`.

**Cleanup scope.** Docs-only: `TECH_DEBT.md` (+**TD-041** unused `repo` binding in
`tests/integration/test_d39_character.py:196,286`; +**TD-042** D39 integration module header omits
the T1 seeded-prompt test at `:178`; **TD-005** refreshed — `run_tick(..., deadline_ms=5000)` still
never read, now at `tick_engine.py:121`; **TD-035** refreshed — `obs:{uuid4}` same-tick ordering note
now at `tick_engine.py:142`) and `CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`,
`Waiver: none`), plus `AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`,
`automation/**`, `tools/**`, `Makefile`, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md` change; no
cleanup deletion or refactor.

**Human approval.** `approvals.mjs merge-approve` record `M-mxv3lg0s-8623` (`--gate cleanup-D39`),
approved by **human** under the **standing owner delegation of 2026-12-19**, bound to
`chore/d39@06e8ba24ec2d7e977a0a4684001f3ff7f0f3ff24`; `merge-gate.sh --require-human-approval chore/d39`
-> `OK`.

**Merge record (no post-merge audit).** Merge commit `27da65e29140d4ead9a696e844e0ef366bb926bc`
(`--no-ff` of `chore/d39` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d39^{tree}
d8a3bb7f9ce605949c4f9bd945f9f63a441c55d2  (merge tree == branch tree)
d8a3bb7f9ce605949c4f9bd945f9f63a441c55d2
$ git diff --name-only 638a9b8 06e8ba2
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `7039ff7..27da65e`. **Post-merge CI: pending
verification** (owner to supply; previous green stacks: D41, D36, D35, D38).

**Post-merge.** `.worktrees/chore-d39` removed; branch `chore/d39` merged and deleted. **No active
gate.** Last roadmap gate **D37** (product-CLI parity, batching, test-gap closure, query parity)
promoted.

---

---

# D37 (active) — Product-CLI parity, batching, loadable `gen-world`, benchmark honesty, test gaps, query parity

**Decisions (architect, 2026-12-20, under the owner's standing delegation — recorded explicitly):**
D37 is slide-truth roadmap position 6 and the **last roadmap gate** (Slajd 2.4 — computational
scalability). **Q1 CLI parity** — `socius run` gains `--batch-size N` (default `settings.batch_size`,
`1` = serial) and wires `BatchCoordinator(inference, batch_size=N)` into `TickEngine` when `N > 1`;
`--scenario` resolves `demo` → `world/demo_v1.json`, `scale` → a deterministic generated fixture
(`generate_fixture(agents=200, seed=<--seed>, cognitive_ratio=0.05)`), or any existing fixture path;
`--ticks 0` must not raise. **Q2 loadable `gen-world`** — `gen_world.py` dumps with `by_alias=True`
(edges as `"from"`), the Makefile/`gen-world` out path is a `.json` under `scenarios/generated/`, and
`ScriptedAdapter.initialize_world(payload, seed)` honours the fixture's agents/locations (falling back
to the demo constants for an empty payload), with `run.py` passing the loaded fixture. **Q3 bench
honesty** — `consistency_ok` is computed by `ConsistencyChecker` (real boolean), agents/scenario come
from the fixture, every `--scenarios` entry is honoured (not just `[0]`), the context budget comes
from `settings.max_context_tokens`, S2 is **documented out of scope** in the summary
(`system2.enabled=false` with a note), the model field records the actual backend (`scripted-inference`
for mock), and `_dirty()` excludes only result paths (`benchmarks/results`, `traces`) so
`benchmarks/harness/**` edits mark a row dirty; tracked summaries are re-stamped. **Q4 D25 label** —
`benchmarks/harness/measurement_v2.py` keeps the full generator path and the tracked
`benchmarks/results/measurement-v2.json` is regenerated so the label matches; every other number must
be identical (else stop and report), so `tests/unit/test_d25_measurement.py` goes green without
weakening the comparison. **Q5 test gaps** — `typer.testing.CliRunner` smoke tests (main + every
command's `--help`/option parsing, `gen-world` into a temp path, `replay`/`view`/`db` argument
handling), unit tests for `ImmutableMigrationError`, `TraceWriter` (append/close/`_to_jsonable`), and a
consumer test for `invariants.CHECKS`/`CHECK_BY_INVARIANT` (every check file exists; fix the two stale
test-name strings). **Q6 query parity** — inline Cypher leaves `graph/repository.py` (`:84,143,211`)
and `graph/writer.py` (`:117,131,134,141-143,205-206`) into `graph/cypher/{read,write}/*.cypher`
(the `=`/`>=` guard becomes two static templates or a bound boolean — implementer states which);
`migrations.py`, `maintenance.py`, `seed.py`, `conflict_suite.py` stay as **documented exceptions**
(recorded as a `TECH_DEBT` candidate by the cleaner, not fixed here).

## Where this gate starts (read from the tree, 2026-12-20, `main` @ `a1a55e2`, survey in [`SRC_SURVEY.md`](../SRC_SURVEY.md))

- `Makefile:29` `run-scale` passes `--scenario scale --batch-size 16`; `cli/commands/run.py:39-53` has
  no `--batch-size`; `cli/commands/common.py:30-41` `scenario_path` resolves only `demo`.
- `BatchCoordinator` is never constructed in `run.py`; `TickEngine` batching (`tick_engine.py:177-213`)
  and `settings.batch_size` (`config/settings.py:50`) exist unused by the product path.
- `cli/commands/gen_world.py:31-33` `model_dump(mode="json")` without `by_alias=True` → `from_key`
  instead of `from` (`EdgeSeed` alias `ontology.py:132-135`); out path `scenarios/generated/
  village-42.yaml` holding JSON (`gen_world.py:22`, `Makefile:25`); `simulation/scripted.py:90-101`
  ignores the `world` mapping and always loads `DEMO_AGENTS`/`DEMO_LOCATIONS`; `run.py:122` calls
  `env.initialize_world({}, seed=seed)`.
- `cli/commands/bench.py:285` `"consistency_ok": True` hard-coded; `:243` agents hard-coded; `:155`
  demo path hard-coded; `:268` only `scenarios[0]`; `:287` `"model": "external-model"`; `:200-201`
  budget 1200; `_dirty()` (`:45-51`) excludes all of `benchmarks`; no `MemorySynthesizer` in
  `bench.py`.
- `tests/unit/test_d25_measurement.py:817` fails on `main`: tracked `measurement-v2.json:4`
  `"generator": "bench/measurement_v2.py"` vs `benchmarks/harness/measurement_v2.py:156`.
- No `CliRunner`/`typer.testing` tests; `ImmutableMigrationError` (`migrations.py:28-29,81-83`)
  untested; `domain/invariants.py:119-122` `CHECKS`/`CHECK_BY_INVARIANT` unused + stale strings at
  `:65,71`; `telemetry/tracing.py` untested.
- Inline Cypher: `graph/repository.py:84,143,211`, `graph/writer.py:117,131,134,141-143,205-206`
  (`:141-143` f-string operator), `migrations.py:62,93`, `maintenance.py:20,27`, `seed.py` (~12),
  `conflict_suite.py:92,109,138,191`.
- Constraining tests: `tests/unit/test_queries.py:21-28`, `tests/unit/test_d35_graph.py:26-34,55-69`,
  `tests/unit/test_d25_measurement.py:754-757,791,806-810`, `tests/unit/test_batching.py:134-155`,
  `tools/audit_repo.py:352-364` (stamping pin — `src/**` change forces a re-stamp decision).

## D37-T1. CLI parity: `--batch-size`, scenario resolution, batching wired (`Q1`)

- `cli/commands/run.py`: add `--batch-size` (default `settings.batch_size`), construct
  `BatchCoordinator(inference, batch_size=N)` and pass it into `TickEngine` when `N > 1`; serial path
  unchanged for `N <= 1`; guard `reports[-1]` for `--ticks 0`.
- `cli/commands/common.py` `scenario_path`: `demo` → `world/demo_v1.json`; `scale` → deterministic
  generated fixture (`generate_fixture(agents=200, seed=<--seed>, cognitive_ratio=0.05)`); any existing
  path → loaded as a fixture. Tests: `socius run --help` shows `--batch-size`; `--scenario scale`
  resolves a valid fixture (unit, no provider); `--batch-size 16` on a small mock run produces the
  same committed graph/decisions as the serial run (`tests/unit/test_batching.py` parity idea through
  the CLI path), and `--ticks 0` exits cleanly.

## D37-T2. Loadable `gen-world` (`Q2`)

- `cli/commands/gen_world.py`: `by_alias=True`, JSON extension, default/Makefile out path
  `scenarios/generated/village-42.json`; the generated file round-trips through
  `WorldFixture.model_validate_json` and through `common.load_world_fixture(path)`.
- `simulation/scripted.py`: `initialize_world(payload, seed)` honours the fixture's agents/locations
  when given (demo constants as fallback); `run.py` passes the loaded fixture.
- Tests: generate → load → seed → run a mock tick end-to-end on a generated world; the generated file
  contains `"from"` (not `from_key`); `load_world_fixture("demo")` unchanged.

## D37-T3. Honest `bench` (`Q3`)

- `cli/commands/bench.py`: `consistency_ok` from `ConsistencyChecker` (real result, not `True`);
  agents and world from the loaded fixture; every `--scenarios` name honoured; budget from
  `settings.max_context_tokens`; model label from the actual backend; `system2: {"enabled": false,
  "note": ...}` in the summary; `_dirty()` excludes `benchmarks/results` and `traces` only (harness
  edits count).
- Re-stamp the tracked summaries (`benchmarks/results/summary.{csv,json}`,
  `benchmarks/results/ablations/summary.{csv,json}`) at the implementation commit (`dirty=False`);
  show the field diff — expected: `consistency_ok` computed, `commit`, `wall_s`, and any token fields
  that moved; no unexplained changes.
- Tests: unit tests for `_dirty()` (harness file counts, results file does not), agent derivation from
  the fixture, and the honesty fields in the emitted summary.

## D37-T4. D25 generator label (`Q4`)

- Regenerate `benchmarks/results/measurement-v2.json` with the current generator so `generator` is
  `benchmarks/harness/measurement_v2.py`; every other field must be byte-identical (diff shown in
  `AUDIT_ANSWERS.md`; if a number moves, stop and report BLOCKED instead of editing the test).
- `tests/unit/test_d25_measurement.py` passes (whole unit suite green except nothing — this is the
  last known red unit test).

## D37-T5. Test-gap closure (`Q5`)

- New `tests/unit/test_d37_cli.py`: `typer.testing.CliRunner` smoke tests for `main --help`, each
  command's `--help`/option parsing (`run`, `db`, `init-world`, `gen-world`, `replay`, `view`,
  `conflict-test`, `consistency-check`, `bench`), `gen-world` to a temp file, `--ticks 0` clean exit.
- Unit tests for `ImmutableMigrationError` (`graph/migrations.py:81-83`), `TraceWriter`
  (`telemetry/tracing.py`: append, `_to_jsonable`, `close`), and a consumer test for
  `invariants.CHECKS`/`CHECK_BY_INVARIANT` (every named check file exists in
  `graph/cypher/checks/`; fix the stale `test_no_dynamic_cypher`/`test_fact_supersession` strings).
- `graph/repository.py:196-207` `neighbours_s2` is left for `TECH_DEBT.md` (cleaner), not deleted here.

## D37-T6. Query parity for `repository` and `writer` (`Q6`)

- Move the inline Cypher in `graph/repository.py` (`:84,143,211`) into `graph/cypher/read/*.cypher` and
  in `graph/writer.py` (`:117,131,134,141-143,205-206`) into `graph/cypher/write/*.cypher` (or `_guards`
  namespace), loaded through `queries.py`; the `=`/`>=` graph-version operator becomes two static
  templates or a bound boolean — state which in `AUDIT_ANSWERS.md`.
- Add a test asserting `graph/repository.py` and `graph/writer.py` contain no inline Cypher keywords;
  keep `tests/unit/test_queries.py` registry assertions green (14 checks, `T3_assert_fact` absent,
  `T13`/`T14` present).
- `migrations.py`, `maintenance.py`, `seed.py`, `conflict_suite.py` stay as documented exceptions
  (recorded in the contract and handed to the cleaner for `TECH_DEBT.md`).

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` must answer **A1–A9**: **A1** T1 CLI parity + batching,
**A2** T2 loadable `gen-world` end-to-end, **A3** T3 bench honesty + re-stamp diff, **A4** T4 D25 label
regeneration (byte-identical except `generator`), **A5** T5 CLI/unit test gaps, **A6** T6 query parity
(no inline Cypher in repository/writer; registry guards), **A7** no regression (lint/format/mypy,
unit/contract/e2e — D25 now green, integration/concurrency, `make audit` 0 fail, `make preflight`),
**A8** scope boundary (allowed: `cli/**`, `graph/{repository,writer,queries,migrations}.py`,
`graph/cypher/{read,write}/**`, `simulation/{scripted,worldgen}.py`, `domain/invariants.py`,
`telemetry/tracing.py`, `Makefile`, `benchmarks/harness/measurement_v2.py`, `benchmarks/results/**`
re-stamp, `tests/**`, `docs/engineering/AUDIT_ANSWERS.md`; nothing else), **A9** determinism
(`tests/e2e/test_determinism.py` + harness batching parity unchanged).

**No provider arm**; one quick provider run follows cleanup-D37 (owner decision, `BACKLOG.md` § D17).

## Out of scope

- **D36-a**/`D36-b`/`D41-a`/`D35-a`; `neighbours_s2` deletion; `migrations`/`maintenance`/`seed`/
  `conflict_suite` inline-Cypher migration; `tests/unit/test_d25_measurement.py` expectation edits
  (the artefact is regenerated instead); `worldgen` `traits: []` (not a D37 deliverable — leave);
  `bench` S2 wiring (documented out of scope in the summary); activation/character/relations changes
  beyond not breaking them.
- No provider run; no new benchmark claim; no new agent action type.

## Definition of done

A1–A9 hold; `make run-scale` parses and batches; a generated world is generated, loaded, seeded and
played; `bench` emits honest `consistency_ok`, fixture-derived agents, real budget and a harness-aware
dirty stamp with re-stamped summaries; the D25 generator label matches and the unit suite is green;
CLI smoke tests and the named unit gaps exist; inline Cypher is gone from `repository.py` and
`writer.py`; `make audit` 0 fail; **the quick provider run (`BACKLOG.md` § D17) is executed after the
cleanup and its pair recorded**; the auditor's PASS is the only thing that closes D37.

---

## D37 acceptance and merge record (architect, Round 81)

**Auditor verdict.** `AUDIT_REPORT.md` Round 81 (`Gate: D37`), audited commit
`6fb0c7a633a95b2ae96e5e02fcd272af3bbe07e8`, branch tip `2701c66e84dffea64738f65ce380319c11512da0`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`.
`Benchmark: re-stamped at d7c4671223906c478c2f4f3c8216e1ae9c1bcbc6 (dirty=false; only docs/artefacts
changed since)`. Branch based on `5a001cf`; clean; `contains main=yes`.

**What shipped.** Product-CLI parity, batching, loadable `gen-world`, honest `bench`, the D25 label
fix, test-gap closure, query parity (decisions Q1–Q6):
- **T1 CLI parity + batching** — `cli/commands/run.py:134-138` `--batch-size` (default
  `settings.batch_size`), `:151-153` rejects `< 1`, `:173-177` builds
  `BatchCoordinator(inference, batch_size=…)` only when `> 1` and passes it to `TickEngine`;
  `cli/commands/common.py` `scenario_path` resolves `demo`, `scale` (deterministic
  `generate_fixture(agents=200, seed=<--seed>, cognitive_ratio=0.05)`) and existing fixture paths;
  `--ticks 0` clean.
- **T2 loadable `gen-world`** — `cli/commands/gen_world.py:22,32` defaults to
  `scenarios/generated/village-42.json` and dumps `by_alias=True` (edges as `"from"`);
  `Makefile:25` writes the same path; `simulation/scripted.py:63-138,166-178`
  `initialize_world(payload, seed)` honours the fixture's agents/locations (demo fallback) and
  `run.py` passes the loaded fixture. Integration: generated world → loaded → seeded → played.
- **T3 honest `bench`** — `bench.py:50-63` `_dirty()` excludes only `benchmarks/results` and `traces`
  (harness edits count); `:70-88` `_build_plan` loops every scenario; `:91-113` fixture-derived agents,
  mock label `scripted-inference`, `system2={"enabled": false, "note": …}`, budget from
  `settings.max_context_tokens`; `consistency_ok` computed by `ConsistencyChecker`; tracked summaries
  re-stamped at `d7c4671` (`dirty=false`).
- **T4 D25 generator label** — `benchmarks/results/measurement-v2.json` diff is exactly one line
  (`"bench/measurement_v2.py"` → `"benchmarks/harness/measurement_v2.py"`), every other byte
  identical. **The last red unit test is now green.**
- **T5 test gaps** — `tests/unit/test_d37_cli.py` (`CliRunner`: main + every command `--help`, temp
  `gen-world`, replay argument handling), `tests/unit/test_d37_graph_units.py` +
  `tests/unit/test_d37_telemetry.py` (`ImmutableMigrationError`, `TraceWriter`, `invariants.CHECKS`
  consumer, stale invariant strings fixed).
- **T6 query parity** — `graph/repository.py:84,142,209` use `read_query("world_state"/"graph_version"/
  "agent_keys")`; `graph/writer.py:116,128,130,136-137,196` use static templates; new
  `graph/cypher/read/{world_state,graph_version,agent_keys}.cypher` and
  `graph/cypher/write/{G1_replay_check,G2_read_graph_version,G3_graph_version_eq,
  G4_graph_version_ge,G5_bump_graph_version,L5_seal_tick}.cypher`; the `=`/`>=` guard is two static
  templates (`G3`/`G4`).

Source files: `cli/commands/{bench,common,gen_world,run}.py`, `domain/invariants.py`,
`graph/{repository,writer}.py`, new `graph/cypher/{read,write}/*`, `simulation/scripted.py`,
`Makefile`, `benchmarks/results/**` (re-stamp + `measurement-v2.json` label regeneration). Tests:
`tests/unit/test_d37_{cli,bench,graph_units,telemetry}.py`, `tests/integration/test_d37_{cli_parity,
gen_world}.py`, `tests/unit/test_batching.py`, `tests/unit/test_scripted_adapter.py`. Gate numbers:
unit/contract/e2e **`671 passed`** (no failures — D25 green), focused D37 unit `102 passed`,
integration/concurrency `112 passed` against real Neo4j 5.26 (focused D37 integration `2 passed`),
ruff/format/`mypy --strict` clean, `make audit` `0 fail` (fresh-worktree DOCX WARN only). **No provider
arm.**

**Human approval.** `approvals.mjs merge-approve` record `M-mxv4otx7-5fee` (`--gate D37`), approved by
**human** under the **standing owner delegation of 2026-12-19**, bound to
`feature/d37-cli-parity@2701c66e84dffea64738f65ce380319c11512da0`;
`merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `9ba5de96da47a7280519490d1f0c99a1fd058d41`
(`--no-ff` of `feature/d37-cli-parity` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d37-cli-parity^{tree}
35204d8025b5a6392ea2e42a10eda0cda35d4a82  (merge tree == branch tree)
35204d8025b5a6392ea2e42a10eda0cda35d4a82
$ git diff --name-only 6fb0c7a 2701c66
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `5a001cf..9ba5de9`. **Post-merge CI: pending
verification** (owner to supply).

**Post-merge.** `.worktrees/d37-cli-parity` removed; branch `feature/d37-cli-parity` merged and
deleted; `.worktrees/chore-d37` (branch `chore/d37`) created; **cleanup-D37 opened**. D37 closed.
**Next and final roadmap action: cleanup-D37, then the quick provider run** (`BACKLOG.md` § D17,
owner decision 2026-12-19).

---

## cleanup-D37 acceptance and merge record (architect, cleanup Round 82)

**Auditor verdict.** `AUDIT_REPORT.md` Round 82 (`Gate: cleanup-D37`), audited commit
`f31397f4d66c077c23155ce9532ba7e2af18800a`, branch tip `95b8303dc3101e5ee71279b0d7f033331a554aad`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`,
`Benchmark: neutral — no re-stamp`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.
Branch based at `61118dc`; clean; `contains main=yes`.

**Cleanup scope.** Docs-only: `TECH_DEBT.md` (+**TD-043** `repository.neighbours_s2` dead reader;
+**TD-044** inline-Cypher exceptions `migrations.py`/`maintenance.py`/`seed.py`/`conflict_suite.py`;
**TD-017 marked DONE** — the `_get_observations` tuple-unpack bug in `scripted.py` was fixed by D37's
`ScriptedAdapter` rewrite; **TD-014/TD-015/TD-040** refreshed to post-D37 line numbers) and
`CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`, `Waiver: none`), plus `AUDIT_REPORT.md`.
No `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `automation/**`, `tools/**`, `Makefile`,
thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md` change; no cleanup deletion or refactor.

**Human approval.** `approvals.mjs merge-approve` record `M-mxv4sgks-53d1` (`--gate cleanup-D37`),
approved by **human** under the **standing owner delegation of 2026-12-19**, bound to
`chore/d37@95b8303dc3101e5ee71279b0d7f033331a554aad`;
`merge-gate.sh --require-human-approval chore/d37` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `6605b8ab30048397ca3c5426cc60786752f756c4`
(`--no-ff` of `chore/d37` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d37^{tree}
a6c4e336556caa328beb599bd6ea463efcfcd620  (merge tree == branch tree)
a6c4e336556caa328beb599bd6ea463efcfcd620
$ git diff --name-only f31397f 95b8303
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `61118dc..6605b8a`. **Post-merge CI: pending
verification** (owner to supply).

**Post-merge.** `.worktrees/chore-d37` removed; branch `chore/d37` merged and deleted. **No active
gate. Slide-truth roadmap complete.** Next action per the owner's standing decision (reaffirmed
twice): **the quick provider run** — one fresh recorded pair on a clean tree (`deepseek-flash`,
80 ticks, seed 42, resolved model id, `dirty=false`), an observability check, not a gate claim
(`BACKLOG.md` § D17).

---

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

## Where this gate starts (read from the tree 2026-12-20, `main` @ `b3bc07d`, survey in [`SRC_SURVEY.md`](../SRC_SURVEY.md))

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

## cleanup-D43 acceptance and merge record (architect, cleanup Round 84)

**Auditor verdict.** `AUDIT_REPORT.md` Round 84 (`Gate: cleanup-D43`), audited commit
`bfd84ba1ccce42279042afdce5f4cd62bf45a563`, branch tip `657dfb54fc1715eebc61bc3795a127f1d981d4c6`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Benchmark: neutral — no re-stamp`, `Blockers: none`, `Required remediation: none`. Branch based at
`8016eaf`; clean; `contains main=yes`.

**Cleanup scope.** Docs-only: `TECH_DEBT.md` (+**TD-045** `to_validated_actions(..., dropped=None)`
silently discards drop-eligible proposals when no sink list is passed; +**TD-046** the
`E_PREDICATE_NOT_ALLOWED` repair hint still describes the other predicates after D43 made them
drop-eligible; **TD-011 marked DONE** — the P1-5 repeat gate is wired in
`turn.py:505,581-603,1000-1013`; TD-030/TD-033/TD-034/TD-037 refreshed to post-D43 lines) and
`CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`, `Waiver: none`), plus
`AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `automation/**`, `tools/**`,
`Makefile`, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md` change; no cleanup deletion or
refactor.

**Human approval.** `approvals.mjs merge-approve` record `M-mxvotdis-c337` (`--gate cleanup-D43`),
approved by **human** under the **standing owner delegation of 2026-12-20 (autonomy roadmap)**,
bound to `chore/d43@657dfb54fc1715eebc61bc3795a127f1d981d4c6`;
`merge-gate.sh --require-human-approval chore/d43` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `853b8788be73694c94ab7448394a18743444208c`
(`--no-ff` of `chore/d43` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d43^{tree}
195d028915720e85201ae74d6b1c9bb782add08c  (merge tree == branch tree)
195d028915720e85201ae74d6b1c9bb782add08c
$ git diff --name-only bfd84ba 657dfb5
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `8016eaf..853b878`. **Post-merge CI: pending
verification** (owner to supply).

**Post-merge.** `.worktrees/chore-d43` removed; branch `chore/d43` merged and deleted. **No active
gate.** The **autonomy roadmap** begins: **D44** (day clock + deterministic daily plans, promoting D1)
promoted below.

---

---

# D44 (active) — Day clock and deterministic daily plans (autonomy roadmap #1)

**Owner decision (2026-12-20):** the autonomy roadmap (`BACKLOG.md` § "Autonomy roadmap") starts with
**D44**, promoting **D1** (day clock and daily plans — deterministic first). **Decisions (architect,
recorded under the owner's standing delegation):**
- **A1 day and phases.** `ticks_per_day = 20`; `day = tick // ticks_per_day + 1` (**derived**, never
  stored as a node); four 5-tick phases `rano` (0–4), `poludnie` (5–9), `wieczor` (10–14), `noc`
  (15–19). The S1 prompt gains a top line `DZIEN <n> | faza=<phase>` right after the `SIM …` header.
- **A2 plan template (deterministic, no provider).** At the start of each day, for every agent,
  generate **0–1** planned task with `derive_seed(session_seed, day, agent)` from three archetypes:
  `talk` ("Porozmawiaj z <agent>" — target another agent in the fixture), `visit` ("Odwiedź
  <location>" — a fixture location), and `free` (no task — the mandatory free/social day). Only
  archetypes solvable with existing verbs (`SPEAK_TO`, `MOVE_TO`; no "deliver the herbs" until D48).
- **A3 task identity and cap.** task key `daily:<day>:<agent>:<slot>` (slot `0`, one per agent-day),
  `assignee = agent`, `created_by = planner`, `priority` fixed (5), `due_tick` = last tick of that day
  (day start + `ticks_per_day` − 1) → the existing `task_due` activation signal wakes the agent as the
  day closes. **Cap:** an agent with **≥2 open planned tasks** gets no new plan (existing seeded tasks
  do not count); an existing task with the day key makes generation a no-op (idempotent).
- **A4 `create_task` write path.** New static template `graph/cypher/write/T15_create_task.cypher`
  (MERGE a `Task` node with the A3 fields + `status='open'`, `version=1`, `created_tick=$tick` and an
  `ASSIGNED_TO` edge to the assignee; **no** Event/Fact), registered in `TEMPLATE_BY_KIND`, with a
  `_params` hook validating the fields with typed `TurnRejected`; committed by the engine through
  `TransactionGatekeeper.commit_turn(..., actions=…)` with its own `turn_namespace`/`lease_owner`
  (e.g. `planner`/`planner-worker`) — **never exposed to the LLM's action schema**, and **not**
  reachable via S2 `TASK_CREATION` (that stays refused until D47).
- **A5 engine hook.** `TickEngine.run_tick` runs the planner once per day boundary (before the turn
  loop), for all agents in sorted order; re-running a tick writes nothing new (idempotent by key);
  no provider call, no wall clock, no RNG outside `derive_seed`.
- **A6 evidence.** Prompt content changes (`DZIEN` line + planned tasks) → mock summaries re-stamped
  (`dirty=False`, diff shown) **and a fresh recorded provider pair** (base = branch base commit,
  treatment = implementation commit, 80 ticks, seed 42, `deepseek-flash`, clean tree) with the honest
  single-seed caveat; report non-`WAIT` turns, task actions, completions, degraded counts.

## Where this gate starts (read from the tree 2026-12-20, `main` @ `853b878`, survey in [`SRC_SURVEY.md`](../SRC_SURVEY.md))

- Goals come only from the fixture: `world/demo_v1.json` tasks (`created_by: world_init|narrator`);
  `simulation/worldgen.py:79` generates `task_XXXX`; `socius run` creates none.
- `WriteActionKind` already lists `create_task` (`domain/writes.py:31`) with **no template**
  (`graph/writer.py` `TEMPLATE_BY_KIND`), so a validated action would raise `E_UNSUPPORTED_KIND`.
- S2 `TASK_CREATION` is refused (`orchestrator/synthesizer.py:402`) — stays refused in D44 (D47).
- `task_due` is a live activation signal (`graph/cypher/read/activation_signals.cypher` `task_due_in`
  → `orchestrator/activation.py` scoring); a task with `due_tick` therefore wakes its assignee.
- Prompt header: `context_builder.py:177` `header = f"SIM t={ctx.tick} d={ctx.depth} mode={mode}"`;
  sections/`_assemble` at `:254-283`; the `AGENT` line carries `traits=`/`mood`/`energy`/`gold` (D39).
- Engine-initiated commit precedent: D39's per-tick character update (`tick_engine.py:349-464`) and
  S2's `commit_turn(..., actions=…)` (`synthesizer.py:239-262`, `gatekeeper.py:56-60`).
- Existing tests to respect: `tests/unit/test_queries.py` (registry: 14 checks, `T13`/`T14` present,
  `T3_assert_fact` absent), `tests/unit/test_context_builder.py` (line-prefix allowlist, budget
  truncation, determinism), `tests/e2e/test_determinism.py`, `tests/unit/test_d39_*`.

## D44-T1. Day/phase derivation and prompt line (A1)

- Add a small pure helper (e.g. `domain/day_clock.py`) with `day_for(tick)`, `phase_for(tick)`,
  `phase_window(tick)` and unit tests at the boundaries (0, 4, 5, 19, 20, 39, 40).
- `context_builder.build` renders `DZIEN <n> | faza=<phase>` as the second header line (after `SIM …`)
  in the core bucket; deterministic; the line-prefix allowlist test and the budget truncation test are
  updated deliberately; re-render byte-identical.

## D44-T2. Deterministic daily plan template (A2, A3)

- Pure planner function: `(session_seed, day, agent, fixture_refs) → plan | None`, using
  `derive_seed(session_seed, day, agent)` from `simulation/rng.py`; archetype picked from
  `{talk, visit, free}`; `talk`/`visit` target chosen deterministically from the fixture's agents /
  locations (excluding the agent itself); `free` creates nothing.
- Cap: ≥2 open `created_by='planner'` tasks for the agent → `None`. Idempotency: task key
  `daily:<day>:<agent>:0`.
- Tests: same seed → same plan across runs; different day or agent → different deterministic pick
  (statistically demonstrated over a table of seeds/days/agents, not a single sample); every generated
  task has a fixture-existing target; `free` days create nothing; the cap holds; a seeded task does
  not count against the cap.

## D44-T3. `create_task` write path (A4)

- `T15_create_task.cypher` + `TEMPLATE_BY_KIND["create_task"]` + `_params` hook (typed `TurnRejected`
  for missing/invalid `task_key`/`assignee`/`title`/`priority`/`due_tick`, never `ParameterMissing`),
  `ASSIGNED_TO` edge to the assignee; no version guard needed for a MERGE-create (state that).
- The LLM action schema is untouched (no `create_task` action for the model); S2 `TASK_CREATION`
  remains refused.
- Tests (integration, real Neo4j): a `create_task` action creates the Task with the A3 fields and the
  `ASSIGNED_TO` edge; re-running writes no duplicate; consistency stays green; registry test includes
  `T15`.

## D44-T4. Day-boundary planner hook (A5)

- `TickEngine.run_tick`: on `tick % ticks_per_day == 0` (before the turn loop) run the planner for all
  agents in sorted order and commit the created tasks in one engine-initiated turn
  (`planner`/`planner-worker`); skips agents with no plan; failure is recorded, never aborts the tick.
- Tests: day boundary creates tasks for all agents (cap/free respected); non-boundary ticks create
  none; replay of the same tick writes nothing new; a tick with the planner unset/disabled behaves as
  before; `graph_version` increases by exactly the number of planner commits.

## D44-T5. Regression, re-stamp and recorded provider pair (A6)

- ruff/format/`mypy --strict` clean; unit/contract/e2e green (`680 passed` before this gate);
  integration/concurrency green against real Neo4j 5.26; `make audit` 0 fail; mock summaries
  re-stamped at the implementation commit (`dirty=False`, diff shown — the `DZIEN` line and planned
  tasks are the intended prompt change).
- **Recorded provider pair**: `ab-armB-d44-base` (branch base commit) and `ab-armB-d44` (implementation
  commit), 80 ticks, seed 42, `deepseek-flash`, `--capture-rejections`, both `dirty=false`; report
  turns / degraded / multi-attempt / non-`WAIT` turns / task actions / completions vs the base arm,
  with the single-seed caveat.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` answers **A1–A9**: **A1** day/phase helper + rendered `DZIEN` line
(boundaries, determinism, allowlist/budget tests updated); **A2** planner determinism + archetype/target
validity + cap + `free` days; **A3** `T15_create_task.cypher` + `_params` typed validation + registry;
**A4** `create_task` integration (fields, `ASSIGNED_TO`, idempotent, consistency green, no LLM exposure);
**A5** day-boundary hook (all agents, once per day, replay-idempotent, failure recorded); **A6** provider
pair numbers + caveat; **A7** no regression (lint/format/mypy, unit/contract/e2e, integration/concurrency,
`make audit`); **A8** scope boundary (only `domain/{day_clock,writes,errors}.py` if needed,
`orchestrator/{context_builder,tick_engine,gatekeeper}.py`, `graph/{writer,queries}.py`,
`graph/cypher/write/T15_create_task.cypher`, `tests/**`, `benchmarks/results` re-stamp,
`benchmarks/results/external/ab-armB-d44*/summary.json`, `docs/engineering/AUDIT_ANSWERS.md`; no
`automation/**`, `world/**`, `benchmarks/harness/**`, `TASKS.md`, `BACKLOG.md`, `README.md` edit);
**A9** determinism (`tests/e2e/test_determinism.py` + repo-backed determinism + byte-identical re-render).

## Out of scope

- **D45** needs, **D46** stimulus/ambient, **D47** narrator-authored plans (`TASK_CREATION` stays
  refused), **D48** typed effects, **D49** movement realism, **D50** evaluation.
- No LLM-visible task creation; no plan for tasks needing verbs that do not exist; no new action type;
  no `gold`/economy change; no activation-threshold change; no provider call inside the planner.

## Definition of done

A1–A9 hold; every agent has a deterministic 0–1 planned task per day (or a documented `free` day and
the cap), rendered with `DZIEN n | faza=…`; tasks are created by a real `T15_create_task` write through
the gatekeeper on the day boundary (idempotent, capped, solvable); the recorded provider pair and the
mock re-stamp show the effect; `make audit` 0 fail; the auditor's PASS is the only thing that closes D44.

---

## D44 acceptance and merge record (architect, Round 85)

**Auditor verdict.** `AUDIT_REPORT.md` Round 85 (`Gate: D44`), audited commit
`26b67c53b7003dc1d3c95bfa03806d9fef8f476a`, branch tip `2b046b7a3628e9e4417df4e056ea43d16db6d944`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`. Branch based on `e6c9f58`; clean; `contains main=yes`.

**What shipped.** Day clock and deterministic daily plans (autonomy roadmap #1, promoting D1;
decisions A1–A6):
- **T1 day/phase + prompt line (A1)** — `domain/day_clock.py:55-83` `day_for(tick)=tick//20+1`,
  `phase_for` (`rano` 0–4, `poludnie` 5–9, `wieczor` 10–14, `noc` 15–19), absolute `phase_window`;
  `context_builder.py` renders `DZIEN <n> | faza=<phase>` after the `SIM` header.
- **T2 deterministic plan (A2, A3)** — `day_clock.py:86-261` `plan_daily_task(session_seed, day,
  agent, fixture_refs)` uses `derive_seed(session_seed, day, agent)`; archetypes `talk`/`visit`/`free`;
  key `daily:<day>:<agent>:0`; `due_tick` = day end; cap ≥2 open planned tasks; targets validated
  against the fixture.
- **T3 `create_task` write path (A4)** — `graph/cypher/write/T15_create_task.cypher` MERGE-creates the
  `:Entity:Task` (`status='open'`, `priority`, `due_tick`, `created_by`, `version`) with one
  `ASSIGNED_TO` edge and no Event/Fact; `graph/writer.py` template + typed `_params`; not exposed to
  the LLM; S2 `TASK_CREATION` still refused.
- **T4/T5 day-boundary hook (A5)** — `tick_engine.py:64-65` `planner`/`planner-worker`;
  `:192-193` invokes the planner only on `tick_id % 20 == 0` before the turn loop; `:489-586` iterates
  `sorted(self.agents)`, skips no-plan agents, commits via the gatekeeper; replay is a no-op.
- **Recorded provider pair (A6)** — base `ab-armB-d44-base` (`e6c9f58`) vs treatment `ab-armB-d44`
  (`0b6ac81`), both `dirty=false`, 80/80 ticks, seed 42, `DeepSeek-V4.1-Flash`:

| | turns | degraded | multi-attempt | actions | completed tasks |
|---|---|---|---|---|---|
| base | 25 | 6 | 7 | `BEGIN_TASK` 2, `COMPLETE_TASK` 2, `SPEAK_TO` 11, `WAIT` 9 | 2 |
| **treatment** | **32** | **1** | 10 | `BEGIN_TASK` **9**, `COMPLETE_TASK` **4**, `SPEAK_TO` 11, `WAIT` 7 | **4** |

  More turns, fewer degraded, and a real jump in task activity (the daily plan gives agents goals
  nobody authored). Single seed, single provider — no distribution claim.

Source files: `domain/day_clock.py` (new), `graph/cypher/write/T15_create_task.cypher` (new),
`graph/writer.py`, `orchestrator/{context_builder,tick_engine}.py`. Tests: `tests/unit/test_d44_day_clock.py`
(361), `test_d44_storage.py` (302), `test_d44_tick.py` (738), `tests/integration/test_d44_planner.py`
(486), plus context-builder/registry updates. Gate numbers: unit/contract/e2e **`815 passed`**,
integration/concurrency **`121 passed`** on real Neo4j 5.26, ruff/format/`mypy --strict` clean,
`make audit` 0 fail (DOCX mtime WARN only). Mock summaries re-stamped; both arm summaries tracked.

**Human approval.** `approvals.mjs merge-approve` record `M-mxvql2ep-c127` (`--gate D44`), approved by
**human** under the **standing owner delegation of 2026-12-20 (autonomy roadmap)**, bound to
`feature/d44-day-clock@2b046b7a3628e9e4417df4e056ea43d16db6d944`;
`merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `15a965354a5c894cea62b5fd8b8571bd07fe9f44`
(`--no-ff` of `feature/d44-day-clock` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d44-day-clock^{tree}
fe2064d37e0df24c657c93b2798824b364350f27  (merge tree == branch tree)
fe2064d37e0df24c657c93b2798824b364350f27
$ git diff --name-only 26b67c5 2b046b7
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `e6c9f58..15a9653`. **Post-merge CI: pending
verification** (owner to supply).

**Post-merge.** `.worktrees/d44-day-clock` removed; branch `feature/d44-day-clock` merged and deleted;
`.worktrees/chore-d44` (branch `chore/d44`) created; **cleanup-D44 opened**. Autonomy roadmap
continues with **D45** (needs drive behaviour) after cleanup-D44.

---

## cleanup-D44 acceptance and merge record (architect, cleanup Round 86)

**Auditor verdict.** `AUDIT_REPORT.md` Round 86 (`Gate: cleanup-D44`), audited commit
`4fba1b95a342121cae4a6c1e7244c5930db6d606`, branch tip `1805c1d904d1a176c11cc008ee5f2e2f0c4a0b50`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Benchmark: neutral — no re-stamp`, `Blockers: none`, `Required remediation: none`. Branch based at
`e16f54c`; clean; `contains main=yes`.

**Cleanup scope.** Docs-only: `TECH_DEBT.md` (+**TD-047** `writer.py:417` the `_params` optional tuple
gained `"task_id"` in D44 but no template references `$task_id`; +**TD-048** `_OPEN_TASK_STATUSES`
duplicated between `tick_engine.py` and `day_clock.py`; TD-005/TD-034/TD-035/TD-036/TD-040 refreshed
for D44's shifted lines) and `CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`,
`Waiver: none`), plus `AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`,
`automation/**`, `tools/**`, `Makefile`, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md` change;
no cleanup deletion or refactor.

**Human approval.** `approvals.mjs merge-approve` record `M-mxvqq2ax-e4e5` (`--gate cleanup-D44`),
approved by **human** under the **standing owner delegation of 2026-12-20 (autonomy roadmap)**,
bound to `chore/d44@1805c1d904d1a176c11cc008ee5f2e2f0c4a0b50`;
`merge-gate.sh --require-human-approval chore/d44` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `9231a06a4d9a94a209e0b895e8552b05e9f92c3c`
(`--no-ff` of `chore/d44` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d44^{tree}
2cf6a53dbabce71e9d92eb162f95d15b4cd812dd  (merge tree == branch tree)
2cf6a53dbabce71e9d92eb162f95d15b4cd812dd
$ git diff --name-only 4fba1b9 1805c1d
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `e16f54c..9231a06`. **Post-merge CI: pending
verification** (owner to supply).

**Post-merge.** `.worktrees/chore-d44` removed; branch `chore/d44` merged and deleted. **D45** (needs
drive behaviour) promoted below.

---

---

# D45 (active) — Needs drive behaviour (autonomy roadmap #2)

**Owner decision (2026-12-20):** autonomy roadmap #2 (`BACKLOG.md` § "Autonomy roadmap"), under the
standing delegation. **Decisions (architect, recorded explicitly):**
- **N1 needs model (exact).** Two new needs on the Agent node, both satisfaction ∈ `[0, 1]`, missing
  value defaults to **0.5**: `social` and `purpose`. Per tick, per agent (pure function, same shape as
  D39 `character_tick`):
  - `social' = clamp01(social − 0.03 + 0.20 · [agent participated in a committed SPEAK_TO this tick, as
    speaker or named target — at most once per tick])`;
  - `purpose' = clamp01(purpose − 0.02 + 0.30 · [agent committed COMPLETE_TASK this tick] + 0.15 ·
    [agent committed BEGIN_TASK this tick])`;
  - `energy` and `mood` keep the D39 rules unchanged; everything rounded to 4 dp.
- **N2 storage.** Extend `graph/cypher/write/T14_character_tick.cypher` to write `a.social = $social`
  and `a.purpose = $purpose` alongside mood/energy/mood_delta (missing values `coalesce(..., 0.5)`); the
  `_params` hook validates both as finite numbers in `[0, 1]` with a typed `TurnRejected`. One
  character action per agent per tick — no new template, no new action kind.
- **N3 rendering.** `ContextBuilder._agent_line` appends `social=<v>|purpose=<v>` (2 dp, fixed order,
  only when the prop is present) after the existing `mood`/`energy`/`gold`/`traits` fields; a slice
  without the props renders exactly as before.
- **N4 activation.** `graph/cypher/read/activation_signals.cypher` returns
  `coalesce(a.social, 0.5) AS social, coalesce(a.purpose, 0.5) AS purpose`; `AgentSignals` gains
  `social`/`purpose` (default 0.5); `ActivationScheduler._score` adds
  `need_pressure = clamp01(max((0.3 − social)/0.3, (0.3 − purpose)/0.3, 0))`, contribution
  `NEED_WEIGHT (1.0) × need_pressure`, reason `"needs"` when that contribution ≥ **0.1** (the mood
  gate style). All existing weights, gates and `DEFAULT_THRESHOLD = 1.0` stay unchanged — a fully
  deprived need (0.0) reaches the threshold alone; partial deficits combine with recency/other signals.
- **N5 determinism.** No RNG, no wall clock; repo-backed determinism test updated to include the new
  props and activation reasons; digest unchanged.
- **N6 evidence.** Prompt content changes (`social=`/`purpose=` in the AGENT line) → mock summaries
  re-stamped (`dirty=False`, diff shown) **and a fresh recorded provider pair** (base = branch base
  commit, treatment = implementation commit, 80 ticks, seed 42, `deepseek-flash`, clean tree) with the
  single-seed caveat: report turns, degraded, multi-attempt, non-`WAIT` turns, `"needs"` reasons.
- **N7 `D35-a` stays parked** (no `FEELS_ABOUT`/`OWNS`/`WITNESSED`/`AT_LOCATION` edge work here).

## Where this gate starts (read from the tree 2026-12-20, `main` @ `9231a06`)

- D39 character model: `domain/character.py:30-60` `character_tick(mood, energy, *, was_active,
  spoke_target_of_agent, completed_task_by_agent) -> (mood', energy', mood_delta)`; constants above it
  (`_ACTIVE_ENERGY_DECAY = 0.02`, `_RESTING_ENERGY_GAIN = 0.04`, `_MOOD_DRIFT = 0.05`,
  `_EVENT_MOOD_BONUS = 0.15`, clamps, `_round4`).
- Storage: `graph/cypher/write/T14_character_tick.cypher:1-11` (version-guarded, `a.mood`, `a.energy`,
  `a.mood_delta`, `a.updated_tick`), `graph/writer.py` `_params` validation for `character_tick`,
  `orchestrator/tick_engine.py` per-tick character commit (`char`/`char-worker`, all agents, replay
  idempotent).
- Rendering: `orchestrator/context_builder.py` `_agent_line` (mood/energy/gold/traits, D39);
  allowlist/budget tests in `tests/unit/test_context_builder.py`.
- Activation: `graph/cypher/read/activation_signals.cypher` (`mood_delta`, `task_due_in`,
  `co_located`, think clock), `orchestrator/activation.py:22-28` `SIGNAL_WEIGHTS`
  (`mood_delta: 1.0`), `:197-234` `_score`, `:38` `AgentSignals`; `tick_engine.py` `_signals` mapping.
- D44 added `domain/day_clock.py` and the day-boundary planner — D45 does not change them.
- Tests to respect: `tests/unit/test_d39_character.py`, `test_d39_tick.py`, `test_d39_storage.py`,
  `tests/integration/test_d39_character.py`, `tests/unit/test_activation_signals.py`,
  `tests/unit/test_activation.py`, `tests/e2e/test_determinism.py`.

## D45-T1. Needs in the pure character model (N1)

- Extend (or add beside) `character_tick` to take `social`/`purpose` and the tick's action facts
  (`spoke_involved`, `began_task`, `completed_task`) and return `(mood', energy', mood_delta,
  social', purpose')`; keep the D39 arguments/outputs intact for existing callers/tests (add a new
  function or defaulted params — state which).
- Unit tests: decay per tick; +0.20 on `SPEAK_TO` participation (once per tick when both speaker and
  target); +0.30 `COMPLETE_TASK` / +0.15 `BEGIN_TASK`; clamps at 0/1; 4-dp rounding; energy/mood
  unchanged from D39.

## D45-T2. Storage through T14 (N2)

- `T14_character_tick.cypher` writes `a.social`/`a.purpose` (coalesce 0.5 when absent), same
  expected-version guard; `writer.py` `_params` validates both in `[0, 1]` (missing/None →
  `E_SCHEMA_MISSING_FIELD`, bad/non-finite/out-of-range → `E_SCHEMA_TYPE`, typed `TurnRejected`).
- Tests: unit validation cases; integration: one character turn writes the new props and bumps
  `version`; a slice/agent without the props defaults to 0.5; replay writes nothing.

## D45-T3. Needs rendered in the AGENT line (N3)

- `_agent_line` appends `social=<v>|purpose=<v>` (2 dp) when present, after `traits=`; absent → old
  line byte-identical; determinism/byte-identical re-render.
- Tests: D39/D44 context-builder fixtures updated for the new fields; a slice without props renders
  the old line; the S1 budget truncation test re-checked (core line grew).

## D45-T4. Needs drive activation (N4)

- `activation_signals.cypher` returns `social`/`purpose`; `AgentSignals`/`tick_engine._signals` map
  them; `_score` adds the `need_pressure` contribution and the `"needs"` reason; existing weights,
  gates and threshold untouched.
- Tests (`tests/unit/test_activation_signals.py` + new): satisfied needs contribute 0 (no `"needs"`
  reason); a deficit ≥ threshold on one need wakes the agent alone; partial deficits combine (e.g.
  need + recency); the `"needs"` reason appears; `activation_signals` integration read returns real
  values from the graph; existing mood/task_due/co-location tests stay green.

## D45-T5. Regression, re-stamp and recorded provider pair (N6)

- ruff/format/`mypy --strict` clean; unit/contract/e2e green (`815 passed` before this gate);
  integration/concurrency green against real Neo4j 5.26 (121+); `make audit` 0 fail; mock summaries
  re-stamped at the implementation commit (`dirty=False`, diff shown — the AGENT line grew); repo-backed
  determinism test green.
- **Recorded provider pair**: `ab-armB-d45-base` (branch base `9231a06`) and `ab-armB-d45`
  (implementation commit), 80 ticks, seed 42, `deepseek-flash`, `--capture-rejections`, both
  `dirty=false`; report turns / degraded / multi-attempt / non-`WAIT` turns / actions / completions vs
  the base arm and the `B_d44` reference, with the single-seed caveat.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` answers **A1–A9**: **A1** T1 needs model rules/clamps/rounding +
energy/mood unchanged; **A2** T2 `T14` extension + `_params` typed validation + integration write;
**A3** T3 rendered `social=`/`purpose=` (present/absent, deterministic, budget test updated);
**A4** T4 activation signal + `need_pressure` scoring + `"needs"` reason + unchanged existing weights;
**A5** N7 (`D35-a` untouched) and no new template/kind; **A6** provider pair numbers + caveat;
**A7** no regression (lint/format/mypy, unit/contract/e2e, integration/concurrency, `make audit`);
**A8** scope boundary (only `domain/character.py`, `graph/cypher/{write/T14_character_tick,read/activation_signals}.cypher`,
`graph/writer.py`, `orchestrator/{context_builder,activation,tick_engine}.py`, `tests/**`,
`benchmarks/results` re-stamp, `benchmarks/results/external/ab-armB-d45*/summary.json`,
`docs/engineering/AUDIT_ANSWERS.md`; no `automation/**`, `world/**`, `benchmarks/harness/**`,
`TASKS.md`, `BACKLOG.md`, `README.md` edit); **A9** determinism (`tests/e2e/test_determinism.py` +
repo-backed determinism incl. the new props and reasons).

## Out of scope

- **D46** stimulus loop/ambient world, **D47** narrator plans, **D48** effects/economy, **D49** movement,
  **D50** evaluation; **D35-a** edge kinds; new agent action types; changing `DEFAULT_THRESHOLD` or any
  existing weight; `gold`; day-clock/planner behaviour from D44; `mood`/`energy` rule changes.

## Definition of done

A1–A9 hold; `social`/`purpose` evolve deterministically each tick (coalesce 0.5 default), are written
by the extended `T14` template under the version guard with typed validation, are rendered in the AGENT
line, and feed a live `"needs"` activation contribution that can wake a deprived agent without touching
existing signal weights; the recorded provider pair and mock re-stamp show the effect; `make audit`
0 fail; the auditor's PASS is the only thing that closes D45.

---

---

## D45 acceptance and merge record (architect, Round 87)

**Auditor verdict.** `AUDIT_REPORT.md` Round 87 (`Gate: D45`), audited commit
`08ff89287befdce6637d2a95e0a0a1970badf6a2`, branch tip `dc5aa0135ca131c30da61a05323f799b4c9bef2b`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`. Branch based on `982708b`; clean; `contains main=yes`.

**What shipped.** Needs drive behaviour (autonomy roadmap #2; decisions N1–N7):
- **T1 needs model (N1)** — `domain/character.py` extended: `social`/`purpose` ∈ `[0,1]` (default 0.5),
  `social' = clamp01(social − 0.03 + 0.20·[SPEAK_TO participation once])`,
  `purpose' = clamp01(purpose − 0.02 + 0.30·[COMPLETE_TASK] + 0.15·[BEGIN_TASK])`; D39 mood/energy rules
  unchanged; 4-dp rounding; pure, no RNG.
- **T2 storage (N2)** — `graph/cypher/write/T14_character_tick.cypher` writes `a.social`/`a.purpose`
  (coalesce 0.5) alongside mood/energy/mood_delta; `graph/writer.py` `_params` validates both ∈ `[0,1]`
  with typed `TurnRejected`; one character action per agent per tick, no new template/kind.
- **T3 rendering (N3)** — `orchestrator/context_builder.py` `_agent_line` appends
  `social=<v>|purpose=<v>` (2 dp) when present; absent → old line byte-identical.
- **T4 activation (N4)** — `activation_signals.cypher` returns social/purpose; `orchestrator/activation.py`
  adds `need_pressure = clamp01(max((0.3−social)/0.3, (0.3−purpose)/0.3, 0))`, weight 1.0, reason
  `"needs"` when contribution ≥ 0.1; existing weights/gates/threshold untouched.
- **T5 evidence (N6)** — mock summaries re-stamped and a recorded provider pair:
  base `ab-armB-d45-base` (`9231a06`) vs treatment `ab-armB-d45` (`d9ef0c8`), both `dirty=false`,
  80/80 ticks, seed 42, `DeepSeek-V4.1-Flash`:

| | turns | degraded | multi-attempt | attempts | `SPEAK_TO` | `BEGIN_TASK` | `COMPLETE_TASK` | `WAIT` |
|---|---|---|---|---|---|---|---|---|
| base | 26 | 1 | 4 | 30 | 11 | 6 | 3 | 5 |
| **D45** | 28 | **0** | 4 | 32 | **13** | 5 | 2 | 7 |

  Honest read: more turns, more speech, zero degraded, multi-attempt unchanged — task completions did
  **not** rise (3→2); single seed, single provider, no distribution claim.

**N7** `D35-a` untouched. Gate numbers: unit/contract/e2e **`876 passed`**, integration/concurrency
**`127 passed`** on real Neo4j 5.26, ruff/format/`mypy --strict` clean, `make audit` `0 fail`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxvucayf-10cf` (`--gate D45`), approved by
**human** under the **standing owner delegation of 2026-12-20 (autonomy roadmap)**, bound to
`feature/d45-needs@dc5aa0135ca131c30da61a05323f799b4c9bef2b`;
`merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `742cd2f17d6f1b0e91d0e48bc848cd52b67e397e`
(`--no-ff` of `feature/d45-needs` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d45-needs^{tree}
bcbef31ba0b4fe77151486a7ebfa661b393cc076  (merge tree == branch tree)
bcbef31ba0b4fe77151486a7ebfa661b393cc076
$ git diff --name-only 08ff892 dc5aa01
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `982708b..742cd2f`. **Post-merge CI: BLOCKED on GitHub
Actions billing** — since 2026-12-19T23:30:55Z every run fails with 0 executed steps and the
annotation *"The job was not started because recent account payments have failed or your spending
limit needs to be increased"*; owner action needed; local clean-clone re-run of every CI job is green.

**Post-merge.** `.worktrees/d45-needs` removed; branch `feature/d45-needs` merged and deleted;
`.worktrees/chore-d45` (branch `chore/d45`) created; **cleanup-D45 opened**. Autonomy roadmap
continues with **D46** (stimulus loop + ambient world) after cleanup-D45. Housekeeping note: the
D45-opening commit `6bfe748` had corrupted `TASKS.md` (a heredoc leaked Python into the gate-history
area and dropped the index); repaired here by restoring the index from `9231a06` and cutting the junk.

---

## cleanup-D45 acceptance and merge record (architect, cleanup Round 88)

**Auditor verdict.** `AUDIT_REPORT.md` Round 88 (`Gate: cleanup-D45`), audited commit
`bb2c5f91059a80c93843ee5161fb51fb1c59395d`, branch tip `8f60ab87d427fbb5d07f1d55a7ea8253d15ecf4e`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Benchmark: neutral — no re-stamp`, `Blockers: none`, `Required remediation: none`. Branch based at
`7e4f8a3`; clean; `contains main=yes`.

**Cleanup scope.** Docs-only: `TECH_DEBT.md` (+**TD-049** unnamed literals in the D45 need-pressure
scoring at `activation.py:231-239`; TD-005/TD-034/TD-035/TD-041/TD-047/TD-048 refreshed for D45's
shifted lines) and `CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`, `Waiver: none`), plus
`AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `automation/**`, `tools/**`,
`Makefile`, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md` change; no cleanup deletion or
refactor. Auditor independently reproduced: ruff/format clean, `mypy --strict` 50 files,
unit/contract/e2e `876 passed`, integration/concurrency `127 passed` on real Neo4j 5.26,
`make audit` `0 fail`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxvuhwp3-94d2` (`--gate cleanup-D45`),
approved by **human** under the **standing owner delegation of 2026-12-20 (autonomy roadmap)**, bound
to `chore/d45@8f60ab87d427fbb5d07f1d55a7ea8253d15ecf4e`;
`merge-gate.sh --require-human-approval chore/d45` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `4c81fdf7993d3467fcdc6d0f29082de06d33910d`
(`--no-ff` of `chore/d45` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d45^{tree}
35bda465be146b3fc0770ee9d54bf830a7162bc1  (merge tree == branch tree)
35bda465be146b3fc0770ee9d54bf830a7162bc1
$ git diff --name-only bb2c5f9 8f60ab8
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `7e4f8a3..4c81fdf`. **Post-merge CI: BLOCKED on GitHub
Actions billing** (owner action needed; local clean-clone re-run of every CI job is green).

**Post-merge.** `.worktrees/chore-d45` removed; branch `chore/d45` merged and deleted. **D46**
(stimulus loop + ambient world) promoted below.

---

---

# D46 (active) — Stimulus loop and ambient world (autonomy roadmap #3)

**Owner decision (2026-12-20):** autonomy roadmap #3, under the standing delegation; promotes **D36-a**
(committed `SPEAK_TO` stimulates the target and witnesses) and the deterministic half of **D14**
(ambient world beats). **Decisions (architect, recorded explicitly):**
- **S1 committed speech stimulates (D36-a).** When a `speak` turn commits at tick *N*, the engine
  enqueues **one stimulus** `ObservationEvent` for tick *N+1* with `actor_id = speaker`,
  `target_ids = (named listener(s), witnesses)` read from the committed Event's `PARTICIPATED_IN`
  edges (new static read `graph/cypher/read/event_participants.cypher`), `payload = {"summary":
  dialogue[:200]}`, and a deterministic `event_id` from `derive_seed(session_seed, tick,
  "stimulus:" + event_key)`. A failed participant read falls back to the named target and records the
  error — it never aborts the tick. No stimulus from non-`speak` actions; re-running the tick does not
  enqueue a duplicate.
- **S2 ambient beats (D14, deterministic half).** `WorldFixture` gains an optional `ambient_beats:
  list[AmbientBeat]` (text ≤ 120 chars + a `location` key present in the fixture; default `[]`);
  `world/demo_v1.json` gains 4–6 short non-agent Polish beats. `EventKind` gains `AMBIENT =
  "ambient"` (and the `EventSeed` literal). Cadence: one beat every `ticks_per_day // 4` = **5** ticks
  (`tick % 5 == 2`), chosen deterministically by `derive_seed(session_seed, tick, "ambient")`.
  Committed through the gatekeeper (`world`/`world-worker`) by a new static template
  `graph/cypher/write/T16_ambient_beat.cypher` (key `ambient:<tick>`, `kind='ambient'`,
  `visibility='PUBLIC'`, `summary`, `source='world'`, `OCCURRED_AT` → the beat's location, **no**
  `PARTICIPATED_IN`, **no** actor from the agent roster, **no** Event-queue stimulus, **no** wake).
  Replay-idempotent (key); an empty `ambient_beats` list emits nothing.
- **S3 ambient visibility and rendering.** The Event gate in `ego_vis_d{1,2,3}.cypher` admits a
  `kind='ambient'` Event reached via `OCCURRED_AT` from a location the agent is currently at (the
  participant/perceiver rule for dialogue Events is unchanged). `context_builder._event_lines` renders
  an ambient Event without an actor as `ZDARZ t=<tick> swiat: "<summary>"` (deterministic order
  unchanged). Ambient Events do not stimulate and do not change activation.
- **S4 tests and evidence.** S1: target + witnesses activated the next tick with an `"event"` reason,
  the summary reaches the target's prompt `ZDARZENIA`, a non-participant is not stimulated, replay
  enqueues once, non-`speak` actions enqueue nothing. S2: cadence, deterministic pick, location-scoped
  visibility, no wake, no `PARTICIPATED_IN`, replay no-op, empty list → nothing. Mock re-stamp and a
  fresh recorded provider pair (base = branch base commit, treatment = implementation commit) —
  prompt-affecting — with the single-seed caveat.
- **S5 not taken:** narrator-authored ambient beats (sampled; D47/D12 territory), the optional D18
  option 2 social pull (needs already cover social drive), `D35-a`.

## Where this gate starts (read from the tree 2026-12-20, `main` @ `4c81fdf`)

- Committed speech today writes `T2_speak.cypher` (Event + `PARTICIPATED_IN` `actor`/`listener`/
  `witness` from D35-T2, `OCCURRED_AT` → location) and the dispatch `SPEAK` command, but nothing
  re-enters the event queue: `tick_engine.py` ingests only adapter rows (`drain_external_events`);
  `_signals` event_agents comes from frozen queue events only (`activation.py` `event_agents`).
- D36-T6 plumbing: `tick_engine` builds `ObservationEvent(kind="SYSTEM", source="adapter", …)` rows
  (summary → `payload`, `target_ids`, `location_id`) and `TurnRunner.prepare` merges this tick's
  observations for `actor or target` into the prompt `ZDARZENIA`; `context_builder._event_lines`
  renders `ZDARZ t=… actor->target: "summary"`.
- D35-T2 witness edges: `T2_speak.cypher:24-37` records co-located `witness` `PARTICIPATED_IN` edges;
  no reader returns an Event's participants today.
- Event vocabulary is closed: `domain/enums.py:105-112` `EventKind` (7 values), `EventSeed.kind`
  literal in `domain/ontology.py:191-193`; `WorldFixture` is `extra="forbid"` (`ontology.py`), so the
  fixture field must be declared in the schema.
- Event gate in `ego_vis_d{1,2,3}.cypher` is participants/perceivers only (D35-T2 tightening);
  `Location` hop-2 list includes `OCCURRED_AT` (`domain/predicates.py:58`).
- `context_builder._event_lines` expects `actor_key`/`target_key`; an ambient Event has neither.
- Existing tests to respect: `tests/unit/test_queries.py` (registry: 14 checks, `T13`/`T14`/`T15`
  present), `tests/unit/test_context_builder.py`, `tests/unit/test_event_queue.py`,
  `tests/unit/test_d36_tick.py`, `tests/integration/test_d35_witness.py`, `tests/e2e/test_determinism.py`.

## D46-T1. Committed `SPEAK_TO` re-enters the queue (S1)

- After the turn loop (before `writer.seal_tick`), for each committed `speak` command of the tick,
  read the Event's participants (new `read/event_participants.cypher`: listener(s) + witnesses,
  excluding the speaker) and ingest one stimulus row for the **next** tick with the deterministic
  `event_id`, `actor_id = speaker`, `target_ids`, `payload={"summary": dialogue[:200]}`; fall back to
  the named target on read failure and record `signal_errors`-style diagnostics (never abort).
- Tests: unit (stimulus built with the right targets/id/summary; non-speak → none; read failure →
  named-target fallback + recorded error; replay of the same tick → one stimulus) and integration
  (real Neo4j: witness edges are read, the target wakes next tick with reason `"event"`, prompt shows
  the summary, an unrelated agent is not stimulated).

## D46-T2. Ambient beats: fixture, event kind, template, cadence (S2)

- `domain/ontology.py` `AmbientBeat` + `WorldFixture.ambient_beats` (default `[]`) + `EventSeed` literal;
  `domain/enums.py` `EventKind.AMBIENT`; `world/demo_v1.json` 4–6 beats (text + existing location).
- `graph/cypher/write/T16_ambient_beat.cypher` + `TEMPLATE_BY_KIND["ambient_beat"]` + `_params`
  validation (typed `TurnRejected`; key `ambient:<tick>`, no `PARTICIPATED_IN`, no actor);
  `WriteActionKind` literal; engine commit on `tick % 5 == 2` through the gatekeeper
  (`world`/`world-worker`), deterministic pick by `derive_seed`, replay-idempotent.
- Tests: cadence ticks only; deterministic pick; empty list → nothing; replay writes no duplicate;
  no wake (activation plan unchanged); integration: Event stored with `kind='ambient'`, `OCCURRED_AT`
  at the beat's location, zero `PARTICIPATED_IN`.

## D46-T3. Ambient visibility and rendering (S3)

- `ego_vis_d{1,2,3}.cypher` Event gate admits `kind='ambient'` reached via `OCCURRED_AT` from the
  agent's current location; dialogue Events keep the participants/perceivers rule.
- `_event_lines` renders ambient Events as `ZDARZ t=<tick> swiat: "<summary>"`; ordering deterministic.
- Tests: an agent at the beat's location sees it in its prompt (`ZDARZ … swiat:`), an agent elsewhere
  does not; ambient never appears as `PRAWDA`/`PRZEKONANIA`/`KRAW`; determinism/byte-identical render.

## D46-T4. Regression, re-stamp and recorded provider pair (S4)

- ruff/format/`mypy --strict` clean; unit/contract/e2e green (`876 passed` before this gate);
  integration/concurrency green against real Neo4j 5.26 (127+); `make audit` 0 fail; mock summaries
  re-stamped (`dirty=False`, diff shown).
- **Recorded provider pair**: `ab-armB-d46-base` (branch base `4c81fdf`) and `ab-armB-d46`
  (implementation commit), 80 ticks, seed 42, `deepseek-flash`, `--capture-rejections`, both
  `dirty=false`; report turns / degraded / multi-attempt / `SPEAK_TO` / replies within 1–2 ticks /
  ambient events per run, with the single-seed caveat.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` answers **A1–A9**: **A1** T1 stimulus construction (participants
read, deterministic id, summary, non-speak none, replay once, fallback on read error); **A2** T1
integration (target/witness woken next tick with `"event"`, prompt summary, non-participant
unaffected); **A3** T2 ambient fixture/enum/template/cadence (typed validation, no `PARTICIPATED_IN`,
no actor, replay-idempotent, empty list); **A4** T3 visibility (same-location sees, elsewhere does
not) and rendering `ZDARZ … swiat:`; **A5** S5 boundaries (no narrator-authored beats, no social pull,
`D35-a` untouched, activation weights unchanged); **A6** provider pair numbers + caveat; **A7** no
regression (lint/format/mypy, unit/contract/e2e, integration/concurrency, `make audit`); **A8** scope
boundary (only `domain/{enums,ontology,writes,errors?}.py`, `orchestrator/{context_builder,tick_engine,
activation?}.py`, `graph/{writer,queries,repository?}.py`, `graph/cypher/read/{event_participants,
ego_vis_d1,ego_vis_d2,ego_vis_d3}.cypher`, `graph/cypher/write/T16_ambient_beat.cypher`,
`world/demo_v1.json` (beats only), `tests/**`, `benchmarks/results` re-stamp,
`benchmarks/results/external/ab-armB-d46*/summary.json`, `docs/engineering/AUDIT_ANSWERS.md`; no
`automation/**`, `benchmarks/harness/**`, `TASKS.md`, `BACKLOG.md`, `README.md` edit); **A9**
determinism (`tests/e2e/test_determinism.py` + repo-backed determinism incl. stimulus ids and ambient
picks).

## Out of scope

- **D47** narrator-authored plans, **D48** typed effects, **D49** movement realism, **D50**
  evaluation/dialogue quality; **D35-a**; narrator-authored ambient beats (S2/D14's sampled half);
  D18 option 2 social pull; activation-weight or threshold changes; `gold`; task/plan content from
  D44; needs from D45.

## Definition of done

A1–A9 hold; a committed `SPEAK_TO` wakes its target and witnesses on the next tick and their prompt
carries the summary; ambient beats are deterministic, fixture-driven, location-visible, never wake
anyone and never puppet an agent; replay is idempotent; the recorded provider pair and mock re-stamp
show the effect; `make audit` 0 fail; the auditor's PASS is the only thing that closes D46.

---

## D46 acceptance and merge record (architect, Round 89)

**Auditor verdict.** `AUDIT_REPORT.md` Round 89 (`Gate: D46`), audited commit
`d1476a472a1da682600f0c5f2daaeeef19a17203`, branch tip `c3b4969bca695da25d5657b96678bbd5921c9d82`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`. Branch based on `81fa473`; clean; `contains main=yes`.
The only WARN is the documented fresh-worktree DOCX mtime artefact.

**What shipped.** Stimulus loop and ambient world (autonomy roadmap #3; decisions S1–S5; promotes
D36-a and the deterministic half of D14):
- **T1 committed `SPEAK_TO` stimulates (S1)** — `orchestrator/tick_engine.py:462-514`
  `_ingest_speech_stimuli` runs after the turn loop and before `seal_tick` (`:329`); only `SpeakTo`
  actions enqueue; the participants (`listener` + `witness` edges) are read via the new static
  `graph/cypher/read/event_participants.cypher`; one deterministic next-tick `ObservationEvent`
  (content-derived id, `payload={"summary": dialogue[:200]}`), fallback to the named target on read
  failure; replay enqueues once. Real-Neo4j tests `tests/integration/test_d46_stimulus.py:196,237`
  verify the next-tick stimulus, targets `("barris","marta")` from listener+witness edges, the
  `"event"` activation reason, the summary in the target's `ZDARZENIA`, and a non-participant
  unaffected.
- **T2 ambient beats (S2)** — `domain/enums.py:107` `EventKind.AMBIENT`; `domain/ontology.py:189-217`
  `AmbientBeat` (1–120 chars, key validation) + `EventSeed` `"ambient"`; `world/demo_v1.json` beats;
  new `graph/cypher/write/T16_ambient_beat.cypher` + `TEMPLATE_BY_KIND` + typed `_params`; engine
  commit on `tick % 5 == 2` through the gatekeeper (`world`/`world-worker`), deterministic pick by
  `derive_seed`, key `ambient:<tick>`, no `PARTICIPATED_IN`, no agent actor, no wake, replay-idempotent.
- **T3 visibility + world voice (S3)** — `ego_vis_d{1,2,3}.cypher` keep the dialogue
  participant/perceiver gate and admit `kind='ambient'` via `OCCURRED_AT` from the agent's current
  location; `context_builder._event_lines` renders ambient as `ZDARZ t=<tick> swiat: "<summary>"`.
- **T4 evidence (S4)** — mock summaries re-stamped at `2bd1684` (`dirty=false`) and a fresh recorded
  provider pair: base `ab-armB-d46-base` (`4c81fdf`) vs treatment `ab-armB-d46` (`2bd1684`), both
  `dirty=false`, 80/80 ticks, seed 42, `DeepSeek-V4.1-Flash`:

| | turns | degraded | multi-attempt | `SPEAK_TO` | `BEGIN_TASK` | `COMPLETE_TASK` | `WAIT` |
|---|---|---|---|---|---|---|---|
| base | 33 | 5 | 11 | 13 | 6 | 2 | 9 |
| **D46** | **60** | **4** | 36 | **22** | 9 | 3 | 23 |

  The stimulus loop nearly doubles turns (33→60) and `SPEAK_TO` (13→22) — speech now wakes its
  audience. The multi-attempt jump (11→36) is more attempts chasing the `dialogue`/schema class;
  degraded stayed flat (5→4). Single seed, single provider — no distribution claim.
- **S5 boundaries** — no narrator-authored beats, no social pull, `D35-a` untouched, `activation.py`
  unchanged.

Source files: `domain/{__init__,enums,ontology,writes}.py`, `graph/cypher/read/{ego_vis_d1,ego_vis_d2,
ego_vis_d3,event_participants}.cypher`, `graph/cypher/write/T16_ambient_beat.cypher`,
`graph/{repository,writer}.py`, `orchestrator/{context_builder,tick_engine}.py`, `world/demo_v1.json`
(beats only). Tests: `tests/unit/test_d46_{stimulus,tick,ambient}.py`,
`tests/integration/test_d46_{stimulus,ambient,visibility}.py`, plus `test_turn_pipeline.py` and
`test_queries.py` updates. Gate numbers: unit/contract/e2e green, integration/concurrency
**`134 passed`** on real Neo4j 5.26, ruff/format/`mypy --strict` clean, `make audit` `0 fail`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxvyjkxb-3636` (`--gate D46`), approved by
**human** under the **standing owner delegation of 2026-12-20 (autonomy roadmap)**, bound to
`feature/d46-stimulus-loop@c3b4969bca695da25d5657b96678bbd5921c9d82`;
`merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `f992262c4d308f86589f74220444e64ce38a3634`
(`--no-ff` of `feature/d46-stimulus-loop` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d46-stimulus-loop^{tree}
8f7f140726f3974bf6d4188fcff611e035077dfd  (merge tree == branch tree)
8f7f140726f3974bf6d4188fcff611e035077dfd
$ git diff --name-only d1476a4 c3b4969
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `81fa473..f992262`. **Post-merge CI: BLOCKED on GitHub
Actions billing** (owner action needed; local clean-clone re-run of every CI job is green; the CI
on-demand/cheap rider is planned for D47).

**Post-merge.** `.worktrees/d46-stimulus-loop` removed; branch `feature/d46-stimulus-loop` merged and
deleted; `.worktrees/chore-d46` (branch `chore/d46`) created; **cleanup-D46 opened**. **Owner hold
(2026-12-20):** after cleanup-D46 the autonomy roadmap **pauses** — D47–D50 (and the D47 CI rider) are
**not authorized** until the owner gives an explicit pass.

---

## cleanup-D46 acceptance and merge record (architect, cleanup Round 90)

**Auditor verdict.** `AUDIT_REPORT.md` Round 90 (`Gate: cleanup-D46`), audited commit
`73c751768546ed4f134d5471920110105d5f6cd4`, branch tip `42a08d63f2ea04fee6d3c4a490842fca8029532b`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Benchmark: neutral — no re-stamp`, `Blockers: none`, `Required remediation: none`. Branch based at
`2c5c10f`; clean; `contains main=yes`.

**Cleanup scope.** Docs-only: `TECH_DEBT.md` (+**TD-050** unused second repository in
`tests/integration/test_d46_ambient.py:141,154`; +**TD-051** unreachable `if gatekeeper is None: return`
in `tick_engine._ambient_beat`; +**TD-052** ambient-beat validation duplicated between the
`AmbientBeat` model and `writer.py`; TD-005/TD-034/TD-035/TD-036/TD-040/TD-043/TD-047/TD-048 refreshed
for D46's shifted lines) and `CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`,
`Waiver: none`), plus `AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`,
`automation/**`, `tools/**`, `Makefile`, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md` change;
no cleanup deletion or refactor.

**Human approval.** `approvals.mjs merge-approve` record `M-mxvyo16p-cd07` (`--gate cleanup-D46`),
approved by **human** under the **standing owner delegation of 2026-12-20 (autonomy roadmap)**, bound
to `chore/d46@42a08d63f2ea04fee6d3c4a490842fca8029532b`;
`merge-gate.sh --require-human-approval chore/d46` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `d4838f3bda3c205c781c75f1b156a597d6d6dd01`
(`--no-ff` of `chore/d46` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d46^{tree}
d76d36a31eece6eb1cdad3a23021d88c997a5615  (merge tree == branch tree)
d76d36a31eece6eb1cdad3a23021d88c997a5615
$ git diff --name-only 73c7517 42a08d6
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `2c5c10f..d4838f3`. **Post-merge CI: BLOCKED on GitHub
Actions billing** (owner action needed; the CI cost-hygiene rider is planned for D47).

**Post-merge.** `.worktrees/chore-d46` removed; branch `chore/d46` merged and deleted. **No active
gate.** **Owner hold in force:** the autonomy roadmap pauses here — D47 (narrator-authored plans +
CI cost-hygiene rider), D48 (typed world effects), D49 (movement realism), D50 (evaluation + dialogue
quality) are **not authorized** until the owner gives an explicit pass.

---


---

# D46 triage note (architect, 2026-12-20) — archived with D46/cleanup-D46 at D48 opening

## D46 triage note (architect, 2026-12-20)

The implementer reported **BLOCKED** on one item only: `world/demo_v1.json` cannot receive its 4–6
`ambient_beats` entries because `world/` is in the implementer sandbox `denyWrite` and the gate header
did not declare it. This is a **policy** blocker, not an external one, so the policy is fixed here:
1. the gate header now declares `ImplementerWrite: benchmarks/results, world/demo_v1.json` (the
   sandbox generator and `check-role-scope.sh` both honour that header; same pattern as D23);
2. the D46 contract text had been archived by mistake in the D46-opening commit (the archive ran after
   the splice) — it is restored below verbatim; the implementer had implemented against the archived
   copy, which is byte-identical;
3. the implementer is re-run to add the beats to `world/demo_v1.json`, then **re-run the recorded
   provider pair** (the previous treatment arm showed 0 ambient events because the fixture had no
   beats) and rewrite `AUDIT_ANSWERS.md` to `READY_FOR_AUDIT`.

Nothing else in the contract changes.

---

---

# D47 (active) — Narrator-authored plans (autonomy roadmap #4), D11/D15 riders, CI cost hygiene

**Owner decision (2026-12-20):** owner pass given ("Ok, you may now continue"); autonomy roadmap #4,
promoting **D2** (narrator-generated daily plans) and **D12** (expanded narrator powers — the
`TASK_CREATION` half), with riders **D11** (determinism claim wording) and **D15** (S2 commit vs agent
turn contention), plus the **CI cost-hygiene rider** decided earlier. **Decisions (architect):**
- **N1 `TASK_CREATION` payload contract.** `System2Proposal(kind="TASK_CREATION")` carries in
  `payload` (`decision.py:396-411`, already capped at 16 keys): `{"title": str ≤ 80, "assignee":
  agent_key, "priority": int 0..10, "due_tick": int}`; a per-kind validator beside the
  `RELATIONSHIP_DELTA` helpers (`synthesizer.py:348-386`) enforces: `title` non-empty ≤ 80;
  `assignee` is an **Agent in the S2 snapshot** (`ctx.nodes`), else `E_REF_UNKNOWN_AGENT`;
  `priority` 0..10; `tick < due_tick <= tick + ticks_per_day` (bounded horizon); **`created_by`
  is always `"narrator"`** (never inherits the `"planner"` default, `writer.py:372-377`). Mapped to
  `ValidatedAction(kind="create_task", params={task_key, assignee, title, priority, due_tick,
  created_by: "narrator", source: "system"})`; task key **`narrator:<tick>:<assignee>`**; reuses
  `T15_create_task.cypher` (no new template). **Cap:** at most **1 open narrator task per agent** in
  addition to the planner's 2; the cap is enforced in the S2 validator (counted from the agent's
  open tasks), so it cannot be bypassed; `graph/cypher/read/tasks.cypher` gains `created_by` so the
  planner and narrator caps are counted on the stored value, not just the `daily:` prefix.
- **N2 D15 rider — S2 commits at the tick barrier.** S2 inference/validation stay async
  (`maybe_spawn`, `synthesizer.py:155-175`), but the **commit** moves into the next tick's barrier:
  `TickEngine.run_tick` commits a staged S2 action **first**, before the day planner and the turn
  loop, with `strict_graph_version=False`; an unfinished/absent staged action is skipped and counted
  (`system2_skipped`). No S2 commit can interleave with an S1 turn's prepare→commit window or the
  planner's strict commit (D15 option 1, `BACKLOG.md` § D15). The integration test that pins post-hoc
  S2 commits (`tests/integration/test_d34_s2_reflection.py:192-249`) is rewritten to the barrier
  ordering — not deleted.
- **N3 D11 rider — the claim says what the tree does.** Wording pass (no code change): replace any
  "deterministic simulation/agents/same seed ⇒ same run" phrasing at the listed sites with the
  contract's language (orchestrator deterministic given state + events + seed; agents sampled; a run
  is reproducible from its recorded decision log; byte-identity only in the replay/mock profile):
  `README.md:3,16`, `docs/thesis/ch3.md:19,63`, `docs/thesis/ch5.md:31`,
  `docs/engineering/architecture/part2-orchestrator.md:267,593`, `part4-sim-eval.md:160`,
  `part3-inference-ft.md:418,517`, `src/socius_engine/__init__.py:1` docstring. The
  `docs/thesis/*.pages`/DOCX is regenerated by the architect in housekeeping if the wording lands
  there (implementer edits only the `.md`, never the DOCX).
- **N4 CI cost-hygiene rider.** `.github/workflows/ci.yml`: trigger **`workflow_dispatch` only**
  (drop `push` and `pull_request`), add a workflow-level `concurrency` group with
  `cancel-in-progress: true`, keep the 3-OS `workflow-scripts` matrix on dispatch runs. `WORKFLOW.md`
  records the new rule: **the architect dispatches one `ci.yml` run on `main` per gate merge** and
  records the run id + job count in the merge record. Rationale: 29 consecutive push runs were
  refused unstarted on Actions billing while every docs push cost a 10-job email; per-push CI
  returns only behind a `paths` filter if it is ever wanted again.
- **N5 evidence.** Recorded provider pair **with S2 on** (`ab_external.py --arm B_d47_base|B_d47
  --ticks 80 --seed 42 --s2 --capture-rejections`): base = branch base `f063a15`, treatment =
  implementation commit, both `dirty=false`; report turns / degraded / multi-attempt /
  `system2_calls|committed|rejected` / narrator `create_task` tasks created / `E_STALE_SNAPSHOT`
  count (target: zero S2-vs-turn staleness in the treatment), single-seed caveat.
- **N6 `GLOBAL_EVENT` stays refused** (typed `E_UNSUPPORTED_KIND`); the `S2_CONTRACT_HINT` drops it
  from the advertised kinds (it currently lies, `synthesizer.py:45`) — `tests/unit/test_rejection_diagnostics.py:256-272`
  is updated deliberately.

## Where this gate starts (read from the tree 2026-12-20, `main` @ `f063a15`, survey in [`SRC_SURVEY.md`](../SRC_SURVEY.md))

- S2 path: `orchestrator/synthesizer.py` — `S2_CONTRACT_HINT` (`:42-50`, advertises four kinds),
  `_FORBIDDEN_KINDS` (`:53-63`), `validate_system2_proposal` (`:77-100`), `validated_actions_for`
  (`:388-421`: `REFLECTION → reflect`, `RELATIONSHIP_DELTA → change_relation`, **`TASK_CREATION` /
  `GLOBAL_EVENT` → `E_UNSUPPORTED_KIND` at `:402-403`**), `MemorySynthesizer.run` (`:184-286`,
  snapshot `:190-196`, `strict_graph_version=False` commit `:258-260`).
- D44 planner + `create_task`: `domain/day_clock.py` (`plan_daily_task` `:180-244`,
  `is_open_planner_task` `:247-261`), `graph/cypher/write/T15_create_task.cypher`,
  `writer.py:47,336-420` (`_create_task_params`; `created_by` defaults to `"planner"` at `:372-377`;
  `create_task` is not version/lease guarded), `tick_engine.py:740-836` `_daily_plans`
  (`strict_graph_version=True`, `planner`/`planner-worker`, day boundary `:275-276`).
- `tasks.cypher:4` returns `{key, title, status, priority, due_tick, assignee}` — **no `created_by`**.
- D15: tick order `tick_engine.py:272-386` — turns `:320-323`, `seal_tick` `:340`, dispatch `:345`,
  `maybe_spawn` `:386` (S2 reflects `agents[0]` only); first commit in a tick is strict
  (`writer.py:140-148`), S2/character/ambient use `False`, planner uses `True`.
- Recorded D15 evidence: `ab-armB-s2-final/summary.json:92-116` (`E_STALE_SNAPSHOT: 3`, `turns 20`,
  `degraded 5`; `metrics.errors` omits the stale count — fix the aggregation in T5).
- D11 claim sites: `README.md:3,16`, `docs/thesis/ch3.md:19,63`, `docs/thesis/ch5.md:31`,
  `docs/engineering/architecture/part2-orchestrator.md:267,593`, `part4-sim-eval.md:160`,
  `part3-inference-ft.md:418,517`, `src/socius_engine/__init__.py:1`.
- CI: `.github/workflows/ci.yml:3-6` (`push` main + `pull_request`), no workflow-level
  `concurrency:` (the `concurrency` at `:53` is a job name), `workflow-scripts` matrix `:66-70`.
- Tests that pin the current refusals: `tests/unit/test_d38_s2.py:127-131,356-357,458-479`,
  `tests/integration/test_d38_relationships.py:285-320`,
  `tests/unit/test_rejection_diagnostics.py:250-289`, `tests/integration/test_d34_s2_reflection.py:192-249`.

## D47-T1. `TASK_CREATION` becomes a real narrator plan (N1, N6)

- Per-kind validator + `create_task` mapping as specified in N1; `title`/`assignee`/`priority`/
  `due_tick` validated with typed refusals (`E_REF_UNKNOWN_AGENT`, `E_SCHEMA_MISSING_FIELD`,
  `E_SCHEMA_TYPE`); `created_by` always `"narrator"`; key `narrator:<tick>:<assignee>`.
- Cap: ≥1 open `created_by == "narrator"` task for the assignee → typed refusal (counted). Extend
  `tasks.cypher` + `is_open_planner_task` so both caps use the stored `created_by`.
- `S2_CONTRACT_HINT` advertises `REFLECTION|RELATIONSHIP_DELTA|TASK_CREATION` only; `GLOBAL_EVENT`
  stays refused typed.
- Tests: valid `TASK_CREATION` → `create_task` action with the exact params; all refusal cases;
  cap respected; planner cap unaffected by narrator tasks; real-Neo4j integration: the task exists
  with `ASSIGNED_TO`, `created_by='narrator'`, no Event/Fact.

## D47-T2. S2 commits at the tick barrier (N2, D15)

- Stage the validated S2 action (proposal → actions → decision identity) in `MemorySynthesizer`;
  `TickEngine.run_tick` commits the staged action **first** in the next tick (before the day planner
  and the turn loop), `strict_graph_version=False`, namespace `s2`/lease `s2-worker` unchanged; an
  un-staged tick skips and counts; failure recorded, never aborts the tick.
- Rewrite `tests/integration/test_d34_s2_reflection.py:192-249` to the barrier order; add: an S1
  turn after an S2 commit in the same tick keeps its strict version guard green; no S2 commit
  interleaves with a turn's prepare→commit window; `system2_*` counters still digest-excluded and the
  reflection Event is committed once (replay-safe).
- Planner strict commit no longer loses a race to a trailing S2 commit (regression test).

## D47-T3. D11 wording pass (N3)

- Edit the claim sites listed in N3 to the contract's language; no behaviour change; a doc test or
  grep-pin (optional) that the retired "deterministic simulation"/"same seed ⇒ same run" phrasing is
  gone from those files.

## D47-T4. CI cost-hygiene rider (N4)

- `.github/workflows/ci.yml`: `on: workflow_dispatch` only; workflow-level
  `concurrency: {group: ci-${{ github.ref }}, cancel-in-progress: true}`; jobs unchanged otherwise.
- `docs/engineering/WORKFLOW.md`: post-merge CI rule (architect dispatches one run per gate merge
  and records run id + job count); `make audit` stays the local gate.

## D47-T5. Evidence and regression (N5)

- Fix the summary error aggregation so `E_STALE_SNAPSHOT`/degraded codes appear in `metrics.errors`
  (D15 caveat) — `benchmarks/harness/ab_external.py` if needed (note: harness edits are normally out
  of scope; for this gate `ab_external.py` **is** allowed if the fix is one small aggregation).
- ruff/format/`mypy --strict` clean; unit/contract/e2e green (`913 passed` before this gate);
  integration/concurrency green against real Neo4j 5.26 (134+); `make audit` 0 fail; mock summaries
  re-stamped only if prompt content moved (state it).
- **Recorded provider pair with `--s2`**: `ab-armB-d47-base` (`f063a15`) and `ab-armB-d47`
  (implementation commit), 80 ticks, seed 42, `deepseek-flash`, `--capture-rejections`, both
  `dirty=false`; report turns/degraded/multi, `system2_calls|committed|rejected`, narrator tasks
  created, `E_STALE_SNAPSHOT` count, single-seed caveat.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` answers **A1–A10**: **A1** T1 payload validation + mapping
(params, `created_by='narrator'`, key, refusals); **A2** T1 cap (narrator ≤1 open, planner ≤2
unaffected) + `tasks.cypher` `created_by`; **A3** T1 integration (task node, `ASSIGNED_TO`, no
Event/Fact) + `S2_CONTRACT_HINT` now truthful; **A4** T2 barrier commit (order, skip accounting,
rewritten test, no interleaving, planner race gone); **A5** T3 wording sites (before/after); **A6**
T4 CI file + WORKFLOW note; **A7** provider pair numbers + caveat + `metrics.errors` fix; **A8** no
regression (lint/format/mypy, unit/contract/e2e, integration/concurrency, `make audit`); **A9** scope
boundary (only `orchestrator/{synthesizer,tick_engine}.py`, `domain/{decision,errors,ontology?}.py`,
`graph/cypher/read/tasks.cypher`, `graph/repository.py` if the read signature changes,
`benchmarks/harness/ab_external.py` (aggregation only), `.github/workflows/ci.yml`,
`docs/engineering/WORKFLOW.md`, `docs/engineering/architecture/*.md`, `docs/thesis/*.md`, `README.md`
(non-milestone-row wording), `src/socius_engine/__init__.py`, `tests/**`,
`benchmarks/results` re-stamp, `benchmarks/results/external/ab-armB-d47*/summary.json`,
`docs/engineering/AUDIT_ANSWERS.md`; no `automation/**`, `TASKS.md`, `BACKLOG.md` edit); plus A10
determinism (S2 turn identity, digest exclusion, replay).

## D47-R1 triage — BLOCKED resolved by architect (2026-12-21)

The implementer's R1 handoff (`088ae2e`, `AUDIT_ANSWERS.md` status BLOCKED) is clean on code:
A1–A4, A6, A8, A10 PASS (unit/contract/e2e `963 passed`, integration/concurrency `138 passed`,
ruff/format/mypy clean, mock re-stamp `16c7277`, `make audit` 0 fail). Two blockers, both resolved
here — **nothing waived, no gate check weakened**:

- **B1 (policy) — N3 wording sites in `README.md` and `docs/thesis/**`.** Both files are outside the
  implementer sandbox (`.pi/local-sandbox.json` role policy + `check-role-scope.sh:96,98`: the
  implementer never edits `README.md`, and `docs/thesis` belongs to the architect write surface).
  **Resolution:** the architect applies the exact three-file wording patch from `AUDIT_ANSWERS.md`
  (README.md:3,16; `docs/thesis/ch3.md`:19,63; `docs/thesis/ch5.md`:31), rebuilds the DOCX with
  `tools/pages_to_docx.py`, and commits it on `main`. **N3 split stands:** implementer =
  architecture parts 2/3/4 + `src/socius_engine/__init__.py` (done in `6c26b11`); architect =
  `README.md` + `docs/thesis/*.md` + DOCX. The DOCX is regenerated, never hand-edited.
- **B2 (external/environment) — recorded `--s2` provider pair.** Both role-sandbox base attempts
  aborted mid-stream with `ssl.SSLError: [SSL] record layer failure` (proxy TLS flakiness, not a
  code or harness failure; the harness trace showed 68 and 54 ticks). **Resolution:** the architect
  runs the pair from outside the role sandbox (same harness, same params, clean checkouts):
  `B_d47_base` at `f063a15` and `B_d47` at the gate tip, 80 ticks, seed 42, `--s2`,
  `--capture-rejections`; summaries committed under `benchmarks/results/external/ab-armB-d47*`
  (`ImplementerWrite: benchmarks/results` already covers them). Numbers recorded below in the
  triage note when the runs finish; single-seed caveat applies.

**What the implementer does on the re-run:** verify the architect-applied sites against A5 (the
concatenated N3 grep pin still passes), cite the committed provider summaries in A7 with the
numbers + caveat, re-run the fast suites if anything moved, and rewrite `AUDIT_ANSWERS.md` to
`READY_FOR_AUDIT` with A1–A10 referencing the architect commits. **A7 is satisfied only by the
committed `ab-armB-d47-base` and `ab-armB-d47` summary files** — a BLOCKED or partial pair is not.
**A9 scope** now also includes the architect-applied `README.md`, `docs/thesis/ch3.md`,
`docs/thesis/ch5.md` and the rebuilt `docs/thesis/praca inzynierska Marcin Nisio.docx` (architect
commits on `main`, merged into the branch by the conductor).

## Out of scope

- **D48** typed effects/gold, **D49** movement realism, **D50** evaluation/dialogue quality,
  **D51** improvised acts/conditions, **D52** affordances/intent; `GLOBAL_EVENT` writes; narrator
  `RELATIONSHIP_DELTA` changes (D38 behaviour stays); S2 reflecting other agents than `agents[0]`;
  planner algorithm changes (D44 intact); `System2Reflection`/`TaskProposal` removal (dead-candidate,
  cleaner).

## Definition of done

A1–A10 hold; S2 `TASK_CREATION` produces a real capped narrator plan task through the gatekeeper at
the tick barrier; no S2 commit can interleave with an S1 turn or the planner; the claim wording says
what the tree does; CI runs on demand with concurrency; the recorded `--s2` provider pair and the
re-stamp (if any) show the effect; `make audit` 0 fail; the auditor's PASS is the only thing that
closes D47.

---

## D47 acceptance and merge record (architect, Round 91)

**Auditor verdict.** `AUDIT_REPORT.md` Round 91 (`Gate: D47`), audited commit
`d334426fb044ae0fcc92c93ee98e881f405f59c3`, branch tip `3e48d3dc926a716287f3fde240b43f546535b8e2`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Blockers: none`, `Required remediation: none`.

**What shipped.** Narrator-authored plans (autonomy roadmap #4; promotes D2/D12; riders D11/D15 and the
CI cost-hygiene rider):
- **T1 `TASK_CREATION` is a real narrator plan** — `synthesizer.py:50-61,510-566` validates the payload
  (`title`/`assignee`/`priority`/`due_tick`, horizon `tick < due_tick <= tick + 20`, agent membership)
  and maps it to `create_task` with key `narrator:<tick>:<assignee>`, `created_by="narrator"`,
  `source="system"`; `NARRATOR_MAX_OPEN=1` cap via stored `created_by` (`day_clock.py:48-49,258-282`,
  `tasks.cypher:4`), new typed `E_TASK_CAP_EXCEEDED`, `GLOBAL_EVENT` still refused.
- **T2 S2 commits at the tick barrier** — `synthesizer.py:118-125,215-307,337-403` stages only;
  `tick_engine.py:223-233,430-445` commits the S2 barrier before OBSERVE/planner/turns; skips counted in
  `system2_skipped`; replay idempotency and digest independence preserved.
- **T3 D11 wording** — every N3 claim site (README `:3-7,18-22`, thesis `ch3.md:19,63`, `ch5.md:31`,
  architecture parts 2/3/4, `src/socius_engine/__init__.py:1-5`) states the orchestrator-determinism
  contract; DOCX rebuilt by the architect on `main` at `3591f08`.
- **T4 CI cost hygiene** — `.github/workflows/ci.yml:3-8` `workflow_dispatch` only + concurrency group
  with cancel-in-progress; jobs/matrix unchanged; `WORKFLOW.md:429-439` records the on-demand rule.
- **T5 metrics aggregation + recorded `--s2` pair** — `ab_external.py:127-140` merges
  `degraded_reasons` into `metrics.errors`; both summaries tracked.

**Recorded provider pair (`--s2`, 80/80 ticks, seed 42, `DeepSeek-V4.1-Flash`, `dirty=false`).**
`ab-armB-d47-base` (`f063a15`) vs `ab-armB-d47` (`768ae64`, code identical to `6c26b11`):
turns 65 → **75**, degraded 5 → **2**, multi-attempt 26 → 19, attempts 97 → 97, transport failures
4 → **0**, tick mean 11.7 s → **7.2 s**, TTFT p50 2943 → 3002 ms, p95 6156 → 4739 ms; S2 rejected 8 in
both, **committed 0 in both** (`E_EVIDENCE_UNRESOLVED` 6, `E_REF_UNKNOWN_AGENT` 2 on treatment) — the
sample therefore did not exercise a successful narrator `TASK_CREATION`; that path is covered by the
deterministic tests. Single seed, single provider, one sample; stated as a caveat, not a claim.

**Auditor's non-blocking notes (A9).** `TASKS.md` A9's path enumeration omitted
`domain/day_clock.py` even though T1 requires editing its helper; a quoted worked-example prompt
fragment `deterministycznej symulacji` survives at `part3-inference-ft.md:300`, outside the N3 site
list. Neither affects behaviour, scope or the definition of done; no remediation requested.

**Checks (auditor round).** `make audit` `0 fail, 0 warn, 8 info`; lint clean (`214 files formatted`);
`mypy --strict` clean (50 files); unit/contract/e2e **963 passed**; integration/concurrency
**138 passed** on real Neo4j 5.26; mock stamp `6c26b11` valid.

**Human approval.** `approvals.mjs merge-approve` record `M-mxxmhu6t-56c3`, `--by human`, note
“explicit human approval in chat 2026-12-21 ('Then merge D47'); autonomy roadmap standing delegation
2026-12-20”, bound to `feature/d47-narrator-plans@3e48d3dc926a716287f3fde240b43f546535b8e2`;
`merge-gate.sh --require-human-approval` → `OK`.

**Merge record (no post-merge audit).** Merge commit `4b95ba731d17b834f69f4b61edbf14f58b574b9c`
(`--no-ff` of `feature/d47-narrator-plans` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d47-narrator-plans^{tree}
778f718d9a8372dcaea82fd19178e7623975650b  (merge tree == branch tree)
778f718d9a8372dcaea82fd19178e7623975650b
$ git diff --name-only d334426..4b95ba7
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ git ls-files benchmarks/results/external benchmarks/evidence | grep d47
benchmarks/results/external/ab-armB-d47-base/summary.json
benchmarks/results/external/ab-armB-d47/summary.json
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `3591f08..4b95ba7`.

**Post-merge.** `.worktrees/d47-narrator-plans` removed; branch `feature/d47-narrator-plans` deleted;
`.worktrees/chore-d47` (branch `chore/d47`) created; **cleanup-D47 opened**. **Owner direction
2026-12-21:** the **integration roadmap** (external engines / embedding vectors / dual-mode drivers,
D53–D60) is recorded in `BACKLOG.md` § “Integration roadmap”, to be executed **after** the autonomy
roadmap; nothing in it is promoted here. The autonomy roadmap continues with **D48** (not authorized
until promoted).

---

---

## cleanup-D47 acceptance and merge record (architect, cleanup Round 93)

**Auditor verdict.** `AUDIT_REPORT.md` Round 93 (`Gate: cleanup-D47`), audited commit
`3cf446bf0ff1cb2cbf0f1ded5ed18507f2db3d49`, branch tip `e44b7249d1005091c70b1ae8b798b9c63095d28d`
(adds only `AUDIT_REPORT.md`), `Verdict: PASS`, `Ready for merge: yes`, `Waiver: none`,
`Benchmark: neutral — no re-stamp`.

**Round 92 FAIL (procedural, architect).** Round 92 FAILed on the gate precondition only: `main`
advanced from `1fe4c88` to `9955c29` after the cleaner handoff — the architect's one-line `TASKS.md`
lifecycle edit (`Lifecycle: cleanup` → `cleanup-audit`) landed while the auditor was running, so the
branch did not contain current `main` (`gate-root.sh --require-clean --require-main` rc=2). Every
Round 92 content verdict was PASS (docs-only diff, every change mapped to the TD register,
lint/format/types, `963 passed`, `make audit` 0 fail, benchmark-neutral). The conductor synced `main`
(`7e8a3e2`), the cleaner re-recorded the sync and remediation commit in `CLEANUP_ANSWERS.md`
(`2cddeb9`, `3cf446b`), and Round 93 passed on the synced branch. Lesson for the architect: do not
advance `main` while a branch is mid-audit.

**What shipped.** Docs-only, benchmark-neutral: `CLEANUP_ANSWERS.md` (cleanup-D47 review + Round 92
remediation record) and `TECH_DEBT.md` — TD-039 `done` (D47-T2 replaced the stale `AgentDecision`
comment at `synthesizer.py:288-289`), TD-053 and TD-054 registered as candidates (defensive guard
`if fresh is not None`; duplicated aggregate `open_tasks` reader), line references refreshed for
D47-shifted lines. No source, test, benchmark or contract change.

**Human approval.** `approvals.mjs merge-approve` record `M-mxxmr7bc-d235`, `--gate cleanup-D47`,
`--by human`, note: standing owner delegation 2026-12-20 (autonomy roadmap D44–D50 + each cleanup),
cleanup-D47 Round 93 PASS. `merge-gate.sh --require-human-approval chore/d47` → `OK`.

**Merge record (no post-merge audit).** Merge commit `b0fb8d5dc8f86cd2538e33eca2cba40e454440e4`
(`--no-ff` of `chore/d47` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d47^{tree}
3a0aafefc6476fdaccc357c627e74125b395a8b3  (merge tree == branch tree)
3a0aafefc6476fdaccc357c627e74125b395a8b3
$ git diff --name-only 3cf446b..b0fb8d5
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `9955c29..b0fb8d5`.

**Post-merge.** `.worktrees/chore-d47` removed; branch `chore/d47` deleted; D47 and cleanup-D47
archived (housekeeping, this commit); **D48 opened**.


---

# D48 (active) — Typed world effects (autonomy roadmap #5)

**Owner decision (2026-12-20):** autonomy roadmap #5, under the standing owner delegation; promotes
**D3** (a bounded set of typed world effects), **D18 option 3** (the scenario contract: an actionable
task) and the **D4 slice** (`gold` mutable through a validated transfer; the full ledger stays
parked). **Decisions (architect):**

- **E1 — closed effect set: exactly three new effects.** `INTERACT_WITH` gains the verbs `USE` and
  `DROP` (`SUPPORTED_INTERACT_VERBS = {"TAKE", "GIVE", "USE", "DROP"}`); the S1 action union gains
  **`PAY_GOLD`**. `OPEN`, `READ` and `DESTROY` remain `E_VERB_UNSUPPORTED` (repairable semantic
  rejection, as today). No `CLOSE`, no resource production, no containers, no quantity/durability.
- **E2 — item placement is a `LOCATED_IN` edge.** An `Item` sits either **carried** (active `OWNS`
  edge from an agent, no active `LOCATED_IN`) or **placed** (no active `OWNS`, exactly one active
  `LOCATED_IN` edge to a `Location`). `DROP <item>` (`T18_drop_item.cypher`, kind `drop_item`)
  requires the actor to own the item (active `OWNS`) and requires the actor to be co-located with
  the item (an owned item is carried, so this is the actor's own location); it closes the `OWNS` edge
  (`valid_to_tick = $tick`), clears the item's owner, closes any previous item `LOCATED_IN` and
  creates `(item)-[:LOCATED_IN {since_tick: $tick}]->(actor's location)`, version-guarded on the
  Item. A missing `OWNS` edge is the new typed refusal `E_ITEM_NOT_OWNED` (gatekeeper-level, from
  the snapshot; `E_NOT_CO_LOCATED` is the new co-location refusal code).
- **E3 — `TAKE` learns co-location.** `item_claim` (`T7_item_claim.cypher`) keeps its
  first-valid-claim CAS on the open `OWNS` edge, but an item with an active `LOCATED_IN` can only be
  taken by an actor at that location (checked in the committed graph, not the snapshot); a mismatch
  is `E_NOT_CO_LOCATED`. Unplaced items keep today's behaviour exactly.
- **E4 — `USE <item>` is an observable, bounded effect.** `T19_use_item.cypher` (kind `use_item`):
  precondition — the actor is co-located with the item (placed at the actor's location, or owned and
  carried by the actor; otherwise `E_NOT_CO_LOCATED`); effect — sets `i.last_used_tick = $tick` and
  `i.last_used_by = $actor_key` under the optimistic Item version, and writes one `:Event`
  (`kind='observation'`, plain-text summary naming the actor and the item). It changes nothing else
  (no value, no owner, no location, no fact, no task).
- **E5 — delivery task requirement: one fixed predicate, not the D51 DSL.** `TaskSeed` and the
  `Task` node gain optional `deliver_item: str | None`; the existing `TaskSeed.location` is the
  delivery target. Fixture validation at load (a `ValueError`, never a silent seed): `deliver_item`
  must reference an existing item key, `location` an existing location key, and a task carrying
  `deliver_item` must carry `location`. `COMPLETE_TASK` with `SUCCESS` on a task carrying
  `deliver_item` is guarded by a new read-only `T21_delivery_guard.cypher` — the item must have an
  active `LOCATED_IN` to the task's `location` — and the writer refuses the closure with the new
  typed code **`E_TASK_REQUIREMENT_UNMET`** (same guard/path pattern as `T12_task_settled_guard`,
  including the stale-version precedence rule: an empty guard result with a stale task version is
  still `E_STALE_SNAPSHOT`). No condition language: the general declarative condition DSL stays
  D51's.
- **E6 — `PAY_GOLD` (D4 slice).** New S1 action: `{"type": "PAY_GOLD", "target_agent_id":
  <a:…>, "amount": <int 1..1000>, "rationale": <…>}` (int, non-bool). Semantic preconditions read
  from the snapshot: target ≠ actor (`E_SELF_TARGET`), target is a known agent
  (`E_REF_UNKNOWN_AGENT`), target is co-located with the actor (`E_NOT_CO_LOCATED`), actor's `gold`
  ≥ amount (`E_GOLD_INSUFFICIENT`, new code) — all repairable semantic rejections. `T20_transfer_gold.cypher`
  (kind `transfer_gold`) re-checks co-location and `from.gold >= $amount` in the committed graph,
  debits the payer and credits the recipient with version guards on both agents, and writes one
  `:Event` (`kind='trade'`, actor and recipient `PARTICIPATED_IN`, `OCCURRED_AT` the actor's
  location). **It never touches debt facts or `MA_DŁUG`** — `T11_settle_debt` stays the only
  settlement path.
- **E7 — no new `EventKind`, no new stimulus.** `DROP` and `PAY_GOLD` emit `kind='trade'`; `USE`
  emits `kind='observation'`. Every new Event is `PUBLIC` with the actor `PARTICIPATED_IN` and
  `OCCURRED_AT` the actor's location, so co-located witnesses see it next tick through the existing
  `ego_vis_d*` gates. The D46 stimulus loop stays `SPEAK_TO`-only — the new effects wake nobody.
- **E8 — scenario fix (D18 option 3).** `world/demo_v1.json`: add one item `i_ziola` (name `zioła`,
  kind `food` — the existing `ItemKind`, portable true, value 3, owner `marta`); `t_seed_herbs`
  gains `"location": "rynek"` and `"deliver_item": "i_ziola"`; add a `KNOWS` edge `marta → kael`
  (`trust: 0.2`, `affinity: 0.3`, `since_tick: 0`). No other fixture change.
- **E9 — templates and wiring.** `T17` stays reserved for the parked D51 sketch
  (`T17_improv_event.cypher`). D48 adds static templates `T18_drop_item`, `T19_use_item`,
  `T20_transfer_gold` (`graph/cypher/write`) and `T21_delivery_guard` (`graph/cypher/read`), wires
  `TEMPLATE_BY_KIND`, `_GUARD_BY_KIND` and the writer `_params` per kind, and keeps inline Cypher at
  zero (no new migration unless a constraint/index is proven necessary — then a new `V009` is in
  scope).
- **E11 — the `INTERACT_WITH` verb default is removed (amendment 2026-12-21).** The envelope
  normaliser currently coerces a missing/empty `verb` to `"USE"`
  (`orchestrator/turn.py:673-677`). That default was harmless only while `USE` was rejected as
  `E_VERB_UNSUPPORTED`; once E1 makes `USE` a supported effect it would silently perform an effect
  the model never chose. D48 therefore replaces the coercion: a missing/empty `verb` is a repairable
  **`E_SCHEMA_MISSING_FIELD`** rejection (the normaliser never invents a verb), pinned by a test that
  fails if the `"USE"` default returns. The contract hint may advertise only `TAKE|GIVE|USE|DROP`.
- **E10 — evidence.** The gate is prompt-affecting (new action, two verbs, fixture): re-stamp the
  mock summaries at the implementation commit (`dirty=false`) and record a fresh provider pair —
  base = branch base commit `b0fb8d5`, treatment = the implementation commit, 80 ticks, seed 42,
  `deepseek-flash`, `--s2 --capture-rejections`, `dirty=false`, `reset_verified=true`, resolved
  model id — reporting turns, degraded, attempts, and the effect counts (`DROP`/`USE`/`PAY_GOLD`
  counts, `COMPLETE_TASK` outcomes on `t_seed_herbs`, `gold` totals before/after), single-seed
  caveat stated. A provider 80-tick run may not complete `t_seed_herbs`; the deterministic
  integration tests are the mechanism evidence, the recorded numbers are observability.

## Where this gate starts (read from the tree 2026-12-21, `main` @ `b0fb8d5`)

- `InteractWith.verb` is `Literal["TAKE", "GIVE", "OPEN", "READ", "USE", "DESTROY"]`
  (`domain/actions.py:52-55`), but `SUPPORTED_INTERACT_VERBS = frozenset({"TAKE", "GIVE"})`
  (`orchestrator/validators.py:139-141`) — `USE`/`DROP`/`OPEN`/`READ`/`DESTROY` never reach a write.
- `TAKE` → `item_claim` → `T7_item_claim.cypher` (first-valid-claim CAS on `OWNS`, no co-location
  check); `GIVE` → `transfer_item` (`T10_transfer_item.cypher`) + `settle_debt`
  (`T11_settle_debt.cypher`); `ActionExecutor._ACTION_TYPE_BY_VERB` maps `TAKE/GIVE/DESTROY → TRADE`
  and `OPEN/READ/USE → OBSERVE` (`orchestrator/executor.py:28-35`).
- Items have no location: they carry `owner_key` + an `OWNS` edge only (`T7_item_claim.cypher`,
  `T10_transfer_item.cypher`); `ItemKind` is weapon/tool/food/key/treasure (`domain/enums.py:84-90`).
- `gold` is an Agent property (`domain/ontology.py:107`, seeded at `graph/seed.py:63,180`, rendered
  at `context_builder.py:368`) and **no template writes it after the seed**.
- `TaskSeed` already carries `location: str | None` (`domain/ontology.py:186`); no task carries an
  item requirement; in `world/demo_v1.json` `t_seed_herbs` has neither `location` nor an item, no
  herb item exists, and `edges` has no `KNOWS` from `marta` (only `kael→barris`).
- `COMPLETE_TASK SUCCESS` is guarded only by `requires_settled` → `T12_task_settled_guard.cypher`
  (debt predicate); template/guard maps at `graph/writer.py:36-87`; error codes at
  `domain/errors.py:54-91`.

## D48-T1. Effect actions in the output contract and mapping (E1–E4, E6)

Extend `SUPPORTED_INTERACT_VERBS` to `TAKE|GIVE|USE|DROP`; add `PayGold` to the `AgentAction` union
with `amount: int` (`1..1000`, bool rejected) and `target_agent_id: NonEmpty`; `OPEN`/`READ`/
`DESTROY` stay rejected `E_VERB_UNSUPPORTED`. Map `DROP → drop_item{item_key}`, `USE →
use_item{item_key}`, `PAY_GOLD → transfer_gold{to_key, amount}` in `to_validated_actions`; resolve
the preconditions above against the snapshot with the typed codes (`E_ITEM_NOT_OWNED`,
`E_NOT_CO_LOCATED`, `E_SELF_TARGET`, `E_REF_UNKNOWN_AGENT`, `E_GOLD_INSUFFICIENT`); map `PAY_GOLD` in
`ActionExecutor` (`TRADE`); update the S1 prompt / `S2_CONTRACT_HINT`-style contract hint truthfully
(new action + the two verbs; no promise of `OPEN`/`READ`/`DESTROY`); remove the missing-verb `"USE"`
coercion (`E_SCHEMA_MISSING_FIELD`, E11).

## D48-T2. Templates, writer wiring, replay idempotency (E2, E3, E4, E6, E9)

Four new static templates (`T18_drop_item`, `T19_use_item`, `T20_transfer_gold`,
`T21_delivery_guard`), `TEMPLATE_BY_KIND` / `_GUARD_BY_KIND` / writer `_params` entries, `T7`
co-location precondition for placed items, `T10`/`T11`/`T12` behaviour unchanged. Every new write
carries its version guard and a content-derived Event key (`e_<turn_id>:…`), so replay of the same
turn is a no-op and a stale version surfaces as `E_STALE_SNAPSHOT`. No inline Cypher.

## D48-T3. Delivery requirement and guard (E5)

`TaskSeed.deliver_item` + the `Task` node property; fixture-load validation for `deliver_item` /
`location`; `T21_delivery_guard` wired into the `COMPLETE_TASK SUCCESS` path with the T12 precedence
rule; typed `E_TASK_REQUIREMENT_UNMET`. A `SUCCESS` closure of a delivery task is allowed only when
the item sits at the task's location; FAILED/PARTIAL and tasks without `deliver_item` behave as
today.

## D48-T4. Scenario fix (E8)

`world/demo_v1.json`: `i_ziola`, `t_seed_herbs` (`location: "rynek"`, `deliver_item: "i_ziola"`),
`KNOWS marta → kael`. A regression test pins that every seeded `deliver_item`/`location` reference
exists in the fixture (the `t_seed_herbs` lesson).

## D48-T5. Evidence and regression (E10)

Mock summaries re-stamped at the implementation commit (`dirty=false`); a fresh recorded provider
pair with the numbers and caveat from E10; unit/contract/e2e suites, integration/concurrency on real
Neo4j, lint/format/`mypy --strict`, and `make audit` 0 fail.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` answers **A1–A10**: **A1** T1 output contract (`PAY_GOLD` shape,
`USE`/`DROP` verb set, hint truthfulness, `OPEN`/`READ`/`DESTROY` still `E_VERB_UNSUPPORTED`, E11:
missing `verb` → `E_SCHEMA_MISSING_FIELD`, no invented verb); **A2**
T1 mapping + all typed refusals (ownership, co-location, self, unknown agent, insufficient gold) with
snapshot-sourced preconditions; **A3** T2 `drop_item` (OWNS closed, `LOCATED_IN` created, version
guard, event, replay no-op) and `TAKE` co-location on placed items; **A4** T2 `use_item`
(preconditions, `last_used_tick`/`last_used_by`, Event only — no value/owner/location/fact/task
change); **A5** T2/T3 `transfer_gold` (both agent versions, graph re-check of co-location and
balance, trade Event, **no** debt/settlement write) + delivery guard (`E_TASK_REQUIREMENT_UNMET`,
stale-version precedence, T12 unchanged); **A6** T4 fixture (`i_ziola`, `t_seed_herbs`, `KNOWS
marta→kael`, reference-validation test) and real-Neo4j delivery flow (DROP at `rynek` → `SUCCESS`
closure commits; wrong location refuses); **A7** T5 provider pair + re-stamp with numbers and the
single-seed caveat; **A8** no regression (lint/format/mypy, unit/contract/e2e,
integration/concurrency, `make audit`); **A9** scope boundary (only
`src/socius_engine/{domain/{actions,errors,ontology,models?}.py,
orchestrator/{gatekeeper,validators,executor,turn,context_builder?}.py, graph/{writer,seed,repository?}.py,
graph/cypher/{read,write}/*.cypher}`, `world/demo_v1.json`,
`benchmarks/results` re-stamp, `benchmarks/results/external/ab-armB-d48*/summary.json`,
`tests/**`, `docs/engineering/AUDIT_ANSWERS.md`; no `automation/**`, `TASKS.md`, `BACKLOG.md`,
`README.md`, `docs/thesis/**`, DOCX edit); **A10** determinism (new templates' keys/ids content-derived
and replay-idempotent, no wall clock in replay state, `TickReport.deterministic_digest()` unchanged
for a no-effect tick, existing A/B traces untouched).

**BLOCKED clause.** `BLOCKED` only for external causes: the provider unreachable after the harness
retries, or a policy block (a file outside `ImplementerWrite`). Record the exact command, the trace
excerpt and the commit; do not edit generated artefacts or weaken a check.

## Out of scope

**D49** movement realism (adjacency, travel time, arrival tick); **D51** `IMPROVISE`, `EventKind.ACTION`
and the declarative task-condition DSL; **D52** affordances + intent resolution; the full **D4**
economy/ledger/`TRANSFER`/balances and paying a `MA_DŁUG` fact with `gold`; resource production;
item quantity, durability or containers; `OPEN`/`READ`/`DESTROY`/`CLOSE`; new `EventKind` values;
D46 stimulus-loop wake for any new effect; narrator/S2 changes; the integration roadmap (D53–D60).
`T17` stays reserved for D51.

## Definition of done

A1–A10 hold; `DROP`/`USE`/`PAY_GOLD` are validated, atomic, version-guarded, replay-idempotent,
observable to co-located witnesses next tick, and refuse bad input with the typed codes; `t_seed_herbs`
is completable only after `i_ziola` is at `rynek`; `gold` moves only through `T20_transfer_gold` and
never settles debt; `make audit` 0 fail; the recorded pair and re-stamped mock summaries are
committed; the auditor's PASS is the only thing that closes D48.

---

## D48 acceptance and merge record (architect, Round 94)

**Auditor verdict.** `AUDIT_REPORT.md` Round 94 (`Gate: D48`), audited commit
`142f33246f54c05ef79df4b5e53d10854f85bb63`, branch tip
`e072d4881976d5987344b13f955d73e884bc81eb` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.

**What shipped.** Typed world effects (autonomy roadmap #5; promotes D3 bounded set, D18 option 3,
D4 slice; decisions E1–E10 + E11 amendment):
- **T1 output contract** — `SUPPORTED_INTERACT_VERBS = {"TAKE","GIVE","USE","DROP"}`
  (`validators.py:149`); `PayGold` added to `AgentAction` (`domain/actions.py:60-78,111-114`);
  `OPEN`/`READ`/`DESTROY` remain `E_VERB_UNSUPPORTED`; prompts/hints truthful; **E11** — the
  missing-`verb` `"USE"` coercion removed, missing/empty verb is repairable `E_SCHEMA_MISSING_FIELD`
  (`turn.py:684-692`).
- **T2 templates/writer** — `T18_drop_item` (closes `OWNS`, creates `LOCATED_IN` placement, PUBLIC
  `trade` Event), `T19_use_item` (`last_used_tick`/`last_used_by`, `observation` Event only),
  `T20_transfer_gold` (graph re-check of co-location and balance, version guards on both agents,
  `trade` Event, never touches `MA_DŁUG`), `T7_item_claim` co-location precondition for placed
  items; `T21_delivery_guard` read-only guard → `E_TASK_REQUIREMENT_UNMET` (T12 precedence rule).
- **T3 delivery requirement** — `TaskSeed.deliver_item` + `Task` prop, load-time fixture
  validation (`ontology.py:266-281`).
- **T4 fixture (D18 option 3)** — `world/demo_v1.json`: `i_ziola` (food, value 3, owner marta),
  `t_seed_herbs` (`location: rynek`, `deliver_item: i_ziola`), `KNOWS marta→kael`.
- **T5 evidence** — mock summaries re-stamped at `e43bca0` (`dirty=false`); recorded `--s2` pair base
  `b0fb8d5` vs treatment `e43bca0`, both 80/80 ticks, seed 42, `DeepSeek-V4.1-Flash`,
  `dirty=false`, `reset_verified=true`, transport failures 0:
  - base: 82 turns, 4 degraded, 128 attempts; treatment: 90 turns, **24 degraded**, 141 attempts.
  - treatment actions: `PAY_GOLD` **3**, `INTERACT_WITH` 3→12, `COMPLETE_TASK` 4→16, `SPEAK_TO` 48→38, `WAIT` 17→12.
  - treatment degraded: **`E_TASK_REQUIREMENT_UNMET` 10** (the new commit-time delivery guard, T12
    pattern — unrecoverable by repair), `E_SCHEMA_TYPE` 8, `E_STALE_SNAPSHOT` 5,
    `E_REF_UNKNOWN_NODE` 1; `E_GOLD_INSUFFICIENT` 2 errors (1 recovered, 1 degraded).
  - `t_seed_herbs` ended `in_progress` (no committed completion in the sample); S2 committed 0 in
    both arms. Single seed, single provider, one sample — observability only, stated as a caveat.
  - Architect note (post-D48, not a defect): whether `E_TASK_REQUIREMENT_UNMET` should stay
    commit-time (degraded, like T12) or become a repairable semantic rejection is a design question
    for D50/D51 promotion, not a reason to reopen D48.

**Checks (auditor round).** `make audit` 0 fail / 1 documented DOCX-mtime WARN / 8 info; ruff/format
clean (216 formatted); `mypy --strict` clean (50 files); unit/contract/e2e **979 passed**; unit
coverage **81.42 %** (floor 60); integration/concurrency **149 passed** on real Neo4j 5.26; prompt
consistency PASS.

**Auditor's non-blocking notes.** `validators.py:272` (`E_UNKNOWN_ACTION` repair hint) still lists
the pre-D48 six action types and omits `PAY_GOLD` (stale model-facing hint only); `validators.py:384-385`
carries a stale D41 comment ("only TAKE/GIVE have a write mapping") — both suitable for
cleanup-D48.

**Human approval.** `approvals.mjs merge-approve` record `M-mxxsdrmm-57ca`, `--by human`, note:
standing owner delegation 2026-12-20 (autonomy roadmap D44–D50 + each cleanup); D48 Round 94 PASS.
`merge-gate.sh --require-human-approval feature/d48-typed-world-effects` → `OK`.

**Merge record (no post-merge audit).** Merge commit `b61f5b09292ede82bd30b9208b98a870f4f9f45b`
(`--no-ff` of `feature/d48-typed-world-effects` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d48-typed-world-effects^{tree}
d99fa7e6ac2433e02edef80b67ab5c719a266278  (merge tree == branch tree)
d99fa7e6ac2433e02edef80b67ab5c719a266278
$ git diff --name-only 142f332..b61f5b0
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ git ls-files benchmarks/results/external | grep d48
benchmarks/results/external/ab-armB-d48-base/summary.json
benchmarks/results/external/ab-armB-d48/summary.json
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `b0048af..b61f5b0`.

**Post-merge.** `.worktrees/d48-typed-world-effects` removed; branch
`feature/d48-typed-world-effects` deleted; `.worktrees/chore-d48` (branch `chore/d48`) created;
**cleanup-D48 opened**.

---

---

## cleanup-D48 acceptance and merge record (architect, cleanup Round 95)

**Auditor verdict.** `AUDIT_REPORT.md` Round 95 (`Gate: cleanup-D48`), audited commit
`f17e3cf82238347407125b7650feb927651a99af`, branch tip
`e6982dffc20d9aaffbcd38dbbdf654325159dc5b` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Benchmark: neutral — cleanup-D48 (no re-stamp)`.

**What shipped.** Docs-only, benchmark-neutral: `CLEANUP_ANSWERS.md` (cleanup-D48 review) and
`TECH_DEBT.md` — registers **TD-055..TD-057** candidates, refreshes line references for
D48-shifted lines. No source, test, benchmark or contract change.

**Human approval.** `approvals.mjs merge-approve` record `M-mxxsjfyl-1084`, `--gate cleanup-D48`,
`--by human`, note: standing owner delegation 2026-12-20 (autonomy roadmap D44–D50 + each cleanup),
cleanup-D48 Round 95 PASS. `merge-gate.sh --require-human-approval chore/d48` → `OK`.

**Merge record (no post-merge audit).** Merge commit `51157424262fe46d6a4d1624508d23bbc6a69471`
(`--no-ff` of `chore/d48` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d48^{tree}
c9e1da0e96cfb53220661493414a8c1cad175df8  (merge tree == branch tree)
c9e1da0e96cfb53220661493414a8c1cad175df8
$ git diff --name-only f17e3cf..5115742
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `d3ac840..5115742`.

**Post-merge.** `.worktrees/chore-d48` removed; branch `chore/d48` deleted; D48 and cleanup-D48
archived (housekeeping, this commit); **D49 opened**. Note: the architect did **not** advance `main`
during the cleanup audit (the cleanup-D47 Round 92 lesson) — the `Lifecycle: cleanup-audit` flip was
skipped; Round 95 passed first time.

---

# D49 (active) — Movement realism (autonomy roadmap #6)

**Owner decision (2026-12-20):** autonomy roadmap #6, under the standing owner delegation; promotes
**D5** (adjacency, travel time, arrival tick; `MOVE_TO` takes ticks; co-location and activation
follow). **Decisions (architect):**

- **K1 — adjacency lives in the graph as `CONNECTS` edges.** New edge type `CONNECTS` between two
  `Location` nodes; `EdgeSeed` gains optional `travel_ticks: int | None`. Fixture-load validation (a
  `ValueError`, never a silent seed): a `CONNECTS` edge requires `travel_ticks` as an int in `1..10`
  (bool rejected), both endpoints must be existing location keys, self-loops are rejected; any
  non-`CONNECTS` edge carrying `travel_ticks` is rejected. `CONNECTS` is **symmetric** (one stored
  edge serves both directions). Seeded by `graph/seed.py` (single open edge, `since_tick` 0).
  Fixture (`world/demo_v1.json`): one edge `karczma ↔ rynek`, `travel_ticks: 2`. No other fixture
  change.
- **K2 — `MOVE_TO` becomes a journey.** A `MOVE_TO <dest>` at tick `T` is validated against the
  committed route graph: destination must be a known location (`E_REF_UNKNOWN_NODE`, existing) that
  is **reachable** from the actor's current location through `CONNECTS` edges (otherwise the existing
  typed code **`E_LOCATION_UNREACHABLE`**, now live); moving to one's current location is the new
  repairable **`E_ALREADY_THERE`**. Travel time = total `travel_ticks` along the deterministic
  **minimum-tick path** (Dijkstra over ticks; ties broken by the lexicographically smallest location-key
  sequence). The route is computed from the committed graph through a static read template
  (`graph/cypher/read/routes.cypher`), never from the fixture list. A route that changes between
  snapshot and commit surfaces as `E_STALE_SNAPSHOT` via the Agent version guard.
- **K3 — departure state.** On commit of a move at tick `T` (template `T18_move.cypher`, kind
  `move` — replaces `T1_move`): the actor's open `LOCATED_IN` edge is closed
  (`valid_to_tick = $tick`) and the agent carries the journey state as properties
  `moving_to = <dest>`, `moving_from = <origin>`, `arrival_tick = T + travel_ticks`,
  `travel_ticks = <n>`; one PUBLIC `movement` Event
  (`summary` names actor, origin and destination, `OCCURRED_AT` the origin, `key =
  e_<turn_id>:move`). Agent version guard unchanged. The movement Event records the path keys
  (`moving_path` on the Agent, deterministic) so the arrival event can name the route.
- **K4 — arrival is an engine step, not a model action.** At the start of every tick, **after the
  S2 barrier and before OBSERVE**, `TickEngine` runs a deterministic arrival pass: every agent with
  `arrival_tick == tick` gets a fresh `LOCATED_IN` edge to `moving_to` created and the journey
  properties cleared, through the gatekeeper with a dedicated lease owner/namespace
  (`move-worker` / `move:<agent>:<arrival_tick>`), via a new static template `T19_arrive.cypher`
  (Agent version guard, Event key `e_move:<agent>:<arrival_tick>:arrive`, `kind='movement'`,
  `OCCURRED_AT` the destination). The pass is idempotent on replay (an agent without
  `arrival_tick == tick` is a no-op) and never aborts the tick: a failed arrival is counted in the
  report (`arrival_errors`) and surfaced, not swallowed silently — the agent stays in transit for
  one more tick. Arrival happens before activation, so an arriving agent can act at its arrival
  tick.
- **K5 — in-transit state: no location, no turn.** An in-transit agent has **no open `LOCATED_IN`**
  and is therefore invisible to every location join by construction (context `ego_vis_d*`, witness
  scoping, event participants, co-location preconditions of `GIVE`/`TAKE`/`DROP`/`USE`/`PAY_GOLD`).
  Invariant **C05** is updated to: an alive agent has exactly one open `LOCATED_IN` **or** is in
  transit (`moving_to`, `arrival_tick` both set); a non-alive agent has none. The activation
  scheduler excludes in-transit agents (score 0, reason `transit`) and the anti-starvation floor
  never wakes a travelling agent. A model turn that somehow arises while in transit gets a
  repairable new typed **`E_IN_TRANSIT`** for `MOVE_TO` and any co-location-dependent action
  (`DROP`/`USE`/`GIVE`/`TAKE`/`PAY_GOLD`).
- **K6 — context renders the routes truthfully.** The `MIEJSCE` line in the rendered context lists
  the current location's exits with travel time (deterministic order, e.g.
  `wyjscia=karczma(2)` / `wyjscia=rynek(2)`), and the system prompt / contract hint explains that
  `MOVE_TO` takes ticks and cannot be cancelled mid-journey. Agents in transit get no turn, so no
  in-transit prompt shape is required; the existing `AGENT`/`MIEJSCE` lines for at-location agents
  are unchanged apart from the exit list.
- **K7 — no interruption, no encounters, no coexistence with `MOVE` dispatch.** A journey cannot be
  cancelled or redirected (`E_IN_TRANSIT`); in-transit agents never see or are seen by anything;
  the adapter dispatch `MOVE` command keeps its current shape (`WorldCommand` action type `MOVE`,
  target = destination, payload adds `travel_ticks` and `path`), fired at **departure** — the
  adapter is told the journey started, and the arrival event is emitted by the engine step (a
  second `MOVE` command is not dispatched). No new `EventKind`; `movement` covers departure and
  arrival.
- **K8 — evidence (prompt-affecting).** Mock summaries re-stamped at the implementation commit
  (`dirty=false`) and a fresh recorded provider pair — base = branch base commit `5115742`,
  treatment = the implementation commit, 80 ticks, seed 42, `deepseek-flash`, `--s2
  --capture-rejections`, `dirty=false`, `reset_verified=true`, resolved model id — reporting turns,
  degraded, attempts, **and the movement counts** (`MOVE_TO` committed vs refused by code,
  departures, arrivals within the horizon, agents still in transit at tick 80, `WAIT` count,
  `E_IN_TRANSIT`/`E_LOCATION_UNREACHABLE`/`E_ALREADY_THERE` counts), single-seed caveat stated. A
  2-tick route means fewer same-tick relocations; the deterministic integration tests are the
  mechanism evidence, the recorded numbers are observability.

## Where this gate starts (read from the tree 2026-12-21, `main` @ `5115742`)

- `MOVE_TO` is an instant relocation: gatekeeper maps `MoveTo → move{to_key}` (`gatekeeper.py:138-147`),
  `T1_move.cypher` closes the open `LOCATED_IN` and opens one to `$to_key` in the same tick with an
  Agent version CAS and a `movement` Event. No adjacency exists: `demo_v1.json` edges are only
  `LOCATED_IN`, `KNOWS`, `DEPENDS_ON`; `EdgeSeed` has no `travel_ticks` (`ontology.py:132-141`);
  `graph/seed.py` seeds only `LOCATED_IN`/`KNOWS`/`DEPENDS_ON`/`MA_DŁUG`/`OWNS`/`ASSIGNED_TO`.
- `E_LOCATION_UNREACHABLE` exists in `domain/errors.py` but is unused (no validator or template path
  reaches it).
- `C05_location_cardinality.cypher` requires exactly one open `LOCATED_IN` per alive agent — an
  in-transit agent with no location would violate it unless C05 is updated (K5).
- `ActionExecutor._map_action` maps `MoveTo → MOVE` with payload `{rationale}` (`executor.py:86-87`).
- The activation scheduler's `proximity` score reads co-location (`activation.py:245`); the
  anti-starvation ceiling (`max_silence_ticks = 10` + `crc32(agent) % 10`) wakes silent agents.
- `context_builder.py:445` renders `MIEJSCE l:<key>|<name>|<kind>|d=<depth>` — no exits, no travel
  time.
- `world/demo_v1.json` has two locations (`karczma`, `rynek`) and no route edge between them.

## D49-T1. Routes, validation and the journey action (K1, K2, K6)

`EdgeSeed.travel_ticks` + fixture-load validation + `CONNECTS` seeding; static read
`graph/cypher/read/routes.cypher` + deterministic path/Dijkstra helper (pure, unit-tested, ties by
lexicographic key sequence); `SemanticValidator` reachability (`E_LOCATION_UNREACHABLE`), same-place
refusal (`E_ALREADY_THERE`), in-transit refusal (`E_IN_TRANSIT`); gatekeeper maps `move` with
`to_key`, `travel_ticks`, `path`; context `MIEJSCE` exit list; prompt/hint truthfulness (no new
verbs; `MOVE_TO` takes ticks, cannot be cancelled).

## D49-T2. Departure, transit state, arrival step and C05 (K3, K4, K5)

`T18_move.cypher` (departure: close `LOCATED_IN`, set `moving_to`/`moving_from`/`arrival_tick`/
`travel_ticks`/`moving_path`, Agent CAS, movement Event at origin) replaces `T1_move`;
`T19_arrive.cypher` (arrival: open `LOCATED_IN`, clear journey props, Agent CAS, movement Event at
destination, key `e_move:<agent>:<arrival_tick>:arrive`); `TickEngine` arrival pass after the S2
barrier and before OBSERVE with `move-worker` lease/namespace, `arrival_errors` counter in
`TickReport` (digest-excluded like `system2_*`), never aborting the tick; C05 updated + C05 tests;
scheduler excludes in-transit agents (reason `transit`) and the anti-starvation floor does not wake
them; `E_IN_TRANSIT` for any turn that somehow occurs in transit.

## D49-T3. Fixture and wiring proof (K1, K7)

`world/demo_v1.json`: `CONNECTS karczma↔rynek travel_ticks: 2`; fixture-load validation tests
(dangling endpoint, self-loop, missing/out-of-range `travel_ticks`, non-`CONNECTS` with
`travel_ticks`); executor `MOVE` payload carries `travel_ticks` + `path` at departure only.

## D49-T4. Tests (K1–K7)

Unit: route/path helper (reachable, unreachable, tie-break, min-tick sum), fixture validation,
validator codes (`E_LOCATION_UNREACHABLE`, `E_ALREADY_THERE`, `E_IN_TRANSIT`), C05 text/behaviour
pin, scheduler transit exclusion. Integration (real Neo4j): departure closes `LOCATED_IN` and sets
journey props + Event; arrival at T+2 opens `LOCATED_IN` at destination and clears props; in-transit
agent absent from witness/event visibility and from `GIVE`/`TAKE`/`PAY_GOLD` co-location (refused);
arrival Event visible to co-located agents next tick; replay of departure and arrival ticks is a
no-op (keys/version); a stale Agent version on departure is `E_STALE_SNAPSHOT`; arrival step error
is counted, not fatal.

## D49-T5. Evidence and regression (K8)

Mock re-stamp at the implementation commit (`dirty=false`); fresh recorded provider pair with the K8
counts and single-seed caveat; unit/contract/e2e + integration/concurrency on real Neo4j green;
lint/format/`mypy --strict`; `make audit` 0 fail.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` answers **A1–A10**: **A1** K1 fixture/edge validation + seeding
(`CONNECTS`, `travel_ticks` 1..10, endpoints, no self-loop, symmetric); **A2** K2 route helper +
validator codes (`E_LOCATION_UNREACHABLE` live, `E_ALREADY_THERE`, `E_IN_TRANSIT`) with deterministic
tie-break; **A3** K3 departure template (close `LOCATED_IN`, journey props, Agent CAS, movement
Event, replay no-op); **A4** K4 arrival step (order after S2 barrier/before OBSERVE, `move-worker`
lease, idempotency key, `arrival_errors` counted not swallowed, arrives before activation); **A5**
K5 C05 update + transit exclusion from activation/anti-starvation/visibility/co-location
preconditions; **A6** K6 context `MIEJSCE` exits + prompt/hint truthfulness; **A7** K8 provider pair
+ re-stamp with movement counts and caveat; **A8** no regression (lint/format/mypy,
unit/contract/e2e, integration/concurrency, `make audit`); **A9** scope boundary (only
`src/socius_engine/{domain/{ontology,errors,models?}.py, orchestrator/{gatekeeper,validators,executor,tick_engine,activation,context_builder,turn}.py, graph/{seed,writer,repository?}.py, graph/cypher/{read,write,checks}/*.cypher}`,
`world/demo_v1.json`, `benchmarks/results` re-stamp,
`benchmarks/results/external/ab-armB-d49*/summary.json`, `tests/**`,
`docs/engineering/AUDIT_ANSWERS.md`; no `automation/**`, `TASKS.md`, `BACKLOG.md`, `README.md`,
`docs/thesis/**`, DOCX edit); **A10** determinism (journey keys/ids content-derived, arrival pass
idempotent, no wall clock in replay state, digest behaviour of `arrival_errors` pinned,
`TickReport.deterministic_digest()` unchanged for a no-move tick).

**BLOCKED clause.** `BLOCKED` only for external causes: the provider unreachable after the harness
retries, or a policy block (a file outside `ImplementerWrite`). Record the exact command, trace
excerpt and commit; do not edit generated artefacts or weaken a check.

## Out of scope

**D6** coordinates / 3D transforms / `target_position`; **D52** affordances + intent resolution
(exits are rendered as a plain line, not a general affordance system); multi-hop mechanics beyond
the deterministic min-tick path (no terrain, weights, capacities, tolls, random encounters);
journey cancellation/redirection; agents travelling together or meeting in transit; a travel
`Event` per intermediate hop (one departure + one arrival event, path recorded); economy/tolls;
`CONNECTS` mutation at runtime (routes are fixture data, no write template to edit edges); D50
metrics or recalibration; the integration roadmap (D53–D60) and the post-roadmap queue.

## Definition of done

A1–A10 hold; `CONNECTS` routes are validated fixture data; `MOVE_TO` is a journey with a departure
state, an engine-driven arrival at `T + travel_ticks`, and a deterministic min-tick path; in-transit
agents have no location, no turn and no visibility; C05 and activation follow; the rendered context
tells the truth about exits and travel time; `make audit` 0 fail; the recorded pair and re-stamped
mock summaries are committed; the auditor's PASS is the only thing that closes D49.

---

## D49 acceptance and merge record (architect, Round 96)

**Auditor verdict.** `AUDIT_REPORT.md` Round 96 (`Gate: D49`), audited commit
`b4af883a8b20b08c9bd41e5c03a1751de02a3999`, branch tip
`e24f5debce87ed4a244d48fc7ed8dd6cb208f84d` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.

**What shipped.** Movement realism (autonomy roadmap #6; promotes D5; decisions K1–K8):
- **K1 routes as data** — `CONNECTS` edge with validated `travel_ticks` 1..10 (symmetric, one stored
  edge; fixture `world/demo_v1.json`: `karczma ↔ rynek`, `travel_ticks: 2`).
- **K2 `MOVE_TO` journey** — deterministic min-tick path (Dijkstra by tick sum, lexicographic
  tie-break) read from the committed graph (`routes.cypher`); `E_LOCATION_UNREACHABLE` live,
  `E_ALREADY_THERE`, `E_IN_TRANSIT` added (`domain/errors.py:64-67`).
- **K3 departure** — `T18_move.cypher` replaces `T1_move.cypher`: closes `LOCATED_IN`, sets
  `moving_to`/`moving_from`/`arrival_tick`/`travel_ticks`/`moving_path`, movement Event at origin.
- **K4 arrival step** — `T19_arrive.cypher` + `arrivals.cypher`; engine pass after the S2 barrier and
  before OBSERVE (`tick_engine.py:241-244`), `move-worker` lease/namespace, idempotent key,
  `arrival_errors` counted/surfaced and digest-excluded (`domain/decision.py:303,382-388`).
- **K5 transit state** — C05 accepts "exactly one open `LOCATED_IN` or in transit"
  (`C05_location_cardinality.cypher`); activation score 0 reason `transit` and anti-starvation
  excluded; in-transit agents invisible to location joins/co-location by construction.
- **K6 context** — `MIEJSCE` exit list with travel ticks; prompt/hint states `MOVE_TO` takes ticks
  and cannot be cancelled.
- **K8 evidence** — mock re-stamp at `adb4834` (`dirty=false`, 30/30 `consistency_ok`,
  `degraded=0`; ablations keep the pre-existing 30/10 split); recorded `--s2` pair base `5115742`
  vs treatment `adb4834`, both 80/80 ticks, seed 42, `DeepSeek-V4.1-Flash`, `dirty=false`,
  `reset_verified=true`:
  - base: 129 turns, 49 degraded, 52 repairs, 0 `MOVE_TO`; treatment: 73 turns, 30 degraded,
    13 repairs, **8 `MOVE_TO`** (ticks 14, 21, 27×2, 48, 50, 69, 71), 0 `E_IN_TRANSIT` /
    0 `E_LOCATION_UNREACHABLE` / 0 `E_ALREADY_THERE`, `arrival_errors=0` on all 80 ticks,
    8 arrivals at ticks 16, 23, 29×2, 50, 52, 71, 73, 0 agents in transit at tick 80.
  - treatment degraded composition: `E_STALE_SNAPSHOT` 17 (base 41) + `E_TASK_REQUIREMENT_UNMET`
    13 (base 3 — the D48 delivery guard, now reachable because `COMPLETE_TASK` rose 6→20);
    `COMPLETE_TASK` 6→20, `INTERACT_WITH` 54→24, `WAIT` 13→2. Single seed, single provider —
    observability, stated as a caveat. Architect note: the degradation-rate target + per-reason
    breakdown belongs to D50/D70, not a D49 amendment.

**Checks (auditor round).** `make audit` 0 fail / 1 documented DOCX-mtime WARN / 8 info; ruff/format
clean; `mypy --strict` clean (50 files); unit/contract/e2e **1014 passed**; unit coverage **81.25 %**
(floor 60); integration/concurrency **155 passed** on real Neo4j 5.26; prompt consistency PASS.

**Auditor's non-blocking notes.** A9 file allowlist was under-inclusive (eight companion edits
disclosed and minimal — the architect widens future allowlists); arriving agents keep the departure
cooldown unless a signal wakes them; arrival Event `source` defaults to `"llm"` (cosmetic);
`ActionExecutor._move_routes` never cleared (cleanup-D49 candidate); one WAIT-row formatting
ambiguity in `AUDIT_ANSWERS.md`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxxv1mov-8ffb`, `--by human`, note:
standing owner delegation 2026-12-21 (all three roadmaps + each cleanup); D49 Round 96 PASS.
`merge-gate.sh --require-human-approval feature/d49-movement-realism` → `OK`.

**Merge record (no post-merge audit).** Merge commit
`93a2338d4c07e040fb1041efc5fe5ea915d4fada` (`--no-ff` of `feature/d49-movement-realism` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d49-movement-realism^{tree}
97023deeacbb25797dd650591b86eb046d4b22f8  (merge tree == branch tree)
97023deeacbb25797dd650591b86eb046d4b22f8
$ git diff --name-only b4af883..93a2338
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
33
$ git ls-files benchmarks/results/external | grep d49
benchmarks/results/external/ab-armB-d49-base/summary.json
benchmarks/results/external/ab-armB-d49/summary.json
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `5a4eb85..93a2338`.

**Post-merge.** `.worktrees/d49-movement-realism` removed; branch
`feature/d49-movement-realism` deleted; the treatment trace preserved host-locally at
`/private/tmp/d49-armB-d49-trace.jsonl` before removal (not tracked); `.worktrees/chore-d49`
(branch `chore/d49`) created; **cleanup-D49 opened**.

---


## cleanup-D49 acceptance and merge record (architect, cleanup Round 97)

**Auditor verdict.** `AUDIT_REPORT.md` Round 97 (`Gate: cleanup-D49`), audited commit
`cdb62f4c73a15dda4591c10bad65a22fb38f1562`, branch tip
`8bc9a6e6cdff898ab5033c8a20a27c0197d691a8` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Benchmark: neutral — cleanup-D49 (no re-stamp)`,
`Blockers: none`, `Required remediation: none`.

**Cleanup scope.** Docs-only, benchmark-neutral: `TECH_DEBT.md` (+**TD-058** `ActionExecutor._move_routes`
never cleared; +**TD-059** unreachable `if gatekeeper is None: return` in `_arrival_pass`; +**TD-060**
four duplicated `_*_gatekeeper` helpers; +**TD-061** unreferenced `_params` bindings
`arrival_tick`/`from_key` and `path` unused by `T19_arrive`; +**TD-062** engine arrival Event
`source` defaults to `"llm"`; +**TD-063** duplicated in-transit precheck; ~25 prior TD rows' line
references refreshed, TD-037 stale enum ref corrected) and `CLEANUP_ANSWERS.md` (`Verdict: READY`,
`Benchmark: neutral`, `Waiver: none`), plus `AUDIT_REPORT.md`. No `src/**`, `tests/**`,
`benchmarks/**`, `world/**`, `automation/**`, `tools/**`, `Makefile`, thesis/DOCX, `README.md`,
`TASKS.md` or `BACKLOG.md` change; no cleanup deletion or refactor.

**Human approval.** `approvals.mjs merge-approve` record `M-mxxv8exl-d7f6` (`--gate cleanup-D49`),
approved by **human** under the **standing owner delegation of 2026-12-21 (all three roadmaps +
each cleanup)**, bound to `chore/d49@8bc9a6e6cdff898ab5033c8a20a27c0197d691a8`;
`merge-gate.sh --require-human-approval chore/d49` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `7cd1801b25cb0e9b9413c479205941508b6ede6d`
(`--no-ff` of `chore/d49` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d49^{tree}
f6a9eb7094462dc18802490f177a31acbbb2f08e  (merge tree == branch tree)
f6a9eb7094462dc18802490f177a31acbbb2f08e
$ git diff --name-only cdb62f4..7cd1801
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `626afb0..7cd1801`.

**Post-merge.** `.worktrees/chore-d49` removed; branch `chore/d49` deleted; D49 and cleanup-D49
archived (housekeeping, this commit). **No active gate** — **owner hold (2026-12-21): the conductor
pauses after cleanup-D49**; D70 (provider-run efficiency), D50–D52, the integration roadmap
(D53–D60) and the post-roadmap queue (D61–D64/D68/D69/D67) are **not authorized** until the owner's
explicit pass.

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


## cleanup-D70 acceptance and merge record (architect, cleanup Round 100)

**Auditor verdict.** `AUDIT_REPORT.md` Round 100 (`Gate: cleanup-D70`), audited commit
`2e7966e96fc0321e74a7d99b71a2f49da90a53d1`, branch tip
`bb2a52ca66882824f5b1c42cc18320568e3dca38` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Benchmark: neutral — cleanup-D70 (no re-stamp)`,
`Blockers: none`, `Required remediation: none`.

**Cleanup scope.** Docs-only, benchmark-neutral: `TECH_DEBT.md` (**TD-009 marked done** — resolved by
the merged D70 B3 fix; +**TD-064** `DEFAULT_CONTEXT_BUDGET = 1200` duplication in
`tools/prompt_manifest.py:60`; +**TD-065** `_UsageMeter` pass-through wrappers
`benchmarks/harness/ab_external.py:249-269`; line-ref refreshes for TD-003/004/007 and
TD-011/035/040/047/052/061/062) and `CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`,
`Waiver: none`), plus `AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`,
`automation/**`, `tools/**`, `Makefile`, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md`
change; no cleanup deletion or refactor.

**Human approval.** `approvals.mjs merge-approve` record `M-mxxyme88-f81d` (`--gate cleanup-D70`),
approved by **human** under the **standing owner delegation of 2026-12-21 (all three roadmaps +
each cleanup)**, bound to `chore/d70@bb2a52ca66882824f5b1c42cc18320568e3dca38`;
`merge-gate.sh --require-human-approval chore/d70` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `37641322699983e2dc0710d4076210b91f41c644`
(`--no-ff` of `chore/d70` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d70^{tree}
93539bbfc6ddf0896c5bf896e72193168fe57e5f  (merge tree == branch tree)
93539bbfc6ddf0896c5bf896e72193168fe57e5f
$ git diff --name-only 2e7966e..3764132
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `e4ba654..3764132`.

**Post-merge.** `.worktrees/chore-d70` removed; branch `chore/d70` deleted; D70 and cleanup-D70
archived (housekeeping, this commit); **D50 opened**.

---

---

# D50 (active) — Living-simulation evaluation and dialogue quality (autonomy roadmap #7)

**Owner decision (2026-12-20):** autonomy roadmap #7, under the standing owner delegation; promotes
**D13** (80-tick evaluation across plan/effect arms), **D22** (dialogue brevity and variety,
prompt-side), **D21-a** (repeat-gate recalibration); rider **D17** (multi-seed strength); **owner
decision 2026-12-21 (degradation):** D50 declares the degradation target — a ceiling on *reducible*
reasons with per-reason breakdown, multi-seed protocol, transport failures tracked separately and
excluded, deterministic/scripted runs asserting 0 — **no numeric per-run threshold** (the owner
dropped the 10 % per-run idea; the harness reports the rate, it does not fail a run).
**Decisions (architect):**

- **M1 — metric suite (D13).** Add a deterministic, no-LLM-judge `evaluation` block to the harness
  summary (`benchmarks/harness/metrics.py` + `ab_external.py`), computed from reports/commands and
  the existing `outcome`/`degeneracy` blocks:
  - task completion: `verified_task_closures` / `claims_completed_tasks` / `task_claim_precision`;
  - `non_wait_turns` and `non_wait_rate` (`turns` minus `WAIT` action turns);
  - movement: `move_commits`, `arrival_errors`, agents in transit at horizon (from the committed
    `moving_to`/`arrival_tick` state);
  - speech: `speak_commits`;
  - consequence chains: `effect_changes` (existing verified effect changes: gold transfers, item
    placement/claim, task closures) plus `stimulus_followups` (a committed `SPEAK_TO` whose
    next-tick stimulus wakes a different agent — the D46 loop actually firing);
  - social-thread survival: maximal runs (gap ≤ 5 ticks) of ticks with `SPEAK_TO` between the same
    pair of agents — `thread_count`, `longest_thread_ticks`, `threads_with_both_speakers`;
  - dialogue degeneracy stays the existing `degeneracy` block (`six_gram_reuse`,
    `distinct_opener_ratio`, `engine_vocabulary`).
  Definitions are deterministic, unit-tested on synthetic reports, and documented in the docstring.
- **M2 — the four arms (D13) as a 2×2 factorial over existing knobs.** Arms: **`A_none`**
  (deterministic planner OFF, S2 narrator OFF), **`B_det`** (planner ON, S2 OFF), **`C_narr`**
  (planner OFF, S2 ON), **`D_both`** (planner ON, S2 ON). World effects and movement are on in
  every arm (D48/D49 shipped); the effects dimension is *not* re-run — the recorded D47/D48/D49
  pairs already bracket it and are cited as such. Harness wiring: a `planner` bool in the V4
  `--matrix` spec (`ab_external.py`, `TickEngine(enable_planner=…)`), single-arm path unchanged.
- **M3 — multi-seed protocol (D17 rider).** **3 seeds per arm** (`42`, `43`, `44`), 80 ticks, 3
  agents, `deepseek-flash`, `--s2` per arm flag, `--capture-rejections`, `dirty=false`,
  `reset_verified=true` → **12 recorded arms**; report per-arm **median and min–max** across seeds
  plus pooled counts. **Single provider** this gate; the second provider stays parked in D17/D56.
- **M4 — measurement budget (V5).** Arms 4, seeds 3, ticks 80, agents 3. Concurrency: V4 matrix
  workers up to **2** where the environment supports per-arm `NEO4J_DATABASE`; otherwise serial
  with the reason recorded (Neo4j Community has one user DB per container — a per-arm database
  that does not exist is a recorded incomplete arm, never silently mapped onto `neo4j`). Retry
  budget: harness `retries` (2) plus V4 transient backoff once; a failed arm after retry is
  recorded `incomplete` with reason and the matrix continues; no silent re-runs. Stop rule: the
  matrix is sized up front; no extra seeds are added after the fact.
- **M5 — D22 dialogue brevity/variety (prompt-side).** One clause in the S1 prompt/structured hint
  capping `dialogue` to a single sentence and forbidding restating one's own earlier line
  (no schema-length change; no new field). Prompt-affecting → the V1 manifest moves → pair
  required (also a measurement gate). Falsifiable prediction (record it, do not blur it):
  `six_gram_reuse` and truncated turns fall, events kept per turn rises, TTFT falls; if
  `six_gram_reuse` stays above 10 %, the hypothesis is wrong and the cause is scenario-side —
  report it as a **negative result**, do not iterate the prompt mid-gate.
- **M6 — D21-a repeat gate (policy, not prose).** `_REPEAT_WINDOW_TICKS` widened to **18**
  (`turn.py:69`, from 5; measured gaps are 12–14 ticks) and `DIALOGUE_SIMILARITY_THRESHOLD` to
  **0.65** (`turn.py:70`, band 0.60–0.70). Tests pin three cases: the older 0.937 pair blocked;
  `B_d20`'s 0.746 pair blocked; kael's t64/t67/t70 escalation (7 ticks apart, same demand, new
  tick number) **not** blocked. A blocked line stays a **repairable rejection** costing one repair
  attempt (the `repetitions_blocked` counter records it) — no LLM-judged prose score, ever.
- **M7 — degradation target (owner 2026-12-21).** Report per arm × seed and pooled
  `degraded/turns` + `degraded_reasons` (V5 fields). **Transport failures** (`InferenceClientError`,
  `E_EMPTY_RESPONSE` transport cause) are listed separately and **excluded** from the target;
  deterministic/scripted runs assert **0** degraded. No per-run threshold. Rule: an arm whose
  pooled reducible rate exceeds the recorded D70 treatment baseline (0.2188) by >5 points must
  name its cause in the evidence (expected for `A_none` if plans cause engagement; still named).
- **M8 — evidence.** V1 manifest pair (base vs implementation, `pair_required: true`), **V3 base
  pre-run** (architect pre-runs the base arm from `3764132` at seed 42, `B_det` configuration,
  records base commit + manifest; implementer copies the summary and runs the 12-arm matrix at the
  implementation commit), the 12 arm summaries + `matrix-summary.json`, mock re-stamp at the
  implementation commit, and a written reading of M1–M7 including any negative result.

## Where this gate starts (read from the tree 2026-12-22, `main` @ `3764132`)

- `benchmarks/harness/metrics.py` has `metrics_from_reports`, `degeneracy_from_reports`,
  `outcome_from_reports`, `wilson_interval`, `ratio_block` — the `evaluation` block is additive;
  existing keys stay readable/unchanged in meaning.
- `ab_external.py`: V4 `--matrix` spec keys are `arm, out, s2, seed, ticks, context_tokens,
  database` (`_MATRIX_SPEC_KEYS`); `TickEngine(...)` is constructed at `ab_external.py:549` and
  accepts `enable_planner` (`tick_engine.py:189,212,914-919`); `--s2` toggles the S2 narrator.
- Repeat gate: `_REPEAT_WINDOW_TICKS = 5` (`turn.py:69`), `DIALOGUE_SIMILARITY_THRESHOLD = 0.85`
  (`turn.py:70`), `_REPEAT_REPAIR_HINT` (`turn.py:454`), check at `turn.py:632-655` / rejection at
  `turn.py:1075-1102`; `repetitions_blocked` is already reported per turn and in metrics.
- Prompt surfaces: `SYSTEM_PROMPT` (`turn.py:181-194`), `_structured_hint` (`turn.py:740-783`); the
  V1 manifest tool is `tools/prompt_manifest.py` (`manifest`, `eligibility`).
- V5 summary fields exist (`usage`, `incomplete`, `degraded_rate`, `degraded_reasons`,
  `conflict_retry`); `outcome`/`degeneracy` blocks exist; `ab_external.py` has `--workers`,
  `--matrix`, `--assemble`.
- V3/V6 rules and the evidence format are in `WORKFLOW.md:714-768`.

## D50-T1. Evaluation metric block (M1)

`metrics.py` `evaluation_from_reports` (pure, additive) + summary wiring; unit tests on synthetic
reports (counts, rates, threads, consequence chains, transit at horizon); existing metrics
untouched.

## D50-T2. Four-arm matrix wiring + 12-arm budget (M2, M4)

`ab_external.py` matrix `planner` bool + `TickEngine(enable_planner=…)`; matrix spec for the four
arms; V4 worker budget declared; deterministic sorted assembly; incomplete arms recorded.

## D50-T3. D22 prompt clause + D21-a repeat gate (M5, M6)

Prompt clause (single sentence + no restatement); repeat constants 18 / 0.65 with the three pinned
unit tests and the repairable-rejection decision; schema untouched.

## D50-T4. Degradation reporting rule (M7)

Per-arm × seed and pooled degraded rate + per-reason; transport separate; deterministic/scripted 0;
regression-by->5-points explanation rule; no per-run threshold.

## D50-T5. Runs, evidence and reading (M8)

V1 manifest pair + eligibility; V3 base pre-run (`3764132`, seed 42, `B_det` config); 12 recorded
arms (`A_none`, `B_det`, `C_narr`, `D_both` × seeds 42/43/44) with V5 fields; per-arm median/min–max;
mock re-stamp at the implementation commit; D22 prediction verdict (including a negative result);
written reading.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` answers **A1–A10**: **A1** evaluation block (definitions + unit
tests + emitted fields); **A2** four arms + matrix wiring (`planner` key, `enable_planner`, specs) +
12 arm summaries/matrix-summary; **A3** D22 clause + manifest hash moved + falsifiable prediction
verdict (six_gram_reuse, truncated, events kept, TTFT) vs the base pre-run; **A4** D21-a constants +
three pinned cases + repairable-rejection decision (`repetitions_blocked`); **A5** degradation report
(per-arm × seed + pooled rate and reasons, transport separate, deterministic/scripted 0, regression
rule); **A6** manifest pair + eligibility (`pair_required: true` since the prompt moved) + V3 base
pre-run record (commit, manifest, summary); **A7** per-arm median/min–max table across seeds;
**A8** honest reading (what the numbers say; a failed D22 prediction is a negative result); **A9**
regression (lint/format/mypy, unit/contract/e2e, integration/concurrency, `make audit` 0 fail, mock
re-stamp at the implementation commit); **A10** scope boundary (only
`benchmarks/harness/{metrics,ab_external}.py`, `benchmarks/results/**`,
`src/socius_engine/orchestrator/{turn,tick_engine}.py` + necessary companion edits disclosed,
`tests/**`, `docs/engineering/{AUDIT_ANSWERS}.md`; no `TASKS.md`, `BACKLOG.md`, `README.md`,
`docs/thesis/**`, DOCX edit; no digest-contract change; no world/fixture behaviour; no D51/D52
feature).

**BLOCKED clause.** `BLOCKED` only for external causes: the provider unreachable after the harness
retries, or a policy block (a file outside `ImplementerWrite`). Record the exact command, trace
excerpt and commit; do not edit generated artefacts or weaken a check.

## Out of scope

D51/D52 features; D56 scale matrix / V2 arm reuse; a second provider/model (stays parked in
D17/D56); a numeric per-run degradation threshold (owner dropped it); LLM-judged prose scoring;
D62 conflict diagnostics; scenario/world changes (D23); new actions or fields; the integration
roadmap (D53–D60) and the post-roadmap queue.

## Definition of done

A1–A10 hold; the evaluation metric block, the four-arm × three-seed matrix, the D22 prompt clause,
the D21-a repeat gate, the degradation report and the evidence (manifest pair, V3 base pre-run,
12 arm summaries, mock re-stamp, honest reading with any negative result) are committed; `make
audit` 0 fail; the auditor's PASS is the only thing that closes D50.

---

## D50 acceptance and merge record (architect, Round 101)

**Auditor verdict.** `AUDIT_REPORT.md` Round 101 (`Gate: D50`), audited commit
`686a1101e0793decce42ce1ffa73f479c22677e7`, branch tip
`c4fa97cb3da6d8dcc6fe34a4f8aa76e6721d09f1` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`, `Required remediation: none`. First-pass
PASS — no FAIL round.

**What shipped.** Living-simulation evaluation + dialogue quality (autonomy roadmap #7; promotes
D13, D22, D21-a; riders D17 + the owner degradation target):
- **M1 evaluation block** (`benchmarks/harness/metrics.py` + `ab_external.py`): task completion
  (`verified_task_closures`, `claims_completed_tasks`, `task_claim_precision`), `non_wait_turns` +
  rate, movement (`move_commits`, `arrival_errors`, `agents_in_transit_at_horizon`), `speak_commits`,
  consequence chains (`effect_changes`, `stimulus_followups`), social threads (`thread_count`,
  `longest_thread_ticks`, `threads_with_both_speakers`); degeneracy kept. Deterministic, no LLM judge.
- **M2 four arms** as 2×2 (planner × S2): `A_none` (planner off, S2 off), `B_det` (planner on, S2 off),
  `C_narr` (planner off, S2 on), `D_both` (planner on, S2 on); `--planner/--no-planner` + matrix
  `planner` key + `TickEngine(enable_planner=…)` wiring; effects/movement on in every arm (the
  effects dimension cited from D47–D49 history, not re-run).
- **M3/M4 3 seeds × 4 arms = 12 recorded arms** (seeds 42/43/44, 80 ticks, 3 agents,
  `deepseek-flash`, `dirty=false`, `reset_verified=true`); `matrix-summary.json` `completed=12,
  failed=0`, `workers: 1` (Neo4j Community has one user DB per container — arms ran as single-arm
  commands on exclusive containers in two lanes and were assembled deterministically with
  `--assemble-matrix`; disclosed, nothing silently mapped onto `neo4j`).
- **M5 D22 dialogue clause** (`turn.py:197`, one short sentence + no restatement; schema untouched) —
  **prediction negative, reported honestly**: `six_gram_reuse` fell (base 0.1138 → `B_det_s42` 0.0,
  pooled `B_det` max 0.0354) but truncated turns rose and decision-level `dialogue` schema
  rejections (`Value error, dialogue requires action SPEAK_TO`) surged (base 10 attempts →
  `B_det_s42` 104; seeds 43/44 171/209), pushing every pooled arm above the D70 baseline +5 points.
- **M6 D21-a repeat gate**: `_REPEAT_WINDOW_TICKS = 18`, `DIALOGUE_SIMILARITY_THRESHOLD = 0.65`
  (`turn.py:72-73`); three pinned cases (0.937 blocked, 0.746 blocked, kael t64/t67/t70 not
  blocked); blocked line stays a repairable rejection (`repetitions_blocked` pooled 17: A_none 5,
  B_det 4, C_narr 1, D_both 7).
- **M7 degradation report**: per-arm × seed + pooled rate and `degraded_reasons`, transport split
  (`E_EMPTY_RESPONSE` 2, excluded), deterministic/scripted **0** (mock 30/30 `degraded=0`, ablation
  diffs 0 vs `main`), no per-run threshold; the >5-point regression rule is applied and explained
  in the reading.
- **M8 evidence**: manifest pair replayed (`BASE_MATCH`/`NEW_MATCH`/`ELIG_MATCH`, eligibility
  `pair_required: true`, reasons `manifest_hash_changed`, `measurement_gate`, `no_prior_activation`,
  zero activation reported as negative); **V3 base pre-run** `3764132` seed 42 `B_det` config:
  70 turns, 19 degraded (0.2714), `conflict_retry` 3; mock re-stamp at `7dfd6a2` (0 behavioural
  diffs vs `main`, `dirty=False`). Pooled evaluation counts: `non_wait_turns=866/0.6006`,
  `move_commits=35`, `arrival_errors=0`, `agents_in_transit_at_horizon=0`, `speak_commits=446`,
  `effect_changes=6`, `stimulus_followups=438`, `thread_count=80` (45 with both speakers),
  `verified_task_closures=2` / `claims_completed_tasks=122` (precision 0.0164).

**Checks (auditor round, clean tree).** `make audit` 0 fail / 1 documented DOCX-mtime WARN; ruff
check clean, format `223 files already formatted`; `mypy --strict` clean (50 files);
unit/contract/e2e **1075 passed**; real-Neo4j integration **152 passed** + concurrency **6 passed**;
`check-role-scope.sh implementer main` OK; DOCX blob identical to `main`.

**Incidents recorded (no waiver).** First implementer run hit its 10 800 s per-role timeout after
committing `7dfd6a2` and running the matrix in two lanes (two Neo4j containers); the orphaned
`D_both_s43`/`D_both_s44` harnesses were killed by the architect once their provider transport died
with the role sandbox; 8 arms were already valid, 4 were rerun clean by the fresh implementer
(`686a110`) — Round 101 PASS. V3 base pre-run executed by the architect this gate
(`/private/tmp/d50-base`, `B_det` config, base manifest committed). One treatment trace (`D_both_s44`)
was preserved at `/private/tmp/d50-traces/trace.jsonl`; the bulk copy overwrote the other same-named
per-arm files and the worktree removal took the rest — the 12 committed summaries and
`matrix-summary.json` are the record (trace retention for external arms remains a D70/BACKLOG
candidate, not a D50 defect).

**Human approval.** `approvals.mjs merge-approve` record `M-mxy8qsfk-b59a`, `--by human`, note:
standing owner delegation 2026-12-21 (all three roadmaps + each cleanup); D50 Round 101 PASS.
`merge-gate.sh --require-human-approval feature/d50-living-sim-evaluation` → `OK`.

**Merge record (no post-merge audit).** Merge commit `8c6950de3ad36441516cf5c0bd949e3f65b0cc87`
(`--no-ff` of `feature/d50-living-sim-evaluation` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d50-living-sim-evaluation^{tree}
84e8cca4aaf5a24b97e17c7b5a5e5e5ce7a179e7  (merge tree == branch tree)
84e8cca4aaf5a24b97e17c7b5a5e5e5ce7a179e7
$ git diff --name-only 686a110..8c6950d
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `624ca0b..8c6950d`.

**Post-merge.** `.worktrees/d50-living-sim-evaluation` removed; branch
`feature/d50-living-sim-evaluation` deleted; `.worktrees/chore-d50` (branch `chore/d50`) created;
**cleanup-D50 opened**.

---


## cleanup-D50 acceptance and merge record (architect, cleanup Round 103)

**Auditor verdict.** `AUDIT_REPORT.md` Round 103 (`Gate: cleanup-D50`), audited commit
`2a7cfd62e9d8230e93645c15123a44590339001a`, branch tip
`010a47d9e5786f4e49a25ccc749546f96ba26366` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Benchmark: neutral — cleanup-D50 (no re-stamp)`,
`Blockers: none`, `Required remediation: none`.

**Remediation history.** Round 102 **FAIL** (cleanup content commit `f7fd4f7`): (1) the cleaner edited
a comment in `src/socius_engine/simulation/scripted_inference.py` without an approved TD entry
(stale `DIALOGUE_SIMILARITY_THRESHOLD` 0.85 → 0.65 comment) — cleanup gates are register/evidence-only;
(2) `CLEANUP_ANSWERS.md`/`TECH_DEBT.md` misquoted `make audit` (`only docs/artefacts changed since`
vs the real `benchmark-neutral cleanup since (tests/imports/deletions)`). Remediation `122b696`
reverted the source edit, recorded **TD-071** (stale comment, `candidate`) and corrected the quoted
output; Round 103 PASS.

**Cleanup scope.** Docs-only, benchmark-neutral final delta (`34cdf6b`..`010a47d`): `TECH_DEBT.md`
(+**TD-066** duplicated `_logical_arm_group`/`_arm_group`; +**TD-067** duplicated
`_merge_counts`/`_merge_histogram`; +**TD-068** unused `retry_attempts` in `assemble_matrix`;
+**TD-069** duplicated CONNECTS/`travel_ticks` parsing in `metrics.py`; +**TD-070** dead branch in
`test_d50_dialogue.py::_ctx`; +**TD-071** stale `scripted_inference.py` repeat-threshold comment;
line-ref refreshes TD-003/007/009/011/035/065), `CLEANUP_ANSWERS.md`, `AUDIT_REPORT.md`. No
`src/**`, `tests/**`, `benchmarks/**`, `world/**`, `automation/**`, `tools/**`, `Makefile`,
thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md` change in the final delta.

**Human approval.** `approvals.mjs merge-approve` record `M-mxy8y7l3-cc98` (`--gate cleanup-D50`),
approved by **human** under the **standing owner delegation of 2026-12-21 (all three roadmaps +
each cleanup)**, bound to `chore/d50@010a47d9e5786f4e49a25ccc749546f96ba26366`;
`merge-gate.sh --require-human-approval chore/d50` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `84caeb5af39d2b7ef553621cfd0cb83c3c82ccb7`
(`--no-ff` of `chore/d50` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d50^{tree}
da048b6bee475606b680760a8ec7553b3856ad0f  (merge tree == branch tree)
da048b6bee475606b680760a8ec7553b3856ad0f
$ git diff --name-only 2a7cfd6..84caeb5
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `458b9d2..84caeb5`.

**Post-merge.** `.worktrees/chore-d50` removed; branch `chore/d50` deleted; D50 and cleanup-D50
archived (housekeeping, this commit); **D51 opened**.

---

---

# D51 (active) — Improvised acts + declarative task conditions (autonomy roadmap #8)

**Owner direction (2026-12-20):** the action-channel split — world state stays a closed write surface,
the **observation** channel opens (`IMPROVISE` → an event only) and **task goals** become data
(declarative conditions). **Decisions (architect):**

- **I0 — the recorded open questions, answered (recommended defaults from `BACKLOG.md` § Action
  channels).** (a) **Improv cap:** no numeric cap in D51 — at most one `IMPROVISE` per turn by
  construction; `improv_commits` is counted per arm/agent; a cap is deferred to D52/D56 if the
  recorded pair shows drift (measured first). (b) **Stimulus:** **yes** — a committed `IMPROVISE`
  re-enters the D46 stimulus loop for co-located witnesses next tick (actor excluded; summary
  `"<actor>: <what>"` truncated to the existing stimulus limit; deterministic `event_id` via
  `derive_seed(session_seed, tick, "improv:" + event_key)`; replay enqueues once); non-speech typed
  effects stay non-stimulating. (c) **Event kind name:** `EventKind.ACTION = "action"` (`IMPROVISE`
  is the verb; the kind names the channel). (d) **Condition DSL:** a closed structured object (not
  free text), exactly four predicates — `at(agent, loc)`, `item_at(item, loc)`,
  `item_owned(item, agent)`, `debt_amount(fact, 0)` — validated at fixture load and run as static
  read guards against the committed graph.
- **I1 — `IMPROVISE` action.** `{"type": "IMPROVISE", "what": <1..200 chars>, "rationale": <…>}`
  joins the S1 action union; the prompt/contract hint opens the door explicitly ("an act no typed
  verb covers → `IMPROVISE`; it records an event, nothing else"). No new field; no other action
  changes; no new `EventKind` beyond `ACTION`.
- **I2 — the event only (no write beyond it).** Static write template `T17_improv_event.cypher`
  (kind `improv`): `:Event {kind: 'action', visibility: 'PUBLIC', key: e_<turn_id>:improv}`, actor
  `PARTICIPATED_IN`, `OCCURRED_AT` the actor's location, co-located witnesses via the D35-T2 logic;
  Agent version CAS; **no Fact, no Item, no relation, no task, no belief**; replay no-op via the turn
  ledger/key; `event_key`/summary derived deterministically.
- **I3 — validation.** `what` non-empty ≤ 200 chars; the D41 cypher/vocab scan (`E_CYPHER_LEAK`)
  covers `what` and `rationale`; an in-transit actor is refused with the existing `E_IN_TRANSIT`;
  committed improv is counted (`improv_commits`); failed improv is counted (`improv_degraded`); no
  LLM judge, no prose score.
- **I4 — visibility and stimulus.** The action event renders in `ZDARZENIA` like any Event and is
  visible only to participants/perceivers via the existing `ego_vis_d*` witness rule; co-located
  witnesses receive the next-tick stimulus (D46 loop extended to `action` events; actor excluded);
  no other activation change.
- **I5 — declarative task conditions.** `TaskSeed.condition` (optional, structured) validated at
  fixture load (unknown kind, unknown/missing param, dangling refs → `ValueError`, never a silent
  seed); four static read templates (one per predicate, e.g. `T22_condition_at.cypher` …) executed
  by a small dispatch; `COMPLETE_TASK SUCCESS` runs the task's condition guard. **Legacy
  `deliver_item` stays supported and compiles to `condition: item_at(deliver_item, location)`** —
  one canonical guard path; `T12_task_settled_guard` (settled dependency) and
  `T21_delivery_guard` (item at location) are the existing specializations and stay semantically
  equivalent. `world/demo_v1.json` unchanged (no new scenario content in this gate).
- **I6 — unmet-condition visibility + repairable precheck (degradation placement, owner decision
  2026-12-21).** The rendered task line shows the task condition and its snapshot status
  (`warunek: item_at(i_ziola, rynek) — NIESPEŁNIONY`); `SemanticValidator` prechecks
  snapshot-derivable conditions and refuses with a **repairable** `E_TASK_REQUIREMENT_UNMET`; the
  commit-time guard remains as the race-safe backstop and degrades only if state moved between
  snapshot and commit. Evidence reports `E_TASK_REQUIREMENT_UNMET` split repairable vs degraded
  before→after (D50 base: 15 of 19 degraded turns were this class).
- **I7 — evidence (prompt-affecting + behaviour-changing → pair mandatory).** V1 manifest pair
  (prompt moved), **V3 base pre-run** by the architect from `84caeb5` (seed 42, `--s2`), recorded
  pair base vs treatment (80 ticks, seed 42, `deepseek-flash`, `--s2 --capture-rejections`,
  `dirty=false`, `reset_verified=true`), mock re-stamp at the implementation commit, D50 evaluation
  metrics on the pair (`improv_commits`, `improv_degraded`, `non_wait_rate`,
  `verified_task_closures` / `claims_completed_tasks` / precision, condition-refusal split,
  degraded rate + reasons, `E_CYPHER_LEAK` on `what`), single-seed caveat. Mechanism proof is the
  deterministic unit/integration suite.

## Where this gate starts (read from the tree 2026-12-22, `main` @ `84caeb5`)

- Action union `domain/actions.py` (`AgentAction`, `KNOWN_ACTION_TYPES` in `validators.py`),
  `AgentDecision` (`domain/decision.py`), `EventKind` (`domain/enums.py`), `EventSeed`/`TaskSeed`
  literals and `WorldFixture` (`domain/ontology.py`).
- Mapping/writer: `gatekeeper._base_actions` / `to_validated_actions`, `writer.TEMPLATE_BY_KIND`
  and `_params`, `executor._map_action`; existing templates `T12_task_settled_guard.cypher`,
  `T21_delivery_guard.cypher`, `T2_speak.cypher`, write templates under `graph/cypher/write/`.
- Stimulus loop is speech-only (`tick_engine._ingest_speech_stimuli`, D46/D48-E7); witness logic in
  `T2_speak.cypher` / `event_participants.cypher`.
- Context: `context_builder` task rendering (`ZADANIA` line) and event lines; `validators`
  `E_CYPHER_LEAK` scan; `D50` evaluation metrics in `benchmarks/harness/metrics.py`.

## D51-T1. `IMPROVISE` action, template and validation (I1–I3)

Action schema + hint; gatekeeper mapping + writer template `T17_improv_event.cypher`; `what` length
+ cypher/vocab scan + `E_IN_TRANSIT`; counters; replay no-op.

## D51-T2. Stimulus and visibility (I4)

`action` events enter the D46 stimulus loop for co-located witnesses (actor excluded; deterministic
id; replay once); `ZDARZENIA` rendering; witness-only visibility through `ego_vis_d*`.

## D51-T3. Declarative task conditions (I5)

`TaskSeed.condition` schema + fixture validation; four static read guards; `COMPLETE_TASK SUCCESS`
runs the condition; `deliver_item` compiled to `item_at`; equivalence tests.

## D51-T4. Unmet-condition visibility + repairable precheck (I6)

Context task line renders the condition and status; validator precheck (repairable); commit-time
guard stays as backstop; refusal split counted.

## D51-T5. Evidence and regression (I7)

Manifest pair + eligibility; V3 base pre-run; recorded pair with evaluation/improv/condition-split
numbers and caveat; mock re-stamp; lint/format/mypy; unit/contract/e2e; integration/concurrency;
`make audit` 0 fail.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` answers **A1–A10**: **A1** `IMPROVISE` action schema + hint +
`T17_improv_event.cypher` (only the Event: fields, actor, witnesses, key, replay no-op, no other
write); **A2** validation (length, `E_CYPHER_LEAK`, `E_IN_TRANSIT`, counters); **A3** stimulus +
visibility (witness stimulus next tick, actor excluded, deterministic id, one enqueue, `ZDARZENIA`,
non-participant sees nothing); **A4** condition DSL fixture validation + four guards + `deliver_item`
equivalence; **A5** unmet-condition visibility + repairable precheck + commit-time backstop (split
counts before→after); **A6** manifest pair + eligibility (`pair_required: true`) + V3 base pre-run
record; **A7** recorded pair with D50 evaluation metrics (`improv_commits`, `improv_degraded`,
non-WAIT rate, closures/claims/precision, degraded rate + reasons) and single-seed caveat;
**A8** honest reading (what the pair does and does not show, including a negative result); **A9** no
regression (lint/format/mypy, unit/contract/e2e, integration/concurrency, `make audit` 0 fail, mock
re-stamp at the implementation commit); **A10** scope boundary (only the `ImplementerWrite` areas +
necessary companion edits disclosed; no `TASKS.md`, `BACKLOG.md`, `README.md`, `docs/thesis/**`,
DOCX edit; no digest-contract change; no D52 affordance/intent work; no fixture change).

**BLOCKED clause.** `BLOCKED` only for external causes: the provider unreachable after the harness
retries, or a policy block (a file outside `ImplementerWrite`). Record the exact command, trace
excerpt and commit; do not edit generated artefacts or weaken a check.

## Out of scope

D52 affordances + intent resolver; a general condition language beyond the four predicates; scenario
content changes (`world/demo_v1.json` untouched); new `EventKind`s beyond `ACTION`; a numeric improv
cap; LLM-judged prose; D53+ (integration roadmap); any world/behaviour change outside I1–I6.

## Definition of done

A1–A10 hold; `IMPROVISE` writes only an `action` event with co-located witnesses, deterministic id
and next-tick stimulus; declarative conditions are fixture-validated, guarded and equivalent to
`deliver_item`; unmet conditions are visible and prechecked repairably with the commit-time
backstop; manifest pair + V3 base pre-run + recorded pair + mock re-stamp committed; `make audit`
0 fail; the auditor's PASS is the only thing that closes D51.

---

## D51 acceptance and merge record (architect, Round 104)

**Auditor verdict.** `AUDIT_REPORT.md` Round 104 (`Gate: D51`), audited commit
`9a25311caec3622726fd3f76a9a7608d207b5672`, branch tip
`3137bbe132cc71bca3984c804528dcadd7896851` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`, `Required remediation: none`. First-pass
PASS.

**What shipped.** Improvised acts + declarative task conditions (autonomy roadmap #8; open questions
answered in I0):
- **I1–I3 `IMPROVISE`** (`domain/actions.py:112-126`; `EventKind.ACTION = "action"` only new kind):
  `what` 1..200 non-blank, cypher/vocab scan covers `what` with `/action/what` pointer,
  `E_IN_TRANSIT` in both layers; one `improv` action → `T17_improv_event.cypher` writes **only** a
  PUBLIC `action` Event (`e_<turn_id>:improv`, actor + D35-T2 co-located witnesses `PARTICIPATED_IN`,
  `OCCURRED_AT`, Agent version CAS; no Fact/Item/Task/relation/belief; replay no-op); counters
  `improv_commits`/`improv_degraded`/`cypher_leak_on_what`; executor `OBSERVE` command (no world mutation).
- **I4 stimulus + visibility**: D46 loop extended to `action` events only — co-located witnesses
  next tick, actor excluded, deterministic id `derive_seed(…, "improv:" + event_key)`, replay
  enqueues once; witness-only visibility via unchanged `ego_vis_d*`; non-speech typed effects
  enqueue nothing.
- **I5 declarative conditions** (`domain/conditions.py:33-202`): closed `TaskCondition`
  (`extra="forbid"`, four predicates `at`/`item_at`/`item_owned`/`debt_amount`), fixture-load
  dangling-ref `ValueError`, persisted props, four static read guards
  `T22_condition_at`/`T23_condition_item_at`/`T24_condition_item_owned`/`T25_condition_debt_amount`,
  canonical guard dispatch (`writer.py:268-289`), `T12` still runs, `T21_delivery_guard` retained and
  tested equivalent to `T23`; legacy `deliver_item` compiles to `item_at`; fixture sha256 identical
  to `main`.
- **I6 visibility + repairable precheck**: task line renders `warunek: <cond> — NIESPEŁNIONY/SPEŁNIONY`
  (`context_builder.py:502-548`); `SemanticValidator` prechecks snapshot-derivable unmet conditions
  with a **repairable** `E_TASK_REQUIREMENT_UNMET` (`retryable=True`, pointer `/action/task_id`);
  commit-time guard stays as backstop (`Conflict`, policy REJECT, `guard=condition_<kind>`);
  `condition_refusal` split counted in metrics.
- **I7 evidence**: manifest pair replayed (`new` sha `2b9aa8aa…`, `eligibility` sha `45f5e37d…`,
  `pair_required: true`, reasons `manifest_hash_changed` + `measurement_gate` + `no_prior_activation`;
  changed hashes: action schema, five mock contexts, structured hint, system prompt; fixture/S2/repair
  unchanged); **V3 base pre-run** `84caeb5` (architect, seed 42, `--s2`, `dirty=false`,
  `reset_verified=true`, 80/80): 107 turns, **56 degraded (0.5234)**, `conflict_retry` 12; treatment
  `092690a`: 124 turns, **49 degraded (0.3952)**, reasons `E_SCHEMA_TYPE` 47 + `E_CYPHER_LEAK` 2
  (base: schema 32, stale 9, illegal transition 5, task-requirement 8, truncated 2); closures/claims/
  precision 0/19/0.0 → 1/5/0.2; non-WAIT 0.6542 → 0.5806; transport failures 0 both arms; mock
  re-stamp at `092690a` (`dirty=False`, behavioural columns unchanged).
- **Honest negative results (stated, not hidden):** treatment pair sampled **zero `IMPROVISE`**
  (`improv_commits=0`, `cypher_leak_on_what=0`) — negative activation, mechanism proven by the
  deterministic suite; zero `E_TASK_REQUIREMENT_UNMET` in treatment (the precheck moved the class to
  repairable; zero-observation on this sample, not a measured rate reduction); `E_SCHEMA_TYPE` rose
  32→47 (the D22 clause's `dialogue requires action SPEAK_TO` wave persists).

**Checks (auditor round, clean tree).** `make audit` 0 fail / 1 documented DOCX-mtime WARN; `make
lint` clean (226 files); `make typecheck` clean (51 source files); unit/contract/e2e **1114 passed**
(39 D51 unit); real-Neo4j integration **159 passed** (7 D51), concurrency **6 passed**; scope
boundary verified (37 changed paths inside `ImplementerWrite`, fixture identical, no forbidden paths).

**Non-blocking notes.** A9's wording on the non-stamp mock diff omitted the `wall_s` timing column
(only `commit`/`wall_s`/`dirty` are expected exclusions — noted for future evidence); commit-time
condition guards rely on seeded `condition_kind` props (fresh seeding compiles legacy `deliver_item`;
no migration required by the contract).

**Human approval.** `approvals.mjs merge-approve` record `M-mxyb6zze-cea0`, `--by human`, note:
standing owner delegation 2026-12-21 (all three roadmaps + each cleanup); D51 Round 104 PASS.
`merge-gate.sh --require-human-approval feature/d51-improv-conditions` → `OK`.

**Merge record (no post-merge audit).** Merge commit `15078dcc62533c13b905be12500a395a06bea1d5`
(`--no-ff` of `feature/d51-improv-conditions` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d51-improv-conditions^{tree}
bb8ab8c3664b10a589e712d5e2b1d944d2f6cbec  (merge tree == branch tree)
bb8ab8c3664b10a589e712d5e2b1d944d2f6cbec
$ git diff --name-only 9a25311..15078dc
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `8cb8289..15078dc`.

**Post-merge.** `.worktrees/d51-improv-conditions` removed; branch
`feature/d51-improv-conditions` deleted; `.worktrees/chore-d51` (branch `chore/d51`) created;
**cleanup-D51 opened**.

---


## cleanup-D51 acceptance and merge record (architect, cleanup Round 105)

**Auditor verdict.** `AUDIT_REPORT.md` Round 105 (`Gate: cleanup-D51`), audited commit
`ebde34c42e16d7d8a48f2418add622f74879c4a6`, branch tip
`88de43afb6facb2944ffc29843d70ec08d704dd2` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Benchmark: neutral — cleanup-D51 (no re-stamp)`,
`Blockers: none`, `Required remediation: none`.

**Cleanup scope.** Docs-only, benchmark-neutral (`b3e7916` + `ebde34c`): `TECH_DEBT.md` (**TD-055
done** — D48's stale `E_UNKNOWN_ACTION` hint resolved by D51's `KNOWN_ACTION_TYPES` update;
+**TD-072** unused `"what"` binding in `writer._params`; +**TD-073** unreachable final `return None`
in `evaluate_condition`; +**TD-074** `_cypher_leak_pointer` reads `action.dialogue` while the scan
reads `decision.dialogue`; +**TD-075** `T21_delivery_guard` retained as the T21↔T23 equivalence
reference with no production caller; D51 line-ref refreshes) and `CLEANUP_ANSWERS.md` (`Verdict:
READY`, `Benchmark: neutral`, `Waiver: none`), plus `AUDIT_REPORT.md`. No `src/**`, `tests/**`,
`benchmarks/**`, `world/**`, `automation/**`, `tools/**`, `Makefile`, thesis/DOCX, `README.md`,
`TASKS.md` or `BACKLOG.md` change; the Round-102 lesson held (no `src/` comment edit this time).

**Human approval.** `approvals.mjs merge-approve` record `M-mxybdbn8-17c4` (`--gate cleanup-D51`),
approved by **human** under the **standing owner delegation of 2026-12-21 (all three roadmaps +
each cleanup)**, bound to `chore/d51@88de43afb6facb2944ffc29843d70ec08d704dd2`;
`merge-gate.sh --require-human-approval chore/d51` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `08ad95ae2f8449db6e615fcea906a5f04dbcee84`
(`--no-ff` of `chore/d51` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d51^{tree}
1e59c74d5cad6bc964ce78042819b86185ada172  (merge tree == branch tree)
1e59c74d5cad6bc964ce78042819b86185ada172
$ git diff --name-only ebde34c..08ad95a
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `69bdf27..08ad95a`.

**Post-merge.** `.worktrees/chore-d51` removed; branch `chore/d51` deleted; D51 and cleanup-D51
archived (housekeeping, this commit); **D52 opened**.

---

---

# D52 (active) — Affordances + intent resolution (autonomy roadmap #9)

**Owner direction (2026-12-20):** affordances + intent resolution — the last autonomy-roadmap gate;
builds on D48 effects, D49 exits, D51 conditions/improv. **Owner decision 2026-12-21 (degradation):**
affordances gate closure — offer `COMPLETE_TASK` only when its condition is satisfied. **Decisions
(architect):**

- **A1 — deterministic affordance rendering from world data (`DOSTĘPNE` block).**
  `context_builder` renders one new section from the same authorised snapshot (never the fixture
  list), deterministic order, one line per offerable slice, nothing when empty:
  - items: `PRZEDMIOT i:<key>|<name>|TAKE` only when the item is placed at the actor's location and
    unowned; `DROP`/`USE` when owned; `GIVE` when owned **and** a co-located agent exists — only
    verbs whose snapshot preconditions hold;
  - agents (co-located, excluding self): `AGENT a:<key>|<name>|SPEAK_TO,PAY_GOLD` (`PAY_GOLD` only
    when the actor's `gold` ≥ 1);
  - tasks assigned to the actor: `ZADANIE <key>|BEGIN_TASK` for open/startable tasks;
    **`COMPLETE_TASK` only when the task's condition is satisfied** on the snapshot (D51
    `evaluate_condition`; tasks without a condition are offered as today) — the enforcement stays
    D51's repairable precheck + commit-time backstop, the affordance just stops inviting a refusal;
  - exits stay in `MIEJSCE` (D49) — no duplicated `MOVE_TO` line; the legend says `MOVE_TO` uses
    the listed exits. `IMPROVISE` is not a per-slice affordance; the D51 hint stays its door.
- **A2 — `INTENT` action (structured, not free text).** New member of the S1 action union:
  `{"type": "INTENT", "intent": {"verb": <1..40 chars, non-blank>, "object": <optional ref>,
  "target": <optional ref>, "quantity": <optional int 1..1000>}, "rationale": <…>}`;
  `intent` model `extra="forbid"`; references must be keys visible in the actor's context (`i_*`,
  `a:*`, `l:*`, task keys) — unknown refs are never guessed.
- **A3 — deterministic per-world synonym table in the fixture.** `WorldFixture.intent_synonyms:
  list[IntentRule]` (`extra="forbid"`, validated at load: unique verb, known target action type,
  known parameter slots, no dangling refs); `world/demo_v1.json` gains a small table for the demo
  verbs (e.g. `zapłać`/`pay` → `PAY_GOLD` from `$target`/`$quantity`; `daj`/`give` →
  `INTERACT_WITH GIVE` from `$object`/`$target`; `weź`/`take`, `upuść`/`drop`, `użyj`/`use` →
  `INTERACT_WITH` with the matching verb; `idź`/`go` → `MOVE_TO`; `zakończ`/`complete` →
  `COMPLETE_TASK SUCCESS`; `zacznij`/`begin` → `BEGIN_TASK STARTED`). Matching is exact on the
  lowercased/trimmed `verb` (no stemming, no fuzzy match, no synonym search beyond the table);
  resolution picks the single matching rule deterministically.
- **A4 — resolution runs through the normal path.** A pure deterministic resolver in `domain/`
  maps `INTENT` onto the typed action; the resolved action then goes through the **existing**
  `SemanticValidator`/gatekeeper/writer path (so `E_NOT_CO_LOCATED`, `E_GOLD_INSUFFICIENT`,
  `E_TASK_REQUIREMENT_UNMET`, `E_LOCATION_UNREACHABLE`, `E_IN_TRANSIT` … apply unchanged and
  repairably). Unmapped verb, missing required slot, unknown reference, or a table action that
  cannot bind the provided fields → new repairable **`E_INTENT_UNSUPPORTED`** (pointer
  `/action/intent`, **no write**). One action per turn — the resolved action commits, no chaining.
- **A5 — replay records raw intent + resolved action, never re-infers.** The turn records the raw
  intent and the resolved action (type + rule id / bound params) as **digest-excluded** diagnostics
  (same class as `attempted_action_type`), and the committed write is the resolved typed action;
  replay of the tick commits the recorded decision without calling the resolver (unit-pinned by
  making the resolver raise on replay). No digest-contract change.
- **A6 — prompt/hint truthfulness.** The context legend and structured hint explain the
  `DOSTĘPNE` lines and `INTENT` (use `INTENT` when the table verb is natural; the typed actions
  stay primary; one action per turn). Prompt-affecting → the V1 manifest moves.
- **A7 — metrics.** `intent_commits`, `intent_unsupported` split repairable vs degraded,
  `intent_resolved_by_action` histogram, `intent_resolved_by_rule` histogram; D50 evaluation block
  and D51 improv/condition counters stay unchanged in meaning.
- **A8 — evidence (prompt-affecting + behaviour → pair mandatory).** V1 manifest pair, **V3 base
  pre-run** by the architect from `08ad95a` (seed 42, `--s2`), recorded pair base vs treatment
  (80 ticks, seed 42, `deepseek-flash`, `--s2 --capture-rejections`, `dirty=false`,
  `reset_verified=true`), mock re-stamp at the implementation commit, D50 evaluation + D51
  improv/condition + A7 intent metrics on the pair, single-seed caveat; mechanism proof is the
  deterministic unit/integration suite.

## Where this gate starts (read from the tree 2026-12-22, `main` @ `08ad95a`)

- `orchestrator/context_builder.py`: `SECTION_ORDER = ("AGENT", "RELACJE", "PRAWDA",
  "PRZEKONANIA", "ZADANIA", "ZDARZENIA")` (`:27`), `_task_lines` (`:502-548`) already renders
  `warunek: <cond> — SPEŁNIONY/NIESPEŁNIONY` (D51), `_location_line`/`wyjscia` (D49),
  `_admission_map`/`_authorised` (visibility); `_assemble` order (`:276-299`).
- `domain/actions.py` (`AgentAction` union, D51 `Improvise`), `domain/conditions.py` (closed
  `TaskCondition`, `evaluate_condition`, `format_condition`), `domain/ontology.py`
  (`WorldFixture`, `TaskSeed`), `domain/enums.py` (`EventKind`), `domain/errors.py` (`ErrorCode`).
- `orchestrator/turn.py` (`SYSTEM_PROMPT`, `_structured_hint`, normalisation), `validators.py`
  (`KNOWN_ACTION_TYPES`, `_cypher_leak_pointer`, `_cypher_leak` scan, D51 precheck),
  `gatekeeper.py` (`_base_actions`/`to_validated_actions`), `tick_engine.py`, `executor.py`.
- `world/demo_v1.json`: agents `kael`/`barris`/`marta`; locations `karczma`/`rynek`; items
  `i_noz` (weapon, barris), `i_list` (tool, marta), `i_mieszec` (treasure, barris), `i_ziola`
  (food, marta); tasks `t_seed_debt`/`t_seed_herbs` (`deliver_item: i_ziola`)/`t_seed_roof`.

## D52-T1. Affordance rendering (A1)

`context_builder` `DOSTĘPNE` section from the authorised snapshot (items/agents/tasks slices, rules
above), deterministic ordering, `COMPLETE_TASK` offered only when the condition is satisfied;
unit tests for each slice (present/absent cases, unmet condition hides the affordance, occupied
and co-location cases) + context snapshot test.

## D52-T2. `INTENT` action + synonym table + resolver (A2–A4)

Action model + known type + hint/normalisation; `IntentRule`/`WorldFixture.intent_synonyms` +
fixture validation + `world/demo_v1.json` table; pure resolver (exact verb match, slot binding,
`E_INTENT_UNSUPPORTED` on unmapped/missing/unknown) → resolved typed action goes through the
existing validator/gatekeeper; `E_IN_TRANSIT` and leak scan cover the new fields; unit tests
(valid resolves per rule, unmapped → `E_INTENT_UNSUPPORTED` no write, unknown ref, missing slot,
resolved action still validated) + integration test (intent commits the typed effect, witness
Event, replay).

## D52-T3. Replay + digest + metrics (A5, A7)

Raw intent + resolved action recorded digest-excluded; replay never re-calls the resolver;
`intent_*` counters in `benchmarks/harness/metrics.py`; unit tests (resolver not called on replay,
digest neutrality, metric counting).

## D52-T4. Evidence and regression (A6, A8)

Manifest pair + eligibility; V3 base pre-run; recorded pair; D50/D51 metrics + intent metrics;
mock re-stamp at the implementation commit; lint/format/mypy; unit/contract/e2e;
integration/concurrency; `make audit` 0 fail.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` answers **A1–A10**: **A1** affordance block (slices, rules,
deterministic order, `COMPLETE_TASK` only when satisfied — unit + snapshot evidence); **A2**
`INTENT` schema + hint; **A3** fixture synonym table + validation + `world/demo_v1.json` delta;
**A4** resolver + `E_INTENT_UNSUPPORTED` + resolved action through the normal path (unit +
integration); **A5** replay records raw intent + resolved action, resolver not re-run, digest
neutral; **A6** prompt/hint truthfulness + manifest moved; **A7** `intent_*` metrics;
**A8** manifest pair + eligibility + V3 base pre-run + recorded pair with D50/D51/A7 numbers and
single-seed caveat; **A9** no regression (lint/format/mypy, unit/contract/e2e,
integration/concurrency, `make audit` 0 fail, mock re-stamp at the implementation commit);
**A10** scope boundary (only the `ImplementerWrite` areas + necessary companion edits disclosed;
no `TASKS.md`, `BACKLOG.md`, `README.md`, `docs/thesis/**`, DOCX edit; no digest-contract change;
no D53+ work; no new typed effect).

**BLOCKED clause.** `BLOCKED` only for external causes: the provider unreachable after the harness
retries, or a policy block (a file outside `ImplementerWrite`). Record the exact command, trace
excerpt and commit; do not edit generated artefacts or weaken a check.

## Out of scope

New typed effects or changed D48/D49/D51 semantics; LLM-based natural-language parsing; fuzzy or
stemmed verb matching beyond the table; multi-step intents / action chaining; new `EventKind`s;
D53+ (integration roadmap); D62 conflict diagnostics; a general NLU.

## Definition of done

A1–A10 hold; the `DOSTĘPNE` affordance block renders from world data with `COMPLETE_TASK` gated by
the condition; `INTENT` resolves deterministically through the per-world table onto the existing
typed actions, unmapped/unavailable → `E_INTENT_UNSUPPORTED` with no write, replay records raw
intent + resolved action without re-inference; manifest pair + V3 base pre-run + recorded pair +
mock re-stamp committed; `make audit` 0 fail; the auditor's PASS is the only thing that closes D52
(and with it the autonomy roadmap).

---

## D52 acceptance and merge record (architect, Round 106)

**Auditor verdict.** `AUDIT_REPORT.md` Round 106 (`Gate: D52`), audited commit
`3b350e9b98de6f18922c4b6dc7de85947d7f0812`, branch tip
`5891b8048b0d34ccb1166e1bf6f73c3ae9c982b1` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`, `Required remediation: none`. First-pass
PASS.

**What shipped.** Affordances + intent resolution (autonomy roadmap #9 — last autonomy gate):
- **A1 `DOSTĘPNE` affordance block** (`context_builder.py:34-46,191-195,530-615`): built from the
  authorised snapshot, deterministic order — items (`TAKE` only unowned at actor location;
  `DROP,USE` and `GIVE` when owned, `GIVE` only with a co-located agent), agents (co-located,
  excluding self; `PAY_GOLD` only when `gold >= 1`), assigned tasks (`BEGIN_TASK` for open;
  **`COMPLETE_TASK` only when the condition evaluates true** or no condition — the owner's
  affordances-gate-closure rider; enforcement stays D51's precheck + backstop); empty block renders
  nothing; exits stay in `MIEJSCE`; legend names `MOVE_TO`, exits, `INTENT`.
- **A2/A3 `INTENT` + per-world table**: `Intent` frozen model `extra="forbid"` (`verb` 1..40
  non-blank, optional refs, `quantity` 1..1000 int); `IntentAction` in the union; fixture
  `intent_synonyms` (16 demo Polish/English verbs in `world/demo_v1.json:54-71`, validated at load:
  duplicate normalized verb, unknown target action, slot/bind checks); `IntentRule` rejects
  malformed rules (8 mutations).
- **A4 resolver + `E_INTENT_UNSUPPORTED`** (`domain/intent.py:184-257`): pure exact lower/trimmed
  verb match, no fuzzy/stemming, visible-key reference resolution; unmapped/missing/unknown/extra
  slot → repairable `E_INTENT_UNSUPPORTED` (pointer `/action/intent`, no write); the resolved typed
  action passes the **existing** validator/gatekeeper path; gatekeeper refuses any unresolved
  `IntentAction` as defence in depth.
- **A5 replay**: `raw_intent`/`resolved_action` diagnostics on the report, **digest-excluded**
  (`decision.py:143-146,383-384`); recorded-decision replay commits the resolved typed action
  without calling the resolver (unit-pinned with the resolver monkeypatched to raise); tick-engine
  `recorded_decisions` replay no inference/resolver.
- **A6/A7**: legend/prompt/hint updated (manifest moves: `pair_required: true`, reasons
  `manifest_hash_changed` + `measurement_gate` + `no_prior_activation`; committed `new.json` sha
  `4cac7b21…` replayed identical; base manifest = D51's recorded new manifest `2b9aa8aa…`);
  `intent_commits`, `intent_unsupported` split, `intent_resolved_by_action`/`_by_rule`
  histograms emitted.
- **A8 evidence**: **V3 base pre-run** `08ad95a` (architect, seed 42, `--s2`, `dirty=false`,
  `reset_verified=true`, 80/80): 113 turns, **30 degraded (0.2655)**, `conflict_retry` 1
  (reasons: schema 29, repeated dialogue 1); treatment `67175fa`: 105 turns, **32 degraded
  (0.3048)**, closures 1 both arms; mock re-stamp at `67175fa` (all 30 + 40 rows, degraded totals
  unchanged 0 / 10, only `commit`/`wall_s`/`context_tokens*` CSV columns moved). **Honest negative
  activation stated**: the treatment sample emitted **zero `INTENT`** (`intent_commits=0`,
  `intent_unsupported` all zeros) and D51 `improv=0`, `condition_refusal` zeros — mechanism proven
  by the deterministic suite, not by the single-seed pair.

**Checks (auditor round, clean tree).** `make audit` 0 fail / 1 documented DOCX-mtime WARN; ruff
check/format clean (230 files); `mypy --strict` clean (53 files); unit/contract/e2e **1157 passed**
(43 D52); real-Neo4j integration **164 passed**, concurrency **6 passed**; manifest + eligibility
replayed identical; `check-role-scope.sh implementer main` OK.

**Non-blocking notes (disclosed).** Demo `daj`/`give` rule resolves onto `INTERACT_WITH GIVE`, which
retains D23's deterministic recipient resolution (no action shape changed); `run_recorded` reports
leave the diagnostics empty while the original turn records them (replay still commits the recorded
typed decision without the resolver); zero `INTENT` activation in the single-seed sample (use the
new keys in a future measurement gate).

**Human approval.** `approvals.mjs merge-approve` record `M-mxydrvrt-b44b`, `--by human`, note:
standing owner delegation 2026-12-21 (all three roadmaps + each cleanup); D52 Round 106 PASS.
`merge-gate.sh --require-human-approval feature/d52-affordances-intent` → `OK`.

**Merge record (no post-merge audit).** Merge commit `735e0f0764601445a0e61dbe4dc36441139b5066`
(`--no-ff` of `feature/d52-affordances-intent` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d52-affordances-intent^{tree}
6f4878a70dde171506087b95795418c2e83fade6  (merge tree == branch tree)
6f4878a70dde171506087b95795418c2e83fade6
$ git diff --name-only 3b350e9..735e0f0
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `1d01373..735e0f0`.

**Post-merge.** `.worktrees/d52-affordances-intent` removed; branch
`feature/d52-affordances-intent` deleted; `.worktrees/chore-d52` (branch `chore/d52`) created;
**cleanup-D52 opened** — the last cleanup of the autonomy roadmap.

---


## cleanup-D52 acceptance and merge record (architect, cleanup Round 107)

**Auditor verdict.** `AUDIT_REPORT.md` Round 107 (`Gate: cleanup-D52`), audited commit
`dd62983a94c2cb3c465c069b6747d28416faefc6`, branch tip
`415bab3dd24f3625ccd37cefd2d6e7942ada7765` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Benchmark: neutral — cleanup-D52 (no re-stamp)`,
`Blockers: none`, `Required remediation: none`.

**Cleanup scope.** Docs-only, benchmark-neutral (`1001ef0` + `dd62983`): `TECH_DEBT.md`
(+**TD-076** unread `IntentDecisionResolution.decision`/`.raw_intent`; +**TD-077** defensive
`IntentAction` branches after pre-resolution; +**TD-078** unreachable defensive guards in
`domain/intent.py`; +**TD-079** `_commit_recorded` duplicates the commit path and drops replay
diagnostics; D52 line-ref refreshes) and `CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark:
neutral`, `Waiver: none`), plus `AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`,
`world/**`, `automation/**`, `tools/**`, `Makefile`, thesis/DOCX, `README.md`, `TASKS.md` or
`BACKLOG.md` change; no cleanup deletion or refactor.

**Human approval.** `approvals.mjs merge-approve` record `M-mxye2kb9-3b50` (`--gate cleanup-D52`),
approved by **human** under the **standing owner delegation of 2026-12-21 (all three roadmaps +
each cleanup)**, bound to `chore/d52@415bab3dd24f3625ccd37cefd2d6e7942ada7765`;
`merge-gate.sh --require-human-approval chore/d52` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `38a89300bb8dc66da510c441bc473fe6aae6d556`
(`--no-ff` of `chore/d52` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d52^{tree}
065fbd2351c8ed48099ca50316af60b4e17068c1  (merge tree == branch tree)
065fbd2351c8ed48099ca50316af60b4e17068c1
$ git diff --name-only dd62983..38a8930
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 8 info
```

**Push (VERIFIED).** `git push origin main`: `3037fa1..38a8930`.

**Post-merge.** `.worktrees/chore-d52` removed; branch `chore/d52` deleted; D52 and cleanup-D52
archived (housekeeping, this commit); **the autonomy roadmap is complete** (D44–D52 plus D70, each
feature gate + cleanup merged); **D53 opened** — the first gate of the integration roadmap.

---

---

# D53 (active) — Embedding API and adapter loading (integration roadmap #1)

**Owner direction (2026-12-21):** the engine is a world kernel with vectors — a host must be able to
attach without editing `src/`. **Owner decision (recommended default, answered here):** API shape —
**both** Python library entry points and `--adapter module:Class`. **Named riders (before the gate
opens):** **P1-expanded packaging + wheel data-path fix**, **P4-trimmed worker-only compose
profile**, **P6a `socius_ro`/`socius_rw` DB user split**.

**Decisions (architect):**

- **D1 — public embedding API in `socius_engine/api/`** (no longer an empty package): documented,
  pin-able entry points (`__all__`): construct the engine from settings / fixture / an adapter
  instance, drive the loop tick by tick (`run_tick`), read `TickReport`s and dispatched
  `WorldCommand`s, and register/inspect an adapter. Existing CLI/digest behaviour stays identical —
  the API is a facade over the existing `TickEngine`/`GraphRepository`/`Writer`/adapter seam, not a
  second engine.
- **D2 — adapter loading + protocol handshake.** Adapter resolution order: explicit
  `--adapter module:Class` (and the API equivalent) → entry-point group
  `socius_engine.adapters` → built-in `scripted`/`null`. A **protocol version constant**
  (`ADAPTER_PROTOCOL_VERSION` in `simulation/adapter.py`) + the existing `AdapterCapabilities`
  handshake; an adapter declaring a different protocol version is refused with a clear typed error
  (CLI non-zero exit naming expected vs actual); an unknown/import-failing/incorrect class path is
  a clear error, never a silent fallback. `--adapter` accepts `module:Class` without editing `src/`.
- **D3 — reference host loop + parity.** A documented reference host loop (in `api/` + a docstring
  example) drives N ticks through the API with the scripted adapter; a test proves the mock trace
  digest for the same seed/ticks equals the `socius run` result (and existing CLI tests stay
  green). This is the acceptance for "a host can embed the kernel without editing `src/`".
- **R1 — P1-expanded packaging.** `py.typed`, `LICENSE` (MIT, matching `pyproject.toml:7`), project
  URLs, a documented extras set (core stays thin — no new runtime dependency), and a wheel + sdist
  build; **wheel data-path fix**: `migrations/` and `world/demo_v1.json` must resolve from an
  installed wheel (`importlib.resources` and/or hatch include) — the repo-relative sites are
  `graph/migrations.py:21`, `cli/commands/common.py:25-26`, `orchestrator/tick_engine.py:81`; keep
  existing classifiers and the dev group; `py.typed` means **`mypy --strict` is widened to the
  whole `socius_engine` package** (currently four packages, `pyproject.toml:67`) — fix rather than
  hide; a clean-venv smoke test installs the wheel and runs a mock quickstart to a committed tick.
- **R2 — P4-trimmed worker-only compose.** `docker compose --profile app` brings up the worker
  path only (no server, no built-in UI), with healthchecks and graceful shutdown; fix
  `Makefile:55` (`ui/` target); `.env.example` completeness is a regression guard, not a fix.
- **R3 — P6a DB user split.** Provision `socius_ro` (read) and `socius_rw` (write) users
  (compose init / documented provisioning); `GraphRepository` runs as `socius_ro`, the writer as
  `socius_rw`; fix the four docstrings that already claim the split (`graph/__init__.py:3`,
  `graph/connection.py:3-5`, `graph/repository.py:1`, `domain/invariants.py:64`); decide the fate
  of `run_admin_query`: **keep it as the one documented admin (rw) path** used by
  migrations/maintenance; a test proves the ro user cannot write (and rw can).
- **Eligibility (V6) — no provider pair.** No prompt/schema change: the V1 manifest pair must be
  **identical** (`hashes_equal: true` → `mock_restamp`); no digest/dispatch change. Mock summaries
  re-stamped at the implementation commit (src changed), manifest pair recorded as the reason no
  provider pair was run.

## Where this gate starts (read from the tree 2026-12-22, `main` @ `38a8930`)

- `simulation/adapter.py:1-6,196-233` — the environment adapter protocol (`drain_external_events`,
  `get_observations`, `apply_actions`, `on_tick_end`, `get_world_snapshot`, `AdapterCapabilities`);
  `tick_engine.py:220-221` — `run()` is a for-loop over public `run_tick()`.
- `run.py:145-148` hardcodes `adapter in {"scripted", "null"}`; `pyproject.toml` has no entry
  points, no `py.typed`, no `LICENSE`, no URLs (`pyproject.toml:7` MIT declared); `api/` is empty.
- Repo-relative data paths: `graph/migrations.py:21`, `cli/commands/common.py:25-26`,
  `orchestrator/tick_engine.py:81`; packaging ships only `src/socius_engine` (`pyproject.toml:50`).
- DB session code: `graph/connection.py`, `graph/repository.py`, `graph/writer.py`; the four
  docstrings claiming `socius_ro`/`socius_rw`; `run_admin_query` in `graph/connection.py`.
- `docker-compose.yml`, `Makefile:55` (`ui/` target), `.env.example`; `tests/contract/
  test_adapter_contract.py` is the adapter seed (P3 stays parked for after D54).

## D53-T1. Public `api/` package + reference host loop (D1, D3)

`api` exports (construct engine, drive `run_tick`, read reports/commands, adapter registration),
documented; reference loop + parity test (mock digest equals `socius run`); existing CLI unchanged.

## D53-T2. Adapter loading + protocol handshake (D2)

`--adapter module:Class` + API equivalent; entry-point group `socius_engine.adapters`; resolution
order; `ADAPTER_PROTOCOL_VERSION` + capabilities handshake with a typed refusal on mismatch;
unknown/broken adapter path → clear error; unit + integration tests (a test-defined adapter class
loads by path and runs a tick; mismatched version refused).

## D53-T3. Packaging rider P1 (R1)

`py.typed`, `LICENSE`, URLs, extras, wheel + sdist build; wheel data-path fix (`importlib.resources`
/ include) for migrations + fixture; mypy strict widened to the whole package; clean-venv wheel
quickstart test (mock).

## D53-T4. Compose rider P4 (R2) + DB user split rider P6a (R3)

Worker-only `--profile app` with healthchecks + graceful shutdown; `Makefile:55` fix; `.env.example`
completeness guard; `socius_ro`/`socius_rw` provisioning + wiring + the four docstrings +
`run_admin_query` decision; ro-cannot-write / rw-can test.

## D53-T5. Evidence and regression

V1 manifest pair (`hashes_equal: true` → `mock_restamp`); mock re-stamp at the implementation
commit; lint/format/`mypy --strict`; unit/contract/e2e; integration/concurrency; `make audit` 0 fail.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` answers **A1–A10**: **A1** `api/` exports + reference host loop +
mock-digest parity with `socius run`; **A2** adapter loading (`--adapter module:Class`, entry-point
group, resolution order) + protocol version handshake + typed refusal tests; **A3** existing
CLI/digest behaviour unchanged; **A4** R1 packaging (files, extras, wheel+sdist built, wheel data
paths resolved via importlib/resources, clean-venv quickstart, mypy strict widest scope result);
**A5** R2 compose profile (worker-only, healthchecks, shutdown, `Makefile:55`, `.env.example`);
**A6** R3 DB split (`socius_ro`/`socius_rw` provisioning + wiring, four docstrings, `run_admin_query`
decision, ro-cannot-write test); **A7** manifest pair + eligibility (`mock_restamp`) + mock re-stamp
at the implementation commit; **A8** honest reading (what this gate does and does not prove; any
negative result); **A9** no regression (lint/format/mypy, unit/contract/e2e, integration/concurrency,
`make audit` 0 fail); **A10** scope boundary (only `ImplementerWrite` areas + necessary companion
edits disclosed; no `TASKS.md`, `BACKLOG.md`, `README.md`, `docs/thesis/**`, DOCX edit; no
prompt/schema/world-behaviour change; no D54+ feature — no ingress record, no failure semantics,
no tick budget).

**BLOCKED clause.** `BLOCKED` only for external causes: the provider unreachable after the harness
retries, or a policy block (a file outside `ImplementerWrite`). Record the exact command, trace
excerpt and commit; do not edit generated artefacts or weaken a check.

## Out of scope

D54 (recorded ingress, adapter failures, tick budget); D55 (interactive profile, latency probe);
D56 (scale mode, society metrics, provider scale probe); D57 (clock granularity); D58/D59
(multi-client, participant); D60 (geometry); a built-in UI or server; P3 conformance kit (after
D54); P5/P8 (D56); SemVer freeze; new prompt/schema/world behaviour; a second engine.

## Definition of done

A1–A10 hold; an external host constructs the engine, drives ticks, reads reports/commands and loads
its own adapter by `module:Class` or entry point without editing `src/`; protocol version mismatch
is refused clearly; the reference loop reproduces the `socius run` mock digest; `py.typed` +
`LICENSE` + wheel/sdist + wheel data paths + widened mypy strict; worker-only compose profile with
healthchecks; `socius_ro`/`socius_rw` split wired and test-pinned with the four docstrings truthful;
manifest pair shows no prompt change and the mock summaries are re-stamped; `make audit` 0 fail; the
auditor's PASS is the only thing that closes D53.

---

## D53 acceptance and merge record (architect, Round 108)

**Auditor verdict.** `AUDIT_REPORT.md` Round 108 (`Gate: D53`), audited commit
`b103bf317b16e0e10b5a4125a379dd3a1a34d486`, branch tip
`ca6ba66902b9af82c1bc0d79e482e3f7bd7fc318` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`, `Required remediation: none`. First-pass
PASS.

**What shipped.** Embedding API + adapter loading (integration roadmap #1) and its three named
riders:
- **D1 `api/`** — documented `__all__` surface (engine construction, `run_tick`, reports/commands/
  world commands, adapter registration/inspection, protocol types); `api/engine.py` wires the same
  `TickEngine`/`GraphRepository`/`Writer`/gatekeeper/turn pipeline/adapter seam as `socius run`;
  `run_reference_host_loop`; integration parity test: 11-tick API trace `recorded_digest` == CLI.
- **D2 adapter loading** — `--adapter module:Class` + `socius_engine.adapters` entry-point group +
  built-ins; resolution order explicit → registered → entry point → built-ins (no silent
  fallback); `ADAPTER_PROTOCOL_VERSION = "1.0"`, `AdapterCapabilities.protocol_version`, typed
  `AdapterProtocolVersionMismatch(expected, actual)`; CLI exits non-zero on unknown/mismatched.
- **D3 parity** — plugin adapter class defined outside `src/` loads by path and runs through both
  API and CLI; existing CLI/digest behaviour unchanged.
- **R1 (P1-expanded)** — `LICENSE` (MIT), `src/socius_engine/py.typed`, project URLs, `dev` extra
  (core deps unchanged), wheel force-includes `migrations/` + `world/demo_v1.json`, sdist source/
  data only, `graph/resources.py` (`importlib.resources` + checkout fallback) used at the four
  repo-relative sites, `mypy --strict` widened to the whole package (87 files clean); integration
  test builds wheel+sdist offline, installs the wheel into a clean venv and runs a mock quickstart
  to committed ticks.
- **R2 (P4-trimmed)** — `docker-compose.yml` `worker` service under `profiles: ["app"]` (depends on
  healthy neo4j, role credentials, isolated venv, atomic ready-file healthcheck,
  `stop_grace_period: 15s`, no server/UI); `api/worker.py` ready-file + SIGTERM/SIGINT; `Makefile:55`
  `viewer` → `tools/watch_trace.py`; `.env.example` complete (regression test).
- **R3 (P6a)** — `graph/provisioning.py` idempotently provisions `socius_ro`/`socius_rw` (role grants
  attempted, gracefully skipped on Community), `open_role_connections` wires repository→ro
  (`READ_ACCESS`) and writer→rw; four docstrings truthful; `run_admin_query` kept as the one
  documented admin path; integration test proves ro cannot write / rw can, and `GraphRepository`
  refuses writes even on a write driver.
- **V6 evidence** — manifest pair byte-identical (`4cac7b21…`, `hashes_equal: true`, `pair_required:
  false` → `mock_restamp`, no provider pair); mock summaries re-stamped at `0b1a2f6` (only
  `commit`/`wall_s` changed vs `main`). **Disclosed limitation:** Neo4j 5.26 Community does not
  support `GRANT ROLE`; there the ro guarantee is distinct credentials + `READ_ACCESS` session mode
  (test-pinned), with role grants on Enterprise only.

**Checks (auditor round, clean tree).** ruff/format clean (241 files); `mypy --strict` clean (87
files); unit/contract/e2e **1172 passed**; real-Neo4j integration **169 passed**, concurrency **6
passed**; manifest + eligibility replayed identical; `docker compose --profile app config` rc=0
(only `neo4j` + `worker`); worker SIGTERM smoke → clean exit, ready-file removed; `make audit` 0
fail / 1 documented DOCX-mtime WARN / 9 info; scope OK.

**Merge environment note.** D53 changes `pyproject.toml`/`uv.lock`; `main`'s pre-existing `.venv`
needed a one-time re-sync that resolves the build backend (`hatchling`) — in the sandbox the
bundled `.runtime/cache` satisfies it with `UV_OFFLINE=1 make audit` (`0 fail, 0 warn, 9 info`);
after that sync bare `make audit` → `0 fail, 0 warn, 9 info`. No source change involved.

**Human approval.** `approvals.mjs merge-approve` record `M-mxyfn49q-fe74`, `--by human`, note:
standing owner delegation 2026-12-21 (all three roadmaps + each cleanup); D53 Round 108 PASS.
`merge-gate.sh --require-human-approval feature/d53-embedding-api` → `OK`.

**Merge record (no post-merge audit).** Merge commit `0869471fcc82a43059fe331b06fa3419305e05da`
(`--no-ff` of `feature/d53-embedding-api` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d53-embedding-api^{tree}
2252334c8f48f205a34e124d526af037716f144e  (merge tree == branch tree)
2252334c8f48f205a34e124d526af037716f144e
$ git diff --name-only b103bf3..0869471
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `db9a756..0869471`.

**Post-merge.** `.worktrees/d53-embedding-api` removed; branch
`feature/d53-embedding-api` deleted; `.worktrees/chore-d53` (branch `chore/d53`) created;
**cleanup-D53 opened**.

---


## cleanup-D53 acceptance and merge record (architect, cleanup Round 109)

**Auditor verdict.** `AUDIT_REPORT.md` Round 109 (`Gate: cleanup-D53`), audited commit
`09311579361283842e9c16c5793e467558fe85d9`, branch tip
`8c7cf81e7dcbed0bcb2e36be81261366c7ab37ef` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Benchmark: neutral — no re-stamp`,
`Blockers: none`, `Required remediation: none`.

**Cleanup scope.** Docs-only, benchmark-neutral (`172cca7` + `0931157`): `TECH_DEBT.md`
(+**TD-080** dead private `_registered_adapter_names()`; +**TD-081** dead private `_close_all()`;
+**TD-082** `WORLD_DIR` now unused public `__all__` export; +**TD-083** duplicated
`_read_capabilities`/resolution branches; +**TD-084** duplicated Community-RBAC docstring;
+**TD-085** single-iteration test loop; +**TD-086** `AgentMockInference._agents` retained
attribute; D53 line-ref refreshes) and `CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark:
neutral`, `Waiver: none`), plus `AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`,
`world/**`, `automation/**`, `tools/**`, `Makefile`, thesis/DOCX, `README.md`, `TASKS.md` or
`BACKLOG.md` change; no cleanup deletion or refactor.

**Human approval.** `approvals.mjs merge-approve` record `M-mxyfxgp8-7ea2` (`--gate cleanup-D53`),
approved by **human** under the **standing owner delegation of 2026-12-21 (all three roadmaps +
each cleanup)**, bound to `chore/d53@8c7cf81e7dcbed0bcb2e36be81261366c7ab37ef`;
`merge-gate.sh --require-human-approval chore/d53` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `f913a080a797ab6c44e7890336152c0b4afd068d`
(`--no-ff` of `chore/d53` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d53^{tree}
c6f91878f706dcefb9deb9998d535e597b8b79e9  (merge tree == branch tree)
c6f91878f706dcefb9deb9998d535e597b8b79e9
$ git diff --name-only 0931157..f913a08
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `2a0034f..f913a08`.

**Post-merge.** `.worktrees/chore-d53` removed; branch `chore/d53` deleted; D53 and cleanup-D53
archived (housekeeping, this commit); **D54 opened**.

---

---

# D54 (active) — Recorded ingress, adapter failures, tick budget (integration roadmap #2)

**Owner direction (2026-12-21):** *external input is recorded before it is obeyed* — a vector that
leaves no evidence is not shippable; an external engine cannot corrupt the evidence or hang a tick.
**Open owner decision, answered here (recommended default):** the digest rule — **external ingress
is recorded on the report and excluded from `deterministic_digest()`, like diagnostics**.
**Named rider (from the product-readiness triage folded into D53 + D54 + D64):** **P3-slice** —
export the adapter conformance runner as `socius_engine.testing` + one minimal adapter skeleton +
a quickstart snippet using D54's failure semantics (the round-trip schema test stays D64).

**Decisions (architect):**

- **R1 — recorded external ingress.** Every adapter-emitted external event accepted at OBSERVE is
  recorded on `TickReport` (new digest-excluded field, e.g. `external_events`): deterministic
  `event_id` = hash of `(session_id, tick_id, ordinal, canonical payload)` (replacing the current
  `uuid4()`), a deterministic `occurred_at` derived from the tick (no wall clock), the ordinal,
  and the ingested payload summary (existing excerpt limits). The queue ingests those deterministic
  ids; the same adapter output produces the same ids/timestamps across runs; a different payload
  produces a different id. Malformed rows still skip individually, but a skipped row is counted
  (see R3).
- **R2 — digest rule (decision recorded above).** `external_events` and `adapter_failures` are
  **excluded from `TickReport.deterministic_digest()`** (same class as `system2_*`/`arrival_errors`/
  diagnostics); a unit test pins digest neutrality (altering only the recorded lists does not move
  the digest) and that existing runs' digests are unchanged. No other digest-contract change.
- **R3 — adapter failures are typed, never swallowed.** The current silent
  `except Exception: external = ()` at the OBSERVE drain and any other adapter-call failure
  (`get_observations`, `apply_actions`, `get_world_snapshot`, `on_tick_end`) become recorded
  entries in a new `TickReport.adapter_failures` (phase, error class/type, bounded reason message,
  and a `timeout` reason where R4 applies); the tick still never aborts on an adapter failure
  (existing graceful fallbacks stay), `dispatch_failures` keeps its meaning, and failures are
  counted in the metrics block (`adapter_failures` by phase, `external_events` count). `degraded`
  semantics are unchanged.
- **R4 — `deadline_ms` enforced on adapter calls.** `run_tick(..., deadline_ms: int = 5000)` bounds
  the tick's adapter calls: `drain_external_events`, `get_observations`, `apply_actions`,
  `get_world_snapshot`, `on_tick_end` are awaited under the remaining tick budget
  (`asyncio.wait_for`); a timeout becomes a typed `adapter_failures` entry (phase, `timeout`) and
  the tick continues without that call's effect — it never hangs. The budget is wall-clock
  diagnostics: it is excluded from the digest, and the timeout is recorded so replay sees the
  same evidence. `deadline_ms` must be rejected/validated for non-positive values. Tests: a hanging
  adapter returns within the bound with a typed timeout recorded and the tick completing; a
  non-hanging adapter is unaffected.
- **R5 — replay with recorded ingress.** `run_tick(..., recorded_external=…)` (and the tick-engine
  replay path) re-ingests the recorded ingress **without calling the adapter** (proved by a
  drain that raises on replay); replay of a tick with recorded ingress + recorded decisions
  reproduces the same digest as the live tick; external events remain part of the evidence in the
  trace.
- **R6 — P3-slice (rider).** Export `socius_engine.testing` with an adapter conformance runner
  (wrapping the existing contract-suite checks), one minimal adapter skeleton, and a quickstart
  snippet using D54 failure semantics; tests pin that a conforming adapter passes and a broken one
  fails.
- **Eligibility (V6) — no provider pair expected.** No prompt/schema change: V1 manifest pair
  identical (`hashes_equal: true` → `mock_restamp`); if the manifest somehow moves, a pair becomes
  mandatory and that is a contract change to flag. Mock summaries re-stamped at the
  implementation commit (src changed).

## Where this gate starts (read from the tree 2026-12-22, `main` @ `f913a08`)

- `orchestrator/tick_engine.py:235` `run_tick(tick_id, *, deadline_ms: int = 5000,
  recorded_decisions=None)` — `deadline_ms` is declared and never used; OBSERVE drain at
  `:253-257` wraps `drain_external_events` in `except Exception: external = ()` and ingests with
  `event_id=uuid4()`, `occurred_at=datetime.now(UTC)`; `dispatch_failures` at `:393-403`;
  `get_world_snapshot` at `:1110`.
- `domain/decision.py` `TickReport` fields (`:290-330+`) and `deterministic_digest()` exclusion
  block (`:339-395+`); `adapter_failures`/`external_events` belong beside `arrival_errors`/
  `system2_*`.
- `simulation/adapter.py`: `BaseEnvironmentAdapter` protocol, `AdapterCapabilities`,
  `ADAPTER_PROTOCOL_VERSION`, typed `AdapterError` hierarchy; `api/engine.py` (D53) ticks/reports/
  `recorded_decisions` replay; `tests/contract/test_adapter_contract.py` is the P3 seed;
  `benchmarks/harness/metrics.py` aggregates reports into the summary.

## D54-T1. Recorded ingress + digest rule (R1, R2)

Deterministic id/occurred_at + report field; queue ingestion; replay with recorded ingress (R5);
digest-exclusion test + existing-digest pin.

## D54-T2. Typed adapter failures + metrics (R3)

`TickReport.adapter_failures`; every adapter call wrapped with typed failure records; drain
skip-row accounting; metrics `adapter_failures`/`external_events`; tests (drain exception recorded
not swallowed; dispatch failure typed; skipped row counted; tick continues; metrics counts).

## D54-T3. Tick budget (R4)

`deadline_ms` enforced on the adapter awaits with typed `timeout` failures; hanging-adapter test;
no-hang guarantee; validation of `deadline_ms`.

## D54-T4. P3-slice conformance kit (R6)

`socius_engine.testing` conformance runner + adapter skeleton + quickstart snippet; tests
(conforming passes, broken fails).

## D54-T5. Evidence and regression

Manifest pair (`mock_restamp`) + mock re-stamp at the implementation commit; lint/format/
`mypy --strict`; unit/contract/e2e; integration/concurrency; `make audit` 0 fail.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` answers **A1–A10**: **A1** recorded ingress fields +
deterministic id/occurred_at tests; **A2** digest rule (exclusions, digest-neutrality test, no
existing-digest change); **A3** typed `adapter_failures` per adapter call + drain skip accounting +
metrics; **A4** `deadline_ms` enforcement + hanging-adapter test + validation; **A5** replay with
recorded ingress (adapter not called; same digest); **A6** P3-slice conformance kit + skeleton +
quickstart test; **A7** manifest pair + eligibility (`mock_restamp`) + mock re-stamp; **A8** honest
reading (what this gate does/does not prove, any negative result); **A9** no regression
(lint/format/mypy, unit/contract/e2e, integration/concurrency, `make audit` 0 fail); **A10**
scope boundary (only `ImplementerWrite` areas + necessary companion edits disclosed; no
`TASKS.md`, `BACKLOG.md`, `README.md`, `docs/thesis/**`, DOCX edit; no prompt/schema change;
no D55+ feature).

**BLOCKED clause.** `BLOCKED` only for external causes: the provider unreachable after the harness
retries, or a policy block (a file outside `ImplementerWrite`). Record the exact command, trace
excerpt and commit; do not edit generated artefacts or weaken a check.

## Out of scope

D55 (interactive profile, latency probe, save/rewind); D56 (scale mode, society metrics, provider
scale probe); D57 (clock granularity); D58/D59 (multi-client, participant); D60 (geometry); a wire/
transport protocol (HTTP/WebSocket); D64's round-trip schema test; changing `degraded` semantics;
any provider pair (not expected); new prompt/schema/world behaviour.

## Definition of done

A1–A10 hold; external ingress is recorded with deterministic ids/occurred_at and replayed without
the adapter; the digest rule is pinned (excluded, existing digests unchanged); every adapter
failure is a typed recorded entry (never swallowed) and counted in metrics; `deadline_ms` is
enforced with a typed timeout that cannot hang a tick; the P3-slice conformance kit is exported
with a passing conforming and a failing broken adapter; manifest pair identical (mock re-stamped);
`make audit` 0 fail; the auditor's PASS is the only thing that closes D54.

---

## D54 acceptance and merge record (architect, Round 111 after Round 110 FAIL)

**Auditor verdict.** `AUDIT_REPORT.md` Round 111 (`Gate: D54`), audited commit
`fac50f66e336f44065f7e83e6b5ef9a0000dda2f`, branch tip
`0562ada4528b35b2770d4790dbcbdc9f472fe563` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.

**Round-110 FAIL and remediation.** One real blocker (B1): live ingestion queued the **raw**
external summary while `ExternalEventRecord.payload` stored the bounded/redacted excerpt, so
`recorded_external=` replay fed a different payload into the prompt → `deterministic_digest()`
diverged for long/redacted summaries (auditor reproduction: 8 228-char summary → live `b6611f54…`
vs replay `0edc4b80…`); the committed replay test only used short, non-secret text. Remediation
`8c4f407` makes live ingestion queue the same bounded/redacted summary stored on the record, plus
a long/redacted replay regression test; evidence `fac50f6`; Round 111 PASS.

**What shipped.** Integration roadmap #2 + rider P3-slice:
- **R1 recorded ingress** — `TickReport.external_events` (`ExternalEventRecord`): deterministic id
  from `(session_id, tick_id, ordinal, canonical payload)`, tick-derived `occurred_at` (no wall
  clock), bounded/redacted payload with sha/bytes/truncated; skipped malformed rows counted
  (`external_events_skipped`); trace JSONL carries the records.
- **R2 digest rule** — `external_events`, `external_events_skipped`, `adapter_failures` excluded
  from `deterministic_digest()`; digest-neutrality test + an unchanged existing-tick digest
  (pinned `503b6fdc…`).
- **R3 typed adapter failures** — `_adapter_call` wraps every adapter call (drain, dispatch,
  `on_tick_end`, `get_world_snapshot`), records bounded/redacted `adapter_failures` (phase, error
  class, reason, `timeout` flag), never raises, tick continues; `dispatch_failures` keeps meaning;
  metrics `adapter_failures` by phase + `external_events`. (`get_observations` has no `TickEngine`
  call site — disclosed, not invented.)
- **R4 tick budget** — `deadline_ms` validated (positive non-bool int) and enforced on every adapter
  await via `asyncio.wait_for` with the remaining tick budget; hanging-adapter tests return in
  <1.5 s under a 50 ms budget with a typed `timeout` failure and a `COMMIT` tick.
- **R5 replay** — `recorded_external=` re-ingests recorded payloads without calling the adapter;
  the same digest as the live tick (after `8c4f407`), adapter drain not called.
- **R6 P3-slice** — `socius_engine.testing`: `run_adapter_conformance`, `ConformanceReport`,
  `AdapterSkeleton`, `QUICKSTART_SNIPPET`; contract suite parametrised with the skeleton; passing
  conforming adapters and failing broken ones pinned; `docs/engineering/API.md` updated.
- **V6 evidence** — manifest pair identical (`4cac7b21…`, eligibility `mock_restamp`, no provider
  pair); mock summaries re-stamped at `10367e14` (Round 110 evidence) / `8c4f407` (remediation
  re-stamp; only `commit`/`wall_s` moved).

**Checks (auditor round, clean tree).** ruff check/format clean (247 files); `mypy --strict` clean
(91 files); unit/contract/e2e **1205 passed**; integration **169**, concurrency **6** (sequential on
the host loopback Neo4j); `make audit` 0 fail / 1 documented DOCX-mtime WARN / 9 info; manifest +
eligibility replayed identical; scope OK.

**Human approval.** `approvals.mjs merge-approve` record `M-mxyhpboq-76fb`, `--by human`, note:
standing owner delegation 2026-12-21 (all three roadmaps + each cleanup); D54 Round 111 PASS
(after Round 110 FAIL remediated). `merge-gate.sh --require-human-approval
feature/d54-recorded-ingress` → `OK`.

**Merge record (no post-merge audit).** Merge commit `042891a8e50667cad3149f5ef918bb7c2ac3d63a`
(`--no-ff` of `feature/d54-recorded-ingress` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d54-recorded-ingress^{tree}
79e1a67e137216bf22f978d6e925c6bf10258827  (merge tree == branch tree)
79e1a67e137216bf22f978d6e925c6bf10258827
$ git diff --name-only fac50f6..042891a
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `f1a0815..042891a`.

**Post-merge.** `.worktrees/d54-recorded-ingress` removed; branch
`feature/d54-recorded-ingress` deleted; `.worktrees/chore-d54` (branch `chore/d54`) created;
**cleanup-D54 opened**.

---


## cleanup-D54 acceptance and merge record (architect, cleanup Round 112)

**Auditor verdict.** `AUDIT_REPORT.md` Round 112 (`Gate: cleanup-D54`), audited commit
`602dd49c8de3f4105a21519524c15b0080259c20`, branch tip
`6262b31aa4606e88a371de7ad3ddcdfab22b24d5` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Benchmark: neutral — no re-stamp`,
`Blockers: none`, `Required remediation: none`.

**Cleanup scope.** Docs-only, benchmark-neutral (`5c560f0` + `602dd49`): `TECH_DEBT.md`
(+**TD-087** write-only `AdapterSkeleton._last_tick_end`; +**TD-088** repeated `ConformanceReport`
construction; +**TD-089** `_expected_id` test oracle duplication; TD-005/TD-035 resolved, D54
line-ref refreshes) and `CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`, `Waiver:
none`), plus `AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`,
`automation/**`, `tools/**`, `Makefile`, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md`
change; no cleanup deletion or refactor.

**Human approval.** `approvals.mjs merge-approve` record `M-mxyhxfo7-ebbc` (`--gate cleanup-D54`),
approved by **human** under the **standing owner delegation of 2026-12-21 (all three roadmaps +
each cleanup)**, bound to `chore/d54@6262b31aa4606e88a371de7ad3ddcdfab22b24d5`;
`merge-gate.sh --require-human-approval chore/d54` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `399b8ce2b3d560cffea6cf3231d4371684356c43`
(`--no-ff` of `chore/d54` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d54^{tree}
b75d7861c605b15a4290a81e1da60c4ce2db1a02  (merge tree == branch tree)
b75d7861c605b15a4290a81e1da60c4ce2db1a02
$ git diff --name-only 602dd49..399b8ce
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `ecbe091..399b8ce`.

**Post-merge.** `.worktrees/chore-d54` removed; branch `chore/d54` deleted; D54 and cleanup-D54
archived (housekeeping, this commit); **D55 opened**.

---

---

# D55 (active) — Interactive driver profile (host-paced ticks) (integration roadmap #3)

**Owner direction (2026-12-21):** a host-driven mode over the same kernel — the host chooses *when*
ticks run, never *what a tick is*. First acceptance evidence is a **measured single-actor tick
latency probe**, not a guess. **Open owner decision (recommended default, adopted here):**
interactive turn policy — **repair cap 1 and S2 off the interactive tick barrier**, *with the probe
as the evidence* (the probe measures S2 off and S2 on; if S2 on is within 15 % p95 of S2 off, the
default stays off for cost/simplicity and the number is recorded). **D17 rider:** the probe runs 2
seeds on one provider; the second provider stays parked in D17/D56.

**Decisions (architect):**

- **D1 — host-paced driver in `api/`.** Extend the D53 API surface with a host-driven session:
  `submit_external_event(...)` delivers host/player input **through the D54 recorded ingress**
  (deterministic id, tick-derived `occurred_at`, digest-excluded as in D54), `step()` runs exactly
  one tick, `run(n)` runs n — "pause" is simply not calling `step()`. The host reads `TickReport`
  and dispatched commands per tick; the kernel, digest contract and write surface do not fork.
- **D2 — interactive profile.** An explicit `interactive=True` mode (API + settings, default off):
  **repair cap 1** (at most one repair attempt — 2 attempts total, vs the default `MAX_ATTEMPTS = 3`,
  `turn.py:73`) and **S2 off the interactive tick barrier by default** (no S2 commit on an
  interactive tick; a documented throttle option every N ticks is allowed but off by default).
  Non-interactive paths stay byte-identical to today (defaults unchanged; digest unchanged).
- **D3 — single-actor latency probe (the gate's provider evidence).** A small harness probe
  (e.g. `benchmarks/harness/latency_probe.py`) measuring **1 actor** tick latency: 20 ticks per
  config, **seeds 42 and 43**, **S2 off and S2 on** = **80 one-actor ticks** on `deepseek-flash`
  (`--capture-rejections`), reporting `tick_duration_ms` p50/p95/p99 per config/seed plus
  calls/tokens via the V5 `usage` fields. **Declared budget: ≤ 0.6 M tokens**, one provider, no
  matrix, no retries beyond the harness default. The probe is the recorded provider evidence for
  D55 (not a base/treatment pair; the manifest does not move).
- **D4 — median/p95 tick metric.** Add `tick_duration_ms_p50` and `tick_duration_ms_p95` to the
  metrics/summary block (keep mean/max); unit test on synthetic reports; the probe and existing
  summaries report them.
- **D5 — session save/rewind contract (replay-based).** `save_session(dir)` writes a portable
  bundle: manifest (fixture hash, seed, settings/profile, prompt-manifest hash, last tick,
  per-tick recorded `deterministic_digest`), the trace JSONL to date, and the recorded decisions +
  external ingress; `rewind(tick ≤ saved)` resets the world, replays the recorded trace to that
  tick **without calling the adapter** (D52/D54 recorded replay), verifies the recorded digest
  chain, and hands the session back to the host for further `step()` calls. Deterministic round
  trip: `save → rewind(T) → replay == same digest`; no graph binary format invented; no
  retention/pruning (P7 refused in the triage).
- **Eligibility (V6).** No prompt/schema change expected: V1 manifest pair identical
  (`mock_restamp`) — mock summaries re-stamped at the implementation commit (src changed). The
  D3 probe is the recorded provider run, with its budget and the single-seed/single-provider
  caveat stated.

## Where this gate starts (read from the tree 2026-12-22, `main` @ `399b8ce`)

- `api/engine.py` (D53): `ApiEngine` construction, `run_tick`, `reports`/`commands`/
  `world_commands`, `recorded_decisions` replay; `api/__init__.py` pinned `__all__`;
  `orchestrator/tick_engine.py`: `run_tick(tick_id, *, deadline_ms, recorded_decisions)`,
  external ingress from D54, `_commit_system2_barrier`, `enable_planner`; `turn.py:73`
  `MAX_ATTEMPTS = 3`; `synthesizer` construction on the engine.
- `domain/decision.py`: `TickReport` fields + `deterministic_digest()` exclusions (D54
  `external_events`/`adapter_failures`); `benchmarks/harness/metrics.py:2130,2271-2272`
  (`tick_duration_ms` mean/max); `benchmarks/harness/ab_external.py` V5 `usage`/`degraded_rate`
  summary shaping; `docs/engineering/API.md` (D53/D54 docs).

## D55-T1. Host-paced driver + interactive profile (D1, D2)

API `submit_external_event` via the D54 ingress (recorded, deterministic); `step()`/`run(n)`;
`interactive=True` → repair cap 1 + S2 off the interactive barrier (defaults unchanged off);
unit + integration tests (host event recorded and obeyed next tick; repair cap 1 measured on a
synthetic failing-then-succeeding turn; S2 barrier skipped in interactive; non-interactive
digest unchanged).

## D55-T2. Median/p95 tick metric (D4)

`tick_duration_ms_p50`/`_p95` in metrics/summary; unit test.

## D55-T3. Session save/rewind (D5)

`save_session` bundle (manifest + trace + recorded inputs + digest chain) + `rewind(tick)` =
reset + recorded replay to tick (adapter not called, digest verified) + resume via `step()`;
unit + integration tests (round trip equals live digest; adapter not called on rewind; a tampered
digest is refused).

## D55-T4. Single-actor latency probe (D3)

Probe harness (1 actor, 20 ticks, seeds 42/43, S2 off/on, `deepseek-flash`, budget ≤ 0.6 M tokens);
run the probe; commit the probe summaries (V5 usage, p50/p95 tick latency); report numbers with
the caveat; record the S2-off-vs-on decision rule outcome.

## D55-T5. Evidence and regression

Manifest pair (`mock_restamp`) + mock re-stamp at the implementation commit; lint/format/
`mypy --strict`; unit/contract/e2e; integration/concurrency; `make audit` 0 fail.

## Evidence format for this gate

`docs/engineering/AUDIT_ANSWERS.md` answers **A1–A10**: **A1** host-paced driver
(`submit_external_event` via D54 ingress, `step`/`run`, per-tick reports/commands); **A2**
interactive profile (repair cap 1 + S2 off the barrier by default; non-interactive unchanged);
**A3** median/p95 tick metric; **A4** save/rewind contract (bundle contents, reset+recorded
replay, digest chain verified, adapter not called, round-trip equality); **A5** latency probe
(command, budget used, per-config p50/p95/p99, calls/tokens, S2-off-vs-on decision outcome,
caveat); **A6** manifest pair + eligibility (`mock_restamp`) + mock re-stamp; **A7** honest reading
(what the probe shows and does not show, any negative result); **A8** no regression
(lint/format/mypy, unit/contract/e2e, integration/concurrency, `make audit` 0 fail); **A9** scope
boundary; **A10** digest/back-compat (no existing digest change; interactive defaults only under
`interactive=True`).

**BLOCKED clause.** `BLOCKED` only for external causes: the provider unreachable after the harness
retries, or a policy block (a file outside `ImplementerWrite`). Record the exact command, trace
excerpt and commit; do not edit generated artefacts or weaken a check.

## Out of scope

D56 (scale mode, society metrics, provider scale probe); D57 (clock granularity); D58/D59
(multi-client, participant mode); D60 (geometry); a real-time/twitch UI or a built-in UI; a wire
protocol; a second provider (D17/D56); a binary graph-dump format; retention/pruning (P7);
changing the default (non-interactive) profile or prompt/schema.

## Definition of done

A1–A10 hold; a host drives ticks with `step()`, submits input through the D54 ingress, and the
interactive profile (repair cap 1, S2 off the barrier) is explicit and default-off; the summary
reports tick p50/p95; `save_session`/`rewind` round-trips deterministically with the adapter not
called; the latency probe ran within its declared ≤ 0.6 M-token budget and its numbers are
committed with the S2 decision outcome; manifest pair identical (mock re-stamped); `make audit`
0 fail; the auditor's PASS is the only thing that closes D55.

---

## D55 acceptance and merge record (architect, Round 113)

**Auditor verdict.** `AUDIT_REPORT.md` Round 113 (`Gate: D55`), audited commit
`a4158f4f9f0cf1ae1b9c72e8186e8cbd77ace293`, branch tip
`ce8b6255ea896ab13922c6fdfc46fabed85093d9` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.

**What shipped.** Integration roadmap #3 + the D17 rider (2 seeds, one provider):
- **T1 host-paced driver + D54 ingress** — `SociusEngine.step()` runs exactly one tick and returns
  that tick's `TickReport` + dispatched commands (pause = simply not calling `step()`);
  `submit_external_event(...)` normalises to the D54 adapter-row shape and goes through the same
  `_ingest_external_rows`/`_external_row` path (`deterministic_uuid(session_id, tick, ordinal,
  canonical_payload)`, tick-derived `occurred_at`, bounded/redacted, digest-excluded);
  `recorded_external` + pending host events and `replay=True` + `host_external` refused.
- **T1 interactive profile (D55-D2, adopted default)** — `Settings.interactive = False` /
  `interactive_system2_every = None` default-off; `TurnRunner.max_attempts =
  INTERACTIVE_MAX_ATTEMPTS = 2` (1 repair) vs unchanged `MAX_ATTEMPTS = 3`; S2 barrier commit and
  spawn skipped on interactive ticks unless throttled (`tick_id % N == 0`); non-interactive prompt,
  report fields and digests unchanged.
- **T2 median/p95 tick metric** — `tick_duration_ms_p50`/`_p95` added beside unchanged mean/max
  (same nearest-index `_percentile` as TTFT); probe per-run `metrics` and `tick_duration_ms`
  block carry p50/p95/p99; historical summaries not retro-edited.
- **T3 save/rewind** — `save_session(directory)` writes portable `manifest.json` (fixture/prompt
  fingerprints, profile snapshot, per-tick digests)/`trace.jsonl`/`decisions.jsonl`/
  `external_events.jsonl`; `rewind(tick)` validates fixture/seed/session/profile/prompt/tick
  bounds and `recorded_digest == deterministic_digest() == manifest` **before any reset**, then
  resets the world and replays adapter-free, verifying each digest; `SessionIntegrityError` on
  tamper.
- **T4 latency probe (recorded provider evidence)** — 80 ticks (20 × seeds 42,43 × `s2_off,s2_on`),
  actor `marta`, `deepseek-flash` → resolved `DeepSeek-V4.1-Flash`, `dirty=false`; **476,330 /
  600,000** tokens (`budget_ok=true`, `incomplete=false`), `wall_s=611.7`; p50 4,088–5,495 ms, p95
  8,932–10,918 ms, p99 14,057–27,749 ms; pooled p95 `s2_off` 10,697 vs `s2_on` 10,918 (+2.07%),
  per-seed +2.07% / +14.33% → both within the 15% band → **default stays S2-off** for
  cost/simplicity. Disclosed negatives: S2 activation negative (4 rejected proposals, 0 committed),
  seed-43 +14.33% near the band edge, 73/80 active turns, 4 degraded turns, single provider/two
  seeds, 2 earlier aborted invocations, save/rewind proven on mock not live provider.
- **T5 manifest pair + mock re-stamp** — `ab-d55-manifests/base.json` ≡ `new.json` (SHA-256
  `4cac7b21…`), eligibility `mock_restamp`, no provider pair; mock summaries re-stamped at `3902983`
  (30/30 main, 40/40 ablation rows; only `commit`/`wall_s` moved).

**Checks (auditor round, clean tree).** ruff check/format clean (252 files); `mypy --strict` clean
(92 files); unit/contract/e2e **1222 passed**; integration **172**, concurrency **6** (sequential on
host loopback Neo4j); `make audit` 0 fail / 1 documented DOCX-mtime WARN / 9 info; scope OK
(`check-role-scope.sh implementer main`).

**Human approval.** `approvals.mjs merge-approve` record `M-mxyp1yyn-4c72`, `--by human`, note:
standing owner delegation 2026-12-21 (all three roadmaps + each cleanup); D55 Round 113 PASS
(interactive driver profile). `merge-gate.sh --require-human-approval
feature/d55-interactive-profile` → `OK`.

**Merge record (no post-merge audit).** Merge commit `aa9a80566068a6222460438a1d1d80b03ab16ed8`
(`--no-ff` of `feature/d55-interactive-profile` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d55-interactive-profile^{tree}
68d9e6398add74cd04d9048a1ded5ceb08a2d6ae  (merge tree == branch tree)
68d9e6398add74cd04d9048a1ded5ceb08a2d6ae
$ git diff --name-only a4158f4..aa9a805
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ git ls-files benchmarks/results/external benchmarks/evidence
# ab-d55-manifests, d55-latency-probe/summary.json tracked; ab-armB-d37/ untracked on main (as recorded)
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `96c5e57..aa9a805`.

**Post-merge.** `.worktrees/d55-interactive-profile` removed; branch
`feature/d55-interactive-profile` deleted; `.worktrees/chore-d55` (branch `chore/d55`) created;
**cleanup-D55 opened**.

---

## cleanup-D55 acceptance and merge record (architect, cleanup Round 117)

**Auditor verdict.** `AUDIT_REPORT.md` Round 117 (`Gate: cleanup-D55`), audited commit
`f38cb1ff1e07b9066266e869222c7f00fa30bd3c`, branch tip
`c5ba7142ab6b96acc0ef068c2fd404a66fc3a160` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Benchmark: neutral — no re-stamp`, `Blockers: none`,
`Required remediation: none`. Rounds 115 and 116 were PARTIAL on documentation-accuracy defects in
the register, both remediated docs-only: `37f908f` (TD-076 drifted ref `turn.py:1275-1281` ->
`turn.py:1295-1301`, reads `:1298-1300`) and `a109b05` (TD-079 wrongly listed in the "unchanged"
row while also listed as refreshed and recorded as shifted in `TECH_DEBT.md`). Round 114 PASS at
`65d6506` was followed by a redundant second audit round because `gate-loop.sh:report_is_current`
does not allowlist `docs/engineering/CLEANUP_ANSWERS.md`, which the cleaner's SHA-record commit
touched; that extra round is what surfaced the TD-076 miss (parked as a workflow nit in
`BACKLOG.md`).

**Cleanup scope.** Docs-only, benchmark-neutral (`1c92622`, `64a677e`, `37f908f`, `41abbc8`,
`a109b05`, `f38cb1f`): `TECH_DEBT.md` (+**TD-090**..**TD-094** candidates, D55 line-ref refreshes,
cleanup-D55 last-review note), `CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`,
`Waiver: none`), plus `AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`,
`automation/**`, `tools/**`, `Makefile`, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md`
change; no cleanup deletion or refactor (the cleaner's blocking approval-queue write for TD-090 was
denied `EPERM` by the sandbox — the known constraint from cleanup-D37/D47/D53/D54 — so
TD-090..TD-094 stay open candidates).

**Human approval.** `approvals.mjs merge-approve` record `M-mxyphf2i-f674` (`--gate cleanup-D55`),
approved by **human** under the **standing owner delegation of 2026-12-21 (all three roadmaps +
each cleanup)**, bound to `chore/d55@c5ba7142ab6b96acc0ef068c2fd404a66fc3a160`;
`merge-gate.sh --require-human-approval chore/d55` -> `OK`. (A first approval
`M-mxyphdgt-700c` was recorded against gate `D55` in error; it is inert — the merge gate validates
gate + branch + commit — and the correct `cleanup-D55` record authorizes the merge.)

**Merge record (no post-merge audit).** Merge commit `61e5df916b0d0ca01d48ae252a061cd37447ac73`
(`--no-ff` of `chore/d55` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d55^{tree}
e0c6004410c90106a802b490eb51da216d75a1f9  (merge tree == branch tree)
e0c6004410c90106a802b490eb51da216d75a1f9
$ git diff --name-only f38cb1f..61e5df9
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `aab8dcf..61e5df9`.

**Post-merge.** `.worktrees/chore-d55` removed; branch `chore/d55` deleted; D55 and cleanup-D55
archived (housekeeping, this commit); **D56 opened**.

---

---

# D56 (active) — Societal scale mode: off-stage routine + society metrics + provider scale probe (integration roadmap #4)

**Owner direction (2026-12-21):** the engine runs both as a **societal batch simulation** (large-scale
behaviour, the individual is a distribution sample) and as an **interactive host-driven simulation**
(a few visible agents are the product, the rest of the society ticks in the background) — two driver
profiles over the same kernel. **Promotes D18** (off-stage routine half, option 4) and carries the
**scale half of the D17 rider**. `main` baseline `61e5df9`.

**Decisions (architect, 2026-12-22 at promotion):**

- **D56-D1 — scale size.** The recorded provider-backed probe runs at **20 agents** (the BACKLOG
  recorded default); the mock scale harness stays at **200+ agents**. No provider run at 200+ is
  attempted or claimed in this gate.
- **D56-D2 — the off-stage routine is a deterministic engine pass, not a model call.** Deferred
  (non-active) agents get one bounded routine micro-action per tick from a **closed kind set**,
  chosen by `simulation/rng.py` (`derive_seed(session_seed, tick, agent_key)`); **no prompt or schema
  change**; **no second write of the D45 character state** (mood/energy/social/purpose are already
  drifted for every agent in `_character_updates`); the routine record is reported per tick, counted
  in the society metrics, **covered by `deterministic_digest()`** (not excluded like diagnostics), and
  replay-identical — no wall clock. Active agents emit no routine record.
- **D56-D3 — society metrics are additive.** New keys in `metrics_from_reports` (the bench/probe
  summaries inherit them); existing keys are preserved and historical committed summaries are not
  retro-edited; the D50 `evaluation` thread block is **reused**, not duplicated.
- **D56-D4 — provider scale probe shape (D17 scale half).** 20 agents, seeds **42 and 43**, one
  provider `deepseek-flash` (resolved model id captured), clean tree (`dirty=false`), declared budget
  **≤ 2,500,000 tokens** with a hard stop rule and honest `budget_ok` / `incomplete` fields. If the
  guard fires, the implementer records the honest partial result and asks the architect (approval
  queue) for a size change — it does not silently shrink the probe. Numbers are reported; **no
  pass/fail threshold** is attached to any of them.
- **D56-D5 — no dead knobs.** `benchmarks/harness/scale.py --cognitive-budget` (accepted, never
  applied) is either wired through to the scheduler/tick engine or removed; `Settings.cognitive_budget`
  is likewise wired or documented as unused. Pick one per knob and pin it with a test.

## Where this gate starts (read from the tree 2026-12-22, `main` @ `61e5df9`)

- `ActivationScheduler.activate` emits only `ACTIVE` / `ASLEEP`
  (`src/socius_engine/orchestrator/activation.py:143-146`); `CognitiveState.ROUTINE` exists
  (`domain/enums.py:59`) and `tick_engine._turn` has a ROUTINE branch that no live path reaches
  (`tick_engine.py:990-1000`); the turn loop iterates `plan.active` only (`tick_engine.py:406,509`),
  so a deferred agent produces **no report row**.
- Deferred agents **already** drift deterministically through `_character_updates`
  (`tick_engine.py:1223-1350`, `domain/character.py:61-118`), receive D46 stimuli
  (`activation.py:88-90`), get D44 daily plans (`tick_engine.py:417-419`), and are excluded only by
  in-transit isolation (`activation.py:101`) and the `next_think_tick` cooldown (`:106`);
  anti-starvation is `max_silence_ticks = 10` + `crc32(agent) % 10` (`:181-184`).
- `metrics_from_reports` (`benchmarks/harness/metrics.py:2120-2299`) reports tick duration
  p50/p95/mean/max, `turns`, `degraded`, `degraded_rate`, `conflict_retry`, `actions`, `outcome`,
  `degeneracy`, `evaluation` — and **no** turns/tick, **no** per-world-day throughput, **no**
  trust-graph shape, **no** `activation_ratio` (that exists per tick as `TickReport.activation_ratio`,
  `domain/decision.py:347`, and in ad-hoc rows only). D50 thread keys already exist
  (`metrics.py:1644-1689,1857-1859`).
- `benchmarks/harness/scale.py` is mock-only (`--real-provider` raises, `:187-188`), runs 200/1000
  agent generated fixtures with a different vocabulary; `--cognitive-budget` is dead (`:78,168,181`).
- `benchmarks/harness/ab_external.py` hardcodes `AGENTS = ("kael","barris","marta")` (`:105`) and
  `WORLD = world/demo_v1.json` (`:106`), stamps `"scenario": "demo-42"` (`:415`), and has **no**
  `--scenario` / `--agents` / `--batch-size` / `--budget-tokens`; `--workers` is arm concurrency
  (`:693-699`); token accounting exists (`_UsageMeter:226-302`) but there is no stop rule.
- `simulation/worldgen.py:31-99` emits no `CONNECTS` routes, items, facts or ambient beats;
  `_default_ambient_beats` returns `()` for any non-demo roster (`tick_engine.py:189-190`);
  `scenarios/generated/scale-42.json` = 200 agents / 20 locations / 399 edges / 10 tasks;
  `world/demo_v1.json` = 3 agents.
- Pins to keep green: `tests/unit/test_activation_signals.py:165` (exact signal weights / threshold),
  `tests/unit/test_d50_evaluation.py:264,819` (metrics / summary key presence),
  `tests/integration/test_scale_world.py:90` (`activation_ratio < 0.5` at 40 agents),
  `tests/unit/test_d37_bench.py:176` (no demo-roster fallback), `tests/unit/test_d36_tick.py:185`
  (ROUTINE branch), `tests/e2e/test_determinism.py` (digest/replay identity),
  `tests/integration/test_d55_interactive_profile.py` (digest/replay).

## D56-T1. Deterministic off-stage routine (promotes D18 option 4)

- A deferred agent (classified ASLEEP by the scheduler, including transit- and cooldown-excluded
  agents) gets **exactly one** routine record per tick it was not active: `(tick, agent_key,
  routine_kind)` with `routine_kind` from a **closed, documented set** (e.g. `rest`, `keep`, `drift`,
  `tend` — the implementer names them in `domain/`), chosen deterministically from
  `derive_seed(session_seed, tick, agent_key)`.
- The routine is **reported** on the tick (`TickReport`, either `agents[]` rows with
  `action_type="ROUTINE"` — matching the existing unreachable branch — or a dedicated field; the
  choice is recorded in `AUDIT_ANSWERS.md`) and **counted** in the society metrics.
- **No prompt/schema change; no provider call; no additional character-state write** (assert in a test
  that the D45 character writes for a tick are identical with and without the routine pass).
- **Digest + replay:** the routine record is covered by `deterministic_digest()`; a replay of the same
  tick sequence is byte-identical; a tampered routine record changes the digest (negative test).
- **Determinism tests:** same seed + tick + agent → same kind; a different seed → a different
  distribution over a sample; two runs produce identical routine records.

## D56-T2. Society metrics block

Additive keys in `metrics_from_reports` (so `socius bench`, `scale.py` and the probe summary all
carry them) under a documented block or flat prefix — the implementer chooses and pins it:

- `turns_per_tick` (turns / ticks; 0-safe on empty reports);
- `task_throughput_per_world_day` (completed tasks per world-day, day length from
  `domain/day_clock.TICKS_PER_DAY` — not a new constant);
- **trust-graph shape** — edges, mean degree, density (or the honest subset the data supports:
  relationship/KNOWS edges and deltas; say where it is computed if not from reports alone);
- **speech distribution** — utterances, distinct speakers, by-speaker counts (reuse the `degeneracy`
  block's speaker data, do not recompute a competing definition);
- **active / routine ratio** — mean `activation_ratio` and the routine-agent share per tick;
- **social-thread survival** — **reuse** the D50 `evaluation` keys; do not duplicate them under a
  second name.

Empty reports yield 0 / empty blocks (no exceptions); existing metric keys and their pinned tests are
unchanged.

## D56-T3. Scale world fixture + harness honesty

- A deterministic **20-agent fixture** exists in the tree for the recorded probe (generated via
  `worldgen` or a checked-in scenario, e.g. `scenarios/generated/scale-20.json`) with locations,
  `CONNECTS` routes, items, and **satisfiable** tasks (the D18 lesson: no unsatisfiable conditions;
  routes present so `MOVE_TO` is not `E_LOCATION_UNREACHABLE`), and a test that it runs with the
  mock path and with activation (`activation_ratio < 1.0`, deterministically).
- `benchmarks/harness/scale.py`: the `--cognitive-budget` knob is wired or removed (D56-D5); its
  summary reports the society block (or discloses in the evidence why its vocabulary differs, with no
  silent second definition of the same number).
- `benchmarks/harness/ab_external.py` gains `--scenario` / fixture path (agent roster derived from the
  fixture, not hardcoded), `--batch-size` passthrough, and `--budget-tokens` with a **stop rule**
  (`budget_ok` / `incomplete` reported honestly, same shape as `latency_probe.py:627-634`); the
  existing flag matrix keeps working and its pinned tests stay green.

## D56-T4. Recorded provider scale probe (rider D17, scale half)

- One clean recorded invocation of `ab_external.py` (command quoted verbatim) at **20 agents**,
  seeds **42, 43**, one provider `deepseek-flash` with the resolved model id captured, `dirty=false`,
  budget guard **≤ 2,500,000 tokens** (D56-D4), `--capture-rejections`, default (non-interactive)
  profile, batch size recorded.
- The committed summary (under `benchmarks/results/external/…`) records: size (20 agents), ticks per
  seed, turns, **calls / attempts / tokens used vs the declared budget** (`budget_ok`, `incomplete`),
  wall seconds and cost, **per-role model tier** (`s1` / `s2` resolved ids), degraded turns and
  reasons, `activation_ratio`, the society block from T2, and the routine counts per tick from T1.
- If the budget guard fires before the run completes, the implementer records the honest partial and
  requests a decision through the approval queue — no silent resize (D56-D4).

## D56-T5. Evidence and regression

- **Manifest pair:** no prompt/schema change is intended (T1–T4 touch no prompt text, schema, repair
  instruction, budget or dispatch); if any change turns out to be prompt-affecting, **stop and ask**
  via the approval queue (the cross-cutting rule then requires a recorded provider pair). With an
  identical manifest the eligibility verdict is `mock_restamp`: base/new manifest pair + eligibility
  committed under `benchmarks/results/external/ab-d56-manifests/`, and the mock summaries re-stamped
  at the implementation commit (`dirty=false`). Because deferred agents now emit routine records, the
  mock rows' metric values are expected to move — the re-stamp diff is recorded honestly (not claimed
  "only commit/wall_s").
- `ruff check .`, `ruff format --check .`, `mypy --strict src/socius_engine` clean; unit/contract/e2e,
  integration and concurrency suites green; `make audit` `0 fail`; `check-role-scope.sh implementer
  main` OK.

## Evidence format for this gate

`AUDIT_ANSWERS.md` answers, each with **claim + `file:line` + test name + command + output**:
- **A1** off-stage routine: closed kind set, determinism/replay/digest tests, no prompt/schema/character
  double-write;
- **A2** society metrics: the new keys with values on a small synthetic report set, empty-report
  safety, existing keys unchanged, D50 thread reuse;
- **A3** 20-agent fixture + `scale.py` knob decision + `ab_external` new flags with their tests;
- **A4** the recorded 20-agent provider probe: command, budget used vs declared, per-role model tier,
  wall/cost, degraded rate/reasons, activation ratio, society block, routine counts;
- **A5** manifest pair + eligibility + mock re-stamp diff (what moved and why);
- **A6** no-regression suite output + the pins listed above;
- **A7** honest reading: what the scale probe shows and does not (single provider, two seeds, 20 agents
  only, no 200+ provider claim, any zero activation recorded as a negative result, budget/wall
  caveats);
- **A8** scope boundary (`check-role-scope.sh`, docs-only evidence aside);
- **A9** digest/back-compat: what in `TickReport`/digest changed and why, pinned existing digest tests
  updated with rationale (a behaviour change is expected here);
- **A10** tech-debt observations (not fixed in the gate).

## Out of scope

D57 (clock granularity / sub-tick profiles); D58 (multi-client fan-out, wire protocol); D59 (human
participant mode); D60 (world geometry); a second provider (stays parked in D17); a built-in UI or
transport; any prompt/schema/repair change; new economy/content systems beyond the fixture the probe
needs; re-running or editing historical provider arms/summaries; provider runs at 200+ agents;
changing the default non-interactive profile; new graph write kinds beyond what the routine needs.

## Definition of done

A1–A10 hold; deferred agents emit a deterministic, reported, digest-covered routine record with no
model call; the society metrics block exists in `metrics_from_reports` and in the committed probe
summary; the 20-agent fixture is deterministic and task-solvable; the recorded 20-agent provider probe
(2 seeds, one provider) is committed within its declared 2.5 M-token budget with honest
`budget_ok`/`incomplete`; manifest identical → `mock_restamp` with the re-stamp diff recorded;
`make audit` 0 fail; the auditor's PASS is the only thing that closes D56.

---

## D56 acceptance and merge record (architect, Round 118)

**Auditor verdict.** `AUDIT_REPORT.md` Round 118 (`Gate: D56`), audited commit
`11e034f71a7d8d994f96a8cce848242f82e273d6`, branch tip
`c3706ca1bb684227689a2abcc423455b134c7f8b` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.

**Runner note.** The first implementer step was killed by the 30-minute role wall-clock timeout
(exit 143) mid-probe; the loop was resumed with `timeout=10800` and completed cleanly. The earlier
partial trace was discarded by the rerun; the recorded artifacts are the completed ones.

**What shipped.** Integration roadmap #4 + the scale half of D17:
- **T1 / D2 off-stage routine** — `domain/routine.py` closed set `("rest","keep","drift","tend")`
  chosen by `derive_seed(session_seed, tick, agent_key)`; one sorted `TickReport.routine` record per
  deferred agent (active agents emit none; fail-closed defers all); **digest-covered** (not excluded);
  replay-identical; **no second character-state write** (pinned by
  `test_character_writes_identical_with_and_without_routine_pass`); no prompt/schema change.
- **T2 / D3 society metrics** — additive `society` block in `metrics_from_reports`:
  `turns_per_tick`, `task_throughput_per_world_day` (uses `domain.day_clock.TICKS_PER_DAY`),
  `trust_graph` (`graph_shape.cypher` + `available:false` when no snapshot),
  `speech` (reuses `degeneracy.by_speaker`), `activation_routine` (mean ratio, routine per tick,
  kinds), `social_threads` pointer to D50 `evaluation` (no duplicate values).
- **T3 / D5 fixture + harness** — `scenarios/scale-20.json` equals
  `worldgen.generate_fixture(20, seed=42)` byte-for-byte (separate RNG stream; adds `CONNECTS`
  chain, task-owned items + `item_owned` conditions, facts; satisfiable tasks); `scale.py
  --cognitive-budget` wired (default 160) and `Settings.cognitive_budget` passed by the API/CLI;
  `ab_external.py` `--scenario`, `--batch-size`, `--budget-tokens` with stop rule and honest
  `budget_ok`/`incomplete`.
- **T4 / D4 recorded probe** — 20 agents, 20 ticks, seeds 42/43, `deepseek-flash` →
  `DeepSeek-V4.1-Flash` (S1 and S2 same model), `batch_size=4`, `dirty=false`, commit `1f928d6`:
  turns 169/182, calls 208/208, tokens **1,218,440 / 1,227,380 = 2,445,820 of the declared
  2,500,000** (`budget_ok=true`, `incomplete=false`), wall 471.2 s / 471.3 s, `cost.usd=null`
  disclosed, degraded **7 / 4** (4.14% / 2.20%, all `E_SCHEMA_TYPE`), society turns/tick 8.45/9.10,
  throughput 14/16 per world-day, trust graph 20 nodes / 19 edges / 0 relationship deltas (static —
  probe ran with S2 on but no committed deltas; disclosed), speech 99/113 utterances, routine
  231/218 records; **ticks 0–9 had 0 active agents in both arms** (routine-only, ~0.13 s/tick) —
  disclosed as a negative/limitation.
- **T5 manifest + re-stamp** — manifest pair byte-identical (`4cac7b21…`), eligibility
  `mock_restamp` (`activation_count: 2`), mock summaries re-stamped at `1f928d6` (30 + 40 rows,
  `dirty=false`; only the new `society` column plus `commit`/`wall_s` moved — recorded honestly).

**Checks (auditor round).** ruff check/format clean (260 files); `mypy --strict` clean (93 files);
unit/contract/e2e **1266 passed**; integration **173**; concurrency **6**; `make audit` 0 fail /
1 documented DOCX-mtime WARN / 9 info; scope OK.

**Human approval.** `approvals.mjs merge-approve` record `M-mxywah3h-44e5`, `--by human`, note:
standing owner delegation 2026-12-21 (all three roadmaps + each cleanup); D56 Round 118 PASS.
`merge-gate.sh --require-human-approval feature/d56-societal-scale` → `OK`.

**Merge record (no post-merge audit).** Merge commit `d02ff1100c298321fd0a0465ebdcaea50d52e414`
(`--no-ff` of `feature/d56-societal-scale` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d56-societal-scale^{tree}
a3b3ce9c353122f2af28f3110160b5c7fab5470a  (merge tree == branch tree)
a3b3ce9c353122f2af28f3110160b5c7fab5470a
$ git diff --name-only 11e034f..d02ff11
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `9f3dbd1..d02ff11`.

**Post-merge.** `.worktrees/d56-societal-scale` removed; branch `feature/d56-societal-scale` deleted;
`.worktrees/chore-d56` (branch `chore/d56`) created; **cleanup-D56 opened**.

---

## cleanup-D56 acceptance and merge record (architect, cleanup Round 119)

**Auditor verdict.** `AUDIT_REPORT.md` Round 119 (`Gate: cleanup-D56`), audited commit
`d863f6cda72361912094c3cb4efa448f7a20dceb`, branch tip
`8ddb6f41d21e1e7f218d0f1eac31eba5c07c43fd` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Benchmark: neutral — no re-stamp`, `Blockers: none`,
`Required remediation: none`. Single audit round this time — the report's `Commit:` already pointed
at the cleaner's SHA-record commit, so the `report_is_current` allowlist did not trip.

**Cleanup scope.** Docs-only, benchmark-neutral (`8fb014e`, `d863f6c`): `TECH_DEBT.md`
(+**TD-095**..**TD-102** candidates, D56-shifted line refs, last-review note) and
`CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`, `Waiver: none`), plus
`AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `scenarios/**`,
`automation/**`, `tools/**`, `Makefile`, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md`
change; the approval queue was unavailable (sandbox `EPERM`), so no deletion/refactor was applied
and every candidate stays `candidate`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxywhm71-e26a` (`--gate cleanup-D56`),
approved by **human** under the **standing owner delegation of 2026-12-21 (all three roadmaps +
each cleanup)**, bound to `chore/d56@8ddb6f41d21e1e7f218d0f1eac31eba5c07c43fd`;
`merge-gate.sh --require-human-approval chore/d56` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `7a22c838000ab852d01f03e04e560235e7e4ede5`
(`--no-ff` of `chore/d56` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d56^{tree}
# trees identical (checked at merge)
$ git diff --name-only d863f6c..7a22c83
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `783a2b9..7a22c83`.

**Post-merge.** `.worktrees/chore-d56` removed; branch `chore/d56` deleted; D56 and cleanup-D56
archived (housekeeping, this commit); **D57 opened**.

---

---

# D57 (active) — Clock granularity for dual mode (integration roadmap #5)

**Owner direction (2026-12-21):** one global 72-minute tick is the one place the two driver profiles
genuinely conflict — a visible interactive cluster wants finer granularity than a batch society.
**Recorded default adopted at promotion (BACKLOG):** **configurable `ticks_per_day`, default 20
preserved; no per-region clocks; no sub-tick profile.**

**Decisions (architect, 2026-12-22 at promotion):**

- **D57-D1 — config surface.** One integer setting: `Settings.ticks_per_day = 20`
  (env-configurable), `create_engine(ticks_per_day=None)` (None inherits settings) and
  `socius run --ticks-per-day`. Validated in **one** place and **fail-closed before any tick runs**:
  integer, `4 <= ticks_per_day <= 240`, divisible by 4 (the four phases split evenly); bool /
  non-int / out-of-range / non-multiple-of-4 refused with a clear error. `false`/`true` are not
  integers here (no bool coercions).
- **D57-D2 — the clock stays derived; the phases derive from it.** Day and phase are still computed
  from the tick id (`day = tick // ticks_per_day + 1`, 1-based, unchanged), never stored;
  `PHASE_LENGTH = ticks_per_day // len(PHASES)`; `phase_for` must be index-safe for every valid
  `ticks_per_day` (today it raises `IndexError` at `> 20` and silently collapses phases at `< 20`).
  `phase_window` stays consistent. No per-region clocks, no sub-tick profile.
- **D57-D3 — every numeric consumer follows the same clock, and the report/session carry it.**
  Day-boundary planner (`tick_id % ticks_per_day == 0`), planner keys `daily:<day>:<agent>:<slot>`
  (day numbers from the configured clock), `due_tick` = day end, S2 `due_tick` horizon
  `tick + ticks_per_day`, ambient cadence derived as `max(1, ticks_per_day // 4)` with the existing
  offset (default 5 / offset 2 unchanged — the docs claimed `ticks_per_day // 4` while the code
  hardcoded 5), and D56's `task_throughput_per_world_day` divides by the **run's** day length, not
  the module constant. `TickReport` gains an additive `ticks_per_day: int = 20` field **excluded
  from `deterministic_digest()`** (observability, like `stage_ms` / `tick_duration_ms`), so the
  pinned D54/D55/D56 digests stay **byte-identical at default 20**; the session `profile` snapshot
  gains `ticks_per_day` and `rewind` refuses a bundle saved under a different clock **before** any
  world reset (D55 pre-reset validation). A mid-run clock change is still caught by the digest
  because day boundaries and planner keys move. `task_due` activation threshold (3 ticks) stays
  fixed — recorded here, not silently day-relative.
- **D57-D4 — default-preserving and manifest-neutral.** At `ticks_per_day = 20` the rendered
  `DZIEN {day} | faza={phase}` line, planner keys, due-tick horizons, ambient cadence and mock
  traces are **byte-identical** to `main`; the S2 contract hint literal
  (`synthesizer.py:60` `"due_tick":<…+ 1..20>`) becomes a formatted value that renders the same
  string at 20. The clock is **not** added to `tools/prompt_manifest.py` `CONFIG_FIELDS` (that would
  move the manifest for the default); non-default values move the manifest only through the
  rendered `DZIEN` text — the surveyed weakness that a 1-tick manifest does not see a day-length
  change is **disclosed in A7, not fixed here**. If any prompt text has to change at the default →
  **stop and ask** through the approval queue (that triggers the provider-pair rule); otherwise the
  verdict is `mock_restamp` and the mock rows should move only in `commit` / `wall_s` (plus any
  additive key).
- **D57-D5 — clock scope.** Changing the clock changes the *reading* of the world, not the kernel:
  no new phases, no per-region clocks, no sub-tick cadence, no weeks/months, no fixture `calendar`
  block, no default change. Docs numbers quoting 20 ticks / 72 minutes stay as the default and get
  a "configurable" note only where the gate touches them.

## Where this gate starts (read from the tree 2026-12-22, `main` @ `7a22c83`, D57 read-only survey)

- The clock is two module constants `TICKS_PER_DAY = 20`, `PHASE_LENGTH = 5` and
  `PHASES = ("rano","poludnie","wieczor","noc")` (`domain/day_clock.py:39-41`); day/phase are
  derived, never stored (`:62-76`); **no config surface exists anywhere** (`config/settings.py`,
  `api/engine.py:737-756`, `cli/commands/run.py:44-68`, `cli/commands/bench.py:198-206`); nothing
  validates a day length today.
- Consumers: `context_builder.py:149-151` renders `DZIEN {day_for(tick)} | faza={phase_for(tick)}`
  unconditionally into the core bucket → both S1 (`turn.py:640`) and S2 (`synthesizer.py:266`);
  day-boundary planner `tick_engine.py:412-417`; `due_tick` = day end `day_clock.py:246`; S2 horizon
  `synthesizer.py:579`; D56 throughput `benchmarks/harness/metrics.py:2032,2054` (module constant).
- Latent failures if the constant moves: `phase_for` indexes `PHASES[(t % TICKS_PER_DAY) //
  PHASE_LENGTH]` with no bound (`day_clock.py:76`) → `IndexError` for `> 20`, silent phase collapse
  for `< 20`; `synthesizer.py:60` hardcodes `1..20` in the S2 contract hint; ambient cadence is a
  separate hardcoded `AMBIENT_CADENCE = 5` / `AMBIENT_OFFSET = 2` (`tick_engine.py:91-92`); planner
  RNG `derive_seed(session_seed, day, agent)` (`day_clock.py:221`) means a different day length
  changes day numbers → archetypes/targets; session `profile` has no clock field
  (`api/engine.py:437-448`) and `prompt_manifest_sha256` does not cover it.
- Manifest: `TICKS_PER_DAY` is not a `prompt_manifest.py` field (`CONFIG_FIELDS =
  ("max_context_tokens","max_decision_tokens","mode","s2","ticks")`, `:66-72`); a default-preserving
  config reproduces the committed `ab-d56-manifests/new.json` byte-for-byte; a changed day length
  moves `mock_context_sha256` only at ticks where the rendered `DZIEN` text changes (a 1-tick
  manifest is blind to it — disclosed).
- Pins to keep green at default 20: `tests/unit/test_d44_day_clock.py:30-60,64-97,217`,
  `tests/unit/test_d44_tick.py:322,396-397,417,459`, `tests/unit/test_context_builder.py:536-547`
  (`DZIEN` table), `tests/integration/test_d44_planner.py:89,166,210,291,308,405-406`,
  `tests/unit/test_d47_narrator_plans.py:198-214`, `tests/unit/test_d44_storage.py:59,153,190`,
  `tests/unit/test_d56_society_metrics.py:36,252-258,328-347,380-385`, and the pinned digests in
  `tests/unit/test_d54_recorded_ingress.py`.

## D57-T1. `ticks_per_day` config + validation

- `Settings.ticks_per_day = 20`; `create_engine(..., ticks_per_day: int | None = None)` (None
  inherits settings); `socius run --ticks-per-day`; one validator (pydantic or a shared helper used
  by both) enforcing D57-D1, exercised by tests for: accepted `4, 8, 12, 20, 40, 80, 240`; refused
  `0, -4, 3, 5, 21, 241, True, "20"` — with a clear message, before any tick runs.
- `socius bench` keeps its current surface unless it already needs the value; if the society metric
  reads the report field (T3), the default path stays 20.

## D57-T2. Derived clock parameterised (`domain/day_clock.py`)

- Day length is a parameter everywhere the module derives day/phase/length (`day_for`, `phase_for`,
  `phase_window`, `due_tick`/day-end helper, planner `plan_daily_task`): the default 20 stays the
  module default so existing callers/tests keep working; a `Clock`/explicit-`ticks_per_day`
  threading is acceptable if it stays pure and deterministic.
- New tests: for `ticks_per_day ∈ {4, 12, 20, 40}` — day 1-based from tick 0, phase boundaries fill
  the day exactly (`tick = ticks_per_day - 1` never raises), `phase_window` consistent, planner key
  `daily:<day>:<agent>:<slot>` from the configured day, `due_tick` = day end; the pinned default
  tables (`test_d44_day_clock.py`) unchanged.

## D57-T3. Wire one clock through every consumer; report + session carry it

- `context_builder` `DZIEN` render (S1 and S2) uses the configured clock; `tick_engine` day
  boundary uses it; `synthesizer` S2 horizon uses it and the contract hint literal renders from it
  (byte-identical at 20); `society_from_reports` divides by the report's `ticks_per_day`
  (default 20 when absent); ambient cadence derived (`max(1, ticks_per_day // 4)`, offset kept) —
  at default 20 the behaviour is unchanged (5 / 2).
- `TickReport.ticks_per_day: int = 20` additive and **digest-excluded**; session bundle `profile`
  gains `ticks_per_day`; `rewind` refuses a mismatching clock in the pre-reset validation with a
  typed `SessionError`/`SessionIntegrityError` and **no world reset**.
- Tests: at default 20 the render table, planner keys, horizons and pinned digests are unchanged; at
  a non-default (e.g. `ticks_per_day = 8` and `40`) a mock run shows: planner fires at
  `tick % ticks_per_day == 0` only, `due_tick` = day end for the configured day length, S2 accepts
  `tick + ticks_per_day` and rejects `tick + ticks_per_day + 1`, the rendered line matches the
  configured phases, `society.turns_per_tick` / `task_throughput_per_world_day` use the configured
  day length, and a bundle saved at 20 rewound under 8 is refused before any reset.

## D57-T4. Default-preserving evidence: manifest, re-stamp, suites, honest reading

- Manifest pair identical at default 20 (`benchmarks/results/external/ab-d57-manifests/base.json` /
  `new.json`, eligibility → `mock_restamp`); mock summaries re-stamped at the implementation commit
  (`dirty=false`) — at default 20 the diff should be `commit`/`wall_s` only, and any other moved
  column is investigated and explained.
- Full suites: ruff check/format, `mypy --strict src/socius_engine`, unit/contract/e2e,
  integration, concurrency, `make audit` 0 fail, `check-role-scope.sh implementer main` OK.
- Honest reading (A7): what is claimed — the clock is configurable, derived, one source of truth,
  default-preserving, replay-safe; what is **not** claimed — no provider pair (no prompt change at
  default), no non-default recorded provider run, the 1-tick manifest blindness to day-length
  changes is disclosed, no claim that a finer tick improves simulation quality.

## Evidence format for this gate

`AUDIT_ANSWERS.md` answers, each with **claim + `file:line` + test name + command + output**:
- **A1** config + validation (accepted/refused values, fail-closed before a tick);
- **A2** parameterised derived clock (default table unchanged; `{4,12,20,40}` behaviour, no
  `IndexError`, phases fill the day);
- **A3** consumers wired to one clock (planner boundary/keys, horizons, ambient cadence, `DZIEN`
  render, society throughput);
- **A4** `TickReport.ticks_per_day` digest-excluded + session profile refusal before reset (with
  the negative test);
- **A5** default-preserving evidence: manifest pair identical → `mock_restamp`, re-stamp diff;
- **A6** no-regression suite output + the pins list above;
- **A7** honest reading (what is and is not claimed; manifest blindness disclosed);
- **A8** scope boundary (`check-role-scope.sh`, no D58+ scope);
- **A9** digest/back-compat (pinned digests unchanged at 20; why the new field is excluded);
- **A10** tech-debt observations (not fixed in the gate).

## Out of scope

Per-region or per-agent clocks; a sub-tick cadence/UI profile; changing the default `ticks_per_day`
or `PHASE_LENGTH`; weeks/months or a fixture `calendar` block; making `task_due` day-relative;
adding the clock to the manifest `CONFIG_FIELDS`; provider runs (none needed unless the default
prompt moves — then stop and ask); D58/D59/D60; new phases or phase names; DOCX rebuild.

## Definition of done

A1–A10 hold; `ticks_per_day` is a validated single setting wired through every consumer; the clock
stays derived with phase length derived from it and no index crash for any valid value; at default
20 the render, planner keys, horizons, digests and mock traces are unchanged and the manifest pair
is identical (`mock_restamp`); the report carries the clock and `rewind` refuses a clock mismatch
before any reset; `make audit` 0 fail; the auditor's PASS is the only thing that closes D57.

---

## D57 acceptance and merge record (architect, Round 120)

**Auditor verdict.** `AUDIT_REPORT.md` Round 120 (`Gate: D57`), audited commit
`a24afc2e5f6a237ee9825e4f643f322767d8bae1`, branch tip
`30d09764872de2ba490b54915c80deb53ec40a60` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`, `Required remediation: none`,
benchmark `mock_restamp`.

**Runner note.** First implementer step ran 16:14:38Z → 16:55:08Z inside the 3 h per-role budget
(the new timeout policy — no 1800 s kill this time). One non-blocking sandbox network request for
`github.com:443` was answered `deny` per the minimal-host allowlist policy.

**What shipped.** Integration roadmap #5:
- **T1 / D1 config** — `Settings.ticks_per_day = 20` (env `TICKS_PER_DAY`), one validator
  `validate_ticks_per_day` (bool/non-int/out-of-range/non-multiple-of-4 refused; `4 <= tpd <= 240`);
  `create_engine(ticks_per_day=None)` and `socius run --ticks-per-day` validate fail-closed before
  wiring roles or running a tick.
- **T2 / D2 derived clock** — `PHASE_LENGTH = TICKS_PER_DAY // len(PHASES)`; `day_for` / `phase_for` /
  `phase_window` parameterised with the default-20 keyword; `phase_for` index-safe (fixed the
  `IndexError` above 20 and phase collapse below 20); `day_end_tick` helper; planner key
  `daily:<day>:<agent>:<slot>` unchanged for default.
- **T3 / D3 consumers** — `ContextBuilder` renders `DZIEN {day} | faza={phase}` from the configured
  clock in both S1 and S2; planner fires only at `tick % ticks_per_day == 0`; S2 horizon
  `tick + ticks_per_day` and the contract hint formatted from the clock (byte-identical at 20);
  ambient cadence `max(1, tpd // 4)` with fixed offset 2 (default 5/2 unchanged); D56
  `task_throughput_per_world_day` divides by `TickReport.ticks_per_day` (20 fallback).
- **T3 / D4 report + session** — `TickReport.ticks_per_day: int = 20` additive and **excluded from
  `deterministic_digest()`** (pinned D54/D55/D56 digests byte-identical at default); session
  `profile` carries the clock and `rewind` raises typed `SessionError` for a mismatching bundle
  **before** any world reset.
- **T4 / manifest + re-stamp** — default-20 manifest pair byte-identical (`4cac7b21…`), eligibility
  `mock_restamp`, no provider pair; mock summaries re-stamped at `d59f8f5` (`dirty=false`, only
  `commit`/`wall_s` moved); the 1-tick manifest blindness to non-default `DZIEN` text disclosed in
  A7, `tools/prompt_manifest.py` untouched.

**Checks (auditor round).** ruff check/format clean (262 files); `mypy --strict` clean (93 files);
unit/contract/e2e **1312 passed**; integration+concurrency **183** (shimmed loopback Neo4j);
`make audit` 0 fail / 1 documented DOCX-mtime WARN in a fresh worktree (`main` audits 0 warn);
scope OK.

**Human approval.** `approvals.mjs merge-approve` record `M-mxyy59zc-afac`, `--by human`, note:
standing owner delegation 2026-12-21 (all three roadmaps + each cleanup); D57 Round 120 PASS.
`merge-gate.sh --require-human-approval feature/d57-clock-granularity` → `OK`.

**Merge record (no post-merge audit).** Merge commit `617e0308740aeb6aed97a968d3cc990f856b4616`
(`--no-ff` of `feature/d57-clock-granularity` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d57-clock-granularity^{tree}
# trees identical (checked at merge)
$ git diff --name-only a24afc2..617e030
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `6368269..617e030`.

**Post-merge.** `.worktrees/d57-clock-granularity` removed; branch `feature/d57-clock-granularity`
deleted; `.worktrees/chore-d57` (branch `chore/d57`) created; **cleanup-D57 opened**.

---

## cleanup-D57 acceptance and merge record (architect, cleanup Round 121)

**Auditor verdict.** `AUDIT_REPORT.md` Round 121 (`Gate: cleanup-D57`), audited commit
`9ddf576a68379feab18d4c9d7325f4983f8f2998`, branch tip
`2a02c61ba8b72872d7b91ec0fad3934a8e9bd4cc` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Benchmark: neutral — no re-stamp`, `Blockers: none`,
`Required remediation: none`. Single audit round.

**Cleanup scope.** Docs-only, benchmark-neutral (`17489ac`, `9ddf576`): `TECH_DEBT.md`
(+**TD-103**..**TD-109** candidates, D57-shifted line refs, last-review note) and
`CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`, `Waiver: none`), plus
`AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `scenarios/**`,
`automation/**`, `tools/**`, `Makefile`, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md`
change; the approval queue was unavailable (sandbox `EPERM`), so no deletion/refactor was applied
and every candidate stays `candidate`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxyychgq-466d` (`--gate cleanup-D57`),
approved by **human** under the **standing owner delegation of 2026-12-21 (all three roadmaps +
each cleanup)**, bound to `chore/d57@2a02c61ba8b72872d7b91ec0fad3934a8e9bd4cc`;
`merge-gate.sh --require-human-approval chore/d57` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `640688a583553c75f99f322c9a58152c40e28f0c`
(`--no-ff` of `chore/d57` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d57^{tree}
# trees identical (checked at merge)
$ git diff --name-only 9ddf576..640688a
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `cd43582..640688a`.

**Post-merge.** `.worktrees/chore-d57` removed; branch `chore/d57` deleted; D57 and cleanup-D57
archived (housekeeping, this commit); **D58 opened**.

---

---

# D58 (active) — Multi-client frontends: fan-out, ingress, sessions (integration roadmap #6)

**Owner direction (2026-12-21):** generalise one host loop into a product surface — one writer with
many read-only views, client command ingress with identities and receipts, session/agent binding,
and reconnect from a cursor. **Promotes D9**; **D7 (conversation threads) is NOT promoted** unless
a D58 requirement turns out to need it (it does not, per the survey: D50's thread metric is
pair-derived and dialogue is already an `:Event {kind:"dialogue"}`).

**Decisions (architect, 2026-12-22 at promotion — answers to the D9 open questions):**

- **D58-D1 — transport: in-process Python API + append-only JSONL + CLI only.** No HTTP/WebSocket/SSE
  server, no new dependencies (`test_d53_packaging.py:153-154` keeps fastapi/uvicorn out of the
  compose profile); the first "frontends" are a Python host and the CLI. A wire transport is out of
  scope (D58 ships the contract, not a server).
- **D58-D2 — exactly one writer, enforced.** A session-level driver lock: the *first* driver of a
  session (`SociusEngine`, `socius run`, `worker`) takes the lock; a second driver on the same
  session fails fast with a typed error (in-process `asyncio`-safe guard **and** an advisory lock
  file next to the session trace, stale-lock rule documented). Session trace paths must not collide:
  two sessions with the same scenario+seed must not write the same `trace.jsonl` (today
  `traces/<scenario>-<seed>/` — fix the collision, e.g. session-scoped path, without changing the
  documented trace format). Additionally make `INV-04` real: the `L5_seal_tick` write guard must
  enforce the tick cursor (`w.tick + 1 = $tick` or the honest equivalent) so a lagging writer cannot
  move the world cursor backwards — or, if a weaker guard is the real invariant, fix
  `domain/invariants.py:43-48` to say so; do not leave claim and code disagreeing.
- **D58-D3 — many readers, no blocking, one cursor.** A public read-only view API over the session's
  trace JSONL: read events with `tick_id > after_tick` (parameter = **cursor**: `(session_id,
  tick_id)`; `trace_id = "<session>:tick:<n>"` is the row key), bounded reads, plus a snapshot read
  (`world_state`: tick, graph_version). Semantics stated in `docs/engineering/API.md`: a tick is
  visible only once its line is flushed; **no tick path ever awaits a consumer** (backpressure is
  structural — a slow or absent reader cannot stall a tick); a reader over a rewrite (`rewind`)
  re-opens the stream (inode change documented). `socius view` gains cursor/bounded reading
  (`--from-tick`, `--limit`) and stops loading the whole file. The view is the **authoritative
  session trace** (bounded/redacted as recorded) — no filtered projection, no private-visibility
  layer (D59 owns that).
- **D58-D4 — client command ingress: identity, idempotency, receipt, bounds.** `submit_external_event`
  gains `client_id` and `idempotency_key` (both optional; omitting them keeps today's behaviour and
  digests byte-identical). Same `(client_id, idempotency_key)` re-submitted → **duplicate**: no new
  event, the original receipt/outcome is returned. Every submission gets an outcome record —
  `accepted` / `duplicate` / `rejected` (with a typed reason) / `deferred` (queue full) — returned
  as a receipt and visible in the tick evidence; the pending host queue is **bounded** with an
  explicit overflow policy (`deferred`/`rejected`, never silent drop, never unbounded growth);
  ordering is per-client FIFO in submission order. The D54 deterministic `event_id`
  (`hash(session, tick, ordinal, canonical payload)`) and digest exclusion stay as recorded;
  `client_id` enters the canonical payload only for the new callers (old callers unchanged).
- **D58-D5 — client identity ≠ agent identity; one controlling client per agent.** `client_id` is a
  submission attribute, never an `Agent`, never a new write surface: the agent still acts through
  S1 → validator → gatekeeper; a client cannot puppet an agent. A durable **binding registry**
  (`bind_client(client_id, agent_id)` / `unbind`) enforces **one client per agent and one agent per
  client**; a binding conflict is a typed refusal; spectators hold no binding; bindings are recorded
  in the session profile/bundle and validated at `rewind`. Shared-graph multi-user *write authority*
  (collaborative control, arbitration, per-client permissions) is **out of scope** — D58 is
  single-writer per session (D2) with many readers (D3) and explicit per-agent control bindings.
- **D58-D6 — recovery: reconnect from the cursor, safe bundles, no lost/duplicated actions.**
  Reconnect = resume the read view at `after_tick` (D3). `save_session` writes the bundle
  **atomically** (temp files + rename) so a concurrent reader never sees a partial
  `manifest.json`/`trace.jsonl`; the manifest records the cursor (`last_tick`) it already carries.
  Bundles remain save-from-0 and `rewind` remains a full validated replay from 0 (documented; a
  partial replay is out of scope); `socius replay --into-session` stays refused (out of scope).
  An idempotency key survives reconnect: resubmitting the same `(client_id, key)` after a reconnect
  or a rewind is a `duplicate`, never a second action.

## Where this gate starts (read from the tree 2026-12-22, `main` @ `640688a`, D58 read-only survey)

- **One writer seam** `SociusEngine` + `TickEngine` + `Writer`/`Gatekeeper`; `cli/commands/run.py`
  wires the same graph inline (parity pinned by `tests/integration/test_d53_api_parity.py:64`);
  `api/worker.py:88-152` drives `run_tick` in a loop. **No driver lock, lease or re-entrancy guard
  in `api/` or `cli/`** — the only exclusivity is per-agent per-turn (`L1_guard_lease`, `L2`, `V008`
  turn_key).
- **Trace** is append-only JSONL, one line per tick, `flush()` per record, no fsync
  (`telemetry/tracing.py:28-34`); line order = tick order; `TickReport.tick_id` is the only
  monotonic sequence; `trace_id = "<session>:tick:<n>"`. **No cursor/stream API**: `socius view`
  reads the whole file (`cli/commands/view.py:24-29`); `replay` has `--from-tick` but is digest
  verification only (`cli/commands/replay.py:68-79`, `--into-session` refused). Graph-side anchors:
  `_WorldState {key:'world', tick, graph_version}` (`domain/models.py:225-235`,
  `repository.world_state()`).
- **Ingress** exists (D54/D55): `submit_external_event` appends to an **unbounded** list
  (`api/engine.py:299,338-394`); **no idempotency key, no client identity, no dedup across ticks**
  (the deterministic `event_id` hashes `session/tick/ordinal/payload`, `tick_engine.py:820-821`), **no
  accepted/rejected/deferred response** (only totals `external_events`/`external_events_skipped`),
  no per-row outcome. Outbound `WorldCommand` already carries `idempotency_key`
  (`domain/decision.py:280-294`, `executor.py`).
- **No client identity** anywhere; `session_id` is a session label; `domain/models.py:255`
  `Run`/`_Run` exists only as a constraint (`migrations/V001_constraints.cypher:8`) — inert.
- **Transport is in-process + CLI + JSONL only** (`pyproject.toml:21-29`); `httpx` only for the
  outbound inference client.
- **Latent hazards**: `INV-04` claimed but unenforced (`domain/invariants.py:43-48` vs
  `graph/cypher/write/L5_seal_tick.cypher:2-3` — bare `SET w.tick = $tick`); session trace path is
  scenario+seed keyed (`api/engine.py:804-808`) so two sessions collide; `save_session` writes
  non-atomically (`api/session.py:213-227`); `rewind` unlinks+recreates the trace
  (`api/engine.py:604-611`); `save_session` refuses non-contiguous-from-0 (`api/engine.py:458-461`);
  `EventQueue._seen` grows unbounded (`orchestrator/event_queue.py:21-30`).
- Pins to keep green: `tests/unit/test_d55_interactive_profile.py` (`:426,492,529,613,670,753`),
  `tests/integration/test_d55_interactive_profile.py` (`:125,222,261`),
  `tests/unit/test_d54_recorded_ingress.py` (`:227,294,315,336,539,666,758`),
  `tests/integration/test_d53_api_parity.py` (`:64,123,188`), `tests/unit/test_d53_api_adapters.py`
  (`:96,270`), `tests/unit/test_d53_packaging.py:153-154`, `tests/unit/test_replay_view.py`
  (`:45,51,63,78`), `tests/unit/test_d57_clock_granularity.py:685,697`.

## D58-T1. One writer: driver lock + trace-path isolation + `INV-04` honesty

- Session driver lock (D58-D2): first driver wins, second fails fast with a typed error (in-process
  guard + advisory lock file with a documented stale rule); taken by `SociusEngine`, `socius run`
  and `worker`; released on `close()`; tested for same-process contention, second-process-style
  lock file contention, stale-lock recovery and release.
- Session trace paths are session-scoped (no scenario+seed collision) without changing the JSONL
  row format.
- `L5_seal_tick` enforces the tick cursor (or `INV-04` is corrected to the truth) with a test that a
  lagging writer cannot move the world cursor backwards.

## D58-T2. Read-only fan-out view with a cursor

- Public read API in `api/` (name fixed by the implementer and documented in
  `docs/engineering/API.md`): read trace rows with `tick_id > cursor` (bounded `limit`), plus a
  snapshot read (`world_state`). Cursor = `(session_id, tick_id)`; the row key is `trace_id`.
- Semantics tested: a tick becomes visible only after its line is flushed; reading is
  non-blocking and a missing/slow reader cannot stall a tick; concurrent readers get identical rows.
- `socius view` streams with `--from-tick`/`--limit` (no whole-file load; a large trace is read
  bounded); existing `test_replay_view.py` behaviour stays green.

## D58-T3. Client command ingress: identity, idempotency, receipts, bounds

- `submit_external_event(..., client_id=None, idempotency_key=None)`; omitting both keeps today's
  behaviour and digests byte-identical (existing D54/D55 tests unchanged).
- Duplicate `(client_id, idempotency_key)` → `duplicate` outcome, no second event, same receipt;
  accepted rows carry `client_id`/key into the recorded evidence; pending queue is bounded with an
  explicit overflow outcome (`deferred`/`rejected`, typed reason); per-client FIFO order preserved.
- Outcomes: `accepted` / `duplicate` / `rejected` / `deferred` with typed reasons; tests for each,
  including overflow and a replay/rewind duplicate check (D6).

## D58-T4. Client identity ≠ agent identity; session/agent binding

- `bind_client(client_id, agent_id)` / `unbind` registry: one client per agent, one agent per
  client; conflicts are typed refusals; a spectator client holds no binding; `client_id` never
  becomes an `Agent` and never bypasses the validator/gatekeeper. Bindings are recorded in the
  session profile/bundle and validated at `rewind` (a bundle with a conflicting/dangling binding is
  refused before reset).

## D58-T5. Evidence, manifest, suites

- Manifest pair identical at default (`benchmarks/results/external/ab-d58-manifests/{base,new}.json`,
  eligibility → `mock_restamp`); mock summaries re-stamped at the implementation commit (`dirty=false`,
  only `commit`/`wall_s` moved). If any default prompt text changes → stop and ask (pair rule).
- ruff check/format, `mypy --strict src/socius_engine`, unit/contract/e2e, integration, concurrency,
  `make audit` 0 fail, `check-role-scope.sh implementer main` OK; the pins above stay green.

## Evidence format for this gate

`AUDIT_ANSWERS.md` answers, each with **claim + `file:line` + test name + command + output**:
- **A1** driver lock (in-process + file, stale rule, release, typed second-driver refusal),
  session-scoped trace path, `INV-04` guard (or corrected invariant);
- **A2** read view: cursor semantics, bounded read, snapshot read, invisible-until-flushed,
  concurrent readers, `socius view` streaming;
- **A3** ingress: `client_id`/`idempotency_key`, duplicate across ticks and across reconnect/rewind,
  bounded queue + overflow outcome, per-client FIFO, receipts, old callers' digests unchanged;
- **A4** identity/binding: one client per agent, typed conflicts, spectator, profile/bundle
  persistence + rewind refusal, no bypass of validator/gatekeeper;
- **A5** default-preserving manifest pair + `mock_restamp` + re-stamp diff;
- **A6** no-regression suite output + pins;
- **A7** honest reading: what D58 is (contract + in-process/JSONL surface) and is not (no HTTP/WS
  server, no D7 threads, no collaborative multi-user authority, no private-visibility projection,
  no partial replay, `replay --into-session` still refused);
- **A8** scope boundary (`check-role-scope.sh`, no D59/D60 scope, no new deps);
- **A9** digest/back-compat (old callers byte-identical; what moved and why);
- **A10** tech-debt observations (not fixed in-gate).

## Out of scope

HTTP/WebSocket/SSE server or any new dependency; D7 conversation threads; D59 participant mode
(human as a first-class participant, possession, private speech visibility); collaborative
multi-user write authority / per-client permissions; D60 geometry; authentication beyond in-process
trust; `socius replay --into-session`; partial replay from a cursor; new graph write kinds; new
prompt/schema changes; D57 clock changes; changing the default profile or digests.

## Definition of done

A1–A10 hold; one enforced writer per session with an honest tick-cursor guard; a cursor-based,
non-blocking read view; client ingress with identity, idempotency, receipts and a bounded queue;
client identity distinct from agent identity with an explicit one-client-per-agent binding
registry; atomic session bundles and duplicate-safe behaviour across reconnect/rewind; manifest
identical (`mock_restamp`) and all suites green; `make audit` 0 fail; the auditor's PASS is the only
thing that closes D58.

---

## D58 acceptance and merge record (architect, Round 122)

**Auditor verdict.** `AUDIT_REPORT.md` Round 122 (`Gate: D58`), audited commit
`d2e21470da1dd5dd468814735f0f8bed6d9505ea`, branch tip
`9008f64fc78d835aee8fd806ad7c1a04500171db` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.

**What shipped.** Integration roadmap #6 (promotes D9; D7 not promoted — dialogue/threads needed
nothing):
- **T1 / D2 one writer** — `api/driver_lock.py` (`DriverLock`, `DriverLockError`,
  `driver_lock_path`): in-process guard + advisory lock file with stale-lock rule, held by
  `SociusEngine`, `socius run` and `worker`; session-scoped trace paths (`session_trace_path`,
  removing the scenario+seed collision); `L5_seal_tick.cypher` now enforces the tick-cursor guard
  so `INV-04` is real, not a claim.
- **T2 / D3 read view** — `api/view.py` (`TraceView`, `TraceCursor`, `TraceViewPage`,
  `WorldStateSnapshot`, `TraceViewError`): bounded cursor reads over the session trace JSONL
  (`tick_id > cursor`), snapshot read, a tick visible only after its line is flushed, no tick path
  awaits a consumer; `socius view --from-tick/--limit` streams instead of loading the whole file.
- **T3 / D4 ingress** — `submit_external_event(..., client_id=, idempotency_key=)` with typed
  receipts (`ExternalEventReceipt`, `IngressStatus`, `IngressReason`: accepted / duplicate /
  rejected / deferred), cross-tick and post-rewind duplicate detection, bounded pending queue
  (`DEFAULT_MAX_PENDING_EXTERNAL_EVENTS`) with explicit overflow outcome, per-client FIFO; callers
  that omit the new arguments keep byte-identical digests.
- **T4 / D5 identity + binding** — `api/binding.py` (`ClientBindingRegistry`, `ClientBinding`,
  `ClientBindingError`): one client per agent / one agent per client, typed conflicts, spectators
  unbound, `client_id` never becomes an `Agent`; bindings persisted in the session profile/bundle
  and validated before a reset at `rewind`.
- **T5 / manifest + suites** — manifest pair identical (`ab-d58-manifests`, `mock_restamp`), mock
  re-stamped at `9e542c9` (only `commit`/`wall_s` moved); ruff/mypy/suites/`make audit` green.

**Human approval.** `approvals.mjs merge-approve` record `M-mxz01lb4-dfc3`, `--by human`, note:
standing owner delegation 2026-12-21 (all three roadmaps + each cleanup); D58 Round 122 PASS.
`merge-gate.sh --require-human-approval feature/d58-multi-client` → `OK`.

**Merge record (no post-merge audit).** Merge commit `644654f6774d63d9b1e823ed3dfb824f176b7749`
(`--no-ff` of `feature/d58-multi-client` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d58-multi-client^{tree}
# trees identical (checked at merge)
$ git diff --name-only d2e2147..644654f
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `d0f4bec..644654f`.

**Post-merge.** `.worktrees/d58-multi-client` removed; branch `feature/d58-multi-client` deleted;
`.worktrees/chore-d58` (branch `chore/d58`) created; **cleanup-D58 opened**.

---

## cleanup-D58 acceptance and merge record (architect, cleanup Round 123)

**Auditor verdict.** `AUDIT_REPORT.md` Round 123 (`Gate: cleanup-D58`), audited commit
`36d3e64cabe29d82057929cf037ca946a05a160a`, branch tip
`85efd29807947053ff2d9ab9591eb5a3068e9fb7` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Benchmark: neutral — no re-stamp`, `Blockers: none`,
`Required remediation: none`. Single audit round.

**Cleanup scope.** Docs-only, benchmark-neutral (`3d4bdc0`, `36d3e64`): `TECH_DEBT.md`
(+**TD-110**..**TD-123** candidates, D58-shifted line refs, last-review note) and
`CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`, `Waiver: none`), plus
`AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `scenarios/**`,
`automation/**`, `tools/**`, `Makefile`, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md`
change; the approval queue was unavailable (sandbox `EPERM`), so no deletion/refactor was applied
and every candidate stays `candidate`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxz0lkoi-fef7` (`--gate cleanup-D58`),
approved by **human** under the **standing owner delegation of 2026-12-21 (all three roadmaps +
each cleanup)**, bound to `chore/d58@85efd29807947053ff2d9ab9591eb5a3068e9fb7`;
`merge-gate.sh --require-human-approval chore/d58` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `f643903d657de7d80c2541f7689e9019faa70673`
(`--no-ff` of `chore/d58` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d58^{tree}
# trees identical (checked at merge)
$ git diff --name-only 36d3e64..f643903
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `acda716..f643903`.

**Post-merge.** `.worktrees/chore-d58` removed; branch `chore/d58` deleted; D58 and cleanup-D58
archived (housekeeping, this commit); **D59 opened**.

---

---

# D59 (active) — Participant mode: human as first-class participant (integration roadmap #7)

**Owner direction (2026-12-21):** a human *inside* the world, beyond injecting events — talk to an
agent, possess an agent, speak privately, watch without authority. **Promotes D8**
(talk to / possess / spectator). **Authority decision (recorded default, adopted): human = a separate
`Player` bound to an agent, not a special `Agent`.**

**Decisions (architect, 2026-12-22 at promotion — answers to the D8 open questions):**

- **D59-D1 — authority model: `Player` is a record, not an `Agent`.** A player is a `client_id`
  bound to exactly one agent through the existing D58 `ClientBindingRegistry` (one client per agent,
  one agent per client). A player is **never** an `:Entity:Agent`, is not an LLM actor, is not a
  roster agent in prompts, and gets no admin/migration/seed/“god mode” powers. `AgentKind.PLAYER`
  stays inert or is documented as such (no live code may gate on it). If a human speaker needs a
  graph node at all (for the dialogue `actor`), the smallest non-Agent node is allowed
  (e.g. `:Entity:Player` with non-null `visibility`, never `:Agent`); **the choice is recorded in
  `AUDIT_ANSWERS.md`** and must keep `C12`/invariants green and never surface the player as an
  agent in retrieval (`ego_vis_*` roots require `:Entity:Agent`).
- **D59-D2 — talk: a human message is a real dialogue `:Event` with a player actor.** A bound
  client can send a message to an agent; it is written through the **normal validator → gatekeeper →
  Writer path** as `:Event {kind:'dialogue'}` with the player as `actor_key` and the target agent as
  listener (visibility `PUBLIC` by default, witnesses snapshotted exactly like agent speech). It is
  rendered in the NPC's context as a dialogue line naming the human speaker (same `ZDARZ` line shape)
  and delivered at the **next tick** (D6). It gets deterministic ids and is digest-covered like any
  other dialogue command; replay re-commits it. **No agent prompt/schema change is intended** — if a
  system-prompt sentence is needed the implementer **stops and asks** (pair rule; D59-D7).
- **D59-D3 — possess: the bound client issues the same typed actions for its bound agent through
  the same validator/gatekeeper.** A new public API call accepts an ordinary agent action
  (`SPEAK_TO`, `MOVE_TO`, `BEGIN_TASK`, `COMPLETE_TASK`, `TAKE`, `GIVE`, `WAIT`, … — the existing
  action union, nothing privileged) for the agent the client is bound to; the binding is enforced
  (unbound / wrong agent → typed rejection). The action runs through the **full
  `SemanticValidator` chain → gatekeeper → Writer** with the same templates and guards — **not** the
  validator-skipping `recorded_decisions` path — under a **distinct turn namespace and lease owner**
  (so it cannot silently no-op against the agent's own S1 turn); ids (`decision_id`, `context_id`)
  are deterministic for replay; the command is digest-covered; the receipt is typed
  (`accepted` / `rejected` with the validator's reason code). **One actor per agent per tick:**
  a submitted player action **replaces** the bound agent's own S1 turn for that tick (the agent does
  not also ask the model); if the player submits nothing the agent acts normally. Nothing the model
  could not do becomes possible: the same validators, conditions and affordances stop a human that
  would stop an agent.
- **D59-D4 — private speech: opt-in, witness-suppressed, disclosed trace.** A `SPEAK_TO` (agent or
  player) may request a **private** scope: the Event is written with `visibility='PRIVATE'` (new
  enum member; the model guard requires `owner_id`, set to the listener agent), **no witness edges
  are created**, the next-tick stimulus goes to the listener only, and third-party retrieval cannot
  reach the Event (participation already gates Events; no witness edge = no access). The **trace
  remains the authoritative host evidence** (D58-D3): a private line's content is visible in
  `TickReport.commands[*].action.dialogue` and `socius view` — that is the host/GM trust level
  (in-process, D58-D1), **disclosed in A7**; a filtered spectator projection is **out of scope**
  (parked). Human speech is public by default (D2).
- **D59-D5 — spectator: read-only via the D58 view.** Spectator = an unbound client reading the
  session trace through `TraceView` / `socius view` (nothing to bind, nothing to possess); no write
  authority is structural (only `Writer`, reached only inside a driver; the one client write,
  `submit_external_event`, stays the D54/D58 ingress with receipts). State plainly in the docs what
  a spectator sees (the full authoritative trace, private content included — D4 disclosure).
- **D59-D6 — input timing: next tick boundary; no in-flight interrupt.** Human input (talk or
  possession action) that arrives while a tick is running stays queued and is drained at the **next**
  tick boundary (the existing freeze semantics); an in-flight S1 turn is never interrupted (inference
  is not cancellable today). “The NPC is waiting” means deferred/routine or in transit → the input
  wakes it at the next tick. A submission during a tick is always reported as queued/deferred, never
  as lost or applied mid-tick.
- **D59-D7 — no prompt/schema change; manifest-neutral.** No agent prompt text or `AgentDecision`
  schema change is intended at the default: the human is a dialogue speaker handle and a
  possession-authored action is an ordinary validated command. Manifest pair identical →
  `mock_restamp`, mock summaries re-stamped at the implementation commit. If the implementer
  concludes a prompt sentence is required to explain human speakers → **stop and ask** through the
  approval queue (the pair rule then applies).

## Where this gate starts (read from the tree 2026-12-22, `main` @ `f643903`, D59 read-only survey)

- **Speech is Agent-only today**: `T2_speak.cypher:4` `MATCH (a:Entity:Agent {key:$agent_key})`,
  listeners via `MERGE (t:Entity:Agent …)` (`:14-16`), witnesses = co-located Agents auto-MERGEd
  (`:27-36`), `visibility='PUBLIC'` hard-coded (`:8-11`); `Visibility` enum has
  `PUBLIC/OWNER/GROUP/LOCATION/SECRET` — **no `PRIVATE`** (`domain/enums.py:43-48`); a non-Agent
  actor is refused as `E_REF_UNKNOWN_NODE` (the actor must be an in-slice `:Entity:Agent`), and a
  bypassed check ends in misleading `E_LEASE_HELD` (`writer.py:186-196`) or phantom-Agent MERGE
  (`T2:15`, would trip `C12_visibility_null`).
- **Event access is participation-gated, not visibility-gated**: `ego_vis_d{1,2,3}.cypher:25-30`
  requires root `PARTICIPATED_IN|PERCEIVED`; `visibility` is never consulted for Events. So
  `PRIVATE` semantics = **suppress the witness MERGE** (+ leak audit), not an enum change alone.
  Leak points to audit: `event_participants.cypher:2-5` → next-tick `AGENT_SPEECH` stimulus
  (`tick_engine.py:1098-1140`); `TickReport.external_events[*].payload.summary`;
  `TickReport.commands[*].action.dialogue` (digest-covered, `socius view --json`);
  `context_builder._admission_map:295-315`; `recent_events.cypher:2`.
- **No human/Player identity in code**: `client_id` is a free string (D58 `api/binding.py:47`);
  `Source`/`Origin` have no human member (`enums.py:123-137`); `AgentKind.PLAYER` exists but nothing
  reads `kind` (`seed.py:59,187`); `submit_external_event` does not validate `actor_id` against
  `_known_agents` (`api/engine.py:520`).
- **No path for externally authored agent actions**: `run_prepared(prefetched=…)` runs the **full**
  validator chain on host text (`turn.py:1088-1091`) but nothing in `tick_engine`/`engine` feeds it;
  `run_tick(recorded_decisions=…)` → `_commit_recorded` **skips the validators** (`turn.py:904-906`)
  — not acceptable for possession (D3). One turn per agent per tick is pinned by
  `turn_id = session:tick:agent` (`gatekeeper.py:60-72`) + `G1_replay_check` — distinct namespaces
  exist for `s2`, `move:<agent>:<tick>`, `world`, `ambient`, `character`; leases by
  `L1_guard_lease` (`S1_LEASE_OWNER`, `S2_LEASE_OWNER`, `MOVE_LEASE_OWNER`).
- **D58 surface to reuse**: `ClientBindingRegistry` one-to-one + bundle persistence/validation
  (`api/binding.py`, `api/session.py`), `submit_external_event` receipts/idempotency/bounded queue,
  `TraceView`/`TraceCursor` read view, `DriverLock`, `step()`.
- **Prompt rendering**: `ZDARZ t=<tick> <actor_key>[->target]: "<summary>"` (`context_builder.py:684-701`),
  observation visibility only `actor_id == agent_id ∨ agent_id in target_ids` (`turn.py:616-618`),
  agent roster/handles are `a:<key>`; `SYSTEM_PROMPT` (`turn.py:209-228`) and `_agent_line` know no
  non-agent speaker.
- **Timing**: host input is drained at the start of the next tick (`api/engine.py:620-626`,
  `tick_engine.py:399-401,412`); `EventQueue.ingest` rolls late events to `frozen+1`
  (`event_queue.py:36-37`); inference has no timeout/cancel in `turn.py`.
- Pins to keep green: `tests/integration/test_d35_witness.py:173,213,243`,
  `tests/unit/test_d46_stimulus.py:116,154,174,191`, `tests/integration/test_d46_visibility.py:61`,
  `tests/unit/test_context_builder.py`, `tests/unit/test_serializer.py`,
  `tests/integration/test_retrieval.py`, `tests/integration/test_consistency_check.py`,
  `tests/unit/test_d54_recorded_ingress.py` (`:227,336,363,666,758`),
  `tests/integration/test_d55_interactive_profile.py` (`:125,222,261`),
  `tests/unit/test_d58_multi_client.py` (`:167-285,409,468,510,593,691,712,752,784,828,884`),
  `tests/integration/test_d58_multi_client.py` (`:97,131,188,298,343`).

## D59-T1. `Player` identity + authority boundary

- A `Player` record derived from the D58 binding (`client_id` = player id, bound to exactly one
  agent); the human-speaker choice (non-Agent node vs actor key only) implemented, recorded in
  `AUDIT_ANSWERS.md`, and shown to keep `C12` and every invariant green; no god-mode path, no
  `:Entity:Agent` for a player, `AgentKind.PLAYER` documented as inert (or unused and removed from
  any live gate).

## D59-T2. Talk: human dialogue event through the normal validator path

- A bound client sends a message to an agent; it becomes a `:Event {kind:'dialogue'}` with the player
  actor through the validator → gatekeeper → Writer chain (typed receipt: accepted/rejected with the
  validator's code), witnessed like agent speech (public default), rendered in the NPC's context as a
  dialogue line naming the human speaker, delivered at the next tick, deterministic ids, replayable
  and digest-covered. Tests: accepted path, witness set, prompt rendering, unbound refusal, replay
  equality, rejected payload (empty/oversize/cypher leak) does not write.

## D59-T3. Possess: bound client action through the same validator/gatekeeper

- Public API call for a bound player action (name chosen and documented in `docs/engineering/API.md`):
  binding enforced, full validator chain (not `recorded_decisions`), distinct turn namespace + lease
  owner, deterministic ids, typed receipt, replayable/digest-covered; **the player action replaces the
  bound agent's S1 turn in that tick** and the agent does not also call the model; if no player
  action is submitted the agent turns normally. Tests: accepted action of several types; validator
  refusal (co-location / condition / self-target / unknown node) writes nothing and returns the
  reason; unbound or wrong-agent rejection; one-actor-per-agent-per-tick (no double action, no
  silent no-op); replay reproduces the tick; an action the agent could not take is refused the same
  way.

## D59-T4. Private speech (opt-in, witness-suppressed) + leak audit

- `PRIVATE` visibility (enum + model guard with `owner_id` = listener) and a private scope on
  speech: no witness edges, stimulus to the listener only, third-party retrieval cannot reach the
  Event; the disclosure (trace remains authoritative, unfiltered) recorded in `AUDIT_ANSWERS.md` A7
  and `docs/engineering/API.md`. Tests: private speech leaves no witness edges and no witness
  stimulus; non-participant slice/prompt never contains the line; public speech unchanged
  (existing witness pins green); the four leak points audited and each either closed or disclosed
  as host-trace-only.

## D59-T5. Spectator + evidence, manifest, suites

- Spectator documented and tested as an unbound read-only `TraceView` reader (no possession without
  binding; no write authority).
- Manifest pair identical (`benchmarks/results/external/ab-d59-manifests/{base,new}.json`,
  eligibility → `mock_restamp`), mock summaries re-stamped at the implementation commit
  (`dirty=false`, only `commit`/`wall_s` moved); ruff/mypy/suites/`make audit` 0 fail/scope OK; the
  pins above stay green.

## Evidence format for this gate

`AUDIT_ANSWERS.md` answers, each with **claim + `file:line` + test name + command + output**:
- **A1** `Player` identity/authority (record, binding, no Agent node, no god mode, the recorded node
  choice, invariants);
- **A2** talk (validator chain, witness set, prompt rendering with the human speaker, next-tick
  delivery, replay/digest, unbound refusal);
- **A3** possession (binding enforcement, full validator chain, distinct namespace/lease owner,
  replaces the S1 turn, deterministic ids, typed receipts, refusal parity with agents, replay);
- **A4** private speech (`PRIVATE` + `owner_id`, no witness edges, listener-only stimulus, third-party
  invisibility, leak audit, disclosure of the authoritative trace);
- **A5** spectator (read-only view, no write path, what is visible disclosed);
- **A6** default-preserving manifest pair + `mock_restamp` + re-stamp diff;
- **A7** honest reading (what is claimed and not: no in-flight interrupt, no filtered spectator
  projection, no prompt change, no god mode, trace authoritative);
- **A8** scope boundary (`check-role-scope.sh`, no D60 scope, no new deps);
- **A9** digest/back-compat (existing pins unchanged; what moved and why);
- **A10** tech-debt observations (not fixed in-gate).

## Out of scope

A filtered/redacted spectator projection (parked: the trace is authoritative host evidence); an
in-flight tick interrupt or cancellable inference; possession of two agents by one client or shared
control; god mode / admin actions / direct graph writes from a client; HTTP/WS transport or auth
(D58-D1 stands); D7 conversation threads; D60 geometry; prompt or `AgentDecision` schema changes at
the default; changing the witness model for agent-to-agent speech; changing the default profile or
digests.

## Definition of done

A1–A10 hold; a `Player` is a bound identity, never an `Agent`; a human can talk and possess through
the normal validator/gatekeeper/Writer path with typed receipts, deterministic ids and replay; one
actor per agent per tick; private speech suppresses witnesses and stimulus while the trace stays the
disclosed authoritative evidence; spectator is read-only via the D58 view; manifest identical
(`mock_restamp`) and all suites green; `make audit` 0 fail; the auditor's PASS is the only thing that
closes D59.

---

## D59 acceptance and merge record (architect, Round 125 after Round 124 FAIL)

**Auditor verdict.** `AUDIT_REPORT.md` Round 125 (`Gate: D59`), audited commit
`f6876cab06931850208da6d4f9aa01a1836b0f27`, branch tip
`ce5b83df7aa3efd75cef58926b8f10eb3fba5823` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.

**Round-124 FAIL and remediation.** Three blockers, all in-contract, no scope change: (1) a real
concurrency race — `submit_player_action` checked `pending_conflict` before an `await` and appended
after validation, so two concurrent submissions for the same bound agent/tick both returned
`accepted` while the tick boundary kept only the first and **silently dropped** the second (no
`player_outcomes`, no command); the same check-before-await pattern sat in the duplicate-dialogue and
queue-capacity paths; (2) missing T3 possession replay test; (3) the "agent-refusal parity" test only
exercised player refusals. Remediation `aab4312` (D59-R2) makes player-queue admission atomic across
the await (reserve before awaiting, roll back on failure), guarantees exactly one `player_outcomes`
entry per drained `PlayerTurn`, adds the possession replay integration test and a real
player-vs-agent refusal-parity test (+428/−70 lines, 3 files); re-stamp `fc642f7`, evidence
`f6876ca`; Round 125 PASS.

**What shipped.** Integration roadmap #7 (promotes D8):
- **T1 / D1 `Player`** — a bound client identity (`api/binding.py` `Player`), one client per agent,
  never an `:Entity:Agent`, no god mode; the human-speaker choice recorded in the evidence.
- **T2 / D2 talk** — `submit_player_message`: a human message becomes a `:Event {kind:'dialogue'}`
  with the player actor through the validator → gatekeeper → Writer chain, witnessed like agent
  speech by default, rendered in the NPC's context, delivered at the next tick, deterministic ids,
  replayable and digest-covered.
- **T3 / D3 possess** — `submit_player_action`: the bound client's ordinary action runs through the
  full validator chain (not `recorded_decisions`), in its own turn namespace/lease owner, replaces
  the bound agent's S1 turn for that tick, typed `PlayerReceipt` outcomes, deterministic ids,
  replay, atomic admission, one outcome per turn — refused the same way an agent would be.
- **T4 / D4 private speech** — opt-in `private=True`: `PRIVATE` visibility + `owner_id` = listener,
  no witness edges, listener-only stimulus, third-party retrieval cannot reach the Event; the trace
  stays the authoritative host evidence (disclosed; filtered spectator projection parked).
- **T5 / D5 spectator** — read-only via the D58 `TraceView`; no binding → no possession; no write
  authority; what is visible disclosed.
- **D6 timing** — next-tick boundary only, no in-flight interrupt; queued/deferred, never lost.
- **Manifest** — identical (`ab-d59-manifests`, `mock_restamp`), mock re-stamped at `aab4312`
  (`dirty=false`, only `commit`/`wall_s` moved). `TickReport.player_outcomes` additive and
  digest-excluded; existing pinned digests unchanged.

**Checks (auditor round).** ruff check/format clean (269 files); `mypy --strict` clean (96 files);
unit/contract/e2e **1334 passed**; integration+concurrency **197 passed**; `make audit` 0 fail;
scope OK.

**Human approval.** `approvals.mjs merge-approve` record `M-mxz3gf11-cb61`, `--by human`, note:
standing owner delegation 2026-12-21 (all three roadmaps + each cleanup); D59 Round 125 PASS after
Round 124 FAIL remediated. `merge-gate.sh --require-human-approval feature/d59-participant-mode` →
`OK`.

**Merge record (no post-merge audit).** Merge commit `d0a4224cc2e71db8892d5f044abb06edc78393fa`
(`--no-ff` of `feature/d59-participant-mode` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d59-participant-mode^{tree}
# trees identical (checked at merge)
$ git diff --name-only f6876ca..d0a4224
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `e6dfe60..d0a4224`.

**Post-merge.** `.worktrees/d59-participant-mode` removed; branch `feature/d59-participant-mode`
deleted; `.worktrees/chore-d59` (branch `chore/d59`) created; **cleanup-D59 opened**.

---

## cleanup-D59 acceptance and merge record (architect, cleanup Round 126)

**Auditor verdict.** `AUDIT_REPORT.md` Round 126 (`Gate: cleanup-D59`), audited commit
`53a1bcc78e6084f39f3d4efb54e62dcabbe01103`, branch tip
`191345f6faf612ab1b1ac0f563fec61d65611e4d` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Benchmark: neutral — no re-stamp`, `Blockers: none`,
`Required remediation: none`. Single audit round.

**Cleanup scope.** Docs-only, benchmark-neutral (`73027d9`, `53a1bcc`): `TECH_DEBT.md`
(+**TD-124**..**TD-134** candidates, D59-shifted line refs, last-review note) and
`CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`, `Waiver: none`), plus
`AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `scenarios/**`,
`automation/**`, `tools/**`, `Makefile`, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md`
change; the approval queue was unavailable (sandbox `EPERM`), so no deletion/refactor was applied
and every candidate stays `candidate`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxz3prhk-0316` (`--gate cleanup-D59`),
approved by **human** under the **standing owner delegation of 2026-12-21 (all three roadmaps +
each cleanup)**, bound to `chore/d59@191345f6faf612ab1b1ac0f563fec61d65611e4d`;
`merge-gate.sh --require-human-approval chore/d59` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `751a7519587bd0376fe359e3a971925a1c18a840`
(`--no-ff` of `chore/d59` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d59^{tree}
# trees identical (checked at merge)
$ git diff --name-only 53a1bcc..751a751
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `f216277..751a751`.

**Post-merge.** `.worktrees/chore-d59` removed; branch `chore/d59` deleted; D59 and cleanup-D59
archived (housekeeping, this commit); **D60 opened**.

---

---

# D60 (active) — World geometry adapter (optional, last integration-roadmap gate) (promotes D6)

**Owner direction (2026-12-21):** geometry belongs to the host, not to the kernel — the core stays
**coordinate-free**; a 3D adapter may map locations to coordinates and carry positions privately.
**Recorded default adopted at promotion:** adapter-owned coordinate mapping, optional
`target_position` **only when a host supplies it**, no line-of-sight in D60.

**Decisions (architect, 2026-12-22 at promotion — answers to the D6 open questions):**

- **D60-D1 — geometry is adapter-owned and never core.** The adapter owns the mapping
  `Location.key ⇄ coordinates`. Coordinates live only in adapter-private state and in the open
  mapping seams that already exist (`WorldCommand.payload`, `Observation.meta`,
  `WorldSnapshot.locations[*]`). No `domain/`, `graph/cypher/**`, prompt, validator or `TickReport`
  field gains geometry; `TickReport.deterministic_digest()` never sees a coordinate.
- **D60-D2 — no coordinate field on `MoveTo`/`AgentDecision`; `target_position` is an adapter-side
  optional payload key.** The survey proved that adding an optional field to `MoveTo` would move
  `action_schema_sha256` (`prompt_manifest.py` hashes `AgentDecision.model_json_schema()`) → the
  cross-cutting rule would force a fresh recorded provider pair, and because pydantic serialises
  defaults the field would change `payload_hash` → `idempotency_key` → the **digest** of every
  future `MOVE_TO` tick at default. D60 therefore keeps the schema untouched. A host that needs
  points maps the existing `MOVE` `WorldCommand` (`target_id = l:<location>`) and may accept an
  optional `target_position` key in `WorldCommand.payload` — **only when the host supplies it**, with
  the reference adapters tolerating unknown payload keys (they already do, `scripted.py:218-224`).
  The contract is documented in `docs/engineering/API.md`; the model-side schema variant is
  **parked** (a future gate that wants the model to emit a point needs the prompt/schema change +
  provider pair, and is out of scope here).
- **D60-D3 — who owns pathing, and the reconciliation rule.** The **graph owns topology and time**
  (`find_route` over `CONNECTS`, `travel_ticks`, arrival ticks, in-transit isolation, 
  `E_LOCATION_UNREACHABLE`) — a coordinate never satisfies or bypasses a route check. The **adapter
  owns points in space** (how a location looks/traverses, distances, animation, per-move points).
  Reconciliation: **`Location.key` is authoritative; coordinates are adapter-private ephemera** —
  never persisted, never a second source of truth, never rendered or digested. If a host's geometry
  disagrees with the route graph, the graph wins and the adapter handles it (documented rule).
- **D60-D4 — no line-of-sight / geometric perception in D60.** Perception stays co-location +
  witness (`T2_speak`/`T18_move`/`T19_arrive` witnesses, `ego_vis_*`). Line-of-sight, if a host ever
  needs it, is computed by the adapter and reported through `Observation.meta`/`visible_agents` — but
  `get_observations()` has **no engine consumer today** (survey fact), so wiring an adapter
  perception path is **out of scope and parked**. D60 states this plainly rather than pretending.
- **D60-D5 — one additive capability flag, default off, with a conformance check.** Add
  `AdapterCapabilities.supports_coordinates: bool = False` (frozen dataclass, defaults keep
  `ScriptedAdapter`/`NullAdapter`/`AdapterSkeleton` valid; not part of `TickReport`, so no digest or
  prompt impact) and have the D54 conformance kit assert it (default `False` stays valid;
  `True` requires the adapter to expose its coordinate mapping per the documented contract). A
  reference demonstration adapter (or a test adapter) maps `Location.key ⇄ (x,y,z)` and handles
  `MOVE` against its own points; **the core neither sees nor stores a coordinate** — proven by
  identical prompt and identical `deterministic_digest()` with and without the coordinate adapter.
- **D60-D6 — default-preserving, manifest-neutral.** No prompt/schema change at default: manifest
  pair identical → `mock_restamp`, mock summaries re-stamped at the implementation commit (only
  `commit`/`wall_s` move). Coordinates in an adapter's own state never move a digest. Checked-in
  historical traces that already fail `socius replay` (survey observation) are **not** touched.

## Where this gate starts (read from the tree 2026-12-22, `main` @ `751a751`, D60 read-only survey)

- **No geometry exists anywhere**: no `x/y/z`/`position`/`coord*` field in `src/`, `migrations/`,
  `graph/cypher/**`, `world/`, `scenarios/`, `benchmarks/harness/**` or tests; movement is
  **location + ticks** — `Location` nodes, `CONNECTS {travel_ticks}` (`domain/ontology.py:165-278`),
  `find_route` (`:224-249`), `MoveTo.target_location_id` (`domain/actions.py:51-53`), validator
  `E_LOCATION_UNREACHABLE`/`E_ALREADY_THERE` (`orchestrator/validators.py:655-682`), in-transit
  refusal (`:583-598`), `T18_move`/`T19_arrive`, arrival pass (`tick_engine.py:1322-1425`).
- **The extension point already exists**: `WorldCommand.payload: Mapping[str, Any]`
  (`simulation/adapter.py:65-76`), `Observation.meta` (`:52-62`), `WorldSnapshot`
  (`:78-85`); `ActionType` is a closed literal incl. `"MOVE"` (`:46-48`); reference adapters ignore
  unknown payload keys (`simulation/scripted.py:212-224`); `WorldCommand` is not digested
  (`TickReport` digests `DispatchCommand.action` — `domain/decision.py:288-301,481`).
- **`AdapterCapabilities` is a frozen dataclass with no extension slot** (`adapter.py:87-95`:
  `supports_partial_observation`, `supports_external_events`, `supports_world_snapshot`,
  `supports_rollback`, `supports_async_apply`, `deterministic_ordering`, `max_agents`,
  `protocol_version`); `validate_adapter` only checks `protocol_version`
  (`api/adapter_loading.py:195-201`); only `supports_world_snapshot` is consumed
  (`tick_engine.py:2006-2007`); the conformance kit checks capabilities (`testing/conformance.py:268-281`).
- **`get_observations()` has no engine consumer**: `TickEngine` touches the adapter only at
  `drain_external_events` (`tick_engine.py:407`), `apply_actions` (`:722`), `on_tick_end` (`:733`),
  `get_world_snapshot` (`:2010`); `get_observations` is exposed on the API (`api/engine.py:178-181`)
  and exercised by the conformance kit (`testing/conformance.py:137`) only.
- **Why not a `MoveTo` field**: `tools/prompt_manifest.py:469` hashes
  `AgentDecision.model_json_schema(mode="validation")` → `action_schema_sha256`; a schema change
  yields `pair_required` (`tests/unit/test_prompt_manifest.py:231-253`); pydantic serialises
  defaults (`"duration_ticks":1` appears in checked-in traces), so `payload_hash` →
  `idempotency_key` (`orchestrator/executor.py:70-78`) → `TickReport.commands` → digest would move
  for every future `MOVE_TO` tick at default.
- **Guards that already keep the core coordinate-free**: `graph/writer.py:638-681` whitelists move
  params and drops extras before the graph; `context_builder.py:173-183` renders exits as
  `Location.key + travel_ticks`; `WorldFixture` is `extra="forbid"` (`domain/ontology.py:149-162`)
  so a coordinate field in a fixture is a load-time reject today.
- Pins to keep green: `tests/unit/test_d49_movement.py` (`:115-145,156-182,291-305,526-627`),
  `tests/integration/test_d49_movement.py` (`:173,197,379,443,475,527`),
  `tests/unit/test_d48_world_effects.py:473-489`, `tests/unit/test_d53_api_adapters.py:96-270`,
  `tests/contract/test_adapter_contract.py:36-70`, `tests/unit/test_d54_testing_kit.py`,
  `tests/unit/test_scripted_adapter.py`, `tests/unit/test_d54_recorded_ingress.py:379-381` (frozen
  digest), `tests/e2e/test_determinism.py:27-37`,
  `tests/unit/test_prompt_manifest.py:72-114,231-253`, `tests/unit/test_replay_view.py`,
  `tests/unit/test_ontology.py`, `tests/unit/test_predicates.py`,
  `tests/unit/test_envelope_normalisation.py` (`extra="forbid"`).

## D60-T1. Adapter contract + capability + conformance

- `docs/engineering/API.md` gains a "Coordinates and geometry (D60)" contract section: the mapping
  `Location.key ⇄ coordinates` is adapter-owned; a host maps `MOVE` (`target_id = l:<location>`) and
  may accept an optional `target_position` key in `WorldCommand.payload` when it supplies one;
  `Location.key` is authoritative; coordinates are never persisted/rendered/digested; pathing/time
  stay with the graph; no line-of-sight in D60.
- `AdapterCapabilities.supports_coordinates: bool = False` (additive, default off) with the
  conformance kit asserting the default stays valid and a `True` adapter follows the contract;
  `AdapterSkeleton` and reference adapters unchanged (default `False`).

## D60-T2. Reference demonstration + core-purity proofs

- A reference/test adapter that maps `Location.key ⇄ (x,y,z)` and handles `MOVE` against its own
  points (including an optional host-supplied `target_position` in the payload) — a mock/deterministic
  run proves: identical prompt and **identical `deterministic_digest()`** with and without the
  coordinate adapter, no coordinate in `TickReport`/trace/graph (`WorldFixture` stays
  `extra="forbid"`), unknown payload keys tolerated, route/arrival/in-transit behaviour unchanged.
- Tests: capability default `False`; conformance on a coordinate adapter; digest/prompt parity
  (core purity); a host-supplied payload key does not alter validation or the digest; a
  `MOVE_TO` to an unreachable location is still refused (coordinates cannot bypass the graph).

## D60-T3. Recorded D6 answers + honest limits

- The contract above (D1–D4 answers) is recorded in `AUDIT_ANSWERS.md` and `API.md`; the honest
  limits are stated: no model-emitted `target_position` (schema/pair rule), no line-of-sight, no
  geometric validation, `get_observations()` still unconsumed by the engine (parked), historical
  traces untouched.

## D60-T4. Evidence, manifest, suites

- Manifest pair identical (`benchmarks/results/external/ab-d60-manifests/{base,new}.json`,
  eligibility → `mock_restamp`), mock summaries re-stamped at the implementation commit
  (`dirty=false`, only `commit`/`wall_s` moved); ruff/mypy/suites/`make audit` 0 fail/scope OK; the
  pins above stay green.

## Evidence format for this gate

`AUDIT_ANSWERS.md` answers, each with **claim + `file:line` + test name + command + output**:
- **A1** adapter contract + `supports_coordinates` capability (default `False`, conformance,
  skeleton/reference adapters unchanged);
- **A2** reference coordinate adapter + core-purity proofs (identical digest and prompt with/without
  coordinates; nothing persisted/rendered; fixture schema still `extra="forbid"`);
- **A3** host-supplied optional `target_position` payload key tolerated and inert to validation/digest
  (and an unreachable `MOVE_TO` still refused);
- **A4** D6 answers recorded (pathing ownership, reconciliation rule, missing-coordinate behaviour,
  units/precision, LOS parked, model-schema variant parked);
- **A5** default-preserving manifest pair + `mock_restamp` + re-stamp diff;
- **A6** no-regression suite output + pins;
- **A7** honest reading (what D60 is and is not: no core geometry, no LOS, no model-emitted
  coordinates, no perception wiring);
- **A8** scope boundary (`check-role-scope.sh`, no D61+ scope, no new deps);
- **A9** digest/back-compat (existing pins unchanged; what moved and why);
- **A10** tech-debt observations (not fixed in-gate).

## Out of scope

Adding coordinates to `domain/**`, `MoveTo`, `AgentDecision`, prompts, `TickReport` or the digest;
model-emitted `target_position` (needs a prompt/schema change + provider pair — parked); line-of-sight
or any geometric perception; wiring `get_observations()` into the engine (parked); a 3D/physics
engine, rendering, mesh/collision; changing route/travel-time semantics; editing historical traces;
D61+ queue items; new transports.

## Definition of done

A1–A10 hold; the coordinate mapping is documented as adapter-owned and the core stays provably
coordinate-free (identical prompt and digest with a coordinate adapter); one additive default-off
capability flag with a conformance check; a host-supplied optional `target_position` payload key is
tolerated and inert; the D6 open questions are answered in the contract and the honest limits stated;
manifest identical (`mock_restamp`) and suites green; `make audit` 0 fail; the auditor's PASS is the
only thing that closes D60 — and with it the **integration roadmap**.

---

## D60 acceptance and merge record (architect, Round 127) — **integration roadmap complete**

**Auditor verdict.** `AUDIT_REPORT.md` Round 127 (`Gate: D60`), audited commit
`c2e1845522fa96ee13e578ce06b0f5da2229559b`, branch tip
`bcb0ac7bf874622d49f4fca5f2db021cd536b039` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`, `Required remediation: none`.

**What shipped.** Integration roadmap #8 (promotes D6) — optional, adapter-owned, no kernel change:
- **T1 / D1–D3 contract + capability** — `docs/engineering/API.md` "Coordinates and geometry (D60)":
  the adapter owns `Location.key ⇄ coordinates`; `Location.key` is authoritative and coordinates are
  adapter-private ephemera (never persisted, rendered or digested); the graph keeps topology/time;
  `AdapterCapabilities.supports_coordinates: bool = False` additive and default-off, asserted by the
  D54 conformance kit (`testing/conformance.py`).
- **T2 reference adapter + purity proofs** — `simulation/coordinates.py` (deterministic reference
  coordinate adapter/mapping) plus tests proving **identical prompt and identical
  `deterministic_digest()`** with and without coordinates, no coordinate in `TickReport`/trace/graph,
  fixture schema still `extra="forbid"`, host-supplied optional `target_position` payload key
  tolerated and inert to validation/digest, and an unreachable `MOVE_TO` still refused (a coordinate
  cannot bypass the route graph).
- **T3 / D4 honest limits stated** — no model-emitted `target_position` (a `MoveTo` field would move
  `action_schema_sha256` → provider pair, and pydantic default serialisation would change
  `payload_hash` → `idempotency_key` → the `MOVE_TO` digest at default); no line-of-sight /
  geometric perception (perception stays co-location + witness); `get_observations()` remains
  unconsumed by the engine; historical traces that already fail replay untouched.
- **T4 manifest + suites** — manifest pair identical (`ab-d60-manifests`, `mock_restamp`), mock
  re-stamped at `509417e` (`dirty=false`, only `commit`/`wall_s` moved).

**Checks (auditor round).** ruff check/format clean (272 files); `mypy --strict` clean (97 files);
unit/contract/e2e **1348 passed**; integration+concurrency **199 passed**; `make audit` 0 fail
(worktree 1 documented DOCX-mtime WARN; `main` 0 warn); scope OK.

**Human approval.** `approvals.mjs merge-approve` record `M-mxz50ueh-c80b`, `--by human`, note:
standing owner delegation 2026-12-21 (all three roadmaps + each cleanup); D60 Round 127 PASS.
`merge-gate.sh --require-human-approval feature/d60-world-geometry` → `OK`.

**Merge record (no post-merge audit).** Merge commit `71ed5ede01bf7e8a5891a873da3afeddf317d219`
(`--no-ff` of `feature/d60-world-geometry` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d60-world-geometry^{tree}
# trees identical (checked at merge)
$ git diff --name-only c2e1845..71ed5ed
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `5024194..71ed5ed`.

**Post-merge.** `.worktrees/d60-world-geometry` removed; branch `feature/d60-world-geometry` deleted;
`.worktrees/chore-d60` (branch `chore/d60`) created; **cleanup-D60 opened**. With D60 merged the
**integration roadmap (D53 → D60) is complete**; the next queued work is the post-roadmap queue
(D61 → D64 → D68 → D69 → D67, D66 a pointer) under the 2026-12-21 standing delegation.

---

## cleanup-D60 acceptance and merge record (architect, cleanup Round 128)

**Auditor verdict.** `AUDIT_REPORT.md` Round 128 (`Gate: cleanup-D60`), audited commit
`6a8c441527948aa32faf9c0876834b6710435e09`, branch tip
`005f8918d056b88adfbd93eb16d5c7f120dfa4cd` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Benchmark: neutral — no re-stamp`, `Blockers: none`,
`Required remediation: none`. Single audit round.

**Cleanup scope.** Docs-only, benchmark-neutral (`68f0199`, `6a8c441`): `TECH_DEBT.md`
(+**TD-135**..**TD-138** candidates, D60-shifted TD-088 refresh) and `CLEANUP_ANSWERS.md`
(`Verdict: READY`, `Benchmark: neutral`, `Waiver: none`), plus `AUDIT_REPORT.md`. No `src/**`,
`tests/**`, `benchmarks/**`, `world/**`, `scenarios/**`, `automation/**`, `tools/**`, `Makefile`,
thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md` change; the approval queue was unavailable
(sandbox `EPERM`), so no deletion/refactor was applied and every candidate stays `candidate`.

**Human approval.** `approvals.mjs merge-approve` record `M-mxz58879-1735` (`--gate cleanup-D60`),
approved by **human** under the **standing owner delegation of 2026-12-21 (all three roadmaps +
each cleanup)**, bound to `chore/d60@005f8918d056b88adfbd93eb16d5c7f120dfa4cd`;
`merge-gate.sh --require-human-approval chore/d60` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `db22a3ff154ea1ac7a2e6f661423cae2314a6485`
(`--no-ff` of `chore/d60` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d60^{tree}
# trees identical (checked at merge)
$ git diff --name-only 6a8c441..db22a3f
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `0e3519e..db22a3f`.

**Post-merge.** `.worktrees/chore-d60` removed; branch `chore/d60` deleted; D60 and cleanup-D60
archived (housekeeping, this commit); **integration roadmap (D53 → D60) complete**; **D61 opened**
(post-roadmap queue item #1).

---

---

# D61 (active) — Tech-debt wave + cleanup-inside-the-gate policy (post-roadmap queue #1)

**Purpose:** write down and enforce the policy that lets a feature gate neutral-clean dead code
inline (bounded, declared, revert-tested), land the verified tech-debt wave, and add the universal
**feature-activation evidence** sentence folded from the proposal's D65. **The verified list at
promotion is below — two of the BACKLOG's named TDs (TD-009, TD-035) were already resolved by
earlier gates.**

**Decisions (architect, 2026-12-22 at promotion — verified against the tree @ `db22a3f`):**

- **D61-D1 — cleanup-inside-the-gate allowance (policy + machine check).** A feature gate may
  declare `CleanupAllowance:` in its `TASKS.md` header: the implementer may then neutral-clean
  **only files the gate already touches**, **deletions/dedupe/rename only** (no added executable
  lines), **≤ 40 changed lines**, declared before the gate opens. `automation/workflow/check-role-scope.sh`
  enforces it on the implementer delta (path ∩ gate-touched files, deletion-only, ≤ 40 lines — fail
  otherwise); `automation/tests/test-workflow.sh` gains pass/fail cases (declared clean passes;
  undeclared path fails; a `+` executable line fails; >40 lines fails). `docs/engineering/WORKFLOW.md`
  states the rule under "Benchmark-neutral cleanup" and cross-references "Cleaner rules"; **each
  deletion carries a revert test in the gate's suite** (an evidence rule the auditor checks, not
  diff-checkable). **Who flips the TD rows:** the implementer stays hard-denied `TECH_DEBT.md` (the
  scope guard enforces main's copy), so the **cleanup-D61 cleaner** flips the resolved rows from the
  implementer's `AUDIT_ANSWERS.md` evidence (row id → commit → revert test); the feature gate does
  the deletions and the evidence, the cleanup gate writes the register.
- **D61-D2 — the verified TD wave.** Landed at promotion (TB = `TECH_DEBT.md`; every row keeps its
  ID — no deletions, so archive citations stay valid; statuses flip to `done`/`rejected` with
  evidence):
  - **already `done`, no work:** TD-009 (D70), TD-035 (D54 deterministic ingress ids/ordering
    already implemented and pinned).
  - **delete (verified dead code, ≤3 lines each):** TD-031 (`synthesizer.py:514-515`), TD-033
    (`gatekeeper.py:359`), TD-037 (`validators.py:81-86`), TD-038 (`synthesizer.py:686`), TD-047
    (`writer.py:789` unused `task_id` binding), TD-051 (`tick_engine.py:1652-1653`), TD-053
    (`synthesizer.py:417-418`); plus the 8 dead-**test** items TD-041, TD-042, TD-050, TD-070,
    TD-085, TD-098, TD-104, TD-135.
  - **architect decisions on the four decision rows:** **TD-034** — delete
    `ContextBuilder._authorised` (test-only caller; replace the direct pin with a public-path
    equivalent or drop it with the reason recorded). **TD-043** — delete
    `GraphRepository.neighbours_s2` and its registry-test entry (dead read query). **TD-014** —
    delete `ScriptedAdapter.world_fixture_payload` (dead; fix docstring references) unless a test
    uses it as an oracle, in which case keep it, fix the docstring and mark the row `rejected` with
    the reason. **TD-015** — delete the write-only `_seed`/`_event_cursor` fields of
    `ScriptedAdapter`.
  - **register-only (no code):** TD-040, TD-052, TD-054 → status `**rejected** — documented
    two-layer hardening (intentional duplication; a shared helper crosses the S2/writer boundary)`
    with cross-references.
  - **deferred:** **TD-008** (the `pytest` dev-dependency bump) — explicitly deferred to **D69**
    (dependency work is not cleanup work).
  - **TD-010:** fix the non-conforming status cell; the DOCX half is TD-010b (D3).
- **D61-D3 — TD-010b: DOCX freshness by content hash, not mtime.** Replace the mtime comparison in
  `tools/audit_repo.py:134-146` with a sha256 digest of `tools/pages_to_docx.py` + `docs/thesis/ch*.md`
  recorded in `docs/thesis/DOCX_NOTES.md`; WARN (same severity) when the recorded digest is missing
  or stale; add the missing unit test for the checker on a tmp tree (same content + different mtime
  → no WARN; changed content → WARN). No DOCX rebuild in this gate.
- **D61-D4 — TD-044: the machine-checked inline-Cypher exception list.** Widen the existing AST scan
  (`tests/unit/test_d37_graph_units.py:52-63`, today only `repository.py`/`writer.py`) to all of
  `src/socius_engine/**/*.py` with an explicit allow-list of the verified 27 literals: `graph/migrations.py`
  2, `graph/maintenance.py` 2, `graph/seed.py` 18, `orchestrator/conflict_suite.py` 5 (each with a
  one-line reason); the test fails when a file exceeds its allowance or a new file adds inline
  Cypher. Fix the stale `:109` → `:119` reference in the TD-044 row. Migrating the 27 queries to
  `cypher/**` templates is **out of scope** (a behaviour-risky refactor, not a policy gate).
- **D61-D5 — feature-activation evidence policy (folded from the proposal's D65).** One sentence in
  `docs/engineering/WORKFLOW.md` "Evidence format" (mirrored in the `TASKS.md` header evidence
  sentence): *"Every gate's evidence states whether the gate's own feature actually fired in the
  recorded sample, as a count; a zero is recorded as a negative result, not a caveat."* The V6
  provider-run section stays the manifest-pair specialisation.
- **D61-D6 — no new runtime behaviour, no prompt change.** D61 ships deletions, policy, tooling and
  tests only: **the D61 feature-activation count is 0 — recorded as a negative result** per the new
  policy; manifest pair identical → `mock_restamp` only if the audit's stamp rule requires it (the
  deletions are neutral under `_benchmark_neutral`; if no re-stamp is required, record that with the
  audit evidence instead of a cosmetic re-stamp).

## Where this gate starts (read from the tree 2026-12-22, `main` @ `db22a3f`, D61 survey)

- `TECH_DEBT.md` (1197 lines): **132 rows — 110 `candidate`, 18 `done`, 3 `rejected`, 1
  non-conforming (TD-010)**; rows are retained and status-flipped when resolved (precedent TD-001/002/
  005/009), so "delete a TD" means *apply the change and flip the Status cell*. The BACKLOG list
  shrinks: TD-009 and TD-035 are `done`; 11 named rows are open and their cited lines re-verified.
- **Cleanup policy today**: `WORKFLOW.md:383-401` ("Benchmark-neutral cleanup"), `:713-725` ("Cleaner
  rules"), `:189-196` decision classes; `check-role-scope.sh:44-114` is **path-only** (implementer
  denied `TECH_DEBT.md`/`TASKS.md`/`BACKLOG.md`/`AUDIT_REPORT.md`/`README.md`/`*.docx`; benchmark
  artefacts allowed only when declared in `ImplementerWrite`); **no line-count / gate-touched /
  deletion-only check exists**; `automation/tests/test-workflow.sh:243-292,715-733` is the only test
  of the guard; `prepare-worktree-sandbox.py:118-125` reads `ImplementerWrite` only.
- **TD-044**: registry `graph/queries.py` + `cypher/{read,write,checks}`; guard covers only two files
  (`tests/unit/test_d37_graph_units.py:52-63`); **27 inline literals** in `graph/migrations.py:62,93`,
  `graph/maintenance.py:20,27`, `graph/seed.py:184-459` (18), `orchestrator/conflict_suite.py:93,103,
  119,148,201` (5; TD row's `:109` is stale).
- **TD-010b**: `tools/audit_repo.py:134-146` compares mtimes only (`WARN "DOCX is older than its
  sources"`); `docs/thesis/DOCX_NOTES.md` exists as the natural digest host; **no unit test covers
  `tools/audit_repo.py`**.
- **Activation evidence**: `WORKFLOW.md:759-765` (V6) mentions `--activation-count` only for the
  manifest-pair vote; the universal "Evidence format" (`:783-795`) and `TASKS.md:5` have no activation
  clause; practice exists only in merge records ("`improv_commits=0` (negative activation, stated)").
- Pins to touch knowingly: `tests/unit/test_queries.py:20` (TD-043 removal), `tests/unit/test_context_builder.py:351`
  (TD-034 removal), `tests/unit/test_d37_graph_units.py` (TD-044 allow-list), plus the suites.

## D61-T1. Cleanup-inside-the-gate allowance: header field, guard, tests, prose

`CleanupAllowance:` parsed from the active gate header; `check-role-scope.sh` implementer branch
enforces declared-files ∩ gate-touched, deletion-only (dedupe/rename allowed, no added executable
lines), ≤ 40 changed lines; `automation/tests/test-workflow.sh` pass/fail cases; `WORKFLOW.md` prose
(+ "revert test" evidence rule + the cleaner-flips-the-TD-row rule). Note: the guard that runs at
gate check time is main's copy, so the new `CleanupAllowance` enforcement takes effect for gates
after D61 — D61 itself carries the header field and the implementation.

## D61-T2. The TD wave (verified list)

The 7 dead-code deletions + 8 dead-test deletions + the four architect decisions (TD-034, TD-043,
TD-014, TD-015) + the register-only TD-040/052/054 reclassification list + the TD-010 status fix
item + TD-008 deferred to D69, each with a revert test (an assertion that fails if the symbol
returns) and a row-by-row evidence table in `AUDIT_ANSWERS.md` (`TD id → commit → test`). **The
cleanup-D61 cleaner** applies those flips to `TECH_DEBT.md` (the implementer does not edit that
file); TD-009/TD-035 are noted as already done and need no flip.

## D61-T3. TD-010b content-hash DOCX freshness + its unit test

`tools/audit_repo.py` digest check against `docs/thesis/DOCX_NOTES.md`; deterministic tmp-tree tests
(mtime-only change → no WARN; content change → WARN; missing digest → WARN); commit the current
digest so `make audit` stays `0 fail, 0 warn`.

## D61-T4. TD-044 machine-checked exception list

Repo-wide AST inline-Cypher scan with the explicit allow-list (27 literals in 4 files, with reasons);
stale TD-044 ref fixed; test proves an over-allowance or a new offender fails.

## D61-T5. Activation-evidence policy sentence + evidence

`WORKFLOW.md` "Evidence format" + `TASKS.md` header sentence; D61's own activation count recorded as
0 (negative result); manifest pair identical → `mock_restamp` only if the stamp rule requires it;
ruff/mypy/suites/`make audit` 0 fail/scope OK.

## Evidence format for this gate

`AUDIT_ANSWERS.md` answers, each with **claim + `file:line` + test name + command + output**:
- **A1** allowance policy: header field, guard enforcement (pass/fail cases from `test-workflow.sh`),
  WORKFLOW prose, the cleaner-flips-the-TD-row rule, revert-test rule;
- **A2** TD wave: each deletion/decision with its revert test and a `TD id → commit → test` table
  for the cleanup-D61 cleaner to flip; TD-014 outcome recorded; TD-040/052/054 register-only list;
  TD-008 deferred; TD-009/TD-035 noted done;
- **A3** TD-010b: hash check + `DOCX_NOTES.md` digest + the new unit tests;
- **A4** TD-044: repo-wide scan + allow-list + negative test (new offender fails);
- **A5** activation-evidence policy sentence + D61's activation count 0 as a negative result;
- **A6** manifest/stamp status (identical pair; re-stamp only if required) + suites/lint/mypy/audit;
- **A7** honest reading (no new behaviour, no prompt change, what was NOT cleaned and why);
- **A8** scope boundary (`check-role-scope.sh`, no D62+ scope, no new deps);
- **A9** digest/back-compat (no pin moved except the two knowingly touched tests; rationale);
- **A10** tech-debt observations (not fixed in-gate).

## Out of scope

TD-008 dependency bump (deferred to D69); migrating the 27 inline Cypher literals to templates;
deduplicating TD-040/TD-052/TD-054 (register-only here); the remaining ~90 TD candidates (40
refactors + 29 behavioural/API/platform rows — triaged later); new runtime features; prompt/schema
changes; DOCX rebuild; D62+ queue items; new dependencies.

## Definition of done

A1–A10 hold; `CleanupAllowance:` is enforced by the guard and tested, documented in WORKFLOW; the
verified TD wave lands with revert tests and the cleanup-D61 cleaner flips the resolved TD rows
(TD-009/TD-035 noted done, TD-008 deferred); DOCX freshness is content-hashed with a test; the inline-Cypher
guard is repo-wide with an explicit allow-list; the activation-evidence sentence is in WORKFLOW and
the TASKS header and D61's own count is 0 (negative result); suites/lint/mypy/`make audit` are green;
the auditor's PASS is the only thing that closes D61.

---

## D61 acceptance and merge record (architect, Round 129)

**Auditor verdict.** `AUDIT_REPORT.md` Round 129 (`Gate: D61`), audited commit
`d82f7a2ef812f5ba9a187e5ef23c8e3ea9d6799b`, branch tip
`a0cddf3c338b79c29525ef64f6a036d558e9f942` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none` (two non-blocking follow-ups, both handled:
see below).

**What shipped.** Post-roadmap queue item #1:
- **T1 / D1 cleanup-inside-the-gate allowance** — `CleanupAllowance:` header field; `check-role-scope.sh`
  parses the comma-separated path list and enforces on the implementer delta (declared ∩
  gate-touched, deletions/dedupe/rename only, no added executable lines, ≤ 40 changed lines;
  undeclared deletion-only changes fail); `automation/tests/test-workflow.sh` gained the four
  required pass/fail cases (all green); `WORKFLOW.md` states the rule plus the revert-test evidence
  rule and the cleaner-flips-the-TD-row rule.
- **T2 / D2 the verified TD wave** — 7 dead-code deletions (TD-031, 033, 037, 038, 047, 051, 053)
  + 8 dead-test cleanups (TD-041, 042, 050, 070, 085, 098, 104, 135), each with a revert test in
  `tests/unit/test_d61_tech_debt.py`; architect decisions applied (TD-034 `_authorised` gone,
  TD-043 `neighbours_s2` + its cypher/registry entry gone, TD-014 `world_fixture_payload` gone,
  TD-015 write-only `_seed`/`_event_cursor` gone); only two added `src/` lines
  (`# type: ignore[return]`, `ctx = fresh` equivalent to the deleted always-true guard).
- **T3 / D3 TD-010b** — `tools/audit_repo.py` hashes `tools/pages_to_docx.py` + `docs/thesis/ch*.md`
  and compares against `DOCX_SOURCE_SHA256` in `docs/thesis/DOCX_NOTES.md`; WARN on missing/stale
  digest; **mtime comparison removed**; new `tests/unit/test_audit_repo.py` (4 tests). The DOCX WARN
  in fresh checkouts is gone (`make audit: 0 fail, 0 warn, 9 info`).
- **T4 / D4 TD-044** — repo-wide AST inline-Cypher scan with an explicit allow-list of the 27
  literals in 4 files (migrations 2, maintenance 2, seed 18, conflict_suite 5), each with a reason;
  negative tests fail on a new offender or an over-allowance.
- **T5 / D5 activation-evidence policy** — the sentence is in `WORKFLOW.md` "Evidence format" and
  (mirrored in this commit per the auditor's follow-up) in the `TASKS.md` header evidence sentence:
  *"Every gate's evidence states whether the gate's own feature actually fired in the recorded
  sample, as a count; a zero is recorded as a negative result, not a caveat."* **D61's own
  activation count is 0 — recorded as a negative result** (policy/tooling/deletions only).
- **Manifest** — identical (`ab-d61-manifests`, `mock_restamp`), mock re-stamped at `32706d3`
  (`dirty=false`, only `commit`/`wall_s` moved).

**Checks (auditor round).** ruff check/format clean (274 files); `mypy --strict` clean (97 files);
unit/contract/e2e **1378 passed**; integration+concurrency **199 passed**; workflow-script tests
green (`automation/tests/test-workflow.sh`); `make audit` 0 fail, 0 warn; scope OK.

**Auditor follow-ups (both closed).** (1) The architect mirrored the activation-evidence sentence
into the `TASKS.md` header and reconciled the stale `TECH_DEBT.md declarable` / `status flips`
wording in D61's A1/DoD — done in this commit. (2) The **cleanup-D61 cleaner** flips the resolved
TD rows from the `AUDIT_ANSWERS.md` A2 table (TD-031/033/037/038/047/051/053, TD-034/043/014/015,
TD-041/042/050/070/085/098/104/135), fixes TD-010's non-conforming status cell, marks TD-008
deferred to D69, notes TD-009/TD-035 already done, reclassifies TD-040/052/054 rejected (two-layer
hardening), and corrects TD-044's stale `:109 → :119` reference.

**Human approval.** `approvals.mjs merge-approve` record `M-mxz6ddsz-93e4`, `--by human`, note:
standing owner delegation 2026-12-21 (all three roadmaps + each cleanup); D61 Round 129 PASS.
`merge-gate.sh --require-human-approval feature/d61-tech-debt-wave` → `OK`.

**Merge record (no post-merge audit).** Merge commit `5f369caad01d40edb4fe93bdb4281f91ad752fa9`
(`--no-ff` of `feature/d61-tech-debt-wave` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d61-tech-debt-wave^{tree}
# trees identical (checked at merge)
$ git diff --name-only d82f7a2..5f369ca
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `2c3e47f..5f369ca`.

**Post-merge.** `.worktrees/d61-tech-debt-wave` removed; branch `feature/d61-tech-debt-wave` deleted;
`.worktrees/chore-d61` (branch `chore/d61`) created; **cleanup-D61 opened** (TD-register flips).

---

## cleanup-D61 acceptance and merge record (architect, cleanup Round 130)

**Auditor verdict.** `AUDIT_REPORT.md` Round 130 (`Gate: cleanup-D61`), audited commit
`a8cc4976002c69681982b2374aa56452530d1855`, branch tip
`51ec4890ed7fc6087c33ce7e3f39694032d53d8e` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Benchmark: neutral — no re-stamp`, `Blockers: none`.
Single audit round.

**Cleanup scope (the TD-register flip D61 deferred to the cleaner).** Docs-only, benchmark-neutral
(`d596293`, `a8cc497`): `TECH_DEBT.md` — **21 D61-resolved rows flipped to `done`** (TD-031/033/037/
038/047/051/053 the dead-code deletions; TD-034/043/014/015 the architect decisions; TD-041/042/050/
070/085/098/104/135 the dead-test cleanups), **TD-008 deferred to D69**, **TD-040/052/054 reclassified
`rejected` — documented two-layer hardening**, TD-010's non-conforming status cell fixed, TD-009/
TD-035 noted done, TD-044's stale `:109 → :119` reference corrected, plus **TD-139..TD-142** new
candidates; and `CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`). No `src/**`,
`tests/**`, `benchmarks/**`, `world/**`, `scenarios/**`, `automation/**`, `tools/**`, `Makefile`,
thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md` change.

**Human approval.** `approvals.mjs merge-approve` record `M-mxz6q9mv-b45d` (`--gate cleanup-D61`),
approved by **human** under the **standing owner delegation of 2026-12-21 (all three roadmaps + each
cleanup)**, bound to `chore/d61@51ec4890ed7fc6087c33ce7e3f39694032d53d8e`;
`merge-gate.sh --require-human-approval chore/d61` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `79b43eebdcd092b5e7893a958f0747c3d452c14c`
(`--no-ff` of `chore/d61` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d61^{tree}
# trees identical (checked at merge)
$ git diff --name-only a8cc497..79b43ee
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `0a2d276..79b43ee`.

**Post-merge.** `.worktrees/chore-d61` removed; branch `chore/d61` deleted; D61 and cleanup-D61
archived (housekeeping, this commit); **D71 opened** (run-quality roadmap #1, owner direction
2026-12-22).

---

---

# D71 (active) — Measurement truth + probe protocol v2 (run-quality roadmap #1)

**Owner direction (2026-12-22):** improve the next recorded provider runs — the run-quality roadmap
(D71 → D77) is recorded in [`BACKLOG.md`](../BACKLOG.md) § "Run-quality roadmap" and delegated to the
architect. **This gate fixes the instruments and records the baseline probe; it changes no prompt, no
fixture, no behaviour.** The rating of the recorded runs (D50–D56) and the independent surveyor
reference are summarised in the roadmap section.

**Decisions (architect, 2026-12-22 at promotion):**

- **D71-D1 — instruments first, add-only.** New keys in `benchmarks/harness/metrics.py` /
  `ab_external.py`; **no existing key, value or shape changes**:
  - **`id_leakage`** beside `engine_vocabulary` (`metrics.py:681-696`): a regex over the **verbatim**
    utterance text (not the normalised tokens) catching `agent_0011`, `agenta 0019`, `agenta_0019`,
    `loc_0003`, `item_0002`, `t_seed_debt`, `a:`/`l:`/`i:`/`t:` handles; the same scan over committed
    S2 summaries (`s2.committed[*].summary` — the recorded D56 reflection contains `loc_0000`).
    (Today's `leakage_ratio: 0.0` only matches 21 literal words — that number is a mis-report for
    the id-leakage question.)
  - **`answerhood` v2** (additive beside `answered_5/15`): `answered_any` (the current proximity
    rule), `answered_lexical` (content-token/bigram overlap between question and reply, stopword-
    stripped, the rule disclosed), `reply_was_question` count, the tick-distance distribution, and
    `questions_in_horizon_window` (questions in the final `window` ticks — structurally
    unanswerable — disclosed rather than silently denominated).
  - **`dialogue` sample honesty**: a **harness-only** read query
    `graph/cypher/read/recent_events_targets.cypher` (do **not** touch `recent_events.cypher` — it is
    on the S1 prompt path) so `target` is populated; add a `sample_selection` descriptor
    (`kind_filter`/mixed, `window`, `limit_per_agent`, `cap`, `order`), a per-row `event_key` and
    `in_degeneracy_corpus`; keep the mixed horizon slice but label it honestly and (optionally) add a
    speech-only list.
  - **`society.fairness`** (a new sibling block — **not** inside `speech`, whose dict is pinned):
    `agents_silent` (roster minus speakers), `speech_share_max/min`, `speech_entropy_normalised`.
    The roster arrives via `scenario_effects` (a `scenario_roster` helper; no new function
    parameters); without a roster the block is honestly `None`/empty.
  - **`evaluation` extras**: `threads_with_a_commit`, `thread_span_ratio` (span / run length),
    `claims_with_matching_closure`, `claims_with_failed_transition` (message-level honesty against
    `task_transitions`), `name_match_ratio` / `unresolvable_address_ratio` (vocative vs target
    roster name; the stem-prefix rule disclosed, e.g. first 4 chars, Polish vocative tolerated), and
    `distinct_first_content_token_ratio` beside the opener ratio (skip a leading vocative).
- **D71-D2 — `--system2-every` + S2 counters.** Add the flag to `ab_external.py` (default 10), pass
  it to `MemorySynthesizer(every_n_ticks=…)`, echo it in the summary; record `s2.calls` /
  `s2.skipped` (the D56 summary cannot tell a skipped S2 call from a committed one).
- **D71-D3 — matrix aggregate plumbing.** Extend `_EVALUATION_METRIC_KEYS` / `_METRICS_METRIC_KEYS`
  / pooled counts so the new keys pool across arms; add `answerhood` / `fairness` aggregation
  (counts summed, ratios recomputed; a pooled `silent_agents` count). Keep the honest `None`
  handling for summaries that predate a key.
- **D71-D4 — recorded probe at protocol v2 (measurement gate).** One recorded 20-agent probe:
  **2 seeds (42, 43)**, **40 ticks (2 world-days)** via `--matrix` (the CLI has no `--seeds` list),
  `--batch-size 16` (repo default, not 4), `--pause 0`, `--system2-every 5`, `--workers 2` **with two
  pre-provisioned per-arm databases** (nothing in-repo creates a database — provision them on the
  host; if that is not possible, run serial with the reason recorded per V6) and a declared budget
  of **≤ 2.6 M tokens per arm (≤ 5.2 M total)** with the stop rule and honest
  `budget_ok`/`incomplete`; report `batch_size`, rounds, per-round latency and TTFT. The recorded
  summary/matrix goes under `benchmarks/results/external/d71-scale-probe/`.
- **D71-D5 — no prompt change, no thresholds.** D71 moves no prompt/fixture/schema — the manifest
  pair is identical (`mock_restamp`); the recorded probe is the exercise of a measurement gate (V6
  rule 3), not a prompt pair. No quality threshold is attached to any number; the **feature-activation
  count** for this gate is the number of new metric keys populated in the recorded probe (a count,
  not an adjective), and any key that stays zero/None is recorded as a negative result.

## Where this gate starts (read from the tree 2026-12-22, `main` @ `79b43ee`, surveyor reference)

- `metrics.py:149-171` `ENGINE_VOCABULARY` is a 21-literal frozenset matched by exact token equality
  (`:658-659`); the only `re.compile` in the module is `_POINTER_RE` (`:235`) — `agent_0011`,
  `agenta 0019`, `agenta_0019`, `loc_*`, `item_*`, `t_*` are invisible; `leakage_ratio: 0.0` in both
  D56 summaries is correct for its own definition and measures nothing about ids.
- `answerhood_from_reports` (`metrics.py:904-981`): a **"reply"** is the first committed `SPEAK_TO`
  with `candidate.speaker == question.addressee ∧ candidate.addressee == question.speaker ∧
  question.tick < candidate.tick <= question.tick + window` (`:924-944`) — no lexical or topic test,
  no check that the reply is not itself a question; the question predicate (`:894-901`) fires on `?`
  or a token in `QUESTION_TOKENS` (`:196-215`). Verified mis-counts: a statement containing `gdzie`
  logged as an unanswered question (D56 s42 `unanswered_examples[4]`), a question counted as an
  answer (diag trace tick 11), and last-tick questions unanswerable by construction (8 of 13 in the
  12-tick diag run).
- The summary `dialogue` sample is built from **graph events** (`ab_external.py:762-779` →
  `repo.recent_events` → `recent_events.cypher`), takes the 12 highest-tick rows (`[-12:]`),
  mixes kinds (`dialogue/movement/task_update/observation/reflection`) and never fills `target`
  (`recent_events.cypher` does not select a target; Event nodes have no `target_key` property — the
  target is a `PARTICIPATED_IN {role:'listener'}` edge).
- `society_from_reports` (`metrics.py:1987-2135`) has no roster and no `agents_silent`; the roster
  is available in `ab_external.py` (`roster = [agent.key for agent in fixture.agents]` ~`:611`,
  fixture path already passed to `_summary_metrics`); `scenario_effects` already reads
  `world["agents"]`.
- `--system2-every` does not exist in `ab_external.py` (argparse ~`:2445-2545`); `every_n_ticks=10`
  is hardcoded (~`:696`); matrix spec keys are `{arm,out,s2,planner,seed,ticks,context_tokens,database}`
  (~`:848-851`); `arm_database()` derives `f"{base}__{slug}"` and `_matrix_entries` refuses two arms
  sharing a DB when `workers > 1` (~`:1032-1036`); D56's spec pinned `"database": "neo4j"` for both
  arms, legal only at `workers == 1`.
- Pins to respect: `tests/unit/test_ab_metrics.py:752-809` asserts the whole `degeneracy` dict equality
  (extend with the new keys); `tests/unit/test_d56_society_metrics.py:268,398` assert `society["speech"]`
  equality (put fairness in a sibling block); `test_ab_external.py:1614-1720` uses `<=` (new summary
  keys safe); `tests/unit/test_d56_ab_scale.py:303` lists the flags.

## D71-T1. The instrument fixes (D71-D1)

`id_leakage`, `answerhood` v2, `dialogue` sample honesty + the harness-only target query,
`society.fairness`, the `evaluation` extras, `distinct_first_content_token_ratio`; the roster via
`scenario_effects`; new unit tests on synthetic reports (leakage catches `agent_0011`/`agenta 0019`
and not `tick`; answerhood lexical vs any on a synthetic Q/A pair + horizon disclosure; fairness
with a 20-key roster; thread-commit; address validity; opener ratio).

## D71-T2. `--system2-every` + S2 counters + matrix pooling (D71-D2/D3)

The flag + summary echo + `s2.calls`/`s2.skipped`; the aggregate plumbing for the new keys.

## D71-T3. Recorded probe at protocol v2 (D71-D4)

The matrix spec + command + declared budget; the committed summary/matrix under
`benchmarks/results/external/d71-scale-probe/`; the evidence reports budget used vs declared,
`batch_size`, rounds/per-round latency, TTFT, and the new quality block with honest zeros/None.

## D71-T4. Evidence, manifest, suites

Manifest pair identical (`benchmarks/results/external/ab-d71-manifests/`, `mock_restamp`), mock
re-stamp only if the audit's stamp rule requires it; ruff/mypy/suites/`make audit` 0 fail/scope OK.

## Evidence format for this gate

`AUDIT_ANSWERS.md` answers, each with **claim + `file:line` + test name + command + output**:
- **A1** `id_leakage` (regex, verbatim text, S2 summaries) + the D56-in-data check (it flags the
  recorded `agenta 0019` / `agent_0011`);
- **A2** `answerhood` v2 keys + synthetic tests + the horizon disclosure;
- **A3** `dialogue` sample honesty + harness-only target query + `sample_selection` (and that
  `recent_events.cypher` was not touched);
- **A4** `society.fairness` + `evaluation` extras + roster via `scenario_effects` + the undocumented or
  implicit cases (`None` for bench without a roster);
- **A5** `--system2-every` + S2 counters + matrix pooling;
- **A6** the recorded probe: command, budget used vs declared, `budget_ok`/`incomplete`, results,
  rounds/latency/TTFT, the new quality block, the **activation count** (new keys populated) and the
  negative results;
- **A7** honest reading (what the new metrics do and do not measure; no thresholds; the baseline
  numbers are a baseline, not a verdict);
- **A8** scope boundary (`check-role-scope.sh`, no D72+ scope, no new deps);
- **A9** digest/back-compat (no digest change; `recent_events.cypher` untouched; existing keys
  unchanged — the two pinned shapes extended, not weakened);
- **A10** tech-debt observations (not fixed in-gate).

## Out of scope

Any prompt/fixture/schema change (D73–D76 own those); the manifest-gap gate (D72); the behaviour
changes (D73 identity/naming, D74 questions, D75 staggered activation, D76 S2 contract); changing
the existing metric definitions or keys; changing `recent_events.cypher`; new dependencies; a
provider pair for prompts (manifest-neutral); thresholds on any quality number.

## Definition of done

A1–A10 hold; every instrument hole above is fixed add-only and tested; `--system2-every` and the S2
counters exist; the matrix aggregate pools the new keys; a recorded 40-tick 2-seed 20-agent probe at
protocol v2 (`--batch-size 16`, `--pause 0`, `--system2-every 5`, `--workers 2` with two per-arm DBs
or serial with the recorded reason, budget ≤ 2.6 M/arm honest) is committed with the new quality
block and honest zeros; manifest unchanged (`mock_restamp`); `make audit` 0 fail; the auditor's PASS
is the only thing that closes D71.


### D71 BLOCKED triage (architect, 2026-12-22) — environment-only, choice: sync-main

- **Handoff.** Implementer `Status: BLOCKED` at 21:38Z: `git merge main` in the role sandbox failed
  on `docs/engineering/BACKLOG.md` and `docs/engineering/TASKS.md` (`Operation not permitted`;
  `.pi/local-sandbox.json` `filesystem.denyWrite` lists the architect-owned contract files). Cause:
  the architect committed `18a088c` (docs-only — `D63` restored in the queue order) to `main` while
  the D71 implementer was running. No conflict, no source change, no implementer edit to those files.
- **Decision: sync-main** (the implementer offered sync-main / defer / revert). The architect merges
  `main` (`18a088c` + this triage commit) into `feature/d71-measurement-truth` outside the role
  sandbox and flips the evidence `Status` `BLOCKED → READY_FOR_AUDIT` with a triage note; **no waiver,
  no scope change, no defer, no revert**. Commit range: branch `70d7f7d` + the sync merge commit on
  `feature/d71-measurement-truth`; `main` `18a088c` + this commit.
- **Missing evidence.** None — instruments, tests, manifest pair, the recorded probe (36/40 ticks per
  arm; the budget stop is honest `incomplete=true`/`budget_ok=false`), the mock re-stamp and A1–A10
  are committed by the implementer; the auditor re-runs the post-merge suites/audit.
- **Void condition.** If the sync merge introduces any non-docs difference or a conflict, or the
  auditor finds a post-merge tree difference beyond `docs/engineering/{TASKS,BACKLOG}.md` and the
  evidence file — none expected (`git diff 18a088c..HEAD` docs-only).
- **Lesson (architect, for the housekeeping note).** Do not advance `main` while a role is in flight:
  an advance touching the architect-owned contract files cannot be merged by the implementer
  sandbox. Docs-only follow-ups wait for the merge/housekeeping commit.

---

## D71 acceptance and merge record (architect, Round 131) — run-quality roadmap #1

**Auditor verdict.** `AUDIT_REPORT.md` Round 131 (`Gate: D71`), audited commit
`ffa7f1dbd1222934ecc5bb6870051b9da0a81be6`, branch tip
`609936baa267c9d11025df0e425bb60843f9af8d` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`, `Required remediation: none`; 21 files,
no prompt/fixture/schema/digest change (manifest identical → `mock_restamp`).

**Blocked handoff and triage (records closed).** The implementer reported `Status: BLOCKED` at 21:38Z
because its sandboxed `git merge main` could not write the architect-owned
`docs/engineering/{TASKS,BACKLOG}.md` after the architect's docs-only `18a088c`; triaged as
**sync-main** (no waiver/scope change/defer/revert) — `main` merged into the branch outside the role
sandbox (`b5bfac4`), evidence status flipped `BLOCKED → READY_FOR_AUDIT` with a labelled triage note
(`ffa7f1d`), loop resumed, Round 131 PASS. Lesson recorded in `TASKS.md`: do not advance `main` while
a role is in flight.

**What shipped (instruments only, add-only):**
- **T1 / D1** — `id_leakage` regex over verbatim text (+ committed S2 summaries); `answerhood` v2
  (`answered_any` = the old proximity rule, `answered_lexical`, `reply_was_question`,
  `tick_distance`, `questions_in_horizon_window`/`answerable_questions`); honest `dialogue` sample
  via the **harness-only** `recent_events_targets.cypher` (`recent_events.cypher` untouched),
  `target` populated, `sample_selection`, `in_degeneracy_corpus`; `society.fairness` (sibling of the
  pinned `speech` dict: `agents_silent`, share min/max, entropy); `evaluation` extras
  (`threads_with_a_commit`, `thread_span_ratio`, `claims_with_matching_closure`,
  `claims_with_failed_transition`, `name_match_ratio`/`unresolvable_address_ratio`,
  `distinct_first_content_token_ratio`); roster via `scenario_roster` (no new function parameters,
  honest `None` without a roster).
- **T2 / D2–D3** — `--system2-every` (default 10) + `s2.calls`/`s2.skipped`/`barrier_skipped`;
  matrix pooling for the new keys (`_EVALUATION_METRIC_KEYS`, `_METRICS_METRIC_KEYS`,
  `_POOLED_COUNT_KEYS`, `_aggregate_answerhood`, `_aggregate_fairness`).
- **T3 / D4 recorded probe v2** — seeds 42/43, **36/40 ticks per arm**, serial (`--workers 1`; host
  Neo4j 5.26 Community cannot `CREATE DATABASE` — reason recorded per D71-D4/V6), `--batch-size 16`,
  `--pause 0`, `--system2-every 5`, declared 2.6 M/arm → **budget stop at tick 36**
  (`budget_ok=false`, `incomplete=true`, 2,609,584 / 2,696,017 tokens) — reported honestly, no 40/40
  claim. `benchmarks/results/external/d71-scale-probe/` committed (traces gitignored).
- **Baseline numbers (descriptive, no thresholds):** id leakage **19.9 % / 18.1 %** of utterances
  (46/231, 35/193) and 4/4 S2 summaries leaking in seed 43 (`loc_0000`/`item_0000`) — the old
  `leakage_ratio 0.0` never saw ids; questions in the unanswerable horizon window 21/82 · 18/101
  (w5) and 38/82 · 48/101 (w15); `silent_agents = 0` in both arms (measured zero → negative
  result); **activation count 45 of 48** new leaf keys populated in at least one arm (3 zero/empty
  recorded as negative results).
- **T4 / D5** — manifest pair identical (`ab-d71-manifests`, `mock_restamp`), mock re-stamp at
  `b58261c`; **note for D77**: a full 40-tick probe at scale 20 with S2 every 5 needs ≈ 2.9 M
  tokens per arm, not 2.6 M — declare that (or keep the 36-tick baseline) rather than repeat the
  stop.

**Checks (auditor round).** ruff check/format clean (275 files); `mypy --strict` clean; unit/contract/
e2e **1388 passed**; integration+concurrency **199 passed**; `make audit` 0 fail; scope OK.

**Human approval.** `approvals.mjs merge-approve` record `M-mxz8bdpx-6884`, `--by human`, note:
standing owner delegation 2026-12-21 (+ owner direction 2026-12-22 run-quality roadmap); D71 Round
131 PASS. `merge-gate.sh --require-human-approval feature/d71-measurement-truth` → `OK`.

**Merge record (no post-merge audit).** Merge commit `ae24befda9fad4cd252a31c908d22afbe50d3513`
(`--no-ff` of `feature/d71-measurement-truth` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d71-measurement-truth^{tree}
# trees identical (checked at merge)
$ git diff --name-only ffa7f1d..ae24bef
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `a3dd20b..ae24bef`.

**Post-merge.** `.worktrees/d71-measurement-truth` removed; branch `feature/d71-measurement-truth`
deleted; `.worktrees/chore-d71` (branch `chore/d71`) created; **cleanup-D71 opened**.

---

## cleanup-D71 acceptance and merge record (architect, cleanup Round 132)

**Auditor verdict.** `AUDIT_REPORT.md` Round 132 (`Gate: cleanup-D71`), audited commit
`e1ee799f405db2b3e664999110ab3888eb3bfaea`, branch tip
`670dd92e91b99065621d4467cc04931d4820a244` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Benchmark: neutral — no re-stamp`, `Blockers: none`.
Single audit round.

**Cleanup scope (the D61 allowance policy at work).** `9974543` deleted one unreferenced private
harness helper `benchmarks/harness/metrics.py::_social_threads` (TD-143, additive revert test in
`tests/unit/test_d71_measurement_truth.py`), flipped TD-143 done, recorded TD-144/TD-145 candidates
and refreshed D71-shifted refs; `e1ee799` recorded the cleanup SHA. Four files total (the helper +
its test + `TECH_DEBT.md` + `CLEANUP_ANSWERS.md`) — **no `src/` change, no public API/schema/dependency
change, no metric key/value/shape change, no behavioural change**; `make audit` reports both bench
rows benchmark-neutral.

**Human approval.** `approvals.mjs merge-approve` record `M-mxz8g7ln-7589` (`--gate cleanup-D71`),
approved by **human** under the **standing owner delegation of 2026-12-21 (+ owner direction
2026-12-22 run-quality roadmap)**, bound to `chore/d71@670dd92e91b99065621d4467cc04931d4820a244`;
`merge-gate.sh --require-human-approval chore/d71` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `31d5aa5fbecf173508944a4f02fcef94cd685101`
(`--no-ff` of `chore/d71` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d71^{tree}
# trees identical (checked at merge)
$ git diff --name-only e1ee799..31d5aa5
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `8f11d97..31d5aa5`.

**Post-merge.** `.worktrees/chore-d71` removed; branch `chore/d71` deleted; D71 and cleanup-D71
archived (housekeeping, this commit); **D72 opened** (run-quality roadmap #2).

---

---

# D72 (active) — Manifest gap closure (run-quality roadmap #2)

**Purpose (owner direction 2026-12-22, run-quality roadmap):** close the two V1 prompt-manifest
blind spots the survey found, so a **behaviour-only** change can no longer be waved through as
`mock_restamp` and the Event-rendering path is actually fingerprinted. **Tooling + tests only — no
prompt text change, no `src/` behaviour change, no provider pair.**

**Decisions (architect, 2026-12-22 at promotion):**

- **D72-D1 — behaviour fingerprint (`behaviour_sha256`, `manifest_version` → 2).** Add a manifest
  field hashing the behaviour constants the surveys named: the activation table — `SIGNAL_WEIGHTS`,
  `DEFAULT_THRESHOLD`, `NEED_WEIGHT`, `max_silence_ticks`, `cognitive_budget` — plus the S2 cadence
  defaults (`every_n_ticks`, `facts_threshold`) and the think-clock values (`think_every` speak /
  idle) — each read from its defining module (the implementer lists exactly what is hashed and
  where in A-evidence). A behaviour-only change must move `behaviour_sha256` → V6 reports the
  change (see D3) instead of `mock_restamp`. Bump the manifest `manifest_version` to **2**.
- **D72-D2 — fingerprint the Event rendering.** `_mock_context` gains one Event node (actor, a
  target with a roster `name`, kind `dialogue`, summary, tick) and `_StubRepository.recent_events`
  returns one matching row, so the `ZDARZ` / `_event_lines` rendering path (and the
  `KRAW`-with-props path) is inside `mock_context_sha256`: a change to the Event render — today it
  is invisible — moves the manifest. The rendered mock prompt must stay a *valid* prompt for the
  existing manifest hash-field set (no new hash keys beyond the documented ones; the field list is
  the contract).
- **D72-D3 — honest eligibility.** `evaluate_eligibility` treats a moved `behaviour_sha256` like
  any moved hash: `pair_required` with the changed hash named (a behaviour-only gate is a
  measurement question, not a prompt question; the verdict must say so — the gate decides whether
  the change is measured by a recorded pair or declared as `--measurement-gate`). Existing verdicts
  stay: a schema-only change still yields `changed_hashes == ["action_schema_sha256"]` and a
  mock-context-only change still leaves the other hashes equal (pinned by
  `tests/unit/test_prompt_manifest.py:231-253`, `:247`).
- **D72-D4 — the manifest pair for a tooling change.** Both `base.json` and `new.json` are
  generated with the **new** tool — base against the branch-base commit's source (extracted tree),
  new against the implementation tree — so the pair compares the *surface*, not the tool: the pair
  is identical (`mock_restamp`, no provider pair — no product prompt text changed). Disclose that
  the manifest **bytes** differ from D71's manifest (new `manifest_version`, new `behaviour_sha256`,
  the new Event row in the mock) — that is the tooling change, not a prompt change.
- **D72-D5 — no product behaviour change.** Only `tools/prompt_manifest.py` (+ the manifest pair
  and tests + docs) changes; no `src/` change → no mock re-stamp needed (if `make audit` says
  otherwise, follow the audit and record it); **activation count** = 2 (the two new fingerprint
  fields populated); any zero/None key recorded as a negative result.

## Where this gate starts (read from the tree 2026-12-22, `main` @ `31d5aa5`, surveyor reference)

- `tools/prompt_manifest.py`: `CONFIG_FIELDS = ("max_context_tokens","max_decision_tokens","mode",
  "s2","ticks")` (~`:69-75`); manifest field list (`action_schema_sha256`, `fixture_sha256`,
  `manifest_version` 1, budgets, `mock_context_sha256`, `mode`, `repair_texts_sha256`, S2 hashes,
  `structured_hint_sha256`, `system_prompt_sha256`, `ticks`); `_mock_context` (~`:184-234`) builds
  the stub prompt **with no Event node**; `_StubRepository.recent_events` returns `[]` (~`:149`);
  `evaluate_eligibility` ~`:505-556`.
- The behaviour knobs the manifest cannot see today: `SIGNAL_WEIGHTS` / `DEFAULT_THRESHOLD` /
  `NEED_WEIGHT` / `max_silence_ticks` / `cognitive_budget` (`orchestrator/activation.py`), S2
  `every_n_ticks` / `facts_threshold` (`orchestrator/synthesizer.py`), `think_every` values
  (`orchestrator/gatekeeper.py`). Every behaviour-only gate before D72 (D56's activation/routine
  change, D71's activation-adjacent metrics) got `mock_restamp` because none of these is hashed.
- Pins to keep green: `tests/unit/test_prompt_manifest.py:72-114` (field set uses `>=` subsets —
  new fields are add-only safe), `:203-230` (S2 prompt/hint movement), `:231-253` (schema-only →
  `changed_hashes == ["action_schema_sha256"]`), `:247` (schema-only leaves `mock_context` equal);
  the D55/D56 manifest artefacts stay untouched.

## D72-T1. `behaviour_sha256` field + `manifest_version` 2

Hash the named behaviour constants from their defining modules; emit `behaviour_sha256` (and the
manifest version 2); unit tests: the field exists and is deterministic; changing any hashed
constant (monkeypatch) moves it; the manifest's other hashes unchanged by the tooling change.

## D72-T2. Event node + `recent_events` stub in `_mock_context`

One Event row (actor, target-with-name, kind `dialogue`, summary, tick) in the mock context and in
`_StubRepository.recent_events`; a test shows a change to the Event render (e.g. the event-line
format) moves `mock_context_sha256` (the old blind spot is closed); the schema-only no-move pin
stays green.

## D72-T3. Eligibility honesty + the pair

`evaluate_eligibility` reports a moved `behaviour_sha256` as a changed hash; the manifest pair
`benchmarks/results/external/ab-d72-manifests/{base,new,eligibility}.json` generated with the new
tool at base source and new source → identical hashes (`mock_restamp`), with the tooling-change
disclosure (bytes differ from D71's manifest); tests for the verdict paths.

## D72-T4. Evidence, suites, scope

`AUDIT_ANSWERS.md` A1–A9; ruff/mypy/suites/`make audit` 0 fail/scope OK; no `src/` change; no
provider pair.

## Evidence format for this gate

- **A1** `behaviour_sha256` + manifest v2 (what is hashed, where, determinism, monkeypatch moves);
- **A2** Event-node mock context + `recent_events` stub + the render-moves-hash test;
- **A3** eligibility honesty (behaviour move → changed hash; schema-only pin; mock-context pin);
- **A4** the manifest pair with the new tool (base vs new identical) + the tooling-change
  disclosure vs D71's manifest bytes;
- **A5** no `src/` change / no re-stamp needed (or the audit-driven outcome) + suites/lint/mypy/audit;
- **A6** activation count (2 new fields) and any zeros as negative results;
- **A7** honest reading (this strengthens the classifier; it does not measure quality);
- **A8** scope boundary (`check-role-scope.sh`, no D73+ scope, no new deps);
- **A9** back-compat (existing manifest pins green; D71 manifest artefact untouched).

## Out of scope

Any prompt text change; any `src/` behaviour change; a hash of every constant in the repo (only the
named behaviour knobs); changing V6's verdict semantics beyond the new hash; a provider pair; re-running
or editing historical arms; D73+ gates.

## Definition of done

A1–A9 hold; `behaviour_sha256` and `manifest_version` 2 exist and are deterministic; the Event
rendering is fingerprinted; `evaluate_eligibility` reports behaviour moves honestly; the new-tool
manifest pair is identical (`mock_restamp`) with the tooling change disclosed; no `src/` change;
suites/lint/mypy/`make audit` green; the auditor's PASS is the only thing that closes D72.

---

## D72 acceptance and merge record (architect, Round 133) — run-quality roadmap #2

**Auditor verdict.** `AUDIT_REPORT.md` Round 133 (`Gate: D72`), audited commit
`f262671dc6955328099c65cd490f1148e79e3e09`, branch tip
`c31ade4337c2b571bd9395d11d9db0c38d7158c3` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`; six files: `tools/prompt_manifest.py`, its tests, the new
`ab-d72-manifests/{base,new,eligibility}.json`, `AUDIT_ANSWERS.md` — **no `src/` change, no prompt
text change, no provider pair**.

**Approval queue.** One sandbox network request (`proxy:github.com:443`,
`A-sbx-mxz8of0r-8f48`) parked the loop at `awaiting-approval`; answered **deny** (minimal-host
policy, same ruling as D36/D41/D47/D55/D57), resumed — `merge-ready` immediately.

**What shipped:**
- **T1 / D1 `MANIFEST_VERSION = 2` + `behaviour_sha256`** — deterministic sha256 over exactly the
  named behaviour knobs (activation `SIGNAL_WEIGHTS`, `DEFAULT_THRESHOLD`, `NEED_WEIGHT`,
  `max_silence_ticks`, `cognitive_budget`; S2 `every_n_ticks`, `facts_threshold`; `think_every`
  values) read from their defining modules; fail-closed if extraction fails; tests prove each moved
  knob moves **only** `behaviour_sha256` (`test_prompt_manifest.py:158-261`).
- **T2 / D2 Event rendering fingerprinted** — `_mock_context` gains one Event node, an outgoing
  `KNOWS`-with-props edge and a matching `recent_events` stub row, so the `ZDARZ`/`_event_lines`
  and `KRAW` render paths move `mock_context_sha256` (the old blind spot is closed); the
  schema-only no-move pin stays green.
- **T3 / D3 eligibility honesty** — a moved `behaviour_sha256` is reported as `pair_required`
  naming the hash; existing verdicts unchanged.
- **T4 / D4–D5** — new-tool manifest pair generated at base and new source: **byte-identical**
  (`mock_restamp`, `hashes_equal`, no changed hashes); the manifest **bytes** differ from D71's by
  the tooling change (version 2, new field, Event row) — disclosed; no mock re-stamp needed
  (bench rows `benchmark-neutral cleanup since`), no provider pair.

**Checks (auditor round).** ruff check/format clean (275 files); `mypy --strict` clean (97 files);
unit/contract/e2e **1406 passed**; integration+concurrency **199 passed**; `make audit` 0 fail;
scope OK.

**Human approval.** `approvals.mjs merge-approve` record `M-mxz8qx05-9044`, `--by human`, note:
standing owner delegation 2026-12-21 (+ owner direction 2026-12-22 run-quality roadmap); D72 Round
133 PASS. `merge-gate.sh --require-human-approval feature/d72-manifest-gap` → `OK`.

**Merge record (no post-merge audit).** Merge commit `1b5bbf994616eca4e5e8a2e0c5e73fed15b7c539`
(`--no-ff` of `feature/d72-manifest-gap` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d72-manifest-gap^{tree}
# trees identical (checked at merge)
$ git diff --name-only f262671..1b5bbf9
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `620fe18..1b5bbf9`.

**Post-merge.** `.worktrees/d72-manifest-gap` removed; branch `feature/d72-manifest-gap` deleted;
`.worktrees/chore-d72` (branch `chore/d72`) created; **cleanup-D72 opened**.

---

## cleanup-D72 acceptance and merge record (architect, cleanup Round 134)

**Auditor verdict.** `AUDIT_REPORT.md` Round 134 (`Gate: cleanup-D72`), audited commit
`2798f58bb10c654fa5266ebe8bdef8091532d1a5`, branch tip
`f36efcdef59517b79d9831450eb00f95e5f7d7eb` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Benchmark: neutral — no re-stamp`, `Blockers: none`.
Single audit round.

**Cleanup scope.** Register/evidence-only, benchmark-neutral (`09ee759`, `2798f58`):
`TECH_DEBT.md` (+**TD-146**/**TD-147** candidates, D72-shifted refs; the deterministic review found
no dead imports/helpers/tests in the D72 diff) and `CLEANUP_ANSWERS.md` (`Verdict: READY`,
`Benchmark: neutral`), plus `AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`,
`world/**`, `scenarios/**`, `automation/**`, `tools/**`, `Makefile`, thesis/DOCX, `README.md`,
`TASKS.md` or `BACKLOG.md` change.

**Human approval.** `approvals.mjs merge-approve` record `M-mxz8vmip-e893` (`--gate cleanup-D72`),
approved by **human** under the **standing owner delegation of 2026-12-21 (+ owner direction
2026-12-22 run-quality roadmap)**, bound to `chore/d72@f36efcdef59517b79d9831450eb00f95e5f7d7eb`;
`merge-gate.sh --require-human-approval chore/d72` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `122cee4f533817165523b7b08ec88525fe5b1090`
(`--no-ff` of `chore/d72` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d72^{tree}
# trees identical (checked at merge)
$ git diff --name-only 2798f58..122cee4
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `bb8d4b0..122cee4`.

**Post-merge.** `.worktrees/chore-d72` removed; branch `chore/d72` deleted; D72 and cleanup-D72
archived (housekeeping, this commit); **D73 opened** (run-quality roadmap #3).

---

---

# D73 (active) — Identity & naming hygiene (run-quality roadmap #3)

**Purpose (owner direction 2026-12-22):** the recorded D56 speech leaked raw keys (`agent_0011`,
`agenta 0019`) and the engine printed ids/English in narrative summaries (`task SUCCESS`,
`przybywa do loc_0003`, `Road 2`) while `worldgen` recycled first names. Put **names** where the
model reads, make the narrative summaries Polish and name-based, and make the roster names unique —
**the first prompt/fixture gate of the roadmap: it carries a recorded pair.**

**Decisions (architect, 2026-12-22 at promotion):**

- **D73-D1 — names in the context, keys still resolvable.** Every rendered agent reference in the
  S1/S2 context shows the display name **beside** the key (e.g. `AGENT agent_0011 (Barris z Rynku)`,
  `ZDARZ … a:agent_0011 (Barris z Rynku) -> …`): the roster/core `AGENT` line (`context_builder.py`
  ~`:413`), `wspolobecni` (`:494`, needs the key→name map from the location line's `nodes`), `_node_line`
  (`:535`), `_affordance_lines` (`:606`), `_event_lines` (`:677-694`), the `KRAW` edge line
  (`:700-729`). **The id stays present and is still the identifier the model must echo in
  `target_agent_id`** — never a blind handle→name swap (that would raise `E_REF_UNKNOWN_AGENT`); the
  structured hint/repair keep saying the id is the identifier, and the context says the name is how
  people are addressed in prose. Place/item/fact/task lines keep their keys (`l:`/`i:`/`t_`) — no
  scope creep into non-agent handles unless a line already shows a name.
- **D73-D2 — engine narrative summaries: Polish, name-based, no raw ids.** `gatekeeper.py` (`:225`
  `"czeka"`, `:349` `f"task {outcome}"`, move/improv/item/gold summaries at `:173,189,197,219,254,
  264,282,300,331`), `writer.py` (`:671` move, `:699` arrive, `:733` pay) and `tick_engine.py:1363`
  (arrival) must render a **name** (`Barris z Rynku`, `Rynek`) and a Polish verb — no `loc_*`,
  `item_*`, `agent_*` keys and no English tokens (`task SUCCESS/FAILED/PARTIAL` → Polish). Names are
  resolved from the context where available (gatekeeper has `ctx`); the writer keeps a key fallback
  and the fallback is disclosed. Tests pin the new strings and the no-id/no-English rule.
- **D73-D3 — worldgen naming hygiene.** `simulation/worldgen.py`: **unique first names** across the
  roster (20 distinct at scale-20; still unique at 200 — extend the pools or index them), **localised
  Polish location names** (no `Tavern 0 / Market 1 / Road 2 / Room 3`; the generated facts that name
  them follow), **RNG draw order preserved** via the documented extra-stream salt pattern so no other
  fixture statistic moves; **regenerate `scenarios/scale-20.json` in the same commit** (byte parity
  pinned by `tests/unit/test_d56_worldgen.py`); `world/demo_v1.json` untouched. `test_scale_200_count_pins`
  stays green.
- **D73-D4 — recorded pair (the roadmap's first prompt pair).** The prompt context and the fixture
  move → `pair_required`: a recorded **80-tick pair** (base arm at the branch-base commit, treatment
  arm at the implementation commit; seed 42, `deepseek-flash`, resolved model id, `dirty=false`,
  `--batch-size 16`, `--pause 0`, declared budget with the stop rule, `budget_ok`/`incomplete`
  honest; the V3 pre-run may be done by the architect or the implementer — record how it ran). The
  evidence reports the D71 metrics on both arms — `id_leakage`, `name_match_ratio`,
  `unresolvable_address_ratio`, `distinct_first_content_token_ratio`, degraded rate, claims/claims
  precision — as numbers, no thresholds.
- **D73-D5 — no thresholds; activation count recorded.** The activation count for D73 is the number
  of D71 metric outcomes that moved in the intended direction on the pair (e.g. `id_leakage` down,
  `name_match_ratio` populated); a zero or a regression is recorded as a negative result, not a
  caveat. `behaviour_sha256` (D72) is unchanged unless a behaviour knob moves (none intended).

## Where this gate starts (read from the tree 2026-12-22, `main` @ `122cee4`, surveyor reference)

- Rendering sites all in `orchestrator/context_builder.py`: `:413` AGENT core line
  `AGENT a:{node.key}|{name}|{role}…`; `:494` `wspolobecni=a:…` (no names — needs a key→name map from
  `nodes`, available in `_location_line` at `:466`); `:535` `_node_line`; `:606` `_affordance_lines`
  `AGENT a:{key}|{name}|…`; `:677-694` `_event_lines` `actor->target` (raw keys from `recent_events`/
  observation rows, `turn.py:634-653`); `:700-729` `_edge_line` `KRAW …|a:{target}…`. `graph/serializer.py`
  is off the S1 prompt path (tests only). Pinned raw-handle strings to update: `test_context_builder.py`
  (~14 lines), `test_d38_render.py` (~15), `test_d52_affordances_intent.py` (~35),
  `test_d41_decision_contract.py` (~19), `test_d48_world_effects.py` (~9), singles in
  `test_d20_repair.py`, `test_d23_settlement.py`, `test_d50_dialogue.py`, `test_d70_conflict_retry.py`,
  `test_validators.py`, `test_prompt_fixes.py`.
- Engine summary sites: `orchestrator/gatekeeper.py:225` `"czeka"`, `:349` `f"task {action.outcome}"`,
  `:173,189,197` move summaries, `:219` improv, `:254,264,282,300,331` item/gold;
  `graph/writer.py:671` `f"{turn.agent_key} wyrusza do {to_key}"`, `:699` arrive, `:733` pay;
  `tick_engine.py:1363` arrival summary. Names reachable from `ctx` in the gatekeeper; the writer's
  `_move_params` has no name map — pass one or resolve in the gatekeeper with a writer fallback.
- `simulation/worldgen.py`: `_FIRST/_LAST` `:25-26`, name `:65` (`_FIRST[i % 10]` — every first name
  repeats at 20 agents; full names collide every 60 at 200), locations `:44-52`, fact statements `:123`,
  the extra-stream salt comment `:23-24` (RNG order), task `due_tick` `:95`; byte parity pin
  `tests/unit/test_d56_worldgen.py:88-105`; `test_scale_200_count_pins`.
- Manifest: (D1) moves `mock_context_sha256` (`AGENT`/`LOKALIZACJA`/`DOSTĘPNE`/`KRAW` lines are in the
  mock); the demo fixture is unchanged (worldgen affects `scenarios/scale-20.json`, not `demo_v1.json`);
  `prompt_hash` is digest-covered → the recorded pair covers it; `behaviour_sha256` untouched.
  D72's `evaluate_eligibility` now sees a moved `mock_context_sha256` → `pair_required` with the
  hash named.
- D71's metrics are live: baseline `id_leakage` 19.9 % / 18.1 % of utterances (46/231, 35/193 on the
  36-tick arms), `name_match_ratio`/`unresolvable_address_ratio`/`distinct_first_content_token_ratio`
  populated.

## D73-T1. Names in the context (D1)

The six rendering sites show the name beside the key; the model still echoes the key; tests updated
with new pinned strings + a test that a name-bearing line still contains the key (resolvable) and
that a missing name falls back to the key (never crashes).

## D73-T2. Narrative summaries (D2)

Gatekeeper/writer/tick-engine summaries name-based + Polish, no raw ids, no English tokens; tests
pin the new strings and a small AST/string check that no narrative template carries `loc_`/`item_`
/`agent_` or `task SUCCESS`-style tokens.

## D73-T3. Worldgen names + locations + scale-20 regeneration (D3)

Unique first names (20 and 200), Polish location names, RNG order preserved, `scenarios/scale-20.json`
regenerated, `world/demo_v1.json` untouched; tests for uniqueness/localisation + the existing
byte-parity and count pins.

## D73-T4. Recorded 80-tick pair + D71 metrics (D4/D5)

Base arm at the branch base and treatment arm at the implementation commit (recorded commands,
budget, `dirty=false`, resolved model id, batch 16, pause 0); summaries committed under
`benchmarks/results/external/ab-armB-d73{,-base}/` and the manifest pair `ab-d73-manifests/`
(`pair_required`, the changed hash named); the evidence reports `id_leakage`, `name_match_ratio`,
`unresolvable_address_ratio`, `distinct_first_content_token_ratio`, degraded rate, claims —
numbers, no thresholds; activation count recorded.

## D73-T5. Evidence + suites

`AUDIT_ANSWERS.md` A1–A10; ruff/mypy/suites/`make audit` 0 fail/scope OK.

## Evidence format for this gate

- **A1** names beside keys in all six render sites (+ key still present; fallback);
- **A2** narrative summaries name-based/Polish/no ids/no English (with the string guard test);
- **A3** worldgen unique first names + Polish locations + RNG order preserved + `scale-20.json`
  regenerated + `demo_v1.json` untouched;
- **A4** the recorded pair (commands, budget, model, dirty=false) and the D71 metric tables
  before/after; activation count; negative results if any;
- **A5** manifest pair + `pair_required` verdict with the changed hash + `behaviour_sha256`
  unchanged;
- **A6** no-regression suites/lint/mypy/audit + the updated pinned-string tests;
- **A7** honest reading (what improved, what did not; single seed, one provider — not a distribution;
  what the metrics can and cannot show);
- **A8** scope boundary (`check-role-scope.sh`, no D74+ scope, no new deps);
- **A9** digest/back-compat (what moved: prompt_hash/digests because the prompt changed — disclosed;
  `demo_v1.json` untouched; historical arms untouched);
- **A10** tech-debt observations (not fixed in-gate).

## Out of scope

New actions/effects; prompt instructions beyond the name-beside-key rendering; D74's question block;
D75 activation; D76 S2 contract; changing `world/demo_v1.json`; renaming `agent_XXXX` keys;
localising English tokens in *model* output (the prompt asks; the metric measures); thresholds; a
second provider; line-of-sight.

## Definition of done

A1–A10 hold; every rendered agent reference in the context shows a name beside a resolvable key;
engine narrative summaries are name-based, Polish and id-free; worldgen first names are unique and
locations localised with RNG order preserved and `scale-20.json` regenerated; the recorded 80-tick
pair and the D71 metric tables are committed with `pair_required` naming the changed hash; suites/
lint/mypy/`make audit` green; the auditor's PASS is the only thing that closes D73.

---

## D73 acceptance and merge record (architect, Round 135) — run-quality roadmap #3

**Auditor verdict.** `AUDIT_REPORT.md` Round 135 (`Gate: D73`), audited commit
`3da590eedfd93a7f265a109c2161da5655f67ca0`, branch tip
`8ce22afd0e68ee4fcefd15ee79547ae30d2279e6` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`.

**What shipped:**
- **T1 / D1 names beside resolvable keys** — `context_builder._agent_ref` renders `a:<key> (<name>)`
  with an `a:<key>` fallback at all six sites (`_agent_line`, `_location_line` `wspolobecni`,
  `_node_line`, `_affordance_lines`, `_event_lines` via `_event_ref`, `_edge_line` via
  `_edge_endpoint`); prompt/hints keep the key as the identifier the model must echo
  (`turn.py:221-224`, `:1119-1122`, `validators.py:619-622`); `a:barris`-style echo still validates.
- **T2 / D2 narrative summaries** — gatekeeper/writer/tick-engine summaries are Polish, name-based,
  id-free and English-outcome-free (`Zadanie <title>: ukończone pomyślnie/…`, `Kael przybywa do
  Rynek`), via `arrivals.cypher` name fields and `_display_name` resolution with a disclosed key
  fallback; an AST scan pins the summary templates.
- **T3 / D3 worldgen** — 200 distinct Polish first names (`_first_name` unique at 20/200/210),
  per-kind Polish location names, **RNG-derived fixture data unchanged vs `main` at 20 and 200**,
  `scenarios/scale-20.json` regenerated (non-name JSON equal), `world/demo_v1.json` untouched.
- **T4 / D4 recorded 80-tick pair** (`scale-20-42`, seed 42, `--batch-size 16`, `--pause 0`,
  `--system2-every 5`, budget 12 M/arm, both **80/80 ticks**, `budget_ok=true`, `incomplete=false`,
  `DeepSeek-V4.1-Flash`, `dirty=false`; base at `122cee4`, treatment at `7cce90d`; base pre-run in
  `/private/tmp/d73-base`, arms concurrent on separate Neo4j containers):

| metric | base (`ab-armB-d73-base`) | treatment (`ab-armB-d73`) |
|---|---|---|
| turns / degraded | 916 / 54 (**5.90 %**) | 903 / 40 (**4.43 %**) |
| utterances | 576 | 630 |
| **`id_leakage`** | 71/576 = **12.33 %** | 101/630 = **16.03 %** (worse) |
| S2 summary id leakage | 1/2 | 1/1 |
| `name_match_ratio` | 0.9062 | 0.8905 (slightly worse) |
| `unresolvable_address_ratio` | 0.0 | 0.0 |
| `distinct_first_content_token_ratio` | 0.3941 | 0.3794 |
| verified closures / claims | 48/56 (0.857) | 45/54 (0.833) |
| tokens | 7,557,121 | 7,022,169 |
| **activation count** | — | **1** (degraded rate moved right) |

**Honest reading (A7, recorded):** the naming change **did not reduce id leakage** — it rose from
12.33 % to 16.03 % (all `agent_id` matches) — and `name_match_ratio` slipped slightly; the degraded
rate improved and tokens fell. The models still prefer ids in prose even when the name sits beside
the key; a prompt/rendering tweak is not a cure. Recorded as the negative naming result per the
activation-evidence policy; no threshold.

- **T5 / D5 manifest** — `pair_required` (`changed_hashes`: six `mock_context_sha256.*` +
  `structured_hint_sha256.json_object` + `system_prompt_sha256`; `activation_count: 1`);
  `behaviour_sha256` unchanged, `fixture_sha256` unchanged (demo untouched); mock summaries
  re-stamped at `7cce90d` (`dirty=false`; only `commit`/`wall_s`/`context_tokens_*` moved).

**Checks (auditor round).** ruff check/format clean (276 files); `mypy --strict` clean (97 files);
unit/contract/e2e **1421 passed**; integration+concurrency **199 passed**; `make audit` 0 fail;
scope OK.

**Human approval.** `approvals.mjs merge-approve` record `M-mxzcsq8n-f9e3`, `--by human`, note:
standing owner delegation 2026-12-21 (+ owner direction 2026-12-22 run-quality roadmap); D73 Round
135 PASS. `merge-gate.sh --require-human-approval feature/d73-identity-naming` → `OK`.

**Merge record (no post-merge audit).** Merge commit `2ebebc08ec96a7ecf5a25f0a90a5fc75478ec25a`
(`--no-ff` of `feature/d73-identity-naming` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d73-identity-naming^{tree}
# trees identical (checked at merge)
$ git diff --name-only 3da590e..2ebebc0
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `2161c00..2ebebc0`.

**Post-merge.** `.worktrees/d73-identity-naming` removed; branch `feature/d73-identity-naming`
deleted; `.worktrees/chore-d73` (branch `chore/d73`) created; **cleanup-D73 opened**.

---

---


---

## cleanup-D73 acceptance and merge record (architect, cleanup Round 137 after Round 136 PARTIAL)

**Auditor verdict.** `AUDIT_REPORT.md` Round 137 (`Gate: cleanup-D73`), audited commit
`85083b6d5a7b5e3edbda07a605225b4d58b12da5`, branch tip
`9225a3edb202a2aa3d46110a7b01a348bae478b4` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, benchmark-neutral.

**Round-136 PARTIAL and remediation.** The cleanup diff was safe (four files: `TECH_DEBT.md`,
`CLEANUP_ANSWERS.md`, an additive TD-157 repair-hint test, the prior audit report), but two new
register rows (TD-155, TD-156) cited `main`'s pre-insertion line numbers. Remediation `c230139`
refreshed the refs (`:393-401`, `:343-351`; TD-155 block `:202`), `85083b6` recorded the remediation
SHA; Round 137 PASS. Docs/tests/register-only, benchmark-neutral (10 new candidates TD-148..TD-157;
the additive repair-hint test fails if the D73 agent-specific `E_REF_UNKNOWN_AGENT` hint is removed).

**Human approval.** `approvals.mjs merge-approve` record `M-mxzd4v81-e2b7` (`--gate cleanup-D73`),
approved by **human** under the **standing owner delegation of 2026-12-21 (+ owner direction
2026-12-22 run-quality roadmap)**, bound to `chore/d73@9225a3edb202a2aa3d46110a7b01a348bae478b4`;
`merge-gate.sh --require-human-approval chore/d73` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `7944e64a86af45c2821dfbf32408781005a3d196`
(`--no-ff` of `chore/d73` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d73^{tree}
# trees identical (checked at merge)
$ git diff --name-only 9225a3e..7944e64
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `a5a3c36..7944e64`.

**Post-merge.** `.worktrees/chore-d73` removed; branch `chore/d73` deleted; cleanup-D73 merged;
**D74 opened** (run-quality roadmap #4).

---

---

# D74 (active) — Question follow-through (run-quality roadmap #4)

**Purpose (owner direction 2026-12-22):** a committed `SPEAK_TO` already wakes its named target next
tick (the D46 stimulus, weight 2.0 ≥ threshold), yet the D73 pair shows only ~51–52 % of questions
get a proximity "reply" and ~43–44 % a lexical one, with 28–46 replies that are themselves
questions. The gap is **salience, not plumbing**: mark questions owed an answer and tell the model
to answer them. **Prompt gate → recorded pair.**

**Decisions (architect, 2026-12-22 at promotion):**

- **D74-D1 — one shared question predicate in `src/`.** Define the question predicate (`?` or a
  token in the disclosed question-token set) in product code (e.g. `domain/predicates.py` or a
  small `domain/questions.py`), and have `benchmarks/harness/metrics.py` import/use it (no second
  copy) so instrument and behaviour cannot drift. The token list is disclosed; Polish `jak` stays
  excluded unless the gate records why.
- **D74-D2 — surface unanswered directed questions on the addressee's next turn.** In
  `orchestrator/turn.py` (where `event_rows` are built) / `context_builder.py`, questions in the
  agent's visible `AGENT_SPEECH` rows addressed **to this agent** are marked and rendered as a
  dedicated `PYTANIA`/`PYTANIE od <name> (czeka na odpowiedź): "…"` block; a prompt clause in
  `SYSTEM_PROMPT` (or the structured hint) tells the model to answer questions directed at it.
  The block is bounded (window/last-N — the implementer chooses and discloses) and cannot surface a
  private/`PRIVATE` line (D59). A question is "open" until the addressee has a committed `SPEAK_TO`
  back to the asker after it (predicate disclosed) — no engine can force a reply; the model chooses.
- **D74-D3 — manifest sees it.** The prompt/context changes → `pair_required` (`system_prompt_sha256`
  and/or `mock_context_sha256`); if the block is event-derived, add a question row (an Event with
  `dialogue` = a question, addressed to the recipient) to D72's `_mock_context` so
  `mock_context_sha256` moves too; `behaviour_sha256` unchanged. Update the D72 manifest tests as
  needed.
- **D74-D4 — recorded pair.** 80-tick pair on the same protocol as D73 (`scale-20-42`, seed 42,
  `--batch-size 16`, `--pause 0`, `--system2-every 5`, declared budget with the stop rule; base at
  the branch base `7944e64`, treatment at the implementation commit; `deepseek-flash`, resolved
  model id, `dirty=false`). The D73 treatment arm is the fresh baseline (`ab-armB-d73`: questions
  335, `answered_any@5` 52.2 %, `answered_lexical@5` 42.7 %, `answered_lexical@15` 45.1 %,
  `reply_was_question@5` 46, `questions_in_horizon_window@5` 34). Report the same D71 metric tables
  before/after — numbers, no thresholds.
- **D74-D5 — no thresholds; activation count recorded.** Activation count = the number of D71
  outcomes that moved in the intended direction (e.g. `answered_lexical@5` up, `reply_was_question`
  down); a zero or regression is recorded as a negative result. Do not tune the prompt for the
  metric (no thresholds, no cherry-picked seed).

## Where this gate starts (read from the tree 2026-12-22, `main` @ `7944e64`, surveyor reference)

- **A `SPEAK_TO` already wakes its target**: `tick_engine.py:695-698` → `_ingest_speech_stimuli`
  (`:1536-1596`) enqueues one `AGENT_SPEECH` `ObservationEvent` per committed speech for
  listeners+witnesses at `tick+1`; `activation.py:85-88` `event_agents = actors ∪ targets`, weight
  2.0 ≥ `DEFAULT_THRESHOLD` 1.0 (`:219-224`); the target sees the line via `turn.py:634-653` →
  `context_builder._event_lines` (now via `_event_ref`, around `:754`). The stimulus mechanism is
  complete; nothing marks a question as owed an answer.
- **`event_priority` is never populated** (`activation.py:49`; `_signals()` builds from graph rows
  only, `tick_engine.py:2056-2087`) and `ObservationEvent.priority` only orders the `EventQueue`
  (`event_queue.py:14,41-46`) — a "priority stimulus" would buy ordering only (rejected).
- **Metrics**: `answerhood_from_reports` (`metrics.py:1152` after D71) computes `answered_any`
  (proximity), `answered_lexical` (stopword-stripped token/bigram overlap), `reply_was_question`,
  `tick_distance`, `questions_in_horizon_window`; the predicate is `_question_marker` /
  `QUESTION_TOKENS` (`metrics.py:196-215, 894-901`) — currently harness-side only.
- Pins to keep green: `tests/unit/test_d46_stimulus.py:116,141,154,174,191` (stimulus shape),
  `tests/unit/test_context_builder.py`, `tests/unit/test_prompt_fixes.py:31-70` (event rendering
  order/`events_kept`), `tests/unit/test_ab_metrics.py` (answerhood), `test_prompt_manifest.py`
  (manifest movement), D73's render pins.
- D73 pair baseline (`ab-armB-d73`, 80 ticks scale-20, 80/80 complete): questions 335;
  `answered_any@5` 175/335 = 52.2 % (Wilson 0.469–0.575); `answered_lexical@5` 143/335 = 42.7 %
  (0.375–0.480); `answered_lexical@15` 151/335 = 45.1 %; `reply_was_question@5` 46, `@15` 53;
  `questions_in_horizon_window@5` 34, `@15` 83; degraded 4.43 %.
- Manifest: `system_prompt_sha256` and `mock_context_sha256.*` move; `behaviour_sha256` unchanged.

## D74-T1. Shared question predicate (D1)

Define it in `src/`, reuse it in `metrics.py` (no second copy); unit test: predicate parity between
the product helper and the metric path on a token table (`?`, `czy`, `gdzie`, `kto`, …; `jak` excluded).

## D74-T2. Open-questions block + prompt clause (D2)

The `PYTANIA`/`PYTANIE …` context block for question-shaped `AGENT_SPEECH` rows addressed to this
agent (bounded window, disclosed); a prompt clause in `SYSTEM_PROMPT` (or the hint) to answer; no
leak of `PRIVATE` lines; tests for: a question directed at the agent renders in the block; a
statement does not; a private line does not; an answerable question disappears from the block after
the agent replied; the prompt clause text is pinned.

## D74-T3. Manifest + recorded pair (D3/D4)

`pair_required` manifest pair with the changed hashes named (and the mock question row if
event-derived); the 80-tick pair on the D73 protocol; the D71 metric tables (answerhood primary:
`answered_any`, `answered_lexical`, `reply_was_question`, `tick_distance`, horizon;
`id_leakage`/`name_match` still reported), degraded, closures/claims, tokens, activation count.

## D74-T4. Evidence + suites

`AUDIT_ANSWERS.md` A1–A10; ruff/mypy/suites/`make audit` 0 fail/scope OK.

## Evidence format for this gate

- **A1** shared question predicate (+ parity test);
- **A2** the open-questions block and the prompt clause (+ the negative/private/replied tests);
- **A3** manifest `pair_required` + the changed hashes (+ mock row if added) + `behaviour_sha256`
  unchanged;
- **A4** the recorded pair: commands, budget/flags/dirty, the metric tables base → treatment,
  activation count, any negative results;
- **A5** no-regression suites/lint/mypy/audit and the pins;
- **A6** honest reading (answered_lexical is a proxy; proximity vs lexical gap; single seed/one
  provider; no thresholds);
- **A7** scope boundary (`check-role-scope.sh`, no D75+ scope, no new deps);
- **A8** digest/back-compat (prompt_hash/digests move because the prompt moved — disclosed;
  historical arms untouched);
- **A9** tech-debt observations (not fixed in-gate).

## Out of scope

Forcing a reply in the engine; changing the D46 stimulus shape/weights; `event_priority`;
D75 activation; D76 S2 contract; thresholds; a second provider; changing the question-token list
to chase the metric; private-visibility projection.

## Definition of done

A1–A9 hold; one shared question predicate; open directed questions surfaced in the context with a
prompt clause, private lines never surfaced; manifest `pair_required` with the changed hashes named;
the recorded 80-tick pair with the before/after tables and activation count committed honestly;
suites/lint/mypy/`make audit` green; the auditor's PASS is the only thing that closes D74.

---

## D74 acceptance and merge record (architect, Round 138) — run-quality roadmap #4

**Auditor verdict.** `AUDIT_REPORT.md` Round 138 (`Gate: D74`), audited commit
`e39e4f371610115d1a0c8e86c6ff944baa613e17`, branch tip
`ed56d0c9f5f434f692b1847104026b556d68784b` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`.

**What shipped:**
- **T1 / D1 shared question predicate** — `src/socius_engine/domain/questions.py` (disclosed
  14-token `QUESTION_TOKENS`, `?` plus the Polish question words; `jak` excluded): used by both
  `context_builder` and `metrics.py` (no second copy; 215-line parity test).
- **T2 / D2 open-questions block + prompt clause** — unanswered directed questions are rendered in
  a bounded `PYTANIA`/`PYTANIE od <name> (czeka na odpowiedź): "…"` block; a pinned `SYSTEM_PROMPT`
  clause tells the model to answer questions directed at it; `PRIVATE` lines never surface there;
  a question closes via the disclosed reply predicate once the addressee speaks back to the asker;
  no engine-forced reply.
- **T3 / D3 manifest** — `pair_required` (7 changed hashes: six `mock_context_sha256.*` —
  including a question Event row added to D72's `_mock_context` — plus `system_prompt_sha256`);
  `behaviour_sha256` unchanged; mock re-stamped at `12e4358` (only `commit`/`wall_s` moved).
- **T4 / D4 recorded 80-tick pair** — `ab-armB-d74` (`scale-20-42`, seed 42, 80/80 ticks, batch 16,
  pause 0, s2 every 5, 12 M budget / **7,696,154** used, `DeepSeek-V4.1-Flash`, `dirty=false`,
  982 turns / 61 degraded = 6.21 %; S2 calls 14 / committed 6 / rejected 8 `E_EVIDENCE_UNRESOLVED`);
  baseline `ab-armB-d73` (same protocol; `src`/harness unchanged between `7cce90d` and `7944e64`):

| metric | base (`ab-armB-d73`) | treatment (`ab-armB-d74`) |
|---|---|---|
| questions asked | 335 | 190 |
| `answered_any@5` / `@15` | 52.2 % / 58.2 % | **79.0 % / 81.1 %** |
| **`answered_lexical@5` / `@15`** | **42.7 % / 45.1 %** | **69.5 % / 72.1 %** |
| `reply_was_question@5` | 46 (13.7 %) | 28 (**14.7 % — ratio regression, disclosed**) |
| `tick_distance@5` (1..5) | 120 / 28 / 10 / 11 / 6 | **138 / 8 / 3 / 1** — replies at distance 1 |
| utterances | 630 | 666 |
| `id_leakage` | 16.03 % | **9.31 %** |
| closures / claims | 45 / 54 | 43 / 55 |
| degraded | 4.43 % | 6.21 % |
| **activation count** | — | **7** |

**Honest reading (A6, recorded):** the mechanism works — lexical answerhood jumped +27 points,
proximity +27, replies now overwhelmingly at distance 1, the question count fell (fewer rhetorical
questions), and id leakage nearly halved. Disclosed regressions: `reply_was_question_ratio` up
slightly (13.7 %→14.7 %), degraded rate up (4.43 %→6.21 %), closures 45→43. Single seed, one
provider, no thresholds; `answered_lexical` is a proxy.

**Checks (auditor round).** ruff check/format clean (280 files); `mypy --strict` clean (98 files);
unit/contract/e2e **1527 passed**; integration+concurrency **199 passed** (shim; the sandbox
Docker-Reaper block is environment-only); `make audit` 0 fail; scope OK.

**Human approval.** `approvals.mjs merge-approve` record `M-mxzf5vvm-8a09`, `--by human`, note:
standing owner delegation 2026-12-21 (+ owner direction 2026-12-22 run-quality roadmap); D74 Round
138 PASS. `merge-gate.sh --require-human-approval feature/d74-question-followthrough` → `OK`.

**Merge record (no post-merge audit).** Merge commit `6935980eccccac20e5b2b100605fc040a77b0bf9`
(`--no-ff` of `feature/d74-question-followthrough` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d74-question-followthrough^{tree}
# trees identical (checked at merge)
$ git diff --name-only e39e4f3..6935980
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `944036c..6935980`.

**Post-merge.** `.worktrees/d74-question-followthrough` removed; branch
`feature/d74-question-followthrough` deleted; `.worktrees/chore-d74` (branch `chore/d74`) created;
**cleanup-D74 opened**.

---

---


---

## cleanup-D74 acceptance and merge record (architect, cleanup Round 139)

**Auditor verdict.** `AUDIT_REPORT.md` Round 139 (`Gate: cleanup-D74`), audited commit
`4dcee9d9380a4fb5f03b136a1987e2926ecdf802`, branch tip
`c467c8421006fe9536cc67d523a855127db30b6e` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, benchmark-neutral. Single audit round.

**Cleanup scope.** Tests/register-only, benchmark-neutral (`22e7f1a`, `4dcee9d`): additive D74
merge/target tests in `tests/unit/test_d74_question_followthrough.py` (+46), `TECH_DEBT.md`
(+**TD-158**..**TD-164** candidates, D74-shifted refs) and `CLEANUP_ANSWERS.md` (`Verdict: READY`,
`Benchmark: neutral`), plus `AUDIT_REPORT.md`. No `src/**`, `benchmarks/harness/**`, generated
artefact, fixture, dependency, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md` change.

**Human approval.** `approvals.mjs merge-approve` record `M-mxzfcv52-53ca` (`--gate cleanup-D74`),
approved by **human** under the **standing owner delegation of 2026-12-21 (+ owner direction
2026-12-22 run-quality roadmap)**, bound to `chore/d74@c467c8421006fe9536cc67d523a855127db30b6e`;
`merge-gate.sh --require-human-approval chore/d74` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `f09aafc776b602af9b4f1adc25038438cd3867ef`
(`--no-ff` of `chore/d74` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d74^{tree}
# trees identical (checked at merge)
$ git diff --name-only 4dcee9d..f09aafc
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `ffc6569..f09aafc`.

**Post-merge.** `.worktrees/chore-d74` removed; branch `chore/d74` deleted; cleanup-D74 merged;
**D75 opened** (run-quality roadmap #5).

---

---

# D75 (active) — Staggered activation: per-tick active budget (run-quality roadmap #5)

**Purpose (owner direction 2026-12-22):** the D56 20-agent probe slept 10 ticks (routine only) and
then woke 15–20 agents every tick — a phase transition, not a pacing. The cap that exists
(`cognitive_budget`, default 160) never bites at 20 agents, and `ab_external` never passed a
scheduler at all. Make the per-tick active set **bounded and recorded** so a quiet world paces its
day instead of stampeding; keep every knob visible to the manifest (D72). **Behaviour gate →
recorded pair.**

**Decisions (architect, 2026-12-23 at promotion):**

- **D75-D1 — one per-tick active budget, owned by the engine setting.** Make the per-tick active
  budget a real, documented setting — either reuse `Settings.cognitive_budget` / the
  `ActivationScheduler` budget as the per-tick active cap with a default that bites at 20 agents,
  or add an explicit `Settings.max_active_per_tick` — with a validated default (e.g. a small
  per-tick cap such as 6–8 at 20 agents, or `max(1, ceil(N·f))`; the implementer picks, records
  the value, and states why). `benchmarks/harness/ab_external.py` must pass the scheduler/setting
  (today it never passes one, so the probe ran the 160 default), and the summary records the knob
  and the per-tick activation counts. `socius bench`'s `activation` ablation keeps its deliberate
  over-budget behaviour (`10_000`).
- **D75-D2 — pacing, not silence.** The cap governs the **active** set after the need-driven wake;
  ticks 0–9 stay routine-only at ~0.1–0.2 s / 0 tokens (that is the D56 routine doing its job), and
  the capped active set is priority-ordered deterministically (existing `activate` sort: forced
  first, score desc, key) so which N of 20 wake first is reproducible; agents over the cap become
  deferred and emit their `RoutineRecord` (D56). Anti-starvation deadlines and the signal weights
  are **not** changed (`test_activation_signals.py:165-174` stays green).
- **D75-D3 — the manifest sees it.** The default constant moves → `behaviour_sha256` (D72 hashes
  the activation `cognitive_budget`/threshold/weights/max-silence knobs) must move → V6 reports
  `pair_required` naming the hash; the prompt text itself is unchanged (`system_prompt_sha256`,
  `mock_context_sha256` unchanged). If a new `max_active_per_tick` setting is added instead of
  reusing `cognitive_budget`, **add it to D72's `behaviour_sha256` inputs** and pin that with a
  test — a behaviour knob the manifest cannot see is exactly what D72 closed.
- **D75-D4 — recorded pair.** 80-tick pair on the D74 protocol (`scale-20-42`, seed 42,
  `--batch-size 16`, `--pause 0`, `--system2-every 5`, declared budget with the stop rule;
  base = the D74 treatment arm `6935980`'s state — `ab-armB-d74` (same `src`/harness — verify the
  `git diff` is empty, D74's own base-reuse precedent) or a fresh base arm, recorded; treatment at
  the implementation commit; `deepseek-flash`, resolved model id, `dirty=false`). Report: the
  per-tick active-count histogram (the main outcome: no tick with 15–20 active if the cap is 6–8),
  `routine_per_tick`, `agents_silent`, tick duration p50/p95, turns/tokens, degraded rate,
  closures/claims, `id_leakage`, `answered_lexical@5` (D74's gains must not collapse), activation
  count — numbers, no thresholds.
- **D75-D5 — no thresholds; negatives recorded.** A regression (e.g. more silent agents, fewer
  closures, D74's answerhood dropping) is recorded as a negative result, not hidden.

## Where this gate starts (read from the tree 2026-12-23, `main` @ `6935980`, surveyor reference)

- `orchestrator/activation.py`: anti-starvation `deadline = max_silence_ticks(10) + crc32(agent)%10`
  (`:181-184`, `max_silence_ticks` `:70`); `cognitive_budget` default **160** (`:69`) — the cap at
  `:118-137` sorts forced-first / score-desc / key and only bites above the budget; needs-driven
  wake (`:249-262`, `NEED_WEIGHT = 1.0`) is why nothing crosses the threshold until ~tick 10.
- `TickEngine` defaults to `ActivationScheduler()` with no argument (`tick_engine.py:270`);
  `ab_external.py` never passes a scheduler (`:718-729`) — the D56/D71 probes ran the inert 160
  default. `socius bench` passes `_scheduler` (raising the budget to 10,000 for the `activation`
  ablation), `scale.py` passes one, `create_engine`/`socius run` pass `Settings.cognitive_budget`.
- Over-budget agents become deferred and emit a `RoutineRecord` (D56, `tick_engine.py:1716-1734`).
- Pins: `tests/unit/test_activation_signals.py:165-174` (weights/threshold), `:105-150`
  (`cognitive_budget=3/1`), `tests/unit/test_d56_routine_tick.py:459-513` (budget cap +
  `Settings.cognitive_budget == 160`), `tests/unit/test_d36_tick.py:157-169` (deadline formula),
  `tests/unit/test_d56_ab_scale.py:307-313` (scale `_scheduler` source pin), D72's
  `behaviour_sha256` tests (`test_prompt_manifest.py:158-261`).
- D74 pair baseline: `ab-armB-d74` — 982 turns, 61 degraded (6.21 %), 7,696,154 tokens,
  `answered_lexical@5` 69.5 %, `id_leakage` 9.31 %, activation per tick unpaced (15–20 after wake
  in the D56/D71 arms).

## D75-T1. The budget setting + harness wiring (D1/D2)

The per-tick active cap (reusing `cognitive_budget` or a new validated `max_active_per_tick`),
default that bites at 20 agents, `ab_external` passes it and records it (summary + matrix spec),
deterministic ordering preserved (`activat` sort), deferred agents still emit routine records,
`bench` ablation semantics intact; unit tests for cap behaviour (N active, N deferred, priority
order, re-run identical), settings validation, and the benchmark wiring.

## D75-T2. Manifest visibility (D3)

The default moves `behaviour_sha256` (or the new knob is hashed into it and pinned); prompt hashes
unchanged; `pair_required` names the changed hash; tests.

## D75-T3. Recorded pair + pacing metrics (D4/D5)

The 80-tick pair; the per-tick active histogram/`routine_per_tick`/`agents_silent`/duration p50-p95,
turns/tokens, degraded, closures/claims, `id_leakage`, `answered_lexical@5`, activation count,
negatives disclosed.

## D75-T4. Evidence + suites

`AUDIT_ANSWERS.md` A1–A9; ruff/mypy/suites/`make audit` 0 fail/scope OK.

## Evidence format for this gate

- **A1** the budget setting/knob (+ default, validation, ordering determinism, deferred routine);
- **A2** `ab_external` wiring + summary recording; `bench` ablation intact;
- **A3** manifest: `behaviour_sha256` moved (and the new knob hashed), prompt hashes unchanged,
  `pair_required`;
- **A4** the recorded pair: commands/budget/flags/dirty, the per-tick active histogram and the
  metric tables base → treatment, activation count, negatives;
- **A5** no-regression suites/lint/mypy/audit + the pins;
- **A6** honest reading (single seed, one provider; what a cap does and does not fix — ticks 0–9
  stay routine-only; a cap trades burst for pacing; no thresholds);
- **A7** scope boundary (`check-role-scope.sh`, no D76+ scope, no new deps);
- **A8** digest/back-compat (prompt unchanged; digests change because the active set changes —
  disclosed; historical arms untouched);
- **A9** tech-debt observations (not fixed in-gate).

## Out of scope

Changing `SIGNAL_WEIGHTS`, `DEFAULT_THRESHOLD`, `NEED_WEIGHT` or the anti-starvation formula;
forcing a wake during ticks 0–9 (needs-driven wake stays); D76 S2 contract; D77 probe; thresholds;
a second provider; changing `bench`'s ablation budget; a time-based/real-time scheduler.

## Definition of done

A1–A9 hold; one documented, validated per-tick active budget visible in the manifest, wired
through `ab_external` and recorded in the summary; deterministic capped activation with deferred
routine records; the recorded 80-tick pair with the per-tick histogram and metric tables, activation
count and negatives; suites/lint/mypy/`make audit` green; the auditor's PASS is the only thing that
closes D75.

---

## D75 acceptance and merge record (architect, Round 140) — run-quality roadmap #5

**Auditor verdict.** `AUDIT_REPORT.md` Round 140 (`Gate: D75`), audited commit
`42a84f0eb10ac2ceefed5be5ddcd58d2539549ea`, branch tip
`b085feab08febe3541f40108c48059194a3cb4a2` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`.

**What shipped:**
- **T1 / D1–D2 per-tick active budget** — `Settings.cognitive_budget` and
  `ActivationScheduler.cognitive_budget` now default to **8** (validated `>= 1`, bool/non-int
  rejected), the deterministic forced-first / score-desc / agent-key order is unchanged, over-cap
  agents are deferred with `budget_capped(...)` reasons and still emit deterministic D56
  `RoutineRecord`s; signals/threshold/need weight/anti-starvation untouched.
- **Harness wiring** — `ab_external.py` resolves and passes the scheduler, exposes
  `--cognitive-budget`, accepts `cognitive_budget` in matrix specs, and records an additive
  `activation_scheduler` block (knob, per-tick active list, histogram, max, ticks at cap);
  `socius bench`'s activation ablation keeps 10,000.
- **T2 / D3 manifest** — the pair moves **only `behaviour_sha256`**
  (`pair_required`, `changed_hashes == ["behaviour_sha256"]`), prompt/mock hashes byte-identical —
  D72's classifier catching exactly the behaviour-only change it was built for.
- **T3 / D4 recorded 80-tick pair** — treatment `ab-armB-d75` (`7557b40`, `dirty=false`,
  `DeepSeek-V4.1-Flash`, 80/80 ticks, 12 M budget / **3,925,699** used, `--cognitive-budget 8`),
  baseline `ab-armB-d74` (same `src`/harness verified by `git diff`):

| metric | base (`ab-armB-d74`) | treatment (`ab-armB-d75`) |
|---|---|---|
| active-per-tick histogram | 0:10, 5..20 spread up to **20** (40 ticks with 15–20 active) | 0:10, 3–8 only, **60/80 ticks at cap 8** |
| max active / ticks > 8 | 20 / 65 | **8 / 0** |
| `mean_activation_ratio` | 0.6138 | **0.3331** |
| routine records | 618 | 1067 |
| turns | 982 | **533** |
| tokens | 7,696,154 | **3,925,699** (halved) |
| degraded | 61 (6.21 %) | **12 (2.25 %)** |
| tick p50 / mean / p95 ms | 18,729 / 19,153 / 40,625 | **9,546 / 11,492 / 28,619** |
| closures / claims / precision | 43 / 55 / 0.78 | 35 / 49 / 0.71 |
| `answered_lexical@5` / `answered_any@5` | 69.5 % / 78.9 % | 65.3 % / 71.2 % (down) |
| `id_leakage` | 9.31 % | 14.86 % (up) |
| `agents_silent` | 0 | 0 |
| **feature firing** | — | **60/80 ticks at cap; activation count 60** |

**Honest reading (A4/A6, recorded):** the pacing works — max active 20 → 8, 65 ticks above the cap
→ 0, mean activation ratio 0.61 → 0.33, tokens **halved**, degraded rate **6.2 % → 2.3 %**, tick
p95 40.6 s → 28.6 s. Negatives disclosed (6 of 19 outcomes): fewer turns mean fewer closures
(43 → 35), lower claims precision (0.78 → 0.71), `answered_lexical@5` down 4.2 pt, `id_leakage`
up (9.3 % → 14.9 %), `claims_completed_tasks` down. Ticks 0–9 remain routine-only (10 ticks,
0 tokens) — the cap paces the awake phase, it does not change the needs-driven wake. No thresholds.

**Checks (auditor round).** ruff check/format clean (282 files); `mypy --strict` clean (98 files);
unit/contract/e2e **1565 passed**; integration+concurrency **199 passed**; `make audit` 0 fail;
scope OK; mock re-stamp at `7557b40` (only `commit`/`wall_s` moved — 3-agent demo is below cap 8).

**Human approval.** `approvals.mjs merge-approve` record `M-mxzgr147-0d4e`, `--by human`, note:
standing owner delegation 2026-12-21 (+ owner direction 2026-12-22 run-quality roadmap); D75 Round
140 PASS. `merge-gate.sh --require-human-approval feature/d75-activation-pacing` → `OK`.

**Merge record (no post-merge audit).** Merge commit `b5388256b0f0d76e5871b3f9cd98c38e8250fdd4`
(`--no-ff` of `feature/d75-activation-pacing` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d75-activation-pacing^{tree}
# trees identical (checked at merge)
$ git diff --name-only 42a84f0..b538825
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `1879c81..b538825`.

**Post-merge.** `.worktrees/d75-activation-pacing` removed; branch `feature/d75-activation-pacing`
deleted; `.worktrees/chore-d75` (branch `chore/d75`) created; **cleanup-D75 opened**.

---

---


---

## cleanup-D75 acceptance and merge record (architect, cleanup Round 141)

**Auditor verdict.** `AUDIT_REPORT.md` Round 141 (`Gate: cleanup-D75`), audited commit
`d1355b56b8b3c2d656cec8d06d64178741d54bec`, branch tip
`592dbbbae180fefdd4ba566583c3d83b51d8da97` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, benchmark-neutral. Single audit round.

**Cleanup scope.** Tests/register-only, benchmark-neutral (`1bf71ee`, `d1355b5`): additive pacing
fallback test in `tests/unit/test_d75_ab_pacing.py` (+10), `TECH_DEBT.md` (+**TD-165**..**TD-171**
candidates, D75-shifted refs) and `CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`),
plus `AUDIT_REPORT.md`. No `src/**`, `benchmarks/harness/**`, generated artefact, fixture,
dependency, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md` change.

**Human approval.** `approvals.mjs merge-approve` record `M-mxzgz53d-6587` (`--gate cleanup-D75`),
approved by **human** under the **standing owner delegation of 2026-12-21 (+ owner direction
2026-12-22 run-quality roadmap)**, bound to `chore/d75@592dbbbae180fefdd4ba566583c3d83b51d8da97`;
`merge-gate.sh --require-human-approval chore/d75` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `56074fd925b31be9b82ada556b7e55afec2006c1`
(`--no-ff` of `chore/d75` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d75^{tree}
# trees identical (checked at merge)
$ git diff --name-only d1355b5..56074fd
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `80760e9..56074fd`.

**Post-merge.** `.worktrees/chore-d75` removed; branch `chore/d75` deleted; cleanup-D75 merged;
**D76 opened** (run-quality roadmap #6).

---

---

# D76 (active) — S2 short-horizon social updating (run-quality roadmap #6)

**Purpose (owner direction 2026-12-22):** in the recorded 20-agent probes S2 committed **only
`REFLECTION`** proposals (D74: 6 committed / 8 rejected; D75: 5 committed / 10 rejected — 9 ×
`E_EVIDENCE_UNRESOLVED`, 1 × `E_REF_UNKNOWN_AGENT`) and the trust graph stayed frozen
(`relationship_deltas 0`). Two structural reasons: the S2 contract that documents the
`RELATIONSHIP_DELTA` payload is **never sent** to `json_schema` providers (`_contract_hint()` returns
`""` when `supports_json_schema` is True), and nothing tells the model that `scope` must be `AGENT`
for agent-scoped kinds or **which evidence keys exist in the snapshot** (`_evidence_resolves` requires
keys that are graph node keys in `ctx`). Make the S2 payload/evidence contract visible in the S2
**context** so `json_schema` providers can actually satisfy it; measure whether relationship deltas
commit. **Prompt/context gate → recorded pair.**

**Decisions (architect, 2026-12-23 at promotion):**

- **D76-D1 — S2 payload + evidence contract in the S2 context (not just the hint).** Add a compact
  contract block to the S2 context (`ContextBuilder.build(..., mode="S2")`, `S2_BUDGET = 3200`)
  covering: the allowed kinds and, for each, the exact `payload` fields — `RELATIONSHIP_DELTA`:
  `{"target_key": "a:<agent>", "trust_delta": -1..1, "affinity_delta": -1..1, "reason": "<≤400>"}`;
  `TASK_CREATION` (already documented in the hint — restate briefly); `REFLECTION` (summary only);
  **`scope: "AGENT"` with an `agent_id` for agent-scoped kinds** (the cause of `E_UNSUPPORTED_KIND`);
  and the **`evidence_keys` rule**: keys must be node keys visible in this context (list the
  snapshot's evidence-eligible keys or say exactly which line kinds the model may cite), because
  `_evidence_resolves` rejects any key not in `ctx.nodes`. If the S2 context currently hides event
  keys the model would need to cite, show them (e.g. the event key beside the `ZDARZ` line in S2
  mode — the implementer checks and discloses). A short `S2_SYSTEM_PROMPT` clause mirrors the
  scope/evidence rule. The block must be **provider-visible for `json_schema` providers** (that is
  the whole point: the existing `_contract_hint` is not sent when `supports_json_schema` is True).
- **D76-D2 — S2 diagnostics the gate reports.** Per-kind committed counts, rejected count + reasons
  (`E_EVIDENCE_UNRESOLVED`, `E_UNSUPPORTED_KIND`, `E_REF_UNKNOWN_AGENT`, …) — the summary already
  has `s2.committed`/`rejected`/`rejection_reasons`; add per-kind committed counts and the calls /
  skipped counters (D71) if missing. Baseline recorded: D74 6/14 committed (all REFLECTION), 8
  `E_EVIDENCE_UNRESOLVED`; D75 5/15 committed (all REFLECTION), 9 `E_EVIDENCE_UNRESOLVED` +
  1 `E_REF_UNKNOWN_AGENT`; `relationship_deltas 0` in both.
- **D76-D3 — manifest sees it.** The S2 context block and/or `S2_SYSTEM_PROMPT` move
  `mock_context_sha256.s2_turn_0` and/or `s2_system_prompt_sha256` → `pair_required` with the
  changed hashes named; `behaviour_sha256` unchanged; the D72 mock already renders `s2_turn_0`, so
  the block must appear there.
- **D76-D4 — recorded pair.** 80-tick pair on the D75 protocol (`scale-20-42`, seed 42,
  `--batch-size 16`, `--pause 0`, `--system2-every 5`, default cognitive budget 8, declared budget
  with the stop rule; base = `ab-armB-d75` if `src`/harness diff is empty for the non-S2 path —
  verify and record — or a fresh base arm; treatment at the implementation commit;
  `deepseek-flash`, resolved model id, `dirty=false`). Outcome metrics: **committed
  `RELATIONSHIP_DELTA` count and `relationship_deltas` in the trust-graph block** (0 → n?),
  S2 committed/rejected by kind and reason, plus the standard tables (turns/tokens/degraded/
  closures/`answered_lexical@5`/`id_leakage`) — numbers, no thresholds.
- **D76-D5 — no thresholds; negatives recorded.** If relationship deltas still do not commit, that
  is a recorded negative result with the rejection reasons; no forcing of proposals, no changing the
  validation bounds to make them pass, no prompt-tuning loops on the metric.

## Where this gate starts (read from the tree 2026-12-23, `main` @ `56074fd`)

- **The contract hint is not sent to `json_schema` providers**: `_contract_hint()` returns `""` when
  `capabilities.json_schema` is True (`orchestrator/synthesizer.py:474-486`); the probes' provider
  reports `json_schema: True`. `_S2_CONTRACT_HINT_TEMPLATE` (`:55-71`) lists the kinds and documents
  only `TASK_CREATION`'s payload; `RELATIONSHIP_DELTA`'s payload (`{target_key, trust_delta,
  affinity_delta, reason}`, `synthesizer.py:540-563`, dispatched `:666-681`) is never shown;
  `System2Proposal.payload` is a free-form dict (`domain/decision.py:596`).
- **Evidence rule**: `_evidence_resolves` (`synthesizer.py:495-498`) requires **every cited key to be
  a node key in `ctx`** (`{n.key for n in ctx.nodes}`), and the reject is
  `E_EVIDENCE_UNRESOLVED` ("evidence keys are not in the snapshot", `:309-311`); `claimed` must be
  non-empty to be rejected (empty is allowed). `S2_SYSTEM_PROMPT` (`:46-51`) says nothing about
  scope or evidence; `validated_actions_for` rejects `scope != AGENT` / `GLOBAL_EVENT` with
  `E_UNSUPPORTED_KIND` (`:648-655`).
- **S2 context**: `ContextBuilder.build(ctx, agent_key, mode="S2")` (`synthesizer.py:289`) with
  `S2_BUDGET = 3200` (`context_builder.py:29`); the D72 mock renders `s2_turn_0`; S2 cadence
  `should_run = tick % every_n_ticks == 0 or facts_seen >= facts_threshold` (defaults 10 / 20,
  `synthesizer.py:151-152,200`); `--system2-every 5` is the probe setting (D71).
- **Observed S2 results**: D74 arm 14 calls / 6 committed (all `REFLECTION`) / 8 rejected
  `E_EVIDENCE_UNRESOLVED`; D75 arm 15 calls / 5 committed (all `REFLECTION`) / 10 rejected
  (9 `E_EVIDENCE_UNRESOLVED`, 1 `E_REF_UNKNOWN_AGENT`); `society.trust_graph.relationship_deltas` 0
  in both (nodes 20, edges 19 — the fixture chain).
- Pins: `tests/unit/test_d38_s2.py` (RELATIONSHIP_DELTA commit/reject semantics),
  `tests/unit/test_d47_narrator_plans.py:221` (the hint kind string), `test_synthesizer.py`,
  `test_prompt_manifest.py:203-230` (S2 prompt/hint movement), `test_d56_ab_scale.py:239-300`
  (summary `s2` block shape).

## D76-T1. The S2 context contract block + prompt clause (D1)

Context block in S2 mode (all kinds' payloads, `scope: AGENT` + `agent_id`, the `evidence_keys`
rule with the visible-key basis — and show the keys if they are not rendered); `S2_SYSTEM_PROMPT`
clause; tests: the block renders in `s2_turn_0` for a json_schema provider, states the
RELATIONSHIP_DELTA fields and the scope/evidence rule, and names keys that would resolve.

## D76-T2. S2 diagnostics (D2)

Per-kind committed counts + calls/skipped/rejected-reasons in the summary; baseline recorded.

## D76-T3. Manifest + recorded pair (D3/D4)

`pair_required` with the changed hashes named (`mock_context_sha256.s2_turn_0` and/or
`s2_system_prompt_sha256`); the 80-tick pair; the relationship-delta outcome, S2 committed/rejected
by kind and reason, the standard metric tables, activation count, negatives recorded.

## D76-T4. Evidence + suites

`AUDIT_ANSWERS.md` A1–A9; ruff/mypy/suites/`make audit` 0 fail/scope OK.

## Evidence format for this gate

- **A1** the S2 context contract block + `S2_SYSTEM_PROMPT` clause (+ tests that a `json_schema`
  provider path receives it);
- **A2** the `evidence_keys` basis (what keys a proposal can validly cite; the block names them or
  says exactly where they are shown);
- **A3** S2 diagnostics (per-kind committed, rejected reasons, calls/skipped);
- **A4** manifest `pair_required` with changed hashes + `behaviour_sha256` unchanged;
- **A5** the recorded pair: commands/budget/flags/dirty, relationship deltas (0 → n?), S2
  committed/rejected by kind/reason, standard tables, activation count, negatives;
- **A6** no-regression suites/lint/mypy/audit + the pins;
- **A7** honest reading (single seed, one provider; what an S2 contract can and cannot change; if
  deltas still do not commit, the reason from the diagnostics);
- **A8** scope boundary (`check-role-scope.sh`, no D77+ scope, no new deps);
- **A9** tech-debt observations (not fixed in-gate).

## Out of scope

Changing the S2 cadence default; changing `RELATIONSHIP_DELTA`/`TASK_CREATION` validation bounds or
the evidence rule to make proposals pass; forcing proposals; new S2 kinds; `facts_threshold`;
D77 verification probe; thresholds; a second provider; touching the trust-graph metric itself.

## Definition of done

A1–A9 hold; the S2 context (not just the hint) exposes the per-kind payload contract, the scope rule
and the evidence rule to `json_schema` providers, with the prompt clause; S2 diagnostics report
per-kind committed and rejection reasons; the manifest is `pair_required` naming the changed S2
hashes; the recorded 80-tick pair reports relationship deltas and S2 outcomes honestly (a zero is a
negative result); suites/lint/mypy/`make audit` green; the auditor's PASS is the only thing that
closes D76.

---

## D76 acceptance and merge record (architect, Round 142) — run-quality roadmap #6

**Auditor verdict.** `AUDIT_REPORT.md` Round 142 (`Gate: D76`), audited commit
`cdb07cb92a02d67c8a0137dcb5943895f2192852`, branch tip
`82b22879ed34e11f1c26115ed297594d48e21589` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, `Blockers: none`.

**What shipped:**
- **T1 / D1 S2 context contract** — the S2 payload/scope/evidence contract now lives in the S2
  **context** (`mode="S2"`, so `json_schema` providers actually receive it in the user message; the
  old `_contract_hint` is still not sent to them): `RELATIONSHIP_DELTA` payload
  `{target_key, trust_delta, affinity_delta, reason}` with bounds, `scope: "AGENT"` + `agent_id`,
  the `evidence_keys` rule (keys must be node keys visible in the context) with the visible-key
  basis; mirrored by an `S2_SYSTEM_PROMPT` clause.
- **T2 / D2 diagnostics** — additive per-kind S2 summary block: `committed_by_kind`, rejected
  reasons, calls/skipped/barrier_skipped.
- **T3 / D3 manifest** — `pair_required`, `changed_hashes == ["mock_context_sha256.s2_turn_0",
  "s2_contract_hint_sha256", "s2_system_prompt_sha256"]`, `behaviour_sha256` unchanged, S1 prompt
  and schema hashes unchanged; mock re-stamped at `6daf7cc` (only `commit`/`wall_s` moved).
- **T4 / D4 recorded 80-tick pair** — treatment `ab-armB-d76` (`6daf7cc`, `dirty=false`,
  `DeepSeek-V4.1-Flash`, `json_schema: true`, 80/80 ticks, 12 M budget / **3,818,626** used,
  `scale-20-42`, seed 42, `--s2 --system2-every 5 --batch-size 16 --pause 0 --cognitive-budget 8`),
  baseline `ab-armB-d75`:

| metric | base (`ab-armB-d75`) | treatment (`ab-armB-d76`) |
|---|---|---|
| S2 calls / committed / rejected | 15 / 5 / 10 | **14 / 14 / 0** |
| S2 rejection reasons | 9 `E_EVIDENCE_UNRESOLVED`, 1 `E_REF_UNKNOWN_AGENT` | **{}** |
| S2 committed kinds | 5 `REFLECTION` | **14 `REFLECTION`** |
| **committed `RELATIONSHIP_DELTA` / `relationship_deltas`** | 0 / 0 | **0 / 0 — NEGATIVE RESULT (disclosed)** |
| turns / degraded | 533 / 12 (2.25 %) | 517 / 8 (**1.55 %**) |
| tokens | 3,925,699 | 3,818,626 |
| closures / claims | 35 / 49 | **40 / 52** |
| `answered_lexical@5` | 65.3 % | 63.2 % |
| S1 `id_leakage` / S2 summary `id_leakage` | 48/323 / 1/5 | 39/322 / **9/14** (S2 worse) |
| actions `IMPROVISE` | 7 | 0 |
| activation max / ticks at cap | 8 / 60 | 8 / 60 |
| **feature firing** | — | **contract visibility: `E_EVIDENCE_UNRESOLVED` 9 → 0, S2 commits 5/15 → 14/14; the target feature (`RELATIONSHIP_DELTA`) fired 0 times** |

**Honest reading (A5/A7, recorded):** the contract-visibility fix worked — every S2 call now
commits and the evidence rejections disappeared (9 → 0) — but the model still chose `REFLECTION`
on all 14 calls; no `RELATIONSHIP_DELTA` proposal was ever made, so the trust graph stays at the
fixture chain (20 nodes / 19 edges / 0 deltas). Recorded as the negative result D76-D5 anticipated;
no validation bound was loosened, no proposal forced, no cadence change. Side effects disclosed:
degraded rate improved (2.25 % → 1.55 %), closures 35 → 40, S2 summaries now leak ids more often
(1/5 → 9/14 — the S2 text also carries `loc_*`/`agent_*` keys); `IMPROVISE` 7 → 0.

**Checks (auditor round).** ruff check/format clean (284 files); `mypy --strict` clean (98 files);
unit/contract/e2e **1586 passed**; integration+concurrency **199 passed**; `make audit` 0 fail;
scope OK.

**Human approval.** `approvals.mjs merge-approve` record `M-mxzibgos-2fdd`, `--by human`, note:
standing owner delegation 2026-12-21 (+ owner direction 2026-12-22 run-quality roadmap); D76 Round
142 PASS. `merge-gate.sh --require-human-approval feature/d76-s2-relationship` → `OK`.

**Merge record (no post-merge audit).** Merge commit `32ec76b72f7aa6404a8f1a9d3828bf27014111d8`
(`--no-ff` of `feature/d76-s2-relationship` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d76-s2-relationship^{tree}
# trees identical (checked at merge)
$ git diff --name-only cdb07cb..32ec76b
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `8fe8eae..32ec76b`.

**Post-merge.** `.worktrees/d76-s2-relationship` removed; branch `feature/d76-s2-relationship`
deleted; `.worktrees/chore-d76` (branch `chore/d76`) created; **cleanup-D76 opened**.

---

---


---

## cleanup-D76 acceptance and merge record (architect, cleanup Round 143 → 144)

**Auditor verdict.** `AUDIT_REPORT.md` Round 144 (`Gate: cleanup-D76`), anchored at commit
`0b2fc6dfa83d01292e88d3b46bbdc47effcd53ff`, branch tip
`e246a766d3cd71c4bb63538aa5e29109b2150fe1` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, benchmark-neutral. Round 143 PASSed on the content commit;
the loop then re-ran the auditor once because the cleaner's SHA-record commit touched
`CLEANUP_ANSWERS.md` (the parked `report_is_current` allowlist nit — same as cleanup-D55); Round 144
anchored at `0b2fc6d` and the loop went `merge-ready`.

**Cleanup scope.** Tests/register-only, benchmark-neutral (`7df14b5`, `0b2fc6d`): additive S2
`UNKNOWN`-kind fallback test (TD-178) in `tests/unit/test_d76_ab_s2_diagnostics.py`, `TECH_DEBT.md`
(+**TD-172**..**TD-178** candidates/one rejected, D76-shifted refs) and `CLEANUP_ANSWERS.md`
(`Verdict: READY`, `Benchmark: neutral`), plus `AUDIT_REPORT.md`. No `src/**`, `benchmarks/harness/**`,
generated artefact, fixture, dependency, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md` change.

**Human approval.** `approvals.mjs merge-approve` record `M-mxzilh5e-0ac7` (`--gate cleanup-D76`),
approved by **human** under the **standing owner delegation of 2026-12-21 (+ owner direction
2026-12-22 run-quality roadmap)**, bound to `chore/d76@e246a766d3cd71c4bb63538aa5e29109b2150fe1`;
`merge-gate.sh --require-human-approval chore/d76` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `c74b68afc6e4a0284c61e38cbb43dff262f528a1`
(`--no-ff` of `chore/d76` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d76^{tree}
# trees identical (checked at merge)
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `06d6fbd..c74b68a`.

**Post-merge.** `.worktrees/chore-d76` removed; branch `chore/d76` deleted; cleanup-D76 merged;
**D77 opened** (run-quality roadmap #7 — the verification probe; closes the roadmap).

---

---

# D77 (active) — Verification probe at protocol v2 (run-quality roadmap #7 — closes the roadmap)

**Purpose (owner direction 2026-12-22):** the roadmap's closing measurement. Re-run the **D71
protocol** with everything from D73–D76 in the tree and compare against the D71 baseline arms in one
honest table: which changes moved the run-quality numbers, which did not (D76's relationship-delta
negative is expected to persist), and what stays open for the future. **Measurement gate — no
product code change, no prompt change.**

**Decisions (architect, 2026-12-23 at promotion):**

- **D77-D1 — protocol (the D71 protocol, unchanged):** 20 agents on `scenarios/scale-20.json`, seeds
  **42 and 43**, **40 ticks** each via `--matrix`, `--batch-size 16`, `--pause 0`,
  `--system2-every 5`, `--cognitive-budget 8` (D75's default), declared budget **≤ 2.6 M tokens per
  arm** with the stop rule, serial `--workers 1` (host Neo4j 5.26 Community cannot `CREATE DATABASE`
  — reason recorded per D71-D4/V6), `deepseek-flash` with the resolved model id, `dirty=false`,
  post arms committed under `benchmarks/results/external/d77-scale-probe/` (matrix spec, both
  summaries, matrix summary; traces gitignored). With D75's pacing a 40-tick arm should fit the
  2.6 M cap (D71's arms stopped at 36/40 because the cap-160 burst burned 2.6 M in 36 ticks);
  report the used tokens and `budget_ok`/`incomplete` honestly either way.
- **D77-D2 — the baseline is the D71 arms (reused, not re-run):** `d71-scale-probe/B_d71_s42` /
  `B_d71_s43` (commit `b58261c`, 36/40 ticks each, 2.6 M cap hit) — verify the summaries are
  untouched and cite their hashes. Because the baseline arms are 36/40 ticks and the post arms
  target 40/40, the comparison discloses the horizon difference and, where a metric is
  tick-sensitive (turns, tokens, closures, thread counts), also reports **36-tick-matched** values
  (the D77 arms' first 36 ticks or the D71 arms' per-tick rates) so the delta is not a horizon
  artefact.
- **D77-D3 — the roadmap close-out table (the deliverable).** One table, D71 baseline → D77 post
  (both seeds, pooled where honest): `id_leakage` (D73), `answered_lexical@5` / `answered_any@5` /
  `reply_was_question` / `tick_distance` (D74), per-tick active histogram / `max_active` /
  `ticks_at_cap` / `mean_activation_ratio` (D75), S2 calls / committed / committed by kind /
  rejected reasons / `relationship_deltas` (D76), `agents_silent` / fairness, degraded rate, turns,
  tokens, closures/claims, `distinct_opener_ratio`/`six_gram_reuse`, `name_match_ratio`. Plus the
  **feature-firing column**: for each of D73–D76, did its feature fire in this sample (a count:
  names rendered / questions answered / ticks at cap / S2 kinds), a zero being a negative result.
- **D77-D4 — honest reading + roadmap close-out.** What moved, what did not, what regressed; the
  standing caveats (two seeds, one provider, one world, 40 ticks = 2 world-days; `answered_lexical`
  is a proxy; the D71 baseline ran the old uncapped activation so the comparison confounds D75's
  cap with the rest — disclose the confound rather than over-claim); the open threads the roadmap
  leaves for the future (recorded in `BACKLOG.md`: **S2 kind choice** — the model picks
  `REFLECTION` even with the contract visible; **id leakage persisting in speech** despite names
  beside keys; D17's second provider still parked).
- **D77-D5 — no code/prompt change in D77 itself.** The only diff is `benchmarks/results/**`
  (the post arms), `docs/engineering/AUDIT_ANSWERS.md` and possibly a tests-only assertion that
  the committed summaries exist/shape-check (if added, additive); manifest pair identical
  (`mock_restamp` not needed — no `src/`/harness change; record the audit result); the D71–D76
  features' own pairs stay the prompt evidence. D77's own activation count = the number of
  roadmap features that fired in the sample (per D3).

## Where this gate starts (read from the tree 2026-12-23, `main` @ `c74b68a`)

- Baseline arms: `benchmarks/results/external/d71-scale-probe/{matrix-spec.json,B_d71_s42/summary.json,
  B_d71_s43/summary.json,matrix-summary.json}` — 20 agents, 40 ticks requested, **36 completed**
  each, 2.6 M cap hit, serial, `batch_size 16`, `pause 0`, `system2_every 5`, commit `b58261c`,
  `dirty=false`, `DeepSeek-V4.1-Flash`. D71's honest numbers: `id_leakage` 19.9 % / 18.1 % of
  utterances (46/231, 35/193), S2 summaries leaking 4/4 in seed 43; 10 routine-only ticks then
  15–20 active per tick; S2 committed 1 REFLECTION / seed, 0 relationship deltas; degraded 4.14 % /
  2.20 %.
- The D73–D76 pairs give the per-gate deltas on the 80-tick single-seed protocol (D73 names:
  `id_leakage` 12.3 % → 16.0 %; D74 questions: `answered_lexical@5` 42.7 % → 69.5 %; D75 pacing:
  max active 20 → 8, tokens halved; D76 S2: commits 5/15 → 14/14, relationship deltas 0) — D77 is
  the **two-seed 40-tick** verification of all four together against the D71 arms.
- Tools: `benchmarks/harness/ab_external.py --matrix` (per-arm `seed`/`ticks`/`database`,
  `--cognitive-budget`, `--system2-every`, `--budget-tokens`, `--batch-size`, `--pause`, `--workers`);
  the D71 matrix spec is the template; the harness already records every D71–D76 metric block in the
  summary (`id_leakage`, `answerhood` v2, `society.fairness`, `activation_scheduler`, `s2.*` + per-kind
  diagnostics, `society.trust_graph`).
- Pins: the committed D71 arms and D73–D76 arms stay untouched; no `src/`/harness change → the
  manifest is unchanged (no `pair_required` for D77); `make audit` 0 fail.

## D77-T1. The post arms (D1)

The matrix spec + command + declared budget; both arms recorded, committed under
`benchmarks/results/external/d77-scale-probe/`; `dirty=false`, resolved model id, budget flags
honest; serial reason recorded.

## D77-T2. The close-out table + feature-firing column (D2–D3)

The D71-baseline vs D77-post table (36-tick-matched where tick-sensitive), the feature-firing
column for D73–D76, the negatives (relationship deltas 0, any id-leakage persistence, any
regression), the confound disclosure (uncapped baseline).

## D77-T3. Honest reading + roadmap close-out (D4)

What moved/held/regressed; what the roadmap proved and what it did not; the open threads recorded
in `BACKLOG.md`; the roadmap marked complete in the index/README at housekeeping.

## D77-T4. Evidence + suites

`AUDIT_ANSWERS.md` A1–A8; `make audit` 0 fail; scope OK; no `src/`/harness change.

## Evidence format for this gate

- **A1** the post arms (commands, budget, flags, `dirty=false`, model, horizon, serial reason) and
  the untouched baseline arms (hashes);
- **A2** the D71 vs D77 table (pooled per seed and 36-tick-matched where tick-sensitive);
- **A3** the feature-firing column for D73–D76 (counts; zeros as negative results);
- **A4** negatives and regressions disclosed; the confound (D71 arms ran the uncapped 160 budget);
- **A5** honest reading + roadmap close-out + open threads in `BACKLOG.md`;
- **A6** no `src/`/harness change → manifest untouched; suites/lint/mypy/audit; historical arms
  untouched;
- **A7** scope boundary (`check-role-scope.sh`);
- **A8** tech-debt observations (not fixed in-gate).

## Out of scope

Any product code, prompt, harness or fixture change; new seeds beyond 42/43; a second provider;
`RELATIONSHIP_DELTA` forcing or prompt-tuning for it (D76's negative stands); thresholds; re-running
or editing the D71–D76 arms; the post-roadmap queue D62+.

## Definition of done

A1–A8 hold; the two 40-tick post arms are committed with honest budget/model flags; the D71-baseline
vs D77-post table with the feature-firing column and the disclosed confounds/negatives; the honest
reading and roadmap close-out recorded; suites/`make audit` green; the auditor's PASS is the only
thing that closes D77 — and with it the **run-quality roadmap**.

---

## D77 acceptance and merge record (architect, Round 146 after Round 145 PARTIAL) — run-quality roadmap complete

**Auditor verdict.** `AUDIT_REPORT.md` Round 146 (`Gate: D77`), audited commit
`7a829c6140c45862f4af79384acebab1603fba02`, branch tip
`6a067df5dfd1d651a1079f8f6629c54cd546b075` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, benchmark: measurement gate — manifest identical to D76
(no re-stamp).

**Round-145 PARTIAL and remediation.** Every substantive number reproduced from the committed
summaries/traces; one evidence cell was wrong — the 36-tick-matched S2 `skipped` count read `126`,
the trace gives **`123`** (s42 62 + s43 61 at tick 35; 137 − 14). `7a829c6` corrected the cell with
its derivation (23 lines of evidence text only); Round 146 PASS.

**What shipped (measurement only — no `src/`/harness/prompt change):**
- **T1 / D1 post arms** — `benchmarks/results/external/d77-scale-probe/`: 20 agents, `scale-20.json`,
  seeds 42/43, **40/40 ticks** each, `--batch-size 16`, `--pause 0`, `--system2-every 5`,
  `--cognitive-budget 8`, 2.6 M/arm declared, **1,666,493 / 1,808,482** used, serial (`workers 1`,
  Community reason), `DeepSeek-V4.1-Flash`, `dirty=false`; D71 baseline arms byte-untouched.
- **T2 / D2–D3 the close-out table (D71 baseline → D77 post; 36-tick-matched where tick-sensitive):**

| metric | D71 baseline (36/40) | D77 post (40/40) | 36-tick matched |
|---|---|---|---|
| turns | 690 | 449 | 385 |
| tokens / tick | 73,689 | **43,437 (−41.1 %)** | — |
| degraded | 3.91 % | 3.56 % | 3.12 % |
| `id_leakage` speech | 19.10 % (81/424) | **25.98 % (66/254)** — worse | 23.15 % |
| `id_leakage` S2 summaries | 4/5 | **1/11** | 1/11 |
| `name_match_ratio` | 0.8774 | **0.9370** | 0.9306 |
| `answered_lexical@5` | 39.34 % | **52.22 %** | 52.44 % |
| `answered_any@5` | 46.45 % | **60.00 %** | 60.98 % |
| `reply_was_question@5` | 15 | 13 | 13 |
| `distinct_opener_ratio` (avg) | 0.2197 | **0.3650** | 0.4163 |
| `six_gram_reuse` (avg) | 0.0107 | 0.0265 | 0.0228 |
| `agents_silent` | 0 | 0 | 0 |
| active max / ticks at cap / mean ratio | 20 / 0 / 0.4791 | **8 / 51 of 80 / 0.2807** | 8 / 43 of 72 / 0.2673 |
| closures / claims (precision) | 49 / 58 (0.8448) | 42 / 58 (0.7241) | 37 / 48 (0.7708) |
| S2 calls / committed / kinds | 12 / 5 `REFLECTION` | 12 / **11** (`REFLECTION` 10, `TASK_CREATION` 1, `RELATIONSHIP_DELTA` 0) | — |
| S2 rejected | 6 (5 `E_EVIDENCE_UNRESOLVED`, 1 `E_SCHEMA_TYPE`) | **1** (`E_EVIDENCE_UNRESOLVED`) | 1 |
| `relationship_deltas` / trust edges | 0 / 19 | **0 / 19 (negative)** | 0 / 19 |
| threads (count/longest/both) | 165 / 20/11 / 72 | 113 / 9/12 / 50 | 95 / 8/12 / 46 |

- **T3 / D3 feature-firing (D77's activation count = 4 of 4 features fired; D76's relationship
  sub-feature 0):** D73 names — `name_match_ratio` 93.7 % (238/254) yes; D74 questions — 47/90
  lexical, 54/90 any, 50 of 54 replies at distance 1, yes; D75 pacing — 51/80 ticks at cap 8,
  `max_active` 8, yes; D76 S2 — 11 commits across 2 kinds (`TASK_CREATION` is the first
  non-reflection S2 commit recorded), `RELATIONSHIP_DELTA` 0 — partial, negative sub-feature.
- **T4 / D4 honest reading (recorded):** what moved — tokens/tick −41 %, name validity +6 pt,
  lexical answerhood +12.9 pt, opener diversity +0.15, S2 commits 5 → 11 and S2 id leakage 4/5 →
  1/11, pacing (max active 20 → 8); what did not — **speech id leakage is worse pooled (19.1 % →
  26.0 %; s42 improved 19.9 → 16.2, s43 regressed 18.1 → 34.3 — all `agent_id`)**, D73's names did
  not stop ids in prose; **`RELATIONSHIP_DELTA` still 0**; pacing costs turns (−44 %) and closures
  (49 → 42) while precision fell 0.84 → 0.72; `six_gram_reuse` rose (1.1 % → 2.7 %). Confound
  disclosed: the D71 baseline ran the uncapped 160 budget, so D75's cap is mixed into every
  post-row. Open threads left in `BACKLOG.md`: S2 kind choice, persistent speech id leakage, the
  D17 second provider.

**Checks (auditor round).** `make audit` 0 fail; suites/lint/mypy green (from the worktree; the
measurement gate adds only benchmark artefacts + an additive artefact test); scope OK.

**Human approval.** `approvals.mjs merge-approve` record `M-mxzjmxb9-09b8`, `--by human`, note:
standing owner delegation 2026-12-21 (+ owner direction 2026-12-22 run-quality roadmap); D77 Round
146 PASS. `merge-gate.sh --require-human-approval feature/d77-verification-probe` → `OK`.

**Merge record (no post-merge audit).** Merge commit `9355b9eeee9e0509652a7320a629f6caf954c8e0`
(`--no-ff` of `feature/d77-verification-probe` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d77-verification-probe^{tree}
# trees identical (checked at merge)
$ git diff --name-only 7a829c6..9355b9e
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `b44019f..9355b9e`.

**Post-merge.** `.worktrees/d77-verification-probe` removed; branch `feature/d77-verification-probe`
deleted; `.worktrees/chore-d77` (branch `chore/d77`) created; **cleanup-D77 opened**. With D77 the
**run-quality roadmap (D71 → D77) is complete**; the post-roadmap queue (D62 → D63 → D64 → D68 →
D69 → D67) resumes next after cleanup-D77.

---

---


---

## cleanup-D77 acceptance and merge record (architect, cleanup Round 147)

**Auditor verdict.** `AUDIT_REPORT.md` Round 147 (`Gate: cleanup-D77`), audited commit
`0e00642a7648c71aa9d43a13779d3d2eafcd8bc8`, branch tip
`9ac3ddf32a942bd4e93bde92d59f4f31ace3ed9c` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, benchmark-neutral. Single audit round.

**Cleanup scope.** Docs/register-only, benchmark-neutral (`e397daa`, `0e00642`): `TECH_DEBT.md`
(+**TD-179**..**TD-181** candidates from D77-A8, D77-A8 #4 mapped to existing TD-175/TD-166,
cleanup-D77 review section), `CLEANUP_ANSWERS.md` (`Verdict: READY`, `Benchmark: neutral`), plus
`AUDIT_REPORT.md`. No `src/**`, `tests/**`, `benchmarks/**`, world/scenario/fixture, thesis/DOCX,
`README.md`, `TASKS.md` or `BACKLOG.md` change.

**Human approval.** `approvals.mjs merge-approve` record `M-mxzjqg3x-3578` (`--gate cleanup-D77`),
approved by **human** under the **standing owner delegation of 2026-12-21 (+ owner direction
2026-12-22 run-quality roadmap)**, bound to `chore/d77@9ac3ddf32a942bd4e93bde92d59f4f31ace3ed9c`;
`merge-gate.sh --require-human-approval chore/d77` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `ac2267d632863433286aaa1a891a3aff0fa82c0a`
(`--no-ff` of `chore/d77` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d77^{tree}
# trees identical (checked at merge)
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `96262d1..ac2267d`.

**Post-merge.** `.worktrees/chore-d77` removed; branch `chore/d77` deleted; cleanup-D77 merged —
**the run-quality roadmap (D71 → D77, each gate + cleanup) is complete**; **D62 opened** (the
post-roadmap queue resumes).

---

---

# D62 (active) — Tick plumbing truth + prompt/validator consistency (post-roadmap queue)

**Purpose (post-roadmap queue #2, effort S, behaviour-neutral except added real failures):** the
external review verified that `TickReport.stage_ms`, `.conflicts`, `.commit_tx_id` are hard-coded
empty/None, that `E_CONTEXT_STALE` is dead code, and that item ownership is half-represented after
`TAKE`; also one duplicate `utterance` alias path. Fill the plumbing from the real commit path so
the report tells the truth, make the validator's stale-context guard live (or delete both halves),
and make item ownership consistent with `T10`. **No prompt change is intended.**

**Decisions (architect, 2026-12-23 at promotion):**

- **D62-D1 — `stage_ms` / `conflicts` / `commit_tx_id` are real.** Fill `TickReport.stage_ms` (per
  tick-stage wall ms — stage names disclosed, e.g. observe/activate/turns/commit/dispatch),
  `conflicts` (counts **by guard** from the real commit path: `G3`/`G4`, `lease`, `node_cas`,
  `task_settled_guard`, `condition_*`), and `commit_tx_id` (define and disclose what it identifies —
  the tick's commit/transaction identity; not None on a COMMIT tick). These are **observability**:
  add `conflicts` and `commit_tx_id` to the `deterministic_digest()` exclude set beside `stage_ms`
  (declared, with a test that two ticks differing only in these fields share a digest and a replay
  stays digest-identical; `stage_ms` is already excluded at `domain/decision.py:507`).
- **D62-D2 — conflicts/refusals carry guard, node, expected, actual end to end.** D70-R-b already
  carries `guard`/`node`/`expected`/`actual` from the writer `Conflict` through
  `gatekeeper.commit_turn` into `TurnRejected` (`gatekeeper.py:527-537`; guards at `writer.py:184,
  203,271,287,320`). Verify the full chain writer → gatekeeper → turn report/rejection diagnostics
  and close any remaining gap (e.g. a refusal path that drops the tuple, or the aggregates in
  `conflicts`); test each guard kind names (guard, node, expected, actual) — global `G3`/`G4` vs
  per-node `node_cas` distinguished. This is the owner-decided home for deep conflict diagnostics
  (2026-12-21).
- **D62-D3 — `E_CONTEXT_STALE` live, or delete both halves.** `SemanticValidator.validate(...,
  expected_graph_version=None)` (`validators.py:553`) checks `ctx.graph_version !=
  expected_graph_version` (`:785-787`); product callers (`turn.py:810`, …) never pass it. Thread the
  snapshot's graph version into the call(s) so a stale context is refused with `E_CONTEXT_STALE`
  (with a test that a mismatched expected version yields the code and a matching one passes), **or**
  — if in-snapshot validation makes the parameter dead by design — delete the parameter and the
  check and record why. Pick one; no third state.
- **D62-D4 — `T7_item_claim` owner consistency.** `T10_transfer_item` sets `owner_key` + `owner_id`
  + `visibility='OWNER'`; `T7_item_claim.cypher:24-25` sets `owner_id`/`visibility` only when the
  item is **placed** (`il IS NOT NULL`) — after a `TAKE` of an unplaced item `owner_key` moves while
  `owner_id`/`visibility` keep stale values, and the seed writes `owner_id` (`graph/seed.py:168-169`).
  Make every successful claim set `owner_id = $agent_key` and `visibility = 'OWNER'` consistently
  with T10 (placed and unplaced), with an integration test taking both kinds of item and asserting
  `owner_key`/`owner_id`/`visibility` agree.
- **D62-D5 — collapse the duplicate `utterance` alias path.** `turn.py:118` `_DIALOGUE_ALIAS_KEYS =
  ("message","text","utterance","content")` and `turn.py:1035` separately falls back
  `payload.get("dialogue") or payload.get("utterance") or payload.get("intent")`. Verify the current
  behaviour, then keep **one** path (the alias list) and delete the second; a test pins that an
  `utterance`-aliased dialogue still parses and that `intent` handling is unchanged.
- **D62-D6 — verify, do not duplicate.** The missing-`INTERACT_WITH`-verb → `E_SCHEMA_MISSING_FIELD`
  item is D48-E11 (`turn.py:1042`; `SUPPORTED_INTERACT_VERBS = {"TAKE","GIVE","USE","DROP"}`,
  `validators.py:160`): add the pinning test only if a gap is found. `on_tick_end` and the adapter
  tick budget stay in D54.
- **D62-D7 — no prompt change; re-stamp.** None of D62 touches prompt text, schema, the structured
  hint or the dispatch semantics → the manifest pair must be **identical** (`mock_restamp`, no
  provider pair). The `src/` behaviour changes (owner consistency, alias collapse, new conflict
  fields, validator guard) require the mock summaries re-stamped at the implementation commit
  (`dirty=false`; record what moved — `society`/`policy` fields may move where item ownership
  changes); if the implementer finds a prompt/hint change is needed, **stop and ask** (then the pair
  rule applies). Digest: the two new excluded fields change no digest; the ownership/validator
  changes may move digests for affected ticks — disclosed.

## Where this gate starts (read from the tree 2026-12-23, `main` @ `ac2267d`)

- `domain/decision.py:441-442,482`: `stage_ms: dict[str, int]`, `conflicts: dict[str, int]`,
  `commit_tx_id: str | None` exist on `TickReport`; `stage_ms` is digest-excluded (`:507`),
  **`conflicts`/`commit_tx_id` are not excluded today**. `tick_engine.py:756-757,774` hard-codes
  `stage_ms={}`, `conflicts={}`, `commit_tx_id=None` on every report (nothing fills them; note the
  turn-level `commit_tx_id=turn_id` at `:982/:1161` is a different field).
- Guards exist in the writer (`graph/writer.py:184` `"G3"`/`"G4"` strict-graph-version; `:203`
  `"lease"`; `:271` `"task_settled_guard"`; `:287` `f"condition_{kind}"`; `:320` `"node_cas"`) and
  are carried to `TurnRejected` in `gatekeeper.py:527-537` (`guard`, `node`, `expected`, `actual`,
  `holder`); `Conflict` lives in `domain/errors.py:119`.
- `validators.py:553` `expected_graph_version: int | None = None`, check at `:785-787`
  (`E_CONTEXT_STALE`, line `:527` in the diagnostics list); `turn.py:810` calls
  `self.semantic.validate(decision, ctx, agent_id=…, routes=…, intent_rules=…, attempt=1)` without
  the parameter.
- `graph/cypher/write/T7_item_claim.cypher:23-25` sets `owner_key`, and `owner_id`/`visibility`
  only inside `CASE WHEN il IS NOT NULL`; `T10_transfer_item.cypher` writes all three; the seed
  writes `owner_id` (`graph/seed.py:168-169`).
- `turn.py:118` `_DIALOGUE_ALIAS_KEYS` and `turn.py:1035` duplicate the `utterance` fallback;
  `turn.py:1042` documents the D48-E11 missing-verb → `E_SCHEMA_MISSING_FIELD` behaviour;
  `SUPPORTED_INTERACT_VERBS` at `validators.py:160`.
- Pins to keep green: `tests/unit/test_d54_recorded_ingress.py` digest pins (a digest change needs
  its rationale recorded), `tests/unit/test_d48_world_effects.py` (TAKE/GIVE semantics),
  `tests/unit/test_d70_conflict_retry.py` (guard/expected/actual carry-through),
  `tests/unit/test_validators.py`, `tests/unit/test_d41_decision_contract.py`,
  `tests/e2e/test_determinism.py`, `tests/integration/test_consistency_check.py` (C-series incl. the
  ownership checks), `test_d37_graph_units.py` / `test_queries.py` (static Cypher parity).

## D62-T1. Fill `stage_ms` / `conflicts` / `commit_tx_id` (D1)

Real values from the tick state machine and the commit path; stage names and the `commit_tx_id`
meaning disclosed; `conflicts`/`commit_tx_id` added to the digest exclude set beside `stage_ms`
with the digest-equality + replay tests; no `None` on a COMMIT tick.

## D62-T2. Conflict diagnostics end to end (D2)

Guard/node/expected/actual carried into the report/rejection diagnostics for each guard kind
(`G3`/`G4`, `lease`, `node_cas`, `task_settled_guard`, `condition_*`); tests per kind; `conflicts`
aggregates keyed by guard agree with the diagnostics.

## D62-T3. `E_CONTEXT_STALE` live (or removed) (D3)

Thread `expected_graph_version` from the snapshot into the validator call(s) and test the stale
refusal (or delete both halves with the reason recorded); no dead parameter left.

## D62-T4. Ownership consistency + alias collapse + verify-only items (D4–D6)

T7 sets `owner_id`/`visibility='OWNER'` on every successful claim (placed and unplaced) with an
integration test; one `utterance` alias path with a pinning test; the D48-E11 missing-verb item
verified (pin only if a gap).

## D62-T5. Manifest, re-stamp, evidence, suites (D7)

Manifest pair identical (`ab-d62-manifests`, `mock_restamp`); mock summaries re-stamped at the
implementation commit (`dirty=false`, what moved recorded); `AUDIT_ANSWERS.md` A1–A10;
ruff/mypy/suites/`make audit` 0 fail/scope OK; each promoted behaviour-neutral claim disclosed if
any digest moved.

## Evidence format for this gate

- **A1** `stage_ms`/`conflicts`/`commit_tx_id` filled (values, stage names, `commit_tx_id` meaning,
  digest exclusion + digest-equality/replay tests);
- **A2** conflict tuple end to end per guard kind (+ `conflicts` aggregation agrees);
- **A3** `E_CONTEXT_STALE` live test — or the deletion with reason;
- **A4** T7 ownership consistency (placed + unplaced integration test) and the seed comparison;
- **A5** alias collapse + the `utterance` test; the D48-E11 verification;
- **A6** manifest pair identical → `mock_restamp` + re-stamp diff (what moved and why);
- **A7** no-regression suites/lint/mypy/audit + the pins;
- **A8** honest reading (what became true; what stays out — D63 split, D64 testing depth);
- **A9** scope boundary (`check-role-scope.sh`, no D63+ scope, no new deps);
- **A10** tech-debt observations (not fixed in-gate).

## Out of scope

`on_tick_end` and the adapter tick budget (D54); the D63 module split; D64 testing depth; new
metrics; prompt/schema/hint changes; new Cypher templates beyond what D1–D4 need; thresholds.

## Definition of done

A1–A10 hold; `stage_ms`/`conflicts`/`commit_tx_id` are real and digest-excluded; conflict
guard/node/expected/actual is carried and tested per guard kind; `E_CONTEXT_STALE` is live or
removed cleanly; T7 ownership matches T10 for placed and unplaced items; one `utterance` alias path;
manifest identical (`mock_restamp`) with the re-stamp recorded; suites/lint/mypy/`make audit` green;
the auditor's PASS is the only thing that closes D62.

---

## D62 acceptance and merge record (architect, Round 148) — post-roadmap queue

**Auditor verdict.** `AUDIT_REPORT.md` Round 148 (`Gate: D62`), audited commit
`4b9e61a5af2a32ad57289367e7847ea26cf17d65`, branch tip
`3e2c6ee87bcafe3fee66c308b6372e0d5f941008` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, benchmark `mock_restamp` — manifest pair byte-identical,
mock summaries re-stamped at `66cf7ae` (`dirty=false`).

**What shipped:**
- **T1 / D1 tick plumbing truth** — `TickReport.stage_ms` (five disclosed stages `observe`/`activate`/
  `turns`/`commit`/`dispatch` with monotonic marks), `conflicts` (guard-sorted counts from the real
  commit path: `G3`/`G4`, `lease`, `node_cas`, `task_settled_guard`, `condition_*`, engine catches and
  the S2 barrier delta; reset per tick) and `commit_tx_id` (disclosed deterministic tick commit-group
  identity `f"{session_id}:tick:{tick_id}:commit"` — not a driver tx id, disclosed) are filled; no
  `None` on a COMMIT tick; **all three digest-excluded** (`decision.py:518-520`) with equality/replay
  tests.
  *Honest correction (recorded):* the contract's D62-D7 sentence "the two new excluded fields change
  no digest" was literally inaccurate — adding `conflicts`/`commit_tx_id` to the exclude set removes
  them from the canonical JSON once, so the pinned D54 digest moved once and was updated with the
  rationale; the implementer followed the explicit D62-D1 exclude-set decision.
- **T2 / D2 conflict diagnostics end to end** — writer/enforcement conflicts carry
  `(guard, node, expected, actual[, holder])` through `TurnRejected` into the structured rejected
  attempt diagnostics for every guard kind, and the per-guard `conflicts` aggregation agrees with the
  diagnostics; `G7_read_lease` adds an in-tx read only on lease failure.
- **T3 / D3 `E_CONTEXT_STALE` live** — `expected_graph_version` threaded from the snapshot into the
  product S1 validator call; a stale context is refused with the code (tested).
- **T4 / D4–D5 ownership + alias** — `T7_item_claim.cypher` now sets `owner_key`/`owner_id`/
  `visibility='OWNER'` consistently with `T10` and the seed for **both placed and unplaced** claims
  (integration tests); the duplicate flat-provider `utterance` fallback is gone while the
  action-level alias path and `intent` handling remain. D48-E11 (missing `INTERACT_WITH` verb)
  verified — no duplication.
- **T5 / D7 manifest + re-stamp** — prompt/schema/hint untouched → manifest pair byte-identical
  (`ab-d62-manifests`, `mock_restamp`, `activation_count: 2`), mock summaries re-stamped at `66cf7ae`
  (what moved recorded).

**Checks (auditor round).** ruff check/format clean (287 files); `mypy --strict` clean (98 files);
unit/contract/e2e **1612 passed**; integration/concurrency **199 passed** (+ targeted D62/pin run 16
and 212); `make audit` 0 fail; scope OK; 17 files, +1696/−35 (two new test files).

**Human approval.** `approvals.mjs merge-approve` record `M-mxzkr0vu-a30b`, `--by human`, note:
standing owner delegation 2026-12-21 (+ post-roadmap queue); D62 Round 148 PASS.
`merge-gate.sh --require-human-approval feature/d62-tick-truth` → `OK`.

**Merge record (no post-merge audit).** Merge commit `d3d244077d0362e365769050842fbf279bc1e0c2`
(`--no-ff` of `feature/d62-tick-truth` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d62-tick-truth^{tree}
# trees identical (checked at merge)
$ git diff --name-only 4b9e61a..d3d2440
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `c966d77..d3d2440`.

**Post-merge.** `.worktrees/d62-tick-truth` removed; branch `feature/d62-tick-truth` deleted;
`.worktrees/chore-d62` (branch `chore/d62`) created; **cleanup-D62 opened**.

---

---


---

## cleanup-D62 acceptance and merge record (architect, cleanup Round 150 after Round 149 PARTIAL)

**Auditor verdict.** `AUDIT_REPORT.md` Round 150 (`Gate: cleanup-D62`), audited commit
`bf98db5100547cc0e84b76536b35336382acd58f`, branch tip
`1a760bccb338b4e2bd16be86eae55e2c6476a5b7` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, benchmark-neutral.

**Round-149 PARTIAL and remediation.** Docs/register-only, benchmark-neutral; the new register row
**TD-182** cited `tests/unit/test_d62_tick_truth.py:626` for `repo = _Repo(graph_version=2)` while
HEAD has it at `:623` (`:626` is `tick=0`). `cccf423` refreshed the ref to `:623,642-643`,
`bf98db5` recorded the SHA; Round 150 PASS. Register: 27 refreshed refs, TD-182..TD-189 candidates,
cleanup-D62 review section. *(First cleaner pass at 03:30Z left the stale D77 `CLEANUP_ANSWERS.md`
in place and reported READY off it; the conductor's `Gate: cleanup-D62` check caught it and
re-ran the cleaner — the second pass wrote the real evidence.)*

**Human approval.** `approvals.mjs merge-approve` record `M-mxzl3ev9-ad82` (`--gate cleanup-D62`),
approved by **human** under the **standing owner delegation of 2026-12-21 (+ post-roadmap queue)**,
bound to `chore/d62@1a760bccb338b4e2bd16be86eae55e2c6476a5b7`;
`merge-gate.sh --require-human-approval chore/d62` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `5a99720cfd24ee384a1f96f00b3d31e0b472948d`
(`--no-ff` of `chore/d62` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d62^{tree}
# trees identical (checked at merge)
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `e040295..5a99720`.

**Post-merge.** `.worktrees/chore-d62` removed; branch `chore/d62` deleted; cleanup-D62 merged;
**D63 opened** (post-roadmap queue #3 — the L-size split).

---

---

# D63 (active) — Contract/telemetry compression + module split (post-roadmap queue)

**Purpose (post-roadmap queue #3, effort L):** the two heat sinks — `turn.py` (**1,846 lines**) and
`tick_engine.py` (**2,205 lines**) — get split into cohesive units; `AgentTurnReport`'s ~18
hand-listed diagnostics fields become **one structured diagnostics sub-model whose digest exclusion
is by construction**; bare ticket-coded comments in the touched files become "why" comments; the
Polish prompt/domain strings are externalised into one module with **byte-identical rendered
prompts**; and two light static gates land (mypy on the key test helpers; a ratcheted complexity
ceiling). **Behaviour-neutral: identical prompts, identical digests, identical public API.**

**Decisions (architect, 2026-12-23 at promotion):**

- **D63-D1 — split `turn.py` and `tick_engine.py` into cohesive modules, facade intact.**
  `turn.py`: prompt assembly (context-facing turn prep), envelope normalisation
  (`normalise_decision_payload`, `normalise_action_envelope`, `action_field_names`,
  `normalise_dialogue`, the alias/rename helpers) and the validation-repair loop
  (`_repair_instruction`, `_conflict_repair_note`, `transport_cause_text`, `_is_repeat` …) land in
  cohesive modules; **`socius_engine.orchestrator.turn` stays the import surface** (re-export every
  name tests and callers import today; no test-import churn for its own sake). `tick_engine.py`: the
  tick phases (`_adapter_call`, `_ingest_external_rows`/`_external_row`, `_arrival_pass`/
  `_due_arrivals`, `_commit_system2_barrier`, `_turn`, `_ingest_speech_stimuli`, `_ambient_beat`,
  `_routine_records`, `_character_updates`, `_daily_plans`/`_daily_fixture_refs`/`_planner_task_rows`,
  `_signals`/`_graph_version`, `_process_player_dialogues`/`_run_player_action_turn`,
  `_note_conflict`, `_system2_runs_on_tick`, `reset_for_replay`, module helpers) land in cohesive
  modules; **`TickEngine` keeps its name, attributes and method surface** (tests and `api/` call
  them). No behaviour change, no new public API beyond re-exports.
- **D63-D2 — one structured diagnostics sub-model, digest-excluded by construction.** Gather the
  hand-listed diagnostics fields on `AgentTurnReport` (`rejected_attempts`, `dropped_keys`,
  `dropped_key_histogram`, `hoisted_keys`, `hoisted_key_histogram`, `repetitions_blocked`,
  `aliased_key_histogram`, `inferred_type_histogram`, `unwrapped_action_wrapper`, `tone_unknown`,
  `dropped_proposals`, `dropped_proposal_reasons`, `transport_cause`, `finish_reason`,
  `conflict_retry`, `attempted_action_type`, `raw_intent`, `resolved_action`) into one pydantic
  sub-model (e.g. `TurnDiagnostics`) attached as a single field. **Digest exclusion is by
  construction**: `deterministic_digest()` excludes the sub-model as one unit (a single top-level
  exclusion, not a hand-maintained nested name list), so a new diagnostics field is excluded
  automatically — a test proves that; the existing digest pins stay byte-identical. **Serialized
  shape stays flat** (the flat diagnostics keys `metrics.py`/trace readers read via `model_dump()`)
  via a flattening/alias compatibility layer — or, if the implementer chooses a nested shape, every
  consumer is updated in-gate and the schema change is disclosed (prefer flat).
- **D63-D3 — "why" comments in the touched files.** Every comment in the files this gate touches
  that is **only** a ticket reference (e.g. `# D48-T2/E3`, `# X2-T5`) states its reason (the ticket
  id may stay as provenance appended to a reason). A small test guards against bare-ticket-only
  comments in the touched modules; count before/after for the touched files is recorded (no
  repo-wide sweep is required unless it is cheap and clean).
- **D63-D4 — externalise Polish prompt/domain strings into one module** (e.g.
  `domain/prompts_pl.py`): system prompts, hints, repair texts, domain vocabulary (predicates,
  question tokens, day phases, routine kinds, gatekeeper/writer summary templates, …). **Rendered
  prompt text and every event summary stay byte-identical** (the thesis pins Polish excerpts;
  `system_prompt_sha256`, `structured_hint_sha256`, `s2_*`, `mock_context_sha256.*` all unchanged);
  fixture data (`worldgen.py`, `scripted*.py`) moves only if its bytes stay identical.
- **D63-D5 — two light static gates.** (a) `mypy` on the key test helpers: pick the shared helper
  modules (e.g. `tests/conftest.py` plus the most-imported helpers) and type-check them (strict
  where feasible, disclosed) via `[tool.mypy]`/a `make typecheck` target, without loosening the
  `src` strict run; (b) a **ratcheted complexity ceiling**: measure the current maximum function
  complexity (ruff `C901` mccabe or an equivalent AST check), set the ceiling at today's value and
  record the baseline, fail any function above it (per-file ignores only with a reason); wire it
  into `make lint`/`pyproject.toml` (and CI if it runs `make lint`). No existing lint/type rule may
  be weakened.
- **D63-D6 — behaviour-neutral: no prompt change, no digest change.** Manifest pair identical
  (`ab-d63-manifests`, `mock_restamp`, no provider pair — the rendered prompts are byte-identical);
  digests byte-identical (pin tests unchanged); mock summaries re-stamped at the implementation
  commit (`dirty=false`; a refactor may move `wall_s`/`commit`; any functional metric change is
  investigated and disclosed).

## Where this gate starts (read from the tree 2026-12-23, `main` @ `5a99720`)

- `orchestrator/turn.py` **1,846 lines**: top-level `normalise_decision_payload`,
  `normalise_action_envelope`, `action_field_names`, `normalise_dialogue`, `_repair_instruction`,
  `_conflict_repair_note`, `_is_repeat`, `transport_cause_text`, `_parse_failure_detail`,
  `_conflict_detail`, plus the `TurnRunner`/player-validation classes; 34 Polish-char lines.
- `orchestrator/tick_engine.py` **2,205 lines**: `TickEngine` with ~35 methods across the phases
  listed above, plus 8 module-level helpers (`_tick_occurred_at`, `_external_payload`,
  `_adapter_failure`, `_timeout_failure`, `_coerce_ambient_beat_list`, `_fixture_ambient_beats`,
  `_default_ambient_beats`, `_normalise_target_ids`).
- `domain/decision.py` `AgentTurnReport` carries ~36 fields, ~18 of them diagnostics (listed in
  D2); `deterministic_digest()`'s exclude dict carries a hand-listed nested `__all__` set (D34-T3,
  D41, D43, D51, D52, D62 entries) — the hand-maintained list D2 replaces by construction; D62
  added `stage_ms`/`conflicts`/`commit_tx_id` as top-level exclusions.
- **286 ticket-coded comment lines** in `src/socius_engine` (grep `# … (Dnn|T+n|M+n|X2|E+n)`);
  **19 files / 202 lines carry Polish characters** (top: `worldgen.py` 59, `turn.py` 34,
  `predicates.py` 21, `synthesizer.py` 19, `ontology.py` 18, `scripted_inference.py` 12,
  `context_builder.py` 9, `gatekeeper.py` 8).
- Static gates today: `[tool.ruff]` target py311, line-length 100 (no complexity rule);
  `[tool.mypy] strict = true` over `src` (98 files; tests not type-checked);
  `make lint` / `make typecheck` / `make audit` in the `Makefile`.
- Pins to keep byte-identical: digest pins (`test_d54_recorded_ingress.py`,
  `test_d57_clock_granularity.py`, `test_d62_tick_truth.py`, `tests/e2e/test_determinism.py`),
  prompt/manifest pins (`test_prompt_manifest.py`), `test_context_builder.py`, `test_d38_render.py`,
  D73 summary-string pins (`test_d73_identity_naming.py`), `test_synthesizer.py`,
  `test_d41_decision_contract.py`, `test_envelope_normalisation.py`, `test_d55_*`, `test_d56_*`,
  `tests/unit/test_queries.py` / `test_d37_graph_units.py` (static Cypher parity).

## D63-T1. The split (D1)

`turn.py` and `tick_engine.py` split into cohesive modules with the public import surface and
`TickEngine` method surface preserved (facades/re-exports); no behaviour change — the full suites
prove it; the evidence names every new module and its responsibility.

## D63-T2. Diagnostics sub-model with exclusion by construction (D2)

`TurnDiagnostics` sub-model; one digestion exclusion; a field added to the model is excluded
automatically (test); digest pins byte-identical; serialized report shape flat (or the nested choice
disclosed with consumers updated); `metrics.py` reads the diagnostics unchanged.

## D63-T3. Polish strings module + "why" comments (D3–D4)

The strings module with byte-identical rendered prompts (manifest hashes identical; tests); the
ticket-comment sweep in the touched files with before/after counts and the bare-ticket guard test.

## D63-T4. Static gates (D5)

mypy on the key test helpers; the complexity ceiling measured, recorded, enforced in `make lint`
(ratchet, no weakened rule).

## D63-T5. Evidence, manifest, re-stamp, suites (D6)

Manifest pair identical → `mock_restamp`; mock re-stamp at the implementation commit (`dirty=false`,
what moved recorded); `AUDIT_ANSWERS.md` A1–A10; ruff/mypy/suites/`make audit` 0 fail/scope OK.

## Evidence format for this gate

- **A1** the module split (module map, preserved import surface, `TickEngine` surface) + suites;
- **A2** `TurnDiagnostics` + exclusion by construction (the added-field test) + byte-identical
  digest pins + serialized shape decision;
- **A3** the Polish strings module + byte-identical prompt/manifest hashes + fixture-bytes note;
- **A4** the "why" comments sweep (counts before/after, the bare-ticket guard);
- **A5** static gates: mypy on the test helpers; complexity baseline + ceiling + enforcement;
- **A6** manifest pair identical → `mock_restamp` + re-stamp diff;
- **A7** no-regression suites/lint/mypy/audit + the pins;
- **A8** honest reading (what moved; what deliberately did not — behaviour, prompts, digests, API);
- **A9** scope boundary (`check-role-scope.sh`, no D64+ scope, no new deps);
- **A10** tech-debt observations (not fixed in-gate).

## Out of scope

Behaviour changes; prompt/schema/hint text changes; new metrics or features; thresholds; the D64
testing-depth work (property tests, cassettes, coverage ratchet); D68/D69/D67; changing fixture
bytes; a repo-wide ticket-comment sweep beyond the touched files (unless cheap and clean); new
dependencies.

## Definition of done

A1–A10 hold; `turn.py` and `tick_engine.py` are cohesive module sets behind their unchanged public
surfaces; one `TurnDiagnostics` sub-model excluded from the digest by construction with
byte-identical digest pins; the Polish strings module renders byte-identical prompts; ticket-coded
comments in the touched files state their reasons; the two static gates are wired and green; the
manifest is identical (`mock_restamp`) and the mock re-stamp recorded; suites/lint/mypy/`make audit`
green; the auditor's PASS is the only thing that closes D63.

---

## D63 acceptance and merge record (architect, Round 151) — post-roadmap queue

**Auditor verdict.** `AUDIT_REPORT.md` Round 151 (`Gate: D63`), audited commit
`563c422411b5535f7272fc15a4a1e74a9b32cc93`, branch tip
`dac0c3a72290030f2d3716eca06c1e11b7fa67cc` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, benchmark `mock_restamp` at implementation commit
`33ddb0f` (manifest pair identical, no provider pair).

**Approval queue.** One sandbox request from `impl-tooling` (`proxy:pypi.org:443`,
`A-sbx-mxzlee9r-9f4b`) parked the loop at `awaiting-approval` after the implementer had finished;
answered **deny** (pypi.org stays outside the role allowlist; no dependency added, offline cache is
the supported path), resumed → auditor.

**What shipped (52 files, +4,784/−3,086; behaviour-neutral):**
- **T1 / D1 module split behind unchanged surfaces** — `turn.py` → `prompt_assembly.py`,
  `turn_envelope.py`, `turn_repair.py`, `turn_player.py`, `turn_models.py`, `turn_constants.py`;
  `tick_engine.py` → `tick_turns.py`, `tick_ingress.py`, `tick_arrivals.py`, `tick_player.py`,
  `tick_world.py`, `tick_prompts.py`, `tick_lifecycle.py`, `tick_base.py`, `tick_helpers.py`,
  `tick_constants.py`; `turn.py`/`tick_engine.py` remain the import surfaces (re-exports,
  `TickEngine` name/attributes/methods preserved).
- **T2 / D2 `TurnDiagnostics` sub-model, digest exclusion by construction** —
  `domain/diagnostics.py:118-156` (the 18 diagnostics fields) attached as one `diagnostics` field
  (`decision.py:175`); legacy flat kwargs/properties/`model_copy` compatibility layer
  (`:177-230`); `model_dump` stays **flat** (legacy keys preserved); the digest excludes the
  sub-model as one unit — a newly added diagnostics field is excluded automatically (test);
  digest pins byte-identical.
- **T3 / D3–D4 Polish strings module + "why" comments** — `domain/prompts_pl.py` (405 lines: S1/S2
  prompts, hints, repair texts, legends/templates, predicate/question/day-phase/routine vocabulary,
  summary templates); rendered prompts and summaries **byte-identical** (manifest hashes
  unchanged); bare-ticket-only comment guard in `tests/helpers.py:30-53` +
  `test_touched_modules_have_no_ticket_only_comments` over the 37 touched modules with before/after
  counts.
- **T4 / D5 static gates** — `make typecheck` adds `mypy --strict --follow-imports=silent
  tests/conftest.py tests/helpers.py` (src strict run unchanged, `pyproject.toml` `exclude` for
  tests unchanged; `tests/helpers.py` new shared helper); **ratcheted complexity ceiling** measured,
  recorded and enforced in `make lint` (no existing rule weakened).
- **T5 / D6 manifest + re-stamp** — `ab-d63-manifests` identical (`d2281d67…`, `mock_restamp`,
  `hashes_equal true`, no changed hashes); mock summaries re-stamped at `33ddb0f` (`dirty=false`;
  old→new diff only `commit`/`wall_s`).

**Checks (auditor round).** ruff clean; `mypy --strict` clean; unit/contract/e2e **1641 passed**;
integration/concurrency **199 passed** (+ targeted 212); `make audit` 0 fail (in the worktree with
the shared cache — in the architect sandbox the default cache lacks `hatchling` for the changed
`pyproject.toml` rebuild; `UV_CACHE_DIR=.runtime/cache UV_OFFLINE=1 make audit` → 0 fail, an
environment artefact only); scope OK.

**Human approval.** `approvals.mjs merge-approve` record `M-mxzmch2f-056c`, `--by human`, note:
standing owner delegation 2026-12-21 (+ post-roadmap queue); D63 Round 151 PASS.
`merge-gate.sh --require-human-approval feature/d63-contract-split` → `OK`.

**Merge record (no post-merge audit).** Merge commit `370d191f18229eda40d1ab1f0bbc579aa76f0c69`
(`--no-ff` of `feature/d63-contract-split` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d63-contract-split^{tree}
# trees identical (checked at merge)
$ git diff --name-only 563c422..370d191
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ UV_CACHE_DIR=.runtime/cache UV_OFFLINE=1 make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `d21a89e..370d191`.

**Post-merge.** `.worktrees/d63-contract-split` removed; branch `feature/d63-contract-split`
deleted; `.worktrees/chore-d63` (branch `chore/d63`) created; **cleanup-D63 opened**.

---

---


---

## cleanup-D63 acceptance and merge record (architect, cleanup Round 153 after Round 152 PARTIAL)

**Auditor verdict.** `AUDIT_REPORT.md` Round 153 (`Gate: cleanup-D63`), audited commit
`b92589c55c7e0c794784d9ed389fb8bf3fdd94f6`, branch tip
`8bc9c5865f7e418c83a78c909c47db79047e1152` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, benchmark-neutral.

**Round-152 PARTIAL and remediation.** The big D63 refactor left three stale/out-of-range register
refs: TD-127's prose still cited pre-split `tick_engine.py:1138-1163` (now `tick_player.py:294-319`),
TD-133 ran past `tick_player.py`'s 420 lines (`:421 → :420`), TD-173 past `synthesizer.py`'s 684
(`:667-694 → :668-684`, `:570-619 → :570-628`). `b92589c` refreshed them (docs-only);
Round 153 PASS. Register: TD-190..TD-197 candidates, D63-shifted refs refreshed, cleanup-D63 review
section.

**Human approval.** `approvals.mjs merge-approve` record `M-mxzmrdv6-2c0a` (`--gate cleanup-D63`),
approved by **human** under the **standing owner delegation of 2026-12-21 (+ post-roadmap queue)**,
bound to `chore/d63@8bc9c5865f7e418c83a78c909c47db79047e1152`;
`merge-gate.sh --require-human-approval chore/d63` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `d75fc3d31d75720406cdcf2188faaa9dd0e71ef1`
(`--no-ff` of `chore/d63` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d63^{tree}
# trees identical (checked at merge)
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `758b0dc..d75fc3d`.

**Post-merge.** `.worktrees/chore-d63` removed; branch `chore/d63` deleted; cleanup-D63 merged;
**D64 opened** (post-roadmap queue #4 — testing depth).

---

---

# D64 (active) — Testing depth (post-roadmap queue)

**Purpose (post-roadmap queue #4, effort M, behaviour-neutral):** deepen the suite where it is
thin — property-based tests for the pure domain, cassette/record-replay tests for `InferenceClient`
against a local stub transport, a per-module coverage ratchet on five load-bearing modules, golden
trace fixtures (serial vs batched digest identity) + a report/decision round-trip schema test, and
a model-based gatekeeper conflict test. **Test-only: no production behaviour change, no prompt
change.**

**Decisions (architect, 2026-12-23 at promotion):**

- **D64-D1 — property-based tests for the pure domain.** Using `hypothesis` (already a dev
  dependency — verify) over `domain/settlement.py`, `domain/character.py`, `domain/day_clock.py`,
  `orchestrator/activation.py`, `normalise_action_envelope` and `deterministic_digest`. Each
  property names the invariant it proves — e.g. day_clock total & monotonic day/phase for every
  valid `ticks_per_day`; character state bounded; activation deterministic with the capped
  forced-first/score/key ordering; envelope normalisation idempotent; digest invariant to
  diagnostics/wall-clock fields and sensitive to covered changes. Deterministic (derandomized or
  profile-pinned), bounded examples, no network, fast.
- **D64-D2 — cassette / record-replay tests for `InferenceClient`.** Against a **local stub
  transport** (httpx MockTransport or equivalent; `inference/client.py` 555 lines): real SSE
  streaming parse, retries sharing one overall deadline, `finish_reason=length`, empty-response
  retry, the `json_schema → json_object → none` negotiation, the canary probes and
  `resolve_model_id`. Cassettes live under `tests/` as deterministic fixtures; no network in tests.
- **D64-D3 — per-module coverage ratchet.** Measure today's coverage (`pytest-cov` is a dev dep) for
  `graph/writer.py`, `orchestrator/gatekeeper.py`, `orchestrator/validators.py`, `graph/budget.py`,
  `graph/serializer.py`, record the baseline per module in the evidence, and add a `make` target +
  check that fails when a module drops **below its recorded baseline** (ratchet at today's value —
  no invented higher target). Wire into `Makefile`; do not weaken `make audit`/`make lint`.
- **D64-D4 — golden trace fixtures + round-trip schema test.** A small deterministic mock run
  asserting serial vs batched runs are digest-identical (verify/extend the existing D37 parity) with
  a committed golden fixture, plus a `TickReport`/`AgentDecision` round-trip
  `model_validate(model_dump())` test including the D63 `TurnDiagnostics` sub-model.
- **D64-D5 — model-based gatekeeper conflict test.** Random operation sequences (hypothesis
  `RuleBasedStateMachine` or an equivalent deterministic model) over the gatekeeper's conflict
  paths — lease conflict, version/CAS conflict (`node_cas`, `G3`/`G4`), replay/idempotency —
  asserting: no lost writes; replay returns `replayed=True`; conflicts name
  `(guard, node, expected, actual)` (D62's tuple); against a pure/fake repository where feasible and
  the real one where integrational.
- **D64-D6 — behaviour-neutral.** No `src/` production change is intended. If a property or model
  test finds a real bug: record it (a new `BACKLOG.md`/TD entry) and keep the failing case as a
  documented `xfail` citing that entry — do **not** silently change behaviour in a testing gate; a
  fix needs its own decision/re-stamp. Manifest pair identical → `mock_restamp` (no re-stamp unless
  `src` moves); suites green; the new tests must not be flaky (repeat runs).

## Where this gate starts (read from the tree 2026-12-23, `main` @ `d75fc3d`)

- `pyproject.toml` `[dependency-groups] dev` (`:29-40`) and `[project.optional-dependencies] dev`
  already list `pytest-cov>=5,<6` and `hypothesis>=6.100,<7` — no new dependency needed.
- `inference/client.py` (555 lines): `InferenceClient.generate` (`:94`), `_negotiate` (`:120`),
  `probe` (`:144`), `warmup` (`:160`), `resolve_model_id` (`:197`), `_canary_json_schema` (`:305`),
  `_canary_json_object` (`:327`), `_canary_grammar` (`:349`), `_raw_generate` (`:370`), `_backoff`
  (`:431`), `_stream_once` (`:435`) — all httpx/SSE paths a local stub transport can drive.
- `Makefile` targets today: `test` (`pytest tests/unit tests/integration tests/contract`), `test-race`
  (`tests/concurrency --repeat 20`), `test-workflow`, `audit`, `lint`, `typecheck` — **no coverage
  target**.
- D63's `TurnDiagnostics` sub-model (flat `model_dump`, digest-excluded by construction) and the
  pure domain modules (`settlement`, `character`, `day_clock`, `activation`, `turn_envelope`'s
  `normalise_action_envelope`, `deterministic_digest`) are the property targets; D62's conflict
  tuple `(guard, node, expected, actual[, holder])` and D70's conflict retry are the model-test
  targets.

## D64-T1. Property tests (D1)

Hypothesis properties with named invariants for the six targets; deterministic/derandomized; fast.

## D64-T2. Client cassette tests (D2)

Local stub transport + deterministic cassettes covering the streaming, retry/deadline, truncation,
empty-response, negotiation and canary paths; no network.

## D64-T3. Coverage ratchet (D3)

Baseline numbers per module recorded; a `make` target/check failing below baseline; wired into the
Makefile without weakening audit/lint.

## D64-T4. Golden fixtures + round-trip + gatekeeper model (D4–D5)

Serial-vs-batched digest-identical golden fixture; report/decision/diagnostics round-trip; model
test over lease/CAS/replay conflicts with the named invariants.

## D64-T5. Evidence + suites (D6)

`AUDIT_ANSWERS.md` A1–A9; no `src/` change (or the recorded finding/xfail route); manifest
identical (`mock_restamp`, no provider pair); suites green incl. repeat runs for flakiness; `make
audit` 0 fail.

## Evidence format for this gate

- **A1** property tests: invariants named per target + the command and pass output;
- **A2** cassette tests: stub transport, cassettes, the covered protocol paths, no network;
- **A3** coverage ratchet: baseline table per module, the target/check, a demonstration that a drop
  fails and the baseline passes;
- **A4** golden fixture + round-trip schema test;
- **A5** model-based gatekeeper conflict test: operations, invariants, the conflict tuple;
- **A6** behaviour-neutral: no `src/` change (or the recorded finding + xfail) + manifest identical;
- **A7** no-regression suites/lint/mypy/audit + flakiness repeat; + the pins;
- **A8** scope boundary (`check-role-scope.sh`, no D68+ scope, no new deps);
- **A9** tech-debt observations (not fixed in-gate).

## Out of scope

Production behaviour changes (a found bug is recorded, not fixed here); prompt/schema edits; new
dependencies; coverage targets above today's baseline; performance/benchmark work; D68/D69/D67.

## Definition of done

A1–A9 hold; the property tests, client cassettes, coverage ratchet (baseline recorded, enforced),
golden fixture + round-trip, and the gatekeeper model test are all in and green; no production
behaviour or prompt changed; manifest identical; suites/lint/mypy/`make audit` green; the auditor's
PASS is the only thing that closes D64.

---

## D64 acceptance and merge record (architect, Round 154) — post-roadmap queue

**Auditor verdict.** `AUDIT_REPORT.md` Round 154 (`Gate: D64`), audited commit
`72886b0ef1c3c31f171686b999dc99a3080b7375`, branch tip
`86c3ae1d459461aea3d39603299dc6d0b1a57339` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, benchmark-neutral (no `src/` change, no re-stamp).

**What shipped (test-only; 27 files, +6,687/−123):**
- **T1 / D1 property tests** — deterministic derandomized Hypothesis suites with named invariants for
  all six targets (`test_d64_properties_domain.py` 993 lines, `test_d64_properties_orchestrator.py`
  797).
- **T2 / D2 client cassettes** — 14 committed JSON cassettes driving the real `InferenceClient`
  through `httpx.MockTransport` only (loopback loader enforcement, injected clock/sleep, strict
  request matching): SSE stream + tail usage + `finish_reason=length`, retries/backoff/shared
  deadline/transport errors, empty-response retry/exhaustion, `json_schema → json_object → none` +
  grammar negotiation, the three canaries, `resolve_model_id` (`test_d64_client_cassettes.py` 872).
- **T3 / D3 coverage ratchet** — baseline measured with `--cov-branch` and recorded verbatim
  (`tests/coverage_baseline.json`): `graph/budget.py` **100.0**, `graph/serializer.py` 72.69,
  `graph/writer.py` 53.24, `orchestrator/gatekeeper.py` 84.76, `orchestrator/validators.py` 85.43;
  checker `tests/coverage_ratchet.py` + `make coverage-ratchet` (`Makefile:41-54`), a demonstrated
  drop fails, and the model tests raised gatekeeper coverage to 87.5 with the **baseline kept at
  the pre-gate value** (no invented target).
- **T4 / D4 golden fixture + round-trip** — `tests/fixtures/d64/golden_trace_demo.json` +
  `test_d64_golden_trace.py`; `test_d64_schema_roundtrip.py` (391) for `TickReport` /
  `AgentTurnReport` / `TurnDiagnostics` / `AgentDecision`.
- **T5 / D5 gatekeeper model test** — `test_d64_gatekeeper_model.py` (1,101) +
  `test_d64_gatekeeper_model_integration.py` (353): lease, `node_cas`/`G3`/`G4`, replay; no lost
  writes, `replayed=True`, conflict tuple `(guard, node, expected, actual)`.

**Two real discrepancies found and recorded (D64-D6 route — strict `xfail`, no `src/` change):**
- **D64-OBS-1** — `ActivationScheduler.activate` (`activation.py:113`) does not deduplicate duplicate
  agent keys (found by the INV-ACT-1 property case).
- **D64-OBS-2** — **serial vs batched `TickReport.deterministic_digest()` diverge** at tick 10
  because `TickReport.batch_ids` is in the digest and the batched path appends deterministic batch
  ids (`domain/decision.py:588`, exclude set ~`:604`): serial `c9f1e6a1…` vs batched
  `e8f65dbb…`. The serial-vs-batched golden test is a documented `xfail` citing it — a real
  inconsistency with the D37 batch-digest parity claim, now pinned by a test.
- Note (not a defect): a `node_cas` refusal's diagnostic `actual` may show the in-transaction
  incremented version (G6 read-node-version runs after the increment-then-verify SET).

**Checks (auditor round).** `make lint` clean (316 files); `make typecheck` clean (115 + 2 files);
unit/contract/e2e **1702 passed, 1 xfailed**; integration+concurrency **214 passed, 1 xfailed**;
D64 files repeated (`--count=3`) green + xfail; `make audit` 0 fail; scope OK.

**Human approval.** `approvals.mjs merge-approve` record `M-mxznvasz-24ef`, `--by human`, note:
standing owner delegation 2026-12-21 (+ post-roadmap queue); D64 Round 154 PASS.
`merge-gate.sh --require-human-approval feature/d64-testing-depth` → `OK`.

**Merge record (no post-merge audit).** Merge commit `4d82709aa00acd1ddad877c65e11d1702f757db0`
(`--no-ff` of `feature/d64-testing-depth` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d64-testing-depth^{tree}
# trees identical (checked at merge)
$ git diff --name-only 72886b0..4d82709
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit  # with the shared uv cache
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `71e0f55..4d82709`.

**Post-merge.** `.worktrees/d64-testing-depth` removed; branch `feature/d64-testing-depth` deleted;
`.worktrees/chore-d64` (branch `chore/d64`) created; **cleanup-D64 opened** (registers the two
findings).

---

---


---

## cleanup-D64 acceptance and merge record (architect, cleanup Round 155)

**Auditor verdict.** `AUDIT_REPORT.md` Round 155 (`Gate: cleanup-D64`), audited commit
`74b1524222e2d49e8908cf31abcc7819750ccdeb`, branch tip
`90c5d883b455c56130b3651ae22439fd0d6a63ea` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, benchmark-neutral. Single audit round.

**Cleanup scope.** Docs/register-only (`def576c`, `74b1524`): `TECH_DEBT.md` — D64 review section,
D64-shifted refs, and the two D64 findings registered as **TD-198 / TD-199 / TD-200**
(`D64-OBS-1` activation duplicate keys, `D64-OBS-2` serial-vs-batched digest divergence via
`batch_ids`, plus the `node_cas` diagnostic-`actual` note); `CLEANUP_ANSWERS.md`
(`Verdict: READY`, `Benchmark: neutral`), plus `AUDIT_REPORT.md`. No `src/**`, `tests/**`,
`benchmarks/**`, fixture, dependency, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md` change.

**Human approval.** `approvals.mjs merge-approve` record `M-mxzo1qi1-6627` (`--gate cleanup-D64`),
approved by **human** under the **standing owner delegation of 2026-12-21 (+ post-roadmap queue)**,
bound to `chore/d64@90c5d883b455c56130b3651ae22439fd0d6a63ea`;
`merge-gate.sh --require-human-approval chore/d64` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `363e7bfa61d92d40675333bc247636ba7e23da09`
(`--no-ff` of `chore/d64` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d64^{tree}
# trees identical (checked at merge)
$ make audit
# audit: 0 fail, 0 warn, 9 info
```

**Push (VERIFIED).** `git push origin main`: `688a7ad..363e7bf`.

**Post-merge.** `.worktrees/chore-d64` removed; branch `chore/d64` deleted; cleanup-D64 merged;
**D68 opened** (post-roadmap queue — human-first local loop).

---

---

# D68 (active) — Human-first local loop (post-roadmap queue)

**Purpose (post-roadmap queue, trimmed M4):** make the repo pleasant to pick up locally — one
`make bootstrap`, a `make doctor` that **names** missing prerequisites, a no-Docker `make test-fast`
(the real gap: today `make test` pulls in Neo4j integration tests), a `make test-full`, the missing
`.PHONY` entry, a README dev-loop block and an optional-for-contributors banner on `WORKFLOW.md`.
**Tooling/docs only, behaviour-neutral; no `src/` change, no prompt change; `WORKFLOW.md` stays
where it is.**

**Decisions (architect, 2026-12-23 at promotion):**

- **D68-D1 — `make bootstrap`.** One idempotent local setup target: sync the bundled runtime/venv
  (`uv sync --frozen`), copy `.env.example` → `.env` only when absent (never overwrite an existing
  `.env`), and print the next steps (`make doctor`, `make test-fast`). Must work offline from the
  bundled runtime where the cache allows, and must not commit secrets. It may call `doctor` at the
  end (non-fatal).
- **D68-D2 — `make doctor` names what is missing.** A small check (e.g. `tools/doctor.py`) printing
  one line per prerequisite — runtime/uv, venv synced, `.env` present with the required keys,
  Neo4j reachable (marked optional: not needed for `test-fast` or the mock loop), Docker (optional
  likewise), node toolchain if extension tests are wanted, git worktree state — each **OK / MISSING
  with the concrete fix**, exit non-zero only on a **required** missing item. No network needed to
  report; never prints secret values.
- **D68-D3 — `make test-fast` and `make test-full`.** `test-fast` runs the Docker-free suites
  (`tests/unit`, `tests/contract`, and `tests/e2e` if it is Docker-free — verify and document) — it
  must pass on a clean checkout with **no Docker and no Neo4j**; `test-full` runs the full set
  (`unit`, `contract`, `e2e`, `integration`, `concurrency`, plus the workflow/sandbox/prompt script
  tests where runnable) and documents its prerequisites (Docker/Neo4j). Existing `make test` stays
  unchanged; the `coverage-ratchet`, `lint`, `typecheck`, `audit` targets stay unchanged.
- **D68-D4 — `.PHONY` completeness.** Fix the missing `logs` entry (`.PHONY` line 14 today) and add
  every new target; add a small check (a test or a `tools/audit_repo.py` INFO/FAIL) that every
  `Makefile` target appears in `.PHONY` so this cannot regress.
- **D68-D5 — docs (amended by triage, see below: the README block is architect-owned).** README: a concise **local dev loop** block (`cp .env.example .env` →
  `make bootstrap` → `make doctor` → `make test-fast` → `make test-full` → `make audit`) beside the
  existing quick start, saying plainly what needs Docker and what does not (the harness-free mock
  loop is already documented at `README.md:128-135` — link it, do not duplicate it).
  `WORKFLOW.md`: an **"how we run the agent loop — optional for contributors"** banner at the top;
  **the file stays in place** (10 workflow scripts/19 `.pi` paths hard-code `docs/engineering/WORKFLOW.md`)
  and the merge authority / human-approval rule stay stated. The command table (13
  templates/assignments/rows) and the prompt-consistency test must stay green — banner only, no
  table edits.
- **D68-D6 — behaviour-neutral.** No `src/` change, no prompt/schema change → manifest untouched,
  no re-stamp, no provider pair. `make audit` 0 fail (docs links valid; `make audit` may gain the
  `.PHONY` check as INFO or a test); suites green; the new targets are tried for real (a
  `test-fast` run with no Docker/Neo4j in the evidence, a `doctor` run both OK and with a
  deliberately missing prerequisite showing the MISSING line, a `bootstrap` idempotent re-run).


### D68 scope-violation triage (architect, 2026-12-23) — contract/ownership mismatch, content adopted

- **What fired.** `check-role-scope.sh implementer a794182` flagged **`README.md`** after the
  implementer's first run (commit `8fb9de7`): the guard hard-denies `README.md` to the implementer
  (architect-owned), while this contract's D68-D5 *asked the implementer* for the README dev-loop
  block. The violation is a contract/ownership mismatch authored here, not a role overreach — the
  rest of `8fb9de7` (Makefile, `tools/doctor.py`, `tools/audit_repo.py`, tests,
  `docs/engineering/WORKFLOW.md`, `AUDIT_ANSWERS.md`) is inside `ImplementerWrite`.
- **Decision: adopt the content, move the ownership.** The architect applies the same README block
  on `main` (README is the architect's write surface); the feature branch takes `main`'s `README.md`
  so its effective diff vs `main` carries no README change; **D68-D5 amended** — the README dev-loop
  block is architect-owned (on `main`), the implementer keeps the `WORKFLOW.md` banner, the
  `Makefile`/`tools`/`tests` work and its `AUDIT_ANSWERS.md` evidence. No waiver, no source/test
  change, no re-run of the implementer needed — the evidence (`Status: READY_FOR_AUDIT`) stands and
  the auditor re-verifies the branch.
- **Lesson (architect):** `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `AUDIT_REPORT.md`
  are hard-denied to the implementer regardless of `ImplementerWrite:` — a gate contract must not
  assign them to the implementer; the architect writes them in housekeeping.

## Where this gate starts (read from the tree 2026-12-23, `main` @ `363e7bf`)

- `Makefile`: `.PHONY` at line 14 lists targets but **omits `logs`** (`logs:` at line 20); targets
  today: `up`, `up-provider`, `down`, `logs`, `init*`, `gen-world`, `run*`, `conflict-test`, `view`,
  `replay`, `consistency`, `preflight`, `audit`, `test` (`tests/unit tests/integration tests/contract`
  — integration needs Neo4j), `test-race`, `coverage-ratchet`, `test-workflow`, `test-sandbox`,
  `test-prompts`, `lint`, `typecheck`, `typecheck-extensions`, `bench*`, `evidence`, `viewer`,
  `build`; **no `bootstrap`, `doctor`, `test-fast`, `test-full`**.
- README quick start (`README.md:121-135`): `cp .env.example .env`, `make up`, `make init-world`,
  `make run`; the harness-free mock loop is documented at `:128-135`.
- `WORKFLOW.md` is referenced by `automation/workflow/check-role-scope.sh`, the workflow scripts and
  `.pi` paths — **must not move**; `automation/tests/test-prompt-consistency.mjs` parses its command
  table (preflight reports 13 templates / 13 assignments / 13 rows).
- `.env.example` exists as the config template; the bundled runtime lives under `.runtime/`.

## D68-T1. `bootstrap` + `doctor` (D1–D2)

The two targets + `tools/doctor.py`; idempotent re-run; never prints secret values; `doctor` names
each missing item with its fix and exits non-zero only on a required miss.

## D68-T2. `test-fast` / `test-full` + `.PHONY` (D3–D4)

Docker-free `test-fast` (proved with no Docker/Neo4j), documented `test-full`, existing targets
unchanged; `.PHONY` complete + the regression check.

## D68-T3. Docs (D5)

README dev-loop block; `WORKFLOW.md` banner only (file in place, tables intact, merge authority
stated); links valid.

## D68-T4. Evidence + suites (D6)

`AUDIT_ANSWERS.md` A1–A9; behaviour-neutral (no `src/`/prompt change, manifest untouched); `make
audit` 0 fail; suites green; real runs of `doctor` (OK and MISSING), `bootstrap` (twice), `test-fast`.

## Evidence format for this gate

- **A1** `bootstrap` (idempotent re-run, `.env` not overwritten, next steps);
- **A2** `doctor` (per-item lines, a deliberately missing prereq showing MISSING + fix, exit code
  rules, no secret values printed);
- **A3** `test-fast` (run with no Docker/Neo4j) + `test-full` (prerequisites documented) + existing
  targets unchanged;
- **A4** `.PHONY` fix + the completeness check (and its own test);
- **A5** README dev-loop block + WORKFLOW banner (tables intact, file not moved, prompt-consistency
  test green);
- **A6** behaviour-neutral: no `src/`/prompt change, manifest untouched;
- **A7** no-regression `make audit`/lint/typecheck/suites + the pins;
- **A8** scope boundary (`check-role-scope.sh`, no D69+ scope, no new deps);
- **A9** tech-debt observations (not fixed in-gate).

## Out of scope

Moving `WORKFLOW.md` or any docs path; new CI jobs (that is D69/D67); new dependencies (node/npm
installs beyond the documented optional extension toolchain); changing `make test`/`audit`/`lint`
behaviour; container image changes; D69/D67.

## Definition of done

A1–A9 hold; `make bootstrap`, `make doctor`, `make test-fast`, `make test-full` exist and behave as
specified; `test-fast` passes without Docker/Neo4j; `doctor` names missing prerequisites; `.PHONY`
is complete with a regression check; the README block and the WORKFLOW banner are in (file not
moved, tables intact); no `src/`/prompt change; `make audit` 0 fail and suites green; the auditor's
PASS is the only thing that closes D68.

---

## D68 acceptance and merge record (architect, Round 156) — post-roadmap queue

**Auditor verdict.** `AUDIT_REPORT.md` Round 156 (`Gate: D68`), audited commit
`72366f17a54015fa57c23a0675f9c1fd826801be`, branch tip
`c483f2947bdb9082e5ef5fde232b66ae21fd36e6` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, benchmark-neutral (no `src/`, prompt, schema, migration,
world, benchmark, dependency, manifest, thesis/DOCX or README change on the branch).

**Scope-violation triage (recorded in the contract).** The first implementer run was stopped by
`check-role-scope.sh` for editing **`README.md`** — a contract bug (D68-D5 asked the implementer
for the README dev-loop block; `README.md` is architect-owned and hard-denied). Resolved by
**adopting the content on `main`** (`22fb631`, architect) and amending D68-D5; the branch merged
main cleanly and its effective diff carries no README change. No waiver, no source/test change.

**What shipped (7 files, +1,000/−157; tooling/docs only):**
- **T1 / D1–D2** — `Makefile` `bootstrap` + `tools/doctor.py` (513 lines): one `OK`/`MISSING` line
  per prerequisite with a `fix:` on every MISSING (uv/runtime required, venv sync required, `.env`
  8 required keys names-only, Neo4j optional/non-local probe skipped, Docker optional, Node/npm
  optional, git worktree required); exit non-zero only on a missing **required** item; no secret
  values printed.
- **T2 / D3–D4** — `make test-fast` (`tests/unit tests/contract tests/e2e`; verified Docker-free:
  ran with `DOCKER_HOST=unix:///tmp/d68-missing-docker.sock NEO4J_URI=bolt://127.0.0.1:1` → exit 0,
  **1711 passed, 1 xfailed** [pre-existing D64-OBS-1]); `make test-full` documented; `.PHONY`
  completed (incl. the missing `logs`) + a completeness check in `tools/audit_repo.py` and its test
  (`tests/unit/test_audit_repo.py`, `test_d68_local_loop.py`).
- **T3 / D5** — README local-dev-loop block on `main` (`README.md:154-183`, architect-owned):
  `cp .env.example .env` → `make bootstrap` → `make doctor` → `make test-fast` → `make test-full` →
  `make audit`, the Docker/Neo4j split stated, links to Quick start and `RUN_GUIDE.md` §6;
  `WORKFLOW.md:1-7` optional-for-contributors banner (file in place, tables intact — the
  prompt-consistency check still passes 13/13/13, merge authority + human approval stated).
- **T4 / D6** — behaviour-neutral: no `src/`/prompt change, manifest untouched → no re-stamp.

**Checks (auditor round).** `make audit` 0 fail; lint/typecheck green; **1711 passed** Docker-free
(unit+contract+e2e), integration/concurrency green; scope OK (`check-role-scope.sh implementer main`).

**Human approval.** `approvals.mjs merge-approve` record `M-mxzojq7j-ad03`, `--by human`, note:
standing owner delegation 2026-12-21 (+ post-roadmap queue); D68 Round 156 PASS.
`merge-gate.sh --require-human-approval feature/d68-local-loop` → `OK`.

**Merge record (no post-merge audit).** Merge commit `52497df380d0a9d00b27341ed49d83de33901bd7`
(`--no-ff` of `feature/d68-local-loop` into `main`).

```text
$ git rev-parse HEAD^{tree} feature/d68-local-loop^{tree}
# trees identical (checked at merge)
$ git diff --name-only 72366f1..52497df
docs/engineering/AUDIT_REPORT.md  # audit artefact only
$ make audit
# audit: 0 fail, 0 warn, 10 info
```

**Push (VERIFIED).** `git push origin main`: `22fb631..52497df`.

**Post-merge.** `.worktrees/d68-local-loop` removed; branch `feature/d68-local-loop` deleted;
`.worktrees/chore-d68` (branch `chore/d68`) created; **cleanup-D68 opened**.

---

---


---

## cleanup-D68 acceptance and merge record (architect, cleanup Round 157)

**Auditor verdict.** `AUDIT_REPORT.md` Round 157 (`Gate: cleanup-D68`), audited commit
`92a6ffa3ee40fb2b0622ba1e5dfb04c4ef523175`, branch tip
`61fdd9c0b59b30fa07cbbf349fe71e389012951e` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, benchmark-neutral. Single audit round.

**Cleanup scope.** Additive `doctor` branch tests (+303 lines in `tests/unit/test_d68_local_loop.py`),
D68 review registered, D68-shifted refs, candidates recorded; `CLEANUP_ANSWERS.md`
(`Verdict: READY`, `Benchmark: neutral`), plus `AUDIT_REPORT.md`. No `src/**`, harness, artefact,
fixture, dependency, thesis/DOCX, `README.md`, `TASKS.md` or `BACKLOG.md` change.

**Human approval.** `approvals.mjs merge-approve` record `M-mxzopcoz-4aae` (`--gate cleanup-D68`),
approved by **human** under the **standing owner delegation of 2026-12-21 (+ post-roadmap queue)**,
bound to `chore/d68@61fdd9c0b59b30fa07cbbf349fe71e389012951e`;
`merge-gate.sh --require-human-approval chore/d68` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `13fd733ec334c36c2352d949323d848b04d0e44a`
(`--no-ff` of `chore/d68` into `main`).

```text
$ git rev-parse HEAD^{tree} chore/d68^{tree}
# trees identical (checked at merge)
$ make audit
# audit: 0 fail, 0 warn, 10 info
```

**Push (VERIFIED).** `git push origin main`: `31c1fe0..13fd733`.

**Post-merge.** `.worktrees/chore-d68` removed; branch `chore/d68` deleted; cleanup-D68 merged;
**D67 opened** (final queued gate; D69 held — see the hold note).

---

---

# D67 (active) — Docs and process diet (post-roadmap queue — final queued gate)

**Purpose (post-roadmap queue, M1/M2/M3/M6/M8 folded):** make the docs tell the truth to a
newcomer — an onboarding guide, a contributor surface, three cookbooks, a decision log with
ADR-lite records, a refreshed hand-written repo map, the TD-027 dead-reference check wired into
`make audit`, a README status row generated from one data source, and the `TECH_DEBT.md`
live/archive split. **Docs/tooling only, behaviour-neutral; no `src/`/prompt change; no new
dependency.**

**D69 HOLD (architect, 2026-12-23) — owner decision needed.** `vulture`, `deptry` and `pip-audit`
are absent from the tree (`pyproject.toml`/`uv.lock`, the venv) and from every uv cache; adding them
requires PyPI access (and `pip-audit` needs its advisory DB at run time). The standing minimal-host
policy denies `pypi.org` to the role sandboxes, and a one-time network exception is a **new owner
decision** — not taken silently here. D67 (unblocked, docs-only) therefore runs first in the
queue. Awaiting the owner: (a) a one-time PyPI window for `uv add --dev vulture deptry pip-audit`,
(b) a host-side install of the three tools into the shared cache, or (c) defer/close D69.

**Decisions (architect, 2026-12-23 at promotion):**

- **D67-D1 — `docs/ONBOARDING.md`.** The layered view (from `ARCHITECTURE.md` — the actual layer
  names), the **first file to read**, how a tick flows (observe → activate → turns → commit →
  dispatch, with the real `file:line` anchors after D63's split), how to run the fast suites
  (`make bootstrap`, `make doctor`, `make test-fast` from D68), and a short "good first change" list
  (M8). Links from README/ARCHITECTURE are architect-owned and applied in housekeeping.
- **D67-D2 — contributor surface.** `docs/CONTRIBUTING.md` (one evidence-format paragraph, the
  role/ownership boundaries, the local `make` loop, where tests/evidence go) and `docs/SECURITY.md`
  (how to report, scope, "no secrets in the repo" — the `check_secrets` audit — a contact
  placeholder). **No `CODEOWNERS`.** README links by the architect.
- **D67-D3 — cookbooks + repo map.** Three short how-to pages (≤ ~1 page each, real `file:line`
  anchors): adding an **action + Cypher template + validator + gatekeeper mapping**; adding a
  **predicate/edge + a consistency check**; adding a **context section within the budget**. Plus
  refresh the **hand-written** `docs/REPO_MAP.md` to the post-D63 module layout (the generated map is
  deferred).
- **D67-D4 — decision log + ADR-lite.** `docs/engineering/DECISIONS.md`: one line per load-bearing
  decision or gate (`D-number → date → one-line outcome`) plus ~10 half-page ADR-lite records for
  the choices the tree actually shows (the digest-exclusion rule, the single write path/gatekeeper,
  deterministic RNG/clock, record-before-obey, V6 manifest eligibility, the driver profiles and the
  role boundaries — pick the load-bearing ones, no `docs/adr/` tree). Link from
  `docs/engineering/ARCHITECTURE.md`; do not duplicate it.
- **D67-D5 — TD-027 dead-reference check.** Wire the dead-reference check into
  `tools/audit_repo.py::check_links` (a tracked doc naming a missing path — see `BACKLOG.md` §
  D27-era `TD-027`, `:1849`), with tests in `tests/unit/test_audit_repo.py`; `make audit` 0 fail with
  the new check (or a declared INFO baseline). **No wholesale docs move**; the "historical" banners
  on the live registers (`TASKS.md`/`BACKLOG.md`/`TECH_DEBT.md`) are architect/cleaner-owned and
  applied in housekeeping.
- **D67-D6 — README status row from one data source.** A small generator/checker (e.g.
  `tools/gate_status.py` or an `audit_repo` check) that derives **one row per closed gate** from
  `docs/engineering/TASKS.md`'s gate-history index (+ archive) and writes/validates the README
  milestone rows. **`README.md` is architect-owned** — the implementer builds the tool + tests; the
  architect regenerates the README in housekeeping and the check keeps it honest.
- **D67-D7 — `TECH_DEBT.md` live/archive split.** The live register keeps the **open** candidates;
  closed (`done`/`rejected`) rows move to `docs/engineering/archive/TECH_DEBT-HISTORY.md` —
  **archived, never deleted** — performed by the **cleanup-D67 cleaner** (`TECH_DEBT.md` is
  hard-denied to the implementer; format/split recorded in the evidence).
- **D67-D8 — behaviour-neutral.** No `src/`/prompt/schema change; manifest untouched; `make audit`/
  lint/typecheck/suites green; every link in the touched docs resolves under `check_links`.

## Where this gate starts (read from the tree 2026-12-23, `main` @ `13fd733`)

- `docs/`: `README.md`, `REPO_MAP.md` (hand-written, stale since D31 — refresh), `engineering/`
  (`ARCHITECTURE.md`, `AUTOMATION_PLAN.md`, `API.md`, `PROMPT_FIXES.md`, `PROMPT…`, `SRC_SURVEY.md`,
  `WORKFLOW.md`, `POST_ROADMAP_QUEUE.md`, `TASKS.md`/`BACKLOG.md`/`TECH_DEBT.md`, `architecture/`,
  `archive/`), `guides/`, `thesis/`; **no `ONBOARDING.md`**, **no `CONTRIBUTING.md`**, **no
  `SECURITY.md`**, **no `DECISIONS.md`**, **no cookbooks**.
- `tools/audit_repo.py::check_links` (`:93-106`) resolves relative markdown links only — **no
  dead-reference check** (TD-027 lives in `BACKLOG.md` § D27-era `:1849`, not in `TECH_DEBT.md`);
  `tools/audit_repo.py` has 22 `check_*` functions (incl. `check_makefile_phony` from D68, `:294`).
- README status table: `README.md` rows hand-written per gate (D53…D68) — the data source is the
  gate-history index in `TASKS.md` (+ archive).
- `docs/engineering/TECH_DEBT.md` is ~1,300 lines mixing open `candidate` rows and closed
  `done`/`rejected` rows (cleaner-owned).
- Pins to keep green: `make audit` (incl. `check_links`, `check_makefile_phony`,
  `check_milestones`), `tests/unit/test_audit_repo.py`, `tests/unit/test_d68_local_loop.py`, the
  prompt-consistency test (WORKFLOW tables), scope guard.

## D67-T1. Onboarding + contributor surface (D1–D2)

`docs/ONBOARDING.md`, `docs/CONTRIBUTING.md`, `docs/SECURITY.md` — accurate against the post-D63
tree (file:line anchors), links valid.

## D67-T2. Cookbooks + repo map (D3)

The three cookbooks + refreshed `docs/REPO_MAP.md` (module names after the D63 split).

## D67-T3. Decision log + ADR-lite (D4)

`docs/engineering/DECISIONS.md` (one line per decision/gate + ~10 half-page records), linked from
`ARCHITECTURE.md`.

## D67-T4. Checks (D5–D6)

The TD-027 dead-reference check in `tools/audit_repo.py::check_links` (+ tests); the README-status
generator/checker (+ tests) — the architect regenerates README in housekeeping; the TECH_DEBT split
is the cleaner's task (format recorded).

## D67-T5. Evidence + suites (D8)

`AUDIT_ANSWERS.md` A1–A9; no `src/`/prompt change; `make audit` 0 fail; suites/lint/typecheck green;
scope OK.

## Evidence format for this gate

- **A1** ONBOARDING + CONTRIBUTING + SECURITY (content, anchors, links);
- **A2** the three cookbooks + refreshed REPO_MAP;
- **A3** DECISIONS.md (log + records, ARCHITECTURE link);
- **A4** TD-027 check: the code, the test, a demonstrated hit (a dead ref fails) and `make audit`
  green;
- **A5** the README-status generator/checker (+ tests; the architect-side README regeneration noted
  as housekeeping);
- **A6** TECH_DEBT split note for the cleaner;
- **A7** behaviour-neutral + no-regression suites/lint/typecheck/audit;
- **A8** scope boundary (`check-role-scope.sh`, no `src/`/prompt change, no new deps);
- **A9** tech-debt observations (not fixed in-gate).

## Out of scope

D69 (held); moving `WORKFLOW.md` or any register; `src/`/prompt/schema changes; a generated module
map; a `docs/adr/` tree; `CODEOWNERS`; new dependencies; the historical banners (architect/cleaner).

## Definition of done

A1–A9 hold; the onboarding, contributor surface, cookbooks, decision log and refreshed repo map
exist with valid links and real anchors; the dead-reference check and the README-status checker are
wired and tested; `make audit` 0 fail and suites green; no `src/`/prompt change; the auditor's PASS
is the only thing that closes D67 — with it the post-roadmap queue is complete except the held D69.


---

## D67 merge record (architect, 2026-12-23 — feature round 158)

**Auditor verdict.** `AUDIT_REPORT.md` Round 158 (`Gate: D67`), audited commit
`2946e930b0a49d60c2a289a2c44e19430564fdab`, branch tip
`2761b0554ff832cba6be6e7f3955913b6ed8ad2f` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, benchmark-neutral. Single audit round.

**Scope delivered (16 files, +1,873/−215).** `docs/ONBOARDING.md`, `docs/CONTRIBUTING.md`,
`docs/SECURITY.md`, three cookbooks (`docs/cookbooks/ADD_AN_ACTION.md`,
`ADD_CONTEXT_SECTION.md`, `ADD_PREDICATE_OR_EDGE.md`), refreshed `docs/REPO_MAP.md`,
`docs/engineering/DECISIONS.md` (log + ~10 ADR-lite records), link edits in `docs/README.md`,
`docs/engineering/README.md`, `docs/engineering/ARCHITECTURE.md`, `tools/audit_repo.py` (+dead-ref
check wired into `check_links`, `check_gate_status`), new `tools/gate_status.py` (README
gate-status block generator/checker), 13 additive tests in `tests/unit/test_audit_repo.py`,
`AUDIT_ANSWERS.md` (A1–A9). No `src/`, prompt, schema, world, benchmark, dependency, DOCX, thesis
or root `README.md` change; no `CODEOWNERS` or `docs/adr/` tree.

**Evidence highlights.** Dead-ref check demonstrated firing (1 FAIL on a scratch doc → 0 after
removal); gate-status check: missing block = declared INFO baseline (README is architect-owned),
stale block = FAIL naming the drifted gate; `make audit` `0 fail, 0 warn, 12 info`; lint/format +
strict mypy green; Docker-free suites `1733 passed, 1 xfailed` (pre-existing D64-OBS-1).

**Human approval.** `approvals.mjs merge-approve` record `M-mxzp88xj-e875` (`--gate D67`),
approved by **human** under the **standing owner delegation of 2026-12-21 (+ post-roadmap queue)**,
bound to `feature/d67-docs-diet@2761b0554ff832cba6be6e7f3955913b6ed8ad2f`;
`merge-gate.sh --require-human-approval feature/d67-docs-diet` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `d6d2651609d8a166cc7132d204dcd44bc8c3100e`
(`--no-ff` of `feature/d67-docs-diet` into `main`); trees identical (checked at merge).

**Architect housekeeping (same day).** Root `README.md` gate-status block regenerated with
`python3 tools/gate_status.py --write` (104 closed gates at first write; re-run after this commit
→ 105) and `--check` rc=0; hand-written in-progress D67 row replaced by the generated block;
`make audit` `0 fail, 0 warn, 12 info` after the README write. **Deferred-with-reason:** the
"historical" banners on the live registers (D67-D5) are cosmetic — the gate-history index + archive
pointers already carry the live/archive split, and `TECH_DEBT.md` is the cleaner's to edit in
cleanup-D67 (the live/archive split per D67-D7/A6 is the pending task).

**Post-merge.** `.worktrees/d67-docs-diet` removed; branch `feature/d67-docs-diet` deleted;
cleanup-D67 opened (cleaner owns the `TECH_DEBT.md` live/archive split). **D69 remains HELD**
(owner decision: PyPI access for `vulture`/`deptry`/`pip-audit`).

---

---

# cleanup-D67 (active) — post-D67 hygiene and `TECH_DEBT.md` live/archive split

**Contract (D67-D7 / A6, from `docs/engineering/AUDIT_ANSWERS.md` A6 in the D67 branch).**

- **T1.** Create `docs/engineering/archive/TECH_DEBT-HISTORY.md` with header
  `# TECH_DEBT history (archived)`, a provenance note ("moved verbatim out of
  `docs/engineering/TECH_DEBT.md` in cleanup-D67; historical records, do not edit; the authoritative
  verdict log is `AUDIT_REPORT.md` / `archive/TASKS-HISTORY.md`") and a back-link to
  `../TECH_DEBT.md`; move every `done` and `rejected` row **verbatim, never deleted**, keeping the
  same six columns; keep the live `TECH_DEBT.md` table to the open `candidate` rows; add a pointer
  to the archive. Row counts measured in the D67 worktree: 197 rows — 145 `candidate`, 44 `done`,
  8 `rejected` (52 closed rows to archive); re-count before moving.
- **T2.** Record the D67 review (`CLEANUP_ANSWERS.md`: `Verdict: READY`, `Gate: cleanup-D67`,
  base `d6d2651`, benchmark-neutral — no re-stamp), any D67-shifted refs, and candidates; no
  `src/`/docs contract file (`TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md` beyond the
  split above, `README.md`) edits beyond what the workflow allows; `TECH_DEBT.md` plus the archive
  are both in the cleaner's write set.
- **T3.** `make audit` 0 fail (the dead-ref check will validate the moved rows and the new pointer;
  `docs/engineering/archive/TECH_DEBT-HISTORY.md` is already allowlisted in
  `tools/audit_repo.py:118`); `tools/gate_status.py --check` rc=0 (the README block must not drift
  from the index); Docker-free suites green.

**Out of scope.** Any `src/`/prompt change; D69 (held); rewriting or deleting closed TECH_DEBT rows
(verbatim move only); the historical banners (deferred-with-reason).

---


## cleanup-D67 blocked-handoff triage (architect, 2026-12-23)

**Handoff.** `CLEANUP_ANSWERS.md` on `chore/d67` (remediation commit
`c352ae2`, parent sync `7197551`) reported `Verdict: BLOCKED` after fixing the two Round-159
docs-only findings (header now `Gate: cleanup-D67`; corrected figures). The sole reason: `make audit`
in the worktree is **1 fail** — `FAIL link broken relative link -> ../TECH_DEBT.md
docs/engineering/AUDIT_REPORT.md` (line 72). The cleaner correctly refused to edit the
auditor-owned report. Commit range under review: `42b1bd3..c352ae2`.

**Diagnosis.** A `check_links` false positive, not a dead link. `AUDIT_REPORT.md:72` quotes the
archive's back-link inside an inline code span (`` `Back-link: [../TECH_DEBT.md] (../TECH_DEBT.md)` `` (quoted here de-linked),
quoting `docs/engineering/archive/TECH_DEBT-HISTORY.md:5`). The archive back-link is valid relative
to `archive/` (`archive/../TECH_DEBT.md` = `docs/engineering/TECH_DEBT.md`); `tools/audit_repo.py:93`
`check_links` matches `[..](..)` on raw text without skipping inline code/fenced blocks.

**Decision: resolve, not a waiver.** Benchmark-neutral cleanup is accepted by policy and needs no
waiver; this is docs/tooling friction the architect clears.

**Resolution (architect, on `chore/d67`).**
- Minimal docs edit to the auditor's Round-159 report: reword the quoted back-link on
  `AUDIT_REPORT.md:72` so it is not a bare markdown link (quoted text only), everything else
  verbatim. The auditor's next round re-audits and regenerates `AUDIT_REPORT.md` at the new tip.
- Restore the pre-blocked `CLEANUP_ANSWERS.md` (content at `42b1bd3`, preserved in history) so the
  conductor re-runs the cleaner (cleanup-D29 precedent); the cleaner re-verifies on the 0-fail tree
  and rewrites `CLEANUP_ANSWERS.md` with `Verdict: READY`.
- **TD-214 candidate** (cleaner to register in its D67 review): `check_links` matches markdown-link
  syntax inside inline code spans/fenced blocks; fix in a follow-up tooling gate (skip code spans
  and fenced blocks before the link regex, + tests).
- **Auditor guidance for the next round:** quote markdown-link syntax in evidence without forming a
  live link (e.g. put a space in the sequence, or describe it in words).

**Missing evidence to produce.** The synced-tree `CLEANUP_ANSWERS.md` (`Verdict: READY`, `Gate:
cleanup-D67`) and the auditor's cleanup PASS with `make audit` 0 fail.
**Void condition.** If the re-run tree changes anything beyond `docs/engineering/{AUDIT_REPORT,
CLEANUP_ANSWERS}.md` plus the synced `main` contract files, or if the re-run checks fail, this
triage is void and the auditor treats the handoff as FAIL.


---

## cleanup-D67 acceptance and merge record (architect, cleanup Round 160)

**Auditor verdict.** Round 160 (`Gate: cleanup-D67`), audited commit
`7ac54fbb778c1a195078a5583543718200f47670`, branch tip
`32d510f9c82d586bd7af6a8ccb2c45f213bc4156` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, benchmark-neutral. Round 159 was PARTIAL on docs-only
`CLEANUP_ANSWERS.md` evidence defects (header `cleanup-cleanup-D67`, two non-reproducing figures);
remediated in `7ac54fb` (`Gate: cleanup-D67`, corrected figures, TD-214 registered).

**Cleanup scope (docs/register-only).** `docs/engineering/TECH_DEBT.md` live register reduced to
the open `candidate` rows (145 candidates) with the 52 closed rows (44 `done`, 8 `rejected`) moved
**verbatim, never deleted** to `docs/engineering/archive/TECH_DEBT-HISTORY.md` (+ header,
provenance note, `../TECH_DEBT.md` back-link); 10 new candidates TD-204..TD-213; historical
cleanup-review log moved byte-identical (136,341 bytes); TD-214 (`check_links` matches markdown
link syntax inside inline code spans/fenced blocks) registered. No `src/`, test, tool, benchmark,
artefact, dependency, thesis/DOCX, `README.md` or contract change.

**Blocked-handoff triage (architect).** The cleaner reported BLOCKED at `c352ae2`: the Round-159
auditor's report quoted the archive back-link inside an inline code span, and `check_links`
(which does not skip code spans) resolved it from `docs/engineering/` -> FAIL. Decision: resolve,
not waiver. Architect de-linked the quoted back-link in `AUDIT_REPORT.md:72`, restored the
pre-blocked `CLEANUP_ANSWERS.md` (`b8bfa60`) so the conductor re-ran the cleaner, and recorded the
triage on `main` (`54082fe`, `31cd07c` — the architect's own note tripped the same false positive
once; TD-214).

**Human approval.** `approvals.mjs merge-approve` record `M-mxzpp6ss-ce92` (`--gate cleanup-D67`),
approved by **human** under the **standing owner delegation of 2026-12-21 (+ post-roadmap queue)**,
bound to `chore/d67@32d510f9c82d586bd7af6a8ccb2c45f213bc4156`; `merge-gate.sh
--require-human-approval chore/d67` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `8e7bc952265bc8a4a0c14baecae1c686877d2a07`
(`--no-ff` of `chore/d67` into `main`); trees identical (checked at merge);

```text
$ make audit
# audit: 0 fail, 0 warn, 12 info
$ python3 tools/gate_status.py --check
# gate-status: README block matches <N> closed gates
$ bash automation/workflow/preflight.sh
# preflight: 0 fail, 1 warn
```

**Push (VERIFIED).** `git push origin main`: `31cd07c..8e7bc95`.

**Post-merge.** `.worktrees/chore-d67` and branch `chore/d67` **retained as historical evidence**
(`Lifecycle: merged`); `TASKS.md` header set to `Gate: D67 (merged)`.

**LESSON (conductor gate slug).** The cleanup gate header must be `Gate: <slug>` + `Lifecycle:
cleanup` (e.g. `Gate: D67`), never `Gate: cleanup-<slug>`: the conductor's cleanup rules match
`cleanup-$gate*`, so `Gate: cleanup-D67` makes `$gate` = `cleanup-D67` and the evidence/report
gate headers then have to read `cleanup-cleanup-D67`. Cost: one wasted auditor re-run plus a
stopped loop (05:41Z-05:46Z).

**Roadmap status.** Post-roadmap queue **D61 -> D62 -> D63 -> D64 -> D68 -> D67 complete**; D66 is
a pointer only. **D69 (anti-regrowth static gates) remains HELD** pending the owner's decision on
PyPI access for `vulture`/`deptry`/`pip-audit` (see `BACKLOG.md` § "Post-roadmap queue").

---

---

# D78 (active) — Post-queue hygiene broom (TD-204..TD-214 + workflow nit)

**Purpose.** Burn down the parked D67/cleanup-D67 candidates that are offline-doable: the
`check_links` code-span false positive that cost two audit rounds tonight (TD-214), the small doc
stale-spots, and the `report_is_current` allowlist nit. **Tools/docs/tests/automation-only, no
`src/`/prompt/schema/dependency change; no provider run (benchmark-neutral).**

**Decisions (architect, 2026-12-23 at promotion):**

- **D78-D1 — TD-214, `check_links` code-span fix (headline).** `tools/audit_repo.py::check_links`
  must ignore links inside fenced code blocks (``` ... ```) and inline code spans (`...`) before
  matching the relative-link regex: a quoted `[x](README.md)` inside backticks is text, a bare
  one is still a FAIL. Tests in `tests/unit/test_audit_repo.py`: quoted link no longer fails; a
  fenced block is ignored; a real broken relative link still FAILs; the existing `check_links`
  tests stay green. `make audit` 0 fail.
- **D78-D2 — TD-210, `tools/gate_status.py::derive_rows_from_root`.** Wire it into the CLI/tests or
  remove it (implementer's call; record which and why). Update the `is_closed` docstring so it no
  longer describes D69's index row as `HELD` (it now reads `CLOSED — deferred`).
- **D78-D3 — TD-211, doc line anchors.** Refresh the `tools/audit_repo.py` line numbers cited in
  `docs/CONTRIBUTING.md:77`, `docs/SECURITY.md:57` and `docs/engineering/DECISIONS.md:237` to the
  actual definitions on the final tree.
- **D78-D4 — TD-205, `docs/guides/RUN_GUIDE.md:5`.** Drop the stale "X1 is currently
  **uncommitted**" working-tree note (X1 is long archived) and reword to what is true.
- **D78-D5 — TD-212, `docs/SECURITY.md:10` placeholder.** Architect decision: the reporting
  mechanism is the repository's private GitHub security advisory on `xoetek/socius-engine` (sole
  maintainer) — remove the `[maintainer contact — placeholder]` text; no personal contact needed.
- **D78-D6 — TD-213, `DEAD_REF_ALLOWLIST`.** Prune/reword `tools/audit_repo.py:118-143`: drop the
  now-obsolete `archive/TECH_DEBT-HISTORY.md` entry; keep the two deleted-path entries only if the
  historical citations still need them, with the reason stated. Dead-ref check stays 0 fail.
- **D78-D7 — workflow nit, `report_is_current` allowlist.** `automation/workflow/gate-loop.sh:245`
  allows only `README.md` and `AUDIT_REPORT|TASKS|BACKLOG.md` in the post-report delta; add
  `docs/engineering/CLEANUP_ANSWERS.md` so the cleaner's SHA-record commit does not force a
  redundant audit round (cleanup-D62/63/73 pattern). Cover it in `automation/tests/test-workflow.sh`
  (report whose only delta is `CLEANUP_ANSWERS.md` stays current; a substantive delta does not).
- **D78-D8 — TD-204 (README) is architect-done at gate open.** The stale "planned (M6–M8)" lines in
  `README.md` ("What this is") were corrected on `main` when this gate opened; the cleanup-D78
  cleaner marks TD-204 `done` in the live register.
- **D78-D9 — behaviour-neutral.** No `src/`, prompt, schema, dependency, manifest or world change; no
  provider run (zero arms recorded as a zero result, not a caveat); `make audit` 0 fail; ruff +
  format + strict mypy; Docker-free suites `1733 passed, 1 xfailed` (pre-existing D64-OBS-1);
  `automation/tests/test-workflow.sh` green; prompt-consistency green; scope guard.

## Where this gate starts (read from the tree 2026-12-23, `main` @ `b84118c`)

- `tools/audit_repo.py::check_links` (`:93-108`) matches `[..](..)` on raw text, no code-span /
  fenced-block skipping (TD-214; it failed on `AUDIT_REPORT.md:72` and on the architect's triage
  note at `54082fe`, fixed ad hoc in `31cd07c`).
- `tools/gate_status.py:326-328` — `derive_rows_from_root(root)`, no caller (TD-210); `is_closed`
  docstring `:127-132` still cites D69's `HELD` row.
- `DEAD_REF_ALLOWLIST` `tools/audit_repo.py:118-143` (TD-213); doc anchors `CONTRIBUTING.md:77`,
  `SECURITY.md:57`, `DECISIONS.md:237` cite `tools/audit_repo.py:816`/`:555` (actual `:809`/`:548`
  at cleanup-D67 — re-measure on the final tree).
- `docs/guides/RUN_GUIDE.md:5` (TD-205); `docs/SECURITY.md:10` placeholder (TD-212).
- `automation/workflow/gate-loop.sh:245` — the allowlist regex; `automation/tests/test-workflow.sh`
  is the workflow-script test entry point.
- README "What this is" lines 19–28 corrected on `main` when this gate opened (TD-204).
- Pins: `make audit` 0 fail, `tests/unit/test_audit_repo.py`, `automation/tests/test-workflow.sh`,
  `node automation/tests/test-prompt-consistency.mjs`.

## D78-T1. `check_links` code-span fix (D1)

`tools/audit_repo.py::check_links` skips fenced blocks and inline code spans; tests prove quoted
links pass and bare dead links still fail.

## D78-T2. `gate_status` hygiene (D2)

`derive_rows_from_root` wired or removed; `is_closed` docstring current.

## D78-T3. Doc stale-spots (D3–D5)

Line anchors refreshed; `RUN_GUIDE.md:5` corrected; `SECURITY.md:10` placeholder replaced with the
advisory-only reporting mechanism.

## D78-T4. Allowlist prune (D6)

`DEAD_REF_ALLOWLIST` pruned/reworded with reasons; dead-ref check 0 fail.

## D78-T5. `report_is_current` allowlist (D7)

`automation/workflow/gate-loop.sh` allows a `CLEANUP_ANSWERS.md`-only delta; workflow test covers
both directions.

## D78-T6. Evidence + suites (D9)

`AUDIT_ANSWERS.md` A1–A8; no `src/`/prompt change; `make audit` 0 fail; suites/lint/typecheck/
workflow tests/prompt-consistency green; scope guard.

## Evidence format for this gate

- **A1** TD-214: the code, the tests, a demonstrated hit (bare dead link FAILs, quoted link passes,
  fenced block ignored) and `make audit` 0 fail;
- **A2** TD-210 decision (wired or removed) + `gate_status.py --check` rc=0 and its tests;
- **A3** TD-211/205/212 doc edits with the re-measured line numbers;
- **A4** TD-213 allowlist diff + dead-ref 0 fail + the reason for every remaining entry;
- **A5** D7: the `gate-loop.sh` diff + workflow-test output (current vs stale);
- **A6** TD-204 README note (architect commit at gate open) for the cleaner to mark `done`;
- **A7** behaviour-neutral + no-regression suites/lint/typecheck/audit/workflow/prompt-consistency;
- **A8** scope boundary (`check-role-scope.sh`, no `src/`/prompt change, no new deps) + candidates.

## Out of scope

D69 (`vulture`/`deptry`/`pip-audit` — closed-deferred); TD-206/TD-207/TD-208 historical doc remaps;
TD-209 loader refactor; `docs/thesis`/DOCX; benchmark artefacts/world fixtures; the persistent open
threads (S2 kind choice, speech id leakage, batch concurrency, D17 second provider, D73
firing-count proxy).

## Definition of done

A1–A8 hold; TD-205/210/211/212/213/214 resolved or explicitly re-triaged with reasons; the
code-span false positive is gone; the allowlist nit is fixed and tested; `make audit` 0 fail and
suites green; no `src/`/prompt change; the auditor's PASS is the only thing that closes D78.


---

## D78 acceptance and merge record (architect, feature Round 161)

**Auditor verdict.** `AUDIT_REPORT.md` Round 161 (`Gate: D78`), audited commit
`446d85706c2fdafc74a784241e08daef804872a5`, branch tip
`27bd241044ac40f537522d49802bc74d234251b5` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`, benchmark-neutral (zero provider arms recorded as a zero
result). Single audit round.

**Scope delivered (11 files, +416/−262).** `tools/audit_repo.py` (`check_links` skips fenced
blocks and inline code spans — TD-214; `DEAD_REF_ALLOWLIST` pruned/reworded — TD-213),
`tools/gate_status.py` (`derive_rows_from_root` wired/removed — TD-210; `is_closed` docstring),
`docs/CONTRIBUTING.md` / `docs/SECURITY.md` / `docs/engineering/DECISIONS.md` line anchors (TD-211),
`docs/SECURITY.md` placeholder replaced with the private-advisory reporting mechanism (TD-212),
`docs/guides/RUN_GUIDE.md:5` X1 note (TD-205), `automation/workflow/gate-loop.sh:245`
`report_is_current` allowlist now includes `docs/engineering/CLEANUP_ANSWERS.md` (D78-D7) plus a
`automation/tests/test-workflow.sh` case, `tests/unit/test_audit_repo.py` (+69 additive tests),
`AUDIT_ANSWERS.md` A1–A8. No `src/`, prompt, schema, world, benchmark, dependency, DOCX or thesis
change.

**Human approval.** `approvals.mjs merge-approve` record `M-mxzveb3m-2fb8` (`--gate D78`), approved
by **human** under the **standing owner delegation of 2026-12-21 (+ delegated post-queue call
2026-12-23)**, bound to `feature/d78-hygiene-broom@27bd241044ac40f537522d49802bc74d234251b5`;
`merge-gate.sh --require-human-approval feature/d78-hygiene-broom` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `6175754b8d935c1508ef8e39877f9fc6af9af1d9`
(`--no-ff` of `feature/d78-hygiene-broom` into `main`); trees identical (checked at merge).

**Post-merge audit repair (architect, docs-only).** `make audit` on `main` after the merge showed
**1 fail**: the D78 auditor's own report contained the synthetic path token `src/substantive.txt`
(grep-style evidence in the T5 row) which the dead-ref check flags; the auditor ran audit before
committing its report, so the branch was green and the report text was not. Architect neutralised
the token (`src/<other>.txt`, docs-only, no verdict text changed) in the same housekeeping commit;
`make audit` 0 fail / 0 warn / 12 info. Candidate for the cleaner: `check_dead_refs` could skip
`AUDIT_REPORT.md`/`AUDIT_ANSWERS.md` or the auditor could avoid path-like synthetic tokens in
evidence (same class as TD-214's evidence-register false positives).

**Push (VERIFIED).** `git push origin main`: `17d5c3b..6175754` (housekeeping commit follows).

**Post-merge.** `feature/d78-hygiene-broom` worktree removed; branch deleted; cleanup-D78 opened
(cleaner marks TD-204/205/210/211/212/213/214 `done` in the live register and records the D78
review). **D69 remains closed-deferred.**

---


---

## cleanup-D78 acceptance and merge record (architect, cleanup Round 163)

**Auditor verdict.** Round 162 **PARTIAL** (docs-only: the cleanup-review narrative in
`TECH_DEBT.md` quoted a stale dead-ref figure `1645/48`; correct at the tree is `1636/44`),
remediated in `55a80d40e5583892dd4377a0add9734c55bea05b`; Round 163 **PASS**
(`Gate: cleanup-D78`, audited `55a80d4`, branch tip `324579d896baa68ffef0b10eaa416657c33d33af`),
`Ready for merge: yes`, `Waiver: none`, benchmark-neutral (docs/register-only).

**Cleanup scope.** TD-204/205/210/211/212/213/214 marked `**done**` and moved to
`archive/TECH_DEBT-HISTORY.md` (59 closed rows: 52 prior + 7 new; live table 150 open `candidate`
rows), D78-shifted refs refreshed (TD-142/TD-206/TD-209), TD-215 registered (evidence-register
path-token dead-ref nit), D78 review recorded. No `src/`, test, tool, benchmark, dependency, DOCX or
thesis change.

**Human approval.** `approvals.mjs merge-approve` record `M-mxzvu29d-5c50` (`--gate cleanup-D78`),
approved by **human** under the **standing owner delegation of 2026-12-21 (+ delegated post-queue
call 2026-12-23)**, bound to `chore/d78@324579d896baa68ffef0b10eaa416657c33d33af`;
`merge-gate.sh --require-human-approval chore/d78` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `b27687cac608a36e1cbf3306ecb20ba920f771b2`
(`--no-ff` of `chore/d78` into `main`); trees identical (checked at merge); `make audit`
`0 fail, 0 warn, 12 info` on `main`.

**Push (VERIFIED).** `git push origin main`: `5431ffb..b27687c`.

**Post-merge.** `.worktrees/chore-d78` removed; branch `chore/d78` deleted; **D78 + cleanup-D78
closed**; the **state-rating follow-up roadmap (D79 -> D84)** registered in `BACKLOG.md`; **D79
opened**. Note: the `report_is_current` allowlist fix from D78-D7 was exercised on this cleanup —
the Round-162 PARTIAL routed to `run-cleanup-remediate` (not a re-audit loop).

---

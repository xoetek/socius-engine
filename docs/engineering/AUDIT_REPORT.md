# AUDIT_REPORT

Gate: D16
Commit: 87e4a324fb8c0ffb944ef95dc9c0fd51292bda53
Verdict: PARTIAL
Ready for merge: no
Waiver: none
Benchmark: D16 measured; mock bench stamped `227617b2ee51e38877fbe718e7a1d39076e9a7ef` (`dirty=False`)

> Round 43 — independent audit of `feature/d16-normalise` against the D16 contract in
> `docs/engineering/TASKS.md`. Evidence reviewed: `docs/engineering/AUDIT_ANSWERS.md` (`D16-R1`),
> the branch diff, the tracked `benchmarks/results/external/**` artefacts and the untracked traces.
> Read-only: no `src/**`, `tests/**`, `benchmarks/**`, `bench/**`, `world/**`, `scripts/**`,
> `Makefile`, DOCX, `TASKS.md` or `BACKLOG.md` was edited. Only this file was written. Nothing was
> merged or pushed.

**Phase (actual).** Feature audit, D16 round 1 (`D16-R1` evidence). `TASKS.md` carries
`Gate: D16`, `Worktree: .worktrees/d16-normalise`, `Branch: feature/d16-normalise`,
`Lifecycle: implementing` (advisory per `WORKFLOW.md` “State model”). The implementer’s execution
state is `AUDIT_ANSWERS.md` → `Status: READY_FOR_AUDIT`.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `.worktrees/d16-normalise` |
| Branch | `feature/d16-normalise` |
| Audited commit (branch HEAD) | `87e4a324fb8c0ffb944ef95dc9c0fd51292bda53` |
| D16 code commits | `5ebe5ee` (normaliser, telemetry, cause, metric split), `d95d966` (digest stamp), `b048862` (measurement/thesis), `3584b92` (mock re-stamp), `3845bea` (tests), `227617b`/`738110c`/`87e4a32` (evidence/re-stamp) |
| `main` | `fa56693805d13aef74fc327ab531d886f21ebc6c` — **contained** (`git merge-base --is-ancestor main HEAD` rc=0) |
| `git status --porcelain` | empty at start and before this report was written |
| `scripts/gate-root.sh --status` | Gate D16; worktree resolved; `Contains main: yes`; `Clean: yes` |

`TASKS.md` has the `Gate:` / `Worktree:` / `Branch:` headers, so the gate is auditable. The
`Lifecycle:` label is not treated as a heartbeat.

---

## 2. Commands run (exact)

Run from `.worktrees/d16-normalise`. The checkout’s `.runtime` symlink is read-only in this
sandbox, so `make` received command-line cache overrides (environment workaround only; no repository
file changed).

| Command | Output |
|---|---|
| `make UV_CACHE_DIR=/tmp/audit-uv UV_PYTHON_INSTALL_DIR=/tmp/audit-py audit` | `audit: 2 fail, 1 warn, 8 info` (both FAILs are the documented fresh-worktree link artefacts; see §7) |
| `make UV_CACHE_DIR=/tmp/audit-uv UV_PYTHON_INSTALL_DIR=/tmp/audit-py audit` (from `main`) | `audit: 0 fail, 0 warn, 8 info` |
| `RUFF_CACHE_DIR=/tmp/a-ruff make UV_CACHE_DIR=/tmp/audit-uv UV_PYTHON_INSTALL_DIR=/tmp/audit-py lint` | `All checks passed!` / `145 files already formatted` |
| `MYPY_CACHE_DIR=/tmp/a-mypy make UV_CACHE_DIR=/tmp/audit-uv UV_PYTHON_INSTALL_DIR=/tmp/audit-py typecheck` | `Success: no issues found in 47 source files` |
| `uv run pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `275 passed in 2.24s` |
| `DOCKER_HOST=tcp://localhost:2375 TESTCONTAINERS_HOST_OVERRIDE=localhost uv run pytest tests/integration …` | `45 passed in 13.59s` |
| `DOCKER_HOST=tcp://localhost:2375 TESTCONTAINERS_HOST_OVERRIDE=localhost uv run pytest tests/concurrency …` | `6 passed in 26.47s` |
| `uv run pytest tests/unit/test_rejection_diagnostics.py::test_one_rejection_per_provider_attempt_after_parse_failure tests/unit/test_x2_closeout.py::test_all_truncated_attempts_record_one_rejection_each_and_no_parse_error tests/unit/test_ab_metrics.py tests/unit/test_ab_external.py tests/unit/test_envelope_normalisation.py tests/unit/test_tick_engine.py …` | `24 passed in 0.21s` |
| `uv run socius replay …/ab-armA/demo-42/trace.jsonl --verify-checksums` | `replay ok 80 ticks (80 COMMIT, 13 degraded), digests verified` |
| `uv run socius replay …/ab-armB-d16/trace.jsonl --verify-checksums` | `replay ok 80 ticks (80 COMMIT, 1 degraded), digests verified` |
| `uv run socius replay …/ab-armB-s2-d16/trace.jsonl --verify-checksums` | `replay ok 80 ticks (80 COMMIT, 2 degraded), digests verified` |
| `git diff --stat main...HEAD` | 20 files; no `TASKS.md`, `BACKLOG.md`, `README.md` or DOCX |

Mutations were run in a scratch copy (`/tmp/d16-mut`) so no repository file was edited:

| Mutation | Result |
|---|---|
| normaliser call at `turn.py:565` → no-op | `6 failed, 4 passed` (the five drop/hoist/digest tests plus the de-dup test) |
| remove `dropped_keys`/`dropped_key_histogram`/`transport_cause`/`finish_reason` from the digest exclusion | `1 failed, 9 passed` (`1c65c52c…` vs `e3eb7084…`) |
| remove the transport predicate from `bench/metrics.py:151-153` | `1 failed, 7 passed` (`assert 3 == 2`) |
| remove `max_decision_tokens` from `_arm_block` | `1 failed` (`KeyError: 'max_decision_tokens'`) |
| restore the old `recorded_digest` stamp in `tick_engine.py` | `1 failed` (`test_recorded_digest_is_stamped_after_the_system2_counters`) |

---

## 3. Acceptance — D16

| # | Requirement | Verdict | Evidence |
|---|---|---|---|
| A1 | Extra keys are dropped, not rejected | **pass** | §4.1; `normalise_action_envelope` `turn.py:133`, call `turn.py:565`; three tests; no-op mutation 6 failures |
| A2 | Hoisting is present-value-only | **pass** | §4.2; `turn.py:171-182`; hoist/missing tests |
| A3 | Dropping cannot mask a missing value | **pass** | §4.3; `test_dropping_extra_keys_does_not_satisfy_required_fields` |
| A4 | One rejection per provider attempt survives | **pass** | §4.4; new test plus the two X2 de-dup tests green |
| A5 | Dropped keys are visible, not in the digest | **partial** | dropped-key telemetry and digest test pass; the metric split does **not** implement the T3 definition (§5, B2) |
| A6 | Failures are attributable | **pass** | §4.6; cause test, resolved-model tests, per-arm run config |
| A7 | Fresh measurement, both arms, replay-verified | **pass (with note)** | §4.7; 80/80 B and B+S2, `dirty=false`, `reset_verified=true`, recorded command, all traces replay |
| A8 | The number is reported honestly | **fail** | A→B delta is not attributable to D16 alone (B1); B+S2 “4 repairs / 17,4 %” is the loose predicate (B2); thesis/answers miscount 7 turns vs 8 rejections (B3) |
| A9 | Mechanical gate | **pass (with documented artefacts)** | audit 2 fresh-worktree link FAILs (environment) + DOCX WARN (real, rebuild deferred); ruff/mypy/tests green; benchmark stamp INFO |

---

## 4. Evidence by task

### 4.1 A1 — extra keys are dropped, not rejected

`normalise_action_envelope` (`src/socius_engine/orchestrator/turn.py:133`) keeps only
`AgentDecision.model_fields` at the decision level (`_DECISION_FIELDS`, `:67`, used `:154`) and only
the concrete action model’s fields inside `action` (`_ACTION_FIELDS`, `:59`, used `:160-170`). It
runs between parsing/task-ref and validation (`:565`). `_coerce_action_shape` remains the only rename
path; `target` is dropped, never mapped.

- `test_extra_decision_keys_are_dropped_before_validation` (`tests/unit/test_envelope_normalisation.py:128`):
  the captured shape (valid `BEGIN_TASK` plus decision-level `target`, `agent`, `due_in_ticks`,
  `type`, `task_id`) is accepted on attempt 1, `rejected_attempts == ()`, one commit, histogram
  `{"agent":1,"due_in_ticks":1,"target":1,"task_id":1,"type":1}`.
- `test_extra_action_keys_are_dropped` (`:168`): `tone` and `target` on `WAIT` accepted on attempt 1.
- `test_normalisation_does_not_map_ambiguous_target` (`:182`): no invented `target_*`/`task_id`.

Mutation (normaliser call replaced by a no-op) fails 6 of the 10 tests; the four “must still fail /
must not fabricate” cases stay green. Verified in the scratch copy.

### 4.2 A2 — hoisting is present-value-only

`turn.py:171-182` hoists a non-empty decision-level `rationale` into the action, and `dialogue` into
`SPEAK_TO`, only when the action field is absent/blank; the decision-level copy is never popped and no
value is synthesized.

- `test_top_level_rationale_is_hoisted_into_the_action` (`:201`): attempt 1, committed action
  `rationale` equals the decision-level value, decision-level copy retained, `dropped_keys == 0`.
- `test_missing_rationale_is_still_rejected` (`:216`): neither level present → `E_SCHEMA_MISSING_FIELD`,
  `decision is None`, pure function leaves `action.rationale` absent (`histogram == {}`).

### 4.3 A3 — dropping cannot mask a missing value

`test_dropping_extra_keys_does_not_satisfy_required_fields` (`:239`): decision-level `task_id` is
dropped; the action’s required `task_id` is absent; the turn still fails `E_SCHEMA_MISSING_FIELD`
with `task_id` in `error_detail`. Hoisting writes only into a known action model, never action →
decision level.

### 4.4 A4 — one rejection per provider attempt survives

`test_normalisation_adds_no_second_rejection` (`:264`): a payload that still fails after normalisation
yields exactly one `RejectedAttempt` (`attempts == 2`, second response commits). The X2 de-dup tests
`tests/unit/test_rejection_diagnostics.py::test_one_rejection_per_provider_attempt_after_parse_failure`
and `tests/unit/test_x2_closeout.py::test_all_truncated_attempts_record_one_rejection_each_and_no_parse_error`
are green in the targeted run (24 passed). The transport branch now also records the one rejection
(`turn.py:516`), so the failure is visible without a second record.

### 4.5 A5 — dropped keys are visible and are not replay state

`test_dropped_keys_are_counted_and_do_not_change_the_digest` (`:303`): dirty turn reports
`dropped_keys == 3` and `{"action.target_id":1,"action.tone":1,"target":1}`; stripping only the
telemetry makes the two reports equal and the two `TickReport.deterministic_digest()` values
identical. Removing the four fields from the exclusion set (`domain/decision.py:326-335`) makes
exactly this test fail (`1c65c52c…` vs `e3eb7084…`), verified.

The metrics side is **not** fully conformant — see B2 in §5.

### 4.6 A6 — failures are attributable

- `test_transport_failure_records_the_cause` (`:348`): `InferenceClientError(cause=RetryableError("retryable HTTP 429"))`
  → `degraded=True`, `fallback_reason="InferenceClientError"`, `transport_cause` contains
  `RetryableError` and `429`, one rejection whose `error_detail` equals `transport_cause`.
  `test_capability_failure_uses_the_exception_as_its_own_cause` (`:372`) covers `CapabilityError`.
  Implemented by `transport_cause_text` (`turn.py:187`) and stored at `turn.py:496-519`.
- Fresh B trace: exactly one transport failure, `transport_causes = {"RetryableError: empty response": 1}`;
  independently recomputed from the trace. B+S2 has none.
- Run config: `test_arm_summary_records_run_config` (`tests/unit/test_ab_external.py:199`) asserts the
  assembled arm block and `config` carry `model`, `model_resolved`, `timeout_ms`, `retries`,
  `max_context_tokens`, `max_decision_tokens`; removing `max_decision_tokens` fails it with
  `KeyError`, verified. `InferenceClient.resolve_model_id` (`inference/client.py:197`, matcher `:231`)
  is covered by four tests (`tests/unit/test_inference.py:542,570,595,615`). Recorded live value:
  `{"id":"deepseek-flash","name":"DeepSeek-V4.1-Flash","owned_by":"deepseek"}`.

### 4.7 A7 — the fresh measurement

Tracked arm blocks (`benchmarks/results/external/ab-summary.json`, generated by
`bench/ab_external.py --assemble`; the two arm summaries are tracked):

| field | A (`4386cac`) | B (`d95d966`) | B+S2 (`d95d966`) |
|---|---|---|---|
| `dirty` / `reset_verified` | False / True | False / True | False / True |
| `ticks_completed` | 80/80 | 80/80 | 80/80 |
| `model` / `model_resolved` | deepseek-flash / null (field did not exist) | deepseek-flash / `DeepSeek-V4.1-Flash` | same |
| `timeout_ms` / `retries` | 60000 / 2 | 60000 / 2 | 60000 / 2 |
| `max_context_tokens` / `max_decision_tokens` | 1200 / 1600 | 1200 / 1600 | 1200 / 1600 |
| `ttft_deadline_ms` | null (not captured) | 30000 | 30000 |
| trace | `ab-armA/demo-42/trace.jsonl` | `ab-armB-d16/trace.jsonl` | `ab-armB-s2-d16/trace.jsonl` |

Recorded commands are in `AUDIT_ANSWERS.md` §3.1 and in each arm’s `command`. Both new traces replay
with `--verify-checksums` (80 ticks each). Independently recomputed from the traces: B `turns=25`,
`attempts=33`, `degraded=1`, `errors={E_JSON_PARSE:2, E_SCHEMA_MISSING_FIELD:6, InferenceClientError:1}`,
`dropped_keys=0`, `transport_cause={"RetryableError: empty response":1}`; B+S2 `turns=23`,
`attempts=29`, `degraded=2` (ticks 61 and 71, both `E_STALE_SNAPSHOT`), `errors={E_JSON_PARSE:1, E_SCHEMA_MISSING_FIELD:3}`.
These match the tracked metric blocks.

**Note on “at the gate commit”.** The arms ran at `d95d966`, not at the audited HEAD `87e4a32`.
`git diff d95d966..HEAD -- src` is empty and the post-`d95d966` `bench/ab_external.py` changes are
only `_normalisation_evidence`/`_assemble` (no trace-writing/run path), so the measured tree and the
audited tree are behaviourally identical. The literal wording is not exact; the provenance is
disclosed in `AUDIT_ANSWERS.md` §0/§5.3.3. Not a blocker by itself, but the architect should record
the exact measured SHA in the gate record.

### 4.8 A8 — reporting (fails; see §5)

The tracked blocks do carry the split, zero extra-key rejections, zero hoistable rationale
rejections, and a separately counted dialogue residual:
`extra_key_rejections=0`, `dropped_keys=0`, `hoistable_rationale_rejections=0`,
`missing_dialogue_rejections=0`, `decision_rationale_missing_rejections=6` (B) / `3` (B+S2).
However, the attribution and the B+S2 repair count are not honest as written — B1/B2/B3.

---

## 5. Blockers

### B1 — the A→B delta is not attributable to D16 alone (acceptance A8 / TASKS out-of-scope)

The D16 contract says (TASKS “Out of scope”):

> **Any prompt change.** `SYSTEM_PROMPT`, `_structured_hint` and the context builder stay
> byte-identical (`git diff 4386cac..HEAD -- src/socius_engine/orchestrator/context_builder.py` and
> the prompt constants must show no change).

On the audited tree that check **fails**:

```text
$ git diff --stat 4386cac..HEAD -- src/socius_engine/orchestrator/context_builder.py
 src/socius_engine/orchestrator/context_builder.py | 68 ++++++++++++++++++++---
 1 file changed, 59 insertions(+), 9 deletions(-)

$ git show 4386cac:src/socius_engine/orchestrator/turn.py | grep -n 'MAX_DECISION_TOKENS ='
39:MAX_DECISION_TOKENS = 700
$ grep -n 'MAX_DECISION_TOKENS =' src/socius_engine/orchestrator/turn.py
53:MAX_DECISION_TOKENS = 1600
```

`_structured_hint` was also rewritten (the JSON-contract text) by X2 commits (e.g. `a010974`,
`471eb0c`, `be04a82`). These are **pre-D16** changes already on `main`: D16 itself changed neither
(`git diff main..HEAD -- context_builder.py` is empty; the only `SYSTEM_PROMPT` occurrence in the
`turn.py` diff is the `__all__` line). The implementer therefore respected the D16 scope, but the
contract’s own comparison check cannot hold because the mandated arm A (`4386cac`) was sampled with
the old prompt, old context builder and a 700-token decision budget, while B was sampled with the X2
prompt/context and 1600 tokens.

Consequences:

- The reported A→B drop (A `17/28 = 60.7 %`, B `7/24 = 29.2 %`) is the combined effect of the X2
  prompt/context/budget changes **and** D16, not the normaliser alone.
- The pre-normalisation reference already exists: `B_x2` (`c0cf5d8`) is `5/22 = 22.7 %`
  (`ab-summary.json → B_x2.metrics.repairs/repair_rate`). The D16-vs-predecessor comparison is
  **22.7 % → 29.2 %** (or `7/25 = 28.0 %` over all turns): no improvement in this sample. The thesis
  and `AUDIT_ANSWERS.md` report only the A→B number and attribute it to D16.
- `ab-summary.d16_normalisation.prompt_changed=false` / `prompt_note` (“byte-identical”) are true
  only relative to `main`, not relative to arm A, and are stated absolutely.
- The thesis sentence “Parametry obu odnóg są identyczne jak w pomiarze X2, więc różnica jest
  przypisywalna normalizacji D16” is defensible only as “identical to the X2 sampling parameters”;
  it reads as if A and B differ only by D16, which is false.

This is a contract/attribution blocker; it is not a source regression. The architect must reconcile
the baseline clause (the literal `4386cac..HEAD` check is impossible while arm A stays `4386cac`), and
the implementer must correct the thesis/answers/summary wording. A prompt-controlled A/B would be a
new arm and needs a contract amendment (and re-sampling, currently forbidden).

### B2 — `schema_repairs` does not implement the T3 definition (acceptance A5/A8)

TASKS T3 defines `schema_repairs` as “attempts>1 **with a non-transport rejection**”. The
implementation (`bench/metrics.py:151-153`) is:

```python
schema_repair_turns = [
    a for a in turns if a.attempts > 1 and _code(a.fallback_reason) not in TRANSPORT_FAILURES
]
```

It never requires a rejection. Recomputed from the traces with the contract predicate:

| arm | loose (current code) | strict (attempts>1 + non-transport rejection) |
|---|---|---|
| A | 17 | 0 (the `4386cac` trace predates `rejected_attempts`) |
| B | 7 | 7 |
| B+S2 | **4** | **3** |

The extra B+S2 turn is `tick 61 marta`: `attempts=3`, `degraded=True`,
`fallback_reason="E_STALE_SNAPSHOT"`, `rejected_attempts=[]`. It is a parked D15 contention failure,
not a schema repair. Therefore:

- `ab-summary.json → B_d16_with_s2.metrics.schema_repairs=4` and
  `schema_repair_rate=0.1739` (17.4 %) are **overstated**; the contract figure is `3/23 = 0.1304`
  (13.0 %).
- `docs/thesis/ch5.md:179` (“cztery tury wymagały naprawy schematu (17,4 %)”) is wrong under the
  contract definition.
- The test `test_metrics_split_schema_repairs_from_transport_failures`
  (`tests/unit/test_ab_metrics.py:94`) does not cover a non-transport degraded turn with
  `attempts>1` and no rejection, so it cannot catch this.

The code comment discloses the deliberate loosening (to keep A’s 17 multi-attempt turns comparable),
but that exception is not in the contract, is not applied consistently (A has no rejection records,
B/B+S2 do), and is not disclosed in the thesis. Either the metric must be tightened to the T3
definition (and A’s historical quantity reported separately/renamed), or the contract must be amended
to define “multi-attempt turn” and use it consistently. The auditor does not choose; the architect
does.

### B3 — thesis/answers miscount the B repairs

The B trace has **7 schema-repair turns / 8 rejection records**: `E_SCHEMA_MISSING_FIELD ×6` and
`E_JSON_PARSE ×2`; `tick 72` carries both (attempts=3). The thesis says “Pozostałe siedem napraw ma
dwa źródła. Dwie to `E_JSON_PARSE` … Sześć to `E_SCHEMA_MISSING_FIELD`” — 2 + 6 = 8 causes for 7
repairs, without stating that one turn carries both. `AUDIT_ANSWERS.md:2420` says “The 3 remaining B
repairs…” — there is no “3 remaining”; the measured count is 7 turns/8 rejections. This is a
reporting error in the same acceptance item as B2 and must be corrected with it.

---

## 6. Required remediation for this gate (bounded; no new feature)

1. **B2 (code + test + artefacts + thesis).** Implement the T3 predicate: a schema repair is a turn
   with `attempts>1` **and** at least one non-transport `RejectedAttempt`. Add a test covering the
   B+S2 tick-61 shape (`attempts>1`, `fallback_reason="E_STALE_SNAPSHOT"`, no rejections) and assert
   it is not a schema repair. Regenerate `ab-summary.json` and both arm summaries with
   `bench/ab_external.py --assemble` (no provider call), and update the tracked metric blocks.
   Update `docs/thesis/ch5.md` from `4 / 17,4 %` to the corrected `3 / 13,0 %` (or whatever the
   architect’s amended definition yields). If A’s 17 must stay comparable, add an explicit
   `multi_attempt_turns` (or `historical_repairs`) field and label it; do not silently count it as
   `schema_repairs`.
2. **B1 (architect + docs).** Reconcile the TASKS out-of-scope check: either replace
   `4386cac..HEAD` with the D16 baseline (`main..HEAD`) and state explicitly that the A→B delta is
   the combined X2+D16 effect, or authorise a prompt-controlled comparison (new arm; contract
   amendment). Correct `ab-summary.d16_normalisation.prompt_changed`/`prompt_note` to “unchanged by
   D16; arm A predates the X2 prompt/context/1600-token budget”, and report the incremental
   `B_x2` → `B_d16` comparison (`22.7 %` → `29.2 %` on comparable turns / `28.0 %` over all turns)
   in `AUDIT_ANSWERS.md` and the thesis, with the single-seed caveat. Do not claim the A→B drop is
   attributable to the normaliser alone.
3. **B3 (docs).** Fix the thesis “2 + 6 = 7” sentence to “7 turns / 8 rejections, tick 72 carries
   both”, and `AUDIT_ANSWERS.md:2420` from “3 remaining” to the measured 7 turns/8 rejections.
4. **Re-run the gate** after 1–3: `make audit`, ruff/mypy, unit/contract/e2e + integration +
   concurrency, and re-assemble the tracked artefacts. The auditor re-verifies; this report’s
   PARTIAL is not inherited.
5. **DOCX.** The `ch5.md` edits make the DOCX stale (`thesis WARN`). After the thesis wording is
   corrected, the architect/human must rebuild the DOCX in the main checkout
   (`docs/thesis/DOCX_NOTES.md`); this is outside the implementer’s and auditor’s write surface. Do
   not add the README status row until a passing verdict.

Minor evidence nit (correct with the above): several `file:line` references in `AUDIT_ANSWERS.md`
§2.5 are stale after the D16-R2 test additions — actual lines are
`test_ab_metrics.py:182` (dropped-key aggregation), `:261` (finish-reason), `:210` (missing-field/
extra-key residuals), `:287` (rationale classes), `:340` (dialogue classes), `:390` (unparseable
excerpt). The tests themselves pass.

---

## 7. Environment/known artefacts — not findings

- **`FAIL link` ×2** (`docs/thesis/README.md` → `praca … .pages`, `Architektura … .pdf`): both
  targets are gitignored and exist only in the main checkout; the worktree has neither, so the
  filesystem link check fails. `main` (`fa56693`) reports `0 fail, 0 warn`; the same check resolves
  both targets there. This is the documented fresh-worktree artefact (TD-010), not a repository
  finding.
- **`WARN thesis` (DOCX older than its sources):** real and expected — `docs/thesis/ch5.md` changed
  in this gate. The DOCX rebuild is an architect/human hand-off (see §6.5); the auditor does not edit
  the DOCX.
- **Scope addition disclosed, not a blocker:** `tick_engine.py:214-230` moves the `recorded_digest`
  stamp after the System-2 counters. This is outside T1–T3 but is a trace-integrity/diagnostic fix
  required for A7 (`replay --verify-checksums`); it changes no decision, validation, prompt or
  metric, and is covered by `tests/unit/test_tick_engine.py:40` (mutation confirmed). The architect
  should record it in the gate record.
- **`make audit` on `main`** is `0 fail, 0 warn`; the worktree’s two FAILs are the §7 link artefacts,
  not a difference in the code.

---

## 8. Verdict

**PARTIAL — not ready for merge.** The normaliser, hoisting, telemetry, transport attribution, run
configuration and replay-verifiable fresh measurement are implemented and independently tested
(A1–A4, A6, A7). A5/A8 fail because (B2) the `schema_repairs` predicate does not implement the T3
definition and over-counts B+S2 (`4/23` instead of `3/23`), (B3) the thesis/answers miscount 7 turns
vs 8 rejections, and (B1) the A→B comparison is confounded by the pre-D16 prompt/context/decision
budget changes that arm A predates, while the contract’s own `4386cac..HEAD` check fails and the
incremental `B_x2` → `B_d16` reference (22.7 % → 29.2 %) is not reported. Remediation is bounded to
the metric predicate/test/artefacts and the attribution wording; no new feature is required.

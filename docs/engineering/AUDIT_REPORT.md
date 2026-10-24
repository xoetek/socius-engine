# AUDIT_REPORT

Gate: D16
Commit: e1b2b1b4870b43597449ec69c2df991d82201346
Verdict: PASS
Ready for merge: yes
Waiver: none
Benchmark: D16 measured; mock bench stamped `dc70a2aab87220e1dbde7691e0f2dd3d2bc35f9f` (`dirty=False`)

> Round 44 — re-audit of `feature/d16-normalise` after the D16-R2 remediation of the round-43
> PARTIAL. Evidence: `docs/engineering/AUDIT_ANSWERS.md` `D16-R2` (§7), the D16-R2 diff
> `20a7fb6..e1b2b1b`, the tracked artefacts and the untracked traces. Read-only: no `src/**`,
> `tests/**`, `bench/**`, `benchmarks/**`, `world/**`, `scripts/**`, `Makefile`, DOCX, `TASKS.md` or
> `BACKLOG.md` was edited. Only this file was written; nothing was merged or pushed.

**Phase (actual).** Feature audit, D16 round 2 (`D16-R2` evidence). `TASKS.md` still carries
`Gate: D16`, `Worktree: .worktrees/d16-normalise`, `Branch: feature/d16-normalise`,
`Lifecycle: implementing` (advisory per `WORKFLOW.md` “State model”). The implementer’s execution
state is `AUDIT_ANSWERS.md` → `Status: READY_FOR_AUDIT`, `Round: D16-R2`.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `.worktrees/d16-normalise` |
| Branch | `feature/d16-normalise` |
| Audited commit (branch HEAD) | `e1b2b1b4870b43597449ec69c2df991d82201346` |
| Remediation commits | `7bc2de3` (strict T3 split, attribution, counts), `dc70a2a` (stamp reasoning), `e1b2b1b` (re-stamped CSVs + integration record) |
| Previous audit | `20a7fb6` (round 43, PARTIAL; in git history) |
| `main` | `fa56693805d13aef74fc327ab531d886f21ebc6c` — **contained** (`git merge-base --is-ancestor main HEAD` rc=0) |
| `git status --porcelain` | empty at start and before this report was written |
| `scripts/gate-root.sh --status` | Gate D16; worktree resolved; `Contains main: yes`; `Clean: yes` |

D16-R2 changed no product code: `git diff 87e4a32..HEAD -- src` is empty. The round-43 normaliser,
telemetry, digest and transport tests therefore still cover the same `src` bytes; the R2 changes are
`bench/metrics.py`, `bench/ab_external.py`, their unit tests, `docs/thesis/ch5.md`,
`AUDIT_ANSWERS.md` and three regenerated artefacts.

---

## 2. Commands run (exact)

Run from `.worktrees/d16-normalise`; the read-only `.runtime` link means `make` received
command-line cache overrides (environment workaround only).

| Command | Output |
|---|---|
| `make UV_CACHE_DIR=/tmp/audit-uv UV_PYTHON_INSTALL_DIR=/tmp/audit-py audit` | `audit: 2 fail, 1 warn, 8 info` — both FAILs are the documented fresh-worktree link artefacts, the WARN is the stale DOCX (§7) |
| `make … audit` (from `main`) | `audit: 0 fail, 0 warn, 8 info` |
| `RUFF_CACHE_DIR=/tmp/a2-ruff make … lint` | `All checks passed!` / `145 files already formatted` |
| `MYPY_CACHE_DIR=/tmp/a2-mypy make … typecheck` | `Success: no issues found in 47 source files` |
| `uv run pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `277 passed in 2.22s` |
| `DOCKER_HOST=tcp://localhost:2375 TESTCONTAINERS_HOST_OVERRIDE=localhost uv run pytest tests/integration …` | `45 passed in 13.40s` |
| `DOCKER_HOST=tcp://localhost:2375 TESTCONTAINERS_HOST_OVERRIDE=localhost uv run pytest tests/concurrency …` | `6 passed in 29.86s` |
| `uv run socius replay …/ab-armA/demo-42/trace.jsonl --verify-checksums` | `replay ok 80 ticks (80 COMMIT, 13 degraded), digests verified` |
| `uv run socius replay …/ab-armB-d16/trace.jsonl --verify-checksums` | `replay ok 80 ticks (80 COMMIT, 1 degraded), digests verified` |
| `uv run socius replay …/ab-armB-s2-d16/trace.jsonl --verify-checksums` | `replay ok 80 ticks (80 COMMIT, 2 degraded), digests verified` |
| `git diff --stat 87e4a32..HEAD -- src` | empty |
| `git diff --stat main..HEAD -- …/context_builder.py` | empty |
| `git diff --stat dc70a2a..HEAD -- src tests bench` | empty (benchmark stamp valid; audit INFO: `only docs/artefacts changed since`) |

Mutations (scratch copy `/tmp/d16-mut2`, no repository file edited):

| Mutation | Result |
|---|---|
| remove the `any(… rejected_attempts)` clause from `bench/metrics.py:165-171` | `2 failed, 8 passed` — both new D16-R2 tests fail, including `test_multi_attempt_turn_without_a_rejection_is_not_a_schema_repair` (`assert 1 == 0`) |
| round-43 normaliser/digest/transport/`_arm_block` mutations | unchanged `src`; the round-43 evidence still applies (normaliser no-op → 6 failed; digest exclusion removed → 1 failed; transport filter removed → 1 failed; run-config key removed → `KeyError`) |

The strict-predicate mutation is stronger than the one reported in `AUDIT_ANSWERS.md` §7.1 (the
implementer reported one failing test; removing the clause makes both new tests fail, because the
historical-A test also exercises the predicate).

---

## 3. Round-43 blockers — resolved

### B1 (attribution) — resolved

- `bench/ab_external.py:710-711` now records `prompt_changed_by_d16: false` and
  `prompt_changed_relative_to_arm_A: true`; the corrected `prompt_note` (`:713-721`) states that
  D16 touched no prompt/context/budget, that arm A (`4386cac`) predates the X2
  `SYSTEM_PROMPT`/`_structured_hint` rewrite, the context-builder change and the 1600-token budget
  (it ran `MAX_DECISION_TOKENS=700`), and that the D16-only comparison is `B_x2` → `B_d16`.
- `_repair_numbers` (`:516`) and `_incremental_comparison` (`:553`, emitted at `:758`) compute the
  incremental block from the tracked arm summaries (no hardcoded numbers). The tracked
  `ab-summary.json` now contains:
  `B_x2: multi_attempt_rate 0.2273 (5/22)`; `B_d16: multi_attempt_rate 0.2917 (7/24), 0.28 (7/25)`;
  `B_d16_with_s2: multi_attempt_rate 0.1739 (4/23)`.
- The thesis now says the A→B difference is the **combined X2+D16 effect** (`docs/thesis/ch5.md:97`,
  `:149`) and reports the D16-only comparison `22.7 % → 29.2 %` on comparable turns / `28.0 %` over
  all turns (`:151-152`), with “no improvement in this sample” and the single-seed caveat. The
  provenance paragraph (`:174`) repeats that arm A differs in prompt/context/decision budget.
- The literal TASKS out-of-scope check `git diff 4386cac..HEAD -- context_builder.py` still fails
  (59+/9−, pre-D16 X2 work) and `MAX_DECISION_TOKENS` was 700 at `4386cac` vs 1600 now. This is a
  **baseline-definition problem in the contract**, not a D16 change: `git diff main..HEAD` is empty
  for `context_builder.py` and the prompt constants. The implementer cannot edit `TASKS.md`; the
  architect must reconcile the clause (§6.1). The report no longer claims the A→B drop is D16-only.

### B2 (strict T3 schema repairs) — resolved

- `bench/metrics.py:159` defines `multi_attempt_turns` (every turn with `attempts>1`).
  `:165-171` defines the T3 strict set: not a transport fallback **and** at least one
  non-transport `RejectedAttempt`. `:172` defines `unclassified_multi_attempt_turns` (multi-attempt
  turns with no rejection record at all). The exported keys (`:190-204`) separate
  `schema_repairs`/`schema_repair_rate`(+`_all_turns`) from
  `multi_attempt_turns`/`multi_attempt_rate`(+`_all_turns`); the X2 aliases `repairs`/`repair_rate`
  explicitly mean the historical multi-attempt quantity.
- New tests: `test_multi_attempt_turn_without_a_rejection_is_not_a_schema_repair`
  (`tests/unit/test_ab_metrics.py:191`) covers the exact B+S2 tick-61 shape; the updated split test
  (`:94`) and `test_historical_multi_attempt_turns_are_not_called_schema_repairs` (`:225`) cover the
  arm-A shape. The mutation above fails the two new tests.
- Independent recomputation from the tracked traces with the current `metrics_from_reports`:

| arm | turns | multi-attempt | multi-attempt rate | unclassified | strict `schema_repairs` | strict rate |
|---|---|---|---|---|---|---|
| A `4386cac` | 38 | 17 | 0.6071 (17/28) | 17 | 0 (nothing decidable) | 0.0 |
| B_d16 | 25 | 7 | 0.2917 (7/24) | 0 | 7 | 0.2917 (7/24; 0.28 all turns) |
| B_d16_with_s2 | 23 | 4 | 0.1739 (4/23) | 1 | **3** | **0.1304** (3/23) |

  This matches the tracked `ab-summary.json` and both arm summaries. B+S2’s tick 61
  (`attempts=3`, `E_STALE_SNAPSHOT`, no rejection) is now `unclassified`, not a repair.
- The thesis has the three-way rows (`ch5.md:108-110`) and the B+S2 paragraph
  (`:203`) now says **three** schema repairs (13.0 %) and names tick 61 as parked D15 contention.

### B3 (repair counting) — resolved

- The thesis now says “Siedem tur naprawy to osiem odrzuceń: dwa `E_JSON_PARSE` i sześć
  `E_SCHEMA_MISSING_FIELD`; tick 72 niesie oba (`attempts=3`)” (`ch5.md:157`).
- `AUDIT_ANSWERS.md` §3.4 corrects the old “3 remaining” sentence in place to the measured 7 turns /
  8 rejections and names the tick-72 overlap (the correction is visible at the D16-R1 section).
- Source trace: B has 7 turns with `attempts>1` and 8 `RejectedAttempt` records
  (`E_SCHEMA_MISSING_FIELD` 6, `E_JSON_PARSE` 2); tick 72 carries both. Independently confirmed.

---

## 4. Acceptance — D16

| # | Requirement | Verdict | Evidence |
|---|---|---|---|
| A1 | Extra keys are dropped, not rejected | **pass** | `turn.py:133`, call `:565`; tests `test_envelope_normalisation.py:128/168/182`; `src` unchanged since `87e4a32`, round-43 mutation 6 failed; 277-test suite green |
| A2 | Hoisting is present-value-only | **pass** | `turn.py:171-182`; tests `:201`/`:216`; same `src`, tests green |
| A3 | Dropping cannot mask a missing value | **pass** | test `:239`; same `src` |
| A4 | One rejection per provider attempt survives | **pass** | test `:264`; X2 de-dup tests green; transport branch records one rejection (`turn.py:516`) |
| A5 | Dropped keys visible, not in the digest; metric split | **pass** | test `:303`; strict split `metrics.py:159-204`; new tests `test_ab_metrics.py:191/225`; recomputation table §3 |
| A6 | Failures attributable | **pass** | `transport_cause_text` `turn.py:187`; test `:348`; run config `test_ab_external.py:199`; `resolve_model_id` `client.py:197` + 4 tests; live `DeepSeek-V4.1-Flash` |
| A7 | Fresh measurement, both arms, replay-verified | **pass (note)** | B/B+S2 80/80, `dirty=false`, `reset_verified=true`, recorded command; all three traces replay; arms at `d95d966`, no `src` change through HEAD; measured tree = audited tree |
| A8 | The number is reported honestly | **pass** | strict split in `ab-summary.json`/arm summaries; A `0` decidable + 17 unclassified, B 7/24, B+S2 3/23; thesis `—`/7/3 with the combined-X2+D16 caveat and the `B_x2 → B_d16` incremental comparison; 7 turns/8 rejections stated |
| A9 | Mechanical gate | **pass (documented artefacts)** | 277 + 45 + 6 tests; ruff/mypy clean; audit 2 fresh-worktree link FAILs + DOCX WARN (main `0/0`); benchmark stamp `dc70a2a`, `dirty=False`, audit INFO |

Measurement summary (tracked `ab-summary.json`): A 38 turns / 16 degraded / 10 transport failures;
B 25 / 1 / 1; B+S2 23 / 2 (both `E_STALE_SNAPSHOT`, ticks 61 and 71) / 0. Normalisation telemetry:
`dropped_keys=0`, `extra_key_rejections=0`, `hoistable_rationale_rejections=0` in both fresh arms;
the residual decision-level `rationale` class is 6 (B) / 3 (B+S2); `missing_dialogue_rejections=0`.
The 2 `E_JSON_PARSE` B rejections are named, with tick 72 carrying both classes.

---

## 5. Scope check

`git diff main...HEAD` contains `src/**` (normaliser, telemetry, digest stamp, `resolve_model_id`),
`tests/**`, `bench/**` (metrics/assembly), `benchmarks/results/**` (generated), `docs/thesis/ch5.md`,
`AUDIT_ANSWERS.md`, `AUDIT_REPORT.md` and the previous gate commits. It does **not** contain
`TASKS.md`, `BACKLOG.md`, `README.md` or the DOCX. No parked idea was implemented early. The
`tick_engine.py` digest-stamp fix remains the one disclosed addition outside T1–T3; it is a
trace-integrity/diagnostic fix required for A7, changes no decision/validation/prompt, and is
covered by `tests/unit/test_tick_engine.py:40` (mutation confirmed in round 43).

---

## 6. Required architect/human actions (not implementation blockers)

1. **Reconcile the TASKS out-of-scope baseline clause.** D16 “Out of scope” literally requires
   `git diff 4386cac..HEAD -- …/context_builder.py` to be empty and the prompt constants unchanged.
   That cannot hold while arm A stays `4386cac`: the X2 prompt/context/1600-token changes are already
   on `main`, and D16 changed none of them (`main..HEAD` empty). Replace the check with the D16
   baseline (`main..HEAD`) and state that A→B is the combined X2+D16 effect, while the D16-only
   comparison is `B_x2 → B_d16` (or authorise a prompt-controlled arm as a new gate). The
   implementer cannot edit `TASKS.md`; the architect owns it. A `TASKS.md`-only change after this
   audited commit is tolerated by `merge-gate`.
2. **Rebuild the DOCX after merge** in the main checkout (`docs/thesis/DOCX_NOTES.md`). The `ch5.md`
   correction makes the tracked DOCX stale (the `thesis` WARN); the `.pages` source is absent from
   the worktree and the DOCX is outside the implementer/auditor write surface. Do this on `main`
   after merge, not on the branch (a DOCX change after the audited commit is not in the merge-gate’s
   allowed post-audit delta).
3. **Optional documentation cleanup (do not change after this audit unless re-auditing).** The
   historical `D16-R1` §3.5 “Honest reading” still says “B moves the schema-repair rate from 60.7 %
   (17/28) to 29.2 % (7/24)”, which is the superseded mixed metric; the D16-R2 header and §7.2
   supersede it and the current evidence is correct. If it is edited, the `AUDIT_ANSWERS.md` change
   is outside the merge-gate’s allowed post-audit delta (README/AUDIT_REPORT/TASKS only), so either
   accept the R2 supersede or re-audit. The `A_baseline` strict `schema_repairs: 0` /
   `schema_repair_rate: 0.0` is accompanied by `unclassified_multi_attempt_turns: 17` and
   `metric_definitions`; the thesis uses `—`. Optionally use `null`/`—` for A’s strict rate; not a
   gate blocker.
4. **README status row** was not changed here: the task instruction is to commit only
   `AUDIT_REPORT.md`. A README-only change after this audited commit is tolerated by `merge-gate`;
   the auditor can add the D16 row with the numbers/caveat from §4 in a follow-up.

---

## 7. Environment/known artefacts — not findings

- **`FAIL link` ×2** (`docs/thesis/README.md` → `praca … .pages`, `Architektura … .pdf`): both
  targets are gitignored and exist only in the main checkout; the worktree has neither, so the
  filesystem link check fails. `main` (`fa56693`) reports `0 fail, 0 warn` and resolves both. This
  is the documented fresh-worktree artefact (TD-010), not a repository finding.
- **`WARN thesis` (DOCX older than its sources):** real and expected — `docs/thesis/ch5.md` changed
  in this gate. The rebuild is the architect/human hand-off in §6.2.
- **Benchmark stamp:** rows are stamped `dc70a2aab87220e1dbde7691e0f2dd3d2bc35f9f`,
  `dirty=False`; `git diff dc70a2a..HEAD -- src tests bench` is empty, so the stamp is valid. The
  audit reports `only docs/artefacts changed since` for both CSVs (INFO).

---

## 8. Verdict

**PASS — ready for merge.** The round-43 blockers are remediated and independently verified:
(B2) `schema_repairs` now requires a non-transport rejection and B+S2 is correctly
`3/23 = 13.0 %` with tick 61 classified as parked D15 contention; (B3) the thesis and answers
state 7 repair turns / 8 rejections with the tick-72 overlap; (B1) the summary and thesis now
report the A→B delta as the combined X2+D16 effect and the D16-only comparison as
`B_x2 22.7 % → B_d16 29.2 %` (28.0 % all turns), with “no improvement in this sample” and the
single-seed caveat. A1–A9 hold on a clean tree; the only remaining actions are the architect’s
`TASKS.md` baseline reconciliation and the post-merge DOCX rebuild, neither of which requires a
code change. The auditor’s PASS is the only thing that closes D16.

# AUDIT_REPORT

Gate: D25
Commit: 27ba0acce85ef32223293289a5cc6f7d50a7cb8b
Verdict: PASS
Ready for merge: yes
Waiver: none
Benchmark: neutral — no re-stamp (measurement-only gate: `src/**` and `world/**` unchanged, no new provider arm, no tracked benchmark artefact rewritten)

> Round 49 — first audit of `feature/d25-measurement` for gate **D25** (measurement honesty: outcome,
> answerhood, degeneracy v2). Evidence read from the active worktree, never from `main`’s older
> copies: `TASKS.md` §D25, `AUDIT_ANSWERS.md` → `D25-R1` (line 3665 onward), the branch diff, the
> tracked `benchmarks/results/measurement-v2.json`, and the five stored traces in the retained
> `d21-prompt-contract` worktree. Read-only audit: no `src/**`, `tests/**`, `bench/**`,
> `benchmarks/**`, `world/**`, `scripts/**`, `Makefile`, DOCX, `TASKS.md`, `BACKLOG.md` or
> `TECH_DEBT.md` was edited. Only `AUDIT_REPORT.md` and the README status row were written; nothing
> was merged or pushed, and no worktree was created or repaired.

**Phase (actual).** Feature audit, first round of D25. `TASKS.md` carries `Gate: D25`,
`Worktree: .worktrees/d25-measurement`, `Branch: feature/d25-measurement`,
`Lifecycle: implementing` (advisory per `WORKFLOW.md`). The implementer’s state is
`AUDIT_ANSWERS.md` → `Status: READY_FOR_AUDIT`, `Round: D25-R1`. This is **not** a cleanup gate:
`CLEANUP_ANSWERS.md`/`TECH_DEBT.md` are irrelevant here and were not used as evidence.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `.worktrees/d25-measurement` (resolved by `scripts/gate-root.sh --status`) |
| Branch | `feature/d25-measurement` (matches `TASKS.md`) |
| Audited commit (branch HEAD) | `27ba0acce85ef32223293289a5cc6f7d50a7cb8b` |
| `main` | `c1e04d08be5bf1634dbedca1e52509c0d3893c84` — **contained** (`Contains main: yes`) |
| Branch commits ahead of `main` | 1 (`27ba0ac`, the whole gate) |
| Worktree state | `Clean: yes` before and after the audit |
| `git diff main..HEAD -- src` | **empty** (`rc=0`) — no behaviour change |
| `git diff main..HEAD -- world scripts Makefile docs/thesis` | **empty** |
| `git diff main..HEAD -- docs/engineering/TASKS.md docs/engineering/BACKLOG.md` | **empty** — the implementer did not edit the contract |

```text
$ scripts/gate-root.sh --status
Gate: D25
Lifecycle: implementing
Branch: feature/d25-measurement
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d25-measurement
HEAD: 27ba0ac
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d25-measurement (write AUDIT_ANSWERS/AUDIT_REPORT/CLEANUP_ANSWERS/TECH_DEBT here)

$ git log --oneline main..HEAD
27ba0ac D25: measurement honesty — outcome, answerhood, degeneracy v2

$ git diff --stat main...HEAD
 bench/ab_external.py                         |   78 +-
 bench/measurement_v2.py                      |  227 ++
 bench/metrics.py                             |  708 ++++-
 bench/prompt_capture.py                      |  147 ++
 bench/review_sample.py                       |  333 +++
 bench/trace_lookup.py                        |  107 +
 benchmarks/results/measurement-v2.json       | 3599 +++++++++++++++++++++++++++++++++++++++++
 docs/engineering/AUDIT_ANSWERS.md            |  394 +++
 tests/integration/test_d25_prompt_capture.py |  187 ++
 tests/unit/test_ab_metrics.py                |   65 +-
 tests/unit/test_d25_measurement.py           |  805 ++++++
 tests/unit/test_d25_review_sample.py         |  403 +++++++++
 12 files changed, 7010 insertions(+), 43 deletions(-)
```

No existing tracked benchmark artefact was re-stamped (`git diff --name-status main...HEAD --
benchmarks` shows only `A benchmarks/results/measurement-v2.json`).

---

## 2. Commands run (exact, in `.worktrees/d25-measurement` at `27ba0ac`)

`UV_CACHE_DIR`/`RUFF_CACHE_DIR`/`MYPY_CACHE_DIR` were redirected to `/tmp` because the worktree’s
linked `.runtime` cache is shared/read-only in this environment (the same documented environment
workaround the implementer used; no repository file changed).

| Command | Output |
|---|---|
| `uv run --python 3.11 pytest tests/unit tests/contract tests/e2e -o addopts="" -q` | `345 passed in 2.65s` |
| `uv run --python 3.11 pytest tests/unit/test_d25_measurement.py tests/unit/test_d25_review_sample.py tests/unit/test_ab_metrics.py tests/unit/test_ab_external.py -o addopts="" -q` | `51 passed in 0.42s` |
| `DOCKER_HOST=tcp://localhost:2375 TESTCONTAINERS_HOST_OVERRIDE=localhost … pytest tests/integration -o addopts="" -q` | `46 passed in 13.72s` |
| `DOCKER_HOST=… … pytest tests/concurrency -o addopts="" -q` | `6 passed in 24.15s` |
| `uv run --python 3.11 ruff check .` | `All checks passed!` |
| `uv run --python 3.11 ruff format --check .` | `155 files already formatted` |
| `uv run --python 3.11 mypy --strict src/socius_engine/{domain,graph,orchestrator,inference}` | `Success: no issues found in 47 source files` |
| `make audit` (worktree) | `audit: 0 fail, 1 warn, 8 info` |
| `make audit` (`main`, same environment) | `audit: 0 fail, 0 warn, 8 info` |

The single `WARN` is `DOCX is older than its sources` — the documented mtime artefact
(`tools/audit_repo.py:134-145`, TD-010b). It is **not** a finding for this gate: no thesis source,
DOCX or `docs/thesis/**` file changed in the branch (`git diff main...HEAD -- docs/thesis` empty),
and the same command on `main` is `0 fail, 0 warn`. The two `docs/thesis` link `FAIL`s named in the
role prompt do not reproduce in either tree (fixed in `f688a3d`).

The worktree’s two bench `INFO` rows read `benchmark-neutral cleanup since (tests/imports/deletions)`
instead of `main`’s `only docs/artefacts changed`, because `bench/**` and `tests/**` are part of this
measurement gate. That is honest for this gate: the changed `bench/` code only adds diagnostics and an
opt-in recorder; no `src` decision path changed, no tracked `summary.csv`/`ablations` row was
regenerated, and T5 explicitly forbids re-stamping. The auditor verified the `bench` diff rather than
trusting the label.

---

## 3. Acceptance — D25 (independently verified)

| # | Requirement | Verdict | Evidence (verified in this tree, not copied from the answers) |
|---|---|---|---|
| A1 | Pooled degeneracy keys unchanged | **pass** | Independent oracle: `git show main:bench/metrics.py` (the real D20 implementation) was imported from `/tmp` and run against the D25 code on **all five** stored traces. Only the five declared siblings are added (`by_speaker`, `by_pair`, `adjacency`, `bootstrap`, `intervals`); every D20 pooled key — including nested `six_gram_reuse`/`engine_vocabulary` — is byte-identical. `B_d21` recomputes `reused_ratio 0.1703`, `max_document_frequency 2`, `mattr_50 0.8506`. In-tree test: `tests/unit/test_d25_measurement.py:292` `test_pooled_d21_block_matches_the_recorded_numbers` (recomputes from the trace when present) and `:244` `test_pooled_degeneracy_keys_are_unchanged_from_d20` (D20 algorithm copied in-code). Source: `bench/metrics.py:418` `_group_stats`, `:653` `degeneracy_from_reports` |
| A2 | Per-speaker and per-pair sub-blocks differ from pooled | **pass** | `bench/metrics.py:672-692`; `test_by_speaker_and_by_pair_separate_self_repetition_from_echo` (pooled > 0, one speaker exactly 1.0, the other 0.0). On the real D21 treatment trace: `by_speaker = {kael: 0.0366, barris: 0.2876}`, `by_pair = {kael->barris: 0.0366, barris->kael: 0.2876}` — the pooled 0.1703 is one speaker, which is the point of the split |
| A3 | Adjacency-aware repetition at 5 and 15 ticks | **pass** | `bench/metrics.py:520` `_adjacency` (difflib ≥ 0.85, same speaker, windows 5/15, per speaker too); `test_adjacency_repetition_is_measured_at_both_windows` asserts `{count 1, n 1}` at 5 and `{count 2, n 3}` at 15 with a cross-speaker echo excluded. Independent mutation (disable the comparison) → that test fails (§6) |
| A4 | Vocabulary split separates prompt-mandated time from engine keys | **pass** | `bench/metrics.py:155-157` (`PROMPT_MANDATED_TIME = {tick, ticks}`, `ENGINE_KEYS = ENGINE_VOCABULARY − PROMPT_MANDATED_TIME`), `:497-509`; `test_vocabulary_split_separates_prompt_time_from_engine_keys`. On `B_d21`: `prompt_mandated_time.matches = 5`, `engine_keys.matches = 0` (≥ 5 and = 0 as required) |
| A5 | Intervals everywhere a ratio is reported | **pass** | `wilson_interval` `bench/metrics.py:305`, `ratio_block` `:320`; `test_wilson_interval_matches_the_closed_form` pins `(0,10)`, `(5,10)`, `(10,10)`, `(1,20)` and the `n=0` case. `intervals` is present in the pooled block and in every `by_speaker`/`by_pair` block; adjacency, vocabulary split and answerhood all return `ratio_block` shapes. Mutation of the formula → A5/A3/A8 tests fail (§6) |
| A6 | Outcome separates claim from effect | **pass** | `bench/metrics.py:826` (`_committed_task_transition`, the gatekeeper’s mapping), `:851` (`outcome_from_reports`); `test_outcome_separates_the_claim_from_the_verified_effect`, `test_committed_transition_mapping_agrees_with_the_gatekeeper` (calls the real `to_validated_actions`, so the local mapping cannot drift), `test_outcome_without_a_descriptor_never_invents_a_zero`, `test_scenario_descriptor_matches_the_tracked_fixture`. On **both** D21 arms (regenerated table): `claims_completed_tasks = 1`, `verified_task_closures = 0` with `verified_task_closures_n = 3`, and `verified_task_failures = 1` — the acceptance-critical fact is exposed. Mutation → 2 tests fail (§6) |
| A7 | No behaviour change | **pass** | `git diff main..HEAD -- src` empty; `git diff main...HEAD -- world scripts Makefile` empty; `test_prompt_capture_does_not_change_the_tick_digest` (integration) runs the same 4 ticks with capture off and on and asserts identical `deterministic_digest()` per tick, one record per S1 call, and that the prompt text never appears in `trace.jsonl`. All five stored traces replay in this tree: `replay ok 80 ticks (80 COMMIT, …), digests verified` for `ab-armB-d16`, `ab-armB-d20`, `ab-armB-s2-d20`, `ab-armB-d21-base`, `ab-armB-d21` |
| A8 | Answerhood computed from the trace | **pass** | `bench/metrics.py:715`; `test_answerhood_counts_replies_inside_5_and_15_ticks` (reply at +4 counts in both windows, +13 only in 15, a reply to a third party does not count, unanswered examples carry ticks 20 and 40), `test_answerhood_is_empty_without_questions`. On `B_d21`: `questions 8, answered_5 3 (0.375, Wilson [0.1368, 0.6943]), answered_15 7`; `B_d21_base`: `2 / 1 / 2`. Unanswered examples quote real ticks (15, 24, 48, 61, …). The lexical predicate is disclosed in-block (`question_predicate`) and per marker |
| A9 | Derived table committed and reproducible | **pass** | `benchmarks/results/measurement-v2.json` (tracked, 5 arms). Two independent CLI runs to `/tmp` (`uv run python bench/measurement_v2.py --ticks 80 --out …`) were byte-identical to each other **and to the tracked file** (`cmp` → `BYTE-IDENTICAL-2RUNS`, `TRACKED-MATCHES`). Each arm records the trace SHA-256; I recomputed all five from the retained traces and every hash matches (`B_d16 c9bf1d8…`, `B_d20 9142543…`, `B_d20_s2 682fa03…`, `B_d21_base b0977cc…`, `B_d21 62960b3…`). Missing trace → exit 2 + `BLOCKED`, nothing written (`test_trace_lookup_reports_missing_arms_instead_of_guessing`) |
| A10 | Mechanical gate | **pass** | §2: 345 + 46 + 6 green, ruff check + format clean, mypy strict clean (47 files), `make audit` `0 fail, 1 warn (DOCX mtime), 8 info`; `main` reports `0 fail, 0 warn` in the same environment |
| A11 | Honest reporting | **pass** | `AUDIT_ANSWERS.md` §0 states “no behaviour changed, no quality claim” and names three concrete miscalibrations the old pooled block collapsed; I re-verified each on the traces: D21 df = 2 with per-speaker `barris 0.2876` / `kael 0.0366` and 0 self near-duplicates (cross-speaker echo, not a stock phrase); `tick` ×5 is prompt-mandated (`engine_keys = 0`); `completed_tasks = 1` is a claim while `verified_task_closures = 0`. The table carries a “no arm is better” reading discipline |
| A12 | Variance honesty | **pass** | `bench/metrics.py:581` `_bootstrap` (1 000 resamples, seed `20251025`, 5–95 % band) for the three headline ratios; `bench/measurement_v2.py:50` `NOTES` verbatim and `:59` `NOISE_FLOOR`; `:101` `_comparisons`. The tracked table carries the exact limitation sentence, the D21 run-to-run floor (`attempts 21→22`, `truncated 0→1`, `degraded 0→1`, `hoisted_rationale 3→2` — verified against `archive/TASKS-HISTORY.md` §D21-T3 at lines 1742-1744), and `B_d16 vs B_d20` labels `distinct_opener_ratio` and `prompt_mandated_time` `indistinguishable`. Tests: `test_derived_table_records_the_variance_limitations`, `test_tracked_table_is_reproducible_and_labels_indistinguishable` |
| A13 | Blind review sheet | **gap (recorded, not blocking)** | `bench/review_sample.py:200` `build_sheet`, `:185` `_render_key`; I regenerated the sheet to `/tmp`: 20 rows, 10 per arm (`key` confirms `B_d21_base` ×10 / `B_d21` ×10), seed `25` recorded, no arm label in the sheet (`grep` count 0), key in a separate file, both gitignored (`.gitignore:30,42`). The pasted rows in `AUDIT_ANSWERS.md` §7 are content-identical to the regenerated sheet (only the empty-cell padding differs). The sheet is **unrated**; per the contract that is a recorded gap, not a pass, and it does not block the other items |

### 3.1 Independent A1 recomputation (old D20 code vs new code, five traces)

```text
$ uv run --python 3.11 python /tmp/audit-d25/compare_pooled.py
B_d16: extra=['adjacency', 'bootstrap', 'by_pair', 'by_speaker', 'intervals'] missing=[]
  pooled: reuse=0.0288 df=3 mattr=0.8368 openers=0.1875 prompt_time=16 engine_keys=0 adj5=0/6 adj15=0/14
B_d20: extra=[…same five…] missing=[]
  pooled: reuse=0.1597 df=6 mattr=0.8278 openers=0.1333 prompt_time=13 engine_keys=0 adj5=0/5 adj15=0/13
B_d20_s2: extra=[…] missing=[]
  pooled: reuse=0.0627 df=2 mattr=0.8483 openers=0.1538 prompt_time=6 engine_keys=0 adj5=0/4 adj15=0/10
B_d21_base: extra=[…] missing=[]
  pooled: reuse=0.0273 df=2 mattr=0.9354 openers=0.4167 prompt_time=0 engine_keys=0 adj5=0/1 adj15=0/10
B_d21: extra=[…] missing=[]
  pooled: reuse=0.1703 df=2 mattr=0.8506 openers=0.1429 prompt_time=5 engine_keys=0 adj5=0/4 adj15=0/12
RESULT: OK
```

The oracle is `main`’s real `degeneracy_from_reports`; the comparison covers every D20 top-level key,
the nested `six_gram_reuse`/`engine_vocabulary` contents (with the two new split keys projected out),
and the per-arm values. Nothing D20 produced moved.

### 3.2 The derived table’s outcome block (A6), all five arms

| arm | claims | closures / n | failures | effect changes / n | transitions |
|---|---|---|---|---|---|
| `B_d16` | 0 | 0 / 3 | 0 | 0 / 4 | two `task_claim`s only |
| `B_d20` | 1 | 0 / 3 | 1 | 0 / 4 | `t_seed_debt`: in_progress → failed (`FAILED`) |
| `B_d20_s2` | 1 | 0 / 3 | 1 | 0 / 4 | `t_seed_herbs`: in_progress → failed (`PARTIAL`) |
| `B_d21_base` | 1 | 0 / 3 | 1 | 0 / 4 | `t_seed_debt`: in_progress → failed (`PARTIAL`) |
| `B_d21` | 1 | 0 / 3 | 1 | 0 / 4 | `t_seed_debt`: in_progress → failed (`FAILED`) |

The contract’s acceptance-critical reading (`claims_completed_tasks = 1` but no closure) is exactly
what the table exposes. The implementer’s one explicit contract reading (`AUDIT_ANSWERS.md` §1.1:
`verified_task_closures` means “reached `done`”, terminal failures are reported separately) is
consistent with A6’s binding number `verified_task_closures = 0`; it is recorded there for the
architect, not silently changed. The underlying `PARTIAL → failed` collapse is pre-existing `src`
behaviour, out of D25 scope, and is only made visible.

### 3.3 Answerhood caveat (disclosed, not a failure)

The question predicate is a lexical proxy (`?` or a token in `QUESTION_TOKENS`,
`bench/metrics.py:173`). On the D21 trace it counts `gdzie` and `jaka` inside relative clauses
(“wiem, gdzie cię szukać”, “każdą dodatkową zmianę, jaka się trafi”), so `questions = 8` includes
false positives and the answered ratios are noisy. This does not violate A8 (which requires
questions / answered-5 / ratio + interval / real ticks, all present); it is disclosed in the block
(`question_predicate`, `question_markers`) and is exactly why T7’s blind human sheet exists. The
numbers must be read as “cannot separate”, not as rates — which the table’s notes say.

---

## 4. Scope check

* **No behaviour change:** `src/**` diff empty; `world/**`, `scripts/**`, `Makefile` diff empty;
  `SYSTEM_PROMPT`, `engine/`, thresholds, decoding untouched. No new provider call: the new scripts
  only read JSONL (`bench/measurement_v2.py`, `bench/review_sample.py`, `bench/trace_lookup.py`),
  and the integration test uses `MockInference`. No new arm/seed/model id was created.
* **No contract edit:** `TASKS.md` and `BACKLOG.md` are identical to `main`.
* **No thesis/DOCX edit:** `docs/thesis/**` diff empty; the DOCX is untouched.
* **No re-stamp:** the only benchmark change is the new `benchmarks/results/measurement-v2.json`;
  `summary.csv`, `ablations/summary.csv` and every `benchmarks/results/external/ab-*` summary are
  untouched. `bench/ab_external.py --assemble` was deliberately not run, as disclosed.
* **Parked work not implemented early:** nothing from D26 (no resampling/sampling dimension), no LLM
  judge, no D21-a/D22/D23/D24/D18, no repair-rate work. The prompt capture (T4) is only the
  prerequisite, default-off.
* Subagent use (`impl-bench` for `bench/review_sample.py` + its tests) is disclosed and the two files
  are new; the reviewer checked the rest of the diff is the implementer’s own.

---

## 5. Findings (non-blocking)

These do not affect A1–A12 and do not block the merge; they are recorded so the next docs touch does
not inherit a false statement.

1. **F1 — stale test reference in a docstring.** `bench/metrics.py:61` says
   `tests/integration/test_d25_outcome_graph.py` proves the outcome equivalence against a real graph
   “for every mapped action kind”. **That file does not exist** (only
   `tests/integration/test_d25_prompt_capture.py` was added). The substance is nonetheless proven by
   `tests/unit/test_d25_measurement.py:541`
   `test_committed_transition_mapping_agrees_with_the_gatekeeper`, which compares the local mapping to
   the real `to_validated_actions` for `BEGIN_TASK`/`COMPLETE_TASK`/`INTERACT_WITH`/`WAIT`, plus
   `test_scenario_descriptor_matches_the_tracked_fixture`. Likewise `AUDIT_ANSWERS.md` §1.1’s
   “I verified that against a real Neo4j graph” has no reproducible artefact in the tree. The
   docstring/reference should be corrected to name the unit test that actually exists.
2. **F2 — CI fallback is weak for A1.** `test_pooled_d21_block_matches_the_recorded_numbers` falls
   back to reading the tracked table when the traces are absent, so in a bare CI checkout that
   assertion is vacuous about the code. In this worktree the traces are reachable and the test
   recomputes; the auditor additionally reproduced the comparison with `main`’s D20 implementation
   (§3.1), which is the stronger check.
3. **F3 — lexical answerhood predicate over-counts** relative clauses (`gdzie`, `jaka`), as disclosed
   in §3.3. Correct design choice for a deterministic, trace-only instrument, but the numbers should
   not be quoted as question/answer rates.

---

## 6. Acceptance tests have teeth (independent mutation, repository untouched)

`bench/` and `tests/` were copied to `/tmp/audit-d25/mutant` (with `src/`, `world/` and the derived
table symlinked) and mutated there; no worktree file was modified (`git status --porcelain` empty
before and after).

```text
# mutation 1 — stop emitting by_speaker
3 failed, 14 passed, 1 skipped
FAILED test_pooled_degeneracy_keys_are_unchanged_from_d20
FAILED test_by_speaker_and_by_pair_separate_self_repetition_from_echo
FAILED test_metrics_block_carries_the_new_instruments

# mutation 2 — make _committed_task_transition return None (outcome loses verified transitions)
2 failed, 15 passed, 1 skipped
FAILED test_outcome_separates_the_claim_from_the_verified_effect
FAILED test_committed_transition_mapping_agrees_with_the_gatekeeper

# mutation 3 — break the Wilson interval ([0,1] for every k,n)
3 failed, 14 passed, 1 skipped
FAILED test_wilson_interval_matches_the_closed_form
FAILED test_adjacency_repetition_is_measured_at_both_windows
FAILED test_answerhood_counts_replies_inside_5_and_15_ticks

# mutation 4 — disable the adjacency comparison
1 failed, 16 passed, 1 skipped
FAILED test_adjacency_repetition_is_measured_at_both_windows
```

Removing a block (A2), the verified-transition replay (A6), the interval formula (A5) or the
adjacency comparison (A3) each breaks named tests. `test_prompt_capture_does_not_change_the_tick_digest`
and `test_tracked_table_is_reproducible_and_labels_indistinguishable` provide the same teeth for A7
and A9/A12 when the traces are present.

---

## 7. Blockers

None. A1–A12 hold; A13 is a recorded gap while the sheet is unrated, which the contract explicitly
says does not block the other items.

---

## 8. Required remediation for this gate

None that blocks D25. Before the next touch of `bench/metrics.py`, correct F1 (the docstring must name
`tests/unit/test_d25_measurement.py::test_committed_transition_mapping_agrees_with_the_gatekeeper`,
not the non-existent integration file); F2/F3 are recorded caveats, not gate conditions. A13 stays
open until the human owner and the architect fill the 20-row sheet and paste it into
`AUDIT_ANSWERS.md` with attribution — the instrument and the blind sheet are ready.

---

## 9. Verdict

**PASS.** The gate does what D25 asked: it adds measurement instruments and commits one reproducible
derived table over the stored traces, changes no behaviour, changes no prompt/world/policy, makes no
quality claim, and leaves every D20 pooled number byte-identical (independently re-derived against
`main`’s implementation on all five traces). The D21 pair now reads honestly — the 17.03 % “reuse” is
cross-speaker echo (`df = 2`, one speaker 0.2876), the “engine leakage” is the prompt-mandated word
`tick`, and the single `COMPLETE_TASK` is a claim with `verified_task_closures = 0` — with Wilson
intervals, bootstrap bands, the measured D21 noise floor and explicit `indistinguishable` labels.
Ready for merge: **yes**; no waiver is needed or recorded.

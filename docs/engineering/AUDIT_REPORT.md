# AUDIT_REPORT

Gate: X2 — narrator wired, repair measured, 80-tick A/B (X2-T5 close-out)
Commit: 4d4dc865adda007b4c2f7518050a2a8adfcaca42
Verdict: FAIL
Ready for merge: no

> Round 35 (auditor) — independent verification of `AUDIT_ANSWERS.md` Round 34 and the X2-T5
> remediation. This supersedes the Round 32 verdict; it is a fresh audit of the current branch, not
> a re-statement of the old findings. The audit was read-only: no `src/**`, `tests/**`,
> `benchmarks/**`, `world/**`, `scripts/**`, `Makefile`, DOCX, `TASKS.md`, `BACKLOG.md` or source
> test was edited. `AUDIT_REPORT.md` is the only file written. README was deliberately **not**
> updated because the gate did not pass.
>
> **Tree audited.** Recorded worktree `.worktrees/x2-s2-contract`, branch
> `feature/x2-s2-contract`, HEAD `4d4dc865adda007b4c2f7518050a2a8adfcaca42` (the answers commit;
> code/artefact HEAD `84985e5b7a3fe02389d695772720002a7d949673`). `git merge-base --is-ancestor
> main HEAD` is true; the worktree is clean. `TASKS.md` in this worktree has the `Worktree:` /
> `Branch:` header and contains X2-T5, so the gate is auditable.
>
> The mechanical gate is green. This FAIL is substantive: a required S2-contention count is absent
> from the tracked metrics and the thesis states the opposite of what the recorded trace contains;
> `scale.json` was not regenerated; and the residual-field evidence path is still not in the
> recorded `error_detail`.

---

## 1. Commands run (exact)

Run in `.worktrees/x2-s2-contract` with `UV_CACHE_DIR=/tmp/pi-uv-cache2` (the worktree's
`.runtime/cache` is read-only in this sandbox). Docker was reached via the host relay
(`DOCKER_HOST=tcp://localhost:2375`, `TESTCONTAINERS_HOST_OVERRIDE=localhost`).

| Command | Output |
|---|---|
| `make UV_CACHE_DIR=/tmp/pi-uv-cache2 audit` | `audit: 0 fail, 0 warn, 8 info` |
| `make UV_CACHE_DIR=/tmp/pi-uv-cache2 lint` | `All checks passed!` / `136 files already formatted` |
| `make UV_CACHE_DIR=/tmp/pi-uv-cache2 typecheck` | `Success: no issues found in 47 source files` |
| `uv run pytest tests/unit tests/contract tests/e2e -o addopts="" -q` | `249 passed in 2.12s` |
| `uv run pytest tests/integration -o addopts="" -q` | `45 passed in 15.25s` |
| `uv run pytest tests/concurrency -o addopts="" -q` | `6 passed in 29.98s` |
| `uv run socius replay …/ab-armA/demo-42/trace.jsonl --verify-checksums` | `replay ok 80 ticks (80 COMMIT, 13 degraded), digests verified` |
| `uv run socius replay …/ab-armB-final/trace.jsonl --verify-checksums` | `replay ok 80 ticks (80 COMMIT, 0 degraded), digests verified` |
| `uv run socius replay …/ab-armB-s2-final/trace.jsonl --verify-checksums` | `replay ok 80 ticks (80 COMMIT, 5 degraded), digests verified` |
| `uv run socius replay …/benchmarks/evidence/run-{1,2,3}/trace.jsonl --verify-checksums` | all `replay ok 50 ticks, digests verified` |
| `git status --short` | clean |
| `git merge-base --is-ancestor main HEAD` | rc=0 |

`make audit` without the `UV_CACHE_DIR` override fails in this sandbox with
`Could not acquire lock … .runtime/cache`, an environment permission error, not a repository
finding. The audit script itself and the `uv` commands above pass.

---

## 2. Evidence by task

| Task | Verdict | Evidence |
|---|---|---|
| **T1** S2 live | **PASS** | `inference/factory.py`; `cli/commands/run.py`; `tick_engine.py:201-226` (spawn never awaited). `tests/unit/test_provider_roles.py` (3), `test_synthesizer.py::test_maybe_spawn_does_not_block`, `test_s2_context_uses_builder_under_s2_budget`. Final B+S2 trace: `system2_calls=8 skipped=72 committed=8 rejected=0 errors=0`, tick mean/max `1461/14 312 ms` vs B `2078/28 565 ms`; accepted proposal visible as `system2_last_committed` (tick 70, `a3f1c9d2-…`, `REFLECTION`). |
| **T2.1** server-owned identity | **PASS** | `turn.py:83-99`; `test_x2_closeout.py:135` `test_model_supplied_identity_is_overwritten` (bogus `decision_id`, wrong `tick_id`, impostor agent, missing `context_id` → 1 attempt, 0 rejections, authoritative ids). Mutation: `decision_id` assignment → `setdefault` fails the named test. |
| **T2.2** full action contract | **PASS** | `turn.py:313-345`; `test_json_object_hint_is_complete` asserts all six actions, `tone`/`verb`/`outcome` literals, “bez dodatkowych pól”, `BEGIN_TASK` rule and compactness; `test_json_schema_provider_gets_no_prompt_hint` → `""`. Mutation removing `INTERACT_WITH` fails the hint test. |
| **T2.3** actionable tasks | **PASS** | `context_builder.py:327-348`; `test_in_progress_task_is_not_startable_in_the_prompt` (`startable=no` + rule) and `test_begin_task_on_in_progress_is_rejected_without_a_write` (`E_TASK_ILLEGAL_TRANSITION`, `gate.calls == 0`). Mutation forcing `startable=yes` fails the prompt test. |
| **T2.4** readable events | **PASS** | `context_builder.py:265-294` (`_location_line`), `:195-198` (legend), `:358-364` (`ZDARZ t=… actor->target`); `test_event_line_has_actor_and_target_and_legend`, `test_current_location_and_co_located_agents`, `test_location_line_is_deterministic`, `test_unknown_location_is_explicit`, `test_location_line_does_not_evict_events` (12/12 kept at 1 200 tokens). Mutations removing `->target` or the location line fail 1 and 3 tests respectively. |
| **T2b** rejection diagnostics | **PASS** | Nested exclusion at `domain/decision.py:307-325`; `tests/unit/test_rejection_diagnostics.py:80` `test_nested_rejected_attempts_do_not_change_the_digest`. Independent reproduction: plain vs nested-diagnostics reports hash identically (`fc7913df…` both), while an `action_type` change differs. `test_trace_round_trips_nested_diagnostics` passes; `cli/commands/bench.py:140-145,207-208` passes `capture_rejections`/`rejection_excerpt_chars`. The historical `E_COMMIT_REJECTED` is honestly reported as unrecoverable; the final S2 run has 0 S2 rejections. |
| **T2c** S2 contract | **PASS** | `S2_CONTRACT_HINT` only for `json_object`; `ACTION_PROPOSAL`/`TRUTH_FACT` refused, aliases only; 4 tests in `test_rejection_diagnostics.py`. Accepted proposals are in the trace (`system2_last_committed`, 8 in the B+S2 run). |
| **T2d** truncation / dedup | **PASS** | `turn.py:409-480`; `test_truncated_response_retries_with_a_larger_budget` (budgets 1 600 → 3 200, one `E_TRUNCATED`, no `E_SCHEMA_*`), `test_all_truncated_attempts_record_one_rejection_each_and_no_parse_error`, `test_full_length_dialogue_stays_inside_the_decision_budget`, `test_payload_source_distinguishes_raw_from_normalised`, `test_validation_rejection_is_marked_normalised`, and `test_one_rejection_per_provider_attempt_after_parse_failure`. Mutations disabling the retry / normalised label / pointer fail the corresponding test. |
| **T3** 80-tick A/B | **FAIL** | A/B core reproduces: A 38 turns, 16 degraded, 17 repairs (44.7 %), 0 closed; B 22 turns, 0 degraded, 5 repairs (22.7 %), 1 closed; B beats A, no `E_SCHEMA_TYPE` UUID error. **But the required B+S2 confirmation is misreported:** the recorded B+S2 trace contains **3** degraded turns with `E_STALE_SNAPSHOT` (ticks 12 `barris`, 31 `marta`, 71 `barris`), while `ab-summary.json` `B_x2_with_s2.metrics.errors` and `ab-armB-s2-final/summary.json` omit it and the thesis says it did not occur. See §3. |
| **T4** housekeeping | **PARTIAL** | `summary.csv`/`ablations/summary.csv` stamped `b6fdc5e…`, `dirty=False`; `evidence` is 3 × 50 records, replay-verified; audit 0/0; ch. 4/5 updated and DOCX newer than sources. **Scale is not regenerated:** `benchmarks/scale.json` is stamped `ebbebbff…` and `AUDIT_ANSWERS.md` §6 explicitly says it was not rebuilt (T5.6). There is no literal single close-out commit; the work is spread over `3e1e227`, `9842183`, `f71ea97`, `0545b25`, `84985e5` and the docs-only `4d4dc86`. |
| **T5.1** accepted S2 proposal | **PASS** | `TickReport.system2_last_committed` (`domain/decision.py:283`) excluded at `:307-325`; producer at `synthesizer.py:238-243`; copy at `tick_engine.py:225`. `test_system2_last_committed_is_not_replay_state`, `test_tick_engine_copies_the_accepted_proposal_into_the_trace` (real `MemorySynthesizer` → JSONL), `test_producer_redacts_credentials_in_the_accepted_proposal`, `test_cadence_skip_is_not_a_call`. Mutations removing the copy line or `redact` fail the named tests. |
| **T5.2** required T2 tests | **PASS** | All named tests exist and fail under the relevant mutations (§4). Co-location line implemented and budget-tested. |
| **T5.3** round-trip / bench / last rejection | **PASS** | `test_trace_round_trips_nested_diagnostics` (excerpt redacted/truncated, raw byte count preserved, read-back equality); `bench.py` wiring present; historical `E_COMMIT_REJECTED` not answerable, stated as such with no guess. |
| **T5.4** truncation / payload-source tests | **PASS** | See T2d; all required behaviours have tests and fail when removed. |
| **T5.5** A/B rerun + provenance | **FAIL** | B and B+S2 are complete 80-tick runs with full 40-char commits, `dirty=false`, command, `ticks_completed=80`, `reset_verified=true`, trace path and metrics. **Failures:** (a) `E_STALE_SNAPSHOT=3` is not reported anywhere (see §3); (b) the recorded B `rejected_attempts[].error_detail` still says `"Field required"`, not the field name — the name exists only in `ab-summary.residual_missing_field` and in code added after the run; (c) arm A's command is explicitly reconstructed, not captured (“the original shell line was not captured”); (d) the traces were **checksum-restamped**, not rerun after the digest fix (`digest_remediation.provider_resampled=false`), so the tracked `recorded_digest` was not written by the run. |
| **T5.6** thesis / README / artefacts | **FAIL** | Thesis §5.7 now carries the 80-tick A/B (44.7 → 22.7 %, not < 10 %, S2 excluded), but `docs/thesis/ch5.md:132` states “w tym przebiegu nie wystąpił `E_STALE_SNAPSHOT`”, which is false (§3). `scale.json` is not regenerated. README has no X2 row and still has the stale M5 row (`README.md:37`); the README is auditor-owned and was correctly left untouched on a failing gate, but it must be updated after remediation. |

---

## 3. Hard finding: the B+S2 run did have `E_STALE_SNAPSHOT`, and the report says it did not

The recorded B+S2 trace (`benchmarks/results/external/ab-armB-s2-final/trace.jsonl`, present in the
worktree, replay-verified) contains three degraded agent turns whose `fallback_reason` and
`errors` are `E_STALE_SNAPSHOT`:

```text
tick 12  barris  degraded=True  fallback_reason=E_STALE_SNAPSHOT  errors=["E_STALE_SNAPSHOT"]
tick 31  marta   degraded=True  fallback_reason=E_STALE_SNAPSHOT  errors=["E_STALE_SNAPSHOT"]
tick 71  barris  degraded=True  fallback_reason=E_STALE_SNAPSHOT  errors=["E_STALE_SNAPSHOT"]
```

These are S2-contention effects (S2 commits at ticks 10/30/70), exactly the D15 behaviour the gate
is required to report. The tracked metrics omit them:

- `benchmarks/results/external/ab-summary.json` → `B_x2_with_s2.metrics.errors` is
  `{E_CYPHER_LEAK: 2, E_REF_UNKNOWN_NODE: 1, E_SCHEMA_MISSING_FIELD: 2}` and has no
  `E_STALE_SNAPSHOT` key (nor a degraded breakdown).
- `benchmarks/results/external/ab-armB-s2-final/summary.json` → same `metrics.errors`, while
  `metrics.degraded=5`; the three stale turns are not identifiable from the summary.
- `docs/thesis/ch5.md:132` says the opposite: “w tym przebiegu nie wystąpił
  `E_STALE_SNAPSHOT`.”
- `docs/engineering/AUDIT_ANSWERS.md` Round 34 reports the B+S2 counters but does not report the
  stale count.

Cause: `bench/ab_external.py:215` builds `rejected` from `rejected_attempts` only, and
`:290` histograms `error_code` from that list. `E_STALE_SNAPSHOT` is recorded in
`AgentTurnReport.errors`/`fallback_reason`, not in `rejected_attempts`, so the metric silently
drops it; `:284` counts it only inside `degraded`, without a reason. This is a measurement/reporting
defect, not a request to fix D15 contention.

Reproduction (read-only, from the worktree):

```text
$ python3 - <<'PY'
import json, pathlib
rows=[json.loads(l) for l in pathlib.Path(
  'benchmarks/results/external/ab-armB-s2-final/trace.jsonl').read_text().splitlines()]
for r in rows:
    for a in r.get('agents',[]):
        if a.get('degraded'):
            print(r['tick_id'], a['agent_id'], a.get('fallback_reason'))
PY
12 barris E_STALE_SNAPSHOT
30 marta  E_CYPHER_LEAK:E_CYPHER_LEAK
31 marta  E_STALE_SNAPSHOT
62 marta  E_CYPHER_LEAK:E_CYPHER_LEAK
71 barris E_STALE_SNAPSHOT
```

This is a gate acceptance breach: T3/T5.5 require the `E_STALE_SNAPSHOT` count in the B+S2
confirmation, and T5.6 requires the thesis to carry only measured statements.

---

## 4. Mutation checks (“fails if removed”)

Run against a copy of `src/` in `/tmp` (`PYTHONPATH` override); the repository was not edited.
Each mutation was applied singly and the named test re-run.

| Removed/changed behaviour | Result |
|---|---|
| nested `agents[].rejected_attempts` exclusion | `test_nested_rejected_attempts_do_not_change_the_digest` **failed** |
| `system2_last_committed` copy in `tick_engine.py` | `test_tick_engine_copies_the_accepted_proposal_into_the_trace` **failed** |
| `redact()` in the synthesizer producer | `test_producer_redacts_credentials_in_the_accepted_proposal` **failed** |
| server-owned `decision_id` (→ `setdefault`) | `test_model_supplied_identity_is_overwritten` **failed** |
| `INTERACT_WITH` removed from the hint | `test_json_object_hint_is_complete` **failed** |
| `startable=yes` forced | `test_in_progress_task_is_not_startable_in_the_prompt` **failed** |
| location line removed | 3 location tests **failed** |
| `->target` removed from `ZDARZ` | `test_event_line_has_actor_and_target_and_legend` **failed** |
| `finish_reason == "length"` branch disabled | `test_truncated_response_retries_with_a_larger_budget` **failed** |
| `payload_source="normalised"` removed | `test_validation_rejection_is_marked_normalised` **failed** |
| JSON pointer appended to `error_detail` removed | `test_schema_rejection_names_the_missing_field_in_error_detail` **failed** |
| `system2_last_committed` digest exclusion removed | `test_system2_last_committed_is_not_replay_state` **failed** |

The T5.2/T5.4/T5.1 tests are real. The remaining failures in this report are evidence/reporting
failures, not missing unit coverage.

---

## 5. Blockers

1. **`E_STALE_SNAPSHOT` is omitted and denied (T3/T5.5/T5.6).** The B+S2 trace has three degraded
   turns with that reason; the tracked summaries omit the code and the thesis says it did not
   occur. The metric extractor (`bench/ab_external.py:215,284,290`) only counts
   `rejected_attempts`, so the required count cannot be produced from the current artefact.
2. **`benchmarks/scale.json` was not regenerated after the T5 code/test changes (T4/T5.6).** It is
   stamped `ebbebbff71fe4ffd3ac33e8138ba068c673e1cfa`; `AUDIT_ANSWERS.md` §6 explicitly says it was
   not rebuilt. The thesis ch. 4 table 4.4 still cites it. The contract requires regeneration (or a
   recorded architect waiver, which the auditor cannot grant).
3. **The residual-field evidence path is still not literal (T5.5).** The recorded B trace's
   `rejected_attempts[].error_detail` says `"Field required"`; the name `rationale` lives only in
   `ab-summary.residual_missing_field` and in code/tests added after the run
   (`turn.py:471-474`, `test_x2_closeout.py:421`). The specified path does not carry the field.
4. **Provenance caveats:** arm A's command is reconstructed, not captured, and the A/B/B+S2 traces
   were checksum-restamped rather than re-run after the digest fix. Both are documented, but the
   contract's “recorded command” and “rerun” wording is not literally met.

---

## 6. Required remediation for this gate (bounded)

1. **Report the S2 contention count.** Extend `bench/ab_external.py` to include
   `AgentTurnReport.errors`/`fallback_reason` in the metric block (at minimum an explicit
   `E_STALE_SNAPSHOT` count), then re-assemble `ab-summary.json` and
   `ab-armB-s2-final/summary.json` from the existing trace (no provider resample needed). Expected:
   3 stale turns at ticks 12/31/71. Add the same number to `AUDIT_ANSWERS.md` and the S2
   confirmation section.
2. **Correct the thesis.** Replace the “nie wystąpił `E_STALE_SNAPSHOT`” sentence in
   `docs/thesis/ch5.md:132` with the measured 3, state that this is the parked D15 contention, and
   rebuild the DOCX. Do not claim “no S2 contention”.
3. **Regenerate `benchmarks/scale.json`** at the final code commit and update thesis table 4.4 if
   the numbers move; or obtain and record an explicit architect waiver in `TASKS.md`. Until then
   T5.6 is unmet.
4. **Make the residual field reachable at the required path.** Either re-run B/B+S2 after the
   `error_detail` fix (preferred by T5.5, in new output directories, no arm A resample) so the
   recorded `rejected_attempts[].error_detail` contains `[rationale]`, or record a post-fix trace
   and state that the historical trace predates the fix. Keep the `rationale`/D16 explanation.
5. **Record or close the provenance deviations.** State explicitly whether the checksum-only
   restamp is the accepted method for this gate and why; record arm A's reconstructed command as
   reconstructed (already noted) or provide the original. Do not re-sample arm A.
6. **Re-run the full gate** after 1–5: `make audit` 0 fail/0 warn, `ruff check`/`ruff format
   --check`, mypy strict, unit/contract/e2e, integration, concurrency, replay checksums for all
   cited traces; refresh `summary.csv`/`ablations`/`evidence` stamps; make the close-out commit.
   Only then update the README X2 row (and fix the stale M5 row) and request approval to merge.

---

## 7. Scope check

- No parked feature was implemented. The S2 commit path remains `reflect`; `TRUTH_FACT` is still
  refused; no task creation or world effects; D15/D16 are unchanged (documented/parked). The new
  `bench/ab_external.py` is the provenance assembler required by T5.5, and the location line is
  required by T5.2.
- The `socius bench` diagnostics wiring and `system2_last_committed` are within T5.1/T5.3.
- No `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `scripts/**`, `Makefile`, DOCX,
  `TASKS.md` or `BACKLOG.md` was edited by this audit. The temporary mutation copy lived under
  `/tmp`.

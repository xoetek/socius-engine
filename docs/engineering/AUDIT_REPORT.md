# AUDIT_REPORT

Gate: D41
Commit: 1d7d59d4273bb6fe50627d7aace8072ca0c8e3cb
Verdict: PASS
Ready for merge: yes
Waiver: none
Benchmark: provider pair recorded (B_d41_base, B_d41); mock re-stamp at 7b50ab3 with zero behavioural diff

> Round 71 — independent feature audit of **D41** (decision-contract robustness: measured
> degradation-class fixes, the D41-T7 unsupported-verb guard pulled forward from D36, and a fresh
> recorded provider pair) on `feature/d41-decision-contract`. Contract read from `main`
> `cb57dc9` (`docs/engineering/TASKS.md`, `Gate: D41`, `Lifecycle: feature`,
> `Worktree: .worktrees/d41-decision-contract`, `Branch: feature/d41-decision-contract`); the
> worktree was resolved with `automation/workflow/gate-root.sh --status` and all evidence was read
> from that worktree, never from `main`'s older audit file. Read-only audit: only this file was
> written and committed; no `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `automation/**`,
> `tools/**`, `Makefile`, DOCX, `docs/thesis/**`, `TASKS.md`, `BACKLOG.md`, `AUDIT_ANSWERS.md` or
> harness file was edited; nothing was merged or pushed.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `.worktrees/d41-decision-contract` (matches `TASKS.md`; resolved by `gate-root.sh --status`) |
| Branch | `feature/d41-decision-contract` (matches `TASKS.md`) |
| Audited commit (branch HEAD before this report) | `1d7d59d4273bb6fe50627d7aace8072ca0c8e3cb` |
| Contract commit (`main`) | `cb57dc977f288d333d5cbf38f9cd0e7af41a8997` |
| Merge base / containment | `main` is an ancestor of HEAD (`git merge-base --is-ancestor main HEAD` rc=0); merge-base = `cb57dc9` |
| Worktree state | clean (`git status --porcelain` empty) |
| Contract header | `Gate: D41`, `Lifecycle: feature`, `ImplementerWrite: benchmarks/results` |
| Waiver | none |
| Implementation commits | `af10044` (T1–T4), `7b50ab3` (T7 + A8), `1d7d59d` (treatment summary, mock re-stamp, evidence) |

```text
$ automation/workflow/gate-root.sh --status
Gate: D41
Lifecycle: feature
Branch: feature/d41-decision-contract
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d41-decision-contract
HEAD: 1d7d59d
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d41-decision-contract

$ git diff --name-status main...HEAD
M benchmarks/results/ablations/summary.csv
M benchmarks/results/ablations/summary.json
A benchmarks/results/external/ab-armB-d41-base/summary.json
A benchmarks/results/external/ab-armB-d41/summary.json
M benchmarks/results/summary.csv
M benchmarks/results/summary.json
M docs/engineering/AUDIT_ANSWERS.md
M src/socius_engine/domain/decision.py
M src/socius_engine/domain/errors.py
M src/socius_engine/orchestrator/gatekeeper.py
M src/socius_engine/orchestrator/turn.py
M src/socius_engine/orchestrator/validators.py
M tests/unit/test_d23_settlement.py
A tests/unit/test_d41_decision_contract.py
```

No `benchmarks/harness/**`, `automation/**`, `world/**`, `tools/**`, `Makefile`, `.github/**`,
`README.md`, `TASKS.md`, `BACKLOG.md`, `docs/thesis/**`, DOCX or contract file changed.
`.gitignore` keeps `benchmarks/results/external/*/*/trace.jsonl` untracked; only the two
`summary.json` files are tracked, and neither contains credentials.

---

## 2. Evidence

| Task | Verdict | Evidence |
|---|---|---|
| **A1** — Alias rename value-preserving, never guesses | **PASS** | `src/socius_engine/orchestrator/turn.py:214` `_rename_action_aliases` maps `target`/`target_id` to each type's target field via `_TARGET_FIELD_BY_TYPE` (`turn.py:82-88`: `SPEAK_TO→target_agent_id`, `INTERACT_WITH→target_object_id`, `MOVE_TO→target_location_id`, `BEGIN_TASK`/`COMPLETE_TASK→task_id`) and `message`/`text`/`utterance`/`content` to `dialogue` for `SPEAK_TO`, skips a present canonical key, leaves conflicting aliases untouched, and records `action.<alias>-><canonical>` in `aliased_key_histogram`. Applied inside `normalise_action_envelope` (`turn.py:248,300-306`) before validation. Tests `tests/unit/test_d41_decision_contract.py:158,183,204,225,245,268,289` cover every required alias, the no-overwrite rule, conflicting aliases (validator still reports `E_SCHEMA_MISSING_FIELD`, never guesses) and histogram counts. All 26 D41 tests pass. |
| **A2** — Type inference only when unambiguous | **PASS** | `turn.py:117-165` `_infer_action_type` + `:583-618` `_coerce_action_shape` infer only when `len(shapes) == 1`: `verb` (with/without object) → `INTERACT_WITH`; dialogue/alias + target → `SPEAK_TO`; `task_id`+`outcome` → `COMPLETE_TASK`; `task_id` alone → `BEGIN_TASK`; `target_location_id` → `MOVE_TO`; empty/`duration_ticks` alone → `WAIT`; two shapes or none return `None` and keep `E_UNKNOWN_ACTION`. `inferred_type_histogram` accumulated `turn.py:909-911` and recorded on the report/trace. Tests `test_d41_decision_contract.py:320,330,349,368,377,387,398` cover every case, the two-shape and no-match rejection, and the histogram. |
| **A3** — Single-key wrapper unwrap bounded | **PASS** | `turn.py:593-605` unwraps only when `action` is an object with one key that is in `_ACTION_FIELDS` and whose value is an object; lifts the value, sets `type` from the key and counts `unwrapped_action_wrapper`. Two-key, unknown-key and non-object shapes are left byte-identical (test `:431`). End-to-end unwrap test `:411` asserts attempt 1, committed `SPEAK_TO`, `{"SPEAK_TO": 1}` telemetry, `gate.calls == 1`. |
| **A4** — `tone` tolerance (frozen decision) | **PASS** | `_SPEAK_TONES` (`turn.py:94`) holds exactly the five canonical values; `normalise_action_envelope` (`turn.py:313-322`) coerces any other `SPEAK_TO.tone` to `"neutral"` and increments `tone_unknown`, while non-`SPEAK_TO` stray `tone` is still dropped (test `:503`). Canonical values and the absent default pass (`:473`), unknown value coerced + counted (`:451`), `_structured_hint` text unchanged (`turn.py:714` still advertises `neutral\|warm\|cold\|hostile\|pleading`), `domain/actions.py` unchanged. Telemetry is diagnostics-only and digest-neutral (`domain/decision.py:349-361`, test `:524`). |
| **A5** — No regression | **PASS** | From the worktree: `ruff check .` → `All checks passed!`; `ruff format --check .` → `173 files already formatted`; `mypy --strict src/socius_engine/{domain,graph,orchestrator,inference}` → `Success: no issues found in 48 source files`; unit/contract/e2e → `1 failed, 407 passed`, sole failure is the pre-existing D25 generator-string test reproduced identically on `main` @ `cb57dc9` (`1 failed in 0.13s`); integration+concurrency → `68 passed` (see §3 for sandbox note); D41 unit file → `26 passed`. `make audit` → `audit: 0 fail, 1 warn, 9 info` (WARN is the documented TD-010 DOCX checkout-mtime artefact; `main` reports `0 fail, 0 warn, 8 info`). Mock re-stamp diff vs `main`: only `commit` and `wall_s` changed across all 30 demo + 40 ablation rows; non-commit/wall diffs = `[]` (zero behavioural diff). |
| **A6** — Recorded provider pair (both arms complete) | **PASS** | Both tracked summaries inspected in the worktree. `B_d41_base`: `commit=6a83139…` (branch base, ancestor of `af10044`), `dirty=false`, `model_resolved.id=deepseek-flash` / name `DeepSeek-V4.1-Flash`, `ticks_completed=80/80`, `reset_verified=true`, `s2.enabled=false`, 25 turns, 1 degraded (`E_TASK_ILLEGAL_TRANSITION`), 8 multi-attempt turns. `B_d41`: `commit=7b50ab3…` (implementation commit), `dirty=false`, same resolved model, `ticks_completed=80/80`, `reset_verified=true`, `s2.enabled=false`, 21 turns, 2 degraded (`E_CYPHER_LEAK`), 7 multi-attempt turns (`7 <= 8` absolute). Treatment has **zero** rejections/degraded turns of the three normalised classes: no `E_SCHEMA_MISSING_FIELD` on the named fields, no `E_UNKNOWN_ACTION: unknown action type None`, no invalid-`tone` `E_SCHEMA_ENUM`; `E_VERB_UNSUPPORTED = 2` (rejected inside the attempt loop, no abort). `AUDIT_ANSWERS.md` §A6 records the per-class table, the `E_VERB_UNSUPPORTED` count, the explicit fact that neither arm emitted the three classes, and the single-seed/single-provider caveat (D17 parked). No rate-reduction claim is made; class proof rests on A1–A4/A8, as the reconciled A6 requires. |
| **A7** — Unsupported `INTERACT_WITH` verbs never abort, repairable | **PASS** | `domain/errors.py:60` adds `E_VERB_UNSUPPORTED`; `validators.py:73` defines the shared `SUPPORTED_INTERACT_VERBS = frozenset({"TAKE", "GIVE"})`, and `SemanticValidator.validate` (`validators.py:244-256`) rejects any other verb with pointer `/action/verb` and hint naming `TAKE`/`GIVE` inside the normal validation/attempt loop. `gatekeeper.py:34` imports the same constant; `:113-116` raises `TurnRejected(E_VERB_UNSUPPORTED)` before the TAKE/GIVE write mappings, so no model decision reaches the remaining `NotImplementedError`. Schema/verb literal unchanged (`domain/actions.py:52-55`), `writer.py` untouched. Tests `test_d41_decision_contract.py:586,607,623,640,675` and updated `tests/unit/test_d23_settlement.py:281` cover OPEN/READ/USE/DESTROY rejection, pointer/hint, TAKE/GIVE pass, direct `to_validated_actions` raising `TurnRejected`, repair→TAKE commit, and all-attempts-unsupported degradation with `fallback_reason` code `E_VERB_UNSUPPORTED`. |
| **A8** — Three classes commit through the turn pipeline | **PASS** | `tests/unit/test_d41_decision_contract.py:703` `test_a8_three_normalised_classes_commit_on_attempt_one` runs `TurnRunner.run` (via `run_prepared`) with a stub inference returning each payload once for alias-only `SPEAK_TO`, typeless `INTERACT_WITH`, typeless `SPEAK_TO` and invalid `tone`. Asserts `attempts == 1`, `degraded is False`, empty `rejected_attempts`, `gate.calls == 1`, exactly one inference message (no repair) and the matching telemetry counter. Removing the normaliser/inference/tone coercion makes validation fail and the assertions on attempt 1/telemetry fail. |
| **A9** — Scope boundary | **PASS** | Changed files exactly match the allow-list: `orchestrator/turn.py` (normalisers + telemetry; no prompt/hint text change), `orchestrator/validators.py` + `gatekeeper.py` (D41-T7 guard only), `domain/errors.py` (`E_VERB_UNSUPPORTED` only), `domain/decision.py` (telemetry fields + digest exclusion only), `tests/**`, the two arm summaries, optional mock summary re-stamp, and `docs/engineering/AUDIT_ANSWERS.md`. No action type/verb added/removed, no `E_REF_UNKNOWN_NODE`/object-existence change, no `MAX_ATTEMPTS`/budget/retry change (D41-T5 untouched), no provider/model change, no harness code change, no `automation/**`, no `README.md`/`TASKS.md`/`BACKLOG.md`. |

---

## 3. Commands run (in `.worktrees/d41-decision-contract` at `1d7d59d`)

| Command | Output |
|---|---|
| `automation/workflow/gate-root.sh --status` | `Gate: D41`, `Lifecycle: feature`, `Branch: feature/d41-decision-contract`, `Contains main: yes`, `Clean: yes` |
| `.venv/bin/ruff check .` | `All checks passed!` (rc=0) |
| `.venv/bin/ruff format --check .` | `173 files already formatted` (rc=0) |
| `.venv/bin/mypy --strict src/socius_engine/{domain,graph,orchestrator,inference}` | `Success: no issues found in 48 source files` (rc=0) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1 failed, 407 passed`; sole failure `tests/unit/test_d25_measurement.py::test_tracked_table_is_reproducible_and_labels_indistinguishable`, reproduced identically on `main` @ `cb57dc9` (`1 failed in 0.13s`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d41_decision_contract.py -o addopts="" -q -p no:cacheprovider` | `26 passed in 0.14s` (rc=0) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration tests/concurrency -o addopts="" -q -p no:cacheprovider` | `1 passed, 67 errors` — testcontainers Ryuk loopback `PermissionError: [Errno 1] Operation not permitted` (`testcontainers/core/container.py:371`), environment-only |
| `PYTHONPATH=/tmp/d41-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration tests/concurrency -o addopts="" -q -p no:cacheprovider` (local Neo4j 5.26 on `bolt://127.0.0.1:7688`; out-of-repo shim, no repo file changed) | `68 passed in 31.00s` (rc=0) |
| `make audit UV_CACHE_DIR=/tmp/audit-d41-uv RUFF_CACHE_DIR=/tmp/audit-d41-ruff MYPY_CACHE_DIR=/tmp/audit-d41-mypy` | `audit: 0 fail, 1 warn, 9 info` (rc=0); both bench rows `stamped 7b50ab349ef910933af77f2b7ea1520bc61c6ed1; only docs/artefacts changed since`; WARN = documented TD-010 DOCX checkout-mtime artefact (`main`: `0 fail, 0 warn, 8 info`) |
| Mock summary field diff (`main` vs HEAD, 30 + 40 rows) | demo: `{'commit': 30, 'wall_s': 30}`, non-commit/wall diffs `[]`; ablations: `{'commit': 40, 'wall_s': 40}`, non-commit/wall diffs `[]` |
| Provider summaries inspected | `B_d41_base` 80/80, dirty=false, 25 turns/1 degraded/8 multi-attempt; `B_d41` 80/80, dirty=false, 21 turns/2 degraded/7 multi-attempt, 0 normalised-class rejections, 2 `E_VERB_UNSUPPORTED` |

### Notes / non-blocking observations

- `make audit` reports one extra `INFO stub` line on the branch (`gatekeeper.py:2`, `validators.py:1`)
  versus `main` (`gatekeeper.py:1`): the audit's substring scan counts the new `NotImplementedError`
  mentions inside the D41-T7 explanatory comments. No new `NotImplementedError` raise was added; the
  only remaining raise in `gatekeeper.to_validated_actions` is the unreachable fallback after all six
  action types (and the guarded `InteractWith`) are handled.
- The opening D41 "Definition of done" sentence still says "fewer degraded turns"; the binding A6 row
  and the R1 architect triage reconcile this to (a) zero normalised-class rejections/degraded turns in
  the treatment and (b) multi-attempt count not worse than the baseline. Both hold (`0`; `7 <= 8`).
  The treatment did have 2 degraded turns vs the baseline's 1, but both are `E_CYPHER_LEAK`, and the
  single-seed sample emitted none of the three normalised classes, so no rate-reduction claim is made
  (explicitly recorded in `AUDIT_ANSWERS.md`).
- The generated CSV re-stamp carries CRLF line endings (matching the existing generated-file
  convention); `git diff --check` flags those CR characters on the re-stamped rows. This is generated
  benchmark output (allowed re-stamp), not hand-written source; `make audit` is 0 fail.

---

## 4. Verdict

PASS — A1–A9 hold with file:line evidence, tests that pin each normaliser/guard behaviour through the
turn pipeline, a completed clean provider pair with zero normalised-class rejections in `B_d41`, and
mechanical gates green (lint/format/mypy/unit/contract/e2e with only the pre-existing D25 failure
reproduced on `main`; integration/concurrency green via the out-of-repo loopback shim, CI jobs
`integration` and `concurrency` are the standard verifiers; `make audit` 0 fail). Ready for the
architect to request human merge approval; this verdict is not a merge command.

## Blockers

None.

## Required remediation for this gate

None.

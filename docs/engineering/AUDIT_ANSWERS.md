Gate: D41
Round: D41-R1
Status: BLOCKED

# D41-R1 — Decision-contract robustness (blocked at the recorded provider pair)

Implementer handoff for D41 (`docs/engineering/TASKS.md`, contract `main` @ `6a83139`,
worktree `.worktrees/d41-decision-contract`, branch `feature/d41-decision-contract`).

The normaliser work (D41-T1–T4), its tests, lint/mypy, integration/concurrency and the mock
re-stamp are complete and tested. The gate is **BLOCKED at D41-T6**: the baseline provider arm
completed, but the treatment arm aborted with a pre-existing `NotImplementedError` in
`orchestrator/gatekeeper.py:164` for `INTERACT_WITH` verbs other than `TAKE`/`GIVE` — a defect
owned by the queued D36 gate and outside D41's binding A7 file scope. Per D41-T6 ("If only one arm
can complete, stop BLOCKED with the recorded evidence rather than asserting a comparison"), no
comparison is asserted and no out-of-scope source file was edited.

Subagents used: **none** (single-writer implementation in the lead session; files touched are all
inside A7).

## Tree state

| Field | Value |
|---|---|
| Worktree | `.worktrees/d41-decision-contract` |
| Branch | `feature/d41-decision-contract` |
| Contract | `main` @ `6a83139` (`Gate: D41`, `ImplementerWrite: benchmarks/results`) |
| Contains `main` | yes (`git merge main` -> Already up to date; `git merge-base --is-ancestor main HEAD` rc=0) |
| Implementation commit | `af10044` (`D41: decision-contract aliases, type inference, wrapper unwrap and tone tolerance`) |
| Baseline-arm commit | `5fd292a` (`D41-T6: record baseline provider arm B_d41_base`) |
| Mock benchmark stamp | `5fd292a` (same `src/` as `af10044`; tree clean `dirty=false`) |
| Evidence + re-stamp commit | this commit (`benchmarks/results/{summary,ablations/summary}.{csv,json}`, `docs/engineering/AUDIT_ANSWERS.md`) |

Changed files since `main` (`git diff --name-status main...HEAD`):

```text
M  benchmarks/results/ablations/summary.csv
M  benchmarks/results/ablations/summary.json
M  benchmarks/results/summary.csv
M  benchmarks/results/summary.json
A  benchmarks/results/external/ab-armB-d41-base/summary.json
M  docs/engineering/AUDIT_ANSWERS.md
M  src/socius_engine/domain/decision.py
M  src/socius_engine/orchestrator/turn.py
A  tests/unit/test_d41_decision_contract.py
```

No `benchmarks/harness/**`, `automation/**`, `world/**`, `README.md`, `TASKS.md`, `BACKLOG.md`,
`AUDIT_REPORT.md`, `docs/thesis/**` or DOCX change. No prompt or `_structured_hint` text change.

## BLOCKED — treatment arm aborted by out-of-scope `gatekeeper.py` `NotImplementedError`

### Exact command

Run from the worktree on the clean implementation commit `af10044` (same `src/` as `5fd292a`),
with the worktree `.env` credentials loaded, `NEO4J_DATABASE=neo4j` and a reachable Neo4j 5.26
Community container on `bolt://127.0.0.1:7687` (`d41-neo4j`, `NEO4J_AUTH=neo4j/<from .env>`):

```text
$ uv run python benchmarks/harness/ab_external.py --arm B_d41 --ticks 80 --seed 42 \
    --capture-rejections --out benchmarks/results/external/ab-armB-d41
rc=1
```

### Exact error

```text
  File ".../src/socius_engine/orchestrator/turn.py", line 1051, in run_prepared
    committed = await self.gatekeeper.commit_turn(
  File ".../src/socius_engine/orchestrator/gatekeeper.py", line 253, in commit_turn
    turn = self._to_validated_turn(
  File ".../src/socius_engine/orchestrator/gatekeeper.py", line 301, in _to_validated_turn
    actions = actions if actions is not None else to_validated_actions(decision, ctx=ctx)
  File ".../src/socius_engine/orchestrator/gatekeeper.py", line 164, in to_validated_actions
    raise NotImplementedError(
NotImplementedError: write mapping for 'INTERACT_WITH' lands in M5 (memory/interact subset)
```

The run wrote 15 tick records to the gitignored
`benchmarks/results/external/ab-armB-d41/trace.jsonl` and **no `summary.json`**.

### Affected files and why this is not fixed in D41

| File | Relevance |
|---|---|
| `src/socius_engine/orchestrator/gatekeeper.py:145-166` | Pre-existing `NotImplementedError` at `:164` for `InteractWith` verbs other than `TAKE`/`GIVE`; already documented in `SRC_SURVEY.md:62-64` and scheduled to **D36** (`BACKLOG.md:1236-1275`). |
| `src/socius_engine/domain/actions.py:50-54` | Schema/prompt allow `OPEN|READ|USE|DESTROY`; only `TAKE`/`GIVE` have a gatekeeper mapping. |
| `src/socius_engine/orchestrator/turn.py:214-246,122-164,583-634` | D41-T1/T2 normalisers make previously-invalid `INTERACT_WITH` payloads (missing `type`, alias `target`/`target_id`) valid, so they now reach `to_validated_actions`. |

Fixing this needs a guard outside D41's A7 write scope (`gatekeeper.py` or `validators.py`), and
belongs to D36 ("unsupported `INTERACT_WITH` verbs degrade to a validation rejection instead of
aborting the tick", `BACKLOG.md:1275`). Per the implementer contract I did not edit around the
blocker or silently widen the contract.

### Missing evidence

- `benchmarks/results/external/ab-armB-d41/summary.json` (treatment arm) — not produced.
- D41-T6 / A6 treatment column, per-class comparison, and the "0 degraded turns attributable to
  the three normalised classes" check — cannot be asserted from one completed arm.
- A final clean-commit provider pair is therefore not available for audit.

### Blocking decision request (architect)

Intended request:

```text
$ node automation/workflow/approvals.mjs request --role implementer --blocking \
    --question "D41-T6 treatment arm aborts: pre-existing gatekeeper NotImplementedError for INTERACT_WITH verbs other than TAKE/GIVE is now reachable through D41-T1/T2 alias+type normalization. A7 allows only turn.py normalisers, decision.py telemetry, tests and benchmarks/results; gatekeeper.py/validators.py are excluded (the guard is scheduled for D36). May I add a one-file D36-style guard (reject/degrade unsupported verbs) inside D41, or should I rerun treatment without code change, or defer D41?" \
    --options "expand-scope-gatekeeper-guard,rerun-treatment-only,defer,revert" --default "defer" \
    --context "B_d41 treatment aborts at gatekeeper.py:164 (NotImplementedError write mapping for INTERACT_WITH) after 15 ticks; no summary.json; B_d41_base completed 80/80 at 6a83139."
```

The command failed in this role sandbox because the shared queue lives in the main checkout and
the sandbox denies writes there:

```text
Error: EPERM: operation not permitted, open
  '/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D41.jsonl'
```

So the request is recorded here in the evidence file for the architect to answer (options:
allow a bounded gatekeeper guard in D41, rerun treatment unchanged, defer or revert).

## D41-T1..T4 implementation and evidence

### A1 — Alias renaming is value-preserving and never guesses

- **Claim:** inside a known typed action, `target`/`target_id` rename to the type's target field
  (`SPEAK_TO`→`target_agent_id`, `INTERACT_WITH`→`target_object_id`, `MOVE_TO`→
  `target_location_id`, `BEGIN_TASK`/`COMPLETE_TASK`→`task_id`) and `message`/`text`/`utterance`/
  `content` rename to `dialogue` on `SPEAK_TO`; a present canonical value is never overwritten;
  conflicting aliases are left unresolved for the validator; every rename is recorded in
  `aliased_key_histogram`.
- **Code:** `src/socius_engine/orchestrator/turn.py:214-246` (`_rename_action_aliases`),
  `src/socius_engine/orchestrator/turn.py:303` (called before field filtering), telemetry field
  `src/socius_engine/domain/decision.py:162` and turn accumulation
  `src/socius_engine/orchestrator/turn.py:944,1109`.
- **Tests:** `tests/unit/test_d41_decision_contract.py:146`
  (`test_speak_to_target_aliases_are_renamed`), `:171`
  (`test_speak_to_dialogue_aliases_are_renamed`), `:192`
  (`test_interact_with_target_aliases_are_renamed`), `:213`
  (`test_move_to_target_aliases_are_renamed`), `:233`
  (`test_task_target_aliases_are_renamed`), `:256`
  (`test_alias_rename_never_overwrites_a_present_canonical_value`), `:277`
  (`test_conflicting_aliases_are_left_to_the_validator`).
- **Command/output:**

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d41_decision_contract.py -o addopts="" -q -p no:cacheprovider
20 passed in 0.14s
```

### A2 — Type inference only when exactly one shape is determined

- **Claim:** an action dict without `type` gets a type only when exactly one shape matches:
  `verb` (with/without object) ⇒ `INTERACT_WITH`; dialogue/alias + target ⇒ `SPEAK_TO`;
  `task_id`+`outcome` ⇒ `COMPLETE_TASK`; `task_id` alone ⇒ `BEGIN_TASK`;
  `target_location_id` ⇒ `MOVE_TO`; no action fields or `duration_ticks` alone ⇒ `WAIT`. Two
  matching shapes or none stay `E_UNKNOWN_ACTION`; `inferred_type_histogram` is counted.
- **Code:** `src/socius_engine/orchestrator/turn.py:117-164` (`_action_field_present`,
  `_infer_action_type`), `src/socius_engine/orchestrator/turn.py:616-628` (inference branch of
  `_coerce_action_shape`), telemetry field `src/socius_engine/domain/decision.py:164`.
- **Tests:** `tests/unit/test_d41_decision_contract.py:308`
  (`test_verb_infers_interact_with_with_or_without_an_object`), `:318`
  (`test_dialogue_plus_target_infers_speak_to`), `:337`
  (`test_task_fields_infer_begin_and_complete_task`), `:356`
  (`test_location_field_infers_move_to`), `:365`
  (`test_empty_or_duration_only_action_infers_wait`), `:375`
  (`test_two_shapes_still_fail_unknown_action`), `:386`
  (`test_no_matching_shape_still_fails_unknown_action`).
- **Command/output:** same `pytest tests/unit/test_d41_decision_contract.py` run → `20 passed`.

### A3 — Single-key action wrapper unwrap is bounded

- **Claim:** `action: {"SPEAK_TO": {...}}` is lifted and validated with `type` from the key and
  counted in `unwrapped_action_wrapper`; two-key, unknown-key and non-object shapes are untouched.
- **Code:** `src/socius_engine/orchestrator/turn.py:596-610` (unwrap branch),
  telemetry field `src/socius_engine/domain/decision.py:166`.
- **Tests:** `tests/unit/test_d41_decision_contract.py:399`
  (`test_single_key_action_wrapper_is_unwrapped`), `:419`
  (`test_wrapper_unwrap_leaves_other_shapes_untouched`).

### A4 — `tone` tolerance (frozen decision: `"neutral"` + telemetry)

- **Claim:** an unknown `SPEAK_TO.tone` is coerced to `"neutral"` and counted in `tone_unknown`;
  the five canonical values pass; absent `tone` still defaults to `"neutral"`; a stray `tone` on
  a non-`SPEAK_TO` action is still dropped as an unknown key; the five canonical values remain in
  the unchanged `_structured_hint`.
- **Code:** `src/socius_engine/orchestrator/turn.py:88-96` (`_SPEAK_TONES`),
  `src/socius_engine/orchestrator/turn.py:312-322` (coercion), telemetry field
  `src/socius_engine/domain/decision.py:168`; digest exclusion
  `src/socius_engine/domain/decision.py:353-356`.
- **Tests:** `tests/unit/test_d41_decision_contract.py:439`
  (`test_unknown_tone_is_coerced_to_neutral_and_counted`), `:461`
  (`test_canonical_tones_pass_and_absent_tone_defaults`), `:491`
  (`test_stray_tone_on_non_speak_action_is_still_dropped`), `:512`
  (`test_d41_telemetry_is_recorded_and_digest_neutral`).

## A5 — No regression (mechanical evidence)

```text
$ uv run ruff check .
All checks passed!
$ uv run ruff format --check .
173 files already formatted
$ uv run mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference
Success: no issues found in 48 source files
```

Unit / contract / e2e (the sole failure is the pre-existing D25 generator-string test, reproduced
on `main` @ `6a83139` with the same error):

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
1 failed, 401 passed in 3.07s
FAILED tests/unit/test_d25_measurement.py::test_tracked_table_is_reproducible_and_labels_indistinguishable
# main @ 6a83139:
$ .venv/bin/python -m pytest tests/unit/test_d25_measurement.py::test_tracked_table_is_reproducible_and_labels_indistinguishable -o addopts="" -q -p no:cacheprovider
1 failed in 0.13s
```

Integration / concurrency: the default testcontainers reaper loopback is blocked in this sandbox
(`PermissionError: [Errno 1] Operation not permitted`, `testcontainers/core/container.py:371`).
Using the temporary out-of-repo `sitecustomize` shim mapping `Neo4jContainer` to a local
`neo4j:5.26-community` container on the allowed loopback port 7688 (no repository file changed):

```text
$ PYTHONPATH=/tmp/d41-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration tests/concurrency -o addopts="" -q -p no:cacheprovider
68 passed in 12.63s
```

Mock re-stamp (`socius bench`/`bench-ablations` run with the same temporary loopback shim; no
provider calls, `dirty=false`, all rows stamped `5fd292a006ecc8cbc0c8f8446599be64dcb76f8e`):

```text
$ git diff --stat
 benchmarks/results/ablations/summary.csv  |  80 +++++++--------
 benchmarks/results/ablations/summary.json | 160 +++++++++++++++---------------
 benchmarks/results/summary.csv            |  60 +++++------
 benchmarks/results/summary.json           | 120 +++++++++++-----------
 4 files changed, 210 insertions(+), 210 deletions(-)
```

Behavioural diff is empty: the 30 + 40 rows changed only in `commit` (stamp) and `wall_s`; every
accounting/behaviour column (`active_turns`, `agent_ticks`, `activation_ratio`,
`context_tokens_*`, `degraded`, `batched`, `structured_mode`, `notes`, `consistency_ok`,
`provider`, `model`, `hardware`) is identical. `benchmarks/results/ablations/traces/**` remain
gitignored.

Audit (worktree vs `main` checkout-mtime WARN confirmed on `main`):

```text
$ make audit   # at the evidence commit (HEAD ahead of stamp only in docs/artefacts)
audit: 0 fail, 1 warn, 8 info
WARN thesis             DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
INFO bench              stamped 5fd292a006ecc8cbc0c8f8446599be64dcb76f8e; only docs/artefacts changed since benchmarks/results/summary.csv
INFO bench              stamped 5fd292a006ecc8cbc0c8f8446599be64dcb76f8e; only docs/artefacts changed since benchmarks/results/ablations/summary.csv
INFO budget             values: {'settings.max_context_tokens': 1200, ...}
INFO cli                registered commands: bench, conflict-test, consistency-check, db, gen-world, init-world, replay, run, view
INFO compose            models is user-supplied (reference provider) docker-compose.yml
INFO compose            prompts/grammar is user-supplied (reference provider) docker-compose.yml
INFO stub               1 NotImplementedError src/socius_engine/graph/writer.py
INFO stub               1 NotImplementedError src/socius_engine/orchestrator/gatekeeper.py
# main @ 6a83139:
$ .venv/bin/python tools/audit_repo.py
audit: 0 fail, 0 warn, 8 info
```

## A6 — Recorded provider pair (baseline complete, treatment BLOCKED)

Single-seed / single-provider caveat: this is one `seed=42`, `deepseek-flash` sample per arm, not
a distribution claim (D17 remains parked). No comparison is asserted because the treatment arm did
not complete.

### Baseline `B_d41_base` (tracked `benchmarks/results/external/ab-armB-d41-base/summary.json`)

| Field | Value |
|---|---|
| Arm | `B_d41_base` |
| Commit | `6a83139cb8e53bfbce749a6248885a22fab5a5d0` (branch base, before any D41 edit) |
| `dirty` | `false` |
| `model_resolved` | `{"id": "deepseek-flash", "name": "DeepSeek-V4.1-Flash", "owned_by": "deepseek"}` |
| `ticks_completed` | `80/80` (`reset_verified=true`, `s2.enabled=false`) |
| `turns` / `degraded` | `25` / `1` (4.0 %) |
| `degraded_reasons` | `{"E_TASK_ILLEGAL_TRANSITION": 1}` |
| Rejection `errors` | `{"E_SCHEMA_TYPE": 3, "E_TRUNCATED": 4}` |
| `error_details` | `memory_proposals.0.evidence_event_id` invalid UUID ×3; `provider stopped at max_tokens` ×4 |
| `schema_repairs` / `transport_failures` | `3` / `0` |
| `E_EMPTY_RESPONSE` / `truncated` | `1` / `4` |
| `dropped_key_histogram` | `{}` |
| `hoisted_key_histogram` | `{"action.rationale": 3, "dialogue": 1}` |
| `actions` | `{"SPEAK_TO": 16, "WAIT": 6, "BEGIN_TASK": 2, "COMPLETE_TASK": 1}` |

Per-class degraded/repair counts in the completed baseline:

| D41 normalised class | Baseline count |
|---|---|
| Missing `dialogue` / target aliases (`action.target`, `action.text`, `action.utterance`, `action.target_id`) | 0 |
| Missing action `type` (`E_UNKNOWN_ACTION`) | 0 |
| Invalid `tone` (`E_SCHEMA_ENUM`) | 0 |
| Empty provider responses (`E_EMPTY_RESPONSE` turns) | 1 (recovered/not the degraded fallback) |
| Other degraded class (`E_TASK_ILLEGAL_TRANSITION`) | 1 |

### Treatment `B_d41`

Failed before writing `summary.json`; see **BLOCKED** above. No treatment metric table is
asserted and the baseline is not treated as a comparison baseline.

## Commands run (in `.worktrees/d41-decision-contract`)

| Command | Output |
|---|---|
| `uv run ruff check .` | `All checks passed!` |
| `uv run ruff format --check .` | `173 files already formatted` |
| `uv run mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 48 source files` |
| `.venv/bin/python -m pytest tests/unit/test_d41_decision_contract.py -o addopts="" -q -p no:cacheprovider` | `20 passed in 0.14s` |
| `.venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1 failed, 401 passed in 3.07s` (pre-existing D25 generator-string failure, reproduced on `main`) |
| `PYTHONPATH=/tmp/d41-shim .venv/bin/python -m pytest tests/integration tests/concurrency -o addopts="" -q -p no:cacheprovider` | `68 passed in 12.63s` (default fixture sandbox-blocked; shim maps to local Neo4j on 7688) |
| `uv run python benchmarks/harness/ab_external.py --arm B_d41_base --ticks 80 --seed 42 --capture-rejections --out benchmarks/results/external/ab-armB-d41-base` | rc=0; 80/80 ticks; `dirty=false`; summary committed in `5fd292a` |
| `uv run python benchmarks/harness/ab_external.py --arm B_d41 --ticks 80 --seed 42 --capture-rejections --out benchmarks/results/external/ab-armB-d41` | rc=1; `NotImplementedError` at `gatekeeper.py:164` after 15 trace records; no `summary.json` |
| `uv run socius bench ... --out benchmarks/results` and `... --ablations ... --out benchmarks/results/ablations` (with temporary out-of-repo loopback shim) | rc=0; 30 + 40 mock rows; only `commit`/`wall_s` changed |
| `make audit` | `audit: 0 fail, 1 warn, 8 info` (DOCX checkout-mtime WARN; `main` reports `0 fail, 0 warn, 8 info`) |
| `git merge main` / `git merge-base --is-ancestor main HEAD` | Already up to date / rc=0 |

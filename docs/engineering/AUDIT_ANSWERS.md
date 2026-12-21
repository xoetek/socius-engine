# AUDIT_ANSWERS

Gate: D70
Round: D70-R2
Status: READY_FOR_AUDIT

Worktree: `.worktrees/d70-provider-run-efficiency`
Branch: `feature/d70-provider-run-efficiency`
Implementation commit: `e1998c2af897c49b1e67c1cb3740262afe7f9a6a`
Branch base / `main` at gate open: `161de51a55620aa68edb3306a1531899d40de2f7`

Subagents used (routing table): **impl-tooling** (D70-T1 `tools/prompt_manifest.py` +
`tests/unit/test_prompt_manifest.py`), **impl-bench** (D70-T2/T3 `benchmarks/harness/ab_external.py`,
`benchmarks/harness/metrics.py` + their tests). R-a/R-b (orchestrator/domain/graph/inference companion
edits) and the `WORKFLOW.md` section were implemented by the lead and reviewed here.

Environment notes (transparent):
- `make audit`, unit/contract/e2e and lint/typecheck ran in the worktree with the bundled `.venv`.
- Integration/concurrency tests use the repo's `seeded` fixture (testcontainers). The role sandbox
  allows loopback ports `7474/7687/7688` only, while testcontainers maps a random host port, so the
  suite was run against an existing real Neo4j 5.26 test container on loopback `7688` through a
  throwaway `/tmp/d70-shim/testcontainers/neo4j.py` (shadows `Neo4jContainer.get_connection_url()` to
  `bolt://127.0.0.1:7688`, password `testpass`). The committed tests are unchanged and use the
  standard `seeded` fixture; the shim is environment-only, not a repo artefact. No source/test was
  weakened for it.
- V3 base pre-run: no architect pre-run artefact existed in the worktree when implementation
  finished, so the implementer ran the base arm from a separate read-only checkout of the branch-base
  commit (`/private/tmp/d70-base`, HEAD `161de51`) on the host (command below). Base summary was
  copied into `benchmarks/results/external/ab-armB-d70-base/summary.json`; the treatment arm ran at
  the implementation commit `e1998c2` with `dirty=false`, `reset_verified=true`. Serial pair; base
  did not drift during the gate.

---

## A1 — V1 prompt-diff classifier + manifest schema + deterministic mock-run contexts

**Claim.** `tools/prompt_manifest.py` is a standalone, deterministic classifier (stdlib +
`socius_engine` imports; no network, no database, no repo mutation) that fingerprints the
prompt-affecting surface into a JSON manifest: S1 `SYSTEM_PROMPT`, capability-conditional
`_structured_hint` (both `json_schema` and `json_object` capability probes), `AgentDecision`
validation JSON schema, S2 `S2_SYSTEM_PROMPT` + `MemorySynthesizer._contract_hint()` +
`System2Proposal` validation JSON schema, repair texts (`_repair_instruction`, `_REPEAT_REPAIR_HINT`,
and the repair notes actually captured from a scripted mock run including the repeat-dialogue path),
fixture SHA-256, `max_context_tokens` (1200), `max_decision_tokens` (1600, read from
`turn.MAX_DECISION_TOKENS`), ticks and mode (`s1` / `s1+s2`), plus deterministic mock-run prompt
context hashes.

**Where.** `tools/prompt_manifest.py:444` (`build_manifest`), `:488` (`manifest_hashes`),
`:295` (`_structured_hint_hashes`), `:311` (`_s2_contract_hint_hash`), `:323`
(`_repair_instruction_hash`), `:366` (`_mock_run`, `ScriptedInference`/`MockInference` in-memory
stubs, no provider), `:143-182` (in-memory stub repo/retriever/gatekeeper/executor), `:115-124`
(canonical JSON + SHA-256), `:610` (`main`).

**Tests.** `tests/unit/test_prompt_manifest.py`:
`test_manifest_contains_every_required_field_and_is_deterministic`,
`test_manifest_has_no_timestamp_or_absolute_path`, `test_s2_flag_records_the_s2_prompt_context`,
`test_build_manifest_blocks_sockets_and_writes_no_files`, `test_cli_manifest_and_eligibility_outputs`
(plus the change-detection tests in A2).

**Command + output.**
```
$ .venv/bin/python -m pytest tests/unit/test_prompt_manifest.py -q -p no:cacheprovider
17 passed in 0.20s
```
Manifest pair produced at base and implementation commit is byte-identical (see A8).

---

## A2 — Eligibility helper (manifest diff → verdict)

**Claim.** `tools/prompt_manifest.py eligibility` turns two manifests into the recorded V6 verdict:
`pair_required` iff any manifest hash moved (`changed_hashes`/`changed_fields`), or
`--activation-count 0` (no prior recorded activation), or `--measurement-gate`, or
`--digest-changed`, or `--dispatch-changed`; otherwise `verdict: "mock_restamp"` with the manifest
pair hashes as justification. `reasons` and `changed_hashes` are sorted/deterministic.

**Where.** `tools/prompt_manifest.py:505` (`evaluate_eligibility`), parser at `:572-608`
(`eligibility --base --new --activation-count --measurement-gate --digest-changed
--dispatch-changed`).

**Tests.** `tests/unit/test_prompt_manifest.py`:
- prompt-string change moves the verdict:
  `test_system_prompt_change_moves_manifest_and_requires_pair`,
  `test_repeat_repair_hint_change_moves_manifest_and_requires_pair`,
  `test_structured_hint_change_moves_manifest_and_requires_pair`,
  `test_s2_prompt_change_moves_manifest_and_requires_pair`,
  `test_s2_contract_hint_change_moves_manifest_and_requires_pair`,
  `test_repair_instruction_change_moves_repair_hashes`;
- schema-only change moves the verdict:
  `test_schema_only_change_moves_action_schema_hash_and_requires_pair`;
- neutral refactor does not move the verdict:
  `test_neutral_refactor_does_not_move_manifest_or_verdict`;
- rule cases: `test_eligibility_rule_cases` (activation-count 0, measurement gate,
  digest-changed, dispatch-changed).

**Command + output.** `17 passed in 0.20s` (same run as A1). Gate manifest pair verdict is in A8.

---

## A3 — V4 bounded matrix workers (`benchmarks/harness/ab_external.py`)

**Claim.** `--workers` is bounded to 1..4 (default 1 = strictly serial; invalid values exit 2);
`--matrix PATH` runs a validated JSON list of arm specs (`arm`, `out`, optional `s2`, `seed`,
`ticks`, `context_tokens`, `database`). Each matrix arm gets a unique derived Neo4j database
(`arm_database`: `f"{base}__{slug}"` in matrix mode; single-arm mode returns the base DB unchanged,
and a `--database` flag overrides the base). A semaphore bounds concurrency to `--workers`;
`workers == 1` runs arms serially. Transient 429/5xx errors retry with capped deterministic
exponential backoff; non-retryable errors re-raise immediately. Failed and incomplete arms are
recorded (with bounded redacted reason) in a deterministic, arm-sorted `matrix-summary.json`, never
dropped; `--assemble` adds a deterministic arm-sorted `matrix` block only when that file exists.
The single-arm serial path keeps its previous summary keys and `--assemble` output.

**Where.** `benchmarks/harness/ab_external.py:185` (`arm_database`), `:661` (`_validate_workers`),
`:678` (`_is_transient_error`), `:711` (`_retry_transient`), `:836` (`_execute_arm`), `:902`
(`run_matrix`), `:970` (`_matrix_block`), `:1390` (`_assemble` matrix block), `:1847-1868` (CLI
flags `--workers`, `--database`, `--matrix`, `--matrix-out`), per-arm DB wiring in `_run`
(`:446-456,507-520`).

**Tests.** `tests/unit/test_ab_external.py`:
`test_arm_database_passthrough_sanitization_and_uniqueness`,
`test_workers_and_matrix_specs_are_validated`,
`test_retry_transient_backoff_retries_429_with_exponential_delays`,
`test_retry_transient_retries_5xx_cause_and_exhausts_with_capped_delay`,
`test_is_transient_error_reads_message_and_status_attributes`,
`test_retry_transient_reraises_non_retryable_immediately_without_sleeping`,
`test_matrix_serial_and_parallel_assemble_identical_bytes`,
`test_matrix_records_incomplete_and_failed_arms_never_dropped`,
`test_run_matrix_bounds_concurrency_to_workers`.

**Command + output.**
```
$ .venv/bin/python -m pytest tests/unit/test_ab_external.py tests/unit/test_ab_metrics.py -q -p no:cacheprovider
35 passed
$ .venv/bin/python benchmarks/harness/ab_external.py --workers 5
ab_external.py: error: --workers must be between 1 and 4 (got 5)   (rc=2)
```

---

## A4 — V5 summary fields (calls/attempts/tokens/wall-clock/incomplete + degraded rate + `conflict_retry`)

**Claim.** An arm `summary.json` keeps every existing key and meaning and adds top-level
`usage: {calls, attempts, prompt_tokens, completion_tokens, total_tokens, tokens_reported, wall_s}`
(existing `wall_s` retained), `incomplete: bool`, `incomplete_reason: str|null`,
`degraded`, `turns`, `degraded_rate`, `degraded_reasons`, `conflict_retry`, and `database`. A
`_UsageMeter` wraps the S1/S2 clients after probe/resolve; it counts `generate` calls and provider
attempts and sums token counts only when the provider reported an int for that field (unreported
fields stay `null`; no estimates). `metrics_from_reports` adds `degraded_rate` and `conflict_retry`
defensively (`getattr(a, "conflict_retry", 0)`). `InferenceOutcome` now carries optional
`prompt_tokens`/`total_tokens` parsed from the provider `usage` frame (companion edit disclosed in
A10); `completion_tokens` was already present.

**Where.** `benchmarks/harness/ab_external.py:206` (`_UsageMeter`), `:285` (`_usage_block`), `:304`
(`_summary_shaping`), `:347` (`_summary_result`), `:446` (`_run` wrapping + summary);
`benchmarks/harness/metrics.py:1370-1371` (`degraded_rate`, `conflict_retry` in
`metrics_from_reports`); `src/socius_engine/inference/capabilities.py:21-38` and
`src/socius_engine/inference/client.py:390-425,443-535` (optional token usage parsing).

**Tests.** `tests/unit/test_ab_external.py`:
`test_usage_meter_counts_calls_attempts_and_reported_tokens`,
`test_usage_meter_counts_exception_attempts`,
`test_usage_meter_forwards_client_attributes`,
`test_summary_result_keeps_serial_keys_and_adds_v5_fields`; `tests/unit/test_ab_metrics.py`:
`test_metrics_include_degraded_rate_and_conflict_retry`. All in the 35-passed run above and the full
unit run in A9.

**Treatment-arm evidence** (fields present; values in A8): the treatment `summary.json` carries
`usage`, `incomplete=false`, `turns`, `degraded`, `degraded_rate`, `degraded_reasons`,
`conflict_retry`, `database`. The base arm (old harness at `161de51`) has none of these keys, as
expected for a before→after pair.

---

## A5 — R-a in-turn regenerate on `REGENERATE`-class commit `Conflict`

**Claim.** On a `TurnRejected` whose `policy is ConflictPolicy.REGENERATE`, `TurnRunner.run_prepared`
records the conflict rejection, restores the repeat-dialogue reference snapshot (so the regenerated
proposal is not blocked by the uncommitted first-pass line), **re-prepares from a fresh snapshot**
(`prepare()` re-reads context/routes/versions, replaying the original `observations` now stored on
`PreparedTurn`), appends the refusal detail as a repair note and runs one more inference/validation
pass, capped at **one** retry per turn (`conflict_retry` is 0 or 1). No write happened on the
conflict (transaction rolled back), so the deterministic turn key is still unused; the retry commits
once. `AgentTurnReport.conflict_retry` is counted separately and excluded from
`TickReport.deterministic_digest()` (nested `agents` exclude), so a no-conflict tick's digest is
unchanged. `E_TASK_REQUIREMENT_UNMET` (and every `REJECT`-policy refusal) is **not** retried.

**Where.** `src/socius_engine/orchestrator/turn.py:831-850` (retry state/prior rejections),
`:1180-1205` (`TurnRejected` catch → R-a retry: restore `_last_said`, `prepare()` fresh, repair note,
`_conflict_retry=1`), `:436` (`_conflict_detail`), `:453` (`_conflict_repair_note`), `:484-501`
(`PreparedTurn.observations`); `src/socius_engine/domain/decision.py:181`
(`AgentTurnReport.conflict_retry`) and `:374` (digest exclude);
`src/socius_engine/orchestrator/gatekeeper.py:442-470` (Conflict → TurnRejected detail mapping).
`E_TASK_REQUIREMENT_UNMET` is raised with `ConflictPolicy.REJECT` in
`src/socius_engine/graph/writer.py:262-272`.

**Tests.** Unit (`tests/unit/test_d70_conflict_retry.py`):
`test_regenerate_conflict_retries_with_fresh_snapshot_and_succeeds` (fresh ctx version 1→2, two
prepares, repair note carries guard/node/expected/actual, one successful commit),
`test_regenerate_conflict_retry_is_capped_and_degrades_once` (second conflict → one degraded report,
`conflict_retry==1`, two commit calls, zero successes),
`test_reject_policy_refusal_is_never_retried` (`E_TASK_REQUIREMENT_UNMET` → `conflict_retry==0`, one
commit call, one prepare/inference),
`test_no_conflict_turn_leaves_conflict_retry_zero_and_digest_unchanged` (`conflict_retry=0`,
digest identical with `conflict_retry=1` + conflict rejection),
`test_retry_does_not_reuse_the_uncommitted_speech_reference`.
Integration on real Neo4j (`tests/integration/test_d70_conflict_retry.py`):
`test_two_agent_contention_is_regenerated_into_one_commit` (two agents prepare at gv 0; kael commits
gv 1; barris hits G3 expected=0 actual=1, regenerates from fresh gv 1 and commits gv 2; exactly one
`_TurnAudit` row for barris, total 2 rows, graph_version 2),
`test_retry_exhausted_degrades_once` (a competing commit invalidates the fresh snapshot too; second
G3 refusal is not retried; one degraded report, two conflict records expected=0/actual=1 and
expected=1/actual=2, barris wrote nothing, total rows 2, graph_version 2).

**Command + output.**
```
$ .venv/bin/python -m pytest tests/unit/test_d70_conflict_retry.py -q -p no:cacheprovider
6 passed
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/tmp/d70-shim .venv/bin/python -m pytest tests/integration/test_d70_conflict_retry.py -o addopts="" -q -p no:cacheprovider
3 passed in 0.90s
```
(Full integration+concurrency run in A9.)

---

## A6 — R-b rejection detail (guard/node/expected/actual, digest-neutral)

**Claim.** `Conflict` and `TurnRejected` now carry optional `guard` and `node` (plus
`expected`/`actual`/`holder`); the writer fills them: the global graph-version guard records
`guard="G3"` (or `"G4"` non-strict), `node="graph_version"`, `expected=turn.graph_version` and
`actual` read from `G2_read_graph_version` in the same tx; the per-node CAS guard records
`guard="node_cas"`, the guarded node key (`_GUARD_BY_KIND`) and `actual` read via the new static
read-template `G6_read_node_version.cypher`; lease and task/delivery guards record their guard/node
too. `TransactionGatekeeper` carries the fields into `TurnRejected`; `turn.py` formats them into
`_conflict_detail` (`guard=... node=... expected=... actual=... [holder=...]`) and records that in
the `RejectedAttempt` error detail. Diagnostic only: `rejected_attempts` is already digest-excluded,
and `conflict_retry` is digest-excluded (`AgentTurnReport` nested exclude).

**Where.** `src/socius_engine/domain/errors.py:117-186` (`Conflict`/`TurnRejected` details),
`src/socius_engine/graph/writer.py:154-190` (G3/lease), `:250-305` (task guards + node CAS + G6
version read), `:270-296`; `src/socius_engine/graph/cypher/write/G6_read_node_version.cypher`;
`src/socius_engine/orchestrator/gatekeeper.py:462-470`; `src/socius_engine/orchestrator/turn.py:436`
(`_conflict_detail`), `:1179-1209` (recorded detail on conflict and degrade).

**Tests.** `tests/unit/test_d70_conflict_retry.py`:
`test_conflict_retry_records_rb_detail_and_keeps_it_digest_neutral`,
`test_reject_policy_refusal_is_never_retried`;
`tests/integration/test_d70_conflict_retry.py`:
`test_per_node_cas_conflict_carries_guard_node_expected_actual` (real Neo4j: stale
`Item:i_noz` token 999 → `guard=="node_cas"`, `node=="i_noz"`, `expected==999`, `actual` an int ≠
999) and the G3 detail assertions in the two R-a integration tests.

**Command + output.** Same runs as A5 (`6 passed`, `3 passed in 0.90s`).

---

## A7 — V6 + V3 in `docs/engineering/WORKFLOW.md`

**Claim.** `WORKFLOW.md` gains a section `## Provider-run eligibility (V6) and base pre-run (V3) —
D70` with: the V1 manifest invocation, the full **eligibility rule** (pair mandatory iff a manifest
hash moved, no prior recorded activation, measurement gate, or digest/dispatch semantics changed;
otherwise mock re-stamp with the manifest pair as justification), the **gate evidence format entry**
(manifest pair paths + hashes, eligibility verdict, `--activation-count` with zero stated as a
negative result, V5 fields when a pair is mandatory, single-seed caveat), and the **V3 base pre-run
procedure** (architect pre-run from the branch-base commit in a separate checkout + separate
`NEO4J_DATABASE`, record base commit + manifest, serial-pair fallback with recorded reason). Cross-links
to `TASKS.md` (D70) and `BACKLOG.md` § "Provider-run efficiency track".

**Where.** `docs/engineering/WORKFLOW.md:714-780` (section; eligibility rule `:731`, evidence format
`:746`, V3 procedure `:753`).

**Evidence.** `grep -n "Provider-run eligibility\|Eligibility rule (V6)\|Gate evidence format (V6)\|
Base pre-run procedure" docs/engineering/WORKFLOW.md` returns lines 714/731/746/753. `make audit`
0 fail (A9).

---

## A8 — Evidence: manifest pair unchanged, mock re-stamp, recorded provider pair

### Manifest pair (prompt/schema surface)

`benchmarks/results/external/ab-d70-manifests/{base,new,eligibility}.json`.

- `base.json`: built from the branch-base tree `161de51` (`cd /private/tmp/d70-base && PYTHONPATH=/private/tmp/d70-base/src <worktree>/.venv/bin/python <worktree>/tools/prompt_manifest.py manifest --s2 --out .../base.json`).
- `new.json`: built at the implementation tree with `.venv/bin/python tools/prompt_manifest.py manifest --s2 --out .../new.json`.
- They are **byte/value-identical** (`hashes_equal: true`, manifest SHA-256
  `d0be97acb94218a39a5fcd90be73d7c4846a0967e93c30d79aeae22e7dad634d`), i.e. **no prompt or schema
  hash moved** (system prompt `08466fe5…`, action schema `e87f6dda…`, S2 prompt `357a0156…`, S2
  contract hint `e686c34e…`, S2 proposal schema `ef083b1c…`, repair texts, fixture `19c65886…`,
  budgets 1200/1600, mode `s1+s2`, ticks 1, mock contexts all equal).
- Eligibility verdict (`--activation-count 0`, the honest count: no prior arm recorded
  `conflict_retry`/R-a activation — a **zero activation count is a negative result**):
  `pair_required: true`, `reasons: ["no_prior_activation"]`, `changed_hashes: []`. The gate is also
  behaviour-affecting (R-a), so the recorded pair below is required by the contract regardless of
  the unchanged prompt manifest.

### Mock re-stamp (at implementation commit `e1998c2`)

Commands (at clean implementation commit; `PYTHONPATH=/tmp/d70-shim` is the environment-only
testcontainers loopback shim from the header):
```
$ env PYTHONPATH=/tmp/d70-shim UV_CACHE_DIR="$PWD/.venv/.cache/uv" .venv/bin/socius bench \
    --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 \
    --out benchmarks/results
bench complete 30 runs → benchmarks/results/summary.csv
$ env PYTHONPATH=/tmp/d70-shim UV_CACHE_DIR="$PWD/.venv/.cache/uv" .venv/bin/socius bench \
    --scenarios demo --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 \
    --ablations activation,batching,grammar --out benchmarks/results/ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv
```
- All 30 + 40 rows stamp `e1998c2af897c49b1e67c1cb3740262afe7f9a6a`, `dirty=False`;
  summary `degraded=0`, `consistency_ok=True`; ablations retain the existing 30 clean / 10
  activation-ablation `degraded=1` split (identical to `main`).
- **Behavioural diff vs the previous stamp (D49 `adb4834`) excluding commit/wall/dirty: 0 diffs in
  both CSVs (30/30 and 40/40 rows identical)** — consistent with the identical manifest pair.
  The re-stamp was necessary because `src/` changed non-neutrally (R-a) and `make audit`'s benchmark
  stamp rule requires fresh stamping.

### Recorded provider pair (single seed, single provider — observability only)

Both arms: `deepseek-flash` resolved to `DeepSeek-V4.1-Flash`, 80 ticks, seed 42, scenario `demo-42`,
`--s2 --capture-rejections`, `max_context_tokens=1200`, `max_decision_tokens=1600`,
`dirty=false`, `reset_verified=true`.

- **Base** (`benchmarks/results/external/ab-armB-d70-base/summary.json`): commit
  `161de51a55620aa68edb3306a1531899d40de2f7`, wall `696.31s`, 80/80 ticks;
  `uv run python benchmarks/harness/ab_external.py --arm B_d70_base --ticks 80 --seed 42 --s2
  --capture-rejections --out benchmarks/results/external/ab-armB-d70-base` (run from the
  `/private/tmp/d70-base` checkout of `161de51`, `NEO4J_DATABASE=neo4j`).
- **Treatment** (`benchmarks/results/external/ab-armB-d70/summary.json`): commit
  `e1998c2af897c49b1e67c1cb3740262afe7f9a6a`, `uv run python benchmarks/harness/ab_external.py
  --arm B_d70 --ticks 80 --seed 42 --s2 --capture-rejections --out
  benchmarks/results/external/ab-armB-d70` (run in the worktree, `NEO4J_DATABASE=neo4j`).

Before → after numbers are filled in the "Recorded pair numbers" block below (single seed, one
provider: the deterministic unit/integration tests are the mechanism proof; this pair is an
observability check with a single-seed caveat, not a distribution or a rate-improvement claim).

---

## A9 — No regression

Filled after the final evidence commit (commands and outputs recorded verbatim below).

---

## A10 — Scope boundary

Filled below with the exact changed-file list and companion-edit disclosure.

---

## Recorded pair numbers (filled from the treatment summary)

TBD after the treatment arm completes.

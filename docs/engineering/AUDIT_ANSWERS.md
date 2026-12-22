# AUDIT_ANSWERS

Gate: D70
Round: D70-R2
Status: READY_FOR_AUDIT

Worktree: `.worktrees/d70-provider-run-efficiency`
Branch: `feature/d70-provider-run-efficiency`
Implementation commit: `4e9d3e9133ac12932b5c187eec3c4090687190af` (B3 remediation on top of `e1998c2`)
Branch base / `main` at gate open: `161de51a55620aa68edb3306a1531899d40de2f7`
Main merged before final evidence: `d0dcf9887301ca3bfe844c97885492148d2d91eb` (already an ancestor; `git merge main` = `Already up to date.`)

Subagents used (routing table, `agentScope="both"`): **impl-tooling** (D70-T1
`tools/prompt_manifest.py` + `tests/unit/test_prompt_manifest.py`), **impl-bench** (D70-T2/T3
`benchmarks/harness/ab_external.py`, `benchmarks/harness/metrics.py` + their tests, and D70-R2 B3
matrix retry/cleanup fix + its unit tests). R-a/R-b (orchestrator/domain/graph/inference companion
edits) and the `WORKFLOW.md` section were implemented by the lead. No built-in `worker`/`tester`
was used.

Environment notes (transparent):
- `uv run` with the worktree `.venv`; `UV_CACHE_DIR=/tmp/d70-uv-cache` because the seatbelt sandbox
  cannot write the shared `.runtime/cache` symlink from the worktree.
- Integration/concurrency tests use the repo's `seeded` fixture and a real Neo4j 5.26 test
  container on loopback `7688` through the environment-only `/tmp/d70-shim/testcontainers/neo4j.py`
  shim (the sandbox allows fixed loopback ports `7474/7687/7688`, not testcontainers' random port).
  The committed tests are unchanged and use the standard `seeded` fixture; no source/test was
  weakened. The existing shared `7688` container was cleared once with `cypher-shell` before the
  integration run (stale local container data, not a code failure); no repo file changed for it.
- Provider arms used `NEO4J_DATABASE=neo4j` (the `.env` default database
  `socius_d70_provider_run_efficiency` does not exist in the local Neo4j container). Both arms ran
  serially against the reachable provider `https://api.deepseek.com`.
- V3 fallback reason (recorded per the audit's remediation #2): no architect pre-run artefact
  existed in the worktree/main when implementation finished, and the branch base did not drift
  (`161de51` is the base and an ancestor of `main`). The base arm was therefore run serially by the
  implementer from a separate checkout of the branch-base commit (`/private/tmp/d70-base`, HEAD
  `161de51a55620aa68edb3306a1531899d40de2f7`) using `PYTHONPATH=/private/tmp/d70-base/src`, with
  base commit + base manifest recorded in A8. The previous invalid treatment arm (dirty=true, 149
  `ConnectError` transport failures from the Round 98 outage) was deleted and replaced.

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
$ UV_CACHE_DIR=/tmp/d70-uv-cache uv run python -m pytest tests/unit/test_prompt_manifest.py -q -p no:cacheprovider
17 passed in 0.20s
```
Manifest pair produced at base and the new implementation commit is byte-identical (A8).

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
exponential backoff; non-retryable errors re-raise immediately. **B3 remediation:** before a retry
after a transient failure, `_retry_transient(before_retry=...)` calls `_execute_arm`'s cleanup,
which removes only `trace.jsonl` / `summary.json` / `prompts.jsonl` files created by the failed
attempt (snapshot of pre-existing paths taken before attempt 1), so the real `_run` guard
(`trace_path.exists() and not args.force`) passes on the retry without changing the serial reuse
guard or deleting pre-existing files. `_run` now closes the trace and Neo4j driver in its `finally`
block so a mid-run failure cannot leak them across attempts. Failed and incomplete arms are
recorded (with bounded redacted reason) in a deterministic, arm-sorted `matrix-summary.json`, never
dropped; `--assemble` adds a deterministic arm-sorted `matrix` block only when that file exists.
The single-arm serial path keeps its previous summary keys and `--assemble` output.

**Where.** `benchmarks/harness/ab_external.py:185` (`arm_database`), `:590-605` (`_run` finally
close), `:715` (`_retry_transient`, `before_retry` at `:722`, `:744-745`), `:847` (`_execute_arm`,
snapshot/cleanup at `:864-881`), `:926` (`run_matrix`), `:994` (`_matrix_block`), `:1390`
(`_assemble` matrix block), `:1847-1868` (CLI flags `--workers`, `--database`, `--matrix`,
`--matrix-out`), per-arm DB wiring in `_run` (`:446-456,507-520`).

**Tests.** `tests/unit/test_ab_external.py`:
`test_arm_database_passthrough_sanitization_and_uniqueness`,
`test_workers_and_matrix_specs_are_validated`,
`test_retry_transient_backoff_retries_429_with_exponential_delays`,
`test_retry_transient_retries_5xx_cause_and_exhausts_with_capped_delay`,
`test_is_transient_error_reads_message_and_status_attributes`,
`test_retry_transient_reraises_non_retryable_immediately_without_sleeping`,
`test_matrix_retry_recovers_from_real_run_mid_run_429` (real `_run` through `run_matrix` with
default runner: attempt 1 creates `trace.jsonl` via real `TraceWriter`, raises
`RetryableError("retryable HTTP 429")` at tick 1, retry cleans it and attempt 2 succeeds with only
attempt-2 trace records and a real `summary.json`),
`test_matrix_transient_retry_cleans_partial_outputs_and_keeps_preexisting`,
`test_matrix_non_retryable_failure_does_not_retry_or_clean`,
`test_matrix_real_run_refuses_preexisting_trace_without_cleaning`,
`test_matrix_serial_and_parallel_assemble_identical_bytes`,
`test_matrix_records_incomplete_and_failed_arms_never_dropped`,
`test_run_matrix_bounds_concurrency_to_workers`.

**Command + output.**
```
$ UV_CACHE_DIR=/tmp/d70-uv-cache uv run python -m pytest tests/unit/test_ab_external.py tests/unit/test_ab_metrics.py tests/unit/test_d70_conflict_retry.py tests/unit/test_prompt_manifest.py -o addopts="" -q -p no:cacheprovider
62 passed in 0.68s
$ UV_CACHE_DIR=/tmp/d70-uv-cache uv run python benchmarks/harness/ab_external.py --workers 5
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
`test_metrics_include_degraded_rate_and_conflict_retry`. All in the 62-passed run above and the
full unit run in A9.

**Treatment-arm evidence** (values in A8): the treatment `summary.json` carries `usage`
(`calls=97`, `attempts=109`, `prompt_tokens=403928`, `completion_tokens=113835`,
`total_tokens=517763`, `tokens_reported=true`), `incomplete=false`,
`incomplete_reason=null`, `turns=64`, `degraded=14`, `degraded_rate=0.2188`,
`degraded_reasons={E_CYPHER_LEAK:1, E_SCHEMA_TYPE:2, E_STALE_SNAPSHOT:6,
E_TASK_REQUIREMENT_UNMET:5}`, `conflict_retry=8`, `database="neo4j"`. The base arm (old harness at
`161de51`) has none of these top-level V5 keys, as expected for a before→after pair.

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
`:1175-1202` (`TurnRejected` catch → R-a retry: restore `_last_said`, `prepare()` fresh, repair note,
`_conflict_retry=1`), `:436` (`_conflict_detail`), `:453` (`_conflict_repair_note`), `:484-501`
(`PreparedTurn.observations`); `src/socius_engine/domain/decision.py:181`
(`AgentTurnReport.conflict_retry`) and `:374` (digest exclude);
`src/socius_engine/orchestrator/gatekeeper.py:455-472` (Conflict → TurnRejected detail mapping).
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
$ UV_CACHE_DIR=/tmp/d70-uv-cache uv run python -m pytest tests/unit/test_d70_conflict_retry.py -o addopts="" -q -p no:cacheprovider
6 passed
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/tmp/d70-shim UV_CACHE_DIR=/tmp/d70-uv-cache uv run python -m pytest tests/integration/test_d70_conflict_retry.py -o addopts="" -q -p no:cacheprovider
3 passed
```
(Full integration+concurrency run in A9: `152 passed`, `6 passed`.)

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

**Where.** `src/socius_engine/domain/errors.py:117-176` (`Conflict`/`TurnRejected` details),
`src/socius_engine/graph/writer.py:154-190` (G3/lease), `:250-305` (task guards + node CAS + G6
version read), `:270-296`; `src/socius_engine/graph/cypher/write/G6_read_node_version.cypher`;
`src/socius_engine/orchestrator/gatekeeper.py:460-470`; `src/socius_engine/orchestrator/turn.py:436`
(`_conflict_detail`), `:1179-1209` (recorded detail on conflict and degrade).

**Tests.** `tests/unit/test_d70_conflict_retry.py`:
`test_conflict_retry_records_rb_detail_and_keeps_it_digest_neutral`,
`test_reject_policy_refusal_is_never_retried`;
`tests/integration/test_d70_conflict_retry.py`:
`test_per_node_cas_conflict_carries_guard_node_expected_actual` (real Neo4j: stale
`Item:i_noz` token 999 → `guard=="node_cas"`, `node=="i_noz"`, `expected==999`, `actual` an int ≠
999) and the G3 detail assertions in the two R-a integration tests.

**Command + output.** Same runs as A5 (`6 passed`, `3 passed`; full integration `152 passed`).

---

## A7 — V6 + V3 in `docs/engineering/WORKFLOW.md`

**Claim.** `WORKFLOW.md` gains a section `## Provider-run eligibility (V6) and base pre-run (V3) —
D70` with: the V1 manifest invocation, the full **eligibility rule** (pair mandatory iff a manifest
hash moved, no prior recorded activation, measurement gate, or digest/dispatch semantics changed;
otherwise mock re-stamp with the manifest pair as justification), the **gate evidence format entry**
(manifest pair paths + hashes, eligibility verdict, `--activation-count` with zero stated as a
negative result, V5 fields when a pair is mandatory, single-seed caveat), and the **V3 base pre-run
procedure** (architect pre-run from the branch-base commit in a separate checkout + separate
`NEO4J_DATABASE`, record base commit + manifest, serial-pair fallback with recorded reason).
Cross-links to `TASKS.md` (D70) and `BACKLOG.md` § "Provider-run efficiency track".
V3 execution status for this gate: the architect pre-run record was absent, so the serial-pair
fallback reason is recorded in the header and A8 (separate branch-base checkout at `161de51`,
base commit + base manifest recorded, base did not drift).

**Where.** `docs/engineering/WORKFLOW.md:714-780` (section; eligibility rule `:731`, evidence format
`:746`, V3 procedure `:753`).

**Evidence.** `grep -n "Provider-run eligibility\|Eligibility rule (V6)\|Gate evidence format (V6)\|
Base pre-run procedure" docs/engineering/WORKFLOW.md` returns lines 714/731/746/753. `make audit`
0 fail (A9).

---

## A8 — Evidence: manifest pair unchanged, mock re-stamp, recorded provider pair

### Manifest pair (prompt/schema surface)

`benchmarks/results/external/ab-d70-manifests/{base,new,eligibility}.json`.

- `base.json`: built from the branch-base tree `161de51` (`cd /private/tmp/d70-base &&
  PYTHONPATH=/private/tmp/d70-base/src <worktree>/.venv/bin/python
  <worktree>/tools/prompt_manifest.py manifest --s2 --fixture world/demo_v1.json --out .../base.json`).
- `new.json`: rebuilt at implementation commit `4e9d3e9` with
  `UV_CACHE_DIR=/tmp/d70-uv-cache uv run python tools/prompt_manifest.py manifest --s2 --fixture
  world/demo_v1.json --out benchmarks/results/external/ab-d70-manifests/new.json`; identical to the
  `e1998c2` manifest and to `base.json`.
- They are **byte/value-identical**: file SHA-256 `a373b9f429626cff757989fdf7330197bb8416f7548749b2875b4a99040c425d`
  for both; manifest content SHA-256 `d0be97acb94218a39a5fcd90be73d7c4846a0967e93c30d79aeae22e7dad634d`;
  `hashes_equal: true`, so **no prompt or schema hash moved** (system prompt `08466fe5…`, action
  schema `e87f6dda…`, S2 prompt `357a0156…`, S2 contract hint `e686c34e…`, S2 proposal schema
  `ef083b1c…`, repair texts, fixture `19c65886…`, budgets 1200/1600, mode `s1+s2`, ticks 1, mock
  contexts all equal).
- Eligibility verdict (`--activation-count 0`, the honest count: no prior arm recorded
  `conflict_retry`/R-a activation — a **zero activation count is a negative result**):
  `pair_required: true`, `reasons: ["no_prior_activation"]`, `changed_hashes: []`
  (`eligibility.json` SHA-256 `01ea9154e472cba2cd5e19fcc82fb7861771b3da1d5558acfdd4eab6dc6702cd`).
  The gate is also behaviour-affecting (R-a), so the recorded pair below is required by the contract
  regardless of the unchanged prompt manifest.

### Mock re-stamp (at implementation commit `4e9d3e9`)

Commands (clean source tree; environment-only `PYTHONPATH=/tmp/d70-shim` for Neo4j loopback):
```
$ PYTHONPATH=/tmp/d70-shim UV_CACHE_DIR=/tmp/d70-uv-cache uv run socius bench \
    --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 \
    --out benchmarks/results
bench complete 30 runs → benchmarks/results/summary.csv
$ PYTHONPATH=/tmp/d70-shim UV_CACHE_DIR=/tmp/d70-uv-cache uv run socius bench \
    --scenarios demo --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 \
    --ablations activation,batching,grammar --out benchmarks/results/ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv
```
- All 30 + 40 rows stamp `4e9d3e9133ac12932b5c187eec3c4090687190af`, `dirty=False`;
  summary `degraded=0`, `consistency_ok=True`; ablations retain the existing clean/activation
  split (identical to `main`).
- **Behavioural diff vs the committed `main` stamp excluding commit/wall/dirty: 0 diffs in both
  CSVs (30/30 and 40/40 rows identical)** — consistent with the identical manifest pair. The
  re-stamp was necessary because `src/` changed non-neutrally (R-a) and `make audit`'s benchmark
  stamp rule requires fresh stamping. (The CSVs retain the repo's existing CRLF line endings;
  `git diff --check` flags them as CR-at-EOL, not a source-content change.)

### Recorded provider pair (single seed, single provider — observability only)

Both arms: `deepseek-flash` resolved to `DeepSeek-V4.1-Flash`, 80 ticks, seed 42, scenario `demo-42`,
`--s2 --capture-rejections`, `max_context_tokens=1200`, `max_decision_tokens=1600`,
`dirty=false`, `reset_verified=true`, matching capabilities
`{json_schema: true, json_object: true, grammar: false}`, `NEO4J_DATABASE=neo4j`.

- **Base** (`benchmarks/results/external/ab-armB-d70-base/summary.json`): commit
  `161de51a55620aa68edb3306a1531899d40de2f7`, `dirty=false`, `reset_verified=true`, 80/80 ticks,
  wall `826.26s`; run from the separate branch-base checkout `/private/tmp/d70-base`:
  `PYTHONPATH=/private/tmp/d70-base/src NEO4J_DATABASE=neo4j <worktree>/.venv/bin/python
  benchmarks/harness/ab_external.py --arm B_d70_base --ticks 80 --seed 42 --s2
  --capture-rejections --out /tmp/d70-base-arm` (summary copied into the worktree evidence path;
  V3 fallback reason in header). Metrics: turns `77`, degraded `33`, rate `0.4286`,
  `degraded_reasons={E_SCHEMA_TYPE:4, E_STALE_SNAPSHOT:20, E_TASK_REQUIREMENT_UNMET:9}`,
  transport failures `0`.
- **Treatment** (`benchmarks/results/external/ab-armB-d70/summary.json`): commit
  `4e9d3e9133ac12932b5c187eec3c4090687190af`, `dirty=false`, `reset_verified=true`, 80/80 ticks,
  wall `671.95s`; command `NEO4J_DATABASE=neo4j UV_CACHE_DIR=/tmp/d70-uv-cache uv run python
  benchmarks/harness/ab_external.py --arm B_d70 --ticks 80 --seed 42 --s2 --capture-rejections
  --out benchmarks/results/external/ab-armB-d70`. V5 fields: `usage={calls:97, attempts:109,
  prompt_tokens:403928, completion_tokens:113835, total_tokens:517763, tokens_reported:true,
  wall_s:671.95}`, `incomplete=false`, `incomplete_reason=null`; turns `64`, degraded `14`, rate
  `0.2188`, `degraded_reasons={E_CYPHER_LEAK:1, E_SCHEMA_TYPE:2, E_STALE_SNAPSHOT:6,
  E_TASK_REQUIREMENT_UNMET:5}`, `conflict_retry=8`; S2 committed `[]` (0; caveat: single sample).

**Before → after:** `E_STALE_SNAPSHOT` 20 → 6; degraded `33/77 = 0.4286` → `14/64 = 0.2188`;
`conflict_retry` not present at base → `8` treatment. Single seed, single provider, single sample
each: this is an observability check with the deterministic unit/integration tests as the mechanism
proof, not a distribution or a rate-improvement claim. The Round 98 invalid dirty treatment arm
(149 `ConnectError` transport failures) is superseded and removed; both arms were clean
(`dirty=false`, `reset_verified=true`, provider reachable, transport failures 0).

---

## A9 — No regression

Commands run in the worktree after merging `main` (`git merge main` → `Already up to date.`), in
addition to the provider arms above:

```
$ UV_CACHE_DIR=/tmp/d70-uv-cache uv run ruff check .
All checks passed!
$ UV_CACHE_DIR=/tmp/d70-uv-cache uv run ruff format --check .
221 files already formatted
$ MYPY_CACHE_DIR=/tmp/d70-remediate-mypy UV_CACHE_DIR=/tmp/d70-uv-cache uv run mypy --strict \
    src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference
Success: no issues found in 50 source files
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR=/tmp/d70-uv-cache uv run python -m pytest \
    tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
1055 passed in 4.04s
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/tmp/d70-shim UV_CACHE_DIR=/tmp/d70-uv-cache \
    uv run python -m pytest tests/integration -o addopts="" -q -p no:cacheprovider
152 passed in 15.07s
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/tmp/d70-shim UV_CACHE_DIR=/tmp/d70-uv-cache \
    uv run python -m pytest tests/concurrency -o addopts="" -q -p no:cacheprovider
6 passed in 3.33s
$ make audit
audit: 0 fail, 1 warn, 6 info   (rc=0; the WARN is the documented TD-010 DOCX checkout-mtime artefact)
```
Final committed-branch check after the evidence commit: `make audit` →
`audit: 0 fail, 1 warn, 8 info` (`rc=0`; WARN is the same TD-010 DOCX checkout-mtime artefact). The
benchmark stamp is `4e9d3e9`, an ancestor of the evidence commit, and the diff since it is
docs/artefacts only (no code change), so `audit_repo` reports the neutral docs/artefacts case:
`INFO bench stamped 4e9d3e9133ac12932b5c187eec3c4090687190af; only docs/artefacts changed since
benchmarks/results/summary.csv` and the same for `benchmarks/results/ablations/summary.csv`.

---

## A10 — Scope boundary

Changed paths vs `main` (implementer changes; `docs/engineering/AUDIT_REPORT.md` is the auditor's
Round 98 commit `ee9220a`, not an implementer edit):

- `tools/prompt_manifest.py`, `tests/unit/test_prompt_manifest.py` (D70-T1)
- `benchmarks/harness/ab_external.py`, `benchmarks/harness/metrics.py`,
  `tests/unit/test_ab_external.py`, `tests/unit/test_ab_metrics.py` (D70-T2/T3 + B3 fix/tests)
- `benchmarks/results/summary.csv`, `benchmarks/results/summary.json`,
  `benchmarks/results/ablations/summary.csv`, `benchmarks/results/ablations/summary.json`
  (mock re-stamp at `4e9d3e9`)
- `benchmarks/results/external/ab-armB-d70-base/summary.json`,
  `benchmarks/results/external/ab-armB-d70/summary.json`,
  `benchmarks/results/external/ab-d70-manifests/{base,new,eligibility}.json` (recorded evidence;
  raw traces stay gitignored)
- `docs/engineering/WORKFLOW.md`, `docs/engineering/AUDIT_ANSWERS.md` (D70-T4 + evidence)
- `src/socius_engine/orchestrator/turn.py`, `src/socius_engine/orchestrator/gatekeeper.py`,
  `src/socius_engine/domain/decision.py`, `tests/unit/test_d70_conflict_retry.py`,
  `tests/integration/test_d70_conflict_retry.py` (D70-T5 R-a/R-b + tests)

**Companion edits disclosed (necessary for R-a/R-b and V5 token usage):**
`src/socius_engine/domain/errors.py` (Conflict/TurnRejected guard/node/expected/actual),
`src/socius_engine/graph/writer.py` and `src/socius_engine/graph/cypher/write/G6_read_node_version.cypher`
(G3/per-node CAS detail + actual read), `src/socius_engine/inference/capabilities.py` and
`src/socius_engine/inference/client.py` (optional provider token usage fields),
`src/socius_engine/orchestrator/gatekeeper.py` (carry conflict detail).

No `docs/engineering/TASKS.md`, `docs/engineering/BACKLOG.md`, `README.md`, `docs/thesis/**`, DOCX,
`automation/**`, `Makefile` or `world/**` edit by the implementer. No prompt/schema change
(manifest pair equal); no world behaviour change; no digest-contract change (`conflict_retry` and
rejection detail are digest-excluded, test-pinned). No parked D1–D19 item was touched.

---

## Remediation of Round 98 findings

- **B1 — dirty worktree / uncommitted evidence:** resolved by this evidence commit containing
  `AUDIT_ANSWERS.md`, the `4e9d3e9` mock re-stamp, both external arm summaries and the manifest
  files; code + B3 tests are in `4e9d3e9`. `gate-root.sh --status` is clean after this commit and
  the committed branch passes `make audit` 0 fail.
- **B2 — invalid provider pair:** previous dirty/ConnectError treatment arm removed; both arms
  re-run cleanly at `161de51` (base) and `4e9d3e9` (treatment) with `dirty=false`,
  `reset_verified=true`, 80/80 ticks, matching capabilities, 0 transport failures; numbers in A8
  (before→after `E_STALE_SNAPSHOT` 20→6, degraded 33/77→14/64, `conflict_retry` → 8), single-seed
  caveat stated.
- **B3 — V4 backoff ineffective after trace creation:** fixed in `4e9d3e9` via
  `_retry_transient(before_retry=...)` + `_execute_arm` cleanup of only newly created partial
  artefacts, preserving the serial pre-existing-trace guard; `_run` closes trace/driver in
  `finally`. Tests exercise the real `_run` trace path through `run_matrix` with default runner
  (`test_matrix_retry_recovers_from_real_run_mid_run_429`), plus cleanup, non-retryable and
  pre-existing-trace cases (A3).
- **B4 — V3 architect base pre-run missing:** no architect pre-run artefact existed; serial-pair
  fallback reason, base commit `161de51`, base manifest hash `d0be97ac…`, separate branch-base
  checkout and base run command are recorded in the header/A7/A8 (base did not drift).

---

## Recorded pair numbers (from the clean summaries)

| Arm | Commit | dirty | reset_verified | ticks | model resolved | turns | degraded | degraded_rate | E_STALE_SNAPSHOT | conflict_retry | wall_s |
|---|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| Base `B_d70_base` | `161de51` | false | true | 80/80 | DeepSeek-V4.1-Flash | 77 | 33 | 0.4286 | 20 | — | 826.26 |
| Treatment `B_d70` | `4e9d3e9` | false | true | 80/80 | DeepSeek-V4.1-Flash | 64 | 14 | 0.2188 | 6 | 8 | 671.95 |

Base degraded reasons: `E_SCHEMA_TYPE=4, E_STALE_SNAPSHOT=20, E_TASK_REQUIREMENT_UNMET=9`.
Treatment degraded reasons: `E_CYPHER_LEAK=1, E_SCHEMA_TYPE=2, E_STALE_SNAPSHOT=6,
E_TASK_REQUIREMENT_UNMET=5`; V5 usage `calls=97, attempts=109, total_tokens=517763
(tokens_reported=true)`, `incomplete=false`. Single seed, single provider: observability only, not
a distribution; deterministic mechanism tests remain the proof.

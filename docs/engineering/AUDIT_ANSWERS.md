# AUDIT_ANSWERS

Gate: D58
Round: D58-R1
Status: READY_FOR_AUDIT

Worktree: `.worktrees/d58-multi-client`
Branch: `feature/d58-multi-client`
Implementation commit: `9e542c98d0a4a03175ee495e1e3a986d68d148d1` (`D58: multi-client fan-out, ingress receipts, driver lock and session bindings`)
Main merged before final runs: `d0f4becc88dba7d8e1424989277e4ac987e97b73`; `git merge main` -> `Already up to date.`
Mock re-stamp commit: `9e542c98d0a4a03175ee495e1e3a986d68d148d1` (`dirty=False` on all 30 + 40 rows; only `commit`/`wall_s` moved)
Evidence/results commit: the branch tip containing this file, the marker manifest pair and the re-stamped mock summaries

Subagents used (all `agentScope="both"`, `confirmProjectAgents=false`, same worktree): `impl-graph` wrote the `INV-04` L5 guard (`L5_seal_tick.cypher`, `writer._seal`, `domain/invariants.py`); `impl-orchestrator` performed a read-only review of the D58 implementation (no edits). The lead implemented the remaining D58 source/tests/docs and ran all suites/lint/mypy/audit, the manifest pair and the mock re-stamp. No built-in `worker` or `tester` was used.

Environment notes:
- Integration/concurrency and the mock re-stamp used the environment-only `/private/tmp/d70-shim` (`PYTHONPATH`) pointing at the allowed-loopback Neo4j (`bolt://127.0.0.1:7688`, `neo4j`/`testpass`). No source/test/benchmark file depends on the shim.
- `make audit` on this worktree reports the documented DOCX-mtime `WARN`; running the same `tools/audit_repo.py` on `main` reports `0 fail, 0 warn, 9 info`, confirming the WARN is a worktree checkout-mtime artefact (not a D58 finding).

---

## A1 — One writer: driver lock, session-scoped traces, honest INV-04

**Claim.**
- Every session driver takes a **session driver lock**: `SociusEngine` (direct construction and `create_engine`, hence `run_reference_host_loop` and the headless `worker`) and `socius run` acquire `DriverLock` before wiring roles/DB (`engine.py:1056`) or opening the trace (`run.py:121`). A second driver on the same session trace fails fast with typed `DriverLockError` (a `SessionError`; CLI prints `driver lock error:` and exits 3 before roles/DB: `run.py:121-124`).
- The lock has both an **in-process asyncio-safe guard** (module registry keyed by resolved lock path + `threading.Lock`, atomic check-and-set with no await: `driver_lock.py:55,162-178,226-228`) and an **advisory lock file** `<trace>.lock` created atomically with `O_CREAT|O_EXCL`, carrying `{pid, host, session_id, token, created_at}` (`driver_lock.py:67,162-215`). Release is idempotent, verifies our token before unlinking, and runs on `SociusEngine.close()` (`engine.py:946`) and `socius run`'s `finally` (`run.py:199-207`).
- **Stale-lock rule** documented in `driver_lock.py:1-29` and `API.md:245-286`: same-host dead PID = stale/reclaimed; live PID never stale regardless of age; malformed metadata (bad JSON or missing/non-string host/pid) stale only after `MALFORMED_LOCK_STALE_SECONDS = 300`s; other-host lock treated as held; release removes only our token.
- **Session trace paths do not collide**: `session_trace_path` writes `<base>/<scenario>-<seed>/sessions/<slug>-<sha256[:8]>/trace.jsonl` for every session (`session.py:246-269`), and `create_engine`'s default trace path uses it (`engine.py:1030-1039`). `socius run` uses the same scoped path for custom `--session-id` and passes `legacy_default=True` only for its default `run:<seed>` session so existing `--out`/Makefile/pinned CLI paths stay byte-compatible (`run.py:113-117`, `session.py:265-266`). `session_id` is validated non-empty/1..128/no surrounding whitespace (`session.py:235-243`).
- **`INV-04` is real and honest**: `L5_seal_tick.cypher:3-6` guards `WHERE w.tick <= $tick` and returns `count(w) AS sealed`; `writer._seal` runs that guarded template (`writer.py:147-150`) so a lagging/replayed seal is a no-op and can never move the world tick backwards. `domain/invariants.py:44-49` states this exact monotonic-cursor invariant (C4 still checks no entity tick is ahead of the world tick). This weaker guard is the real invariant (seed tick is 0 and D46's replay test seals tick 2 after tick 5 as an idempotent no-op); claim and code now agree.

**Where.** `src/socius_engine/api/driver_lock.py:1-29,55-67,112-141,144-234`; `src/socius_engine/api/engine.py:295-306,334-349,946,997-1060,1141-1143`; `src/socius_engine/api/worker.py:7-11`; `src/socius_engine/api/session.py:235-269`; `src/socius_engine/cli/commands/run.py:50-57,105-124,199-207`; `src/socius_engine/graph/cypher/write/L5_seal_tick.cypher:1-6`; `src/socius_engine/graph/writer.py:147-150`; `src/socius_engine/domain/invariants.py:43-50`.

**Tests.** `tests/unit/test_d58_multi_client.py:167` (`test_driver_lock_in_process_contention_release_and_context_manager`: same-process contention, release, context manager, re-acquire), `:194` (`test_driver_lock_file_contention_and_stale_recovery`: live-PID file refusal, dead-PID recovery, malformed recent/old JSON including `{}`, other-host treated as held), `:242` (`test_driver_lock_real_second_process_contention`: real child process holds the lock, parent gets `DriverLockError`, child exits, parent acquires), `:285` (`test_socius_engine_takes_lock_and_cli_run_refuses_a_locked_session`: engine lock file exists, second engine refuses, close releases, CLI `run` refuses with exit 3 before roles and `--session-id` is exposed), `:338` (`test_session_trace_paths_are_session_scoped`: distinct scoped paths per session id, CLI legacy opt-in, invalid session id refused), `:357` (`test_create_engine_and_worker_refuse_a_locked_session_before_wiring_roles`: `create_engine` and `worker.run_worker` fail fast with `DriverLockError` before `open_role_connections`; invalid session ids refused). Integration: `tests/integration/test_d58_multi_client.py:97` (`test_inv04_seal_tick_guard_prevents_a_lagging_writer_moving_backwards`: seal 5 -> world tick 5; seal 3 and 2 -> stays 5; seal 6/6 -> 6), `:131` (`test_create_engine_session_trace_paths_do_not_collide_and_lock_refuses_second_driver`), `:343` (`test_cli_run_takes_and_releases_the_session_driver_lock`: two consecutive CLI runs on the same session both exit 0 and lock file absent after each).

**Command + output.** Final unit/contract/e2e `1329 passed in 5.20s`; final integration+concurrency `188 passed in 27.84s` (both include all D58 tests above). `tests/unit/test_d37_graph_units.py` and D46 `test_ambient_commits_on_cadence...` (the existing replay no-op pin) are green.

---

## A2 — Read-only fan-out view with cursor; streaming `socius view`

**Claim.** Public read API `TraceView` is exported from `socius_engine.api` (`api/__init__.py:120-127,135-139`) and documented in `API.md:287-324`:
- `TraceCursor(session_id, tick_id)` (`view.py:48-61`, `-1` = start), row key `trace_id == "<session>:tick:<n>"` exposed by `TraceViewPage.row_keys` (`view.py:64-77`).
- `TraceView.read_after(cursor, limit=100)` reads at most `limit` rows with `tick_id > cursor.tick_id` and returns `TraceViewPage(rows, cursor, has_more, inode, reopened)` (`view.py:220-273`). Bounded reads stop before parsing the row past the bound (`view.py:252-255`); `iter_trace_reports(limit=0)` yields nothing (`view.py:131-133`).
- A tick is visible only once its **newline-terminated line is flushed**: a partial trailing line is ignored (`view.py:127-129,238-240`). Reads are synchronous/line-by-line, never a whole-file `read_text`; no tick path awaits a consumer (structural backpressure; the engine has no reader reference), so an absent/slow reader cannot stall a tick.
- `TraceView.world_state()` returns the latest visible `WorldStateSnapshot(tick, graph_version, session_id, trace_id)`; empty trace -> `tick=-1`, `graph_version=0` (`view.py:79-85,275-305`).
- A rewrite (inode change, e.g. real `rewind`) reopens the stream: `_ensure_stream` tracks `(st_dev, st_ino)`, reopens on change, increments `reopen_count`, and `reopened` is per-read (not sticky) (`view.py:186-207,264-272`).
- `socius view` streams: `--from-tick N` is a cursor read (`tick_id >= N`), `--limit M` bounds rows and stops reading; without `--from-tick`, `--limit N` keeps the historical last-N semantics via a streaming ring buffer (`view.py` CLI `cli/commands/view.py:97-129,131-180`). `load_trace`/`render_overview`/`render_tick` stay compatible.

**Where.** `src/socius_engine/api/view.py:43-85,117-147,152-312`; `src/socius_engine/cli/commands/view.py:17-28,85-180`; `src/socius_engine/api/__init__.py:103-150`; `docs/engineering/API.md:287-324`.

**Tests.** `tests/unit/test_d58_multi_client.py:409` (`test_trace_view_cursor_bounded_reads_visibility_and_identical_readers`: bounded pages, cursor/row keys, tuple cursor, session mismatch/limit errors, concurrent readers identical, corrupt row past bound not parsed, partial line invisible then visible after newline), `:468` (`test_trace_view_world_state_snapshot_and_rewrite_reopen`: empty snapshot, values, os.replace inode reopen, `reopened` true once then false, reopen count), `:510` (`test_slow_or_absent_reader_cannot_stall_ticks_and_reads_identical_rows`: ticks complete under `asyncio.wait_for` while readers are absent, two readers catch up identically), `:546` (`test_iter_trace_reports_is_bounded_and_cli_view_streams_from_cursor`: malformed line after bound not parsed, from-tick/limit, `limit=0`, CLI `--from-tick/--limit --json`, tail `--limit --json`, `--tick`). Integration: `tests/integration/test_d58_multi_client.py:298` (`test_real_engine_view_reads_rows_tick_by_tick_and_snapshot`: real engine ticks read by cursor and snapshot), and `:188` also proves a live `TraceView` detects the real `rewind` rewrite (`reopened is True`) while continuing from the cursor. Existing `tests/unit/test_replay_view.py` stays green.

**Command + output.** Final unit/contract/e2e `1329 passed in 5.20s`; final integration+concurrency `188 passed in 27.84s`; pinned `tests/integration/test_d55_interactive_profile.py` + `tests/integration/test_d53_api_parity.py` -> `6 passed in 2.65s`.

---

## A3 — Client command ingress: identity, idempotency, receipts, bounds

**Claim.** `SociusEngine.submit_external_event(..., client_id=None, idempotency_key=None) -> ExternalEventReceipt` (`engine.py:461-586`) keeps old callers byte-compatible when both are omitted; accepted records carry `client_id`/`idempotency_key` (`domain/decision.py:325-330,852-853` in tick engine), and `client_id` enters the canonical event-id payload only when present (`tick_engine.py:816-839`). Deterministic event id / digest exclusion stay as recorded (`external_events` and `ingress_outcomes` are excluded: `decision.py:494-507`).
- Outcomes: `accepted` / `duplicate` / `rejected` / `deferred` with typed `IngressReason` (`domain/decision.py:335-361`); duplicates carry the original event identity when known and never queue a second event (`engine.py:541-559`); invalid blank/oversized/wrong-type client id or key -> `rejected` with `invalid_client_id` / `invalid_idempotency_key` (`engine.py:432-459,506-528`); queue full -> `deferred` with `queue_full`, never silent drop (`engine.py:562-574`).
- Bounded pending host queue: `max_pending_external_events` default `DEFAULT_MAX_PENDING_EXTERNAL_EVENTS = 64`, positive-int validated in `create_engine`/`SociusEngine` (`engine.py:146,295-302,997-1013`). FIFO order is preserved by list append and the tick delivers host rows after adapter rows; per-client FIFO follows from global FIFO. The per-tick receipt evidence journal is also bounded (`DEFAULT_MAX_INGRESS_OUTCOME_JOURNAL = 128`, or `4*max_pending` if larger) with an explicit `TickReport.ingress_outcomes_suppressed` counter (`engine.py:149,338-341,419-425`; `decision.py:400-404`; `tick_engine.py:343-353,675-676`).
- Every receipt is returned synchronously and attached to the next live tick report as `TickReport.ingress_outcomes` (trace evidence); accepted `ExternalEventRecord` rows carry identity/key.
- Idempotency survives reconnect (engine rebuilds the ledger from the existing trace at construction: `engine.py:440-447`) and rewind (ledger rebuilt from the whole saved bundle plus preserved pre-rewind accepted/pending keys: `engine.py:852-858`), so a resubmitted `(client_id, key)` is a `duplicate` and never a second action.

**Where.** `src/socius_engine/api/engine.py:419-586,612-650,698,852-858`; `src/socius_engine/domain/decision.py:325-361,400-404,506-507`; `src/socius_engine/orchestrator/tick_engine.py:343-353,675-676,816-856`; `src/socius_engine/api/__init__.py:138-141`; `docs/engineering/API.md:325-362`.

**Tests.** `tests/unit/test_d58_multi_client.py:593` (`test_submit_external_event_receipts_fifo_bounds_and_recorded_evidence`: rejected invalid id/key, accepted/duplicate/deferred receipts, bounded queue, global/per-client FIFO records, recorded `client_id`/`idempotency_key`, `ingress_outcomes` statuses, canonical event id, duplicate after tick with original `event_id`/`tick_id` and empty next tick evidence), `:691` (`test_ingress_outcome_journal_is_bounded_with_explicit_suppressed_count`: 140 rejections -> 128 journal entries + 12 suppressed, next tick resets), `:712` (`test_old_callers_canonical_event_id_and_digest_unchanged_by_d58`: legacy canonical id exact, null identity fields, `ingress_outcomes` digest-excluded), `:752` (`test_idempotency_survives_reconnect_from_the_trace_file`: new engine on the existing trace returns duplicate with original identity and no second event). Integration: `tests/integration/test_d58_multi_client.py:188` (`test_rewind_restores_bindings_and_duplicate_key_survives_rewind`: accepted key and pending accepted key both duplicate after real rewind; replayed external event not duplicated). Existing D54/D55 ingress pins are green in the suites.

**Command + output.** Final unit/contract/e2e `1329 passed`; final integration+concurrency `188 passed`. Existing pinned tests `tests/unit/test_d54_recorded_ingress.py` and `tests/unit/test_d55_interactive_profile.py` green in the final suite.

---

## A4 — Client identity ≠ agent identity; durable one-to-one bindings

**Claim.** `SociusEngine.bind_client(client_id, agent_id)` / `unbind(client_id)` delegate to `ClientBindingRegistry` (`engine.py:374-388`; `binding.py:71-166`): one client per agent and one agent per client; same-pair re-bind is idempotent; cross conflicts raise typed `ClientBindingError` with codes `client_already_bound` / `agent_already_bound` / `unknown_agent` / `invalid_binding` (`binding.py:26-35,88-118`). `binding_for_client`/`client_for_agent` query; `bindings` is client-sorted. A client with no binding is a spectator (can submit events as `client_id`, holds no binding). `client_id` is only an ingress attribute — there is no API to puppet an agent and no write path bypassing S1 → validator → gatekeeper; integration verifies no `Agent` node exists for the client id.
- Bindings are persisted in the session manifest (`SessionManifest.client_bindings`, `session.py:97-125`; `save_session` passes `client_bindings=self._bindings.bindings`, `engine.py:698`) and validated **before any reset** at `rewind` (`engine.py:757-760`): conflicting duplicate client/agent or dangling unknown-agent bindings raise typed `ClientBindingError` and `reset_world` is never called; a valid rewind restores the saved registry (`engine.py:845-851`).

**Where.** `src/socius_engine/api/binding.py:26-61,71-166`; `src/socius_engine/api/session.py:97-125`; `src/socius_engine/api/engine.py:365-388,698,757-760,845-851`; `docs/engineering/API.md:363-383`.

**Tests.** `tests/unit/test_d58_multi_client.py:784` (`test_bind_client_registry_conflicts_spectator_and_unbind`: bind, idempotent same pair, typed client/agent conflicts, unknown agent, invalid id, spectator holds no binding but submits, unbind frees both), `:828` (`test_save_session_persists_bindings_and_rewind_refuses_bad_bindings_before_reset`: manifest bindings recorded; tampered duplicate-agent, duplicate-client and dangling-agent bundles refused with the right codes before any `reset_world` call). Integration: `tests/integration/test_d58_multi_client.py:188` (`test_rewind_restores_bindings_and_duplicate_key_survives_rewind`: saved binding restored after real rewinding even after unbind; graph has only fixture agents, no client Agent node).

**Command + output.** Final unit/contract/e2e `1329 passed`; final integration+concurrency `188 passed`.

---

## A5 — Default-preserving manifest pair and mock re-stamp

**Claim.** No prompt text, structured hint, schema, repair text, fixture, budget or dispatch changed. The V1 prompt manifest (`--s2`) is byte-identical between baseline `base.json` and implementation `new.json`: both SHA-256 `4cac7b21e525c33e6b9266d4ef64735b85c34997850fc6b495910cae4da72222`; canonical manifest hash `71c0f40a246eae8506becf74122d3e061531e6a9ce2cbe6d1a3f91f6c11fc39a`; `eligibility.json` SHA-256 `baafc88402ccbd779224220bc2c7cb41259f5fe3ebcbcbb2708a7f4cdf681980` reports `changed_hashes: []`, `changed_fields: []`, `pair_required: false`, `verdict: "mock_restamp"` (`activation_count: 2`). No provider pair is claimed or needed.
- Mock summaries re-stamped at implementation commit `9e542c98d0a4a03175ee495e1e3a986d68d148d1` with a clean tree (`dirty=False` on all 30 + 40 rows). Diff against the previous stamp: every moved CSV column / JSON key across all 70 rows is exactly `commit` (d59f8f5 -> 9e542c9) and `wall_s`; no metric value moved. The parser diff confirms: `summary.csv moved ['commit','wall_s']`, `ablations/summary.csv moved ['commit','wall_s']`, same for JSON.

**Where.** `benchmarks/results/external/ab-d58-manifests/base.json`, `new.json`, `eligibility.json`; `benchmarks/results/summary.{csv,json}`; `benchmarks/results/ablations/summary.{csv,json}`.

**Commands + output.**
```text
$ .venv/bin/python tools/prompt_manifest.py manifest --s2 --out benchmarks/results/external/ab-d58-manifests/new.json
$ .venv/bin/python tools/prompt_manifest.py eligibility \
    --base benchmarks/results/external/ab-d58-manifests/base.json \
    --new benchmarks/results/external/ab-d58-manifests/new.json \
    --activation-count 2 --out benchmarks/results/external/ab-d58-manifests/eligibility.json
# eligibility.json: verdict "mock_restamp", hashes_equal true, changed_hashes []
$ sha256sum benchmarks/results/external/ab-d58-manifests/{base,new,eligibility}.json
4cac7b21... base.json
4cac7b21... new.json
baafc884... eligibility.json

# at clean commit 9e542c98 (environment-only Neo4j shim):
$ PYTHONPATH=/private/tmp/d70-shim .venv/bin/socius bench --scenarios demo \
    --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 --out benchmarks/results
bench complete 30 runs → benchmarks/results/summary.csv
$ PYTHONPATH=/private/tmp/d70-shim .venv/bin/socius bench --scenarios demo \
    --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 \
    --ablations activation,batching,grammar --out benchmarks/results/ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv
# parser verification: moved columns/keys = ['commit','wall_s'] only; commits = 9e542c98...; dirty = False
```

---

## A6 — No-regression suites, lint, types, audit, pins

**Claim / commands + output.**
```text
$ .venv/bin/ruff check .
All checks passed!
$ .venv/bin/ruff format --check .
267 files already formatted
$ MYPY_CACHE_DIR=/tmp/d58-mypy .venv/bin/mypy --strict src/socius_engine
Success: no issues found in 96 source files
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1329 passed in 5.20s
$ PYTHONPATH=/private/tmp/d70-shim .venv/bin/python -m pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider
188 passed in 27.84s
$ make audit
audit: 0 fail, 1 warn, 9 info   # WARN = documented DOCX checkout-mtime artefact; main audits 0 fail, 0 warn, 9 info; both bench rows: stamped 9e542c9; only docs/artefacts changed since
$ automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)
```
**Pins kept green:** `tests/unit/test_d55_interactive_profile.py`, `tests/unit/test_d54_recorded_ingress.py`, `tests/unit/test_d53_api_adapters.py`, `tests/unit/test_d53_packaging.py`, `tests/unit/test_replay_view.py`, `tests/unit/test_d57_clock_granularity.py`, `tests/integration/test_d55_interactive_profile.py` + `tests/integration/test_d53_api_parity.py` (individually `6 passed in 2.65s`), `tests/integration/test_d46_ambient.py` (replay seal pin), plus all 1329 + 188 suite tests. The audit WARN was reproduced as absent on `main` (`tools/audit_repo.py` -> `audit: 0 fail, 0 warn, 9 info`), confirming the checkout-mtime artefact.

---

## A7 — Honest reading: what D58 is and is not

**Claim.** D58 ships the **contract + in-process/JSONL/CLI surface** only (D58-D1): no HTTP/WebSocket/SSE server, no new dependency, no authentication beyond in-process trust. It is one enforced writer per session with an advisory lock and honest monotonic tick cursor (`INV-04`), a cursor-based non-blocking read-only view over the authoritative session trace (no filtered projection/private visibility), client ingress with optional `client_id`/`idempotency_key`, typed receipts (accepted/duplicate/rejected/deferred), a bounded host queue and bounded receipt journal, one-client-per-agent bindings persisted/validated in bundles, atomic per-file session bundle writes, and reconnect/rewind duplicate safety. What it is **not**: no D7 conversation threads (not needed; dialogue is already `:Event`), no D59 participant mode/possession/private speech visibility, no D60 geometry, no collaborative multi-user write authority or per-client permissions, no partial replay from a cursor (rewind remains full validated replay from 0), `socius replay --into-session` remains refused (existing `tests/unit/test_d37_cli.py:190` green), no default profile or digest change. `API.md:239-399` records this explicitly.

---

## A8 — Scope boundary

**Claim.** Diff vs `main` is confined to the gate's `ImplementerWrite` paths: `src/socius_engine/{api,cli,domain,graph,orchestrator}`, `tests/unit|integration` D58 tests, `docs/engineering/{API.md,AUDIT_ANSWERS.md}`, and `benchmarks/results/{summary.*,ablations/summary.*,external/ab-d58-manifests/*}`. No `TASKS.md`/`BACKLOG.md`/`AUDIT_REPORT.md`/`TECH_DEBT.md`/`README.md`/`world/**`/DOCX/tools/automation/Makefile edit; no new dependency in `pyproject.toml` (D53 packaging pin `fastapi`/`uvicorn` absent stays green). No D59/D60/parked scope. **Command/output:** `automation/workflow/check-role-scope.sh implementer main` -> `check-role-scope: OK (implementer, base=main)`.

---

## A9 — Digest / back-compat

**Claim.** Old callers (no `client_id`/`idempotency_key`) keep the exact canonical event-id payload and deterministic digests: `test_old_callers_canonical_event_id_and_digest_unchanged_by_d58` (`tests/unit/test_d58_multi_client.py:712`) recomputes the legacy canonical hash and pins `ingress_outcomes` digest exclusion; the existing D54 digest pin `test_existing_tick_digest_is_unchanged` (in the green D54 file) still passes; all D53/D55/D56/D57 mock parity/digest pins stay green; manifest pair is identical (A5). What moved and why: `TickReport` gained additive, digest-excluded `ingress_outcomes` / `ingress_outcomes_suppressed`; `ExternalEventRecord` gained additive nullable `client_id`/`idempotency_key` (None for legacy adapter/old host rows — trace JSONL may carry the null fields, excluded from the digest with all `external_events`); `create_engine`'s default trace path is now session-scoped (JSONL row format unchanged; CLI default `--out` layout preserved); `save_session` manifest gains `client_bindings` (default empty) and writes per-file atomically; no prompt/schema/fixture/budget changed.

---

## A10 — Tech-debt observations (not fixed in gate)

- `orchestrator/event_queue.py` `EventQueue._seen` still grows unbounded (pre-existing hazard noted in the gate survey).
- `cli/commands/replay.py` `replay_trace` still reads the whole trace text; D58 only streamed `view`/`TraceView` (`replay` remains digest verification, not a cursor reader).
- `save_session` guarantees **per-file** temp+fsync+rename atomicity and replaces the manifest last, but not a whole-bundle snapshot; a concurrent multi-file reader should use `read_session_bundle` validation. (Documented in `API.md:384-394`.)
- `TraceView.world_state()` streams the trace to the last row (O(n) time, O(1) memory); no offset index yet.
- Driver lock uses `O_CREAT|O_EXCL` + PID liveness rather than an OS `flock`; two processes racing a stale takeover rely on the bounded retry and token check (local in-process trust model).
- Pending host submissions accepted but not yet ticked live only in the bounded in-memory queue (not durable across process crash); accepted-and-ticked keys are durable via trace/bundle. A fresh engine on an existing trace rebuilds the idempotency ledger but still starts from `next_tick=0` (host must reset/seed or continue deliberately).
- Rewind unlinks+recreates the trace; an open `TraceView` detects the inode change on POSIX (tested), while on Windows an open reader handle could make unlink fail — a temp+`os.replace` trace swap or an explicit stream-generation token would harden that.
- Worker default trace path moved to the session-scoped `worker:<seed>` path (documented); no pinned test referenced it.
- `benchmarks/results/*/summary.csv` keeps the pre-existing CRLF line endings (TD-109); the re-stamp did not alter them (only `commit`/`wall_s` moved).
- `socius view --limit` without `--from-tick` preserves last-N tail semantics via a streaming ring; with `--from-tick` it is a bounded cursor read. If a future frontend wants both in one flag, an explicit `--tail N` would remove the dual meaning.

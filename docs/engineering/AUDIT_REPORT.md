# AUDIT_REPORT

Gate: D58
Commit: d2e21470da1dd5dd468814735f0f8bed6d9505ea
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 122 — independent **feature audit of D58** on `feature/d58-multi-client`
> (multi-client frontends: fan-out, ingress, sessions; integration roadmap #6, promotes D9).
> Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D58`, `Lifecycle: feature`,
> `Worktree: .worktrees/d58-multi-client`, `Branch: feature/d58-multi-client`), resolved with
> `automation/workflow/gate-root.sh --status`. All evidence was read from the recorded worktree;
> `main`'s older `AUDIT_REPORT.md` was not used. `TASKS.md` records no waiver for this gate.
>
> Audited HEAD `d2e21470da1dd5dd468814735f0f8bed6d9505ea` (3 commits: implementation
> `9e542c98d0a4a03175ee495e1e3a986d68d148d1`, mock re-stamp/evidence `0546de1`, evidence
> correction `d2e2147`). `main` is `d0f4becc88dba7d8e1424989277e4ac987e97b73`, the merge-base and
> an ancestor of HEAD. Read-only audit: only this report was written and committed; no source,
> tests, benchmarks, world, automation, tools, Makefile, DOCX, thesis, README, TASKS, BACKLOG,
> TECH_DEBT, AUDIT_ANSWERS or CLEANUP_ANSWERS was edited; nothing was merged or pushed.

---

## Verdict
PASS

D58 meets its contract: one enforced writer per session (in-process guard + advisory lock file,
session-scoped trace paths, honest monotonic `INV-04`), a bounded non-blocking cursor read view
and streaming `socius view`, client ingress with identity/idempotency/typed receipts/bounded queue,
one-client-per-agent bindings persisted and validated before rewind, atomic session-bundle writes,
and duplicate-safe reconnect/rewind. Default prompts are unchanged (identical manifest pair →
`mock_restamp`), mock summaries were re-stamped at the implementation commit with only
`commit`/`wall_s` moved, and lint, strict mypy, unit/contract/e2e, integration/concurrency and
`make audit` are green from the worktree. No out-of-scope or parked work was implemented.

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d58-multi-client` (matches `TASKS.md`) |
| Branch | `feature/d58-multi-client` (matches `TASKS.md`) |
| Audited HEAD | `d2e21470da1dd5dd468814735f0f8bed6d9505ea` |
| Implementation commit | `9e542c98d0a4a03175ee495e1e3a986d68d148d1` |
| `main` | `d0f4becc88dba7d8e1424989277e4ac987e97b73` (merge-base and ancestor of HEAD) |
| Worktree state | clean (`git status --short` empty) before writing this report |

```text
$ automation/workflow/gate-root.sh --status
Gate: D58
Lifecycle: feature
Branch: feature/d58-multi-client
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d58-multi-client
HEAD: d2e2147
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d58-multi-client (write AUDIT_ANSWERS/AUDIT_REPORT/CLEANUP_ANSWERS/TECH_DEBT here)
```

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| **Contract / worktree resolution** | PASS | `gate-root.sh --status` → `Gate: D58`, `Lifecycle: feature`, `Branch: feature/d58-multi-client`, recorded worktree, `HEAD: d2e2147`, `Contains main: yes`, `Clean: yes`. Not `Worktree: none`, not `Lifecycle: merged`. `git merge-base main HEAD` = `d0f4becc…` = `main`. |
| **D58-T1 one writer: driver lock** | PASS | `DriverLock` has an in-process token registry guarded by `threading.Lock` (no await) and an `O_CREAT\|O_EXCL` advisory `<trace>.lock` with `{pid, host, session_id, token, created_at}` (`src/socius_engine/api/driver_lock.py:52,58,112,144,162,219`). Stale rule documented at `driver_lock.py:1-29` and `API.md`: live PID never stale, same-host dead PID reclaimed, malformed lock stale only after 300 s, other-host held; release verifies token. `SociusEngine.__init__` takes it (`engine.py:295-312`), `create_engine` takes it **before** `open_role_connections` (`engine.py:1053-1068`) so `worker`/`run_reference_host_loop` inherit it, and `socius run` acquires before wiring roles (`cli/commands/run.py:121`) releasing in `finally` (`run.py:203-213`); `close()` releases idempotently (`engine.py:926-946`). Tests: `test_driver_lock_in_process_contention_release_and_context_manager` (`tests/unit/test_d58_multi_client.py:167`), `test_driver_lock_file_contention_and_stale_recovery` (`:194`), `test_driver_lock_real_second_process_contention` (`:242`), `test_socius_engine_takes_lock_and_cli_run_refuses_a_locked_session` (`:285`), `test_create_engine_and_worker_refuse_a_locked_session_before_wiring_roles` (`:357`), integration `test_create_engine_session_trace_paths_do_not_collide_and_lock_refuses_second_driver` (`tests/integration/test_d58_multi_client.py:131`) and `test_cli_run_takes_and_releases_the_session_driver_lock` (`:343`). The real-subprocess test and CLI exit-3 test fail if the lock is removed; the role-wiring guards fail if the lock is taken too late. |
| **D58-T1 session-scoped trace paths** | PASS | `validate_session_id` and `session_trace_path` produce `<base>/<scenario>-<seed>/sessions/<slug>-<sha256[:8]>/trace.jsonl` (`src/socius_engine/api/session.py:235,246`), and `create_engine`'s default path uses it (`engine.py:1030-1039`). CLI custom `--session-id` uses the scoped path; only the historical default `run:<seed>` opts into the legacy `<out>/<scenario>-<seed>/trace.jsonl` layout (`run.py:111-121`, `session.py:262-266`), preserving documented CLI/Makefile paths. JSONL row format unchanged. Tests: `test_session_trace_paths_are_session_scoped` (`tests/unit/test_d58_multi_client.py:338`) and integration `:131` verify distinct paths for distinct sessions on the same scenario+seed and no lock/file collision. |
| **D58-T1 `INV-04` honesty** | PASS | `L5_seal_tick.cypher:4` now guards `WHERE w.tick <= $tick` (returning `count(w)`), so a lagging/replayed seal matches nothing and cannot move the world tick backwards; `writer._seal` runs the guarded template (`src/socius_engine/graph/writer.py:147-150`). `domain/invariants.py:43-50` states the exact monotonic-cursor invariant and C4's entity-tick bound, so claim and code agree. Integration test `test_inv04_seal_tick_guard_prevents_a_lagging_writer_moving_backwards` (`tests/integration/test_d58_multi_client.py:97`) seals 5, then 3 and 2 and proves the tick stays 5, then advances on 6; it fails against the old bare `SET w.tick = $tick`. Existing D46 replay no-op pin stays green. |
| **D58-T2 read-only fan-out view** | PASS | Public `TraceCursor`, `TraceView`, `TraceViewPage`, `WorldStateSnapshot`, `TraceViewError` exported from `socius_engine.api` (`api/__init__.py:120-145`) and documented in `API.md:287-324`. `TraceCursor(session_id, tick_id)` with `-1` start, row key `trace_id` via `TraceViewPage.row_keys` (`view.py:48-77`); `read_after(cursor, limit)` returns only `tick_id > cursor.tick_id`, stops before parsing the row past `limit`, ignores a partial trailing line, validates session/limit, and returns `reopened` on `(st_dev, st_ino)` change (`view.py:117-147,220-273`); `world_state()` returns latest visible `(tick, graph_version)` or `(-1, 0)` (`view.py:275-305`). No reader is referenced by the tick path; `TraceWriter.write` flushes each newline-terminated line (`telemetry/tracing.py:28-34`). Tests: `test_trace_view_cursor_bounded_reads_visibility_and_identical_readers` (`tests/unit/test_d58_multi_client.py:409`), `test_trace_view_world_state_snapshot_and_rewrite_reopen` (`:468`), `test_slow_or_absent_reader_cannot_stall_ticks_and_reads_identical_rows` (`:510`), integration `test_real_engine_view_reads_rows_tick_by_tick_and_snapshot` (`tests/integration/test_d58_multi_client.py:298`); the integration rewind test (`:188`) also proves live `TraceView.reopened` on the real unlink/recreate rewind. |
| **D58-T2 streaming `socius view`** | PASS | `socius view` now uses `iter_trace_reports` (line-by-line, bounded) `--from-tick` / `--limit` cursor reads, bounded streaming tail ring buffer for historical last-N semantics, and early stop at `--tick` (`src/socius_engine/cli/commands/view.py:97-180`); `load_trace` also streams. Test `test_iter_trace_reports_is_bounded_and_cli_view_streams_from_cursor` (`tests/unit/test_d58_multi_client.py:546`) proves a malformed line past the bound is not parsed, `--from-tick/--limit`, `--limit 0`, tail, and `--tick`. Existing `tests/unit/test_replay_view.py` stays green in the full suite. |
| **D58-T3 ingress identity/idempotency/receipts** | PASS | `submit_external_event(..., client_id=None, idempotency_key=None) -> ExternalEventReceipt` (`engine.py:461-586`); omitted identity keeps legacy behaviour and canonical event-id payload byte-identical (`tick_engine.py:815-856` adds `client_id` to canonical fields only when present). Typed `ExternalEventReceipt`/`IngressReason` (`domain/decision.py:335-361`); outcomes accepted/duplicate/rejected/deferred with reasons `duplicate_idempotency_key`, `queue_full`, `invalid_client_id`, `invalid_idempotency_key`. Duplicates return the original event id/tick when known and queue no second event; pending queue bounded by `max_pending_external_events` default 64 (`engine.py:146,295-302`); per-client FIFO follows global submission FIFO. Receipts attach to the next tick's `TickReport.ingress_outcomes` with explicit bounded-journal suppression count (`decision.py:400-404`, `tick_engine.py:343-353,672-676`). Accepted `ExternalEventRecord` rows carry `client_id`/`idempotency_key`; ingress evidence fields are digest-excluded (`decision.py:494-507`). Idempotency rebuilds from the existing trace on construction (`engine.py:440-447`) and from the saved bundle plus pre-rewind ledger on rewind (`engine.py:852-858`). Tests: `test_submit_external_event_receipts_fifo_bounds_and_recorded_evidence` (`tests/unit/test_d58_multi_client.py:593`), `test_ingress_outcome_journal_is_bounded_with_explicit_suppressed_count` (`:691`), `test_old_callers_canonical_event_id_and_digest_unchanged_by_d58` (`:712`), `test_idempotency_survives_reconnect_from_the_trace_file` (`:752`), integration `test_rewind_restores_bindings_and_duplicate_key_survives_rewind` (`tests/integration/test_d58_multi_client.py:188`). Existing D54/D55 ingress and digest pins pass in the full suite. |
| **D58-T4 client identity ≠ agent identity; bindings** | PASS | `ClientBindingRegistry` enforces one client per agent and one agent per client, same-pair idempotent re-bind, typed `ClientBindingError` codes `client_already_bound`/`agent_already_bound`/`unknown_agent`/`invalid_binding` (`src/socius_engine/api/binding.py:26-61,71-166`); `SociusEngine` exposes `bind_client`/`unbind`/`binding_for_client`/`client_for_agent`/`bindings` (`engine.py:374-403`). A spectator holds no binding but may submit as `client_id`; `client_id` is never an `Agent` and no API puppets an agent (ingress remains the D54 observation row through S1 → validator → gatekeeper). Bindings persist in `SessionManifest.client_bindings` (`session.py:97-125`, `engine.py:698`) and are validated **before any reset** at rewind (`engine.py:757-760` using `validate_client_bindings` `binding.py:155-165`). Tests: `test_bind_client_registry_conflicts_spectator_and_unbind` (`tests/unit/test_d58_multi_client.py:784`), `test_save_session_persists_bindings_and_rewind_refuses_bad_bindings_before_reset` (`:828`, monkeypatched `reset_world` proves never called for conflicting/dangling bundles), integration `:188` restores bindings on real rewind and asserts the graph contains only fixture agents. |
| **D58-T6 / D6 atomic bundles and recovery** | PASS | `write_session_bundle` replaces every file via same-directory temp file + `flush` + `fsync` + `os.replace`, manifest last, cleaning temp files on failure (`src/socius_engine/api/session.py:272-348`); manifest continues to carry `last_tick`. Reconnect = cursor resume; rewind remains full validated replay from 0; `socius replay --into-session` remains refused (existing test green). Test `test_write_session_bundle_is_atomic_and_leaves_no_partial_or_temp_files` (`tests/unit/test_d58_multi_client.py:884`) simulates a rename crash and proves untouched files/no partial/no temp, plus exact replace order `trace, decisions, external, manifest`. Integration `:188` proves duplicate keys survive rewind for both ticked and pending accepted keys. |
| **D58-T5 manifest pair and re-stamp** | PASS | `sha256sum benchmarks/results/external/ab-d58-manifests/*.json` → `base.json` and `new.json` both `4cac7b21e525c33e6b9266d4ef64735b85c34997850fc6b495910cae4da72222`; `eligibility.json` `baafc884…` reports `verdict: mock_restamp`, `pair_required: false`, `changed_hashes: []`, `changed_fields: []`, `activation_count: 2`. Independent CSV/JSON comparison of `main` vs HEAD: both `summary` (30 rows) and `ablations/summary` (40 rows) moved only `['commit', 'wall_s']`; all rows `commit = 9e542c98d0a4a03175ee495e1e3a986d68d148d1`, `dirty = False`. No prompt/schema/fixture/budget/dispatch change. |
| **Tests (unit/contract/e2e)** | PASS | `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` → `1329 passed in 5.10s` (rc=0). Includes all 17 D58 unit tests and the pinned D54/D55/D53/replay/D57/D46 suites. |
| **Tests (integration/concurrency)** | PASS | `PYTHONPATH=/private/tmp/d70-shim .venv/bin/python -m pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider` → `188 passed in 25.68s` (rc=0). The shim is environment-only (points the existing testcontainers fixture at the allowed loopback Neo4j `bolt://127.0.0.1:7688`); no repo file depends on it. Includes all 5 D58 integration tests, the D46 replay-seal pin and the D53 API parity pins. |
| **Lint / format / typecheck** | PASS | `make lint` → `All checks passed!` and `267 files already formatted` (rc=0). `make typecheck` → `Success: no issues found in 96 source files` (rc=0). |
| **Audit** | PASS | `make audit` from the worktree → `audit: 0 fail, 1 warn, 9 info` (rc=0). WARN is the documented DOCX checkout-mtime artefact; the same `tools/audit_repo.py` on `main` reports `0 fail, 0 warn, 9 info`. Both bench rows report stamped `9e542c98…` with `only docs/artefacts changed since`, consistent with the verified re-stamp. |
| **Scope boundary** | PASS | `git diff --name-status main...HEAD` → 26 files confined to `src/socius_engine/{api,cli,domain,graph,orchestrator}`, `tests/{unit,integration}/test_d58_multi_client.py`, `docs/engineering/{API.md,AUDIT_ANSWERS.md}`, and `benchmarks/results/{summary.*,ablations/summary.*,external/ab-d58-manifests/*}`. No `TASKS.md`, `BACKLOG.md`, `README.md`, `TECH_DEBT.md`, `AUDIT_REPORT.md`, `world/**`, `tools/**`, `automation/**`, `Makefile`, DOCX or thesis change; no new dependency (`pyproject.toml` untouched, `test_d53_packaging.py:149` green). `automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)`. No D59/D60/parked item implemented early. |
| **Honest reading / out of scope** | PASS | `API.md:239-399` records the shipped in-process Python API + append-only JSONL + CLI surface and explicitly excludes HTTP/WebSocket/SSE, new dependencies, D7 threads, D59 participant/private visibility, collaborative multi-user write authority/per-client permissions, D60 geometry, auth beyond in-process trust, partial replay from cursor and `replay --into-session`. `D7` is not needed (dialogue is already an `:Event`); no default profile/digest changed. |

### Notes (non-blocking)

- `git diff --check main...HEAD` flags trailing whitespace in the re-stamped benchmark CSV rows because the
  committed summaries keep their pre-existing CRLF line endings (already recorded as TD-109 in
  `TECH_DEBT.md` and D58 A10); the re-stamp did not introduce a new format change and no metric moved.
- The implementer left tech-debt observations in A10 (unbounded `EventQueue._seen`, full-text `replay`
  trace read, per-file rather than whole-bundle snapshot atomicity, O(n) `world_state`, pending
  queue durability, Windows rewind/unlink hardening, CRLF summaries, dual `--limit` meaning). They
  are documented, in-gate scope was not expanded to fix them, and they do not block D58.

## Blockers

None.

## Required remediation for this gate

None. D58 is ready for merge. (The architect owns the merge record and README milestone row; this
audit committed only `docs/engineering/AUDIT_REPORT.md` on `feature/d58-multi-client` and did not
merge or push.)

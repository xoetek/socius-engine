# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D58
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d58
Branch: chore/d58
Branch base: acda716 (D58 merge 644654f + merge record acda716)
Cleanup commit: 3d4bdc049bec02faa762a0c2f65ef6d5eb0428a5
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D58** (after the Round-122 feature PASS at `d2e2147`, implementation
`9e542c9` + mock re-stamp `0546de1` + evidence `d2e2147`, branch tip `9008f64`, merge `644654f`).
Worktree `.worktrees/chore-d58`, branch `chore/d58`, based on current `main` (`acda716`, which
carries the D58 merge record and opens cleanup-D58). `bash automation/workflow/gate-root.sh --status`
reports `Gate: D58`, `Lifecycle: cleanup`, `Branch: chore/d58`,
`Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d58`, `Contains main: yes`;
`git merge main` reports `Already up to date.`

The merged D58 diff (`644654f^1..644654f^2`, feature audited Round-122 PASS at `d2e2147`) implements
the multi-client frontend surface:

- T1/D2 one writer: `DriverLock` (in-process registry + `O_CREAT|O_EXCL` advisory lock file with
  documented stale rule), session-scoped trace paths (`session_trace_path`, legacy default kept for
  `socius run`), honest `INV-04` tick-cursor guard in `L5_seal_tick.cypher`.
- T2/D3 read-only fan-out: `TraceView`/`TraceCursor`/`TraceViewPage`/`WorldStateSnapshot` and
  bounded `iter_trace_reports`; streaming `socius view --from-tick/--limit` and `--tick`.
- T3/D4 ingress: optional `client_id`/`idempotency_key` on `submit_external_event`, typed
  `ExternalEventReceipt`/`IngressReason` outcomes, bounded pending queue and outcome journal,
  per-client FIFO, duplicate-safe across trace reconnect and rewind; old callers' canonical
  payload/digests unchanged.
- T4/D5 identity/binding: `ClientBindingRegistry` one-client-per-agent / one-agent-per-client,
  spectator unbound, bindings persisted in the session manifest and validated before rewind reset.
- T6/D6 recovery: per-file atomic session-bundle writes (manifest last), cursor reconnect,
  validated full replay.
- T5 evidence: identical default manifest pair (`mock_restamp`) and mock summary re-stamp moving
  only `commit`/`wall_s`, new D58 unit/integration tests and `docs/engineering/API.md`.

## Clarification / architect decisions

The cleaner attempted the required blocking approval-queue request before any source or test edit:

```bash
node automation/workflow/approvals.mjs request --role cleaner --gate cleanup-D58 --id C-1 \
  --blocking --question "TD-110: api/engine.py duplicates max_pending_external_events positive-int
  validation in SociusEngine.__init__ ... Keep as intentional two-layer hardening or refactor to
  one helper?" --options "keep,refactor,defer" --default "defer"
```

The sandbox denied the write to `.runtime/approvals/cleanup-D58.jsonl` (`EPERM`, the same constraint
recorded for cleanup-D37/D47/D53/D54/D55/D56/D57); the intended requests for the remaining
candidates could not be recorded. `node automation/workflow/approvals.mjs pending` reports no
pending approvals for D58. **No answer is recorded**, so per cleaner policy **no source, test,
benchmark or harness deletion/refactor was applied**. Every new candidate stays `candidate` in
`TECH_DEBT.md`.

| Candidate | Question intended for the architect | Decision | Rationale |
|---|---|---|---|
| TD-110 `api/engine.py:298-303,1036-1041` | keep/refactor/defer: duplicate `max_pending_external_events` validation | **candidate — not refactored** | Same two-layer validation class as TD-094; a shared helper is a source refactor. |
| TD-111 `api/view.py:256-262` | delete/keep/defer: second session check in `read_after` unreachable after `_check_session` | **candidate — not deleted** | Source edit needs an explicit decision; harmless defence-in-depth otherwise. |
| TD-112 `api/{binding,view,driver_lock}.py` | keep/trim/defer: unreferenced public convenience surfaces (`__len__`, `TraceView.path`/`session_id`, `DriverLock.trace_path`/`session_id`) | **candidate — not removed** | Removing public attributes is an API change. |
| TD-113 `cli/commands/view.py:65-83,97-123` | keep/consolidate/defer: legacy `render_overview` now production-uncalled and duplicated by `_render_overview_stream` | **candidate — not consolidated** | Test-pinned public compatibility helper; refactor needs approval. |
| TD-114 `api/driver_lock.py:112-141` | keep/refactor/defer: repeated stale-mtime block in `_lock_is_stale` | **candidate — not refactored** | Behaviour-preserving private-helper extraction, but source edit needs approval. |
| TD-115 `orchestrator/event_queue.py:21,29-34` | fix/keep/defer: unbounded `EventQueue._seen` (audit A10 #1) | **candidate — not changed** | Eviction/window semantics are behavioural. |
| TD-116 `cli/commands/replay.py:23-60` | stream/keep/defer: `replay_trace` whole-file read (audit A10 #2) | **candidate — not changed** | Changes parse/error semantics; belongs to a code gate. |
| TD-117 `api/session.py:272-291,303-352` | harden/keep/defer: per-file not whole-bundle atomicity (audit A10 #3) | **candidate — not changed** | Bundle-level snapshot/versioning is behavioural/format work. |
| TD-118 `api/view.py:275-305` | cache/keep/defer: O(n) `world_state()` scan (audit A10 #4) | **candidate — not changed** | Stateful view cache is a behavioural change. |
| TD-119 `api/driver_lock.py:144-232` | flock/keep/defer: `O_CREAT|O_EXCL` + PID stale race (audit A10 #5) | **candidate — not changed** | Lock-mechanism/platform change is a code gate. |
| TD-120 `api/engine.py:335-344,516-592` | persist/keep/defer: pending ingress not crash-durable; fresh engine starts `next_tick=0` (audit A10 #6) | **candidate — not changed** | Durability/resume semantics are behavioural/API work. |
| TD-121 `api/engine.py:850-864`, `api/view.py:181-207` | harden/keep/defer: rewind unlink vs Windows open reader (audit A10 #7) | **candidate — not changed** | Platform behaviour change outside docs-only cleanup. |
| TD-122 `api/engine.py:1042-1050`, `api/worker.py:1-10` | pin/keep/defer: worker session-scoped default path has no regression test (audit A10 #8) | **candidate — not changed** | Test addition belongs to a test/code gate. |
| TD-123 `cli/commands/view.py:130-181` | rename/keep/defer: dual `--limit` meaning (tail vs cursor) (audit A10 #9) | **candidate — not changed** | User-facing CLI semantics change; pinned by tests. |

All prior decisions for existing candidates stand; D58 did not provide new approval to change them.

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-110..TD-123 (`candidate` rows); refreshed D58-shifted
  line references for TD-005, TD-035, TD-038, TD-040, TD-047, TD-048, TD-051, TD-052, TD-054,
  TD-059, TD-060, TD-061, TD-062, TD-072, TD-074, TD-081, TD-083, TD-089, TD-090, TD-092, TD-093,
  TD-094, TD-095, TD-103, TD-106 and TD-107; appended the cleanup-D58 review section.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D57 handoff with this cleanup-D58
  review and READY evidence.
- **No source, test, benchmark, harness, generated artefact, scenario fixture, thesis/DOCX, contract
  (`TASKS.md`, `BACKLOG.md`), `README.md` or audit file changed.** The cleanup delta is
  register/evidence-only.

## Why safe

The cleanup delta is documentation-only: it changes no Python statement, runtime behaviour, test
expectation, schema, public API, dependency, Cypher query, scenario fixture or benchmark artefact.
`tools/audit_repo.py` reports both bench rows at
`INFO bench stamped 9e542c98d0a4a03175ee495e1e3a986d68d148d1; only docs/artefacts changed since`
(mock stamp stays valid; no re-stamp or waiver). TD-110..TD-123 are recorded without touching code;
the D58 tests continue to pin the driver lock, cursor read view, ingress receipts/idempotency/bounds,
binding registry and rewind refusal, atomic bundles, old-caller digest compatibility and the
`INV-04` guard. `docs/engineering/TASKS.md`, `BACKLOG.md`, `AUDIT_ANSWERS.md` and `AUDIT_REPORT.md`
were not edited by the cleaner.

## Tests / audit

Run in `.worktrees/chore-d58` on the cleanup tree. `.venv/bin` provides Python 3.11, ruff and mypy.

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D58`, `Lifecycle: cleanup`, `Branch: chore/d58`, worktree matches, `Contains main: yes` |
| `git merge main` | `Already up to date.` (`rc=0`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `267 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d58-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 96 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1329 passed in 5.12s` (`rc=0`) |
| `make audit` (`tools/audit_repo.py`) | `audit: 0 fail, 1 warn, 9 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped 9e542c98d0a4a03175ee495e1e3a986d68d148d1; only docs/artefacts changed since ...` |
| `git diff --check` | clean (`rc=0`) |

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the sandbox/dev
environment exports provider keys and `tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key`
otherwise fails only on that env artefact. `vulture`, `deptry` and `pip-audit` are not installed in
`.venv` and the sandbox blocks pypi (same as cleanup-D53..D57), so they were not run; `rg` plus AST
unused-import/local/symbol inspection found no dead imports or unused new test helpers in D58 and
identified the dormant public surfaces recorded as TD-112. No Python statement changed relative to
the audited D58 tree, so integration and concurrency were not re-run; the Round-122 feature audit
ran the same tree's integration+concurrency suite green (`188 passed`) and CI remains verifier.

## Remaining candidates

- New in cleanup-D58: TD-110 duplicate `max_pending_external_events` validation; TD-111 redundant
  `read_after` session guard; TD-112 unreferenced D58 convenience surfaces; TD-113 legacy
  `render_overview` duplication; TD-114 repeated stale-mtime block; TD-115 `EventQueue._seen`
  unbounded; TD-116 whole-file `replay_trace`; TD-117 per-file-only bundle atomicity; TD-118 O(n)
  `world_state`; TD-119 `DriverLock` stale-takeover race; TD-120 pending-ingress durability/restart
  cursor; TD-121 Windows rewind/unlink hazard; TD-122 unpinned worker trace-path relocation; TD-123
  dual `view --limit` meaning (all `candidate`, queue write denied `EPERM`).
- Existing candidates unchanged: TD-008, TD-014, TD-015, TD-022, TD-030, TD-031, TD-032, TD-033,
  TD-034, TD-036, TD-037, TD-038, TD-040, TD-041, TD-042, TD-043, TD-044, TD-045, TD-046, TD-047,
  TD-048, TD-049, TD-050, TD-051, TD-052, TD-053, TD-054, TD-056, TD-057, TD-058, TD-059, TD-060,
  TD-061, TD-062, TD-063, TD-064, TD-065, TD-066, TD-067, TD-068, TD-069, TD-070, TD-071, TD-072,
  TD-073, TD-074, TD-075, TD-076, TD-077, TD-078, TD-079, TD-080, TD-081, TD-082, TD-083, TD-084,
  TD-085, TD-086, TD-087, TD-088, TD-089, TD-090, TD-091, TD-092, TD-093, TD-094, TD-095, TD-096,
  TD-097, TD-098, TD-099, TD-100, TD-101, TD-102, TD-103, TD-104, TD-105, TD-106, TD-107, TD-108,
  TD-109.
- TD-010 remains the documented DOCX checkout-mtime check-design WARN (not a repo finding).

## Handoff

CLEANUP READY — commit 3d4bdc049bec02faa762a0c2f65ef6d5eb0428a5 (evidence SHA recorded in the follow-up commit); audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.

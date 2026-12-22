# AUDIT_REPORT

Gate: D54
Commit: 177d9fa97eefa4be842ad6270eb99151ae62b116
Verdict: FAIL
Ready for merge: no
Waiver: none

> Round 110 — independent feature audit of **D54** (integration roadmap #2: recorded external
> ingress, typed adapter failures, tick budget; rider P3-slice conformance kit) on
> `feature/d54-recorded-ingress`. Contract read from `main` (`docs/engineering/TASKS.md`:
> `Gate: D54`, `Worktree: .worktrees/d54-recorded-ingress`, `Branch:
> feature/d54-recorded-ingress`, `Lifecycle: feature`), resolved with
> `automation/workflow/gate-root.sh --status`. All evidence was read and every test/audit command
> was run from the recorded worktree; `main`'s older `AUDIT_REPORT.md` was not audited. No waiver
> is recorded for D54.
>
> Audited branch tip `177d9fa97eefa4be842ad6270eb99151ae62b116` (implementation commit
> `10367e142d0439fda3846ce592e473ed7724248b` + evidence/re-stamp commit `177d9fa97`). `main` is
> `f1a0815607666d7ff0af28e7d66788db844eed9f` and is an ancestor of HEAD. Read-only audit: only
> this report was written and committed; no source, tests, benchmarks, world, automation, tools,
> Makefile, DOCX, README, TASKS, BACKLOG, TECH_DEBT, CLEANUP_ANSWERS or AUDIT_ANSWERS was edited;
> nothing was merged or pushed.

---

## Verdict
FAIL

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d54-recorded-ingress` (matches `TASKS.md`) |
| Branch | `feature/d54-recorded-ingress` (matches `TASKS.md`) |
| Audited HEAD | `177d9fa97eefa4be842ad6270eb99151ae62b116` |
| Implementation commit | `10367e142d0439fda3846ce592e473ed7724248b` |
| `main` | `f1a0815607666d7ff0af28e7d66788db844eed9f`; `git merge-base --is-ancestor main HEAD` `rc=0` |
| Worktree state | clean before audit (`git status --porcelain` empty) |

```text
$ automation/workflow/gate-root.sh --status
Gate: D54
Lifecycle: feature
Branch: feature/d54-recorded-ingress
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d54-recorded-ingress
HEAD: 177d9fa
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d54-recorded-ingress (write AUDIT_ANSWERS/AUDIT_REPORT/CLEANUP_ANSWERS/TECH_DEBT here)
```

Branch diff `git diff --name-status main...HEAD` (22 files):

```text
M benchmarks/harness/metrics.py
M benchmarks/results/ablations/summary.csv
M benchmarks/results/ablations/summary.json
A benchmarks/results/external/ab-d54-manifests/base.json
A benchmarks/results/external/ab-d54-manifests/eligibility.json
A benchmarks/results/external/ab-d54-manifests/new.json
M benchmarks/results/summary.csv
M benchmarks/results/summary.json
M docs/engineering/API.md
M docs/engineering/AUDIT_ANSWERS.md
M src/socius_engine/api/__init__.py
M src/socius_engine/api/engine.py
M src/socius_engine/domain/__init__.py
M src/socius_engine/domain/decision.py
M src/socius_engine/orchestrator/tick_engine.py
A src/socius_engine/testing/__init__.py
A src/socius_engine/testing/conformance.py
A src/socius_engine/testing/quickstart.py
A src/socius_engine/testing/skeleton.py
M tests/contract/test_adapter_contract.py
A tests/unit/test_d54_recorded_ingress.py
A tests/unit/test_d54_testing_kit.py
```

`bash automation/workflow/check-role-scope.sh implementer main` →
`check-role-scope: OK (implementer, base=main)`. No `TASKS.md`, `BACKLOG.md`, `README.md`,
`docs/thesis/**`, DOCX, `world/**`, `automation/**`, `tools/**` or `Makefile` change; no prompt/schema
change.

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| **Contract / worktree resolution** | PASS | `automation/workflow/gate-root.sh --status` → `Gate: D54`, `Lifecycle: feature`, `Branch: feature/d54-recorded-ingress`, recorded worktree, `Contains main: yes`, `Clean: yes`. `main` = `f1a0815`, HEAD = `177d9fa`, `git merge-base --is-ancestor main HEAD` `rc=0`. No waiver. |
| **A1 recorded ingress fields + deterministic id/occurred_at** | PASS | `src/socius_engine/domain/decision.py:304-319` (`ExternalEventRecord`), `:354` (`TickReport.external_events`); `src/socius_engine/orchestrator/tick_engine.py:100-118` (epoch, `_external_payload`), `:594-648` (canonical payload, `deterministic_uuid`, tick-derived `occurred_at`, bounded/redacted excerpt with raw sha/bytes/truncated), `:560-592` (ingest, skipped-row count). `tests/unit/test_d54_recorded_ingress.py::test_recorded_ingress_ids_and_occurred_at_are_deterministic`, `::test_recorded_ingress_payload_summary_is_bounded_and_redacted`, `::test_malformed_external_rows_skip_individually_and_are_counted`. Matching ids are recomputed from `(session_id, tick_id, ordinal, canonical payload)`; changed summary changes only that row's id; trace JSONL carries `external_events`. |
| **A2 digest rule** | PASS | `src/socius_engine/domain/decision.py:445-452` excludes `external_events`, `external_events_skipped`, `adapter_failures`; no other digest field changed. `test_external_ingress_and_adapter_failures_are_digest_excluded` (enriched report == base digest; `degraded` still moves it) and `test_existing_tick_digest_is_unchanged`. Independent baseline check on `main` (`f1a0815`) computed the same pinned digest `503b6fdce56f89fd5b32e409b4d70b9f461bb012f05c5d2b5d3e41b78271e6e3`. |
| **A3 typed adapter failures + metrics** | PASS (with disclosed `get_observations` caveat) | `src/socius_engine/domain/decision.py:322-330,357`; `src/socius_engine/orchestrator/tick_engine.py:531-556` (`_adapter_call` records bounded/redacted typed failures, never raises), `:306-322` drain, `:435-456` dispatch + `on_tick_end`, `:1285-1315` snapshot; `benchmarks/harness/metrics.py:2245-2258`. Tests cover drain exception typed/not swallowed, apply failure keeping `dispatch_failures`/`degraded`, `on_tick_end` failure and clean-tick invocation, snapshot failure, malformed-row skip count and metrics by phase. `get_observations` has no call site in `TickEngine` (`rg` finds only the phase literal and API direct passthrough), so no tick-level call exists to wrap; disclosed honestly in A8 and not treated as a blocker because inventing a new call is outside D54. |
| **A4 tick budget `deadline_ms`** | PASS | `src/socius_engine/orchestrator/tick_engine.py:275-288` validates positive non-bool int (`ValueError` otherwise) and computes the tick deadline; `:531-556` awaits every adapter call under remaining budget via `asyncio.wait_for`, recording typed `TimeoutError`/`timeout=True`; `:306-312`, `:438-456`, `:1295-1303`. Tests: non-positive/bool rejection (`0`, `-1`, `True`), hanging drain/apply/`on_tick_end`/snapshot each return `<1.5 s` under `deadline_ms=50` with `COMMIT` tick and typed timeout, and non-hanging adapter unaffected. |
| **A5 replay with recorded ingress** | **FAIL** | Adapter non-call and mapping/empty suppression work (`:306`, `:599-607`; `test_replay_with_recorded_ingress_skips_adapter_and_reproduces_digest`), **but replay does not reproduce the live digest whenever the live summary is truncated or redacted**. Live ingestion queues the raw full summary (`tick_engine.py:648` returns `{"summary": summary}` while `:634-647` stores the bounded/redacted excerpt on `ExternalEventRecord.payload`); replay queues only `dict(record.payload)` (`:600-606`). `TurnRunner.prepare` puts that summary into the prompt/context (`turn.py:597-609`, also called on the recorded-decision path at `turn.py:882`), and `AgentTurnReport.prompt_hash`/`context_tokens`/`events_kept`/`errors` are digest-included (`domain/decision.py:140-158`; exclusion block at `:384-452`). Independent reproduction (short script using the commit's own `TickEngine` with a runner whose recorded report includes observation payload): live queued payload length `8228`, replay payload length `17` (redacted excerpt), `deterministic_digest()` live `b6611f54…` vs replay `0edc4b80…` → **not equal**. The committed replay test only uses short, non-secret summaries, so `redact(summary) == summary` and `truncated == False` hide the mismatch. R5 requires replay with recorded ingress + recorded decisions to reproduce the same digest as the live tick. |
| **A6 P3-slice conformance kit** | PASS | `src/socius_engine/testing/{__init__,conformance,skeleton,quickstart}.py` exports `run_adapter_conformance`, `ConformanceReport`/`ConformanceFailure`/`AdapterConformanceError`, `AdapterSkeleton`, `QUICKSTART_SNIPPET`; runner builds once, checks protocol/capabilities version and the contract-suite checks (calls-before-init, double init, stale tick, ordered ids, idempotent replay) and records stable failure names. `test_d54_testing_kit.py` pins exports, compile-checked quickstart tokens, passing `AdapterSkeleton`/`NullAdapter`/`ScriptedAdapter`, broken-adapter failure + `raise_for_status`, skeleton external ingress, and supplied instance; `tests/contract/test_adapter_contract.py` adds the skeleton to its 3-adapter parametrisation (15 cases). `docs/engineering/API.md:81-105` documents the kit and D54 fields. |
| **A7 manifest pair + eligibility + mock re-stamp** | PASS | `benchmarks/results/external/ab-d54-manifests/{base,new}.json` are byte-identical (SHA-256 `4cac7b21…`; canonical manifest hash `71c0f40a…`), and independent regeneration from `main` `f1a0815` produced the same base SHA-256 while regeneration from this worktree diffed clean against `new.json` (`rc=0`). `eligibility.json` (SHA-256 `19f1ada3…`) records `verdict: "mock_restamp"`, `pair_required: false`, `reasons: []`, `hashes_equal: true`, `activation_count: 1`. Re-stamped `summary.csv`/`summary.json` (30 main rows + 40 ablation rows) are all stamped `10367e142d0439fda3846ce592e473ed7724248b` with `dirty=False`; row comparison against `main` shows only `commit` (all rows) and `wall_s` (all rows) changed — no behavioural column moved. No provider pair was required. |
| **A8 honest reading** | PASS | A8 correctly discloses the missing `get_observations` call site, the 50 ms scheduler-tolerant timeout assertions, the new `on_tick_end` invocation, no provider/prompt/schema/world change, and sequential integration/concurrency. It does **not** disclose the replay payload/digest divergence for truncated or redacted ingress (finding above). |
| **A9 no regression (tests/lint/mypy/audit)** | PASS | `ruff check .` → `All checks passed!`; `ruff format --check .` → `247 files already formatted`; `mypy --strict src/socius_engine` → `Success: no issues found in 91 source files`; unit/contract/e2e **1205 passed**; integration **169 passed**; concurrency **6 passed** (sequential, host loopback Neo4j via environment-only `/private/tmp/d70-shim`; one initial integration run saw a pre-existing shared-DB contamination `C04` `ambient:42` failing `test_clean_graph_has_no_violations`, which passed alone and on the clean re-run — not a branch failure). `make audit` → `audit: 0 fail, 1 warn, 9 info`; the single WARN is the documented TD-010 DOCX checkout-mtime artefact (same read-only `tools/audit_repo.py` on `main` → `0 fail, 0 warn, 9 info`). Both bench rows report `INFO bench stamped 10367e142d0439fda3846ce592e473ed7724248b; only docs/artefacts changed since …`. |
| **A10 scope boundary** | PASS | Diff is confined to declared `ImplementerWrite` areas plus necessary companions (`src/socius_engine/{orchestrator,domain,api,testing}`, `benchmarks/harness/metrics.py`, `benchmarks/results/**`, `tests/**`, `docs/engineering/API.md`, `docs/engineering/AUDIT_ANSWERS.md`). No `TASKS.md`, `BACKLOG.md`, `README.md`, `docs/thesis/**`, DOCX, prompt/schema/world change, or D55+ feature. `check-role-scope.sh implementer main` OK. |

### Commands run in the recorded worktree (`.worktrees/d54-recorded-ingress`)

| Command | Output |
|---|---|
| `automation/workflow/gate-root.sh --status` | `Gate: D54`, `Lifecycle: feature`, `Branch: feature/d54-recorded-ingress`, recorded worktree, `Contains main: yes`, `Clean: yes` |
| `git diff --name-status main...HEAD` | 22 files as listed above; no contract/README/BACKLOG/thesis/DOCX/world/automation/tools/Makefile change |
| `bash automation/workflow/check-role-scope.sh implementer main` | `check-role-scope: OK (implementer, base=main)` |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `247 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d54-audit-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 91 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1205 passed in 4.58s` (`rc=0`) |
| `PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration -q -o addopts="" -p no:cacheprovider` | first run: 1 failed (`test_clean_graph_has_no_violations`, leftover `ambient:42` C04 from shared DB), 168 passed; isolated file `4 passed`; clean full re-run `169 passed in 19.82s` (`rc=0`) |
| `PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/concurrency -q -o addopts="" -p no:cacheprovider` | `6 passed in 4.67s` (`rc=0`, run after integration) |
| `UV_CACHE_DIR=$PWD/.venv/.cache/uv make audit` | `audit: 0 fail, 1 warn, 9 info` (`rc=0`); WARN = TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped 10367e14…; only docs/artefacts changed since …` |
| same `.venv/bin/python tools/audit_repo.py` on `main` | `audit: 0 fail, 0 warn, 9 info` (`rc=0`) — confirms the DOCX WARN is checkout-mtime only |
| independent `main` (`f1a0815`) baseline tick digest | `503b6fdce56f89fd5b32e409b4d70b9f461bb012f05c5d2b5d3e41b78271e6e3` (matches pinned test) |
| independent manifest regeneration from `main` and worktree | `main` manifest SHA-256 `4cac7b21e525c33e6b9266d4ef64735b85c34997850fc6b495910cae4da72222` == `base.json`; worktree regeneration `diff` against `new.json` empty (`rc=0`) |
| row audit of `benchmarks/results/summary.csv` + ablations | 30 + 40 rows, commits `{10367e14…}`, dirty `{False}`, changed columns vs `main` only `{'commit': all, 'wall_s': all}` |
| replay digest reproduction (long/redacted summary) | live queued payload length `8228`, replay `17`; live digest `b6611f54012f64179689c096801a44fa819210c39844071a2365cb610202dc46` ≠ replay `0edc4b802929362cde130e4c1b9cf2f0a7a19204e6b894afe45fbae86b9bc95a` |

Environment note: integration and concurrency used the host loopback Neo4j on `bolt://127.0.0.1:7688`
via the environment-only `/private/tmp/d70-shim`, run sequentially; no repo file, test or container
identifier was changed for the audit. `git diff --check main...HEAD` reports CRLF on re-stamped CSV
rows, but the same CRLF line endings are already present in `main`'s `summary.csv`; no diff-check
failure on source, tests, docs or manifest files.

## Blockers

1. **D54-R5 replay digest equivalence fails for bounded/redacted external ingress.**
   - Live path ingests the unbounded raw summary into the event queue
     (`src/socius_engine/orchestrator/tick_engine.py:648` returns `{"summary": summary}`), while the
     recorded `ExternalEventRecord.payload` is the redacted/truncated excerpt (`:634-647`).
   - Replay path ingests `dict(record.payload)` (`:600-606`), so the queued observation payload
     differs from live whenever `redact(summary) != summary` or
     `len(summary) > MAX_EXCERPT_CHARS`.
   - That payload reaches the prompt/context (`src/socius_engine/orchestrator/turn.py:597-609`,
     called for recorded decisions at `:882`) and digest-included report fields
     (`AgentTurnReport.prompt_hash`/`context_tokens`/`events_kept`/`events_dropped`, see
     `src/socius_engine/domain/decision.py:140-158`), so `deterministic_digest()` diverges on
     replay. Reproduction above shows a concrete mismatch (`8228`-char summary: live
     `b6611f54…` vs replay `0edc4b80…`).
   - The committed replay test (`tests/unit/test_d54_recorded_ingress.py:664-745`) only exercises
     short, non-secret summaries, so it cannot catch this.

## Required remediation for this gate

- Make live ingestion and replay ingestion feed the event queue the **same** payload for a recorded
  event (for example, ingest the same bounded/redacted summary that is stored on
  `ExternalEventRecord.payload`, keeping the record within the existing excerpt limits), so a live
  tick and its `recorded_external=` replay produce identical queued observations and the same
  `deterministic_digest()` for all accepted rows — including summaries longer than
  `MAX_EXCERPT_CHARS` and credential-shaped summaries that are redacted.
- Add a regression test that runs a live tick with a long and a redacted external summary, replays
  it with `recorded_external=` + the same `recorded_decisions`, and asserts both the queued
  observation payloads and `deterministic_digest()` are identical (and the adapter drain is not
  called). Keep the existing short-summary/empty-ingress cases.
- Re-run lint/format/`mypy --strict`, unit/contract/e2e, integration/concurrency and `make audit`;
  re-stamp mock summaries only if the `src/` change moves the manifest/stamp requirement.

Non-blocking notes for the record (not FAILs):

- `get_observations` is in `AdapterCallPhase` and `BaseEnvironmentAdapter`, but `TickEngine` has no
  call site for it (only `SociusEngine.get_observations` direct passthrough, which has no
  `TickReport`). A8 discloses this; no new tick call should be invented outside D54 unless the
  architect decides otherwise.
- The DOCX freshness `WARN` in the worktree is the known TD-010 checkout-mtime artefact; the same
  read-only audit script on `main` reports `0 warn`.
- Initial integration run failure (`C04` on `ambient:42`) was leftover shared-database state from a
  previous session, not a branch regression: the isolated test and a clean full integration re-run
  both passed (169/169).

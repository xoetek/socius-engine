# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D36
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d36
Branch: chore/d36
Branch base: 2b67374 (D36 merge 6832a01 + merge record; current main)
Cleanup commit: 8069e44944d7e5faa8de5a17bcdbd9bef60d4414
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D36** (after the Round-73 feature PASS at `687fa06`, merge
`6832a01`). Worktree `.worktrees/chore-d36`, branch `chore/d36`, based on current `main`
(`2b67374`, which carries the D36 merge record and opens cleanup-D36).
`automation/workflow/gate-root.sh --status` reports `Gate: D36`, `Lifecycle: cleanup`,
`Branch: chore/d36`, `Contains main: yes`, `Clean: yes`; `git merge-base --is-ancestor main HEAD`
returns `rc=0` and `git merge main` reports `Already up to date.` No source, test, benchmark,
generated artefact, thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`,
`AUDIT_ANSWERS.md` or `AUDIT_REPORT.md` file was edited.

The merged D36 diff (`6832a01^1..6832a01`, feature commit `4e96f3f`, evidence/stamp `687fa06`,
audited Round 73 PASS) implements knowledge isolation and tick correctness: fail-closed context
admission and edge filtering with belief provenance (`context_builder.py`), exclusive `LOCATION`
scopes in `ego_vis_d{1,2,3}.cypher`, S2 snapshot narrowed to the reflecting agent with no evidence
backfill (`synthesizer.py`), fail-closed signal reads and persisted activation state
(`activation.py`, `tick_engine.py`), adapter stimulus/target/location plumbing with malformed-row
guards, involved-only observation rows in `TurnRunner.prepare` (`turn.py`), D36 unit/integration
tests, mock summary re-stamps and feature evidence.

## Human / architect decisions

No ambiguous deletion or behavioural refactor was proposed or applied, so no blocking
approval-queue question was raised. Deterministic review found no dead imports, unused new helpers
or stale comments introduced by the merged D36 diff; all new symbols (`_int_or`, `_edge_valid_at`,
`_Admission`, `_admission_map`, `_via_label`, `_normalise_target_ids`, `fail_closed_plan`) are
referenced, and ruff/format/mypy are clean. Three non-blocking findings identified by `rg`/AST and
the Round-73 audit are recorded as `candidate` rather than edited.

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D36 diff (`6832a01`, feature `4e96f3f`/`687fa06`) | **no cleanup deletion/refactor** | `ruff check` / `ruff format --check` and strict `mypy` clean; `rg`/AST confirm all new helpers are referenced; no stale comment found in the new code. |
| TD-034 `context_builder.py:181-188` `_authorised` | **candidate — not changed** | `build()` now uses `_admission_map` directly, so `_authorised` is referenced only by `tests/unit/test_context_builder.py:241` (plus docs); the D36 contract/audit cite it and the test pins its fail-closed result, so removing/renaming it is a source+test change needing explicit approval. |
| TD-035 `turn.py:527` / `tick_engine.py:115` observation key | **candidate — not changed** | `obs:{event.event_id}` uses `uuid4()`, and `_event_lines` breaks same-tick ties on the key, so same-tick adapter rows could order randomly between live runs; fixing it changes prompt ordering and belongs in a code gate. |
| TD-036 `context_builder.py:209-210` missing `learned_tick` | **candidate — not changed** | Renderer treats missing `learned_tick` as `0` while Cypher requires `b.learned_tick <= $tick`; intentional defence-in-depth fallback pinned by a D36 test, alignment/documentation is a code-gate decision. |
| TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022/TD-030/TD-031/TD-032/TD-033 | **unchanged** | Prior decisions stand; none is touched by D36 or by this cleanup. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-034 (`_authorised` test-only after D36),
  TD-035 (random-UUID observation tie-break) and TD-036 (missing-`learned_tick` default), all
  `candidate`, and appended the cleanup-D36 deterministic review record.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D41 handoff with this cleanup-D36
  review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract, `README.md` or audit
  file changed.** The cleanup delta is docs-only (`TECH_DEBT.md`, `CLEANUP_ANSWERS.md`).

## Why safe

The cleanup is register/evidence-only: it changes no executable code, tests, Cypher query, schema,
public API, dependency, benchmark artefact, thesis source or DOCX. It cannot change runtime
behaviour or benchmark numbers; the mock stamp `4e96f3f85b9b2008118c5e90ad4c1957de71ff8f` remains
valid (`make audit` reports both bench rows as `INFO ... only docs/artefacts changed since`) and no
re-stamp or waiver is needed. TD-034/TD-035/TD-036 record non-blocking findings without touching
`src/` or `tests/`.

## Tests / audit

Run in `.worktrees/chore-d36` on `main` (`2b67374`, D36 merged). `.venv/bin` provides Python
3.11.17, ruff, mypy and pytest.

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `176 files already formatted` (`rc=0`) |
| `.venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 48 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1 failed, 426 passed`; sole failure is the pre-existing D25 `test_tracked_table_is_reproducible_and_labels_indistinguishable` generator-string mismatch (`bench/measurement_v2.py` vs `benchmarks/harness/measurement_v2.py`), reproduced identically on `main`/D36 audit (Round 73) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration/test_d36_location.py tests/integration/test_d36_s2_acl.py -o addopts="" -q -p no:cacheprovider` | `6 errors` — environment-blocked: testcontainers Reaper loopback `PermissionError: [Errno 1] Operation not permitted`; the Round-73 feature audit ran the same tree's `74 passed` integration+concurrency against real Neo4j 5.26, CI remains verifier |
| `make audit UV_CACHE_DIR=/tmp/cleanup-d36-uv RUFF_CACHE_DIR=/tmp/cleanup-d36-ruff MYPY_CACHE_DIR=/tmp/cleanup-d36-mypy` | `audit: 0 fail, 1 warn, 9 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO ... stamped 4e96f3f85b9b2008118c5e90ad4c1957de71ff8f; only docs/artefacts changed since` |
| `git diff --check` | clean (`rc=0`) |
| `git merge-base --is-ancestor main HEAD` | `rc=0` (`main` `2b67374` is the branch base; `git merge main` → `Already up to date.`) |

Environment notes: `vulture`, `deptry` and `pip-audit` are not installed in `.venv`, so they were
not run; `rg` and AST/source inspection of the merged D36 diff found no dead code beyond
TD-034/TD-035/TD-036. No Python code changed, so the integration re-run was informational only;
`make audit` is `0 fail` with only the documented DOCX checkout-mtime WARN.

## Remaining candidates

- TD-005 — `run_tick(..., deadline_ms)` (rejected: documented interface, parked work).
- TD-008 — `pytest` advisory, dev-only; needs a dependency gate.
- TD-009 — `TraceWriter` not closed on the error path in `bench/ab_external.py::_run`.
- TD-010 — DOCX freshness WARN is an mtime check-design limitation (not a repo finding).
- TD-011 — P1-5 repeat-dialogue gate (`_repeated_dialogue`, `E_REPEATED_DIALOGUE`) is unwired; needs a
  feature gate.
- TD-014 — `ScriptedAdapter.world_fixture_payload` unwired/stale docstring; keep pending architect
  decision (wire or remove in owning feature/API change).
- TD-015 — `ScriptedAdapter._seed` / `_event_cursor` write-only; keep pending architect decision.
- TD-016 — `vulture` interface noise (protocol methods, `warmup`, Pydantic `model_config`,
  `generate(**kwargs)`); rejected, no change.
- TD-017 — `ScriptedAdapter._get_observations` event-tick unpack bug and strict-mypy failure; needs a
  feature gate (behavioural fix + event-tick observation test).
- TD-022 — `gate-watch.ts:178` always-true `action !== "wait"` condition; candidate, left unchanged
  pending architect decision.
- TD-030 — `gatekeeper.py:174` `_current_location` docstring parenthetical incomplete after D30's
  `_give_recipient` call; candidate, left unchanged pending a code gate.
- TD-031 — `synthesizer.py:316-317` unreachable guard in private `_commit_outcome`; candidate, left
  unchanged (behaviour-preserving dead-branch deletion needs approval or next code gate).
- TD-032 — `tests/unit/test_d41_decision_contract.py:1-13` module header lists only A1–A4, omits the
  T7/A8 sections in the same file; candidate, test-docstring-only edit deferred.
- TD-033 — `gatekeeper.py:169-171` final `NotImplementedError` fallback is unreachable after D41-T7;
  candidate, source/type change deferred to a future code gate.
- TD-034 — `context_builder.py:181-188` `_authorised` now test-only after D36; candidate, source/test
  change deferred.
- TD-035 — `turn.py:527` observation key uses random UUID for same-tick tie-break; candidate,
  behavioural prompt-ordering fix deferred.
- TD-036 — `context_builder.py:209-210` missing-`learned_tick` default differs from Cypher;
  candidate, code-gate decision deferred.

## Handoff

CLEANUP READY — benchmark-neutral docs-only cleanup on `main` (`2b67374`; branch `chore/d36`),
cleanup commit `8069e44944d7e5faa8de5a17bcdbd9bef60d4414`.
No deletion or behavioural refactor was applied; no source/test/benchmark file changed. TD-034,
TD-035 and TD-036 are recorded as `candidate`; TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/
TD-016/TD-017/TD-022/TD-030/TD-031/TD-032/TD-033 are unchanged. No waiver or re-stamp is needed.
Auditor can proceed with `/audit-cleanup`.

# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D35
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d35
Branch: chore/d35
Branch base: 1620a7f (D35 merge cf39936 + merge record; current main)
Cleanup commit: 22709986aafe38a05bcd6c55067b8fae37556879
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D35** (after the Round-75 feature PASS at `7d7497c`, merge
`cf39936`). Worktree `.worktrees/chore-d35`, branch `chore/d35`, based on current `main`
(`1620a7f`, which carries the D35 merge record and opens cleanup-D35).
`automation/workflow/gate-root.sh --status` reports `Gate: D35`, `Lifecycle: cleanup`,
`Branch: chore/d35`, `Contains main: yes`, `Clean: yes`; `git merge-base --is-ancestor main HEAD`
returns `rc=0` and `git merge main` reports `Already up to date.` No source, test, benchmark,
generated artefact, thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`,
`AUDIT_ANSWERS.md` or `AUDIT_REPORT.md` file was edited.

The merged D35 diff (`cf39936^1..cf39936`, feature audited Round 75 PASS at `7d7497c`) implements
subjective memory: `memory_proposals` map to `knows_about` belief writes (`gatekeeper.py`,
`T13_knows_about.cypher`), graph-key `evidence_event_id` validation and typed refusals shared by
`SemanticValidator` and `to_validated_actions` (`validators.py`, `domain/actions.py`,
`domain/errors.py`), witness-scoped speech with `OCCURRED_AT` and tightened Event gates in
`ego_vis_d{1,2,3}.cypher` (`T2_speak.cypher`), `assert_fact` removed from templates and refused
`E_UNSUPPORTED_KIND` (`writer.py`, deleted `T3_assert_fact.cypher`, reconciled invariants), the
`json_object` prompt hint (`turn.py`), D35 unit/integration tests, mock summary re-stamps and
feature evidence.

## Human / architect decisions

No ambiguous deletion or behavioural refactor was proposed or applied, so no blocking
approval-queue question was raised. Deterministic review found no dead imports, unused new helpers
or stale comments introduced by the merged D35 diff; all new symbols are referenced, and
ruff/format/mypy are clean. One new non-blocking finding is recorded as `candidate` rather than
edited; two existing candidate rows were refreshed for D35 line numbers/typed fallback.

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D35 diff (`cf39936`, feature `7d7497c`) | **no cleanup deletion/refactor** | `ruff check` / `ruff format --check` and strict `mypy` clean; `rg`/AST confirm all new helpers are referenced and test helpers are used; no stale comment found in the new code. |
| TD-037 `validators.py:64-69` secondary kind guard | **candidate — not changed** | After the `TRUTH_FACT` branch, `if proposal.kind not in {BELIEF, OBSERVATION}` is unreachable for a validated `MemoryProposal` (the enum has exactly three members and Pydantic validates it); however D35 evidence documents `E_UNSUPPORTED_KIND` for a non-`BELIEF`/`OBSERVATION` kind and the branch is the only producer of that code here, so deleting it needs explicit approval or a future code gate. |
| TD-030 `gatekeeper.py:207-208` docstring | **candidate — unchanged** | Prior decision stands; row refreshed from `:141` to the D35-shifted line numbers; docstring edit still deferred to a code gate. |
| TD-033 `gatekeeper.py:202-204` fallback | **candidate — unchanged** | D35 replaced the unreachable `NotImplementedError` with typed `TurnRejected(E_UNSUPPORTED_KIND)` and pinned it with `test_unmapped_action_falls_back_to_typed_unsupported_kind`; row refreshed, still a defensive fallback for a closed union deferred to a code/type gate. |
| TD-005/TD-008/TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022/TD-031/TD-032/TD-034/TD-035/TD-036 | **unchanged** | Prior decisions stand; none is touched by D35 or by this cleanup. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-037 (`memory_proposal_rejection` unreachable
  secondary kind guard) as `candidate`; refreshed TD-030 (D35 line numbers) and TD-033 (D35 typed
  fallback and test); appended the cleanup-D35 deterministic review record.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D36 handoff with this cleanup-D35
  review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract, `README.md` or audit
  file changed.** The cleanup delta is docs-only (`TECH_DEBT.md`, `CLEANUP_ANSWERS.md`).

## Why safe

The cleanup is register/evidence-only: it changes no executable code, tests, Cypher query, schema,
public API, dependency, benchmark artefact, thesis source or DOCX. It cannot change runtime
behaviour or benchmark numbers; the mock stamp `d7b4ff26ca29de98ad7a5fc33786ad685e0dc092` remains
valid (`make audit` reports both bench rows as
`INFO ... only docs/artefacts changed since`) and no re-stamp or waiver is needed. TD-037 records a
non-blocking finding without touching `src/` or `tests/`.

## Tests / audit

Run in `.worktrees/chore-d35` on `main` (`1620a7f`, D35 merged). `.venv/bin` provides Python
3.11.17, ruff, mypy and pytest.

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `180 files already formatted` (`rc=0`) |
| `.venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 48 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1 failed, 450 passed`; sole failure is the pre-existing D25 `test_tracked_table_is_reproducible_and_labels_indistinguishable` generator-string mismatch (`bench/measurement_v2.py` vs `benchmarks/harness/measurement_v2.py`), reproduced identically on `main`/D35 audit (Round 75) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d35_graph.py tests/unit/test_d35_memory.py tests/unit/test_queries.py tests/unit/test_decision.py -o addopts="" -q -p no:cacheprovider` | `40 passed` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration/test_d35_memory.py tests/integration/test_d35_witness.py -o addopts="" -q -p no:cacheprovider` | `12 errors` in 26.01s — environment-blocked: testcontainers Reaper loopback `PermissionError: [Errno 1] Operation not permitted`; the Round-75 feature audit ran the same tree's 12 D35 integration tests green inside its `86 passed` integration+concurrency run against real Neo4j 5.26, CI remains verifier |
| `make audit UV_CACHE_DIR=/tmp/cleanup-d35-uv RUFF_CACHE_DIR=/tmp/cleanup-d35-ruff MYPY_CACHE_DIR=/tmp/cleanup-d35-mypy` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO ... stamped d7b4ff26ca29de98ad7a5fc33786ad685e0dc092; only docs/artefacts changed since` |
| `git diff --check` | clean (`rc=0`) |
| `git merge-base --is-ancestor main HEAD` | `rc=0` (`main` `1620a7f` is the branch base; `git merge main` → `Already up to date.`) |

Environment notes: `vulture`, `deptry` and `pip-audit` are not installed in `.venv`, so they were
not run; `rg` and AST/source inspection of the merged D35 diff found no dead code beyond TD-037.
No Python code changed, so the integration run was informational only; `make audit` is `0 fail`
with only the documented DOCX checkout-mtime WARN.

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
- TD-030 — `gatekeeper.py:207-208` `_current_location` docstring parenthetical incomplete after D30's
  `_give_recipient` call; candidate, left unchanged pending a code gate.
- TD-031 — `synthesizer.py:316-317` unreachable guard in private `_commit_outcome`; candidate, left
  unchanged (behaviour-preserving dead-branch deletion needs approval or next code gate).
- TD-032 — `tests/unit/test_d41_decision_contract.py:1-13` module header lists only A1–A4, omits the
  T7/A8 sections in the same file; candidate, test-docstring-only edit deferred.
- TD-033 — `gatekeeper.py:202-204` final `TurnRejected(E_UNSUPPORTED_KIND)` fallback is unreachable
  for validated decisions; candidate, source/type change deferred to a future code gate.
- TD-034 — `context_builder.py:181-188` `_authorised` now test-only after D36; candidate, source/test
  change deferred.
- TD-035 — `turn.py:527` observation key uses random UUID for same-tick tie-break; candidate,
  behavioural prompt-ordering fix deferred.
- TD-036 — `context_builder.py:209-210` missing-`learned_tick` default differs from Cypher;
  candidate, code-gate decision deferred.
- TD-037 — `validators.py:64-69` unreachable secondary kind guard in `memory_proposal_rejection`;
  candidate, left unchanged pending architect decision or code gate.

## Handoff

CLEANUP READY — benchmark-neutral docs-only cleanup on `main` (`1620a7f`; branch `chore/d35`),
cleanup commit `22709986aafe38a05bcd6c55067b8fae37556879`.
No deletion or behavioural refactor was applied; no source/test/benchmark file changed. TD-037 is
recorded as `candidate`; TD-030 and TD-033 were refreshed and remain `candidate`; TD-005/TD-008/
TD-009/TD-010/TD-011/TD-014/TD-015/TD-016/TD-017/TD-022/TD-031/TD-032/TD-034/TD-035/TD-036 are
unchanged. No waiver or re-stamp is needed. Auditor can proceed with `/audit-cleanup`.

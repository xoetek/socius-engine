# AUDIT_REPORT

Gate: cleanup-D36
Commit: 4f56cd54730f7ef81fc683707a261abf31b61045
Verdict: PASS
Ready for merge: yes
Benchmark: neutral — no re-stamp
Waiver: none

> Round 74 — independent cleanup audit of gate **D36** on `chore/d36` (post-merge cleanup of D36:
> knowledge isolation and tick correctness, merged `6832a01`, feature audit Round 73 PASS at
> `687fa06`). Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D36`,
> `Worktree: .worktrees/chore-d36`, `Branch: chore/d36`), resolved with
> `automation/workflow/gate-root.sh --status`; all evidence was read from the recorded worktree,
> never from `main`'s older `AUDIT_REPORT.md`. Read-only audit: only this file was written and
> committed; no `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `automation/**`, `tools/**`,
> `Makefile`, DOCX, `docs/thesis/**`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md` or
> `CLEANUP_ANSWERS.md` was edited; nothing was merged, pushed or repaired.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `.worktrees/chore-d36` (matches `TASKS.md`; resolved by `gate-root.sh --status`) |
| Branch | `chore/d36` (matches `TASKS.md`) |
| Audited commit (branch HEAD before this report) | `4f56cd54730f7ef81fc683707a261abf31b61045` |
| Cleanup commit recorded in `CLEANUP_ANSWERS.md` | `8069e44944d7e5faa8de5a17bcdbd9bef60d4414` (immediately followed by `4f56cd5`, which only records that SHA in `CLEANUP_ANSWERS.md`) |
| Contract base (`main` at audit start) | `2b67374` (D36 merge `6832a01` + merge record; opens cleanup-D36) |
| `main` at audit time | `9fb7ce249b32a9455665d6aa3584976b73f6e81a` (main-side lifecycle marker only, see note) |
| Merge base | `2b67374`; `git merge-base --is-ancestor main HEAD` → rc=1 after `9fb7ce2` |
| Worktree state | clean (`git status --porcelain` empty) before and after |
| Contract header | `Gate: D36`, `Lifecycle: cleanup` at audit start / `cleanup-audit` on `main` at audit end (advisory; actual phase is cleanup audit) |
| Waiver | none |
| Benchmark | neutral — no re-stamp (`4e96f3f85b9b2008118c5e90ad4c1957de71ff8f` stamp remains valid) |

```text
$ automation/workflow/gate-root.sh --status     # at audit start
Gate: D36
Lifecycle: cleanup
Branch: chore/d36
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d36
HEAD: 4f56cd5
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d36

$ git log --oneline main..HEAD
4f56cd5 (HEAD -> chore/d36) cleanup-D36: record cleanup commit SHA
8069e44 cleanup-D36: record review decisions (TD-034/TD-035/TD-036 candidates) and READY evidence
2b67374 (origin/main, origin/HEAD, main) gate: default VS Code worktree -> chore-d36 (cleanup-D36)

$ git diff --name-status main...HEAD
M	docs/engineering/CLEANUP_ANSWERS.md
M	docs/engineering/TECH_DEBT.md

$ git diff --check main...HEAD ; echo rc=$?
rc=0
```

**Main-side lifecycle commit (not a blocker).** While the audit was running, the architect committed
`9fb7ce2` on `main` ("gate: cleanup-D36 Lifecycle cleanup-audit (cleaner READY; auditor running)").
`git diff 2b67374..main --stat` is `docs/engineering/TASKS.md | 2 +-` — a single-line
`Lifecycle: cleanup` → `cleanup-audit` flip. The contract body (`TASKS.md` requirements,
`BACKLOG.md`) is byte-identical between the worktree and `main`; `git diff main...HEAD` remains the
audited two-file docs cleanup delta. Per WORKFLOW ("The auditor must not fail a gate solely because
`TASKS.Lifecycle` is behind") and the same pattern recorded in cleanup-D41 (Round 72), the worktree
is present, clean and carries the full contract text, so this advisory marker is not a FAIL. It was
not repaired by the auditor.

---

## 2. Cleanup-diff scope check

| Check | Verdict | Evidence |
|---|---|---|
| Diff is docs-only (no `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `automation/**`, `tools/**`, `Makefile`, thesis/DOCX, dependency/schema/API change) | **PASS** | `git diff --name-status main...HEAD` → only `M docs/engineering/CLEANUP_ANSWERS.md`, `M docs/engineering/TECH_DEBT.md`; `git diff --name-only main...HEAD \| grep -v '^docs/engineering/'` → none |
| Every changed file maps to the cleanup register/evidence the cleaner owns | **PASS** | `TECH_DEBT.md` (cleaner-owned register, WORKFLOW:256) gains only TD-034/TD-035/TD-036 rows and the cleanup-D36 "Last review" paragraph; `CLEANUP_ANSWERS.md` replaces the cleanup-D41 handoff with the cleanup-D36 review. `rg -n '\*\*approved\*\*\|\*\*in-progress\*\*' docs/engineering/TECH_DEBT.md` → none, so no approved TD item authorized a code edit and no code edit was made |
| No behavioural, API, schema, dependency, generated-artefact, thesis or DOCX change | **PASS** | No non-doc file in the branch diff; executed code, Cypher, tests, `benchmarks/results/**`, `docs/thesis/**` and the DOCX are untouched (`git diff --name-only main...HEAD`) |
| Benchmark-neutral policy | **PASS** | Diff is docs-only and `make audit` reports both bench rows `INFO bench stamped 4e96f3f85b9b2008118c5e90ad4c1957de71ff8f; only docs/artefacts changed since` (no re-stamp needed, WORKFLOW § "Benchmark-neutral cleanup"); `CLEANUP_ANSWERS.md` records `Benchmark: neutral — no re-stamp` |
| No `TASKS.md` / `BACKLOG.md` / `README.md` / `AUDIT_ANSWERS.md` / `AUDIT_REPORT.md` edit by the cleaner | **PASS** | Diff name-status above; `TASKS.md` on `main` differs from the worktree copy only by the architect's `9fb7ce2` lifecycle line |
| Worktree resolved, present, clean and contains the contract | **PASS** | `gate-root.sh --status` at start: `Gate: D36`, `Branch: chore/d36`, worktree path matches, `Contains main: yes`, `Clean: yes`; clean again after all commands (`git status --short --branch` shows no changes); main later advanced only by the one-line lifecycle marker (see §1 note) |

---

## 3. Verification of the cleaner's claims (new TD entries / evidence)

| Claim | Verdict | Evidence (read from `.worktrees/chore-d36` @ `4f56cd5`) |
|---|---|---|
| **TD-034** — `ContextBuilder._authorised` is now test-only after D36 (`context_builder.py:181-188`, test call `test_context_builder.py:241`); recorded as `candidate`, not edited | **PASS** | `context_builder.py:180-188` defines static `_authorised`, delegating to `_admission_map`; `build()` computes admission through `_admission_map` directly at `:101`; `rg -n '_authorised' src tests` → definition at `src/.../context_builder.py:181` and one test call at `tests/unit/test_context_builder.py:241` (plus contract/audit/register docs). No `src/**`/`tests/**` change in the cleanup diff |
| **TD-035** — injected observation key `obs:{event.event_id}` uses random `uuid4()` while `_event_lines` tie-breaks on that key (`turn.py:527`, `tick_engine.py:115`); recorded as `candidate`, not edited | **PASS (finding true; one line ref slightly imprecise — see note)** | `turn.py:527` builds `"key": f"obs:{event.event_id}"`; `tick_engine.py:115-117` ingests `ObservationEvent(event_id=uuid4(), ...)`; `context_builder.py:439-444` `_event_lines` sorts by `(-tick, str(key))` (docstring: deterministic tie-break on key). Same-tick adapter rows can therefore order by random UUID. `tests/e2e/test_determinism.py` remains green (fixed-snapshot path). No code changed |
| **TD-036** — renderer treats missing `learned_tick` on a belief edge as `0` while Cypher requires `b.learned_tick <= $tick` (`context_builder.py:209-210`); recorded as `candidate`, not edited | **PASS** | `context_builder.py:209-210` computes `learned = _int_or(edge.props.get("learned_tick"), 0)` and filters `learned > ctx.tick`; `ego_vis_d1.cypher:17` requires `b.learned_tick <= $tick` (NULL fails); `tests/unit/test_context_builder.py:365-382` pins `learn=0\|via=KNOWS_ABOUT` for a missing `learned_tick`. Defence-in-depth only; product retrieval path unchanged |
| New D36 helpers are referenced (no dead code beyond the recorded candidates) | **PASS** | `rg -n -w` over `src`+`tests`: `_int_or` 4, `_edge_valid_at` 3, `_Admission` 11, `_admission_map` 3, `_via_label` 2, `_normalise_target_ids` 2, `fail_closed_plan` 2; updated `_prov` and `_node_line` are also called. All listed symbols are referenced; no cleanup deletion/refactor was applied |
| Prior candidates unchanged (`TD-005/008/009/010/011/014/015/016/017/022/030/031/032/033`) | **PASS** | `git diff main...HEAD -- docs/engineering/TECH_DEBT.md` touches only the three new TD-034/TD-035/TD-036 rows and the appended cleanup-D36 review paragraph; no prior TD row or status changed |
| `CLEANUP_ANSWERS.md` Status header (`Gate: cleanup-D36`, `Worktree: .worktrees/chore-d36`, `Branch: chore/d36`, base `2b67374`, cleanup commit `8069e44`, `Verdict: READY`, `Benchmark: neutral — no re-stamp`, `Waiver: none`) | **PASS** | Matches `TASKS.md` (`Gate: D36`, worktree/branch), `git merge-base` base `2b67374`, `git show --stat 8069e44` (docs-only: `CLEANUP_ANSWERS.md` + `TECH_DEBT.md`) and the two-commit branch pattern (`8069e44` + `4f56cd5` recording its SHA, same as cleanup-D41 `d91886e` + `6ce3b10`) |

### Commands run (in `.worktrees/chore-d36` at `4f56cd5`, unless noted)

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (rc=0) |
| `.venv/bin/ruff format --check .` | `176 files already formatted` (rc=0) |
| `MYPY_CACHE_DIR=/tmp/cleanup-d36-audit-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 48 source files` (rc=0) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1 failed, 426 passed in 2.87s`; sole failure `tests/unit/test_d25_measurement.py::test_tracked_table_is_reproducible_and_labels_indistinguishable` — pre-existing generator-string mismatch (`bench/measurement_v2.py` vs `benchmarks/harness/measurement_v2.py`), reproduced identically on `main`/D36 feature audit (Round 73) and unchanged by this docs-only diff |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_context_builder.py tests/unit/test_d36_tick.py tests/unit/test_synthesizer.py tests/unit/test_queries.py tests/e2e/test_determinism.py -o addopts="" -q -p no:cacheprovider` | `54 passed in 0.31s` (rc=0) — focused D36/renderer/determinism coverage green |
| `make audit UV_CACHE_DIR=/tmp/cleanup-d36-audit-uv RUFF_CACHE_DIR=/tmp/cleanup-d36-audit-ruff MYPY_CACHE_DIR=/tmp/cleanup-d36-audit-mypy2` | `audit: 0 fail, 1 warn, 9 info` (rc=0); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO ... stamped 4e96f3f85b9b2008118c5e90ad4c1957de71ff8f; only docs/artefacts changed since` |
| `git diff --check main...HEAD` | clean (rc=0) |
| `git status --short --branch` after commands | `## chore/d36` — clean (no changes) |

Integration/concurrency was not rerun: the cleanup changes no Python code, Cypher, tests, schema or
benchmark artefact. The cleaner's targeted D36 integration run was environment-blocked by the
testcontainers reaper loopback `PermissionError`, and the Round-73 feature audit ran the same tree's
`74 passed` integration+concurrency against real Neo4j 5.26; CI remains the verifier. `vulture`,
`deptry` and `pip-audit` are not installed in `.venv`; there is no code delta to scan, and `rg`
reference checks above cover the D36 helper claim.

### Notes / non-blocking observations

- **TD-035 line reference is slightly imprecise.** The TD row names `tick_engine.py:115` for the
  observation-key issue; `:115` is the `event_queue.ingest(...)` call and `event_id=uuid4()` is at
  `:117`. The finding itself (random UUID key + key tie-break in `_event_lines`) is true, risk is
  `low–medium`, status is `candidate`, and no code changed, so this is an evidence imprecision only.
- **Two-commit cleanup pattern.** `CLEANUP_ANSWERS.md` records `8069e44` as the cleanup commit while
  the branch tip is `4f56cd5`, which only updates that SHA in `CLEANUP_ANSWERS.md`; the recorded
  cleanup commit is an ancestor of HEAD (established pattern from cleanup-D34/D41).
- **DOCX WARN.** `make audit`'s single WARN is the documented checkout-mtime artefact
  (`tools/audit_repo.py` mtime check, TD-010), not a repo finding; no DOCX changed in the diff.

---

## 4. Verdict

PASS — the cleanup-D36 delta is docs-only (`docs/engineering/CLEANUP_ANSWERS.md`,
`docs/engineering/TECH_DEBT.md`), maps to the cleaner-owned cleanup register/evidence, records three
independently verified `candidate` TD entries (TD-034, TD-035, TD-036) without touching `src/**` or
`tests/**`, introduces no behavioural, API, schema, dependency, generated-artefact, thesis or DOCX
change, and is benchmark-neutral (`make audit` 0 fail, both bench rows "only docs/artefacts changed
since"). Lint/format/mypy are clean; unit/contract/e2e is `426 passed, 1 failed` with only the
pre-existing D25 generator-string failure, focused D36/renderer/determinism tests are `54 passed`,
and the worktree is clean and was resolved per the contract. Ready for the architect to request
human merge approval; this verdict is not a merge command.

## Blockers

None.

## Required remediation for this gate

None (optional future register touch: correct TD-035's `tick_engine.py:115` to `:117` if the row is
next edited).

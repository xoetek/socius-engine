# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D61
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d61
Branch: chore/d61
Branch base: 0a2d276 (D61 merge 5f369ca + merge record 0a2d276)
Cleanup commit: <filled in follow-up commit>
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D61** (after the Round-129 feature PASS at `d82f7a2`, implementation
`32706d3` + mock re-stamp `7464883`, branch tip `a0cddf3`, merge `5f369ca`). Worktree
`.worktrees/chore-d61`, branch `chore/d61`, based on current `main` (`0a2d276`, which carries the
D61 merge record and opens cleanup-D61). `bash automation/workflow/gate-root.sh --status` reports
`Gate: D61`, `Lifecycle: cleanup`, `Branch: chore/d61`,
`Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d61`, `Contains main: yes`,
`Clean: yes` (at handoff); `git merge main` reports `Already up to date.`

The merged D61 diff (`5f369ca^1..5f369ca`, feature audited Round-129 PASS at `d82f7a2`) is the
tech-debt wave + cleanup-inside-the-gate policy:

- **D61-D1 / T1** — `CleanupAllowance:` header parsing/enforcement in
  `automation/workflow/check-role-scope.sh` plus the four pass/fail cases in
  `automation/tests/test-workflow.sh` and the `WORKFLOW.md` prose (revert-test evidence rule and
  cleaner-flips-the-TD-row rule).
- **D61-D2 / T2** — 7 dead-code deletions (TD-031, 033, 037, 038, 047, 051, 053) + 8 dead-test
  cleanups (TD-041, 042, 050, 070, 085, 098, 104, 135), each with a revert test in
  `tests/unit/test_d61_tech_debt.py`; four architect decisions applied (TD-034 `_authorised` gone,
  TD-043 `neighbours_s2` + cypher/registry entry gone, TD-014 `world_fixture_payload` gone, TD-015
  write-only `_seed`/`_event_cursor` gone); only two added `src/` lines (`# type: ignore[return]`
  and the semantically equivalent `ctx = fresh`).
- **T3** — TD-010b content-hash DOCX freshness in `tools/audit_repo.py` (mtime comparison removed),
  the `DOCX_SOURCE_SHA256` digest in `docs/thesis/DOCX_NOTES.md:63`, and `tests/unit/test_audit_repo.py`.
- **T4** — TD-044 repo-wide AST inline-Cypher scan with the explicit 27-literal/4-file allow-list in
  `tests/unit/test_d37_graph_units.py`.
- **T5** — activation-evidence sentence in `WORKFLOW.md` (D61 activation count 0, negative result).
- **Manifest** — identical pair (`ab-d61-manifests`, `mock_restamp`), mock re-stamp moving only
  `commit`/`wall_s`.

## Clarification / architect decisions

No ambiguous deletion or refactor was in scope for this cleanup: the merged D61 diff already landed
the verified TD wave, and the only remaining work assigned to cleanup-D61 is the **TD-register flip**
(D61-D1/D2, the D61 merge record and the `AUDIT_ANSWERS.md` A2 table). That register work is
explicitly pre-approved by the architect in the contract, so **no new approval-queue question was
needed and none was requested**; `node automation/workflow/approvals.mjs pending --gate cleanup-D61`
reports `approvals: none (pending, gate cleanup-D61)`.

Deterministic tools were run first (`ruff`, `ruff format --check`, strict `mypy`, `pytest`, `make
audit`, plus `rg`/AST inspection of the merged diff); `vulture`, `deptry` and `pip-audit` are not
installed in `.venv` and the sandbox blocks pypi, so they were not run. The review found no new dead
imports, no unused new production helpers, and no live leftover references to the deleted symbols.
Four non-blocking D61 audit observations were recorded as `candidate` rows (TD-139..TD-142) and were
**not** changed.

| TD | Question / intent | Decision | Rationale |
|---|---|---|---|
| TD-014 | delete `ScriptedAdapter.world_fixture_payload`? | **approved (`done`)** | Architect decision D61-D2; applied in D61 `32706d3`, pinned by `test_d61_tech_debt.py`. |
| TD-015 | delete write-only `_seed`/`_event_cursor`? | **approved (`done`)** | Architect decision D61-D2; applied in D61 `32706d3`, pinned by `test_d61_tech_debt.py`. |
| TD-031, 033, 037, 038, 047, 051, 053 | delete unreachable guards / unused `task_id` binding? | **approved (`done`)** | D61-D2 verified dead-code wave; each has a revert test in `tests/unit/test_d61_tech_debt.py`. |
| TD-034 | delete test-only `ContextBuilder._authorised`? | **approved (`done`)** | Architect decision D61-D2; direct pin dropped, public `build()` fail-closed test kept. |
| TD-043 | delete dead `GraphRepository.neighbours_s2` + cypher/registry entry? | **approved (`done`)** | Architect decision D61-D2; revert test asserts method, registry key and file are gone. |
| TD-041, 042, 050, 070, 085, 098, 104, 135 | dead test locals/helpers/docstrings? | **approved (`done`)** | D61-D2 dead-test wave; each has a revert assertion. |
| TD-044 | migrate inline Cypher vs. allow-list? | **approved (`done`)** | D61-T4 registered the machine-checked allow-list; migration to `cypher/**` templates stays out of scope. Stale `conflict_suite.py:109` ref corrected (`:93,103,119,148,201`) and `seed.py` range refreshed (`:184-461`). |
| TD-010 | status cell conforming + DOCX half? | **approved (`done`)** | Link half resolved earlier; DOCX half resolved by D61-T3/TD-010b (content digest, mtime check removed, 4 unit tests). |
| TD-008 | pytest 8.4.2 → 9.0.3 (PYSEC-2026-1845)? | **candidate — deferred to D69** | Dependency upgrade needs its own gate, not cleanup work (D61-D2/A2). |
| TD-040, 052, 054 | dedupe the two-layer validation/reader copies? | **rejected** | Register-only reclassification per D61-D2/A2: documented two-layer hardening (intentional duplication; a shared helper would cross the module boundary), same rationale as TD-057. |
| TD-009, 035 | already resolved? | **done (noted, no flip)** | Already `done` via merged D70 (`450f920`) / D54 (`042891a`). |
| TD-139..TD-142 | D61 audit A10 observations | **candidate** | Not changed: `src/`/`tools/`/test edits needing a future code/tooling gate. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: flipped 21 rows to `**done**` with the D61 merge/implementation
  SHA and the revert-test name for each (TD-014, TD-015, TD-031, TD-033, TD-034, TD-037, TD-038,
  TD-041, TD-042, TD-043, TD-044, TD-047, TD-050, TD-051, TD-053, TD-070, TD-085, TD-098, TD-104,
  TD-135, plus the TD-010 status cell); marked TD-008 `candidate — deferred to D69`; reclassified
  TD-040/TD-052/TD-054 to `**rejected**` (documented two-layer hardening); corrected TD-044's stale
  `conflict_suite.py:109` → current `:93,103,119,148,201` literals and refreshed the `seed.py`
  range; refreshed the D61-shifted line references (with a `D61-shifted` note) for TD-030, TD-036,
  TD-040, TD-046, TD-048, TD-054, TD-056, TD-057, TD-060, TD-061, TD-063, TD-074, TD-076, TD-077,
  TD-095 and TD-137; added candidate rows TD-139..TD-142; appended the cleanup-D61 review section.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D60 handoff with this cleanup-D61
  review and READY evidence.
- **No source, test, benchmark, harness, generated artefact, scenario fixture, thesis/DOCX,
  contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `API.md` or audit file changed.** The cleanup
  delta is register/evidence-only.

## Why safe

The cleanup delta is documentation-only: it changes no Python statement, runtime behaviour, test
expectation, schema, public API, dependency, Cypher query, scenario fixture or benchmark artefact.
`make audit` reports `0 fail, 0 warn, 9 info` with both bench rows at
`INFO bench stamped 32706d3ef71f6bcbc2839b45bb090538f85ec9fb; only docs/artefacts changed since ...`
(mock stamp stays valid; no re-stamp or waiver; policy TD-013). Every flip cites the merged D61
implementation commit `32706d3` and the specific revert test in `tests/unit/test_d61_tech_debt.py`
(25 tests, green in the suite run), so a re-introduction of any deleted symbol/guard would fail the
gate suite. The two added D61 `src/` lines remain as audited (`# type: ignore[return]` comment on
`_base_actions`; unconditional `ctx = fresh` inside the existing try/except fallback); strict mypy
and the 1378-test unit/contract/e2e suite are green on this tree. `docs/engineering/TASKS.md`,
`BACKLOG.md`, `AUDIT_ANSWERS.md` and `AUDIT_REPORT.md` were not edited by the cleaner.

## Tests / audit

Run in `.worktrees/chore-d61` on the cleanup tree. `.venv/bin` provides Python 3.11, ruff and mypy.

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D61`, `Lifecycle: cleanup`, `Branch: chore/d61`, worktree matches, `Contains main: yes`, `Clean: yes` |
| `git merge main` | `Already up to date.` (`rc=0`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `274 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d61-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 97 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1378 passed` (`rc=0`) |
| `make audit` (`tools/audit_repo.py`) | `audit: 0 fail, 0 warn, 9 info` (`rc=0`); both bench rows `stamped 32706d3ef71f6bcbc2839b45bb090538f85ec9fb; only docs/artefacts changed since ...` |
| `git diff --check` | clean (`rc=0`) — docs-only changes |

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the sandbox/dev
environment exports provider keys and `tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key`
otherwise fails only on that env artefact. `vulture`, `deptry` and `pip-audit` are not installed in
`.venv` and the sandbox blocks pypi (same as cleanup-D53..D60), so they were not run; `rg` plus AST
inspection of the D61 diff was used instead. No Python statement changed relative to the audited D61
tree, so integration and concurrency were not re-run; the Round-129 feature audit ran the same
tree's integration+concurrency suites green (`199 passed`) and CI remains verifier.

## Remaining candidates

- New in cleanup-D61 (all `candidate`, not changed): TD-139 `# type: ignore[return]` on
  `gatekeeper._base_actions` left by the TD-033 deletion; TD-140 `cleanup_paths_only` header split
  and per-file `git diff` recompute in `check-role-scope.sh`; TD-141 admin DDL excluded from the
  repo-wide inline-Cypher scan; TD-142 TD-010b digests the DOCX sources, not the DOCX bytes.
- Existing candidates unchanged (the D61 deletions shifted their line refs only where noted in
  `TECH_DEBT.md`): TD-008 (deferred to D69), TD-022, TD-030, TD-032, TD-036, TD-045, TD-046, TD-048,
  TD-049, TD-056, TD-057, TD-058, TD-059, TD-060, TD-061, TD-062, TD-063, TD-064, TD-065, TD-066,
  TD-067, TD-068, TD-069, TD-071, TD-072, TD-073, TD-074, TD-075, TD-076, TD-077, TD-078, TD-079,
  TD-080, TD-081, TD-082, TD-083, TD-084, TD-086, TD-087, TD-088, TD-089, TD-090, TD-091, TD-092,
  TD-093, TD-094, TD-095, TD-096, TD-097, TD-099, TD-100, TD-101, TD-102, TD-103, TD-105, TD-106,
  TD-107, TD-108, TD-109, TD-110, TD-111, TD-112, TD-113, TD-114, TD-115, TD-116, TD-117, TD-118,
  TD-119, TD-120, TD-121, TD-122, TD-123, TD-124, TD-125, TD-126, TD-127, TD-128, TD-129, TD-130,
  TD-131, TD-132, TD-133, TD-134, TD-136, TD-137, TD-138.
- `done`/`rejected` rows not re-opened: TD-001..007, TD-009, TD-010, TD-011, TD-012, TD-013, TD-014,
  TD-015, TD-017, TD-020, TD-021, TD-024, TD-025, TD-028, TD-031, TD-033, TD-034, TD-035, TD-037,
  TD-038, TD-039, TD-040, TD-041, TD-042, TD-043, TD-044, TD-047, TD-050, TD-051, TD-052, TD-053,
  TD-054, TD-055, TD-070, TD-085, TD-098, TD-104 and TD-135.

## Handoff

CLEANUP READY — commit `<filled in follow-up commit>` (evidence SHA recorded in the follow-up commit); audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.

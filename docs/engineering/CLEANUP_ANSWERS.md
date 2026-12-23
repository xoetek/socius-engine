# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D80
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d80
Branch: chore/d80
Branch base: 16207a1 (D80 merge record; current main at gate HEAD)
Cleanup commit: 52820e711979430174b6a86d3e63302ddb86f02d
Verdict: READY
Benchmark: neutral — no re-stamp (docs/register/archive only)
Waiver: none
```

Gate: **post-merge cleanup of D80** (after the Round-166 feature PASS at `1adc2c8`, merge
`b940f79`). Worktree `.worktrees/chore-d80`, branch `chore/d80`, based on current `main`
(`16207a1`, the D80 merge record/housekeeping with README gate-status block -> 111 closed gates
and the cleanup-D80 worktree header). `bash automation/workflow/gate-root.sh --status` names
`Gate: D80`, `Lifecycle: cleanup`, `Branch: chore/d80`,
`Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d80`, `Contains main: yes`;
`git merge main` before the final checks reported `Already up to date.`.

The merged D80 diff (`b940f79^1..b940f79`, 22 files) is the speech id-leakage root-cause fix:
name-based planner refs/titles and raw-key `DailyPlan.target` in
`src/socius_engine/domain/day_clock.py` (`FixtureRefs.agent_names`/`location_names`,
`coerce_fixture_refs`, `_clean_name`/`_extract_ref`/`_normalise_refs`/`_normalise_names`,
`plan_daily_task`); adapter-snapshot display names in
`src/socius_engine/orchestrator/tick_world.py` (`_snapshot_entry_name`, `_planner_ref`,
`_daily_fixture_refs`); authorised FAKT subject/object names in
`src/socius_engine/orchestrator/context_builder.py` (`display_names`, `_display_ref`,
`_node_line`); the public Fact mock node in `tools/prompt_manifest.py`; 7 updated/new test files;
the D80 manifest pair/base/treatment summaries; and the D80 evidence. No dependency/lockfile,
migration, `world/`, thesis/DOCX, prompt-template/S2-contract/Cypher or contract
(`TASKS.md`/`BACKLOG.md`/`README.md`) change.

## Clarification / decisions

The approval-queue write is unavailable in this worktree (`test -w .runtime/approvals` -> not
writable; a blocking `node automation/workflow/approvals.mjs request --role cleaner --blocking
--question "..." --options "keep,refactor,defer" --default "defer"` failed with `EPERM:
operation not permitted, open '.../.runtime/approvals/D80.jsonl'`; `approvals.mjs pending` reported
`approvals: none (pending, gate D80)`). No deletion/refactor decision was therefore recorded or
approved, and no ambiguous source/test/tooling edit was made. Deterministic tools (`ruff check`,
`ruff format --check`, `mypy --strict`, `pytest`, `make audit`, `rg`, AST/source inspection) found
no dead D80 imports, unused D80 private helper, stale D80-introduced comment or dead D80 test:
`_clean_name`/`_extract_ref`/`_normalise_names` feed `coerce_fixture_refs`/`plan_daily_task`;
`_snapshot_entry_name`/`_planner_ref` feed `_daily_fixture_refs`; `display_names`/`_display_ref`
feed the FAKT `s=`/`o=` rendering; the new manifest Fact node is exercised by two tests; all D80
test helpers/imports are used.

| TD | Question / intent | Decision | Rationale |
|---|---|---|---|
| D80 additions | Any dead D80 import, helper, comment or test to delete? | **none found — no deletion** | All D80-added production helpers are called from live paths; every D80 test helper/import is used; `ruff`/`mypy`/`pytest` clean |
| New / TD-218 | Render display names in the residual task-condition DSL (`item_owned(item_0000, agent_0000)`) in `ZADANIE` lines? | **candidate** — not changed | D80-A5/A8 residual raw-key surface; `format_condition` renders raw keys (`conditions.py:89-97`) and `_task_lines` embeds them (`context_builder.py:838-855`); D80-D6 kept structured keys and D51 pins the DSL; changing it is a source/behaviour/contract change |
| New / TD-219 | Narrow `ID_LEAKAGE_RE` so structured `daily:...agent_...` keys / handles are not counted as leak categories? | **candidate** — not changed | D80-A8 residual #2; D80 deliberately kept metric definitions and structured keys unchanged; a regex/metric change moves recorded values and belongs to a future instrument/code gate |
| New / TD-220 | Share one name-collapse helper between `day_clock._normalise_refs` and `_normalise_names`? | **candidate** — not changed | Both duplicate the same key -> set-of-names `min` collapse over different input shapes; extracting a helper is a source refactor outside docs/register-only cleanup |
| New / TD-221 | Consolidate `context_builder.display_names` with the D73 `agent_names` map and `_display_ref` with the existing handle normalisers? | **candidate** — not changed | D80 adds a second name map over the same authorised `nodes` and a third handle/key normaliser beside `_agent_ref`/`_strip_agent_handle`; consolidation is a source refactor |
| TD-149 | Planner titles still interpolate raw keys? | **candidate** — narrowed, not closed | D80-T2 now renders display names when refs carry names; only the unnamed-ref fallback (and condition-DSL naming, TD-218) remains, which is a source/behaviour decision for a future naming/code gate |
| Existing candidates | prior open rows | **candidate (unchanged decisions)** | No new approval; only D80-shifted line refs refreshed in the active rows listed below |

## Removed / changed

- **No `src/`, test, tooling/harness, benchmark, dependency, generated-artefact, fixture,
  thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or
  `AUDIT_ANSWERS.md` change, and no deletion/refactor.**
- `docs/engineering/TECH_DEBT.md` (`52820e7`): added new candidate rows **TD-218**
  (`conditions.py:89-97`, `context_builder.py:838-855` — residual condition-DSL raw keys),
  **TD-219** (`benchmarks/harness/metrics.py:210-221` — `ID_LEAKAGE_RE` structured-key/handle
  scope), **TD-220** (`day_clock.py:202-238` — `_normalise_refs`/`_normalise_names` duplicate
  name collapse), and **TD-221** (`context_builder.py:189-200,660-675` — `display_names`/
  `_display_ref` duplication with D73 `agent_names` and existing handle normalisers); refreshed
  D80-shifted line/sed refs in 16 active candidate rows (TD-036, TD-048, TD-060, TD-064, TD-108,
  TD-147, TD-149, TD-153, TD-159, TD-160, TD-163, TD-164, TD-172, TD-176, TD-192, TD-197) and
  recorded the D80 narrowing of TD-149; moved the cleanup-D79 review block verbatim out of the
  live register and appended the cleanup-D80 review section. Live table: **156 rows, all
  `candidate`, unique IDs, 0 `done`/`rejected` rows**; archive closed rows remain **59**.
- `docs/engineering/archive/TECH_DEBT-HISTORY.md` (`52820e7`): appended the cleanup-D79 review
  block verbatim at the end of the cleanup-review history (verified byte-identical substring of
  the previous `HEAD:docs/engineering/TECH_DEBT.md` review block).
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D79 handoff with this cleanup-D80
  review and READY evidence.

## Why safe

The cleanup diff is docs/register/archive-only: it refreshes line references shifted by merged
D80, records four new `candidate` rows with deterministic evidence, and moves the superseded
cleanup-D79 review block verbatim to the skip-listed archive. No executable source, test, harness,
fixture, schema, prompt, dependency or benchmark artefact changed, so the benchmark stamp remains
valid (`make audit` reports both bench rows as `stamped c1c13f1e...; only docs/artefacts changed
since`, 0 fail, 0 warn). Scripted checks confirmed the archived D79 block is byte-identical to the
previous live block, the live table is open-only (156 candidate rows, unique IDs), archive closed
rows = 59, the new candidate rows have well-formed 7-column table rows, and `git diff --check` is
clean. Nothing was deleted or refactored, so no revert test for a deletion is required.

## Tests / audit

Run in `.worktrees/chore-d80` after `git merge main` (`Already up to date.`).

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D80`, `Lifecycle: cleanup`, `Branch: chore/d80`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d80`, worktree matches, `Contains main: yes` (clean after the final commit) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `320 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d80-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 115 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1765 passed, 1 xfailed in 8.31s` (`rc=0`; xfail = pre-existing strict D64-OBS-1/TD-198) |
| `make audit` (final tree) | `audit: 0 fail, 0 warn, 12 info` (`rc=0`); dead-ref `1657 path-like tokens checked in 33 docs; 26 allowlisted/historical` (text-sensitive as live docs change); both bench rows `stamped c1c13f1e...; only docs/artefacts changed since`; gate-status README block matches 111 closed gates |
| `bash automation/workflow/check-role-scope.sh cleaner main` | cleaner-touched files are `docs/engineering/TECH_DEBT.md`, `docs/engineering/archive/TECH_DEBT-HISTORY.md` and `docs/engineering/CLEANUP_ANSWERS.md`, all cleaner-allowed (auditor-owned `AUDIT_REPORT.md` is from the D80 feature round) |
| `git diff --check` | clean (`rc=0`) |

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the dev environment
exports provider keys (TD-203). `vulture`, `deptry` and `pip-audit` are not installed in `.venv` and
the sandbox blocks pypi, so they were not run; `rg` plus source inspection of every D80-added
symbol was used instead. Integration/concurrency were not re-run because no engine, source,
migration or fixture file changed (the D80 Round-166 feature audit recorded those suites green).
The approval-queue write is denied (`test -w .runtime/approvals` -> not writable; `request` ->
`EPERM` on `.runtime/approvals/D80.jsonl`).

## Remaining candidates

- New in cleanup-D80 (`candidate`, not changed): TD-218 (residual condition-DSL raw keys in
  `ZADANIE` lines), TD-219 (`ID_LEAKAGE_RE` structured-key/handle scope), TD-220 (`day_clock`
  name-collapse duplication), TD-221 (`context_builder` `display_names`/`_display_ref` duplication).
- Existing candidates unchanged apart from the D80-shifted ref refreshes in TD-036, TD-048,
  TD-060, TD-064, TD-108, TD-147, TD-149, TD-153, TD-159, TD-160, TD-163, TD-164, TD-172, TD-176,
  TD-192 and TD-197 (152 prior live rows + 4 new = 156 live `candidate` rows). No prior candidate
  received new approval and no TD row was closed by D80.

## Handoff

CLEANUP READY — cleanup commit `52820e711979430174b6a86d3e63302ddb86f02d`, with this answers update
in the commit that carries this file on `chore/d80` above `52820e7`; audit against
`docs/engineering/TECH_DEBT.md`, `docs/engineering/archive/TECH_DEBT-HISTORY.md` and
`docs/engineering/CLEANUP_ANSWERS.md`.

# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D82
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d82
Branch: chore/d82
Branch base: 9ef1924 (D82 merge record/housekeeping; current main at gate HEAD)
Cleanup commit: 099252a923a346bf6cf265c6b7e0bd461d68ab4b
Verdict: READY
Benchmark: neutral — no re-stamp (docs/register/archive only)
Waiver: none
```

Gate: **post-merge cleanup of D82** (after the Round-170 feature PASS at `7483a7c`, merge
`c395239`). Worktree `.worktrees/chore-d82`, branch `chore/d82`, based on current `main`
(`9ef1924`, the D82 merge record/housekeeping with README gate-status block -> 115 closed gates and
the cleanup-D82 worktree header). `bash automation/workflow/gate-root.sh --status` names
`Gate: D82`, `Lifecycle: cleanup`, `Branch: chore/d82`,
`Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d82`, `Contains main: yes`;
`git merge main` before the final checks reported `Already up to date.`.

The merged D82 diff (`77e92bf..7483a7c`, 29 files, +707/-540 at audit) is the source-hygiene sweep
of the deferred-to-code-gate register: 100 rows triaged **21 fix-now / 40 keep /
39 needs-behaviour-gate** (`docs/engineering/AUDIT_ANSWERS.md` A1), applying only behaviour-identical
comment/docstring corrections (11), unpinned private deletions (7) and three mechanically equivalent
local refactors; manifest byte-identical at V6 `mock_restamp` (`f4e839e`), zero provider arms; no
dependency/lockfile, migration, `world/`, thesis/DOCX, prompt-template/S2-contract/Cypher, schema or
contract (`TASKS.md`/`BACKLOG.md`/`README.md`) change.

## Clarification / decisions

`TASKS.md` cleanup-D82 contract: "flip the 21 fix-now rows `done` + archive, record the 40 keeps,
keep the 39 `needs-behaviour-gate` candidates with the reason; `CLEANUP_ANSWERS.md`
`Gate: cleanup-D82`, `Verdict: READY`, benchmark-neutral; next gate D83 test-depth ratchet".

The approval-queue write is unavailable in this worktree (`test -w .runtime/approvals` -> not
writable; a blocking `node automation/workflow/approvals.mjs request --role cleaner --blocking
--question "..." --options "keep,delete,defer" --default "defer"` failed with `EPERM` on
`.runtime/approvals/D82.jsonl`; `approvals.mjs pending` reported
`approvals: none (pending, gate D82)`). No new source deletion, refactor or behavioural edit was
therefore requested or made: every D82 source change was already audited in the merged feature gate
(Round 170 PASS), and cleanup-D82 is docs/register/archive-only.

| TD | Question / intent | Decision | Rationale |
|---|---|---|---|
| 21 D82 fix-now rows | Close the rows resolved by merged D82? | **done — closed and archived** | `AUDIT_ANSWERS.md` A1/A2/A3 records the fix-now evidence (row id -> D82 commit `f2abae1` -> targeted tests/deletion proof) and Round 170 PASS verified every fix-now row in the branch diff; each row is marked `**done**` with D82 commit/evidence and moved verbatim in ID order to `archive/TECH_DEBT-HISTORY.md` closed rows: TD-030, TD-032, TD-036, TD-049, TD-056, TD-061, TD-067, TD-071, TD-072, TD-080, TD-081, TD-084, TD-087, TD-096, TD-101, TD-114, TD-131, TD-147, TD-169, TD-190, TD-222 |
| 40 D82 keep rows | Record the D82 keep decision on the remaining triaged rows? | **candidate — `D82 triage: keep (D82-D3)` recorded** | `AUDIT_ANSWERS.md` A1 classified them `keep` (public exports/signatures, already-public duplication/hardening, test/contract pins, cross-module refactors); each row's status cell now records the D82 keep reason; no source edit |
| 39 D82 needs-behaviour-gate rows | Keep the needs-behaviour-gate rows as candidates with the reason? | **candidate — `D82 triage: needs-behaviour-gate (D82-D3)` recorded** | `AUDIT_ANSWERS.md` A1 classified them `needs-behaviour-gate` (prompt/repair/schema/metric/control-flow changes); they remain `candidate` with the recorded D82 reason; none was promoted into the diff |
| New candidates | Any new TD candidate from D82? | **none required** | D82 audit A7 confirms no new TD candidate; the only public-export nuance (`AMBIENT_CADENCE`) is covered by kept TD-103 |
| Stale leading cites (TD-066 / TD-090) | Correct citations that were stale before D82? | **corrected in place (docs-only)** | While refreshing D82-shifted refs, TD-066's leading `ab_external.py:1188` (used at `:1311`) and TD-090's leading `(:281)`/`(:326)` did not point at the described symbols at the baseline either; corrected to the live lines (`ab_external.py:1442-1444` used at `:1780`; `engine.py:276`/`:321`) and recorded in the D82 review block |
| Existing candidates | prior open rows | **candidate (unchanged decisions)** | No new approval; only D82-shifted line refs refreshed in active candidate rows (recorded in the `TECH_DEBT.md` D82 review block) |

## Removed / changed

- **No `src/`, test, tooling/harness, benchmark, dependency, generated-artefact, fixture,
  thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or
  `AUDIT_ANSWERS.md` change, and no source deletion/refactor.**
- `docs/engineering/TECH_DEBT.md` (`099252a`): closed the 21 audited D82 fix-now rows (`**done**`
  with D82 commit/test evidence) and removed them from the live table; recorded the D82 triage
  decision on every remaining triaged row (40 `D82 triage: keep` + 39 `D82 triage:
  needs-behaviour-gate`, each with its reason); refreshed D82-shifted line references (PATH,
  Finding, Evidence and `sed` ranges) in the active candidate rows TD-045, TD-046, TD-057, TD-064,
  TD-065, TD-066, TD-068, TD-074, TD-077, TD-083, TD-090, TD-094, TD-095, TD-097, TD-107, TD-108,
  TD-110, TD-112, TD-119, TD-120, TD-121, TD-122, TD-124, TD-125, TD-126, TD-127, TD-128, TD-132,
  TD-133, TD-145, TD-146, TD-148, TD-153, TD-159, TD-160, TD-163, TD-164, TD-167, TD-168, TD-172,
  TD-173, TD-176, TD-179, TD-180, TD-181, TD-185, TD-186, TD-189, TD-192, TD-196, TD-216, TD-217,
  TD-218 and TD-221; moved the cleanup-D81 review block verbatim to the archive and appended the
  cleanup-D82 review section. Live table: **134 rows, all `candidate`, unique IDs, 0
  `done`/`rejected` rows**; archive closed rows: **83** (prior 62 + 21).
- `docs/engineering/archive/TECH_DEBT-HISTORY.md` (`099252a`): inserted the 21 closed D82 rows in ID
  order with their original text and `done` evidence; appended the cleanup-D81 review block verbatim
  at the end of the cleanup-review history.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D81 handoff with this cleanup-D82
  review and READY evidence (committed in the answers-update commit above `099252a` on `chore/d82`).

## Why safe

The cleanup diff is docs/register/archive-only: it closes 21 rows already resolved and audited in
merged D82, records the D82 triage decisions without promoting any candidate, refreshes
D82-shifted line references against the measured post-D82 tree, and moves the superseded cleanup-D81
review block verbatim to the skip-listed archive. No executable source, test, harness, fixture,
schema, prompt, dependency or benchmark artefact changed, so the benchmark stamp remains valid
(`make audit` reports both bench rows as `stamped f2abae18...; only docs/artefacts changed since`,
0 fail, 0 warn). Scripted checks confirmed the live table is open-only (134 candidate rows, unique
IDs; 40 keep + 39 needs-behaviour-gate triage notes), archive closed rows = 83 in ascending ID order
with row column counts unchanged, the archived D81 block is byte-identical to the previous live
block, and `git diff --check` is clean. Nothing was deleted or refactored, so no revert test for a
deletion is required.

## Tests / audit

Run in `.worktrees/chore-d82` after `git merge main` (`Already up to date.`).

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D82`, `Lifecycle: cleanup`, `Branch: chore/d82`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d82`, worktree matches, `Contains main: yes` (clean after the final commit) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `320 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d82-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 115 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1766 passed in 10.34s` (`rc=0`, 0 xfailed) |
| `make audit` (final tree) | `audit: 0 fail, 0 warn, 12 info` (`rc=0`); dead-ref `1564 path-like tokens checked in 33 docs; 26 allowlisted/historical` (text-sensitive as live docs change); both bench rows `stamped f2abae18fafcfbd6e56c732921fa407bd3252024; only docs/artefacts changed since`; gate-status README block matches 115 closed gates |
| `bash automation/workflow/check-role-scope.sh cleaner main` | `check-role-scope: OK (cleaner, base=main)`; cleaner-touched files are `docs/engineering/TECH_DEBT.md`, `docs/engineering/archive/TECH_DEBT-HISTORY.md` and `docs/engineering/CLEANUP_ANSWERS.md`, all cleaner-allowed |
| `git diff --check` | clean (`rc=0`) |

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the dev environment
exports provider keys (TD-203). `vulture`, `deptry` and `pip-audit` are not installed in `.venv` and
the sandbox blocks pypi, so they were not run; `rg` plus source inspection of every D82-changed
symbol was used instead. Integration/concurrency were not re-run because no engine, source,
migration or fixture file changed (the D82 Round-170 feature audit recorded those suites green:
integration/concurrency 215). The approval-queue write is denied (`test -w .runtime/approvals` ->
not writable; `request` -> `EPERM` on `.runtime/approvals/D82.jsonl`).

## Remaining candidates

- New in cleanup-D82: **none** (D82 audit A7 confirms no new TD candidate required).
- Live register unchanged apart from the triage notes and the D82-shifted ref refreshes: **134
  `candidate` rows** (the 40 D82 `keep` rows, the 39 D82 `needs-behaviour-gate` rows, and the 55
  rows outside the D82 triage set). No prior candidate received new approval; the 21 D82 fix-now
  rows were closed by merged D82, not by a cleaner edit.

## Handoff

CLEANUP READY — cleanup commit `099252a923a346bf6cf265c6b7e0bd461d68ab4b`, with this answers update
in the commit that carries this file on `chore/d82` above `099252a`; audit against
`docs/engineering/TECH_DEBT.md`, `docs/engineering/archive/TECH_DEBT-HISTORY.md` and
`docs/engineering/CLEANUP_ANSWERS.md`.

# AUDIT_REPORT

Gate: cleanup-D50
Commit: c563662c36b6ef52fb49b0ee703686c37b402990
Verdict: FAIL
Ready for merge: no
Waiver: none

> Round 102 — independent cleanup audit of **D50** on `chore/d50` (after the Round-101 feature
> PASS at `686a110`/`7dfd6a2`, merge `8c6950d`). Contract read from `main`
> (`docs/engineering/TASKS.md`: `Gate: D50`, `Worktree: .worktrees/chore-d50`, `Branch: chore/d50`,
> `Lifecycle: cleanup`, `Waiver: none`), resolved with `automation/workflow/gate-root.sh --status`.
> All evidence was read and all commands run in the recorded worktree; `main`'s copy of
> `AUDIT_REPORT.md` was not audited. Read-only audit: only this report was written and committed;
> no source, tests, benchmarks, world, automation, tools, Makefile, DOCX, README, TASKS, BACKLOG,
> TECH_DEBT, CLEANUP_ANSWERS or AUDIT_ANSWERS was edited; nothing was merged or pushed.
>
> Cleanup content commit audited: `f7fd4f7bfdcd58ed966aa32038922fe241d53895`; branch HEAD
> `c563662c36b6ef52fb49b0ee703686c37b402990` adds only the recorded cleanup SHA in
> `CLEANUP_ANSWERS.md`. Active gate id is `cleanup-D50` (TASKS `Gate: D50` on a `chore/*` branch).
>
> Benchmark: neutral — no re-stamp (comment-only `src/` diff; `make audit` classifies it as
> benchmark-neutral, not docs-only — see finding B2/evidence).

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d50` (matches `TASKS.md`) |
| Branch | `chore/d50` (matches `TASKS.md`) |
| Audited commit (HEAD before this report) | `c563662c36b6ef52fb49b0ee703686c37b402990` |
| Cleanup content commit | `f7fd4f7bfdcd58ed966aa32038922fe241d53895` |
| `main` (ancestor check) | `458b9d2965b4df81c154bf18641f279805e10700`; `git merge-base --is-ancestor main HEAD` `rc=0` |
| Worktree state | clean (`git status --porcelain` empty) before/after audit commands |
| `TASKS.md` header | `Gate: D50`, `Worktree: .worktrees/chore-d50`, `Branch: chore/d50`, `Lifecycle: cleanup` |
| Waiver | none recorded in `TASKS.md` |

```text
$ automation/workflow/gate-root.sh --status
Gate: D50
Lifecycle: cleanup
Branch: chore/d50
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d50
HEAD: c563662
Contains main: yes
Clean: yes
```

Branch diff `git diff --name-status main...HEAD` (3 files, 126 insertions / 87 deletions):

```text
M	docs/engineering/CLEANUP_ANSWERS.md
M	docs/engineering/TECH_DEBT.md
M	src/socius_engine/simulation/scripted_inference.py
```

---

## 2. Cleanup-scope verification (FAIL)

The cleanup brief requires every changed code/test/bench file/symbol to map to an **approved** TD
entry in `TECH_DEBT.md`. Only two files are expected cleanup artefacts:
`docs/engineering/CLEANUP_ANSWERS.md` (evidence) and `docs/engineering/TECH_DEBT.md` (register).
The third is an unauthorised source edit:

- `src/socius_engine/simulation/scripted_inference.py:23-25` — the cleaner edited the
  `_DIALOGUE_CYCLES` comment from `DIALOGUE_SIMILARITY_THRESHOLD (0.85)` to
  `(0.65, D50/D21-a)` (comment-only; no executable line changed).
- This edit maps to **no TD entry** in `TECH_DEBT.md` — not approved, not `in-progress`, not even
  `candidate`. `grep -n 'scripted_inference\|0\.85\|0\.65\|DIALOGUE_SIMILARITY' TECH_DEBT.md` finds
  only unrelated TD-016 and the D50 review narrative appended *after* the edit.
- The register has no `approved` TD item authorising any source change for cleanup-D50. Every prior
  cleanup (`cleanup-D28` … `cleanup-D70`) was register/evidence-only; stale `src/` comments were
  recorded as `candidate` and deferred to a code gate (TD-039, TD-056). The analogous policy is
  recorded in `TECH_DEBT.md` TD-056 ("comment-only `src/` edit would be benchmark-neutral, but it is
  deferred to the next code gate …; no source edit applied").
- Although the change is not behavioural/API/schema/generated-artefact/thesis/DOCX, it violates the
  cleanup gate requirement that every changed file maps to an approved TD item and the cleaner rule
  "Record answers in `TECH_DEBT.md` before editing … Do not edit source until the scope is
  confirmed." No architect approval record exists for it (`approvals.mjs pending --gate cleanup-D50`
  → `[]`).

The register's new entries TD-066…TD-070 are all correctly recorded as `candidate` (nothing removed
or refactored), and the refreshed D50 line references (TD-003, TD-007, TD-009, TD-011, TD-035,
TD-065) were spot-checked against the tree and are accurate. No generated artefact, thesis source or
DOCX changed (`git diff --name-only main...HEAD -- docs/thesis '*.docx' benchmarks/results tests tools automation world Makefile` is empty).

---

## 3. Evidence discrepancy in `CLEANUP_ANSWERS.md` (FAIL)

`CLEANUP_ANSWERS.md` "Why safe" and the "Tests / audit" table claim `make audit` reports both bench
rows as `INFO ... only docs/artefacts changed since`. The actual command output from the worktree is
`benchmark-neutral cleanup since (tests/imports/deletions)` because the diff includes the
`src/socius_engine/simulation/scripted_inference.py` change. The quoted output in the evidence file
does not match the command output (and `TECH_DEBT.md`'s appended review record repeats the same
inaccurate string). The evidence must quote the real output.

---

## 4. Commands run in the recorded worktree

| Command | Output |
|---|---|
| `git merge-base --is-ancestor main HEAD` | `rc=0` |
| `git status --porcelain` | empty (clean) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `223 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d50-audit-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 50 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1075 passed in 3.94s` (`rc=0`) |
| `make audit` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped 7dfd6a2605691d3b93d03e5f58e8a26567d85e42; benchmark-neutral cleanup since (tests/imports/deletions) ...` |
| `git diff --check main...HEAD` | clean (`rc=0`) |
| `node automation/workflow/approvals.mjs pending --gate cleanup-D50 --json` | `[]` |

Environment notes: integration/concurrency were not re-run because no Python statement changed (the
only `src/` delta is a comment); the Round-101 feature audit ran `152 passed` integration and
`6 passed` concurrency green on the same tree. `make audit` on `main` could not run in the auditor
sandbox (read-only `.venv/.cache` `Operation not permitted`), but the DOCX blob and
`docs/thesis/**` are unchanged by this branch and the WARN is the documented TD-010 checkout-mtime
artefact. `vulture`/`deptry`/`pip-audit` are not installed in `.venv`.

---

## Verdict

FAIL

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Worktree/branch/gate preconditions | PASS | `gate-root.sh --status`: `Gate: D50`, `Lifecycle: cleanup`, `Branch: chore/d50`, correct worktree, `Contains main: yes`, `Clean: yes`; `git merge-base --is-ancestor main HEAD` `rc=0`; tree clean before/after |
| Diff limited to cleanup artefacts | FAIL | `git diff --name-status main...HEAD`: `CLEANUP_ANSWERS.md`, `TECH_DEBT.md`, **and** `src/socius_engine/simulation/scripted_inference.py:23-25` (comment-only source edit) |
| Every changed file maps to an approved TD entry | FAIL | No TD entry (approved or otherwise) covers the `scripted_inference.py` comment change; register has no approved entry for cleanup-D50; prior cleanups deferred stale comments as `candidate` (TD-039/TD-056); `approvals.mjs pending --gate cleanup-D50` → `[]` |
| No behavioural/API/schema/dependency/generated-artefact/thesis/DOCX change | PASS | `scripted_inference.py` delta is comment lines only; `git diff --name-only main...HEAD -- docs/thesis '*.docx' benchmarks/results tests tools automation world Makefile` is empty; DOCX/thesis untouched |
| Register updates accurate | PASS | TD-066…TD-070 all `candidate` (nothing deleted/refactored); spot-checked `ab_external.py:1011-1013,1300-1317`, `metrics.py:296-298,1695-1697,1776-1778`, `tests/unit/test_d50_dialogue.py:136-137`; refreshed refs TD-003/007/009/011/035/065 match `ab_external.py:60,118-119,573,619-629,1838-1845`, `turn.py:574,636-663,1079-1109`, `ab_external.py:226-285` |
| Evidence exactness (`CLEANUP_ANSWERS.md`) | FAIL | Evidence claims bench rows say `only docs/artefacts changed since`; actual `make audit` says `benchmark-neutral cleanup since (tests/imports/deletions)`; clean `git diff --check`, `CLEANUP_ANSWERS` Status `Gate: cleanup-D50` / `Verdict: READY` / `Benchmark: neutral — no re-stamp` / `Waiver: none` present |
| Deterministic gates | PASS | ruff check `All checks passed!`; ruff format `223 files already formatted`; mypy strict `Success ... 50 source files`; unit/contract/e2e `1075 passed`; `make audit` `0 fail, 1 warn, 8 info` (WARN = TD-010 checkout-mtime); `git diff --check` clean |

## Blockers

1. **Unapproved source edit.** `src/socius_engine/simulation/scripted_inference.py` is changed in a
   cleanup gate with no approved TD entry (the stale repeat-threshold comment was fixed directly
   instead of being recorded/approved first in `TECH_DEBT.md`).
2. **Inaccurate evidence output.** `CLEANUP_ANSWERS.md` (and the appended `TECH_DEBT.md` D50 review
   record) quotes `make audit` bench rows as `only docs/artefacts changed since`, but the actual
   output is `benchmark-neutral cleanup since (tests/imports/deletions)`.

## Required remediation for this gate

1. Either **revert** `src/socius_engine/simulation/scripted_inference.py` to `main` (keep the cleanup
   delta register/evidence-only) and record the stale comment as a `candidate` TD entry for the next
   code gate (same treatment as TD-039/TD-056), **or** obtain an explicit architect decision recorded
   in `TECH_DEBT.md` as an `approved` entry authorising the comment-only edit before keeping it.
2. Correct the `make audit` output quoted in `CLEANUP_ANSWERS.md` and the `TECH_DEBT.md` D50 review
   record so the evidence matches the real command output (`benchmark-neutral cleanup since
   (tests/imports/deletions)` if the `src/` edit stays, or `only docs/artefacts changed since` if it
   is reverted).
3. Re-run the deterministic gates from the worktree and update `CLEANUP_ANSWERS.md` commit SHA; then
   request re-audit.

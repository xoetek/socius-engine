# AUDIT_REPORT

Gate: cleanup-D73
Commit: fe9296803f4928d642d573d21ef33494027a4d96
Verdict: PARTIAL
Ready for merge: no
Waiver: none

> Round 136 — independent **cleanup audit of D73** (post-merge cleanup of identity & naming hygiene,
> run-quality roadmap #3). Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D73`,
> `Worktree: .worktrees/chore-d73`, `Branch: chore/d73`, `Lifecycle: cleanup`), resolved with
> `automation/workflow/gate-root.sh --status` → `Gate: D73`, `Lifecycle: cleanup`,
> `Branch: chore/d73`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d73`,
> `HEAD: fe92968`, `Contains main: yes`, `Clean: yes`. All evidence was read from the recorded
> worktree; `main`'s older `AUDIT_REPORT.md` was not audited or reused. `TASKS.md` records no waiver
> for this gate. `docs/engineering/CLEANUP_ANSWERS.md` is at `Gate: cleanup-D73`, `Verdict: READY`,
> `Benchmark: neutral — no re-stamp`, `Waiver: none`.
>
> Audited branch HEAD `fe9296803f4928d642d573d21ef33494027a4d96`: cleanup commit
> `d7ab7d21c2778bae081797eb602a744072d8a4f8` (additive repair-hint test + TD register/evidence) +
> evidence commit `fe92968` (records the cleanup SHA in `CLEANUP_ANSWERS.md`). `main` is
> `a5a3c364c10199bf9ac4008a67f8c6a1f487cd79` (D73 merge `2ebebc0`, merge record `d0e6ec5`, archive
> `2030052`, VS Code default `a5a3c36`); `git merge-base main HEAD` = `a5a3c36` (contains `main`).
> Read-only audit: only this report was written and committed; no source, tests, benchmarks,
> scenarios, world, automation, tools, Makefile, DOCX, thesis, README, TASKS, BACKLOG, TECH_DEBT,
> CLEANUP_ANSWERS or AUDIT_ANSWERS was edited; nothing was merged or pushed.

---

## Verdict
PARTIAL

The cleanup diff is safe, in-scope and benchmark-neutral: only three files changed
(`docs/engineering/TECH_DEBT.md`, `docs/engineering/CLEANUP_ANSWERS.md`,
`tests/unit/test_d73_identity_naming.py`, +170/-101), no `src/`, benchmark/harness, generated
artefact, fixture, dependency, thesis or DOCX file changed, and all executed checks are green. The
single executable-tree change is an additive unit test (`TD-157`, allowed cleaner scope: “adding
missing tests for existing behaviour”) pinning the D73 agent-specific `E_REF_UNKNOWN_AGENT` repair
hint; it fails if that hint special case is removed/reverted. However, two newly added TD register
rows (`TD-155`, `TD-156`) carry stale `file:line` evidence: they point at `main`'s pre-insertion lines
(`:380-388`, `:330-338`) even though the same commit inserted 13 lines above them, shifting the named
tests to `:393-401` and `:343-351` at HEAD. This is a docs/register evidence defect, not a behaviour
or scope defect; remediation is a docs-only line-ref refresh before merge.

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d73` (matches `TASKS.md`) |
| Branch | `chore/d73` |
| HEAD (audited) | `fe9296803f4928d642d573d21ef33494027a4d96` (`d7ab7d2` cleanup + `fe92968` evidence) |
| `main` | `a5a3c364c10199bf9ac4008a67f8c6a1f487cd79` (contains main; merge-base `a5a3c36`) |
| Worktree status | clean at audit start (`git status --porcelain` empty); contains `main` |
| Diff vs `main` | 3 files: `tests/unit/test_d73_identity_naming.py` (+13/-0), `docs/engineering/TECH_DEBT.md` (+79/-23), `docs/engineering/CLEANUP_ANSWERS.md` (+78/-78); no out-of-scope path |
| Waiver | none (`TASKS.md` has no `Waiver:` header) |
| Benchmark | neutral — cleanup-D73 (no re-stamp) |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Contract/worktree resolution | PASS | `automation/workflow/gate-root.sh --status` → `Gate: D73`, `Lifecycle: cleanup`, `Branch: chore/d73`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d73`, `HEAD: fe92968`, `Contains main: yes`, `Clean: yes`. `git merge-base main HEAD` → `a5a3c364c10199bf9ac4008a67f8c6a1f487cd79`. |
| Diff scope and forbidden paths | PASS | `git diff --name-status main...HEAD` → only `M docs/engineering/CLEANUP_ANSWERS.md`, `M docs/engineering/TECH_DEBT.md`, `M tests/unit/test_d73_identity_naming.py`. `git diff main...HEAD --name-only | rg 'src/|benchmarks/|world/|scenarios/|docs/thesis|\.docx|pyproject|uv.lock|Makefile|automation/|tools/|README|TASKS|BACKLOG|AUDIT_ANSWERS'` → empty. No generated artefact, fixture, thesis or DOCX changed; `git diff --check main...HEAD` → clean (exit 0). No D74+ scope. |
| TD-157 additive test maps to cleaner-allowed scope | PASS | `tests/unit/test_d73_identity_naming.py:13-16` adds `ErrorCode` import; `:187-196` adds `test_unknown_agent_repair_hint_keeps_id_as_identifier`. It drives `SemanticValidator.validate` with `PayGold(target_agent_id="Barris")`, asserts `E_REF_UNKNOWN_AGENT` and the D73 repair-hint phrase `"use the agent id (a:<key>), not the display name"` from `src/socius_engine/orchestrator/validators.py:619-624`. Main had no test for that phrase (`git show main:tests/unit/test_d73_identity_naming.py | rg -n 'not the display name|E_REF_UNKNOWN_AGENT|repair_hint'` → exit 1; file test count 9 → 10 at HEAD). Removing the agent-specific hint branch falls through to the generic `"never invent ids"` hint and fails this assertion. Test file: `10 passed in 0.08s`. No source/API/schema/prompt/behaviour change. |
| TD register new rows and statuses | PASS | Compared `main:docs/engineering/TECH_DEBT.md` rows with HEAD: added `TD-148..TD-156` all `candidate`, `TD-157` `done`; no rows removed, no existing row status/decision changed; the 23 existing-row edits (`TD-030, 036, 045, 046, 048, 056, 057, 060, 061, 062, 063, 072, 074, 076, 077, 079, 086, 095, 096, 103, 106, 108, 139`) are line-ref/D73-shift notes only. Spot-checked every D73-shifted primary ref against HEAD lines: all resolve to the named code (e.g. `gatekeeper.py:398-399,415` `_current_location`; `context_builder.py:284-285` belief `learned_tick`; `tick_engine.py:1744-1762` `_routine_records`; `worldgen.py:347,401-403` `loc = locs`; `tick_engine.py:1672-1673` ambient cadence/offset; `gatekeeper.py:170` `_base_actions` `# type: ignore[return]`). New rows TD-148 (`tick_engine.py:1657` raw actor in stimulus), TD-149 (`day_clock.py:292,297` raw target titles), TD-150 (worldgen name pool), TD-151 (`metrics.py:669,925` id_leakage scope), TD-152 (`turn.py:221-224,1119-1122` prompt/hint), TD-153 (`context_builder.py:226` `location_key`), TD-154 (`gatekeeper.py:369-374` `outcome_labels` default), TD-157 (`validators.py:619-626` hint) all resolve to the described code. |
| TD-155 / TD-156 line references on HEAD | FAIL | TD-155 claims `tests/unit/test_d73_identity_naming.py:380-388` and `nl ... sed -n '189,215p;380,388p'`, but at HEAD `test_wait_fallback_uses_context_name` is at `:393-401` (decorator `:393`, def `:399`); `:380-388` is inside `test_no_narrative_summary_template_carries_raw_ids_or_english_outcomes`. TD-156 claims `:330-338` and `sed -n '330,339p'`, but `test_arrival_pass_summary_uses_graph_names` is at `:343-351`; `:330-338` is inside the preceding writer-summary test. Both refs matched `main` before the cleanup inserted 13 lines (`ErrorCode` import + TD-157 test) above them; the register was not refreshed for that insertion. Docs-only evidence defect; no code/behaviour effect. |
| Deterministic checks from the worktree | PASS | `.venv/bin/ruff check .` → `All checks passed!`; `.venv/bin/ruff format --check .` → `276 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d73-audit-mypy .venv/bin/mypy --strict src/socius_engine` → `Success: no issues found in 97 source files`; `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` → `1422 passed in 6.02s`; `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d73_identity_naming.py -q -o addopts="" -p no:cacheprovider` → `10 passed in 0.08s`. |
| `make audit` and benchmark neutrality | PASS | `make audit` from `/Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d73` → `audit: 0 fail, 0 warn, 9 info` (exit 0); both bench rows `stamped 7cce90dfeed8944f62a4a5efa13ef95c5a91de67; benchmark-neutral cleanup since (tests/imports/deletions)`. `tools/audit_repo.py::_benchmark_neutral` classifies the tests+docs delta as neutral (only additive tests/docs). No re-stamp/waiver needed. |
| Integration/concurrency | PASS (environment-limited) | `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR=/Users/marcinnisio/Repos/socius-engine/.runtime/cache .venv/bin/python -m pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider` → `1 passed, 198 errors in 27.73s`; every error is the sandbox blocking testcontainers’ Docker Reaper socket (`PermissionError: [Errno 1] Operation not permitted`, `tests/conftest.py:36`). Environment-only networking limitation, not a repo finding: this cleanup changes no engine/source file, and the D73 feature audit ran the same suite green (`199 passed`) on the identical engine code. |
| Cleaner evidence/approval-path honesty | PASS | `CLEANUP_ANSWERS.md` accurately describes the 3-file cleanup delta, the new test, and the TD changes; `.runtime` is a symlink to the main checkout’s `.runtime` and `test -w .runtime/approvals` → NOT-WRITABLE, consistent with the recorded “approval queue unavailable, no ambiguous deletion/refactor performed”; all judgement-call observations are recorded as `candidate`. `Cleanup commit: d7ab7d21c2778bae081797eb602a744072d8a4f8` matches commit `d7ab7d2`; HEAD `fe92968` only updates that recorded SHA and the post-commit audit row. |

## Blockers

1. `docs/engineering/TECH_DEBT.md` new rows `TD-155` and `TD-156` have stale line references after the
   cleanup’s own 13-line insertion above those tests:
   - TD-155: `tests/unit/test_d73_identity_naming.py:380-388` → should be `:393-401` (and the `nl`
     evidence range `380,388p` → `393,401p`; the cited `:189,215p` block begins at `:202` at HEAD).
   - TD-156: `tests/unit/test_d73_identity_naming.py:330-338` → should be `:343-351` (and the `nl`
     evidence range `330,339p` → `343,351p`).

## Required remediation for this gate

Docs-only (cleaner-owned): refresh the `TD-155` and `TD-156` line references and `nl` ranges in
`docs/engineering/TECH_DEBT.md` to the HEAD locations (`:393-401` and `:343-351`; the TD-155 cited
`test_gatekeeper_summaries_are_polish_and_name_based` block starts at `:202`), record the refresh in
`CLEANUP_ANSWERS.md` if needed, and commit on `chore/d73`. No source, test, benchmark or
`TASKS.md`/`BACKLOG.md` change is required; the additive TD-157 test and benchmark-neutral
classification are accepted. Re-hand to the auditor for a clean PASS after that docs-only commit.
The README milestone/status row remains architect-owned and was not edited.

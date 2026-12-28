# AUDIT_REPORT

Gate: cleanup-D95
Commit: 9196bd909416bc989656deb98cfc0eada10fe55f
Verdict: PARTIAL
Ready for merge: no
Waiver: none
Round: cleanup-D95-R1 — independent audit of the cleanup-D95 chore branch (docs/register/archive-only)

> Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D95`,
> `Worktree: .worktrees/chore-d95`, `Branch: chore/d95`, `Lifecycle: cleanup`, baseline `45a9a67`,
> no `Waiver:` header; `TECH_DEBT.md`, `CLEANUP_ANSWERS.md`, `AUDIT_REPORT.md` read from the
> worktree), resolved with `automation/workflow/gate-root.sh --status` →
> `Gate: D95`, `Lifecycle: cleanup`, `Branch: chore/d95`, worktree
> `/Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d95`, `HEAD: 9196bd9`,
> `Contains main: yes` (`bb69866`), `Clean: yes`. Read-only audit: only this report was written
> and committed on `chore/d95`; no `src/`, `tests/`, `benchmarks/`, `examples/`, `automation/`,
> `tools/`, `Makefile`, DOCX, thesis, `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md` or
> `CLEANUP_ANSWERS.md` file was edited; nothing was merged or pushed.

---

## Verdict
**PARTIAL**

The cleanup-D95 branch is a clean docs/register/archive-only diff (3 files, `+164/−156`) with no
behavioural, API, schema, dependency, generated-artefact, thesis or DOCX change. The two TD
closures (TD-266, TD-287), the five new candidates (TD-296..TD-300), the 47 carried-row reference
refreshes, the archive move, row counts, benchmark-neutrality and all test/lint/mypy/audit gates are
substantively correct and independently reproduced. **One evidence claim is stale:** the quoted
`make audit` output reports `1729 path-like tokens checked` in both `CLEANUP_ANSWERS.md` and the
`TECH_DEBT.md` cleanup review, while `make audit` on the audited committed tree prints
`1724 path-like tokens checked in 33 docs; 26 allowlisted/historical`. The 5-token difference is
exactly the 26 → 21 path-like tokens removed from `CLEANUP_ANSWERS.md` by the follow-up commit
`9196bd9`, i.e. the cleaner quoted a run made before the final evidence file was committed. The
other audit fields (`0 fail, 0 warn, 12 info`, bench stamp `60f97af3…`, both bench rows
"only docs/artefacts changed since") match the committed tree. A smaller secondary register
inaccuracy was also found in a touched row: TD-271's mechanically shifted `tick_engine.py:790`
citation is still beyond EOF (file is 762 lines; it was already stale at 789 before D95).

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Gate preconditions / worktree | **PASS** | `automation/workflow/gate-root.sh --status` → `Gate: D95`, `Lifecycle: cleanup`, `Branch: chore/d95`, worktree `/Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d95`, `HEAD: 9196bd9`, `Contains main: yes`, `Clean: yes`. `git rev-parse HEAD main` = `9196bd9…` / `bb69866…`; `git log --oneline main..HEAD` = `9196bd9` (CLEANUP_ANSWERS handoff), `09c92f9` (register/archive); `git merge-base --is-ancestor main HEAD` rc=0; `git status --porcelain` empty before the report commit. |
| Scope / forbidden-change check | **PASS** | `git diff --name-status main...HEAD` = exactly `docs/engineering/CLEANUP_ANSWERS.md`, `docs/engineering/TECH_DEBT.md`, `docs/engineering/archive/TECH_DEBT-HISTORY.md` (`+164/−156`). No `src/**`, `tests/**`, `benchmarks/**`, `examples/**`, `world/**`, `scenarios/**`, `migrations/**`, `automation/**`, `.pi/**`, `tools/**`, `Makefile`, DOCX, thesis, generated artefact, dependency/lockfile, or contract (`TASKS.md`, `BACKLOG.md`, `README.md`) delta. `check-role-scope.sh cleaner main` → `check-role-scope: OK (cleaner, base=main)`; `git diff --check` clean. |
| TD register scope: closures TD-266 / TD-287 | **PASS** | Both rows removed from the live table and appended to `docs/engineering/archive/TECH_DEBT-HISTORY.md` in ID order (archive 88 → 90 rows; live 201 → 199 carried + 5 new = 204). TD-266 "done" evidence matches merged D95 (`45a9a67`): schema relaxation `src/socius_engine/domain/decision.py:388-399`, appended public/neutral/trust-free speak write `src/socius_engine/orchestrator/gatekeeper.py:180-233`, residual R3/R4/R5 repair table `turn_envelope.py:344-383`, bridge capture `examples/bridge/server.py:1081-1102,1923-1937,2126-2142`; cited tests exist (`tests/unit/test_d95_dialogue_any_action.py:273,412`; `tests/unit/test_d95_bridge_rejections.py:31,137`) and pass (21 passed in the two D95 unit files). TD-287 "done" evidence verified: `capture_rejections`/`rejection_excerpt_chars` fields on `DemoBridge` (`server.py:1081-1102`), `/api/health` (`:1269-1270`), CLI `--capture-rejections` default off and `--rejection-excerpt-chars` (`:1923-1937`), shared `_apply_capture_settings` (`:2126-2139`) called on replay (`:1966`) and live (`:2147`), explicit-zero test `test_d95_bridge_rejections.py:185`; all five cited test lines match the named tests. D95 merge diff confirms `43 files changed, +64,415/−651`, audited commit `95c5824` is an ancestor of `main`. |
| TD register scope: new candidates TD-296..TD-300 | **PASS** (as recorded candidates, not changed) | New rows all `**candidate**` (not implemented/deleted without approval): TD-296 dead `names.get(f"a:{norm}")` at `context_builder.py:642-644` (same pattern as TD-283 at `:673-676`) verified in source; TD-297 repeated participant/stimulus loop in `tick_turns.py:113-240` (third copy; `SPEAK_TO` `:121`, `IMPROVISE` `:161`, appended dialogue `:198-240`) verified; TD-298 duplicated `appended_speech` comprehension at `turn.py:529-532` and `:1112-1115` verified; TD-299 duplicate `0..8192` bounds at `examples/bridge/server.py:1090-1091` and `:2133-2135` verified; TD-300 inline `a:/l:/i:/t:` strip at `context_builder.py:633` and `"decyzja"` fallback at `turn_envelope.py:369` (and `:472`) verified. No prior candidate was deleted, re-statused or given a new decision: all 47 carried-row edits keep the `**candidate**` status cell. |
| TD register scope: 47 reference refreshes | **PASS** (with one minor pre-existing stale ref in a touched row) | All 544 `path:line` / `sed` citations in the live table checked for bounds; 9 out-of-bounds remain, all pre-existing: TD-076 (`turn.py:1298-1309`) and TD-127 (`tick_engine.py:1178-1203`) are expressly disclosed as unrepaired pre-D95 debt (files are 1124 / 762 lines), TD-088 (`conformance.py:390`), TD-285 (`test_d50_dialogue.py:273`) are in untouched rows, and **TD-271** (`tick_engine.py:790`, touched row) was already stale at `:789` before this cleanup (base file 761 lines). For the 98 shifted citations in the 47 changed removed-carried rows, content comparison of base `45a9a67^1` vs `HEAD` matched 90 exactly; the 8 content differences are the documented D95 changes (`_base_actions` → `_action_writes` in TD-063/TD-139, range extensions in TD-074/TD-079/TD-183/TD-250 covering the same functions after D95 insertions). Spot-checked D95-updated evidence is correct: TD-063/TD-139 `gatekeeper._action_writes` (`gatekeeper.py:236`), TD-074 `/dialogue` branch (`validators.py:344-346`), TD-079 raw-intent pairs (`turn.py:459-460,518-519`), TD-278 `__all__` `:390`, TD-283 `context_builder.py:673-676`, TD-290 `gatekeeper.py:306-315`, TD-291 `context_builder.py:789-791,892-917`. |
| Archive / history integrity | **PASS** | Cleanup-D94 review block moved verbatim from main's live `TECH_DEBT.md` to the archive (`block present verbatim in archive: True`, 12,262 chars); TD-266/TD-287 closed rows added in ID order between TD-265/TD-270 and TD-270/TD-273; no archive row removed. Live table counts recomputed: 204 rows = 199 `candidate` + 3 `closed-by-note` + 2 `done` (matches CLEANUP_ANSWERS). Rules section and review section structure preserved. |
| Tests / lint / typecheck / audit | **PASS (gate green) / FAIL (quoted count stale)** | From the worktree: `.venv/bin/ruff check .` → `All checks passed!`; `.venv/bin/ruff format --check .` → `346 files already formatted`; `MYPY_CACHE_DIR=/tmp/chore-d95-audit-mypy .venv/bin/mypy --strict src/socius_engine` → `Success: no issues found in 116 source files`; clean-env `pytest tests/unit tests/contract tests/e2e -q` → `2194 passed, 1 skipped in 18.87s` (loopback skip); D95 focus suites → `21 passed`; `make audit` → `audit: 0 fail, 0 warn, 12 info`, bench rows `stamped 60f97af37ed2e4366cac2cb7ea8d55dd16a6ff4d; only docs/artefacts changed since benchmarks/results/{summary,ablations/summary}.csv` (benchmark-neutral, no re-stamp), but **dead-ref prints `1724 path-like tokens checked in 33 docs; 26 allowlisted/historical`**, not the `1729` quoted in `CLEANUP_ANSWERS.md` and `TECH_DEBT.md` (`main` baseline CLEANUP_ANSWERS had 26 path tokens vs 21 in the committed file — the quoted run predates commit `9196bd9`). Integration/concurrency not re-run: diff is docs/register/archive-only; no `src/` or test change. |

## Blockers

1. **Stale quoted `make audit` output (docs-only, evidence accuracy).** `CLEANUP_ANSWERS.md`
   ("Tests / audit") and `TECH_DEBT.md` (cleanup-D95 "Deterministic review" sentence) both quote
   `dead-ref 1729 path-like tokens checked in 33 docs; 26 allowlisted/historical`; on the committed
   tree (`9196bd9`) `make audit` prints `1724 path-like tokens checked in 33 docs; 26
   allowlisted/historical`. This is the exact self-referential drift from running the audit before
   the final `CLEANUP_ANSWERS.md` commit; the other 12 info lines, the `0 fail, 0 warn` result and
   the bench stamps are correct.

2. **Minor register inaccuracy in a touched row (non-blocking quality item, same docs-only fix
   surface).** TD-271's refreshed citation `tick_engine.py:641,790` retains a pre-existing
   out-of-bounds line (`tick_engine.py` is 762 lines at `9196bd9`; base `45a9a67^1` was 761 and the
   old citation `:789` was already beyond EOF). The row was edited by this cleanup, so the
   out-of-bounds citation should not be mechanically carried forward without correction or a
   pre-existing-stale note (like TD-076/TD-127).

No source, test, benchmark, schema, API, dependency, generated artefact, thesis, DOCX or scope
blocker was found, and none of TD-266/TD-287/TD-296..TD-300 was found to be unsupported.

## Required remediation for this gate

1. In `docs/engineering/CLEANUP_ANSWERS.md` and the cleanup-D95 review block of
   `docs/engineering/TECH_DEBT.md`, replace the stale `1729 path-like tokens` quote with the exact
   current `make audit` output (`1724 path-like tokens checked in 33 docs; 26 allowlisted/historical`
   at the time of the fix — re-run `make audit` after the edit and quote the number it prints on the
   final tree). No source, test, decision, TD-closure, candidate or ref-refresh change is requested.

2. Correct TD-271's `tick_engine.py:790` citation to the actual current line(s) for the intended
   engine report/tick write, or explicitly mark the second citation as pre-existing stale beyond EOF
   (`tick_engine.py` 762 lines) in the same docs-only commit.

Both items are docs/register/archive-only (cleaner-owned files). After the fix, commit
`CLEANUP_ANSWERS.md` / `TECH_DEBT.md` on `chore/d95`, keep the worktree clean and request the next
audit round; merge remains the architect's decision and requires a PASS plus explicit approval.

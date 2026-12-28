# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D95
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d95
Branch: chore/d95
Branch base: main @ bb69866 (`git merge main` -> Already up to date.)
Cleanup commit: 09c92f92aefdb0ed58e1d1ad6b855d643667e39e (register/archive); this CLEANUP_ANSWERS.md is the follow-up commit on chore/d95
Verdict: READY
Benchmark: neutral — no re-stamp (docs/register/archive only)
Waiver: none
```

Gate: **post-merge cleanup of D95** (after the Round D95-R2 feature PASS at `95c5824`, merge
`45a9a67`, merge record `ab0654c`, worktree record `bb69866`). Worktree `.worktrees/chore-d95`,
branch `chore/d95`, synced with `main` (`bb69866`; `git merge main` -> `Already up to date.`).
`bash automation/workflow/gate-root.sh --status` reports `Gate: D95`, `Lifecycle: cleanup`,
`Branch: chore/d95`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d95`,
`Contains main: yes`.

The merged D95 diff (`45a9a67^1..45a9a67`, 43 files, +64,415/−651) is the lower-degradation +
dialogue-on-any-action gate: `AgentDecision.dialogue` is legal on any action and commits as one
appended public/neutral/trust-free `speak` write via `T2_speak` (before the action for `MOVE_TO`;
listener = `PAY_GOLD` target or broadcast; next-tick `AGENT_SPEECH` stimulus wakes witnesses), the
residual R3/R4/R5 schema repair table, the TD-287 demo-bridge `--capture-rejections` /
`--rejection-excerpt-chars` rider with replay-zero preservation, and unambiguous display-name -> key
target repair; plus the prompt clause/`API.md`, test files, the D95 manifest/pair/mock-restamp
artefacts (`benchmarks/results/**`) and `AUDIT_ANSWERS.md`/`AUDIT_REPORT.md`. No dependency/lockfile,
migration, `world/`, `scenarios/`, thesis/DOCX, `benchmarks/harness/`, `tools/` or contract
(`TASKS.md`/`BACKLOG.md`/`README.md`) change in the feature diff.

## Clarification / decisions

The deterministic review found that every D95-added or changed `src/` symbol is live or test-pinned
(`ruff check`/`mypy --strict` clean; `rg`/AST inspection of every added symbol) and identified five
D95 cleanup candidates plus the two already-resolved live-run rows below. **The approval-queue write
is denied in this worktree** — `test -w .runtime/approvals` -> not writable;
`node automation/workflow/approvals.mjs request --role cleaner --blocking ...` ->
`Error: EPERM: operation not permitted, open
'/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D95.jsonl'` (same constraint as
cleanup-D37/D47/D53..D58/D62/D68/D73/D78/D80/D81/D93/D94). Therefore **no ambiguous deletion or
refactor was attempted**: every new question below is recorded as `candidate` in
`docs/engineering/TECH_DEBT.md` and needs an architect answer via the queue when writable.

| TD | Question / intent (architect decision needed) | Decision | Rationale |
|---|---|---|---|
| TD-266 | Systematic S1 `E_SCHEMA_TYPE: dialogue requires action SPEAK_TO` failure class + `payload_excerpt: null` on schema rejections — resolved? | **done (resolved by merged D95)** | D95-D2 legalises decision-level `dialogue` on any action and commits it as an appended `speak` write (`gatekeeper.py:180-233`), D95-D3.1 adds the deterministic R3/R4/R5 repair table (`turn_envelope.py:344-383`), and D95-D3.2 exposes bridge rejection capture; the recorded pair went 3.28 % -> 0.19 % degraded turns with that `E_SCHEMA_TYPE` class 96/15 -> 0/0, pinned by `test_d95_dialogue_any_action.py:273,412` and `test_d95_bridge_rejections.py:31,137`. Row moved to the archive closed rows. |
| TD-287 | Demo bridge had no `--capture-rejections` flag so live traces carried `payload_excerpt: null` — resolved? | **done (resolved by merged D95)** | D95-D3.2 adds `capture_rejections`/`rejection_excerpt_chars` to `DemoBridge` and `/api/health`, CLI `--capture-rejections` (default off) and `--rejection-excerpt-chars` (0..8192), and shared `_apply_capture_settings` on live and replay preserving explicit `0`; pinned by `test_d95_bridge_rejections.py:31,45,80,137,185`. Row moved to the archive closed rows. |
| TD-296 | Delete the unreachable `names.get(f"a:{norm}")` fallback in D95 `ContextBuilder.resolve_display_target` (same dead pattern as TD-283)? | **candidate (not changed)** | `_observer_name_map` keys are normalised bare keys; deletion is a source edit needing an architect decision (queue `EPERM`). Keep or remove together with TD-283 in a future code gate. |
| TD-297 | Consolidate the third near-identical participant-read/stimulus block in `tick_turns._ingest_speech_stimuli`? | **candidate (not changed)** | Source refactor (extract one participant->stimulus helper) needs approval; all three paths are pinned. |
| TD-298 | Extract the duplicated `appended_speech` dict comprehension in `turn.py`'s two report builders? | **candidate (not changed)** | Internal duplication, same class as TD-079; helper extraction is a source refactor needing approval. |
| TD-299 | Consolidate the repeated `0..8192` rejection-excerpt bounds check + defensive `getattr` in `examples/bridge/server.py`? | **candidate (not changed)** | Examples-only maintenance duplication (Settings already bounds the field); examples edit needs approval. |
| TD-300 | Consolidate D95's inline `a:/l:/i:/t:` strip and `"decyzja"` rationale fallback with existing normalisers/fallbacks? | **candidate (not changed)** | Small source simplification extending TD-221/TD-284; needs approval. |
| Shifted refs | Did D95 move active candidate citations? | **refreshed (mechanical delta)** | Exact old -> new list recorded in the cleanup-D95 review section of `TECH_DEBT.md`; D95-split `gatekeeper._base_actions` body now cited as `gatekeeper._action_writes` (TD-063/TD-139); TD-074 now notes D95-D2.4's `/dialogue` pointer branch; TD-079 pair refs corrected to current `turn.py:459-460,518-519`; TD-278 `__all__` entry corrected from stale `:380` to `:390`; TD-192/TD-218 stale sed ranges corrected. Historical `Dxx-shifted from` chains were left as recorded; pre-existing beyond-EOF TD-076/TD-127 refs remain unrepaired (now `turn.py` 1124 lines, `tick_engine.py` 762 lines). |
| Existing candidates | prior open rows | **candidate (unchanged decisions)** | Cleanup-D95 provides no new approval for any prior candidate. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md` (`09c92f9`):
  - Closed **TD-266** and **TD-287** as `done` (D95-resolved; evidence added) and moved both rows
    to `docs/engineering/archive/TECH_DEBT-HISTORY.md` closed rows in ID order.
  - Registered **TD-296..TD-300** as `candidate` (all not changed; approval queue unwritable).
  - Updated D95-affected evidence in **TD-063**, **TD-074**, **TD-079**, **TD-139**, **TD-192**,
    **TD-218**, **TD-278**, **TD-283**; refreshed D95-shifted line/sed refs in 47 active rows
    (exact old -> new map in the cleanup-D95 review section).
  - Removed the cleanup-D94 review block from the live register and appended the cleanup-D95 review
    section. Live table: **204 rows** = 199 `candidate` + 3 `closed-by-note` + 2 `done`; archive
    closed rows: **90** (was 88; TD-266/TD-287 added).
- `docs/engineering/archive/TECH_DEBT-HISTORY.md` (`09c92f9`): added TD-266 and TD-287 `done` rows
  in ID order; appended the cleanup-D94 review block verbatim with its heading.
- `docs/engineering/CLEANUP_ANSWERS.md`: this cleanup-D95 handoff (follow-up commit on `chore/d95`
  above `09c92f9`).
- **No `src/`, `examples/`, test, tooling/harness, benchmark, dependency, generated-artefact,
  fixture, thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or
  `AUDIT_ANSWERS.md` change, and no source deletion/refactor or public API/schema change.**

## Why safe

- The cleanup diff is docs/register/archive-only; `make audit` reports both bench rows
  `stamped 60f97af37ed2e4366cac2cb7ea8d55dd16a6ff4d; only docs/artefacts changed since
  benchmarks/results/{summary,ablations/summary}.csv` — benchmark-neutral, no re-stamp needed.
- No production symbol, test, query or harness behaviour changed; no candidate was deleted or
  refactored without approval (approval queue unwritable — `EPERM`).
- Row closures are backed by merged D95 code + tests + the recorded pair evidence and the Round
  D95-R2 PASS (`95c5824`), verified against `45a9a67`; the archive lost no history, and the D94
  review block was moved verbatim.

## Tests / audit

Run in `.worktrees/chore-d95` (branch `chore/d95`, base `main` @ `bb69866`; `git merge main` ->
`Already up to date.`), after the register/archive edits:

- `bash automation/workflow/gate-root.sh --status` -> `Gate: D95`, `Lifecycle: cleanup`,
  `Branch: chore/d95`, `Contains main: yes`, `Clean: yes`.
- `.venv/bin/ruff check .` -> `All checks passed!`
- `.venv/bin/ruff format --check .` -> `346 files already formatted`
- `MYPY_CACHE_DIR=/tmp/chore-d95-mypy .venv/bin/mypy --strict src/socius_engine` ->
  `Success: no issues found in 116 source files`
- `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract
  tests/e2e -q -o addopts="" -p no:cacheprovider` -> `2194 passed, 1 skipped in 18.80s` (the named
  loopback-bind skip).
- `make audit` -> `audit: 0 fail, 0 warn, 12 info` (dead-ref `1724 path-like tokens checked in 33
  docs; 26 allowlisted/historical`; both bench rows `stamped
  60f97af37ed2e4366cac2cb7ea8d55dd16a6ff4d; only docs/artefacts changed since` the summaries;
  gate-status README block matches 135 closed gates).
- `bash automation/workflow/check-role-scope.sh cleaner main` -> `check-role-scope: OK (cleaner,
  base=main)`; `git diff --check` clean.
- `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi, so they
  were not run; `rg`/AST inspection of every D95-added or changed symbol was used instead.
- Integration/concurrency suites were not re-run in cleanup (docs/register/archive-only diff; no
  `src/` or test change).

## Audit remediation (cleanup-D95-R1)

Round `cleanup-D95-R1` returned PARTIAL on two docs-only evidence findings; both are remediated in
this docs-only follow-up (no source, test, benchmark, closure, candidate or ref-refresh change):

- **Stale quoted audit count:** the quoted `make audit` dead-ref count in this file and in the
  cleanup-D95 review block of `TECH_DEBT.md` now matches the run on the final committed tree
  (`1724 path-like tokens checked in 33 docs; 26 allowlisted/historical`, `audit: 0 fail, 0 warn,
  12 info`, both bench rows still benchmark-neutral).
- **TD-271 out-of-bounds citation:** the mechanically shifted second citation (`:790`, already
  beyond EOF at 762 lines) is corrected to `:761`, the end-of-tick trace-report write; `:641`
  remains the commit-stage seal. The cleanup-D95 review block records the correction.

## Remaining candidates

- New D95 candidates: **TD-296..TD-300** (see table above; all `candidate`, awaiting an architect
  decision via the approval queue when writable).
- D95-affected prior candidates: **TD-063** / **TD-139** (`_base_actions` body now `_action_writes`),
  **TD-074** (residual `action.dialogue` scan gap; decision-dialogue pointer closed by D95-D2.4),
  **TD-079** (D95 adds a duplicated `appended_speech` assembly; new TD-298), **TD-283** (new twin in
  `resolve_display_target`, TD-296), **TD-192**/**TD-218**/**TD-278** (evidence refs corrected),
  plus all other open `candidate` rows (TD-008..TD-295 not resolved here).

## Handoff

CLEANUP READY — commit `bc5630f5f55ca4d5a3de54ef715ee7dda6100b98` (cleanup-D95-R1 remediation on
`chore/d95`; the register/archive commit is `09c92f92aefdb0ed58e1d1ad6b855d643667e39e`; this
`CLEANUP_ANSWERS.md` handoff update is the follow-up commit on `chore/d95`). Auditor:
audit against `TECH_DEBT.md` and this file. Architect/human: answer the TD-296..TD-300 candidates
when the approval queue is writable; no `src/`/test change was made and no merge or push was
performed by the cleaner.

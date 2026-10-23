# AUDIT_REPORT

Gate: cleanup-X2
Commit: eef651a017d6ee653386591c337850b6ac7288ee
Verdict: PARTIAL
Ready for merge: no
Benchmark: neutral — cleanup-X2 (no re-stamp)
Waiver: none

> Cleanup audit round 1 (`/audit-cleanup cleanup-X2`), 2026-10-23. Supersedes the Round-42 report in
> git history. Read-only audit: no `src/**`, `tests/**`, `bench/**`, `benchmarks/**`, `world/**`,
> `scripts/**`, `Makefile`, DOCX, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md` or `CLEANUP_ANSWERS.md`
> was edited. Only this file was written. Nothing was merged or pushed.
>
> **Verdict.** The cleanup diff itself is safe: every changed file maps to an approved `done` TD
> entry, every removed symbol is unreferenced, the one `bench/**` edit is identity-preserving (proven
> by execution below), and no behavioural/API/schema/dependency/artefact/thesis/DOCX change is in it.
> The gate is **PARTIAL, not PASS**, because (a) the chore branch no longer contains current `main`,
> which fails `preflight` and `scripts/merge-gate.sh`, and (b) the `bench/**` change has no in-tree
> test proving identity, which the benchmark-neutral policy requires.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `.worktrees/chore-x2-s2-contract` (from `TASKS.md`) |
| Branch | `chore/x2-s2-contract` (from `TASKS.md`) |
| Audited commit (branch HEAD) | `eef651a017d6ee653386591c337850b6ac7288ee` |
| Cleanup code commit | `ead0adb4c8d2b77886ebbaf03aab78a8f6394293` (`CLEANUP_ANSWERS.md` status block) |
| Evidence commits | `032e67a`, `11b19f9` (docs only) |
| `main` at audit start / end | `845df6f` → `9c6aa52` (main moved during the audit; see B1) |
| Merge base | `845df6ff6df37786f839270ec0b4900dfd848e1a` |
| `git status --porcelain` | empty at start and before this commit |

`TASKS.md` has the required `Worktree:` / `Branch:` header. Its `Gate status` line reads
`cleanup-ready`, **not** `cleanup-audit`, and it records no cleanup commit — see B3.

## 2. Commands run (exact)

Run from `.worktrees/chore-x2-s2-contract`. The in-repo `.runtime/cache` is read-only in this
sandbox, so `make` was given `UV_CACHE_DIR=/tmp/audit-uv-cache` (the same environment workaround
recorded in Round 42); repository content was not modified.

| Command | Output |
|---|---|
| `make UV_CACHE_DIR=/tmp/audit-uv-cache audit` | `audit: 0 fail, 1 warn, 8 info` |
| `RUFF_CACHE_DIR=/tmp/audit-ruff make UV_CACHE_DIR=/tmp/audit-uv-cache lint` | `All checks passed!` / `142 files already formatted` |
| `MYPY_CACHE_DIR=/tmp/audit-mypy make UV_CACHE_DIR=/tmp/audit-uv-cache typecheck` | `Success: no issues found in 47 source files` |
| `uv run pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `251 passed in 2.16s` |
| `uv run pytest tests/integration -o addopts="" -q -p no:cacheprovider` | `45 passed in 13.57s` |
| `uv run pytest tests/concurrency -o addopts="" -q -p no:cacheprovider` | `6 passed in 36.62s` |
| `uv run pytest tests/unit -k "ab_external or synthesizer or prompt_fixes or turn"` | `28 passed, 210 deselected` |
| `scripts/preflight.sh` (from `main`) | **`1 fail, 1 warn`** — `worktree does not contain main` (B1) |
| `git merge-base --is-ancestor main HEAD` | rc=1 (`DOES NOT contain main`) |
| `git diff --stat main...HEAD` | 6 files (see §3) |
| `git diff main...HEAD -- src \| grep '^+'` | only `+from uuid import uuid4` |
| `rg -nw "build_turn\|_turn_id\|_unused\|fallback_decision\|build_messages\|context_tokens_of"` over repo | no code hits (only TD/answers prose) |
| `git merge-base --is-ancestor 8172211 HEAD` | rc=0 (artefact stamp is an ancestor) |
| `sha256sum "docs/thesis/… .docx"` vs `git show main:…` | both `49140a76d730de276d804658e40fb2e710aacdbc28955329a7d6309c1512c440` |

Notes:

- The first `tests/integration` run hit `ConnectionRefusedError` in 44 fixtures while Neo4j was not
  yet reachable; the immediate re-run (same command) was `45 passed`. The transient failure is a
  cold-start/Testcontainers artefact, not a branch finding.
- The single `audit` WARN is the TD-010 DOCX mtime artefact: the DOCX bytes are identical to `main`
  (`sha256 49140a76…`). The two bench rows are INFO
  (`benchmark-neutral cleanup since 8172211…`), not FAIL — the TD-013 policy is in effect.

## 3. Diff scope and TD mapping

`git diff main...HEAD --numstat`:

| File | Change | Approved TD item |
|---|---|---|
| `src/socius_engine/orchestrator/synthesizer.py` | 1+/24− — removes `_turn_id`, `build_turn`, `_unused`, `MemorySynthesizer._validator`, `ValidatedTurn`/`UUID`/`GrammarValidator` imports | **TD-001**, **TD-012** (`done`) |
| `src/socius_engine/orchestrator/turn.py` | 0+/23− — removes `fallback_decision`, module-level `build_messages`, `context_tokens_of`, `WaitAction` import | **TD-002** (`done`) |
| `bench/ab_external.py:355` | 1+/1− — `_assemble` loop `("ab-armB-final","ab-armB-s2-final",ARM_B_DIR,ARM_B_S2_DIR)` → `(ARM_B_DIR,ARM_B_S2_DIR)` | **TD-003** (`done`) |
| `tests/unit/test_ab_external.py` (new, 69 lines) | `test_restamp_changes_only_the_digest` (`:48`) | **TD-004** (`done`) |
| `docs/engineering/TECH_DEBT.md` | register created/updated, TD-001–016 + decisions | Cleaner-owned record (allowed) |
| `docs/engineering/CLEANUP_ANSWERS.md` | scope, decisions, commands, handoff | Cleaner-owned evidence (allowed) |

No other file is in the diff: no `docs/thesis/**`, no DOCX, no `benchmarks/**`, `traces/**`,
`world/**`, `scripts/**`, `pyproject.toml`, `.github/**`, `Makefile`, `TASKS.md`, `BACKLOG.md`,
`AUDIT_ANSWERS.md`. Removed lines are ≥ all `src` changes; the only added `src` line is an import
(`from uuid import uuid4`, replacing `from uuid import UUID, uuid4`).

## 4. Evidence by TD item

| Task | Verdict | Evidence |
|---|---|---|
| **TD-001** `build_turn`/`_turn_id`/`_unused` | **PASS** | `src/…/synthesizer.py:284` (`validated_actions_for`) is the live path and is untouched; repo-wide `rg -w` finds no code caller, no `getattr`-style dynamic use; `__all__` (`synthesizer.py:29`) unchanged. Guard is call-graph evidence + full suites (251/45/6 green), not a behavioural test — dead code cannot have one. |
| **TD-002** `fallback_decision`/`build_messages`/`context_tokens_of` | **PASS** | `src/…/turn.py:82` (`normalise_decision_payload`), `:37` `__all__` unchanged; no callers anywhere; degradation path returns an `AgentTurnReport` and is covered by the passing suites. |
| **TD-012** `_validator` | **PASS** | No `_validator` reader in `src/`, `tests/`, `bench/`; S2 validation still via module-level `validate_system2_proposal` (`synthesizer.py:73`) and `test_synthesizer.py` passes. |
| **TD-003** `_assemble` dedupe | **PARTIAL** | `bench/ab_external.py:355`; constants `:71-72` show `ARM_B_DIR == "ab-armB-final"`, `ARM_B_S2_DIR == "ab-armB-s2-final"`, so the old tuple was `a,b,a,b` → now `a,b`. Identity proven **by execution** in a `/tmp` copy with real recompute: `_recompute_arm_metrics` is idempotent (`1st==2nd: True`) and old-sequence vs `_assemble` produced byte-identical `ab-summary.json`, `ab-armB-final/summary.json`, `ab-armB-s2-final/summary.json` (all three hashes equal). **But no test in the tree covers `_assemble`/`_recompute_arm_metrics`** (`rg "_assemble" tests` → only `_restamp_trace` is imported) → B2. |
| **TD-004** `_restamp_trace` test | **PASS** | `tests/unit/test_ab_external.py:48`; passes unmutated; fails under two injected regressions: (mut A) restamp does not recompute → `assert 1 == 0` at `:55`; (mut B) digest recomputed but nested `error_detail` clobbered → assertion at `:59`. So it fails if the checksum-only guarantee is removed. |

## 5. Behavioural / API / schema / dependency / artefact checks

| Check | Result |
|---|---|
| Behavioural `src` change | **None.** `src` diff is deletions plus one import line. `validated_actions_for`, `validate_system2_proposal`, `maybe_spawn`, `normalise_decision_payload` all present; suites green. |
| Public API change | **None.** `turn.__all__` (`:37`) and `synthesizer.__all__` (`:29`) unchanged; removed names were unexported and unreferenced. |
| Schema / domain change | **None.** `src/socius_engine/domain/**` not in the diff; digests, `TickReport`, `RejectedAttempt` untouched. |
| Dependency change | **None.** `pyproject.toml` / lock not in the diff; TD-008 upgrade stays a candidate for its own gate. |
| Generated artefacts | **None.** `benchmarks/results/external/ab-summary.json` unchanged; stamp `8172211` is an ancestor of HEAD; `audit` reports the bench rows as benchmark-neutral INFO. `_assemble` was exercised only in `/tmp` copies, never on the tracked tree. |
| Thesis / DOCX | **None.** No `docs/thesis` change; DOCX sha256 identical to `main`. The audit WARN is the TD-010 mtime artefact. |
| Waiver | **None** in `TASKS.md`; the cleaner claims none. Benchmark-neutral policy applies instead of a waiver. |
| Parked work implemented early | **None.** D15/D16/D18/D19, TD-005/TD-008/TD-009/TD-011/TD-014/TD-015 are recorded, not implemented; scope stayed inside the cleanup. |

## 6. Blockers

**B1 — branch is not synced with current `main` (hard, process).** `main` advanced from `845df6f`
to `9c6aa52` after the cleaner's last merge (`169262b`). `git merge-base --is-ancestor main HEAD`
fails; `scripts/preflight.sh` run from `main` reports `FAIL worktree does not contain main`. The
main-side delta is `.pi/prompts/cleaner/remediate.md`, `.pi/roles/cleaner.md`, `scripts/role.sh`,
`docs/engineering/WORKFLOW.md`; `scripts/merge-gate.sh` tolerates only
`scripts/(merge-gate|preflight).sh`, `docs/engineering/WORKFLOW.md`, `.vscode/tasks.json`, so the
gate would exit 1 with “branch does not contain current main; merge/rebase main first”.

**B2 — the `bench/**` change has no in-tree identity test (gate criterion).** `WORKFLOW.md`
(“Benchmark-neutral cleanup”) requires that “any `bench/**` change has a test proving
identity/output preservation”. The diff changes `bench/ab_external.py:355`, but the added test covers
`_restamp_trace` — a function this diff does not modify — not `_assemble`. The cleaner's rationale
calls it “the analogous rewrite”; analogous is not a proof. (The auditor's execution proof in §4
confirms the output is identical, so the risk is low, but the criterion is unmet by the tree.)

**B3 — the gate is not formally open.** `TASKS.md` still reads `Gate status: cleanup-ready` and does
not record the cleanup commit. `WORKFLOW.md` step 7: the architect sets `Gate status: cleanup-audit`
and records the commit before the auditor verifies.

**B4 — evidence inaccuracies in `CLEANUP_ANSWERS.md` (must be corrected, not blocking on merit).**
1. “`141 files already formatted`” — the audited tree reports `142`; the merged-main
   `scripts/prepare-worktree-sandbox.py` is the extra file, so the number is stale for this tree.
2. “a second pass is a no-op and does not rewrite the file” — `_restamp_trace` always calls
   `write_text`; the test proves the **bytes** are unchanged, not that the file is untouched.
3. “`tests/unit/test_ab_external.py` covers the analogous rewrite being a no-op” — it covers
   `_restamp_trace`, not `_recompute_arm_metrics` (that is B2).

## 7. Required remediation for this gate

1. **Sync the chore branch with `main`**: `git -C .worktrees/chore-x2-s2-contract merge main`, resolve
   conflicts if any, then re-run `make audit`, `ruff`, `mypy --strict`, unit/contract/e2e,
   integration and concurrency and confirm `git merge-base --is-ancestor main HEAD` succeeds and
   `scripts/preflight.sh` is `0 fail`. Then request the re-audit.
2. **Cover the `bench/**` change**: add a test (e.g.
   `tests/unit/test_ab_external.py::test_assemble_preserves_output`) that runs the old 4-entry
   sequence and `_assemble` on two temp copies of a fixture base and asserts identical arm summaries
   and `ab-summary.json`; or revert TD-003 to `candidate`. Do not touch `benchmarks/results/**`.
3. **Architect**: set `Gate status: cleanup-audit` in `TASKS.md` and record the cleanup commit
   (`ead0adb`) plus the audited tree (`eef651a`), then re-request the audit.
4. **Cleaner**: correct the three statements in `CLEANUP_ANSWERS.md` listed in B4.

No README change is required: the X2 status row (`README.md:42`) is already present and states the
accepted numbers, and a cleanup gate adds no new status row. No new scope is authorized; D15/D16 and
TD-014/TD-015 remain parked.

## 8. Scope and conduct check

- Only `docs/engineering/AUDIT_REPORT.md` was written; no source, test, bench, benchmark, world,
  script, Makefile, DOCX, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md` or `CLEANUP_ANSWERS.md` edit.
- Nothing was merged or pushed; no worktree was created or removed; no code was cleaned or refactored.
- No parked roadmap item was promoted or implemented in this diff.

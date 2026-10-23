# Tech debt register

Owner: **Cleaner** (`.pi/roles/cleaner.md`). Readers: Architect, Auditor. This is not a feature
backlog and it is not authorization to refactor. `docs/engineering/BACKLOG.md` is for product ideas; this file is
for cleanup candidates that need a human decision.

Status values: `candidate`, `approved`, `in-progress`, `done`, `rejected` (with reason).

| ID | Path / area | Finding | Evidence | Risk | Status |
|---|---|---|---|---|---|
| TD-001 | `src/socius_engine/orchestrator/synthesizer.py` (old 292–309) | `build_turn`/`_turn_id`/`_unused` never called; `build_turn` is a superseded duplicate of the live `validated_actions_for` commit path | `vulture` 100% on `_unused`; `rg -w` no callers in `src/`, `tests/`, `bench/`, docs; `TASKS.md:962` calls it unused and `:977` records `validated_actions_for` as the accepted fix | low | **done** — removed; no future-task reference |
| TD-002 | `src/socius_engine/orchestrator/turn.py` (old 569–589) | `fallback_decision`, `build_messages`, `context_tokens_of` never called; `build_messages` duplicates `_prepare` inline and `context_tokens_of` returns `len(ctx.nodes)`, not tokens | `vulture` 60%; `rg -w` no callers; live degradation returns an `AgentTurnReport` (`turn.py:506–518`, `tick_engine.py:247–255`); inline messages at `turn.py:188–190` | low | **done** — removed; no future-task reference |
| TD-003 | `bench/ab_external.py:355` | `_assemble` iterated `("ab-armB-final", "ab-armB-s2-final", ARM_B_DIR, ARM_B_S2_DIR)`; the last two are the same strings, so each summary was recomputed and rewritten twice | merged X2 diff; constants at `bench/ab_external.py:71–72` | low | **done** — loop deduped to `(ARM_B_DIR, ARM_B_S2_DIR)`; output unchanged |
| TD-004 | `bench/ab_external.py::_restamp_trace` | Checksum-only rewrite had no test, although its docstring promises that no other field changes | `rg` no test reference; added `tests/unit/test_ab_external.py` | low | **done** — test asserts only `recorded_digest` changes, diagnostics survive, second pass is a no-op |
| TD-005 | `src/socius_engine/orchestrator/tick_engine.py:72` | `run_tick(..., deadline_ms=5000)` is never read | `vulture` 100%; architecture part 2 (`docs/engineering/architecture/part2-orchestrator.md:84,93,95,103`) specifies the signature; no `BACKLOG.md`/`TASKS.md` entry schedules tick-budget enforcement today | n/a | **rejected** — deliberate removal declined: it is the documented `run_tick` interface and the architect states tick-budget enforcement is parked work (not yet an explicit backlog item), so it is not dead code |
| TD-006 | `pyproject.toml:26` | `deptry` DEP002: `python-dotenv` declared but “not used” | `config/settings.py:17` uses `SettingsConfigDict(env_file=".env")`, which `pydantic-settings` serves through `python-dotenv` | none | **rejected** — tool false positive; removing it would break `.env` loading |
| TD-007 | `bench/**` | `deptry` DEP003 (`socius_engine` transitive), DEP004 (`testcontainers` dev dependency) and DEP001 (`from metrics import …` in `bench/ab_external.py:33`) in bench scripts | `bench/*.py` are repo-run scripts importing the project package and sibling script modules; `testcontainers` is used by bench/scale and integration tooling | none | **rejected** — tool false positive for scripts/dev-only imports and sibling modules |
| TD-008 | `pyproject.toml` dev dependencies | `pip-audit`: `pytest 8.4.2` → `PYSEC-2026-1845`, fixed in `9.0.3` | `pip-audit --progress-spinner off` (2026-10-23, re-confirmed in the chore worktree) | medium (dev only) | **candidate** — dependency upgrade needs its own gate; not a cleanup edit |
| TD-009 | `bench/ab_external.py::_run` | `TraceWriter` is closed only on the happy path; the `finally` closes the driver/models, so an exception mid-run can leave the trace writer unflushed | merged X2 diff | low | **candidate** — behavioural change; record only |
| TD-010 | `docs/thesis/README.md` links; DOCX freshness | Fresh worktree: `make audit` reports 2 link FAILs because the gitignored `.pages`/PDF are absent, and a DOCX freshness WARN because checkout order stamps `tools/pages_to_docx.py` 14 ms newer than the DOCX | `audit_repo.py` link/freshness checks; `main` has the files and no WARN | none | **rejected** — environment artefact, not a repo finding; ignored binaries restored with `cp -p` from `main`, DOCX untouched. In the chore worktree the DOCX WARN persists (checkout stamps all files in the same second; DOCX bytes are identical to `main`, sha256 `49140a76…`), link FAILs are gone |
| TD-011 | `src/socius_engine/orchestrator/turn.py:163,216` | `_repeated_dialogue` / `_last_said` are never called from `src/`; only `tests/unit/test_prompt_fixes.py` invokes the method, so the documented P1-5 “exact repeat within 5 ticks → `E_REPEATED_DIALOGUE`” gate (`PROMPT_FIXES.md:68–78`) is not wired into the turn path | `vulture` 60%; `rg -w` finds only the definition and one test; `E_REPEATED_DIALOGUE` exists in `domain/errors.py:84` with no producer; commit `66bdf7d` message claims P1-5 “partial” | medium (behavioural gap, not dead code) | **candidate** — not deleted: it encodes intended behaviour. Human decision: leave the code and the test untouched; the architect must schedule the wiring as a feature change (behaviour change belongs in `TASKS.md`, not a cleanup edit) |
| TD-012 | `src/socius_engine/orchestrator/synthesizer.py:127` | `MemorySynthesizer._validator` (`GrammarValidator()`) was constructed and never used; S2 validation goes through the module-level `validate_system2_proposal` | `vulture` 60%; `rg` no `_validator` reader; no docs/task reference | low | **done** — approved by the human and removed together with the then-unused `GrammarValidator` import |
| TD-013 | `tools/audit_repo.py::check_bench_artifacts` vs. any cleanup commit | The bench gate fails (`artefacts predate code changes since 8172211`) for **any** `src/`/`tests/`/`bench/` change after the artefact stamp, including a non-behavioural dead-code removal; the checker cannot distinguish behavioural from non-behavioural diffs, and the cleaner may not re-stamp `benchmarks/results/**` | `make audit` on cleanup commit `ead0adb` → `2 fail` (`summary.csv`, `ablations/summary.csv`); `git diff --name-only 8172211..HEAD -- src tests bench` = 2 removals + 1 new test; the Round-39 waiver lapses only for *behavioural* `src/**` changes | medium (process, not code) | **candidate** — needs an architect decision: record a one-off waiver (same form as Round 39) that dead-code removal does not lapse the artefact stamp, or batch cleanup edits into the next code gate and re-stamp there. Not fixable from the cleaner role |

Rules:

- A finding must name the file/line and the tool or diff that suggested it.
- “Unused” from `vulture`/`ruff` is a candidate, not a deletion order.
- Never list generated artefacts (`benchmarks/results/**`, `traces/**`, `docs/*.docx`, `world/**`) as
  cleanup targets; they are regenerated, not refactored.
- Behaviour changes belong in `docs/engineering/TASKS.md`, not here.

---

Last review: **cleanup of merged X2** on `chore/x2-s2-contract` (post-merge PASS, Round 42).

Decisions taken in this review (human-approved): keep and commit TD-001–TD-004; remove TD-012;
record TD-011 (unwired P1-5 repeat-dialogue gate) for the architect; record TD-005/TD-009/TD-008 as
unchanged. Full file list, commands and commit SHA: `docs/engineering/CLEANUP_ANSWERS.md`.

- TD-013 resolved by policy: benchmark-neutral cleanup does not require a waiver or re-stamp.

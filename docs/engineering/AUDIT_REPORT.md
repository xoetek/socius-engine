# AUDIT_REPORT

Gate: cleanup-D94
Commit: 8f0e3ada1f635a00c7f51136b76a95509579f456
Verdict: PARTIAL
Ready for merge: no
Waiver: none
Benchmark: neutral — no re-stamp (docs/register/archive only)

> Round D94-R1 (cleanup) — independent cleanup audit of **cleanup-D94** (post-merge cleanup of
> D94, merge `23f82b9`, feature Round D94-R1 PASS). Contract read from `main`
> (`docs/engineering/TASKS.md`: `Gate: D94`, `Worktree: .worktrees/chore-d94`,
> `Branch: chore/d94`, `Lifecycle: cleanup`, `ImplementerWrite: —`, `Merge commit: 23f82b9`, no
> `Waiver:` header), resolved with `automation/workflow/gate-root.sh --status` →
> `Gate: D94`, `Lifecycle: cleanup`, `Branch: chore/d94`, worktree
> `/Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d94`, `HEAD: 8f0e3ad`,
> `Contains main: yes`, `Clean: yes`; `gate-root.sh --require-clean --require-main` rc=0. All
> evidence was read and all commands were run in this worktree; `main`'s older `AUDIT_REPORT.md`
> was not reused. Cleanup evidence is `docs/engineering/CLEANUP_ANSWERS.md` (`Gate: cleanup-D94`,
> `Verdict: READY`, `Benchmark: neutral — no re-stamp`, `Waiver: none`); `AUDIT_ANSWERS.md` is
> the merged D94 feature evidence and was not used as cleanup evidence. Read-only audit: only
> this report was written and committed on `chore/d94`; no source, test, benchmark, world,
> automation, tool, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `CLEANUP_ANSWERS.md`, `README.md`,
> DOCX or thesis file was edited; nothing was merged or pushed.

---

## Verdict
**PARTIAL**

The cleanup-D94 diff is a pure docs/register/archive cleanup with no behavioural, API, schema,
dependency, generated-artefact, thesis or DOCX change, and all substantive register work checks
out: **TD-265**, **TD-270**, **TD-273** are closed as `done` and archived backed by merged D94
code + tests; **TD-287** is moved into the live table with updated evidence and stays
`candidate`; **TD-288..TD-295** are registered as `candidate`; **TD-134**/**TD-240** evidence
updates are accurate; live rows **201** (`196 candidate`, `3 closed-by-note`, `2 done`) and
archive rows **88** (`80 done`, `8 rejected`, no duplicate IDs; the TD-265/TD-270/TD-273 rows
are the three new `done` rows); all new/changed rows preserve the 6-column table
shape; the removed cleanup-D93 review block is byte-identical to the archived block; `ruff`,
`ruff format --check`, strict `mypy`, unit/contract/e2e (`2173 passed, 1 skipped`) and `make
audit` (`0 fail, 0 warn, 12 info`) are green.

However, three cleaner-owned documentation/evidence accuracy defects remain and must be fixed
before merge (the same class as cleanup-D93 Round D93-R1, which was PARTIAL for a stale audit
count in `CLEANUP_ANSWERS.md`):

1. **Stale `make audit` dead-ref counts.** `docs/engineering/TECH_DEBT.md:234` states the
   worktree `make audit` reported `1668 path-like tokens checked in 33 docs; 26
   allowlisted/historical`. The exact observed output on this HEAD is **`1707 path-like tokens
   checked in 33 docs; 26 allowlisted/historical`** (main `37d8a90` is `1668` checked / `25`
   allowlisted). `docs/engineering/CLEANUP_ANSWERS.md:113` quotes `1702` checked (accurate for
   `d503ad1` under its "before the `CLEANUP_ANSWERS.md` follow-up commit" caveat, but not for
   the audited HEAD `8f0e3ad`, which is `1707`).
2. **Stale archive line citation.** `docs/engineering/TECH_DEBT.md:245` and
   `docs/engineering/CLEANUP_ANSWERS.md:80` cite the archived cleanup-D93 review block at
   `docs/engineering/archive/TECH_DEBT-HISTORY.md:2337-2349`. Those are `main`'s line numbers;
   in this worktree (after the +3 inserted archive rows at `:96-98`) the narrative block is
   **`:2340-2352`** (with its heading at `:2338`).
3. **Contradicted "left untouched" claim for pre-existing stale refs.** `TECH_DEBT.md:244` and
   `CLEANUP_ANSWERS.md:65` say refs already stale before D94 (e.g. TD-076 `turn.py:1295-1301`,
   TD-127 `tick_engine.py:1138-1163`) were "left untouched as pre-existing debt". The same diff
   shifted them (`TD-076`: `turn.py:1295-1301 → :1298-1304`, `:1300-1306 → :1303-1309`;
   `TD-127`: `tick_engine.py:1138-1163 → :1178-1203`), and they remain beyond EOF (`turn.py` is
   1046 lines, `tick_engine.py` is 761 lines). Only TD-274 `context_builder.py:142-152` was
   genuinely unchanged. The claim must be corrected (or the stale refs fixed); the shifted
   out-of-range citations must not be presented as untouched.

No code, test, benchmark, migration, fixture, contract or generated artefact defect was found;
remediation is limited to these cleaner-owned documentation/register/evidence corrections.

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d94` (matches `TASKS.md`) |
| Branch | `chore/d94` |
| HEAD (audited) | `8f0e3ada1f635a00c7f51136b76a95509579f456` (`cleanup(D94): write CLEANUP_ANSWERS handoff`) |
| Cleaner content commits | `d503ad1` (`TECH_DEBT.md`, `archive/TECH_DEBT-HISTORY.md`), `8f0e3ad` (`CLEANUP_ANSWERS.md`) |
| Main at audit | `37d8a90` (`Contains main: yes`; `git merge-base --is-ancestor main HEAD` rc=0) |
| Worktree status | clean (`git status --porcelain` empty; `gate-root.sh --require-clean --require-main` rc=0) |
| Branch diff vs `main` (`main...HEAD`) | 3 files: `docs/engineering/CLEANUP_ANSWERS.md`, `docs/engineering/TECH_DEBT.md`, `docs/engineering/archive/TECH_DEBT-HISTORY.md` (184 insertions, 178 deletions) |
| Forbidden / sensitive-path diff | `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `scenarios/**`, `migrations/**`, `examples/**`, `automation/**`, `.pi/**`, `tools/**`, `Makefile`, `README.md`, `TASKS.md`, `BACKLOG.md`, `AUDIT_ANSWERS.md`, lockfiles, thesis/DOCX → empty |
| Waiver | none (`TASKS.md` has no `Waiver:` header for D94) |
| Benchmark | neutral — cleanup-D94 (no re-stamp) |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Gate preconditions / worktree | **PASS** | `automation/workflow/gate-root.sh --status` → `Gate: D94`, `Lifecycle: cleanup`, `Branch: chore/d94`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d94`, `HEAD: 8f0e3ad`, `Contains main: yes`, `Clean: yes`; `gate-root.sh --require-clean --require-main` rc=0. `git rev-parse HEAD` → `8f0e3ada1f635a00c7f51136b76a95509579f456`; `git status --porcelain` empty; `git diff --check` clean. |
| Diff scope / TD mapping | **PASS** | `git diff --name-status main...HEAD` → `M docs/engineering/CLEANUP_ANSWERS.md`, `M docs/engineering/TECH_DEBT.md`, `M docs/engineering/archive/TECH_DEBT-HISTORY.md` only. Every change maps to approved cleanup register work: TD-265/TD-270/TD-273 closed `done` + archived; TD-287 relocated to the live table and stays `candidate`; TD-288..TD-295 registered `candidate`; TD-134/TD-240 evidence updated; D94-shifted line refs refreshed mechanically with status preserved; cleanup-D93 review block removed from live (verbatim in archive) and cleanup-D94 review appended. `bash automation/workflow/check-role-scope.sh cleaner main` → `check-role-scope: OK (cleaner, base=main)`. |
| TD closures backed by merged D94 code + tests | **PASS** | **TD-265**: `src/socius_engine/orchestrator/tick_engine.py:644-650` excludes `player:*` from adapter dispatch while keeping `TickReport.commands`; `src/socius_engine/simulation/adapter.py:139-155,241-271` adds per-command fault-isolated `AdapterCommandFailures`; pinned by `tests/unit/test_d94_adapter_isolation.py` (12 targeted tests passed, incl. `test_tick_engine_isolates_one_bad_adapter_command_and_keeps_good_ones` at `tests/unit/test_d94_player_speaker.py:489`). **TD-270**: trust-neutral documented at `docs/engineering/API.md:612`; `src/socius_engine/orchestrator/gatekeeper.py:248-257` returns only `speak` for a Player listener; `src/socius_engine/orchestrator/tick_player.py:170-182` writes `player_speak` (+ optional `player_introduce`, never `relation_note`); `validators.py:886-888` keeps `PAY_GOLD` Agent-only; pinned by `tests/unit/test_d94_player_speaker.py:266` and `tests/integration/test_d94_player_speaker_graph.py:714` (integration not runnable here: sandbox loopback `PermissionError` from testcontainers; docs-only diff, merged D94 audit verified integration). **TD-273**: `examples/bridge/server.py:991-998,1372`, `examples/society/index.html:478-487,1668`, `examples/town2d/index.html:672-673` label `you (alice)`; pinned by `tests/unit/test_d92_demo_truth.py:1273`; `examples/society/index.html:473-487` matches the new TD-293 description. Targeted command: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d94_adapter_isolation.py tests/unit/test_d94_player_speaker.py::test_tick_engine_isolates_one_bad_adapter_command_and_keeps_good_ones tests/unit/test_d94_player_speaker.py::test_gatekeeper_player_speak_is_trust_neutral_and_keeps_agent_behaviour tests/unit/test_d94_player_speaker.py::test_semantic_speak_to_player_uses_bound_agent_location_and_typed_refusals tests/unit/test_d92_demo_truth.py::test_d94_player_speaker_labels_you_alice_in_society_and_town2d -q -o addopts="" -p no:cacheprovider` → `12 passed in 0.49s`. |
| Register integrity / counts | **PASS** | Independent parse of `docs/engineering/TECH_DEBT.md`: **201** live rows = **196 `candidate`**, **3 `closed-by-note`** (TD-228, TD-253, TD-263), **2 `done`** (TD-236, TD-238); 0 duplicate IDs; removed live IDs are exactly TD-265/TD-270/TD-273; added live IDs are exactly TD-288..TD-295; all 8 new rows and every changed row have 7 unescaped pipes / 6 cells. Archive: **88** rows (was 85, +3 TD-265/TD-270/TD-273 `done` in ID order), 0 duplicate IDs; no live/archive overlap. `git diff main...HEAD` row comparison: 64 live rows changed; 61 differ only in line numbers, the non-numeric changes are limited to the disclosed TD-134/TD-240/TD-287 evidence updates; no status flip beyond the three closures. The removed 13-line cleanup-D93 review block is byte-identical to `docs/engineering/archive/TECH_DEBT-HISTORY.md:2340-2352`. |
| No behavioural / API / schema / dependency / generated / thesis / DOCX change | **PASS** | All three diffed files are Markdown register/archive/evidence files; forbidden-path diff is empty. No `src/`, test, prompt, Cypher, schema, migration, fixture, harness, benchmark result, dependency/lockfile, world, scenario, example, thesis or DOCX change; no generated artefact modified. Benchmark-neutral cleanup. |
| Lint / format / strict mypy | **PASS** | From the worktree: `.venv/bin/ruff check .` → `All checks passed!`; `.venv/bin/ruff format --check .` → `343 files already formatted`; `MYPY_CACHE_DIR=/tmp/audit-chore-d94-mypy .venv/bin/mypy --strict src/socius_engine` → `Success: no issues found in 116 source files` (all rc=0). |
| Unit / contract / e2e | **PASS** | From the worktree: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` → **`2173 passed, 1 skipped in 19.04s`**, rc=0 (skip is the named loopback-bind test; the pass/skip counts match `CLEANUP_ANSWERS.md`, the quoted `21.66s` is timing noise). |
| `make audit` / benchmark-neutral | **PASS** | From the worktree: `make audit` → `audit: 0 fail, 0 warn, 12 info`, rc=0; both bench rows `stamped 3067aaf1544166df7c3790f5d7d8070d617a4a6c; only docs/artefacts changed since benchmarks/results/{summary,ablations/summary}.csv`; gate-status README block matches `133 closed gates`; dead-ref **`1707 path-like tokens checked in 33 docs; 26 allowlisted/historical`** (main `37d8a90`: `1668` checked / `25` allowlisted). |
| Cleaner evidence accuracy | **PARTIAL** | Cleaner header fields, commit SHAs, clean-env note, ruff/format/mypy/pytest outputs, register counts, archive move, approval-queue limitation (`.runtime/approvals` observed not writable), and `check-role-scope.sh` OK all match the tree. **Mismatches:** `TECH_DEBT.md:234` quotes dead-ref `1668 ...; 26 allowlisted` (not the branch output `1707 ...; 26`); `CLEANUP_ANSWERS.md:113` quotes `1702` (pre-handoff-commit value, not the audited HEAD `1707`); the archive citation `:2337-2349` at `TECH_DEBT.md:245`/`CLEANUP_ANSWERS.md:80` is `main`'s numbering (worktree block is `:2340-2352`); `TECH_DEBT.md:244`/`CLEANUP_ANSWERS.md:65` falsely say pre-D94-stale refs TD-076/TD-127 were "left untouched" while the diff shifted them and they remain out-of-bounds (turn.py 1046 lines, tick_engine.py 761 lines). See Blockers. |

## Blockers

1. **Stale `make audit` dead-ref count** — `docs/engineering/TECH_DEBT.md:234` says `1668 path-like
   tokens checked in 33 docs; 26 allowlisted/historical`; `docs/engineering/CLEANUP_ANSWERS.md:113`
   says `1702`. Observed on the audited HEAD:
   `INFO dead-ref 1707 path-like tokens checked in 33 docs; 26 allowlisted/historical`
   (`make audit` → `audit: 0 fail, 0 warn, 12 info`). Record the observed branch value (or a
   clearly labelled run at a stated commit) consistently in both files.
2. **Stale archive citation** — `docs/engineering/TECH_DEBT.md:245` and
   `docs/engineering/CLEANUP_ANSWERS.md:80` cite `docs/engineering/archive/TECH_DEBT-HISTORY.md:2337-2349`;
   in this worktree the archived cleanup-D93 narrative is `:2340-2352` (heading `:2338`).
3. **False "left untouched" claim for pre-existing stale refs** — `docs/engineering/TECH_DEBT.md:244`
   and `docs/engineering/CLEANUP_ANSWERS.md:65` state TD-076 `turn.py:1295-1301` and TD-127
   `tick_engine.py:1138-1163` were "left untouched as pre-existing debt", but the diff shifted
   them to `turn.py:1298-1304`/`:1303-1309` and `tick_engine.py:1178-1203` (still beyond EOF:
   `turn.py` 1046 lines, `tick_engine.py` 761 lines). Correct the narrative to say they were
   mechanically shifted and remain pre-existing stale debt, or fix the citations; do not claim
   they were untouched.

## Required remediation for this gate

Cleaner-only, docs/register/evidence edits on `chore/d94` (no `src/`, test, benchmark, contract,
migration, fixture or generated-artefact change):

1. Re-run `make audit` after editing `CLEANUP_ANSWERS.md`; update the dead-ref figure in
   `CLEANUP_ANSWERS.md:113` and `TECH_DEBT.md:234` to the observed value (currently `1707
   path-like tokens checked in 33 docs; 26 allowlisted/historical`) and keep both consistent.
2. Correct the archive citation at `TECH_DEBT.md:245` and `CLEANUP_ANSWERS.md:80` to the
   worktree range `:2340-2352` (or `:2338-2352` including the heading).
3. Remove the contradicted "left untouched" statement in `TECH_DEBT.md:244` and
   `CLEANUP_ANSWERS.md:65`; either state truthfully that the pre-D94-stale citations were
   mechanically shifted and remain pre-existing stale debt, or fix them to the current line
   numbers (prefer a truthful disclosure; fixing pre-existing debt is optional).
4. Commit the corrections, refresh the handoff commit SHA in `CLEANUP_ANSWERS.md` if it changes,
   and request a cleanup re-audit.

No engine, API, schema, dependency, benchmark, thesis, DOCX or generated-artefact remediation is
required. `Ready for merge: no` until the three documentation/evidence defects above are
corrected.

## Non-blocking observations

- `docs/engineering/CLEANUP_ANSWERS.md` quotes pytest duration `21.66s`; the re-audit observed
  `19.04s`. Pass/skip counts are identical (`2173 passed, 1 skipped`); duration is host timing
  noise, not an evidence defect.
- Integration/concurrency suites were not re-run: the worktree diff changes no engine/source/
  migration/fixture file, and testcontainers cannot reach its loopback port in this sandbox
  (`PermissionError: [Errno 1] Operation not permitted`, observed when attempting the D94
  integration test). The merged feature Round D94-R1 audit covered them on the same engine
  code.
- `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks PyPI; the
  cleaner used `rg`/AST inspection, consistent with prior cleanup rounds.

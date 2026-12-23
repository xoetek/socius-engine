# AUDIT_REPORT

Gate: D78
Commit: 446d85706c2fdafc74a784241e08daef804872a5
Verdict: PASS
Ready for merge: yes
Waiver: none
Benchmark: neutral — no re-stamp (offline tools/docs/tests/automation only; no `src/`, prompt, schema, world, benchmark, dependency, manifest, DOCX or thesis change; zero provider arms recorded as a zero result)

> Round 161 — independent **feature audit of D78** ("post-queue hygiene broom") on
> `feature/d78-hygiene-broom`. Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D78`,
> `Worktree: .worktrees/d78-hygiene-broom`, `Branch: feature/d78-hygiene-broom`,
> `Lifecycle: feature`, `Baseline: main b84118c`, no `Waiver:` header), resolved with
> `automation/workflow/gate-root.sh --status --require-clean --require-main` → `Gate: D78`,
> `Lifecycle: feature`, `Branch: feature/d78-hygiene-broom`,
> `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d78-hygiene-broom`,
> `HEAD: 446d857`, `Contains main: yes`, `Clean: yes` (rc=0). All evidence was read and all
> commands re-run from the recorded worktree; `main`'s older `AUDIT_REPORT.md` was not reused.
> Read-only audit: only this report was written and committed on the feature branch; no source,
> test, tool, automation, doc, benchmark, world, manifest, DOCX, thesis, README, TASKS, BACKLOG,
> TECH_DEBT, CLEANUP_ANSWERS or AUDIT_ANSWERS file was edited; nothing was merged or pushed.

---

## Verdict
PASS

All D78 tasks T1–T6 hold at audited HEAD `446d85706c2fdafc74a784241e08daef804872a5`:

- **T1 / TD-214** — `check_links` now strips fenced code blocks and inline code spans before
  matching relative links; the three new tests prove quoted links pass, fenced blocks are ignored,
  and a bare broken link still FAILs; `make audit` is 0 fail.
- **T2 / TD-210** — `derive_rows_from_root` is **wired into the CLI** (not removed), and the
  `is_closed` docstring describes D69's current `CLOSED — deferred` row with the dash verdict;
  `tools/gate_status.py --check` is rc=0 and the tests pass.
- **T3 / TD-211, TD-205, TD-212** — the three line anchors match the actual definitions on the
  final tree (`check_secrets` `:872`, `_benchmark_neutral` `:611`), the stale X1 working-tree note
  at `RUN_GUIDE.md:5` is replaced with current truth, and the `SECURITY.md:10` placeholder is
  replaced by the architect-decided private GitHub advisory mechanism.
- **T4 / TD-213** — `DEAD_REF_ALLOWLIST` drops the obsolete archive entry; the two deleted-path
  entries remain with accurate reasons and are genuinely hit by live docs; dead-ref check is 0 fail.
- **T5 / D7** — the `report_is_current` allowlist includes `CLEANUP_ANSWERS.md`; the new workflow
  test proves a `CLEANUP_ANSWERS.md`-only delta stays current and a substantive delta goes stale.
- **T6 / D9** — evidence A1–A8 is accurate, no `src/`/prompt/schema/dependency/manifest/world
  change, no provider run, `make audit` 0 fail/0 warn, ruff + format + strict mypy green,
  Docker-free suites `1738 passed, 1 xfailed` (the pre-existing strict D64-OBS-1/TD-198),
  workflow tests green, prompt-consistency green, scope guard OK.

No blockers. Two non-blocking observations are left for the cleaner/architect:
(1) `docs/guides/RUN_GUIDE.md:197` still contains an unrelated stale X1 "until the X1 changes are
committed" sentence (outside D78-D4's `:5` scope and already disclosed by the implementer as a
cleanup candidate); (2) TD-204 is architect-done at `main` (`fd3cb14`) and should be marked
`done` by the cleanup-D78 cleaner.

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d78-hygiene-broom` (matches `TASKS.md`) |
| Branch | `feature/d78-hygiene-broom` |
| HEAD (audited) | `446d85706c2fdafc74a784241e08daef804872a5` (`D78: post-queue hygiene broom (check_links code spans, gate_status, doc anchors, allowlist, workflow nit)`) |
| `main` | `17d5c3b6a95b6c55c260d9591b0e135d89a6695d` (`Contains main: yes`; `gate-root.sh --require-clean --require-main` rc=0) |
| Worktree status | clean at audit start (`git status --porcelain` empty) |
| Branch diff vs `main` | 10 files: `M automation/tests/test-workflow.sh`, `M automation/workflow/gate-loop.sh`, `M docs/CONTRIBUTING.md`, `M docs/SECURITY.md`, `M docs/engineering/AUDIT_ANSWERS.md`, `M docs/engineering/DECISIONS.md`, `M docs/guides/RUN_GUIDE.md`, `M tests/unit/test_audit_repo.py`, `M tools/audit_repo.py`, `M tools/gate_status.py` |
| Waiver | none (`TASKS.md` has no `Waiver:` header for D78) |
| Benchmark | neutral — no re-stamp; `make audit` reports both bench rows `benchmark-neutral cleanup since (tests/imports/deletions)`; zero provider arms |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Contract/worktree resolution | PASS | `automation/workflow/gate-root.sh --status --require-clean --require-main` → `Gate: D78`, `Lifecycle: feature`, `Branch: feature/d78-hygiene-broom`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d78-hygiene-broom`, `HEAD: 446d857`, `Contains main: yes`, `Clean: yes` (rc=0). Contract T1–T6 and D78-D1..D9 read from `main`; evidence read from the worktree. |
| T1 (D78-D1 / TD-214) — code-span and fenced-block fix | PASS | `tools/audit_repo.py:94` `_strip_fenced_code` (```` ``` ```` / `~~~` fences, closing fence ≥ opening, up to 3 leading spaces), `:115` `_strip_inline_code` (single and multi-backtick spans; unmatched runs preserved), `:151` `_strip_markdown_code`, `:160` `check_links` runs the link regex on the stripped text. `check_dead_references` still scans raw text (`:259-294`), so backticked dead paths still FAIL. Tests: `tests/unit/test_audit_repo.py:260` `test_check_links_ignores_quoted_inline_code_link`, `:273` `test_check_links_ignores_fenced_block_link`, `:296` `test_check_links_bare_broken_relative_link_fails`. Independent standalone demonstration against a temp docs tree: mixed quoted + fenced + bare → `fails: [('FAIL', 'link', 'broken relative link -> missing5.md', 'README.md')]`; only quoted + fenced → `no-bare fails: []`. `tests/unit/test_audit_repo.py` → `26 passed in 0.15s`. `make audit` → `audit: 0 fail, 0 warn, 12 info`, dead-ref `1669 path-like tokens checked in 33 docs; 42 allowlisted/historical`, rc=0. |
| T2 (D78-D2 / TD-210) — `derive_rows_from_root` + `is_closed` docstring | PASS | **Decision: wired (not removed).** `tools/gate_status.py:345` now calls `derive_rows_from_root(root)` (`:327-330`) instead of duplicating `derive_rows(_read(tasks_path))`; the existing `OSError` handler (`:346-348`) still prints the tasks path and returns rc=2. `is_closed` docstring (`tools/gate_status.py:122-134`) now states D69's verdict round is `—` and its outcome is `**CLOSED — deferred (not scheduled)** (...)`, excluded by the empty/dash verdict (no longer `HELD`). Tests: `tests/unit/test_audit_repo.py:356` `test_is_closed_excludes_current_d69_dash_verdict_deferred_row` (dash verdict excluded, same outcome with a round closed), `:479` `test_derive_rows_from_root_reads_tasks_index` (fixture parses three closed gates in order), plus existing CLI tests `test_gate_status_cli_print_check_write` and `test_repo_gate_status_check_is_green`. Commands: `tools/gate_status.py --check` → `gate-status: README block matches 106 closed gates`, rc=0; `tests/unit/test_audit_repo.py` → `26 passed`. |
| T3 (D78-D3/D4/D5 / TD-211, TD-205, TD-212) — doc stale-spots | PASS | Re-measured definitions at HEAD: `grep -n 'def _benchmark_neutral\|def check_secrets' tools/audit_repo.py` → `611:def _benchmark_neutral`, `872:def check_secrets`. Anchors match: `docs/CONTRIBUTING.md:77` cites `tools/audit_repo.py::check_secrets` (`:872`); `docs/SECURITY.md:57` cites `check_secrets` (`:872`); `docs/engineering/DECISIONS.md:237` cites `tools/audit_repo.py:611` (`_benchmark_neutral`). TD-205: `docs/guides/RUN_GUIDE.md:5` no longer says X1 is uncommitted; it now says X1 shipped and is archived in gate history, `--mock` selects the local/mock path, a real provider runs when configured in `.env` (§3/§6). TD-212: `docs/SECURITY.md:10` placeholder removed; line now reads `Maintainer contact: no personal maintainer contact is published; use the private GitHub security advisory on \`xoetek/socius-engine\` (sole maintainer) above.` (architect decision D78-D5; no personal contact added; line 57 anchor did not drift). `grep -rn 'maintainer contact — placeholder' docs/SECURITY.md` → no hit. |
| T4 (D78-D6 / TD-213) — `DEAD_REF_ALLOWLIST` prune/reword | PASS | `tools/audit_repo.py:179-204`: obsolete `docs/engineering/archive/TECH_DEBT-HISTORY.md` entry removed; the two deleted-path entries kept and reworded to post-split reasons — `tools/docker_tcp_relay.py` (deleted D31; live-doc historical mentions) and `src/socius_engine/graph/cypher/read/neighbours_s2.cypher` (deleted D61/TD-043; live-doc historical mentions). All other entries kept with their existing reasons (unbuilt/rejected/plan-of-record paths, `gate_loop.py`, etc.). Independent instrumented run shows every retained reason-bearing entry except `docs/engineering/POST_ROADMAP_QUEUE.md` is still hit by live docs — `tools/docker_tcp_relay.py` hit 7×, `neighbours_s2.cypher` hit 1× — so the two deleted-path entries genuinely still need allowlisting; the removed archive entry is unnecessary because `docs/engineering/archive/` is in `DEAD_REF_SKIP_PREFIXES`. `make audit` dead-ref → `0` FAIL, `1669 path-like tokens checked in 33 docs; 42 allowlisted/historical`; existing allowlist test green (`tests/unit/test_audit_repo.py` `26 passed`). |
| T5 (D78-D7) — `report_is_current` allowlist | PASS | `automation/workflow/gate-loop.sh:245` post-report delta regex now `^(README\.md|docs/engineering/(AUDIT_REPORT|TASKS|BACKLOG|CLEANUP_ANSWERS)\.md)$`; any other path still makes the report stale via `[[ -z "$bad" ]]`. Test `automation/tests/test-workflow.sh:907-945` (`D78-D7`): a cleanup report at `t15_base` plus a `docs/engineering/CLEANUP_ANSWERS.md`-only commit → `--dry-run` reports `merge-ready` (current); then a substantive `src/substantive.txt` commit → does NOT report `merge-ready` and falls through to `dry-run would run role=` (stale). `bash automation/tests/test-workflow.sh` → `PASS  D78-D7 report_is_current allows CLEANUP_ANSWERS.md delta, rejects substantive delta`, `All workflow script tests passed.` (rc=0). |
| T6 (D78-T6, A6) — TD-204 README note | PASS | `README.md:19-28` on `main` (`fd3cb14`) now reads `implemented (M6–M8)` / `bench`/ablations implemented (M8) / adapters implemented (M7); no `README.md` change on this branch (`git diff --name-only main...HEAD -- README.md` empty). Cleaner should mark TD-204 `done` in the live register. |
| T6 — behaviour-neutral / no-regression suites | PASS | `make audit` → `audit: 0 fail, 0 warn, 12 info` (rc=0). `make lint` → `ruff check .` `All checks passed!`; `ruff format --check .` `317 files already formatted` (rc=0). `make typecheck` → strict mypy `Success: no issues found in 115 source files` and `Success: no issues found in 2 source files` (rc=0). Docker-free suites `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` → `1738 passed, 1 xfailed in 9.09s` (rc=0; xfail is pre-existing strict D64-OBS-1/TD-198; 1733 baseline + 5 new tests). `node automation/tests/test-prompt-consistency.mjs` → `PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)`. `git diff --check` clean. Integration/concurrency not run: diff changes no `src/`, migration, fixture or graph code, so the D67 Round-158 integration/concurrency results stand (same rationale as TASKS A7). |
| T6 — scope boundary | PASS | `automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)`, rc=0. `git diff --name-status main...HEAD` is exactly the 10 files in the Tree table; no `src/`, `world/`, `benchmarks/`, `Makefile`, `README.md`, `docs/thesis`, DOCX, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `pyproject.toml`, `uv.lock`, manifest or generated artefact changed. No `src/`/prompt/schema/dependency change. No provider run. All work maps to D78-D1..D9 / T1–T6; parked items (D69, TD-206/207/208, TD-209, thesis/DOCX, world/benchmark artefacts, persistent open threads) were not touched. |
| Benchmark neutrality | PASS | No `src/`, `tests/` behaviour, `benchmarks/`, manifest or generated artefact change (only additive unit tests and tooling/docs/workflow tests); `make audit` classifies both bench rows as `benchmark-neutral cleanup since (tests/imports/deletions)`; no re-stamp, no waiver; zero provider arms recorded as a zero result. |

## Blockers
None.

## Required remediation for this gate
None. D78 passes. For the subsequent cleanup-D78 pass (cleaner-owned, not a gate blocker):
mark TD-204 `done` in `docs/engineering/TECH_DEBT.md` per D78-D8, and decide whether to register
the remaining `docs/guides/RUN_GUIDE.md:197` stale X1 sentence as a new candidate.

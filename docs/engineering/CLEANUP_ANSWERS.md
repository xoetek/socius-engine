# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D63
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d63
Branch: chore/d63
Branch base: 758b0dc (main; D63 merge 370d191 + merge record c39a63e + VS Code default 758b0dc)
Cleanup commit: 22d4fcf66108a4a82f7d08fa731bff7eb0792a69
Remediation base: 511195b (Round-152 cleanup audit, Verdict: PARTIAL — three stale/out-of-range
TD line refs)
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D63** (after the Round-151 feature PASS at
`563c422`/`dac0c3a`, implementation `33ddb0f`, mock re-stamp `f6726d1`, merge `370d191`). Worktree
`.worktrees/chore-d63`, branch `chore/d63`, based on current `main` (`758b0dc`, which carries the D63
merge record and opens cleanup-D63). `bash automation/workflow/gate-root.sh --status` reports
`Gate: D63`, `Lifecycle: cleanup`, `Branch: chore/d63`,
`Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d63`, `Contains main: yes`,
`Clean: yes`; `git merge main` before the final checks reported `Already up to date.`

The merged D63 diff (`370d191^1..370d191`, 52 files) is behaviour-neutral feature code/tests plus
benchmark artefacts: the `turn.py`/`tick_engine.py` split behind unchanged facades and method
surfaces, the `TurnDiagnostics` sub-model with digest exclusion by construction, the single Polish
strings module `domain/prompts_pl.py` with byte-identical rendered prompts, the bare-ticket comment
guard, strict mypy on `tests/conftest.py`/`tests/helpers.py`, the ratcheted `ruff` `C901` ceiling
and the identical-manifest `mock_restamp` summaries. No contract, thesis, world, scenario,
dependency, `README.md`, `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `AUDIT_ANSWERS.md` or
`API.md` change exists.

## Clarification / decisions

Deterministic review with `ruff`, `mypy --strict`, `pytest`, `make audit`, `rg` and AST/source
inspection found no dead D63 production helpers or tests requiring deletion, but did find a small
set of D63-introduced dead imports/constants/aliases and the audit's disclosed observations. The
approval-queue write is unavailable in this worktree (`node automation/workflow/approvals.mjs
request --role cleaner --blocking ...` fails with `EPERM: operation not permitted, open
'/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D63.jsonl'`), so no deletion or refactor
approval could be recorded. Under the default `defer`, every ambiguous deletion/refactor stays
`candidate` and no `src/` or test file was edited.

| TD | Question / intent | Decision | Rationale |
|---|---|---|---|
| TD-190 | remove two split-introduced unused imports hidden by `# noqa: F401` (`utc_now` in `tick_player.py:23`, `player_key_for` in `tick_turns.py:18`), the unreferenced `prompts_pl.DEFAULT_MOVE_ORIGIN`, and the unread `synthesizer._S2_TICKS_PER_DAY_SENTINEL`/`_S2_CONTRACT_HINT_TEMPLATE` aliases? | **candidate** | deletion decision needs explicit architect approval; approval-queue write denied (`EPERM`); imports/constants are dead (`rg`/AST scan) and removal is benchmark-neutral, so safe for the next code gate |
| TD-191 | extract `run_tick` blocks to lower the `C901` ratchet below the recorded baseline 75? | **candidate** | D63-A10 #1; behaviour-neutral source restructuring belongs to a future code gate |
| TD-192 | move remaining inline prompt line formats and ASCII Polish labels in `context_builder.py` into `prompts_pl.py`? | **candidate** | D63-A10 #2; prompt-adjacent refactor must keep manifest hashes pinned, future code gate |
| TD-193 | bring `tools/prompt_manifest.py` and `tools/audit_repo.py` into the strict mypy surface? | **candidate** | D63-A10 #4; tooling/type-gate change, outside docs-only cleanup |
| TD-194 | migrate `AgentTurnReport` call sites to nested `TurnDiagnostics(...)` and drop the `__init__(**data: Any)` compatibility path / nested schema view? | **candidate** | D63-A10 #5 + audit non-blocking #3; schema/typing change for a future code gate |
| TD-195 | restore or document `_default_ambient_beats`' implicit demo-fixture default after the D63 split moved it to `tick_helpers.py:104`? | **candidate** | audit non-blocking #1; private-helper default semantic, no production caller; source decision for a future code gate |
| TD-196 | validate `ticks_per_day` inside `render_s2_contract_hint` as the pre-split wrapper did? | **candidate** | audit non-blocking #2; direct-call validation edge only (`MemorySynthesizer` still validates), future source/behaviour refinement |
| TD-197 | route `turn._TRANSPORT_CAUSE_CHARS` through the facade seam or drop the now-unread compatibility alias? | **candidate** | D63 split left the patch seam unread by `turn_repair.transport_cause_text`; private-helper/source decision for a future code gate |
| D63-A10 #3 | `graph/seed.py` static Cypher literal `MA_DŁUG` | **no new row (mapped)** | already covered by TD-044 (inline-Cypher allow-list and documented exceptions) |
| Existing candidates | prior open rows | **candidate (unchanged)** | D63-shifted current line references refreshed for 62 active candidate rows; cleanup-D63 provides no new approval for any prior candidate |

## Round-152 remediation (docs-only, cleaner-owned)

The Round-152 cleanup audit returned **PARTIAL** with three stale/out-of-range `file:line`
references in `docs/engineering/TECH_DEBT.md` and accepted the docs/register-only,
benchmark-neutral classification. Only those three findings were remediated:

| TD | Audit finding | Fix applied |
|---|---|---|
| TD-127 | description still cited pre-split `tick_engine.py:1138-1163` (file is 707 lines) while the Location was already refreshed | description now cites `tick_player.py:294-319` (D63-split from `tick_engine.py:1138-1163`), matching the Location and the verified guard at `tick_player.py:294-319` |
| TD-133 | `tick_player.py:93-219,221-421` out of range (file has 420 lines) | `tick_player.py:93-219,221-420` (`_process_player_dialogues` `:93-219`, `_run_player_action_turn` `:221-420`) |
| TD-173 | `synthesizer.py:570-619,667-694` out of range (file has 684 lines) | `synthesizer.py:570-628,668-684` (`_task_creation_params` `:570-628`, `RELATIONSHIP_DELTA` branch `:668-684`) |

No other row, status, decision or file was touched; no new cleanup scope was added; no generated
artefact, gate check, `TASKS.md`, `BACKLOG.md` or `AUDIT_REPORT.md` was edited. Re-verified at HEAD:
`nl -ba src/socius_engine/orchestrator/tick_player.py | sed -n '290,322p'` (`if record.private and
not isinstance(decision.action, SpeakTo)` at `:294`, guard block `:294-319`), `grep -n 'def
_process_player_dialogues\|def _run_player_action_turn' src/socius_engine/orchestrator/tick_player.py`
(`:93`, `:221`, file 420 lines), `nl -ba src/socius_engine/orchestrator/synthesizer.py | sed -n
'565,635p;664,684p'` (`_task_creation_params` ends `:628`, `RELATIONSHIP_DELTA` branch `:668-684`, file
684 lines).

## Removed / changed

- **No production `src/`, test, benchmark/harness, generated artefact, fixture, script, dependency,
  thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or
  `AUDIT_ANSWERS.md` change.**
- `docs/engineering/TECH_DEBT.md`: refreshed D63-shifted line references (including moved targets
  in the new `tick_*`/`turn_*`/`prompts_pl` modules) for active candidate rows TD-030, TD-036,
  TD-045, TD-046, TD-048, TD-056, TD-057, TD-059, TD-060, TD-061, TD-062, TD-063, TD-064, TD-072,
  TD-074, TD-076, TD-077, TD-079, TD-086, TD-089, TD-091, TD-093, TD-094, TD-095, TD-097, TD-100,
  TD-102, TD-103, TD-106, TD-107, TD-108, TD-124, TD-127, TD-129, TD-130, TD-131, TD-133, TD-134,
  TD-139, TD-148, TD-149, TD-152, TD-153, TD-154, TD-155, TD-159, TD-160, TD-161, TD-162, TD-163,
  TD-164, TD-172, TD-173, TD-176, TD-177, TD-183, TD-184, TD-185, TD-186, TD-187, TD-188, TD-189;
  added candidate rows TD-190..TD-197; mapped D63-A10 #3 to TD-044; appended the cleanup-D63 review
  section.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the cleanup-D62 handoff with this cleanup-D63
  review and READY evidence.

## Why safe

No executable tree changed: only `docs/engineering/TECH_DEBT.md` and
`docs/engineering/CLEANUP_ANSWERS.md`, which `tools/audit_repo.py` classifies as docs/artefacts
(benchmark-neutral), so the existing benchmark stamp at `33ddb0f` remains valid and no
re-stamp/waiver is needed. Nothing was deleted or refactored, so no approval or revert test for a
deletion is required; the register records each candidate and the denied approval-queue write.

## Tests / audit

Run in `.worktrees/chore-d63` after `git merge main` (`Already up to date.`) and after the docs
edits.

| Command | Output |
|---|---|
| `bash automation/workflow/gate-root.sh --status` | `Gate: D63`, `Lifecycle: cleanup`, `Branch: chore/d63`, worktree matches, `Contains main: yes`, `Clean: yes` |
| `git merge main` (pre-remediation, `main` = `758b0dc`) | `Already up to date.` (`rc=0`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `307 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/chore-d63-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 115 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1641 passed in 6.51s` (`rc=0`) |
| `make audit` (post-edit tree) | `audit: 0 fail, 0 warn, 9 info` (`rc=0`); both bench rows `stamped 33ddb0fa1200a33d3c92e3137dfbf3b0da257a50; only docs/artefacts changed since` |

Re-run after the Round-152 remediation edits (`TECH_DEBT.md` refs only): `ruff check .` `All checks
passed!`, `ruff format --check .` `307 files already formatted`, `mypy --strict src/socius_engine`
`Success: no issues found in 115 source files`, `pytest tests/unit tests/contract tests/e2e`
`1641 passed in 6.51s`, `make audit` `audit: 0 fail, 0 warn, 9 info` (both bench rows still
`only docs/artefacts changed since`).

Environment notes: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` is used because the dev environment
exports provider keys and `tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key`
otherwise fails only on that env artefact. `vulture`, `deptry` and `pip-audit` are not installed in
`.venv` and the sandbox blocks pypi, so they were not run; `rg` plus AST/source inspection of every
D63-added symbol/helper was used instead. Integration/concurrency were not re-run because no
engine/source/test file changed (the D63 Round-151 feature audit ran them green: `212 passed`).

## Remaining candidates

- New in cleanup-D63 (`candidate`, not changed): TD-190 (dead D63-split imports/constants/aliases),
  TD-191 (`run_tick` complexity ceiling 75), TD-192 (remaining inline prompt line formats/ASCII
  labels in `context_builder.py`), TD-193 (`tools/` scripts outside strict mypy), TD-194
  (`AgentTurnReport` kwargs compatibility + nested schema view), TD-195 (`_default_ambient_beats`
  default fixture argument semantics), TD-196 (`render_s2_contract_hint` direct-call validation
  gap), TD-197 (`_TRANSPORT_CAUSE_CHARS` unread compatibility alias). All are source/tooling/design
  changes for a future code gate.
- Existing candidates unchanged apart from the D63-shifted line refreshes: TD-008, TD-022, TD-030,
  TD-032, TD-036, TD-045, TD-046, TD-048, TD-049, TD-056, TD-057, TD-058, TD-059, TD-060, TD-061,
  TD-062, TD-063, TD-064, TD-065, TD-066, TD-067, TD-068, TD-069, TD-071, TD-072, TD-073, TD-074,
  TD-075, TD-076, TD-077, TD-078, TD-079, TD-080, TD-081, TD-082, TD-083, TD-084, TD-086, TD-087,
  TD-088, TD-089, TD-090, TD-091, TD-092, TD-093, TD-094, TD-095, TD-096, TD-097, TD-099, TD-100,
  TD-101, TD-102, TD-103, TD-105, TD-106, TD-107, TD-108, TD-109, TD-110, TD-111, TD-112, TD-113,
  TD-114, TD-115, TD-116, TD-117, TD-118, TD-119, TD-120, TD-121, TD-122, TD-123, TD-124, TD-125,
  TD-126, TD-127, TD-128, TD-129, TD-130, TD-131, TD-132, TD-133, TD-134, TD-136, TD-137, TD-138,
  TD-139, TD-140, TD-141, TD-142, TD-144, TD-145, TD-146, TD-147, TD-148, TD-149, TD-150, TD-151,
  TD-152, TD-153, TD-154, TD-155, TD-156, TD-159, TD-160, TD-161, TD-162, TD-163, TD-164, TD-166,
  TD-167, TD-168, TD-169, TD-170, TD-172, TD-173, TD-174, TD-176, TD-177, TD-179, TD-180, TD-181,
  TD-182, TD-183, TD-184, TD-185, TD-186, TD-187, TD-188, TD-189.
- `done`/`rejected` rows not re-opened: TD-001..007, TD-009..016, TD-017, TD-020, TD-021, TD-024,
  TD-025, TD-028, TD-031, TD-033..035, TD-037..044, TD-047, TD-050..055, TD-070, TD-085, TD-098,
  TD-104, TD-135, TD-143, TD-157, TD-158, TD-165, TD-171, TD-175, TD-178.

## Handoff

CLEANUP READY — cleanup commit `22d4fcf66108a4a82f7d08fa731bff7eb0792a69`, Round-152 remediation
(the three TD line-ref fixes above plus this answers update) in the commit that carries this file
on `chore/d63` above `511195b`; audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.

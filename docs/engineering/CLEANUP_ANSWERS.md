# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D93
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d93
Branch: chore/d93
Branch base: bbd7aeb (current main; `git merge main` -> Already up to date.)
Cleanup commit: de825d1dbccd17b1fd48d7b03e66ec62e08510dd
Remediation commit: aefe2ee1627afef1619e70c4327ba4f0240db3c5 (audit D93-R1 fixes)
Verdict: READY
Benchmark: neutral — no re-stamp (docs/register/archive only)
Waiver: none
```

> Round D93-R1 remediation (cleaner, this commit): the PARTIAL cleanup audit named exactly two
> cleaner-owned documentation defects and the cleaner fixed only those — (1) the live register rows
> TD-218 (line 142) and TD-284 (line 206) of the tech-debt register had one unescaped `|` inside a
> table cell each (now `\|`, both rows back to the 6-column shape, verified programmatically
> against `main` row pipe counts); (2) the stale dead-ref count in the Tests / audit section below
> corrected `1667` -> `1659` to match the observed `make audit` output. No `src/`, test,
> benchmark, automation, generated-artefact, `TASKS.md`, `BACKLOG.md`, `README.md` or
> `AUDIT_REPORT.md` edit, and no new cleanup scope.

Gate: **post-merge cleanup of D93** (after the Round D93-R2 feature PASS at `d195513`, merge
`de03b2b`, merge record `c06bbc3`, worktree record `bbd7aeb`). Worktree `.worktrees/chore-d93`,
branch `chore/d93`, synced with `main` (`bbd7aeb`; `git merge main` -> `Already up to date.`).
`bash automation/workflow/gate-root.sh --status` reports `Gate: D93`, `Lifecycle: cleanup`,
`Branch: chore/d93`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d93`,
`Contains main: yes`, `Clean: yes`.

The merged D93 diff (`de03b2b^1..de03b2b`, 76 files, +43,706/−1,008) is the speech-truth gate:
addressee on the S1 prompt path with D74 `PYTANIA` from graph rows, repairable `E_TARGET_LEFT`
semantic refusal + commit-time `T26_speak_target_present` guard, identity via
`SPEAK_TO.introduces_as` + per-observer `CALLS` claims, observer-scoped names/`nieznajomy` +
world-wide name-directory redaction, name-free engine summaries/titles, C15/INV-16, plus 28 test
files, the D93 manifest/pair/mock-restamp artefacts and the implementer/auditor evidence. No
dependency/lockfile, migration, `world/`, `scenarios/`, `examples/`, thesis/DOCX,
`benchmarks/harness/` or contract (`TASKS.md`/`BACKLOG.md`/`README.md`) change in the feature diff.

## Clarification / decisions

The deterministic review found the D93 production additions are live or test-pinned, and found
nine D93-introduced judgement-call candidates. The approval-queue write is unavailable in this
worktree (`test -w .runtime/approvals` -> not writable; `approvals.mjs request` ->
`EPERM: operation not permitted, open '/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D93.jsonl'`),
so **no ambiguous deletion or refactor was attempted**; every judgement call is recorded as
`candidate` in `docs/engineering/TECH_DEBT.md` and needs an architect decision.

| TD | Question / intent | Decision | Rationale |
|---|---|---|---|
| TD-160 | `recent_events` graph row lacked `targets`/`target_key`, so later-turn `PYTANIA` depended on the immediate `AGENT_SPEECH` stimulus row | **done (resolved by merged D93)** | D93-D2 added `targets`/`visibility`/`owner_id` to `recent_events.cypher`, normalises them in `GraphRepository.recent_events`, and builds `PYTANIA` from graph rows on every turn; pinned by `tests/unit/test_d93_speech_truth.py::test_pytania_from_graph_rows_witness_scope_and_private_hidden`, `::test_graph_only_recent_event_row_renders_directed_addressee_and_no_addressee_marker`, `tests/unit/test_queries.py::test_recent_events_query_carries_listener_targets_and_visibility`. Row moved verbatim-plus-evidence to the archive closed rows. |
| TD-278 | Delete now-dead `DEFAULT_TASK_TITLE`? | **candidate (not changed)** | D93 removed the only consumer (`gatekeeper._base_actions` CompleteTask title); constant remains a public `prompts_pl.__all__` export, so removal is a public-surface decision (D82-D3 class). |
| TD-279 | Remove unused `fallback=` keyword of private `gatekeeper._display_name`? | **candidate (not changed)** | Deletion-only private-helper simplification, but still a source edit with no recorded approval (queue `EPERM`). |
| TD-280 | Drop write-only `FixtureRefs.agent_names` / fix stale docstring? | **candidate (not changed)** | D93-D4.4 made the talk title name-free so `agent_names` has no production reader; field is a public dataclass surface pinned by tests. |
| TD-281 | Drop unconsumed `a.name AS agent_name` from `arrivals.cypher`? | **candidate (not changed)** | D93 removed the arrival-summary agent-name read; query projection/comment and the TD-156 query pin are a Cypher+test change. |
| TD-282 | Update stale harness `dialogue_sample` `recent_events_targets` metadata? | **candidate (not changed)** | Harness summary metadata now names a deleted query; editing it changes measured output vs committed pairs (measurement gate). |
| TD-283 | Remove unreachable `a:` fallback in `_redactor`? | **candidate (not changed)** | Dead defensive lookup (observer map keys are always bare); deletion is a source edit without approval. |
| TD-284 | Unify `_normalise_agent_key` and `_strip_agent_handle`? | **candidate (not changed)** | D93 added a second agent-key normaliser in `context_builder.py`; consolidation is a prompt-adjacent source refactor (extends TD-221). |
| TD-285 | Rename stale `test_d22_..._schema_is_unchanged`? | **candidate (not changed)** | D93 added `SpeakTo.introduces_as` and updated the field-set assertion; test name/comment stale; renaming a pinned test needs a decision. |
| TD-286 | Tidy stale `test_writer_fallback_summaries_use_name_hints_with_key_fallback`? | **candidate (not changed)** | D93 removed agent/payee names from writer fallback summaries; name and `agent_name` payload keys are stale (test-only). |
| Shifted refs | Did D93 move active candidate citations? | **refreshed (mechanical delta)** | D93-shifted refs updated in active rows (exact old -> new list in the cleanup-D93 review section of `TECH_DEBT.md`); refs already stale from earlier splits (pre-D63 `tick_engine`/`turn` numbers) were left untouched as pre-existing debt; TD-057 evidence corrected. |
| Existing candidates | prior open rows | **candidate (unchanged decisions)** | Cleanup-D93 provides no new approval for any prior candidate. |

## Removed / changed

- **No `src/`, test, tooling/harness, benchmark, dependency, generated-artefact, fixture,
  thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_REPORT.md` or
  `AUDIT_ANSWERS.md` change, and no source deletion/refactor.**
- live register (`aefe2ee`, R1 remediation): escaped the single unescaped `|` inside the
  TD-218 (line 142, `a:<key> (<claim\|nieznajomy>)`) and TD-284 (line 206,
  `def _normalise_agent_key\|def _strip_agent_handle`) table cells so both rows keep the
  6-column register shape; no other row, status, count or evidence text changed.
- `docs/engineering/TECH_DEBT.md` (`de825d1`): closed **TD-160** as `done` and moved it to the
  archive closed rows; registered **TD-278..TD-286** as `candidate`; updated D93-affected
  candidate evidence (**TD-149**, **TD-156**, **TD-159**, **TD-176**, **TD-218**, **TD-221**,
  **TD-057**); moved the architect's appended live-run rows **TD-265..TD-277** into the live table
  and refreshed their D93-shifted refs; refreshed D93-shifted refs in active candidate rows;
  appended the cleanup-D93 review section; moved the cleanup-D91 review block verbatim to the
  archive. Live table: **195 rows** (190 `candidate`, 3 `closed-by-note`, 2 `done`); archive
  closed rows: **85** (77 `done`, 8 `rejected`).
- `docs/engineering/archive/TECH_DEBT-HISTORY.md` (`de825d1`): added the **TD-160** `done` row in
  ID order; appended the cleanup-D91 review block verbatim and the cleanup-D93 review section.
- `docs/engineering/CLEANUP_ANSWERS.md`: this cleanup-D93 handoff (second commit on `chore/d93`
  above `de825d1`).

## Why safe

- The cleanup diff is docs/register/archive-only; `tools/audit_repo.py` reports both bench rows
  `benchmark-neutral cleanup since (tests/imports/deletions)` with no re-stamp needed.
- No production symbol, test, query or harness behaviour changed; no candidate was deleted or
  refactored without approval (approval queue unwritable — `EPERM`).
- Row closures are backed by merged D93 code + tests (`TD-160`); the archive lost no history
  (D91 review block moved verbatim; TD-160 row retains its original finding/evidence plus the D93
  resolution evidence).

## Tests / audit

Run in `.worktrees/chore-d93` (branch `chore/d93`, HEAD `aefe2ee` on top of `de825d1` + answers
commit); re-run after the R1 remediation, `git merge main` -> `Already up to date.`:

- `bash automation/workflow/gate-root.sh --status` -> `Gate: D93`, `Lifecycle: cleanup`,
  `Branch: chore/d93`, `Contains main: yes`, `Clean: yes`.
- `.venv/bin/ruff check .` -> `All checks passed!`
- `.venv/bin/ruff format --check .` -> `339 files already formatted`.
- `MYPY_CACHE_DIR=/tmp/chore-d93-mypy .venv/bin/mypy --strict src/socius_engine` ->
  `Success: no issues found in 116 source files`.
- `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider`
  -> `2133 passed, 1 skipped in 18.25s` (the named loopback-bind skip; re-run after the R1
  remediation at `aefe2ee`).
- `make audit` -> `audit: 0 fail, 0 warn, 12 info` (dead-ref `1659 path-like tokens checked in 33
  docs; 26 allowlisted/historical`; both bench rows `stamped
  e76348461f19985268d9a00d43cacd1db78b6339; benchmark-neutral cleanup since
  (tests/imports/deletions)`; gate-status README block matches 131 closed gates).
- `bash automation/workflow/check-role-scope.sh cleaner main` -> clean for every cleaner commit
  (`de825d1`, `aefe2ee`, this answers commit); branch-wide since `main` the script additionally
  lists the auditor's own `AUDIT_REPORT.md` commit (`3ffb3f9`), which is auditor-owned and was not
  edited by the cleaner. `git diff --check` clean.
- `vulture`/`deptry`/`pip-audit` are not installed in `.venv` and the sandbox blocks pypi, so they
  were not run; `rg`/AST inspection of every D93-added or changed symbol was used instead.
- Integration/concurrency suites were not re-run in cleanup (docs-only diff; no `src/` or test
  change).

## Remaining candidates

- New D93 candidates: **TD-278..TD-286** (see table above; all `candidate`, awaiting an architect
  decision via the approval queue when writable).
- D93-affected prior candidates: **TD-149** (visit-title unnamed-ref fallback + condition DSL),
  **TD-156** (unused `tmp_path` / stale query pin), **TD-159** (host/observation `AGENT_SPEECH`
  target collapse), **TD-176** (hand-maintained S2 contract drift), **TD-218** (condition DSL raw
  item/location keys), **TD-221** (normaliser/display-name duplication), plus all other open
  `candidate` rows (TD-008..TD-277 not resolved here).

## Handoff

CLEANUP READY — commit `aefe2ee1627afef1619e70c4327ba4f0240db3c5` (R1 remediation of TD-218/TD-284
pipe escaping; register/archive work is `de825d1`; this `CLEANUP_ANSWERS.md` update is the
follow-up commit on `chore/d93`). Auditor: re-audit against `TECH_DEBT.md` and this file; both
D93-R1 blockers are corrected. Architect: answer the TD-278..TD-286 candidates when the approval
queue is writable; no merge or push was performed by the cleaner.

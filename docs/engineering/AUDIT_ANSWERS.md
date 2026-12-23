# AUDIT_ANSWERS

Gate: D67
Round: D67-R1
Status: READY_FOR_AUDIT

Worktree: `.worktrees/d67-docs-diet`
Branch: `feature/d67-docs-diet`
Contract base: `main` `bca9352` (TASKS.md Baseline `13fd733` + the gate-default commit); `git merge main` before the final runs → `Already up to date.` (`main` == branch base `bca9352`)
Benchmark: neutral — no `src/`, prompt, schema, world or benchmark change; manifest untouched; no re-stamp, no provider pair
Lifecycle: feature — docs/tooling only (`docs`, `docs/engineering`, `tools`, `tests/unit/test_audit_repo.py`)

Subagents used (all `agentScope="both"`, `confirmProjectAgents=false`, sequential in this worktree — no parallel writers; no built-in `worker`/`tester` dispatched):
- `impl-tooling` — `tools/audit_repo.py` (TD-027 dead-reference check + gate-status wiring), `tools/gate_status.py` (new), `tests/unit/test_audit_repo.py`
- `impl-docs` — `docs/ONBOARDING.md`, `docs/CONTRIBUTING.md`, `docs/SECURITY.md`, `docs/cookbooks/*` (3), `docs/REPO_MAP.md`, `docs/engineering/DECISIONS.md`, minimal link edits in `docs/README.md`, `docs/engineering/README.md`, `docs/engineering/ARCHITECTURE.md`
- Lead implementer — review of both diffs, removal of the temporary D67 allowlist entries now that the docs exist, the DECISIONS gate-log cleanup wording fix, `ruff format` + unused-variable lint fix in the new tests, all final verification runs, this evidence file.

Environment notes:
- Unit runs and `make test-fast` used `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` because this launcher exports provider keys into the process environment; the pre-existing `tests/unit/test_provider_keys.py::test_settings_defaults_to_no_key` isolates `.env` (`_env_file=None`) but not inherited env (same note as D68-R1). Without unsetting, that pre-existing test alone fails; a clean checkout has no such keys.
- `make audit`, `make lint`, `make typecheck`, `make test-fast` were run from this worktree (the Makefile falls back to the per-worktree `.venv/.cache` because the shared `.runtime/cache` is read-only in the role sandbox). `make audit` is `0 fail, 0 warn, 12 info`; the `docs/thesis` link FAILs described in the role prompt do not occur here — both rows are already code spans in `docs/thesis/README.md` (D10 done, cleanup-D33) and `check_docx_freshness` compares a content digest (D61/TD-010b), not mtimes.
- Integration/concurrency (testcontainers Neo4j) were not run: the diff changes no `src/`, migration, world or harness file, so those suites cannot be affected; `make test-fast` covers unit+contract+e2e as in the cleanup-D68 audit.
- Feature-firing count for this gate: D67 is a docs/tooling gate with no runtime sampling; **no provider run** (0 recorded-sample arms). The two new audit checks are deterministic and were demonstrated to fire: `check_dead_references` produced 1 `FAIL dead-ref` on a scratch doc and 0 on the clean tree; `check_gate_status` produced a drift `FAIL` in a temp-root demo and fires its INFO baseline (104 closed gates) on the real README because `README.md` is architect-owned.

---

## A1 — ONBOARDING + CONTRIBUTING + SECURITY (D67-D1/D2, T1)

**Claim.** Three new docs exist, accurate to the post-D63 tree, with verified `file:line` anchors and valid links; `CONTRIBUTING.md` carries the one-paragraph evidence format and the role/ownership boundaries; `SECURITY.md` covers reporting, scope, the "no secrets" rule (`check_secrets`) and a marked placeholder contact; there is no `CODEOWNERS`.

**Evidence.**
- `docs/ONBOARDING.md` (130 lines): layered view from `ARCHITECTURE.md` §3.2 (`:14`), first files to read (`:31`, `TickEngine.run_tick` at `src/socius_engine/orchestrator/tick_engine.py:186`), tick flow observe→activate→turns→commit→dispatch (`:44`, anchors `orchestrator/tick_engine.py:186,218-230,255,334,357,580,592,627`, `orchestrator/tick_lifecycle.py:52`, `tick_arrivals.py:24`, `tick_ingress.py:60`, `event_queue.py:43`, `activation.py:94/146`, `turn.py:120/171/479`, `context_builder.py:173/329/380`, `validators.py:436/439/540/546`, `gatekeeper.py:476/494`, `writer.py:122/131/144/154/164/172/193`, `queries.py:47/64`, `executor.py:41`, `adapter.py:146/158/164`, `domain/decision.py:532/604`, `simulation/rng.py:29`), fast suites from D68 (`:97`: `make bootstrap`, `make doctor`, `make test-fast`, `make test-full`, `make lint`, `make typecheck`, `make audit`), and six "good first changes" (`:114`).
- `docs/CONTRIBUTING.md` (82 lines): evidence format + `<gate>-R<n>` labels + "zero is a negative result" (`:6`), role/ownership table pointing at `docs/engineering/WORKFLOW.md` (`:17`), local `make` loop (`:37`), where tests/evidence go (`:56`), tree hygiene incl. `tools/audit_repo.py::check_secrets` (`:73`), explicit "no `CODEOWNERS`" (`:3`).
- `docs/SECURITY.md` (67 lines): report channel + `[maintainer contact — placeholder]` (`:6`), scope (`:14`), what counts/does not count as a vulnerability (`:24`, `:42`), no-secrets rule + `check_secrets` (`:53`), versions/disclosure (`:61`).
- Links valid: `uv run python tools/audit_repo.py` → `audit: 0 fail, 0 warn, 12 info` (`check_links` covers every markdown link in `docs/**`); the dead-reference check reports 0 FAIL on the live docs.

## A2 — three cookbooks + refreshed REPO_MAP (D67-D3, T2)

**Claim.** Three how-to pages exist in `docs/cookbooks/` (each ≤ 1 page, ~73–86 lines, real anchors) and `docs/REPO_MAP.md` is refreshed to the post-D63 module layout.

**Evidence.**
- `docs/cookbooks/ADD_AN_ACTION.md` (86 lines): domain model (`domain/actions.py:45,51,56,63,69,95,101,109,114,162,167`; `domain/decision.py:368`), static write template + `Writer` maps (`graph/writer.py:35,67,88,103,490,801`; `graph/queries.py:47,64`; `tests/unit/test_d37_graph_units.py` no-inline-Cypher pins), validators (`orchestrator/validators.py:439/546`, `domain/errors.py:53`), gatekeeper mapping (`orchestrator/gatekeeper.py:137/177/494`), digest/replay rule (`domain/decision.py:604`), prompt/manifest (`domain/prompts_pl.py:21/45`, `tools/prompt_manifest.py:691`), and the tests that must fail if the action is removed (`tests/unit/test_validators.py:92/142`, `tests/unit/test_queries.py:22`, `tests/integration/test_writer.py:32/50/65`).
- `docs/cookbooks/ADD_PREDICATE_OR_EDGE.md` (73 lines): predicate whitelist (`domain/predicates.py:43/67/69/79/81/95/105`, `domain/prompts_pl.py:224/225/229/249`, `C06_predicate_whitelist.cypher`), label/edge/fixture + immutable migrations (`domain/ontology.py:53/145/371`, `graph/seed.py:253`, `graph/migrations.py:77/80-82`), consistency check registration (`graph/cypher/checks/`, `graph/queries.py:46/57`, `orchestrator/consistency.py:20/84`, `tests/unit/test_queries.py:22/151`, `tests/integration/test_consistency_check.py:22/30`), visibility/budget (`context_builder.py:329`, `graph/serializer.py:48`, `graph/budget.py:18/28/62`).
- `docs/cookbooks/ADD_CONTEXT_SECTION.md` (83 lines): `CONTEXT_SECTION_ORDER` (`domain/prompts_pl.py:139`), renderer (`orchestrator/context_builder.py:150/173/200/329/380/690/780/872/944`, `_assemble` priority and `estimate_tokens` checks `:423/438/449`), budget (`graph/budget.py:28/62`, `graph/serializer.py:48`), pins (`tests/unit/test_context_builder.py:72/96/207/224/371/562/623`), and the explicit budget-assertion + truncation finish line (`:71`).
- `docs/REPO_MAP.md` (79 lines) rewrites `tools/` (`audit_repo.py`, `doctor.py`, `gate_status.py`, `prompt_manifest.py`, `watch_trace.py`, `pages_to_docx.py`), adds the post-D63 `src/socius_engine/` package table (tick split `tick_*`, turn split `turn_*` + `prompt_assembly.py`, `domain/prompts_pl.py`, `graph/cypher/{read,write,checks}`, `api/`, `testing/`, `adapters/`), the `tests/` table and the entrypoints; every backticked path resolves under the new dead-ref check.

## A3 — DECISIONS.md: gate log + 10 ADR-lite records (D67-D4, T3)

**Claim.** `docs/engineering/DECISIONS.md` exists with a chronological one-line-per-gate log and ten half-page ADR-lite records with real anchors; it points at `ARCHITECTURE.md` §1.4/§3.8 instead of duplicating them; it is linked from `ARCHITECTURE.md`, `docs/README.md` and `docs/engineering/README.md`.

**Evidence.**
- `docs/engineering/DECISIONS.md` (255 lines): pointer header (`:3-15`), gate log `## 1. Gate log` (`:17`, rows M4–M9, X1, X2, D16, D20, D21, D23 not merged/negative result, D25, D27–D33, D30, D34–D61, D70–D77, D62–D64, D68, D67 in progress, D69 held; merge dates cross-checked against `git log` for the shas cited), ten ADR-lite records `## 2. ADR-lite records` (`:88`): digest exclusion, single write path/gatekeeper, deterministic RNG + derived clock, record-before-obey, V6 manifest eligibility, driver profiles, truth/belief split, role boundaries/worktree conductor, benchmark-neutral cleanup, evidence/activation policy.
- Link from `docs/engineering/ARCHITECTURE.md:308-309` (after the ADR-01..10 table: "Post-ADR decision log … [`DECISIONS.md`](DECISIONS.md)"); `docs/README.md:23`; `docs/engineering/README.md:10`.

## A4 — TD-027 dead-reference check (D67-D5, T4)

**Claim.** `tools/audit_repo.py::check_links` now also runs `check_dead_references`, which fails on a live doc naming a missing repo path (path-like token with a file extension), skips wildcards/placeholders/prose, the historical archive and the A–D design appendices, and documents an explicit token/prefix allowlist with reasons. `make audit` is 0 fail with the new check.

**Evidence (code).**
- `tools/audit_repo.py:108` — `check_dead_references(report)` called at the end of `check_links`.
- `tools/audit_repo.py:118` — `DEAD_REF_ALLOWLIST` (exact tokens → reason: `tools/docker_tcp_relay.py` deleted in D31; `neighbours_s2.cypher` deleted in D61; `docs/engineering/archive/TECH_DEBT-HISTORY.md` created by cleanup-D67; `POST_ROADMAP_QUEUE.md`, `TRACEABILITY.md`, `warm-cache.sh`, `gate_loop.py`; the 10 plan-of-record target paths in `ARCHITECTURE.md`).
- `tools/audit_repo.py:145` — `DEAD_REF_ALLOWED_PREFIXES` (`scenarios/generated/`, `benchmarks/results/external/`); `:151` — `DEAD_REF_SKIP_PREFIXES` (`docs/engineering/archive/`, `docs/engineering/architecture/`); `:182` — `check_dead_references` implementation (fails with `report.fail("dead-ref", …)`; one `INFO dead-ref` summary).
- Tests in `tests/unit/test_audit_repo.py`: `test_dead_reference_fails_on_missing_token` (`:187`), `test_dead_reference_ignores_existing_path` (`:200`), `test_dead_reference_skips_placeholders_prose_history_and_allowlist` (`:214`), `test_check_links_runs_dead_reference_check` (`:241`), `test_repo_check_links_has_no_dead_reference_fail` (`:260`).

**Demonstrated hit (temp scratch doc, removed afterwards).**
```text
$ printf '# scratch\n\nSee `tools/<redacted>.py` for details.\n' > docs/<scratch-doc>.md
$ uv run python tools/audit_repo.py
audit: 1 fail, 0 warn, 12 info
FAIL dead-ref           doc references a missing path -> tools/<redacted>.py docs/<scratch-doc>.md
rc=1
$ rm docs/<scratch-doc>.md && uv run python tools/audit_repo.py
audit: 0 fail, 0 warn, 12 info
```
(The scratch path is redacted here so this evidence file does not itself reference a missing path and trip the new check; the scratch doc was created under `docs/` and removed immediately, so the tree at hand-off is clean.)
**Clean tree audit.**
```text
$ make audit
audit: 0 fail, 0 warn, 12 info
INFO dead-ref           1979 path-like tokens checked in 32 docs; 41 allowlisted/historical
```
**Targeted tests.**
```text
$ uv run pytest tests/unit/test_audit_repo.py tests/unit/test_d68_local_loop.py -q -o addopts="" -p no:cacheprovider
35 passed in 0.09s
```

## A5 — README status row from one data source (D67-D6, T4)

**Claim.** `tools/gate_status.py` derives one row per closed gate from the `TASKS.md` gate-history index (excluding the active D67 and held D69 rows), renders a marker-delimited block for `README.md`, can write it (`--write`) and check it (`--check`, exit 1 on missing/stale), and `tools/audit_repo.py::check_gate_status` is wired into `make audit`: missing block = the declared INFO baseline (README is architect-owned), matching block = INFO, stale block = FAIL naming the drifted gate. Tests cover derivation, escaping/round-trip, idempotent replace, missing/extra/changed drift, audit severities and the CLI. Architect-side README regeneration is housekeeping (`python tools/gate_status.py --write`).

**Evidence (code).**
- `tools/gate_status.py`: `parse_gate_index` (`:89`), `is_closed` (`:122`, excludes D67's dash verdict/`active` outcome and D69's `HELD … owner decision needed`), `derive_rows` (`:147`, currently 104 closed gates), `render_block` (`:161`, `<!-- gate-status:start/end -->` markers, pipes escaped), `check_readme` (`:222`, names the missing/extra/stale gate), `replace_block` (`:298`), CLI `main` (`:332`, `--print/--write/--check/--root`).
- `tools/audit_repo.py:683` `_load_gate_status_module`, `:699` `check_gate_status`, `:871` wired into `checks`.
- Tests in `tests/unit/test_audit_repo.py`: `test_parse_gate_index_and_derive_rows_exclude_active_and_held` (`:285`), `test_render_block_escapes_pipes_and_round_trips` (`:305`), `test_replace_block_inserts_and_is_idempotent` (`:318`), `test_check_readme_reports_missing_extra_and_changed_gate` (`:329`), `test_audit_gate_status_no_marker_is_single_info_baseline` (`:371`), `test_audit_gate_status_matching_block_is_single_info` (`:386`), `test_audit_gate_status_stale_block_fails_naming_gate` (`:400`), `test_gate_status_cli_print_check_write` (`:417`), `test_repo_gate_status_check_is_green` (`:446`).

**Demonstration in a temp root (real README untouched).**
```text
$ uv run python tools/gate_status.py --root "$tmp" --check
gate-status: README.md has no generated gate-status block (insert with `python tools/gate_status.py --write`)
check_before_write_rc=1
$ uv run python tools/gate_status.py --root "$tmp" --write
gate-status: wrote README gate-status block (104 closed gates)
$ uv run python tools/gate_status.py --root "$tmp" --check
gate-status: README block matches 104 closed gates
check_after_write_rc=0
$ <tamper one outcome cell in the temp TASKS.md> && uv run python tools/gate_status.py --root "$tmp" --check
gate-status: closed gate D16 decision-envelope normalisation TAMPERED is missing from the README gate-status block
gate-status: README gate-status block has an extra row for D16 decision-envelope normalisation (not a closed gate in the TASKS.md gate-history index)
check_after_drift_rc=1
```
**Live audit line (INFO baseline, README architect-owned per D67-D6).**
```text
INFO gate-status        README has no generated gate-status block yet; 104 closed gates derived from TASKS.md (run `python tools/gate_status.py --write` in housekeeping) README.md
```
Housekeeping note for the architect: run `python tools/gate_status.py --write`; `replace_block` inserts in place if a marker block exists and otherwise appends at the end of `README.md`, so place/move the block into the status section as desired. After that, any drift from the index fails `make audit`.

## A6 — TECH_DEBT live/archive split note for the cleaner (D67-D7)

**Status.** Not performed here — `docs/engineering/TECH_DEBT.md` is hard-denied to the implementer and the split is the **cleanup-D67 cleaner's** task (D67-D7). Format recorded below for the cleaner; `docs/engineering/archive/TECH_DEBT-HISTORY.md` is already allowlisted in `tools/audit_repo.py:118` so the dead-ref check will not flag the TASKS/BACKLOG pointer before the cleaner creates it.

**Register today (measured 2026-12-23 in this worktree).** 197 table rows: **145 `candidate`** (live), **44 `done`**, **8 `rejected`** (closed = 52 rows to archive).

**Required split format.**
1. Create `docs/engineering/archive/TECH_DEBT-HISTORY.md` with a header: `# TECH_DEBT history (archived)`, a provenance note ("moved verbatim out of `docs/engineering/TECH_DEBT.md` in cleanup-D67; historical records, do not edit; the authoritative verdict log is `AUDIT_REPORT.md` / `archive/TASKS-HISTORY.md`"), and a back-link to `../TECH_DEBT.md`.
2. Move every `done` and `rejected` row **verbatim, never deleted**, keeping the same six columns (`ID | Path / area | Finding | Evidence | Risk | Status`) and the existing ID order. Do not renumber or reuse IDs; keep the full status text (including `**done** — resolved by …` and the `rejected` reason) so provenance survives.
3. The live `docs/engineering/TECH_DEBT.md` keeps its header/owner/status-values block, adds a one-line pointer to `archive/TECH_DEBT-HISTORY.md`, and keeps only the open rows (`candidate`, plus any `approved`/`in-progress` if present).
4. Register the archive file in `docs/engineering/README.md`'s `archive/` row if useful; link it with an ordinary markdown link from the live register (both files stay under `docs/engineering/`, so `check_links` validates it).
5. After the split, `rg -n "neighbours_s2.cypher|docker_tcp_relay" docs/engineering/TECH_DEBT.md` should find nothing; the two allowlist entries in `tools/audit_repo.py:118` then no longer matter for the live register (the archive directory is skip-listed) and the cleaner may propose their removal in `TECH_DEBT.md` (architect decision) — they are intentionally left in place for D67 so the split cannot break `make audit`.

## A7 — behaviour-neutral + no-regression suites/lint/typecheck/audit (D67-D8, T5)

**Claim.** No `src/`, prompt, schema, migration, world, benchmark or dependency change; manifest untouched; no re-stamp or provider pair; lint, format, strict mypy, unit/contract/e2e and `make audit` green.

**Evidence.**
```text
$ git diff --name-only main -- src pyproject.toml uv.lock world migrations benchmarks
(empty)
$ make lint
All checks passed!
317 files already formatted
$ make typecheck
Success: no issues found in 115 source files
Success: no issues found in 2 source files
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make test-fast       # rc=0
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY uv run pytest tests/unit tests/contract tests/e2e \
    -q -o addopts="" -p no:cacheprovider
1733 passed, 1 xfailed in 8.00s
$ make audit
audit: 0 fail, 0 warn, 12 info
$ node automation/tests/test-prompt-consistency.mjs
PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)
```
The single `xfailed` test is the pre-existing D64-OBS-1 (`tests/unit/test_d64_properties_orchestrator.py` / TD-198), unchanged by D67. The 12 INFO lines in `make audit` include the two benchmark rows as `benchmark-neutral cleanup since (tests/imports/deletions)` (documented as INFO, not a waiver) and the new `dead-ref` and `gate-status` INFO summaries.

## A8 — scope boundary (T5)

**Claim.** Only the D67-declared paths (`ImplementerWrite: tools, tests, docs, docs/engineering`) changed; `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, root `README.md`, the thesis, the DOCX, `src/`, `world/`, benchmarks and dependencies are untouched; no new dependency; no `CODEOWNERS`; no `docs/adr/` tree; no docs move.

**Evidence.**
```text
$ bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)
```
Changed paths vs `main` (15 files):
```text
docs/CONTRIBUTING.md                      (new)
docs/ONBOARDING.md                        (new)
docs/README.md                            (+8)
docs/REPO_MAP.md                          (refresh)
docs/SECURITY.md                          (new)
docs/cookbooks/ADD_AN_ACTION.md           (new)
docs/cookbooks/ADD_CONTEXT_SECTION.md     (new)
docs/cookbooks/ADD_PREDICATE_OR_EDGE.md   (new)
docs/engineering/ARCHITECTURE.md          (+3: link to DECISIONS.md)
docs/engineering/DECISIONS.md             (new)
docs/engineering/README.md                (DECISIONS row + stale D1–D19 wording)
tests/unit/test_audit_repo.py             (+285: 13 new tests)
tools/audit_repo.py                       (+171/-1)
tools/gate_status.py                      (new)
```
`.env` is present in the worktree (created from `.env.example` by the D68 bootstrap path, gitignored) and was not committed; git history has no `.env`, trace, cache or benchmark output added.

## A9 — tech-debt observations (not fixed in this gate)

Recorded, not acted on (out of D67 scope or owned by another role):
1. **`README.md:23` is stale** — still reads "planned (M6–M8) — batching, activation heuristics, consistency checker, CLI/adapter, benchmarks." Root README is architect-owned (implementer denied); housekeeping fix.
2. **`docs/guides/RUN_GUIDE.md:5` is stale** — "Working-tree note: the DeepSeek/remote-provider wiring (`X1`) is currently **uncommitted**."; X1 is long archived and D67's file scope does not include `docs/guides/`.
3. **`docs/engineering/ARCHITECTURE.md` §2.4/§3.3 plan-of-record target paths** — ten cited test/harness paths never existed under those names (`tests/integration/test_gatekeeper.py`, `tests/contract/test_context.py`, `tests/e2e/test_api.py`, `benchmarks/harness/ttft.py`, …). They are allowlisted in `tools/audit_repo.py:118`; a future docs pass should map them to the real modules (`tests/integration/test_writer.py`, `tests/contract/test_adapter_contract.py`, …).
4. **Design appendices use pre-V-prefix migration names** — `docs/engineering/architecture/part1-data-layer.md` cites numeric `migrations/00<n>_*.cypher` names (now `V001_…`..`V008_…`). The A–D appendices are excluded from the dead-ref scan as design documents (`tools/audit_repo.py:151`).
5. **`docs/engineering/AUTONOMY_PLAN.md` cites `tools/gate_loop.py`** — superseded by `automation/workflow/gate-loop.sh`; allowlisted historical/plan token.
6. **BACKLOG historical/planned references** — the untracked `POST_ROADMAP_QUEUE.md`, rejected `docs/TRACEABILITY.md`, proposed `automation/runtime/warm-cache.sh` and untracked external-arm artefacts under `benchmarks/results/external/` are allowlisted by exact token/prefix rather than rewritten, so the register keeps its provenance.
7. **`TECH_DEBT.md` TD-043 (done) cites deleted `src/socius_engine/graph/cypher/read/neighbours_s2.cypher`** — allowlisted until the cleanup-D67 cleaner archives closed rows (A6); the register's historical line refs are the cleaner's normal refresh work.
8. **`docs/engineering/TECH_DEBT.md` is still ~1.9k lines** until cleanup-D67 — D67-D7 assigns the live/archive split to the cleaner; D67 only records the format (A6) and the allowlist hook.
9. **Pre-submission gates M4–M9/X1 have no merge commits in history** — the DECISIONS gate log dates them from the archive (2026-10-22/23) and marks X1 "archived (no merge commit)"; if per-gate timestamps are wanted, the archive would need them.
10. **`tools/audit_repo.py` `tools/gate_status.py` load path** — `_load_gate_status_module` (`:683`) loads the sibling script at call time with `importlib.util.spec_from_file_location` and registers it in `sys.modules`; a future refactor could make `tools/` a package, but that is out of scope here.

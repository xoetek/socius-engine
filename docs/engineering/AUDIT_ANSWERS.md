# AUDIT_ANSWERS

Gate: D61
Round: D61-R1
Status: READY_FOR_AUDIT

Worktree: `.worktrees/d61-tech-debt-wave`
Branch: `feature/d61-tech-debt-wave`
Implementation commit: `32706d3ef71f6bcbc2839b45bb090538f85ec9fb` (`D61: tech-debt wave, cleanup allowance guard, DOCX hash and inline-Cypher allow-list`)
Mock re-stamp commit: `7464883` (`D61: mock re-stamp (manifest pair identical -> mock_restamp)`)
Branch base: `main` `2c3e47f` (`db22a3f` + D61 contract commits); `git merge main` before final runs -> `Already up to date.`; branch contains `main`
Evidence commit: the branch tip containing this file

Subagents used (all `agentScope="both"`, `confirmProjectAgents=false`, sequential in this worktree — no parallel writers):
- `impl-tooling` — `automation/workflow/check-role-scope.sh`, `automation/tests/test-workflow.sh`, `tools/audit_repo.py`, `tests/unit/test_audit_repo.py`
- `impl-orchestrator` — `src/socius_engine/orchestrator/{synthesizer,gatekeeper,validators,tick_engine,context_builder}.py` deletions and the matching dead-test cleanups
- `impl-graph` — `src/socius_engine/graph/{repository,writer}.py`, `cypher/read/neighbours_s2.cypher` deletion, `tests/unit/test_queries.py`, `tests/unit/test_d37_graph_units.py`
- `impl-simulation` — `src/socius_engine/simulation/scripted.py`, `tests/unit/test_scripted_adapter.py`, `tests/integration/test_d60_world_geometry.py`

Environment notes:
- Integration/concurrency and the mock re-stamp used the environment-only `/private/tmp/d70-shim` (`PYTHONPATH`) pointing at the host loopback Neo4j on `bolt://127.0.0.1:7688` (`neo4j`/`testpass`); no repo file depends on the shim. After the mock benchmark left its last demo graph behind, the shared loopback DB was reset once with `reset_world` before the final integration/concurrency run (the first run failed the unrelated `test_clean_graph_has_no_violations` on that leftover graph; after reset: `199 passed`).
- `make audit` reports `0 fail, 0 warn, 9 info` in this worktree (no DOCX mtime WARN: the new content digest matches; no thesis link FAILs). No waiver requested.

---

## A1 — Cleanup-inside-the-gate allowance: header field, guard, tests, prose

**Claim.** `CleanupAllowance:` is declared in the active gate header (`docs/engineering/TASKS.md:81`, architect-owned, not edited by the implementer). `automation/workflow/check-role-scope.sh` parses the header (`:50-65`), supports comma-separated path prefixes (`:67-90`), and enforces the allowance on the implementer delta (`:188-282`): files matched by the gate's `ImplementerWrite:` are normal feature writes; other files covered by `CleanupAllowance` must add **no executable lines** and the total changed lines across cleanup files must be **≤ 40**; a deletion-only file outside the allowance fails as undeclared cleanup. `TECH_DEBT.md` remains declarable only via the cleaner-side flip rule (the implementer stays hard-denied). `docs/engineering/WORKFLOW.md:403-419` states the rule, the **revert-test** evidence requirement, and the cleaner-flips-the-TD-row rule; `Cleaner rules` cross-references it at `:741-745`.

**Where.** `automation/workflow/check-role-scope.sh:50-90,188-282`; `automation/tests/test-workflow.sh:861-905`; `docs/engineering/WORKFLOW.md:403-419,741-745`; `docs/engineering/TASKS.md:81`.

**Tests / commands.**
- `bash -n automation/workflow/check-role-scope.sh && bash -n automation/tests/test-workflow.sh` -> clean.
- `bash automation/tests/test-workflow.sh` -> all pass, including `PASS  D61-T1 cleanup allowance: declared deletion OK; undeclared, executable add, >40 lines rejected` (four cases: declared clean deletion passes; undeclared deletion-only fails; executable `+` line in declared cleanup file fails; 45 deleted lines >40 fails).
- `bash automation/workflow/check-role-scope.sh implementer main` -> `check-role-scope: OK (implementer, base=main)`.

## A2 — The verified TD wave, deletions/decisions and TD id → commit → revert test table

**Claim.** Every deletion/decision in D61-D2 is applied with a revert test that fails if the deleted symbol/guard/field returns. All revert tests are in `tests/unit/test_d61_tech_debt.py` (25 tests; `tests/unit/test_d61_tech_debt.py:68-176`); the implementation commit is `32706d3`. `tests/unit/test_d61_tech_debt.py` run -> `25 passed`.

**TD register table for the cleanup-D61 cleaner (rows keep their IDs; flip Status + add evidence):**

| TD id | Outcome in D61 (commit `32706d3`) | Revert test in gate suite |
|---|---|---|
| TD-031 | deleted unreachable second guard in `synthesizer._commit_outcome` (`src/socius_engine/orchestrator/synthesizer.py:501-512`) | `tests/unit/test_d61_tech_debt.py::test_removed_dead_guards_and_fields_stay_deleted[TD-031]` |
| TD-033 | deleted final `E_UNSUPPORTED_KIND` fallback in `gatekeeper._base_actions` (`src/socius_engine/orchestrator/gatekeeper.py:148-356`); `# type: ignore[return]` comment keeps strict mypy honest; obsolete `test_unmapped_action_falls_back_to_typed_unsupported_kind` removed from `tests/unit/test_d35_memory.py` | `tests/unit/test_d61_tech_debt.py::test_td_033_gatekeeper_has_no_unsupported_kind_fallback` |
| TD-037 | deleted unreachable secondary kind guard in `validators.memory_proposal_rejection` (`src/socius_engine/orchestrator/validators.py:60-80`) | `tests/unit/test_d61_tech_debt.py::test_td_037_memory_proposal_rejection_has_no_unreachable_kind_guard` |
| TD-038 | deleted final `E_UNSUPPORTED_KIND` fallback in `synthesizer.validated_actions_for` (`src/socius_engine/orchestrator/synthesizer.py:629-683`); earlier WORLD/GLOBAL_EVENT refusals kept | `tests/unit/test_d61_tech_debt.py::test_td_038_synthesizer_has_no_final_unsupported_kind_fallback` (+ `test_td_038_validated_actions_still_refuses_global_event`) |
| TD-047 | removed unused `"task_id"` optional binding from `Writer._params` (`src/socius_engine/graph/writer.py:764-804`) | `tests/unit/test_d61_tech_debt.py::test_removed_dead_guards_and_fields_stay_deleted[TD-047]` |
| TD-051 | deleted unreachable `if gatekeeper is None: return` in `TickEngine._ambient_beat` (`src/socius_engine/orchestrator/tick_engine.py:1633-1652`) | `tests/unit/test_d61_tech_debt.py::test_td_051_ambient_beat_has_no_dead_gatekeeper_none_guard` |
| TD-053 | deleted unreachable `if fresh is not None:` guard; `ctx = fresh` is unconditional inside the existing try/except fallback (`src/socius_engine/orchestrator/synthesizer.py:392-420`) | `tests/unit/test_d61_tech_debt.py::test_td_053_commit_staged_has_no_unreachable_fresh_none_guard` |
| TD-034 | deleted test-only `ContextBuilder._authorised` (`src/socius_engine/orchestrator/context_builder.py:253`); direct pin removed from `tests/unit/test_context_builder.py:337`; public `build()` fail-closed test kept | `tests/unit/test_d61_tech_debt.py::test_td_034_context_builder_authorised_helper_is_gone`, `::test_td_034_direct_pin_removed_but_public_fail_closed_test_kept` |
| TD-043 | deleted dead `GraphRepository.neighbours_s2`, `cypher/read/neighbours_s2.cypher` and the `READ_QUERIES` assertion entry (`tests/unit/test_queries.py:20`) | `tests/unit/test_d61_tech_debt.py::test_td_043_neighbours_s2_reader_and_cypher_file_are_gone` |
| TD-014 | deleted dead `ScriptedAdapter.world_fixture_payload` (`src/socius_engine/simulation/scripted.py:257` area); its test was a compatibility test of the dead method, not an oracle for another path -> removed obsolete `test_world_fixture_payload_stays_compatible` | `tests/unit/test_d61_tech_debt.py::test_td_014_world_fixture_payload_is_gone`; `::test_removed_dead_test_items_stay_removed[TD-014-test]` |
| TD-015 | deleted write-only `_seed` / `_event_cursor` fields and assignments in `ScriptedAdapter` (`src/socius_engine/simulation/scripted.py:155-170`) | `tests/unit/test_d61_tech_debt.py::test_td_015_scripted_adapter_has_no_write_only_seed_or_cursor_fields`, `::test_removed_dead_guards_and_fields_stay_deleted[TD-015-cursor]`, `[TD-015-seed]` |
| TD-041 | removed unused `repo = GraphRepository(seeded)` local and tautological `assert repo is not None` in `tests/integration/test_d39_character.py:198-311` | `tests/unit/test_d61_tech_debt.py::test_removed_dead_test_items_stay_removed[TD-041]` |
| TD-042 | D39 integration module header now lists T1 coverage (`tests/integration/test_d39_character.py:1-8`) | `tests/unit/test_d61_tech_debt.py::test_td_042_d39_test_header_lists_t1_coverage` |
| TD-050 | removed unused `_repo2` binding and weak `assert await repo.world_state() is not None` (`tests/integration/test_d46_ambient.py:101-153`) | `tests/unit/test_d61_tech_debt.py::test_removed_dead_test_items_stay_removed[TD-050-repo2]`, `[TD-050-repo]` |
| TD-070 | simplified dead `_ctx(root=...)` branch to fixed `barris`/`kael` helper (`tests/unit/test_d50_dialogue.py:136-149`) | `tests/unit/test_d61_tech_debt.py::test_removed_dead_test_items_stay_removed[TD-070]` |
| TD-085 | replaced one-element `for name in ("worker",)` loop with direct assertion (`tests/unit/test_d53_packaging.py:138-143`) | `tests/unit/test_d61_tech_debt.py::test_removed_dead_test_items_stay_removed[TD-085]` |
| TD-098 | removed write-only `_FakeRoles.closed` writes (`tests/unit/test_d56_routine_tick.py:478-491`) | `tests/unit/test_d61_tech_debt.py::test_removed_dead_test_items_stay_removed[TD-098]` |
| TD-104 | removed write-only `_FakeRoles.closed` writes (`tests/unit/test_d57_clock_granularity.py:272-285`) | `tests/unit/test_d61_tech_debt.py::test_removed_dead_test_items_stay_removed[TD-104]` |
| TD-135 | removed dead `_scalar` helper (`tests/integration/test_d60_world_geometry.py:124-128` removed) | `tests/unit/test_d61_tech_debt.py::test_removed_dead_test_items_stay_removed[TD-135]` |
| TD-044 | machine-checked allow-list registered (27 literals / 4 files, with reasons; stale TD row ref `:109` must be corrected to `:119` by the cleaner — see A4) | `tests/unit/test_d37_graph_units.py::test_inline_cypher_literals_match_repo_allowlist`, `::test_inline_cypher_allowlist_rejects_new_offender_file`, `::test_inline_cypher_allowlist_rejects_count_above_allowance` |
| TD-010 + TD-010b | status cell to be made conforming by the cleaner; DOCX half is D61-T3 (content-hash digest + tests, see A3) | `tests/unit/test_audit_repo.py::test_docx_freshness_ignores_mtime`, `::test_docx_freshness_warns_on_changed_source`, `::test_docx_freshness_warns_on_missing_digest` |
| TD-040, TD-052, TD-054 | **register-only (no code):** reclassify status to `**rejected** — documented two-layer hardening (intentional duplication; a shared helper crosses the S2/writer boundary)` with cross-references to each other / TD-057 style rationale | n/a (register-only) |
| TD-008 | **deferred to D69** (dependency work, not cleanup work) | n/a |
| TD-009 | already `**done**` — resolved by merged D70 (`450f920`) | n/a |
| TD-035 | already `**done**` — resolved by merged D54 (`042891a`); pinned by `tests/unit/test_d54_recorded_ingress.py` | n/a |

**Honest note on TD-033.** The architect decision deleted the final fallback at `gatekeeper.py:359`; for a validated `AgentDecision` union the branch is unreachable and no valid action changes. A malformed `model_construct` action no longer hits the deleted branch; the obsolete test that constructed `SimpleNamespace(type="FLY")` was removed with it (revert test checks the branch stays gone). Strict mypy needed a `# type: ignore[return]` comment on `_base_actions` (comment only, no runtime behaviour added).

## A3 — TD-010b: content-hash DOCX freshness + unit tests

**Claim.** `tools/audit_repo.py` no longer compares mtimes. `docx_source_digest(root)` (`tools/audit_repo.py:139-169`) hashes the existing `tools/pages_to_docx.py` and `docs/thesis/ch*.md` sorted by repo-relative POSIX path as `relpath + NUL + bytes + NUL` (sha256); `recorded_docx_source_digest` (`:172-187`) parses `DOCX_SOURCE_SHA256: <64 hex>` from `docs/thesis/DOCX_NOTES.md`; `check_docx_freshness` (`:190-210`) emits the same WARN severity for missing DOCX, missing digest marker, or stale/mismatched digest, and emits no WARN when the digest matches regardless of mtime. The current digest is recorded in `docs/thesis/DOCX_NOTES.md:63` (`5ff7f0f485e829801b2631e36ab95bd1093be3c0f757f5d1551cc3e432016fe2`). No DOCX rebuild was performed (per contract).

**Tests.** `tests/unit/test_audit_repo.py:58` (same content + newer source mtime -> 0 WARN), `:65` (changed content -> WARN thesis stale), `:79` (missing marker -> WARN thesis digest missing), `:92` (missing DOCX -> WARN).

**Commands + output.**
```text
$ .venv/bin/python -m pytest tests/unit/test_audit_repo.py -q -o addopts="" -p no:cacheprovider
4 passed in 0.52s
$ .venv/bin/python tools/audit_repo.py
audit: 0 fail, 0 warn, 9 info
```

## A4 — TD-044: repo-wide inline-Cypher AST scan with explicit allow-list

**Claim.** `tests/unit/test_d37_graph_units.py` now scans all `src/socius_engine/**/*.py` (`_inline_cypher_offenders`, `:138-146`) with an anchored query-like AST detector (`:34-39`, docstrings and admin DDL fragments excluded) and an explicit allow-list (`:41-56`) of exactly the verified 27 literals, each with a one-line reason: `graph/migrations.py` 2, `graph/maintenance.py` 2, `graph/seed.py` 18, `orchestrator/conflict_suite.py` 5; the real-tree test asserts exact counts and zero violations (`:166-171`). Negative tests prove a new offender file fails (`:181-186`) and an over-allowance count fails (`:189-196`). Migrating the 27 queries to `cypher/**` templates is out of scope per D61-D4.

**Where.** `tests/unit/test_d37_graph_units.py:34-56,138-196`; measured counts reported by the test: `{graph/migrations.py: 2, graph/maintenance.py: 2, graph/seed.py: 18, orchestrator/conflict_suite.py: 5}` (total 27, 0 elsewhere).

**Tests / commands.**
```text
$ .venv/bin/python -m pytest tests/unit/test_d37_graph_units.py tests/unit/test_queries.py -q -o addopts="" -p no:cacheprovider
23 passed in 0.22s
```

**Cleaner note:** the TD-044 row's stale ref `conflict_suite.py:...:109` should be updated to `:119` when flipping the row (implementer cannot edit `TECH_DEBT.md`).

## A5 — Feature-activation evidence policy sentence + D61's activation count

**Claim.** `docs/engineering/WORKFLOW.md:815-817` ("Evidence format") now states: *"Every gate's evidence states whether the gate's own feature actually fired in the recorded sample, as a count; a zero is recorded as a negative result, not a caveat."* The V6 provider-run section (`WORKFLOW.md:779-786`) remains the manifest-pair specialisation.

**D61 feature-activation count: 0 — negative result.** D61 ships deletions, policy, tooling and tests only; it adds no runtime feature, no prompt/schema change and no recorded provider sample, so there is no gate feature that fires in a recorded sample (count 0, stated as a negative result per the new policy). The V6 manifest eligibility in A6 uses the unchanged prompt surface's prior recorded activation count (2, identical to D60) and returns `mock_restamp`; it is not a claim of D61 runtime activation.

**Contract note (impossible sub-requirement for the implementer).** `TASKS.md:5`'s header mirror sentence was not edited because `docs/engineering/TASKS.md` is architect-owned and hard-denied to the implementer by both the main-side scope guard and sandbox policy (`check-role-scope.sh` implementer branch; `prepare-worktree-sandbox.py` `ROLE_DENY_WRITE`). The WORKFLOW sentence is in place; the architect should mirror it in the TASKS header when reconciling the contract.

## A6 — Manifest pair, stamp status (re-stamp required and performed), suites/lint/mypy/audit

**Claim (manifest).** No prompt text, schema, hint, repair text, fixture, budget or mode changed. V1 prompt manifest (`--s2`) base and new are byte-identical: both sha256 `4cac7b21e525c33e6b9266d4ef64735b85c34997850fc6b495910cae4da72222`, canonical manifest hash `71c0f40a246eae8506becf74122d3e061531e6a9ce2cbe6d1a3f91f6c11fc39a`; `eligibility.json` sha256 `baafc88402ccbd779224220bc2c7cb41259f5fe3ebcbcbb2708a7f4cdf681980` has `changed_hashes: []`, `changed_fields: []`, `pair_required: false`, `verdict: "mock_restamp"`. No provider pair is claimed or needed. Files: `benchmarks/results/external/ab-d61-manifests/{base,new,eligibility}.json`.

**Claim (stamp).** The deletions are neutral except TD-053's guard removal needed the unconditional `ctx = fresh` line (`+` executable line in `src/`), so the audit stamp rule required a re-stamp. At the clean implementation commit `32706d3` `make audit` reported `2 fail, 0 warn, 7 info` (`artefacts predate code changes since 509417e... (23 files)`); the required mock re-stamp was performed with the two `socius bench` matrices and committed in `7464883`: 30 rows `benchmarks/results/summary.{csv,json}` + 40 rows `benchmarks/results/ablations/summary.{csv,json}`, every row `commit=32706d3...`, `dirty=False`; parser diff against the previous stamp moved exactly `['commit','wall_s']` in all four files. Final `make audit` -> `0 fail, 0 warn, 9 info`, both bench rows `stamped 32706d3...; only docs/artefacts changed since`.

**Commands + output.**
```text
$ .venv/bin/python tools/prompt_manifest.py manifest --s2 --out benchmarks/results/external/ab-d61-manifests/base.json
$ .venv/bin/python tools/prompt_manifest.py manifest --s2 --out benchmarks/results/external/ab-d61-manifests/new.json
$ cmp base.json new.json -> identical
$ .venv/bin/python tools/prompt_manifest.py eligibility --base .../base.json --new .../new.json --activation-count 2 --out .../eligibility.json
# verdict "mock_restamp"; hashes_equal true; changed_hashes []; pair_required false
4cac7b21... base.json / new.json
baafc884... eligibility.json
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/socius bench --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 --out benchmarks/results
bench complete 30 runs → benchmarks/results/summary.csv
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/socius bench --scenarios demo --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 --ablations activation,batching,grammar --out benchmarks/results/ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv
```

**Suites / lint / mypy / audit (final, at `7464883`, after merging `main`):**
```text
$ .venv/bin/ruff check . && .venv/bin/ruff format --check . && MYPY_CACHE_DIR=/tmp/d61-mypy-final2 .venv/bin/mypy --strict src/socius_engine
All checks passed!
274 files already formatted
Success: no issues found in 97 source files

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1378 passed in 5.85s

$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider
199 passed in 32.42s

$ bash automation/tests/test-workflow.sh
All workflow script tests passed. (incl. D61-T1 cleanup allowance PASS)

$ bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)

$ make audit
audit: 0 fail, 0 warn, 9 info
INFO bench              stamped 32706d3ef71f6bcbc2839b45bb090538f85ec9fb; only docs/artefacts changed since benchmarks/results/summary.csv
INFO bench              stamped 32706d3ef71f6bcbc2839b45bb090538f85ec9fb; only docs/artefacts changed since benchmarks/results/ablations/summary.csv
```

## A7 — Honest reading (no new behaviour, no prompt change, what was NOT cleaned and why)

**Claim.** D61 adds no runtime feature, no prompt text/schema change, no migration, no dependency, no DOCX rebuild. The code edits are deletions plus one semantically equivalent guard removal (TD-053 `if fresh is not None: ctx = fresh` -> `ctx = fresh`, preserving the exception fallback) and one type-ignore comment (TD-033). No valid-input digest, dispatch, prompt or API behaviour changed (manifest hashes identical; frozen digest/determinism tests stay green in the 1378 + 199 suites).

**What was NOT cleaned and why.** TD-008 (pytest bump) is deferred to D69 (dependency work). TD-040/TD-052/TD-054 are register-only reclassifications to documented two-layer hardening (no code). The 27 inline Cypher queries in the 4 allow-listed files are not migrated to templates (D61-D4: behaviour-risky refactor, out of scope); they are now machine-checked with explicit counts/reasons. The remaining ~90 TD candidates (refactors / behavioural / API / platform rows) are left untouched for later triage. The DOCX content was not rebuilt; only its source digest was recorded (`DOCX_NOTES.md:63`) against the existing sources. The `TASKS.md:5` header activation mirror was not edited (architect-owned/hard-denied; see A5).

## A8 — Scope boundary

**Claim.** All changes stay inside the D61 `ImplementerWrite` paths and the D61 contract; no `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md`, `world/**`, `docs/thesis/ch*.md`, DOCX, `.pi/**`, `pyproject.toml` or `uv.lock` change; no D62+ work is implemented; no new dependency.

**Commands + output.**
```text
$ git diff --name-only main...HEAD -- docs/engineering/TASKS.md docs/engineering/BACKLOG.md docs/engineering/AUDIT_REPORT.md docs/engineering/TECH_DEBT.md README.md
(no output)
$ bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)
```
Changed files: `automation/workflow/check-role-scope.sh`, `automation/tests/test-workflow.sh`, `tools/audit_repo.py`, `docs/engineering/WORKFLOW.md`, `docs/thesis/DOCX_NOTES.md`, `src/socius_engine/{graph,orchestrator,simulation}` deletions/edits, matching test edits + new `tests/unit/{test_audit_repo,test_d61_tech_debt}.py`, `benchmarks/results/external/ab-d61-manifests/*`, and the required mock re-stamp of `benchmarks/results/{summary,ablations/summary}.{csv,json}`.

## A9 — Digest/back-compat: knowingly moved pins and rationale

**Claim.** No public API/schema/digest pin moved except the ones the contract explicitly targets:
- `tests/unit/test_queries.py:20` drops `neighbours_s2` from the READ_QUERIES assertion (TD-043 deletion; the query file and method are gone, all other query assertions stay).
- `tests/unit/test_context_builder.py:337` drops only the direct `ContextBuilder._authorised` pin; the same test keeps the public `build()` fail-closed assertions (TD-034 decision).
- `tests/unit/test_d35_memory.py` drops the obsolete malformed-`SimpleNamespace` fallback test whose branch was deleted by TD-033 (valid union behavior and earlier typed refusals unchanged; D38/D47 refusal tests stay green).
- `tests/unit/test_scripted_adapter.py` drops the compatibility test of the deleted `world_fixture_payload` (TD-014 decision; all other adapter determinism/event pins stay green).
- `tests/unit/test_d37_graph_units.py` replaces the two-file scan with the repo-wide allow-list (TD-044; 27 literals counted exactly, 0 elsewhere).
- `tests/unit/test_audit_repo.py` is new (TD-010b).
No action schema, prompt manifest, digest semantics, frozen recorded digest, or API signature changed (manifest canonical hash unchanged `71c0f40a...`; the full unit/contract/e2e + integration/concurrency suites are green).

## A10 — Tech-debt observations (not fixed in-gate)

1. `gatekeeper._base_actions` now carries `# type: ignore[return]` (`gatekeeper.py:148`) because deleting the dead fallback leaves the closed-union implementation without an explicit return to mypy; a future typed exhaustiveness refactor (e.g. `assert_never` or a narrower action helper) could remove the ignore — not a D61 edit.
2. `check-role-scope.sh` cleanup parsing splits the allowance prose at the first `--`/`—`/`;`; a future path containing `--` would need a stricter header grammar. The implementation also recomputes `git diff --name-status -M` per cleanup-non-feature file; fine for ≤40-line cleanup deltas, an O(files²) cost for large deltas — not changed in-gate.
3. The inline-Cypher AST scanner intentionally treats admin DDL f-string fragments in `graph/provisioning.py` as admin DDL (excluded by the anchored query detector); it still catches any new query-like `MATCH/MERGE/...(...)` string. If a future gate wants admin DDL covered too, add it to the explicit allow-list.
4. TD-010b hashes the DOCX *sources* against the recorded digest, not the DOCX bytes themselves (per D61-D3); a stale DOCX with unchanged sources would not be detected by this check. The DOCX mtime WARN is gone in this worktree (`0 warn`).

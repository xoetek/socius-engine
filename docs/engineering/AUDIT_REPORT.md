# AUDIT_REPORT

Gate: D93-R2
Commit: d1955134221a4c620d9e371c92ac98f947cbcaae
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round **D93-R2** — independent re-audit of **D93** (speech truth: addressee on the prompt
> path, departure-mid-speech repairable refusal `E_TARGET_LEFT`, identity learned only through
> dialogue introductions with `SPEAK_TO.introduces_as`, per-observer `CALLS` name claims, lying
> allowed, strangers rendered `nieznajomy` with the key intact, engine-authored text name-free).
> This round verifies the remediation of the two Round D93-R1 PARTIAL blockers and re-confirms
> the D93 acceptance criteria against the branch diff, not `main`'s older evidence. Contract read
> from `main` (`TASKS.md`: `Gate: D93`, `Worktree: .worktrees/d93-speech-truth`, `Branch:
> feature/d93-speech-truth`, `Lifecycle: implementing`, `ImplementerWrite: benchmarks/results`,
> no `Waiver:`), resolved with `automation/workflow/gate-root.sh --status` → `Gate: D93`,
> `Lifecycle: implementing`, `Branch: feature/d93-speech-truth`, `Worktree:
> /Users/marcinnisio/Repos/socius-engine/.worktrees/d93-speech-truth`, `HEAD: d195513`,
> `Contains main: yes`, `Clean: yes`. All evidence was read and all commands were run in this
> worktree. Read-only audit: only this report was written and committed on
> `feature/d93-speech-truth`; no source/test/benchmark/world/automation/tool/contract/register/
> README/DOCX/thesis file was edited; nothing was merged or pushed.

---

## Verdict
**PASS**

Both Round D93-R1 blockers are remediated without any `src/`, prompt, harness or benchmark-
artefact change:

1. **Coverage ratchet restored.** `make coverage-ratchet` now passes all five modules with
   `src/socius_engine/graph/writer.py` back at **100.0 %** (baseline 100.0 unchanged). The
   remediated delta (`7754a91..d195513`) adds only unit tests under the D83 fake-driver pattern
   plus the A5 evidence corrections.
2. **A5 manifest hashes corrected.** The committed HEAD blobs are now quoted accurately:
   `base.json` `6002e18a…`, `new.json` `6406cf2b…`, `eligibility.json` `f4b3948e…`, canonical
   manifest hashes `1d7a0326… → 9372de0c…`; the over-run introductions (28 strings, 8 speakers
   with two variants) vs final active `CALLS` graph (25 strings, 5 targets with two variants)
   distinction is explicit.

All D93 acceptance criteria A1–A7 were substantively verified in Round D93-R1 and remain
unchanged by the remediation delta (only `tests/unit/test_d83_writer_depth.py`,
`tests/unit/test_d93_speech_truth.py`, `docs/engineering/AUDIT_ANSWERS.md` changed since the R1
report commit). This round independently re-ran the full gate set, the R2 baseline-fail proof,
the manifest hash/classification checks, the scope proof and the recorded-pair metadata spot
checks.

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d93-speech-truth` (matches `TASKS.md`) |
| Branch | `feature/d93-speech-truth` |
| HEAD (audited) | `d1955134221a4c620d9e371c92ac98f947cbcaae` (`D93-R2: unit-test D93 writer coverage gap + correct A5 manifest hashes`) |
| Main at audit | `f38ea927ee5c3aeb3ecfd1dadd3ec876f3913dce` |
| `Contains main` | **yes** (`gate-root.sh --status`; `git merge-base --is-ancestor main HEAD` rc=0) |
| Worktree status | clean (`git status --porcelain` empty; `Clean: yes`) |
| Branch diff vs `main` | 76 files: `src/socius_engine/**`, `tests/**`, `benchmarks/results/**`, `docs/engineering/AUDIT_ANSWERS.md`, `docs/engineering/AUDIT_REPORT.md` (auditor's R1 report commit `7754a91`) |
| Delta since R1 report (`7754a91..HEAD`) | 3 files: `docs/engineering/AUDIT_ANSWERS.md` (+193/−52), `tests/unit/test_d83_writer_depth.py` (+121), `tests/unit/test_d93_speech_truth.py` (+39); no `src/`, harness or benchmark-artefact change |
| Forbidden / sensitive-path diff | `examples/**`, `world/**`, `scenarios/**`, `migrations/**`, `automation/**`, `.pi/**`, `tools/**`, `benchmarks/harness/**`, `Makefile`, lockfiles, `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, thesis/DOCX → empty |
| Waiver | none |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Gate preconditions | **PASS** | `automation/workflow/gate-root.sh --status` → `Gate: D93`, `Lifecycle: implementing`, `Branch: feature/d93-speech-truth`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d93-speech-truth`, `HEAD: d195513`, `Contains main: yes`, `Clean: yes`. `git status --porcelain` empty; `git merge-base --is-ancestor main HEAD` rc=0. |
| **R1 blocker 1 remediation** — coverage ratchet | **PASS** | `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make coverage-ratchet` rc=0: `graph/budget.py 100.0 PASS`, `graph/serializer.py 99.5370… PASS`, **`graph/writer.py 100.0 PASS`** (baseline 100.0), `orchestrator/gatekeeper.py 84.756… → 87.966… PASS`, `orchestrator/validators.py 85.425… → 87.406… PASS`; `PASS: all 5 modules at or above recorded baseline`. New unit tests (`tests/unit/test_d83_writer_depth.py:673-790`, 7 test functions/11 parametrised cases; `tests/unit/test_d93_speech_truth.py:627-660`) cover the `Writer._apply` T26 `speak`/`player_speak` guard branches and `_introduce_params` non-`str`/invalid-evidence branches; `tests/coverage_baseline.json` unchanged. The two files pass on the branch: `190 passed in 0.15s`. |
| **R1 blocker 2 remediation** — A5 evidence hashes/over-run distinction | **PASS** | `shasum -a 256 benchmarks/results/external/ab-d93-manifests/*.json` → `base.json 6002e18a5c9c6d528e952e5675dc4aad500e769da9f024e27e6c9a3d78c3a309`, `new.json 6406cf2b4dd7a2acdc6585b2f4bafb816810d8149118f42577c3628b1c5ae07d`, `eligibility.json f4b3948ec7b4c01cae177e35bb0aff20d3477162789e379de8941113961d74fb`; `eligibility.json.manifest_pair` = `1d7a0326…` (base) → `9372de0c…` (new), `verdict: pair_required`, `reasons: ["manifest_hash_changed","no_prior_activation"]`, 0 changed fields. `AUDIT_ANSWERS.md` A5 quotes exactly these committed values and distinguishes over-run introductions (28 strings / 8 speakers with two variants) from the final active `CALLS` graph (25 strings / 5 targets with two variants). |
| **D93-T1 / A1** — addressee on S1 prompt path + D74 `PYTANIA` from graph rows | **PASS** | Unchanged since R1 PASS: one prompt-path query `src/socius_engine/graph/cypher/read/recent_events.cypher:1-12` projects `visibility`, `owner_id`, `collect(DISTINCT t.key) AS targets`; `graph/repository.py:230-260` normalises targets/private; `orchestrator/context_builder.py:1106-1226` renders `ZDARZ t=… <actor> -> <target>: "<summary>"` vs `<actor> (do wszystkich)` and scopes `PYTANIA` to `me in targets`, PRIVATE skipped, reply-closed. Tests `tests/unit/test_d93_speech_truth.py:165,192`, `tests/unit/test_queries.py:39,82,131`, `tests/integration/test_d93_speech_truth_graph.py:391`; all green in the 2133 unit/contract/e2e and 220 integration runs. Recorded post prompts: 4,697 directed and 1,185 `(do wszystkich)` occurrences; `PYTANIA` in 201/666 prompts. |
| **D93-T2 / A2** — `E_TARGET_LEFT` commit-time departure refusal | **PASS** | Unchanged since R1 PASS: `domain/errors.py:73-74,110-117`; `orchestrator/validators.py:680-698`; `graph/cypher/read/T26_speak_target_present.cypher:1-11`; `graph/writer.py:273-299` runs T26 before any action template for `speak`/`player_speak` and raises `Conflict(E_TARGET_LEFT, REGENERATE, expected='co_located', actual='target_left', guard='speak_target_present')`; rollback leaves zero writes. Tests `tests/unit/test_d93_speech_truth.py:475,519`; `tests/integration/test_d93_speech_truth_graph.py:148` (zero writes, actor version unchanged, C01/C05/C07/C15 clean); all green. Recorded post pair: **4** `E_TARGET_LEFT` recoveries, 0 degraded from this cause. |
| **D93-T3 / A3** — `introduces_as`, witness-scoped `CALLS`, supersede, consistency, prompt clause | **PASS** | Unchanged since R1 PASS: `domain/actions.py:56-69`; `graph/writer.py:40,577-594,909-913`; `graph/cypher/write/T25_introduce.cypher:1-14`; `orchestrator/gatekeeper.py:237-278` appends `introduce` after `speak` in the same turn commit; `graph/cypher/checks/C15_calls_integrity.cypher:1-17`, `domain/invariants.py:125-133` (INV-16/C15, 15 checks); `CALLS` directional, excluded from `KRAW`, observer-outgoing only (`context_builder.py:340-345,551-599`); pinned clause/hint `domain/prompts_pl.py:21-50,59-60`. Tests `tests/unit/test_d93_speech_truth.py:118,449,562`; `tests/integration/test_d93_speech_truth_graph.py:222,277,306,334,430`; all green. Recorded post pair: 113 introduction commits, 0 `KNOWS`-side-effect failures, C15 clean. |
| **D93-T4 / A4** — observer-scoped display names, name-free engine text, leak sweep | **PASS** | Unchanged since R1 PASS: `_observer_name_map`/`_redactor`/`_agent_ref` (`context_builder.py:551-690`), world-wide directory `GraphRepository.agent_names` (`repository.py:144-155`, `read/agent_names.cypher`) wired into S1 (`orchestrator/turn.py:203-219`) and S2 (`orchestrator/synthesizer.py:302-310`); all 15 audited render sites use claim/`nieznajomy` with key intact and own `AGENT` line unchanged; engine summaries/titles/fallbacks name-free (`prompts_pl.py:322-359`, `day_clock.py:347-351`, `graph/writer.py:777-844`, `tick_prompts.py:9-15`, `tick_turns.py:150,187`, `tick_player.py:160`). Tests `tests/unit/test_d93_speech_truth.py:296,384,629,700` and integration `:391` all green. Recorded post prompts: 5,319 placeholders, 25,877 named refs, 0 bare agent refs, 0 true-name leaks. |
| **D93-T5 / A5** — manifest classification, recorded pair, mock re-stamp | **PASS** | Manifest hashes/classification verified above (`pair_required`, 12 changed hashes, `behaviour_sha256` unchanged). Recorded pair `benchmarks/results/external/d93-pair/{base,post}/{summary.json,trace.jsonl}`: 80 trace rows per arm, both `dirty=false`, `reset_verified=true`, `incomplete=false`, model `DeepSeek-V4.1-Flash`, base commit `9f4de348…` / post commit `e7634846…`, tokens used 3,862,451 / 4,258,568. `make audit` confirms benchmark stamps `e76348461f19985268d9a00d43cacd1db78b6339` with only benchmark-neutral changes since; R2 delta touches no `src/`, harness or benchmark artefact. Negatives remain disclosed in A5 (degraded 0.71 %→5.32 % `E_SCHEMA_TYPE`, S2 id leakage 0/14→2/14, `name_match_ratio` 0.9434→0.7492, six-gram 0.0214→0.0334, no fabricated false name observed). |
| **D93-T6 / A6** — baseline fails, green gates, scope proof | **PASS** | **R2 baseline-fail independently reproduced** (`git archive 9f4de348` + current two test files in `/tmp/d93-r2-audit-base`): `pytest tests/unit/test_d83_writer_depth.py tests/unit/test_d93_speech_truth.py -k "speak_target_guard or introduce_params_rejects_non_string"` → **12 failed, 178 deselected** (missing T26 guard / `introduce` kind / `E_TARGET_LEFT`). **Gates from this worktree:** `make audit` rc=0 → `audit: 0 fail, 0 warn, 12 info`; `make lint` rc=0 → `All checks passed!`, `339 files already formatted`; `make typecheck` rc=0 → `Success: no issues found in 116 source files` / `2 source files`; `make test-prompts` rc=0 → `PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)`; `make coverage-ratchet` rc=0 (all 5 modules PASS); `make test-fast` rc=0 (`pytest tests/unit tests/contract tests/e2e` → **2133 passed, 1 skipped in 19.11s**, named loopback-bind skip); integration (`PYTHONPATH=/tmp/audit-d91-shim pytest tests/integration -o addopts="" -q -p no:cacheprovider`) → **220 passed in 38.09s**; concurrency (`PYTHONPATH=/tmp/audit-d91-shim pytest tests/concurrency …`) → **6 passed in 3.79s**. Environment note: sandbox denies testcontainers' random host port, so integration/concurrency used the existing local Neo4j `bolt://localhost:7688` via the out-of-repo `/tmp/audit-d91-shim` (same constraint as prior rounds); no repo file changed. **Scope:** R2 delta `bash automation/workflow/check-role-scope.sh implementer 7754a91` → `check-role-scope: OK (implementer, base=7754a91)`; full diff paths fall only in `src/socius_engine/`, `tests/`, `benchmarks/results/`, and the two evidence docs (`AUDIT_ANSWERS.md` implementer, `AUDIT_REPORT.md` auditor `7754a91`); running `check-role-scope.sh implementer main` reports only the auditor's own `docs/engineering/AUDIT_REPORT.md` commit. `tools/prompt_manifest.py` and `benchmarks/harness/ab_external.py` untouched. |

## Blockers

None.

## Required remediation for this gate

None. The Round D93-R1 blockers (coverage-ratchet regression and stale A5 manifest hashes) are
fixed with additive unit tests and evidence-only edits; no `src/` or benchmark-artefact
re-stamp is required. Ready for the architect's merge decision.

Out of scope (unchanged): D94 player-as-contactable-speaker, third-party name gossip, trust
effects of introductions, `examples/**` GM UI, D95 dispatch/schema health, worldgen/fixture
changes, multi-proposal S2, thesis/DOCX, D90, auth, new dependencies.

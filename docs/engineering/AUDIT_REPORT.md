# AUDIT_REPORT

Gate: D74
Commit: e39e4f371610115d1a0c8e86c6ff944baa613e17
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 138 — independent **feature audit of D74** (question follow-through, run-quality roadmap
> #4). Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D74`,
> `Worktree: .worktrees/d74-question-followthrough`,
> `Branch: feature/d74-question-followthrough`, `Lifecycle: feature`), resolved with
> `automation/workflow/gate-root.sh --status` → `Gate: D74`, `Lifecycle: feature`,
> `Branch: feature/d74-question-followthrough`, `Worktree:
> /Users/marcinnisio/Repos/socius-engine/.worktrees/d74-question-followthrough`, `HEAD: e39e4f3`,
> `Contains main: yes`, `Clean: yes`. All evidence was read from the recorded worktree; `main`'s
> older `AUDIT_REPORT.md` was not audited or reused. `TASKS.md` records no waiver for this gate.
> `docs/engineering/AUDIT_ANSWERS.md` is at `Gate: D74`, `Round: D74-R1`,
> `Status: READY_FOR_AUDIT`.
>
> Audited branch HEAD `e39e4f371610115d1a0c8e86c6ff944baa613e17`:
> implementation commit `12e4358ae82053e28b4647297c4db21eff22e226` (D74-T1..T3: shared question
> predicate, `PYTANIA` block, prompt clause, manifest mock question), evidence/artefact commit
> `0ae2a6c` (recorded pair, eligibility, mock re-stamp, D74-R1 evidence), evidence note commit
> `e39e4f3`. `main` is `944036cf989d6b8810b489f5c1c0adfaa3035a0d` (D74 contract/gate-open commit;
> code baseline `7944e64` cleanup-D73 merge); `git merge-base main HEAD` = `944036c` (contains
> `main`). Read-only audit: only this report was written and committed; no source, tests,
> benchmarks/harness, scenarios, world, automation, tools, Makefile, DOCX, thesis, README, TASKS,
> BACKLOG, TECH_DEBT, CLEANUP_ANSWERS or AUDIT_ANSWERS was edited; nothing was merged or pushed.

---

## Verdict
PASS

D74 meets the contract: one shared product-side question predicate is used by both the context
builder and `metrics.py` (no second token copy), unanswered directed questions are rendered in a
bounded `PYTANIA` block with a pinned prompt clause, PRIVATE lines never surface there, answered
questions close via the disclosed reply predicate, the manifest pair is `pair_required` with the
prompt/context hashes named and `behaviour_sha256` unchanged, and the recorded 80-tick pair is
committed honestly with before/after tables, activation count, feature-firing count and negative
results. Scope stayed inside `TASKS.md`; deterministic checks, suites and `make audit` are green.

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d74-question-followthrough` (matches `TASKS.md`) |
| Branch | `feature/d74-question-followthrough` |
| HEAD (audited) | `e39e4f371610115d1a0c8e86c6ff944baa613e17` |
| `main` | `944036cf989d6b8810b489f5c1c0adfaa3035a0d` (contains main; merge-base `944036c`) |
| Worktree status | clean at audit start (`git status --porcelain=v1` empty); contains `main`; `gate-root.sh --require-clean --require-main` → rc 0 |
| Diff vs `main` | 20 files: `src/socius_engine/domain/{__init__.py,questions.py}`, `src/socius_engine/orchestrator/{context_builder.py,turn.py}`, `benchmarks/harness/metrics.py`, `tools/prompt_manifest.py`, 4 test files, 3 manifest JSONs, treatment pair summary, re-stamped mock summary JSONs/CSVs, `docs/engineering/AUDIT_ANSWERS.md`; no out-of-scope path |
| Waiver | none (`TASKS.md` has no `Waiver:` header) |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Contract/worktree resolution | PASS | `automation/workflow/gate-root.sh --status` → `Gate: D74`, `Lifecycle: feature`, `Branch: feature/d74-question-followthrough`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d74-question-followthrough`, `HEAD: e39e4f3`, `Contains main: yes`, `Clean: yes`. `bash automation/workflow/gate-root.sh --require-clean --require-main` → rc 0. `git merge-base main HEAD` → `944036cf989d6b8810b489f5c1c0adfaa3035a0d`. |
| D74-T1 / A1 shared question predicate | PASS | `src/socius_engine/domain/questions.py:30-52` defines the disclosed 14-token `QUESTION_TOKENS` set (`?` plus `czy`, `dlaczego`, `gdzie`, `ile`, `jaka`, `jakie`, `jaki`, `kiedy`, `kto`, `odpowiedz`, `podaj`, `pokaż`, `powiedz`, `wyjaśnij`; Polish `jak` excluded), `QUESTION_PREDICATE_RULE`, `normalise_question_tokens`, `question_marker`, `is_question`; re-exported from `src/socius_engine/domain/__init__.py:163-169,227-232`. `benchmarks/harness/metrics.py:96` imports `QUESTION_PREDICATE_RULE`/`question_marker`; the local `QUESTION_TOKENS` copy is gone (verified by `rg -n 'QUESTION_TOKENS'` — only the product module, re-export, tests and docs), `_question_marker` delegates at `:1105-1111`, and `answerhood_from_reports` emits the shared rule at `:1233`. Parity tests: `tests/unit/test_d74_questions.py` (11 tests incl. `jak` exclusion, punctuation/case, non-string, supplied-tokens) and `tests/unit/test_d74_predicate_parity.py` (8 tests incl. no local token copy, token-table parity, `?` precedence, `jak` excluded both paths, `answerhood_from_reports` uses shared predicate). Focused run: `207 passed in 1.08s` (D74 tests + manifest + D46/D73/prompt/context/metrics pins). |
| D74-T2 / A2 `PYTANIA` block, prompt clause, private/replied tests | PASS | `context_builder.py:43-48` discloses bounds `QUESTION_WINDOW_TICKS = 20`, `QUESTION_MAX_ITEMS = 3`, `QUESTION_MAX_TEXT_CHARS = 200`; `SECTION_ORDER` places `PYTANIA` immediately after `AGENT` (`:49-59`, assembled at `:372-379`); block built at `:262-264` from visible events merged field-wise (`:240-260`, preserving Event-node `visibility`/`owner_id`) by `_question_lines`/`_speech_row`/`_row_targets`/`_strip_agent_handle` (`:796-905`). Candidates are `agent_speech`/`dialogue` rows with non-empty summary, `me in targets`, `actor != me`, question-shaped under the shared predicate, within the 20-tick window, visibility `PUBLIC`/`LOCATION` and not `private`; replies close when a later visible speech row from `me` targets the asker (strictly greater tick, disclosed). `turn.py:221-226` defines `QUESTION_ANSWER_CLAUSE`, appended verbatim to `SYSTEM_PROMPT` at `:248`; D22 clause intact. Tests in `tests/unit/test_d74_question_followthrough.py` (21 tests): directed question renders exact `PYTANIE od a:barris (Barris) (czeka na odpowiedź): "Kiedy oddasz dług?"`; dialogue Event-node path; comma/`a:` targets; name-key fallback; statement/other-addressee/own-question negative cases; PRIVATE row, `private=True` and PRIVATE Event node never in `PYTANIA` (owner still sees it only in `ZDARZENIA`); reply-to-asker and dialogue reply close; wrong-target/untargeted/same-tick replies do not close; newest-3 cap, inclusive window boundary, dedupe, 200-char cap/pipe sanitisation, `SECTION_ORDER`, byte-identical no-question context + `prompt_hash` pin, prompt-clause pin, and `TurnRunner.prepare` observation path for targeted agent only. Disclosed limitations in A2/A9 (D46 collapsed witness targets; graph `recent_events` has no `target_key`; lexical proxy) are honest and stay within the contract's explicit out-of-scope boundary (no D46 stimulus shape/weights change, no graph/schema change). |
| D74-T3 / A3 manifest `pair_required` and hashes | PASS | `tools/prompt_manifest.py:71-74,263-267,318-332,384-396` adds the mock question Event row (`barris` → `kael`, `"Kael, czy oddasz dług?"`, tick 0, same tick so open) to both `_mock_context` and `_StubRepository.recent_events`. Verified `benchmarks/results/external/ab-d74-manifests/base.json` is byte-identical to `main:benchmarks/results/external/ab-d73-manifests/new.json` (sha256 `77fab7af…97b832`), `new.json` sha256 `5cf01d56…b43d8`, `eligibility.json` sha256 `007a9e09…1cc9b`1. Re-read `eligibility.json`: `pair_required: true`, `verdict: "pair_required"`, `reasons: ["manifest_hash_changed"]`, `activation_count: 7`, `measurement_gate: false`, `digest_changed: false`, `dispatch_changed: false`, `manifest_pair.hashes_equal: false`; changed hashes are `system_prompt_sha256` and all six `mock_context_sha256.*` entries. `behaviour_sha256` is unchanged (`f2551d4cdc63069ba92a7ae168eb98d49d429afac761d6dbff2c7b9a5bb75bac`) together with `action_schema_sha256`, `fixture_sha256`, `structured_hint_sha256`, S2 and repair hashes. Manifest tests in `tests/unit/test_prompt_manifest.py:293-383` pin the two Event nodes/rows, rendered `PYTANIA` line, and that mutating the question to a statement removes the block and moves `mock_context_sha256["turn_0"]` while eligibility stays `pair_required`; full manifest test file passed in the 207-test focused run. |
| D74-T4 / A4 recorded 80-tick pair, tables, activation count, negatives | PASS | Verified `benchmarks/results/external/ab-armB-d74/summary.json` (sha256 `4f8422d1…06c48c`, matches A4): `commit=12e4358ae82053e28b4647297c4db21eff22e226`, `dirty=false`, `reset_verified=true`, `ticks_completed=80/80`, `incomplete=false`, `budget_ok=true`, scenario `scale-20-42`, seed 42, `batch_size=16`, `pause_s=0.0`, `system2.every_n_ticks=5`, declared budget 12,000,000 / used 7,696,154, model `deepseek-flash` resolved `{"id":"deepseek-flash","name":"DeepSeek-V4.1-Flash","owned_by":"deepseek"}`, 982 turns / 61 degraded (0.0621; `E_SCHEMA_TYPE 60`, `E_CYPHER_LEAK 1`), S2 calls 14 / committed 6 / rejected 8 `E_EVIDENCE_UNRESOLVED`. Baseline `benchmarks/results/external/ab-armB-d73/summary.json` (sha256 `8f631cde…2caf75a0`) is untouched vs `main`, `dirty=false`, same protocol, and `git diff --name-only 7cce90d 7944e64 -- src benchmarks/harness` is empty, so using the D73 treatment arm as the fresh baseline is contract-compliant. Re-read summary metric tables match A4 exactly: questions 335 → 190; `answered_any@5` 0.5224 → 0.7895, `@15` 0.5821 → 0.8105; `answered_lexical@5` 0.4269 → 0.6947, `@15` 0.4507 → 0.7211; `reply_was_question@5` 46 → 28, `@15` 53 → 29; `reply_was_question_ratio@5` 0.1373 → 0.1474 (regression, disclosed), `@15` 0.1582 → 0.1526; `tick_distance@5` 120/28/10/11/6 → 138/8/3/1; horizon-window@5 34 → 14; `id_leakage` 101/630 = 0.1603 → 62/666 = 0.0931; name match 0.8905 → 0.8979; claims precision 0.8333 → 0.7818; verified closures 45 → 43; action counts match A4. Independently counted from the treatment trace (`trace.jsonl`, gitignored): 666 committed `SPEAK_TO` utterances, 190 question-shaped under the shared predicate, 181 of their named targets had a turn at the next tick — feature-firing count matches A4's 190/181 (not a zero activation). A4/D74-D5 activation count is transparently fixed at 7/9 intended-direction outcomes, with the two negative outcomes (`reply_was_question_ratio@5` up, degraded rate 4.43% → 6.21%) and other regressions stated; no thresholds, no cherry-picked seed. |
| A5 suites, lint, typecheck, `make audit`, mock re-stamp | PASS | Run from the worktree: `make audit` → `audit: 0 fail, 0 warn, 9 info` (exit 0; both bench rows `stamped 12e4358…; only docs/artefacts changed`). `make lint` → `All checks passed!` / `280 files already formatted`. `make typecheck` → `Success: no issues found in 98 source files`. `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` → `1527 passed in 6.28s`. Focused D74+pin run → `207 passed in 1.08s`. Mock re-stamp verified: both `benchmarks/results/summary.csv`/`.json` (30 rows) and `ablations/summary.csv`/`.json` (40 rows) are stamped `12e4358ae82053e28b4647297c4db21eff22e226`, `dirty=False`, and against `main` only `commit` and `wall_s` changed in every row (no context/behaviour change). Default integration/concurrency run in the sandbox hits the pre-existing testcontainers Docker-Reaper socket block (`PermissionError: [Errno 1] Operation not permitted`, `tests/conftest.py:36`, 198 errors) — environment-only networking, not a repo finding; re-run with the existing environment-only local-Neo4j shim (`PYTHONPATH=/private/tmp/d70-shim`, pointing at `bolt://127.0.0.1:7688`) → `199 passed in 29.99s`. |
| A6 honest reading | PASS | `AUDIT_ANSWERS.md` A6 states mechanism proof is deterministic and unit-pinned, the recorded pair is one stochastic sample (seed 42, one provider/model, one 80-tick run per arm), `answered_lexical` is a token/bigram proxy not comprehension, proximity vs lexical gap is reported rather than collapsed, the question denominator fell 335 → 190 (−43.3%), raw counts are not directly comparable, and negative results/regressions are named; no thresholds or cherry-picked seed are claimed. Matches the committed summaries. |
| A7 scope boundary | PASS | `bash automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)`. `git diff --name-only main...HEAD` matches the declared paths in `TASKS.md` `ImplementerWrite` (`src/socius_engine/domain`, `src/socius_engine/orchestrator`, `benchmarks/harness`, `benchmarks/results`, `tests`, `docs/engineering`, `tools`); `git diff --name-only main...HEAD -- docs/engineering/TASKS.md docs/engineering/BACKLOG.md docs/engineering/AUDIT_REPORT.md docs/engineering/TECH_DEBT.md README.md world scenarios docs/thesis .pi pyproject.toml uv.lock Makefile automation` is empty (rc 0), and `git diff --check main...HEAD` excluding the two generator-written CRLF benchmark CSVs is clean. No new dependencies, no D75+ activation/S2 scope, no D46 stimulus/weight change, no `event_priority`, no private-visibility projection change, no historical arm/manifest/DOCX/thesis edit. |
| A8 digest/back-compat | PASS | Prompt-affecting manifest hashes moved as disclosed (system prompt clause + all six mock contexts from the mock question row/`PYTANIA` block) while `behaviour_sha256`, action schema, fixture, structured hints, S2 prompt/contract/proposal and repair hashes are unchanged. No action/schema/model field or dispatch semantics changed; `deterministic_digest()` logic is untouched. `BuiltContext.prompt_hash` is `sha256(self.text)`, so contexts without open questions remain byte-identical and keep the pinned hash (`test_context_without_questions_is_byte_identical_pin`, `942461b9…295b58`); contexts that render `PYTANIA` move their prompt hash by design. Historical arms/traces/`ab-armB-d73`/`ab-d73-manifests` are untouched. Digest/replay unit+contract+e2e suites passed in `1527 passed`. |
| A9 tech-debt observations | PASS | A9 records four in-gate-unfixed observations with file/line context and rationale: D46 collapsed witness addressing (out of scope per `TASKS.md`), graph `recent_events` lacking `target_key` limiting persistence beyond the next-turn stimulus (graph/write-path change outside D74), lexical proxy ceiling (`questions` denominator fell 43%), and prompt-clause breadth / `E_SCHEMA_TYPE` 37 → 60 drift. No out-of-scope fix was slipped into the branch. |

## Blockers

None.

## Required remediation for this gate

None. The implementation, manifests, recorded pair, mock re-stamp and evidence satisfy D74-T1..T4
and A1–A9; scope and deterministic checks are green, and the integration/concurrency default-sandbox
failure is environment-only (verified green with the local-Neo4j environment shim). The branch is
ready for the architect to request merge approval. The README milestone/status row remains
architect-owned and was not edited.

---

1 The eligibility file body was re-read; its on-disk sha256 matches A3's cited value
`007a9e09407533b443d0e4730749f30ca420d3c6aaa5868ccd8c1fff8e21cc9b`.

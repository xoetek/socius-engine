# AUDIT_ANSWERS

Gate: D74
Round: D74-R1
Status: READY_FOR_AUDIT

> **D74 question follow-through (run-quality roadmap #4).** Worktree
> `.worktrees/d74-question-followthrough`, branch `feature/d74-question-followthrough`.
> Implementation commit: `12e4358ae82053e28b4647297c4db21eff22e226`
> (`D74-T1..T3: shared question predicate, PYTANIA block, prompt clause, manifest mock question`).
> Branch base: `main` `944036c` (contract docs / gate-open commit; code baseline `7944e64`
> cleanup-D73 merge; `git merge main` -> `Already up to date.`).
> Evidence commit: the branch tip containing this file, the pair summary, the manifest
> eligibility file and the re-stamped mock benchmark summaries.
>
> **Subagents used** (routing table, `agentScope="both"`, `confirmProjectAgents=false`,
> sequential in this same worktree — no parallel writers; no built-in `worker`/`tester`):
> - **impl-graph** — `src/socius_engine/domain/questions.py` + domain `__init__` export +
>   `tests/unit/test_d74_questions.py`.
> - **impl-bench** — `benchmarks/harness/metrics.py` shared-predicate import + parity test
>   `tests/unit/test_d74_predicate_parity.py`.
> - **impl-orchestrator** — `orchestrator/context_builder.py` `PYTANIA` block,
>   `orchestrator/turn.py` prompt clause, `tests/unit/test_d74_question_followthrough.py`,
>   `test_context_builder.py` prefix allowlist.
> - **impl-tooling** — `tools/prompt_manifest.py` mock question Event row + `_mock_context`
>   update, `tests/unit/test_prompt_manifest.py` updates.
> The lead implementer reviewed the diff, ran the integration/concurrency suites, the recorded
> provider arm, the manifest pair/eligibility, the mock re-stamp and this evidence file.
>
> Environment notes: `uv` cache was read-only in subagent/role shells, so unit/lint commands used
> the worktree `.venv` binaries; the recorded provider treatment arm ran on the loopback Neo4j
> test container (`bolt://localhost:7688`, `neo4j`/`testpass`, database `neo4j`), and
> integration/concurrency used the environment-only `/private/tmp/d70-shim` testcontainers shim
> pointing at that same container **after** the provider run finished (no concurrent DB use).
> `UV_CACHE_DIR=/Users/marcinnisio/Repos/socius-engine/.runtime/cache` was used for the offline
> wheel/sdist packaging test and the mock benchmark re-stamp.

## A1 — One shared question predicate in `src/` (+ parity test)

**Claim.** The question predicate now lives once in product code:
`src/socius_engine/domain/questions.py:30-52` defines the disclosed 14-token
`QUESTION_TOKENS` set (`?` plus `czy`, `dlaczego`, `gdzie`, `ile`, `jaka`, `jakie`, `jaki`,
`kiedy`, `kto`, `odpowiedz`, `podaj`, `pokaż`, `powiedz`, `wyjaśnij`; Polish `jak` deliberately
excluded), `QUESTION_PREDICATE_RULE` (`:50-52`),
`normalise_question_tokens` (`:55-65`), `question_marker` (`:68-83`) and `is_question` (`:86-88`).
Re-exported from `src/socius_engine/domain/__init__.py:163-169,227-232`.
`benchmarks/harness/metrics.py:96` imports `QUESTION_PREDICATE_RULE` and `question_marker`; the
local token copy is gone; `_question_marker` delegates at `:1105-1111` and the metric emits the
shared rule at `:1233`. Behaviour is byte-identical for old summaries.

**Tests.** `tests/unit/test_d74_questions.py:16` (exact disclosed token set), `:41` (`?` wins),
`:68` / `:92` (token table + marker identity), `:96` (`jak` excluded: "jak mówiłem" -> None,
"Jak się masz?" -> "?"), `:126` (non-string -> None).
`tests/unit/test_d74_predicate_parity.py:71` (metrics has no local `QUESTION_TOKENS` copy;
source imports the product module), `:79` / `:105` (token-table parity product vs metric),
`:121` / `:127` / `:136` / `:142` (`?`, `jak`, non-question, punctuation/case parity), `:196`
(`answerhood_from_reports` counts a `kto` utterance and ignores `jak mówiłem wcześniej`).

**Command + output.**
```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d74_questions.py tests/unit/test_d74_predicate_parity.py tests/unit/test_d71_measurement_truth.py tests/unit/test_d25_measurement.py tests/unit/test_ab_metrics.py -q -o addopts="" -p no:cacheprovider
124 passed in 0.50s
$ .venv/bin/ruff check src/socius_engine/domain/questions.py src/socius_engine/domain/__init__.py benchmarks/harness/metrics.py tests/unit/test_d74_questions.py tests/unit/test_d74_predicate_parity.py
All checks passed!
```

## A2 — Directed open questions (`PYTANIA`) + prompt clause + private/replied tests

**Claim.** `ContextBuilder` renders a dedicated `PYTANIA` section
(`context_builder.py:52` in `SECTION_ORDER`, assembled right after mandatory `AGENT` at
`:372-379`, built at `:262-264`). A speech row is `kind` `agent_speech`/`dialogue` (casefolded)
with non-empty summary (`_speech_row` `:820-834`); targets are parsed from
`target_key`/`target` (comma list) and/or `targets`, with `a:` handles stripped (`_row_targets`
`:799-817`). A candidate question is addressed to this agent (`me in targets` and `actor != me`),
question-shaped under the shared `question_marker`, within the disclosed bound, and visible:
`QUESTION_WINDOW_TICKS = 20`, `QUESTION_MAX_ITEMS = 3`, `QUESTION_MAX_TEXT_CHARS = 200`
(`:46-48`); only visibility `PUBLIC`/`LOCATION` and not `private` rows qualify (`:871-875`).
Event-node merge now carries `visibility`/`owner_id` and merges caller rows field-wise
(`:243-260`) so a `recent_events`/observation override cannot strip a PRIVATE event's visibility;
a PRIVATE line never surfaces in `PYTANIA` (D59). **Open predicate (disclosed):** a question is
open iff no speech row in the visible events has actor == this agent, targets include the asker,
and tick strictly greater than the question tick (`:851-855,893-900`); the engine never forces a
reply. Newest-first deterministic order, dedupe by `(actor, normalised summary)`, cap 3
(`:882-905`). Line format: `PYTANIE od {agent_ref} (czeka na odpowiedź): "{summary}"` (`:901-903`,
D73 name-beside-key `a:<key> (<name>)` with key fallback).

`turn.py:221-226` defines `QUESTION_ANSWER_CLAUSE` (Polish: in section `PYTANIA`, a question
addressed to you -> answer this turn with `SPEAK_TO` to the asker, not another question) and
appends it to `SYSTEM_PROMPT` at `:248`; the existing D22 dialogue clause stays intact.

**Known limitation (disclosed, not a silent claim).** D46's `AGENT_SPEECH` stimulus collapses
named listener + co-located witnesses into `target_ids`, so a visible `AGENT_SPEECH` row's target
list contains every participant and this block treats `me in targets` as "addressed to this
agent"; the named listener is not distinguished without changing the D46 stimulus shape (out of
scope). Committed `dialogue` Event rows / mock rows carry an explicit `target_key` and are
matched exactly.

**Tests.** `tests/unit/test_d74_question_followthrough.py:83` (directed AGENT_SPEECH renders
`PYTANIA` + exact line), `:93` (dialogue Event node path), `:111` (comma/`a:` targets), `:122`
(key fallback), `:143` (statement does not render), `:150` / `:157` (other addressee / own question
suppressed), `:164` / `:177` (PRIVATE row, private flag, PRIVATE Event node never in `PYTANIA`;
owner still sees it in ZDARZENIA only), `:201` / `:214` (reply to asker closes question),
`:227` / `:239` / `:251` (reply to another / untargeted / same tick does not close),
`:266` (newest 3 cap + old drop), `:287` (window boundary inclusive), `:297` dedupe, `:306`
text cap/pipe sanitisation, `:318` `SECTION_ORDER`, `:333` byte-identical no-question pin,
`:364` prompt clause pinned, `:412` `TurnRunner.prepare` observation path (targeted agent only).
Existing pins kept green: `test_context_builder.py` (its prefix allowlist gained `PYTANIE`),
`test_prompt_fixes.py`, `test_d46_stimulus.py`, `test_d73_identity_naming.py`, `test_d36_tick.py`.

**Command + output.**
```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d74_question_followthrough.py tests/unit/test_context_builder.py tests/unit/test_prompt_fixes.py tests/unit/test_d73_identity_naming.py tests/unit/test_d36_tick.py tests/unit/test_d46_ambient.py -q -o addopts="" -p no:cacheprovider
106 passed in 0.15s
```

## A3 — Manifest `pair_required`, changed hashes, mock row, `behaviour_sha256` unchanged

**Claim.** `tools/prompt_manifest.py` adds a mock question Event row:
constants `MOCK_QUESTION_KEY`/`MOCK_QUESTION_SUMMARY`/`MOCK_QUESTION_ASKER`/`MOCK_QUESTION_TARGET`
at `:71-74`, row builder `_mock_question_row` at `:318-332` (dialogue, from `barris` to root
`kael`, same tick as the greeting so no later reply -> open), Event node at `:384-396`,
`_StubRepository.recent_events` returns both rows at `:263-267`. `PYTANIA` therefore renders in
the mock prompt and both the prompt clause and the event-derived block move the manifest.

Manifest pair (both `--s2 --ticks 1 --context-budget 1200 --fixture world/demo_v1.json`):
- `benchmarks/results/external/ab-d74-manifests/base.json` sha256
  `77fab7af5a227ecc6ece3b82e802c18721f9b6855e412b90304e39e985797832` (matches D73 `new.json`
  baseline; generated from the branch-base code tree).
- `benchmarks/results/external/ab-d74-manifests/new.json` sha256
  `5cf01d56f1a4d1de8e8122786a6fedb75a1fcf8e93cab62f062769769a3b43d8`.
- `benchmarks/results/external/ab-d74-manifests/eligibility.json` sha256
  `007a9e09407533b443d0e4730749f30ca420d3c6aaa5868ccd8c1fff8e21cc9b`.

Eligibility (`--activation-count 7`, the D74-D5 activation count, `--measurement-gate` not set;
the pair is required by the moved prompt/context hash): `pair_required: true`,
`verdict: "pair_required"`, `reasons: ["manifest_hash_changed"]`, `changed_fields: []`,
`digest_changed: false`, `dispatch_changed: false`, `manifest_pair.hashes_equal: false`, base
content hash `61864f41…74e6b`, new content hash `dab08b1c…6e727`. Changed hashes (7):
`system_prompt_sha256` and all six `mock_context_sha256.{turn_0, turn_0_repair, repeat_turn_0,
repeat_turn_1, repeat_turn_1_repair, s2_turn_0}`. **`behaviour_sha256` is unchanged**
(`f2551d4cdc63069ba92a7ae168eb98d49d429afac761d6dbff2c7b9a5bb75bac`), as are
`action_schema_sha256`, `fixture_sha256`, `structured_hint_sha256`, S2 prompt/contract/proposal
and repair-text hashes.

**Tests.** `tests/unit/test_prompt_manifest.py:293` (two mock Event nodes + matching two
`recent_events` rows exact), `:349` (rendered mock prompt contains `PYTANIA` + exact
`PYTANIE od a:barris (Barris) …`), `:360` (monkeypatching the question row to a statement removes
`PYTANIA` and moves `mock_context_sha256["turn_0"]`; eligibility remains `pair_required`); all
existing manifest movement/determinism/eligibility tests stay green.

**Command + output.**
```text
$ .venv/bin/python tools/prompt_manifest.py manifest --s2 --out benchmarks/results/external/ab-d74-manifests/new.json
$ .venv/bin/python tools/prompt_manifest.py eligibility --base .../base.json --new .../new.json --activation-count 7 --out .../eligibility.json
# {"activation_count": 7, "changed_hashes": ["mock_context_sha256.repeat_turn_0", ..., "system_prompt_sha256"], "pair_required": true, "verdict": "pair_required"}
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_prompt_manifest.py tests/unit/test_d74_question_followthrough.py -q -o addopts="" -p no:cacheprovider
57 passed in 0.97s
```

## A4 — Recorded 80-tick pair, D71 metric tables, activation count, negative results

**Baseline.** Per D74-D4, the fresh baseline is the D73 treatment arm
`benchmarks/results/external/ab-armB-d73/summary.json` (sha256
`8f631cde41d5d87873731a02f3b7d364c46814d74958ff7646f9ed8a2caf75a0`; commit `7cce90d`, recorded
in D73-R1, 80/80 ticks). That commit and the branch-base merge `7944e64` have identical engine and
harness code: `git diff --name-only 7cce90d 7944e64 -- src benchmarks/harness` is empty (only
docs/tests/manifests/bench artefacts changed in cleanup-D73). So no second base provider spend was
needed; the D73 treatment numbers are the before column and match the contract's stated baseline
(questions 335, `answered_any@5` 52.2 %, `answered_lexical@5` 42.7 %).

**Treatment arm (implemented at clean commit `12e4358`).** Output
`benchmarks/results/external/ab-armB-d74/summary.json` (sha256
`4f8422d100d861268e167567f81cb6e31e52f6ec267a0961d0070ea0ae06c48c`, `commit=12e4358…`,
`dirty=false`, `reset_verified=true`). Canonical command recorded in the summary:
```text
uv run python benchmarks/harness/ab_external.py --arm B_d74 --ticks 80 --seed 42 \
  --scenario scenarios/scale-20.json --s2 --system2-every 5 --batch-size 16 --pause 0 \
  --budget-tokens 12000000 --capture-rejections \
  --out benchmarks/results/external/ab-armB-d74 --database neo4j
```
Actually invoked in the worktree with `NEO4J_URI=bolt://localhost:7688 NEO4J_USER=neo4j
NEO4J_PASSWORD=testpass NEO4J_DATABASE=neo4j` and `.venv/bin/python`. Scenario label
`scale-20-42`; model `deepseek-flash` resolved to `{"id":"deepseek-flash","name":
"DeepSeek-V4.1-Flash","owned_by":"deepseek"}`; `ticks_requested=80`, `ticks_completed=80`,
`incomplete=false`, `budget_ok=true`; traces are gitignored and not committed.

| Field | Base `ab-armB-d73` (`7cce90d`, code = `7944e64`) | Treatment `ab-armB-d74` (`12e4358`) |
|---|---|---|
| ticks completed / requested | 80 / 80 | 80 / 80 |
| incomplete / budget_ok | false / true | false / true |
| declared budget / used tokens | 12,000,000 / 7,022,169 | 12,000,000 / 7,696,154 |
| usage calls / attempts | 1153 / 1153 | 1273 / 1275 |
| prompt / completion tokens | 6,159,752 / 862,417 | 6,861,527 / 834,627 |
| wall_s | 1459.41 | 1532.42 |
| turns / degraded / rate | 903 / 40 / 0.0443 | 982 / 61 / 0.0621 |
| degraded_reasons | `E_SCHEMA_TYPE 37, E_REF_UNKNOWN_AGENT 1, E_REPEATED_DIALOGUE 1, E_TRUNCATED 1` | `E_SCHEMA_TYPE 60, E_CYPHER_LEAK 1` |
| conflict_retry | 1 | 4 |
| S2 calls / skipped / barrier_skipped | 15 / 144 / 79 | 14 / 140 / 74 |
| S2 rejection_reasons | `E_EVIDENCE_UNRESOLVED 13, E_REF_UNKNOWN_AGENT 1` | `E_EVIDENCE_UNRESOLVED 8` |

**D71 answerhood table (numbers, no thresholds).**

| Metric | Base `ab-armB-d73` | Treatment `ab-armB-d74` |
|---|---|---|
| questions | 335 | 190 |
| question_markers | `? 221, powiedz 52, czy 21, kto 14, gdzie 11, ile 5, pokaż 5, podaj 4, jaka 1, odpowiedz 1` | `? 92, powiedz 43, gdzie 19, kto 17, czy 10, ile 3, pokaż 3, podaj 2, kiedy 1` |
| `answered_any@5` | 175/335 = 0.5224, Wilson [0.4689, 0.5753] | 150/190 = 0.7895, Wilson [0.7261, 0.8414] |
| `answered_any@15` | 195/335 = 0.5821, [0.5286, 0.6337] | 154/190 = 0.8105, [0.7489, 0.8599] |
| `answered_lexical@5` | 143/335 = 0.4269, [0.3750, 0.4804] | 132/190 = 0.6947, [0.6259, 0.7558] |
| `answered_lexical@15` | 151/335 = 0.4507, [0.3983, 0.5043] | 137/190 = 0.7211, [0.6534, 0.7800] |
| `reply_was_question@5` (count / ratio) | 46 / 0.1373 [0.1045, 0.1783] | 28 / 0.1474 [0.1040, 0.2047] |
| `reply_was_question@15` (count / ratio) | 53 / 0.1582 [0.1230, 0.2011] | 29 / 0.1526 [0.1084, 0.2106] |
| `answered_5` / `answered_15` (legacy keys) | 175 / 195 | 150 / 154 |
| `tick_distance@5` | `1:120, 2:28, 3:10, 4:11, 5:6` | `1:138, 2:8, 3:3, 4:1` |
| `tick_distance@15` | `1:120, 2:28, 3:10, 4:11, 5:6, 6:6, 7:3, 8:3, 9:1, 11:2, 12:1, 13:1, 14:1, 15:2` | `1:138, 2:8, 3:3, 4:1, 9:1, 13:2, 15:1` |
| `same_tick_replies@5` | 71 | 51 |
| `questions_in_horizon_window@5` / `@15` | 34 / 83 | 14 / 46 |
| `answerable_questions@5` / `@15` | 301 / 252 | 176 / 144 |

**Other D71 tables (still reported).**

| Metric | Base | Treatment |
|---|---|---|
| `id_leakage` (utterances) | 101/630 = 0.1603 (102 matches, all `agent_id`) | 62/666 = 0.0931 (62 matches, all `agent_id`) |
| `id_leakage.s2_summaries` | 1/1 = 1.0 | 2/6 = 0.3333 (`agenta 0019` 1, handle `i:item_0000` 1) |
| `name_match_ratio` / `unresolvable_address_ratio` | 0.8905 / 0.0 | 0.8979 / 0.0 |
| `distinct_first_content_token_ratio` | 0.3794 | 0.4069 |
| `six_gram_reuse.reused_ratio` | 0.0247 | 0.0322 |
| claims / claims precision | 54 / 0.8333 | 55 / 0.7818 |
| verified_task_closures | 45 | 43 |
| actions | `SPEAK_TO 630, MOVE_TO 97, INTERACT_WITH 1, BEGIN_TASK 57, COMPLETE_TASK 54, PAY_GOLD 3, WAIT 61` | `SPEAK_TO 666, MOVE_TO 88, INTERACT_WITH 1, BEGIN_TASK 57, COMPLETE_TASK 55, PAY_GOLD 4, IMPROVISE 6, WAIT 105` |
| effect_changes | 1 | 1 |

**Feature firing in the recorded sample (count).** From the treatment trace, 190 committed
`SPEAK_TO` dialogues match the shared predicate (same as the 190 answerhood questions), and 181
of their named targets had a turn at the next tick; the block is deterministic, so those 181 are
a lower bound on rendered `PYTANIE` lines (co-located witnesses in the D46 target list can add
more). The block is therefore populated in the recorded sample, not a zero activation.

**Activation count (D74-D5, count not adjective).** Fixed outcome set = the eight D71 answerhood
directional outcomes plus degraded rate, each with its intended direction:

| Outcome | Intended | Base -> Treatment | Moved |
|---|---|---|---|
| `answered_any@5` ratio | up | 0.5224 -> 0.7895 | yes |
| `answered_any@15` ratio | up | 0.5821 -> 0.8105 | yes |
| `answered_lexical@5` ratio | up | 0.4269 -> 0.6947 | yes |
| `answered_lexical@15` ratio | up | 0.4507 -> 0.7211 | yes |
| `reply_was_question@5` count | down | 46 -> 28 | yes |
| `reply_was_question@15` count | down | 53 -> 29 | yes |
| `reply_was_question_ratio@5` | down | 0.1373 -> 0.1474 | **no (up)** |
| `reply_was_question_ratio@15` | down | 0.1582 -> 0.1526 | yes |
| degraded rate | down | 0.0443 -> 0.0621 | **no (up)** |

**Activation count = 7 / 9 moved in the intended direction.** Negative results/regressions are
stated, not hidden: `reply_was_question_ratio@5` rose slightly (count fell 46 -> 28 only because
total questions fell 335 -> 190), degraded rate rose 4.43 % -> 6.21 % (61/982 turns;
`E_SCHEMA_TYPE` 60), total questions fell 43.3 %, `six_gram_reuse` rose 0.0247 -> 0.0322, and
claims precision fell 0.8333 -> 0.7818 (45 -> 43 verified closures). Positive off-target shifts:
`id_leakage` fell 0.1603 -> 0.0931, `name_match_ratio` rose 0.8905 -> 0.8979, S2 summary leakage
count 1/1 -> 2/6. No threshold is claimed; single seed, one provider, one 80-tick run per arm.

## A5 — No-regression suites, lint, mypy, audit, mock re-stamp and pins

**Claim.** After `git merge main` (`Already up to date.`), the final tree is green:
unit/contract/e2e `1527 passed`; integration/concurrency `199 passed`; ruff check + format clean;
mypy strict 98 files clean; `make audit` 0 fail / 0 warn. Mock scripted benchmarks were re-stamped
at clean implementation commit `12e4358` (`dirty=false`) with the environment-only testcontainers
shim: `benchmarks/results/summary.csv` 30/30 rows, `benchmarks/results/ablations/summary.csv`
40/40 rows, all stamped `12e4358ae82053e28b4647297c4db21eff22e226`; diff vs `main` moved only
`commit` and `wall_s` (context tokens/behaviour byte-identical; the scripted demo has no
question-shaped event rows, so the new block did not fire there). Degraded totals remain 0
(matrix) and 10 (pre-existing activation ablation rows).

**Commands + output.**
```text
$ git merge main
Already up to date.
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1527 passed in 6.78s
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/private/tmp/d70-shim \
    UV_CACHE_DIR=/Users/marcinnisio/Repos/socius-engine/.runtime/cache \
    .venv/bin/python -m pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider
199 passed in 32.55s
$ .venv/bin/ruff check . && .venv/bin/ruff format --check .
All checks passed!
280 files already formatted
$ MYPY_CACHE_DIR=/tmp/d74-final-mypy .venv/bin/mypy --strict src/socius_engine
Success: no issues found in 98 source files
$ .venv/bin/python tools/audit_repo.py
audit: 0 fail, 0 warn, 7 info   # pre-evidence-commit; post-evidence-commit make audit -> 0 fail, 0 warn, 9 info (bench rows only docs/artefacts changed since 12e4358)
```
Updated pins kept green: `test_d46_stimulus.py` (stimulus shape untouched),
`test_context_builder.py`, `test_prompt_fixes.py` (event recency/events_kept),
`test_ab_metrics.py` / `test_d25_measurement.py` / `test_d71_measurement_truth.py`,
`test_prompt_manifest.py`, D73 render pins (`test_d73_identity_naming.py`), and the mock
`test_prompt_manifest.py` row assertions updated honestly for the added question Event.

## A6 — Honest reading (proxy, proximity vs lexical gap, single seed/provider, no thresholds)

- **Mechanism proof is deterministic, not the pair.** The shared predicate, `PYTANIA` block
  (including private/replied/window/cap/negative cases), prompt clause, mock question row and
  manifest movement are pinned by unit tests that fail if the code is removed (`A1`–`A3`,
  `test_d74_question_followthrough.py`, `test_d74_predicate_parity.py`,
  `test_prompt_manifest.py`). No engine forces a reply; the model chooses.
- **The recorded pair moved answerhood in the intended direction on the primary metrics.**
  Proximity replies `answered_any@5` 52.24 % -> 78.95 %, lexical-overlap replies
  `answered_lexical@5` 42.69 % -> 69.47 % (`@15` 45.07 % -> 72.11 %), and the count of replies
  that are themselves questions fell 46 -> 28 (`@15` 53 -> 29). The lexical figure is a disclosed
  token/bigram-overlap proxy, **not comprehension**; proximity replies include non-answers, which
  is why the proximity-vs-lexical gap (18.4 points base, 9.5 points treatment) is reported beside
  it rather than collapsed.
- **The denominator moved.** Total question-shaped utterances fell 335 -> 190 (-43.3 %), so raw
  counts are not directly comparable and `reply_was_question_ratio@5` rose slightly (0.1373 ->
  0.1474) while its absolute count fell; fewer questions is a side effect, not a separately
  claimed win. `tick_distance@5` shifted to same/next-tick replies (138 at distance 1) and
  horizon-window questions fell 34 -> 14 (mostly a denominator effect).
- **Negative results recorded.** Degraded rate rose 4.43 % -> 6.21 % (40 -> 61 turns, 60 of them
  `E_SCHEMA_TYPE`, i.e. no new refusal class), claims precision fell 0.8333 -> 0.7818, verified
  closures 45 -> 43, six-gram reuse rose 0.0247 -> 0.0322, conflict_retry 1 -> 4. `id_leakage`
  improved (0.1603 -> 0.0931) and `name_match_ratio` improved (0.8905 -> 0.8979), but neither is
  the gate's target and both remain single-sample observations.
- **Sample scope.** One seed (42), one provider/model (`DeepSeek-V4.1-Flash`), one 80-tick run
  per arm, 20 agents; the treatment arm is one stochastic sample, not a distribution. No numeric
  threshold or cherry-picked seed is used; both arms ran the same `scale-20-42` protocol, batch
  16, pause 0, S2 every 5, declared 12 M token budget with budget stop rule.

## A7 — Scope boundary

**Claim.** Changes stay strictly inside `ImplementerWrite: src/socius_engine/domain,
src/socius_engine/orchestrator, benchmarks/harness, benchmarks/results, tests, docs/engineering,
tools`: `src/socius_engine/domain/questions.py` + `__init__.py`,
`src/socius_engine/orchestrator/context_builder.py` + `turn.py`,
`benchmarks/harness/metrics.py`, `tools/prompt_manifest.py`, new/updated unit tests,
`benchmarks/results/external/ab-d74-manifests/*`, the treatment summary
`benchmarks/results/external/ab-armB-d74/summary.json`, the two re-stamped mock summary
CSV/JSON pairs, and this `docs/engineering/AUDIT_ANSWERS.md`. No `TASKS.md`, `BACKLOG.md`,
`AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md`, `world/**`, `scenarios/**`, `docs/thesis/**`,
DOCX, `automation/**`, `Makefile`, `pyproject.toml` or `uv.lock` change; no new dependencies; no
D75+ scope; no D46 stimulus/weights change; no `event_priority`; no new action/schema/digest or
dispatch semantics. Historical provider arms/traces and `ab-armB-d73` are untouched.

**Command + output.**
```text
$ bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)   # before final evidence commit; no forbidden path touched
$ git diff --name-only main...HEAD -- docs/engineering/TASKS.md docs/engineering/BACKLOG.md \
    docs/engineering/AUDIT_REPORT.md docs/engineering/TECH_DEBT.md README.md world scenarios \
    docs/thesis .pi pyproject.toml uv.lock Makefile automation
(no output)
$ git diff --check main...HEAD -- . ':(exclude)benchmarks/results/summary.csv' ':(exclude)benchmarks/results/ablations/summary.csv'
(clean; the two generator-written benchmark CSVs keep their existing CRLF row endings — the same format as on main)
```

## A8 — Digest / back-compat (what moved, what did not)

**Claim.** The prompt-affecting manifest hashes moved by design: `system_prompt_sha256` (prompt
clause) and all six `mock_context_sha256.*` entries (question Event row + `PYTANIA` block +
clause in the mock messages). `behaviour_sha256` (D72) is unchanged; `action_schema_sha256`,
`fixture_sha256`, `structured_hint_sha256` (both entries), S2 prompt/contract-hint/proposal-schema
and repair-text hashes are unchanged. No action/schema/model field changed, and
`deterministic_digest()`/dispatch semantics are untouched; digest tests stay green. Per-context
`prompt_hash` moves only where the new `PYTANIA` section renders (plus the prompt text is not part
of `prompt_hash`); contexts with no open questions are byte-identical (pinned at
`test_d74_question_followthrough.py:333`). The recorded pair's `prompt_tokens` rose
6,159,752 -> 6,861,527, consistent with the prompt clause + question block and the higher turn
count (903 -> 982). Historical arms, traces, `world/demo_v1.json` and `scenarios/scale-20.json`
were not modified; the recorded baseline `ab-armB-d73/summary.json` is unchanged.

## A9 — Tech-debt observations (not fixed in-gate)

1. **Witness addressing approximation.** D46's `AGENT_SPEECH` observation payload carries only
   the collapsed listener+witness `target_ids`, so a co-located witness whose `me in targets`
   matches sees a `PYTANIE` line for a question nominally addressed to someone else. Fixing this
   requires distinguishing the named listener in the D46 stimulus/participant read (explicitly
   out of D74 scope; disclosed in A2). Committed Event rows with an explicit `target_key` are
   exact.
2. **Persistence across turns in production.** The prompt-path `recent_events` graph row has no
   `target_key` (graph schema/write path cannot be changed in this gate), so an unanswered
   question re-surfaces as `PYTANIA` on the addressee's immediate next turn via the
   `AGENT_SPEECH` stimulus row, but not necessarily on later turns if no reply occurs; the open
   predicate and 20-tick window are exact whenever visible rows retain target metadata (mock and
   tests). A future graph/read-path change could carry the named listener key.
3. **Lexical proxy ceiling.** `question_marker` is disclosed lexical detection (`?` or a token),
   not comprehension; `answered_lexical` is token/bigram overlap, not semantic answer quality.
   D25-T7 blind review remains the only relevance instrument. `questions` fell 43 % in the
   treatment arm, so future analyses should keep reporting both count and denominator.
4. **Prompt clause breadth.** The clause asks for a `SPEAK_TO` answer to `PYTANIA` but does not
   force it; if later pairs show schema-degradation drift (`E_SCHEMA_TYPE` rose 37 -> 60 here),
   a future gate should inspect whether the extra clause/longer context is the cause before
   adding thresholds.

## A10 — Commands / artefacts index

- Provider treatment summary: `benchmarks/results/external/ab-armB-d74/summary.json`
  (`4f8422d1…6c48c`, `commit=12e4358`, `dirty=false`, 80/80 ticks, budget 12,000,000 /
  7,696,154 tokens, resolved `DeepSeek-V4.1-Flash`); baseline
  `benchmarks/results/external/ab-armB-d73/summary.json` (`8f631cde…f75a0`).
- Manifest pair: `benchmarks/results/external/ab-d74-manifests/{base,new,eligibility}.json`
  (hashes in A3).
- Mock re-stamp: `benchmarks/results/{summary.csv,summary.json}` (30 rows) and
  `benchmarks/results/ablations/{summary.csv,summary.json}` (40 rows), all `commit=12e4358`,
  `dirty=false`.
- Suites: unit/contract/e2e `1527 passed`; integration/concurrency `199 passed`; ruff
  check/format clean; mypy strict `98 source files` clean; `make audit` `0 fail, 0 warn` (bench
  rows info after evidence commit).

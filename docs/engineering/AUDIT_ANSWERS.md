# AUDIT_ANSWERS — D79 S2 social-update contract (relationship deltas)

Gate: D79
Round: D79-R1
Status: READY_FOR_AUDIT

Base: `main` @ `e540cbd` (gate-open commit; code baseline cleanup-D78 `b27687c`).
Branch: `feature/d79-s2-contract`; worktree `.worktrees/d79-s2-contract`.
Implementation commit: `139e1dbd694253fa99c51dbea7b9ce7a53abb26f`
(`D79-T1/T2: S2 social-update contract semantics and per-kind rejection diagnostics`).
Evidence commit: the branch tip containing this file, the manifest pair, the recorded provider arms and
the re-stamped mock benchmark summaries.

Domain subagents used (`agentScope="both"`, `confirmProjectAgents=false`, sequential in this same
worktree — no parallel writers; no built-in `worker`/`tester`):
- **impl-graph** — `src/socius_engine/domain/prompts_pl.py` (S2 prompt/context contract semantics only).
- **impl-orchestrator** — `src/socius_engine/orchestrator/synthesizer.py`, `tests/unit/test_d63_contract_split.py`
  (prompt hash pin), `tests/unit/test_d79_s2_contract.py`.
- **impl-bench** — `benchmarks/harness/ab_external.py`, `tests/unit/test_d79_ab_s2_diagnostics.py`.
The lead implementer reviewed the full diff, generated the manifest pair, ran the fresh base and treatment
provider arms, re-stamped the mock benchmarks, ran integration/concurrency, lint, mypy, coverage ratchet,
audit and wrote this evidence file.

Feature firing in the recorded treatment sample: **`RELATIONSHIP_DELTA` committed 4 times** (base on
`main` `e540cbd`: 1; D77 arms: 0); `relationship_deltas` in the trust-graph block **4** (base: 1; D77: 0);
trust edges 19 (D77 baseline) → **20** in both fresh base and treatment. No threshold is claimed.

## A1 — S2 context contract block (provider-visible for `json_schema` providers) — D79-D1/D79-T1

**Claim.** The mandatory S2 context contract block (never budget-truncated: it is in `sections["AGENT"]`
core) now states per-kind semantics in addition to D76's exact payload/scope/evidence contract:
`REFLECTION` summarizes without changing the world; `RELATIONSHIP_DELTA` updates the current agent's
trust/affinity toward another Agent from the context (`target_key` exact bare node key) and is used when
that relationship changed; `TASK_CREATION` creates a narrator task for an Agent; evidence keys must be
exact node keys visible in the S2 context or `key=` on a `ZDARZ` line. The block is rendered by
`ContextBuilder.build(..., mode="S2")` from `domain/prompts_pl.py` constants and is delivered in the
**user message** for `json_schema` providers (where `_contract_hint()` is empty).

**Code (final tree).**
- `src/socius_engine/domain/prompts_pl.py:188-194` — `S2_CONTEXT_KINDS_RULE` with per-kind semantics and
  forbidden kinds/actions.
- `src/socius_engine/domain/prompts_pl.py:200-206` — `S2_CONTEXT_RELATIONSHIP_TEMPLATE` with exact
  payload fields/bounds plus “RELATIONSHIP_DELTA zmienia relacje biezacego agenta wobec target_key;
  uzyj go, gdy ta relacja sie zmienila.”
- `src/socius_engine/domain/prompts_pl.py:217-222` — `S2_CONTEXT_EVIDENCE_RULE` naming the only allowed
  sources (`KONTRAKT S2 klucze ...` list or `key=` on a `ZDARZ` line).
- Existing D76 payload/scope/key-listing lines remain: `prompts_pl.py:184-229`;
  `context_builder.py:985-1033` renders them (file unchanged by D79).

**Rendered D72 mock S2 context block** (command:
`.venv/bin/python -` with `tools.prompt_manifest._mock_context(0)` + `ContextBuilder().build(..., mode="S2")`;
exact output of the `KONTRAKT S2` lines):
```text
KONTRAKT S2 (obowiazuje w tej turze; payload tylko wewnatrz klucza "payload"; System2Proposal odrzuca nieznane pola najwyzszego poziomu):
KONTRAKT S2 kind: REFLECTION | RELATIONSHIP_DELTA | TASK_CREATION; REFLECTION = wewnetrzne podsumowanie bez zmiany swiata; RELATIONSHIP_DELTA = aktualizacja zaufania/cieplosci biezacego agenta wobec innego Agenta z tego kontekstu; TASK_CREATION = zadanie narratora dla Agenta; TRUTH_FACT i akcje agenta (ACTION/SPEAK/MOVE/WAIT/TASK) sa zabronione.
KONTRAKT S2 scope: wymagane scope="AGENT"; agent_id musi byc dokladnym kluczem wezla biezacego agenta (bez prefiksu "a:"): kael; scope="WORLD" i kind="GLOBAL_EVENT" sa odrzucane (E_UNSUPPORTED_KIND).
KONTRAKT S2 payload RELATIONSHIP_DELTA: {"target_key":"<dokladny klucz wezla Agent z tego kontekstu, BEZ prefiksu a:>","trust_delta":<-1..1 liczba>, "affinity_delta":<-1..1 liczba>,"reason":"<tekst <=400 znakow>"}; target_key to inny Agent obecny w snapshocie (walidator nie usuwa prefiksu a:). RELATIONSHIP_DELTA zmienia relacje biezacego agenta wobec target_key; uzyj go, gdy ta relacja sie zmienila.
KONTRAKT S2 payload TASK_CREATION: {"title":"<tekst <=80 znakow>", "assignee":"<klucz wezla Agent>","priority":<int 0..10>,"due_tick":<int 1..20>}; due_tick w zakresie 1..20 (tick 0 + 1..20); co najwyzej jedno otwarte zadanie narratora na assignee.
KONTRAKT S2 payload REFLECTION: payload pominiety lub {}; liczy sie tylko summary.
KONTRAKT S2 evidence_keys: opcjonalne (puste dozwolone); kazdy podany klucz musi byc dokladnym kluczem wezla obecnego w tym snapshocie S2 (bez prefiksow a:/i:/l:) i wybrany wylacznie z listy "KONTRAKT S2 klucze ..." ponizej albo z pola key= na linii ZDARZ, inaczej odrzucenie E_EVIDENCE_UNRESOLVED.
KONTRAKT S2 klucze dowodowe w tym kontekscie (biezacy agent key=kael):
KONTRAKT S2 klucze AGENT: barris, kael, marta
KONTRAKT S2 klucze MIEJSCE: karczma, rynek
KONTRAKT S2 klucze ZADANIE: t_seed_herbs
KONTRAKT S2 klucze ZDARZENIE: e_manifest_dialogue, e_manifest_question
```

**Provider-visible proof (user message only).** Test
`tests/unit/test_d79_s2_contract.py::test_json_schema_provider_sees_semantics_in_user_message_only`
(`:186`) drives a capturing `json_schema: true` `MockInference` through `MemorySynthesizer.run`: the
system message equals `S2_SYSTEM_PROMPT` and has no `KONTRAKT S2`/`Kontrakt (dokładnie` text;
`await synth._contract_hint() == ""`; the user message contains the kind semantics, evidence rule,
`RELATIONSHIP_DELTA` sentence and visible keys. D76's boundary tests stay green
(`tests/unit/test_d76_s2_contract.py::test_json_schema_provider_receives_contract_in_user_message_only`).
`tests/unit/test_d79_s2_contract.py::test_s2_context_renders_kind_semantics_and_keeps_payload_contract`
(`:141`) pins the block; `::test_d72_mock_s2_context_contains_kind_semantics` (`:271`) pins the mock;
`::test_s1_context_stays_clean_of_s2_contract_and_semantics` (`:165`) pins S1 cleanliness.

## A2 — `S2_SYSTEM_PROMPT` clause + manifest `pair_required` — D79-D1/D79-D3

**Claim.** `S2_SYSTEM_PROMPT` mirrors the kind semantics + scope/evidence rule (including key visibility
and `key=` on `ZDARZ`). The recorded manifest pair moves exactly
`mock_context_sha256.s2_turn_0` and `s2_system_prompt_sha256`; `behaviour_sha256`,
`s2_contract_hint_sha256`, S1 `system_prompt_sha256`/`structured_hint_sha256`, action schema and S2 proposal
schema are unchanged. Eligibility is `pair_required` (`manifest_hash_changed`, `no_prior_activation`;
`--activation-count 0` stated: prior relationship-delta activation was zero, a negative baseline).

**Code.** `src/socius_engine/domain/prompts_pl.py:99-111` — `S2_SYSTEM_PROMPT` now includes lines
`:103-105` (REFLECTION summarizes; RELATIONSHIP_DELTA when relation changed, exact bare target key;
TASK_CREATION task for Agent) and `:108-110` (visible S2 context key or `key=` on `ZDARZ`, never invent).
D79 did not touch `S2_CONTRACT_HINT_TEMPLATE` (`prompts_pl.py:114-131` unchanged).

**Manifest pair artefacts** (`benchmarks/results/external/ab-d79-manifests/`):
- `base.json` (`:3`,`:12`,`:25`) — generated from baseline `main` `e540cbd` before D79 edits:
  `behaviour_sha256=268b0d62…`, `mock_context_sha256.s2_turn_0=4f6ce93a…`,
  `s2_system_prompt_sha256=614df28d…`, `s2_contract_hint_sha256=dde826b9…` (sha256 of file
  `d2281d67…`; equals `ab-d76-manifests/new.json`).
- `new.json` (`:3`,`:12`,`:25`) — at `139e1db`: `behaviour_sha256=268b0d62…` (unchanged),
  `s2_turn_0=c4333929…`, `s2_system_prompt_sha256=23cead14…`, `s2_contract_hint_sha256=dde826b9…`
  (unchanged), `action_schema_sha256=70768d3b…`, `system_prompt_sha256=6f698ab0…`,
  `s2_proposal_schema_sha256=ef083b1c…` (all unchanged) (file sha256 `ad45e13a…`).
- `eligibility.json` (`:4-7`,`:16-21`) — `changed_hashes=["mock_context_sha256.s2_turn_0",
  "s2_system_prompt_sha256"]`, `pair_required=true`, `verdict="pair_required"`, reasons
  `["manifest_hash_changed","no_prior_activation"]` (`activation_count: 0`), file sha256 `dc59f45b…`.

**Commands.**
```text
.venv/bin/python tools/prompt_manifest.py manifest --s2 --out benchmarks/results/external/ab-d79-manifests/new.json
.venv/bin/python tools/prompt_manifest.py eligibility \
  --base benchmarks/results/external/ab-d79-manifests/base.json \
  --new benchmarks/results/external/ab-d79-manifests/new.json \
  --activation-count 0 --out benchmarks/results/external/ab-d79-manifests/eligibility.json
```
Output: `verdict: pair_required`, `changed_hashes: ["mock_context_sha256.s2_turn_0", "s2_system_prompt_sha256"]`.

**Tests.** `tests/unit/test_d79_s2_contract.py::test_s2_system_prompt_mirrors_kind_semantics_scope_and_evidence`
(`:227`); `::test_manifest_moves_to_pair_required_with_only_s2_hashes_changed` (`:254`, loads the recorded
baseline `ab-d76-manifests/new.json`, asserts `behaviour_sha256` equal, the two hashes moved and
`verdict == "pair_required"`); `tests/unit/test_d63_contract_split.py::test_prompt_constants_live_in_prompts_module_with_identical_bytes`
(hash pin updated to `23cead14…`; `s2_contract_hint` pin unchanged).

## A3 — S2 diagnostics: per-kind rejected counts + calls/skipped — D79-D2/D79-T2

**Claim.** `MemorySynthesizer` now tracks `rejected_by_kind` alongside `rejection_reasons` (every
rejection increments exactly one kind label; transport/JSON-parse rejections record `UNKNOWN`), and the
arm summary's additive `s2` block reports `rejected_by_kind` sorted deterministically next to
`committed_by_kind`, `committed_count`, `rejected_count`, `rejection_reasons`, `calls`, `skipped`,
`barrier_skipped`. Existing keys/meanings are unchanged; old synthesizers without the attribute fall back
to `{}`. No rejection code or validation bound changed.

**Code.**
- `src/socius_engine/orchestrator/synthesizer.py:72-78` — `_kind_label`.
- `synthesizer.py:171-173` — `rejected_by_kind` init; cleared in `reset_for_replay` (`:216-218`).
- `synthesizer.py:293-353` — `run()` passes kind: transport/parse → `None`/`UNKNOWN`, evidence →
  `raw["kind"] or raw["type"]`, validate failure → raw kind, dispatch refusal → `proposal.kind`;
  commit path `:448-461` → `proposal.kind`; task read failures `:384-400` → `proposal.kind`.
- `synthesizer.py:482-499` — `_reject(..., kind=...)` increments `rejected_by_kind`.
- `benchmarks/harness/ab_external.py:555-565` (docstring), `:608-614` (sorted counts, fallback),
  `:678` (`"rejected_by_kind": rejected_by_kind` in `s2`).

**Rendered summary proof (treatment `benchmarks/results/external/d79-scale-probe/B_d79_s42/summary.json`).**
Lines `:49-61` (`s2` block, calls 14, skipped 133, barrier_skipped 67), `:142-145`
(`committed_by_kind: {"REFLECTION": 9, "RELATIONSHIP_DELTA": 4}`), `:146-155`
(`committed_count: 13`, `rejected_by_kind: {"RELATIONSHIP_DELTA": 1}`, `rejected_count: 1`,
`rejection_reasons: {"E_EVIDENCE_UNRESOLVED": 1}`). Base summary
`benchmarks/results/external/ab-armB-d79-base/summary.json:49-61,142-153` reports the same calls/skipped
and `committed_by_kind: {"REFLECTION": 12, "RELATIONSHIP_DELTA": 1}`, `rejected_count: 1`
(`E_EVIDENCE_UNRESOLVED`); it predates D79 so it has no `rejected_by_kind` field (its `last_rejection.kind`
is `REFLECTION`).

**Tests.**
- `tests/unit/test_d79_s2_contract.py`: `::test_relationship_delta_unresolved_evidence_counts_under_kind`
  (`:284`), `::test_reflection_world_scope_counts_under_reflection_kind` (`:307`),
  `::test_truth_fact_counts_under_truth_fact_kind` (`:323`), `::test_type_alias_is_counted_under_its_kind_label`
  (`:339`), `::test_task_creation_unknown_assignee_counts_under_task_creation_kind` (`:355`),
  `::test_invalid_json_counts_under_unknown_kind` (`:377`), `::test_reset_for_replay_clears_rejected_by_kind`
  (`:384`), `::test_d79_changes_no_validation_semantics` (`:396`).
- `tests/unit/test_d79_ab_s2_diagnostics.py`: `::test_summary_s2_reports_sorted_per_kind_rejected_counts`
  (`:162`), `::test_summary_s2_rejected_by_kind_matches_rejected_list_sum_in_fixture` (`:214`),
  `::test_summary_s2_rejected_by_kind_falls_back_when_attribute_missing` (`:238`),
  `::test_summary_s2_rejected_by_kind_empty_without_synthesizer` (`:258`).
Focused run:
`.venv/bin/python -m pytest tests/unit/test_d79_s2_contract.py tests/unit/test_d79_ab_s2_diagnostics.py tests/unit/test_d76_s2_contract.py tests/unit/test_d76_ab_s2_diagnostics.py tests/unit/test_d63_contract_split.py -q -o addopts="" -p no:cacheprovider`
→ `54 passed` (D76 diagnostic + contract pins included; all green in the full run below).

## A4 — Recorded pair, base-reuse verification, protocol and metrics — D79-D4/D79-D5

**Base-reuse check (per D79-D4).** D79-D4 allows reusing `benchmarks/results/external/d77-scale-probe/`
only if the `src`/harness diff for the non-S2 path is empty. Verified **not** empty between D77 merge
`9355b9e` and the D79 branch base `e540cbd` because D62/D63/D64/D68/D67/D78 landed in between:
```text
$ git diff --name-only 9355b9e..e540cbd -- src benchmarks/harness | wc -l
41
# sample: src/socius_engine/domain/prompts_pl.py, orchestrator/context_builder.py, turn.py,
# tick_engine.py, benchmarks/harness/ab_external.py, ... (D62/D63 runtime/diagnostics split)
```
Therefore a **fresh base arm was run** at branch base `e540cbd` (from the main checkout; its
`summary.json` copied unchanged into
`benchmarks/results/external/ab-armB-d79-base/summary.json`, sha256 `6e9b9fb4…`). The treatment arm was
run at clean implementation commit `139e1db` into
`benchmarks/results/external/d79-scale-probe/B_d79_s42/summary.json` (sha256 `ee0d8b1e…`). Both arms:
80/80 ticks, `scale-20-42`, seed 42, `--batch-size 16`, `--pause 0`, `--system2-every 5`,
`--cognitive-budget 8`, `--capture-rejections`, `--workers 1` serial (host Neo4j Community has one
provisioned `neo4j` database; `--database neo4j`, `--workers 1` recorded), declared budget
`12,000,000` tokens (stop rule; `incomplete=false`, `budget_ok=true`), provider `deepseek-flash`
resolved `DeepSeek-V4.1-Flash` (`id=deepseek-flash`, `json_schema=true`), `dirty=false`,
`reset_verified=true`.
- Fresh base command (recorded in its summary; run from the `e540cbd` main checkout, temp output copied
  in): `ab_external.py --arm B_d79_base --ticks 80 --seed 42 --scenario scenarios/scale-20.json --s2
  --system2-every 5 --batch-size 16 --pause 0 --budget-tokens 12000000 --cognitive-budget 8
  --capture-rejections --workers 1 --database neo4j`.
- Treatment command (recorded in `<treatment>/summary.json`, commit `139e1db`, `dirty=false`):
  `ab_external.py --arm B_d79_s42 --ticks 80 --seed 42 --scenario scenarios/scale-20.json --s2
  --system2-every 5 --batch-size 16 --pause 0 --budget-tokens 12000000 --cognitive-budget 8
  --capture-rejections --workers 1 --database neo4j`.

**Pair table (fresh base `e540cbd` → treatment `139e1db`, 80/80 ticks each, seed 42).**

| metric | fresh base (`ab-armB-d79-base`) | treatment (`d79-scale-probe/B_d79_s42`) |
|---|---|---|
| commit / dirty | `e540cbd`, `dirty=false` | `139e1db`, `dirty=false` |
| wall_s | 1486.91 | 2176.38 |
| S2 calls / skipped / barrier_skipped | 14 / 133 / 67 | 14 / 133 / 67 |
| S2 committed / rejected | 13 / 1 | 13 / 1 |
| S2 committed by kind | `REFLECTION` 12, `RELATIONSHIP_DELTA` **1** | `REFLECTION` 9, `RELATIONSHIP_DELTA` **4** |
| S2 rejected by kind (treatment diagnostics) | (not present on base code; last rejection kind `REFLECTION`) | `RELATIONSHIP_DELTA` 1 |
| S2 rejection reasons | `E_EVIDENCE_UNRESOLVED` 1 | `E_EVIDENCE_UNRESOLVED` 1 |
| **`relationship_deltas` (trust-graph block)** | **1** | **4** |
| trust nodes / edges | 20 / 20 | 20 / 20 (D77 base before any deltas: 19 edges) |
| turns | 551 | 555 |
| tokens used / tokens per tick | 4,008,185 / 50,102.3 | 4,175,586 / 52,194.8 |
| degraded / rate / reasons | 8 / 1.45 % / `E_CYPHER_LEAK` 2, `E_SCHEMA_TYPE` 6 | 16 / 2.88 % / `E_SCHEMA_TYPE` 16 |
| closures / claims | 41 / 53 (precision 0.7736) | 42 / 54 (precision 0.7778) |
| `answered_lexical@5` | 88/135 = 65.19 % | 78/120 = 65.00 % |
| `answered_any@5` | 100/135 = 74.07 % | 89/120 = 74.17 % |
| speech `id_leakage` | 44/347 = 12.68 % | 31/347 = 8.93 % |
| S2 summary `id_leakage` | 4/13 = 30.77 % | 0/13 = 0.00 % |
| `name_match_ratio` | 0.8847 | 0.9078 |
| active max / ticks at cap 8 | 8 / 65 of 80 | 8 / 66 of 80 |

**Outcome question.** Yes — `RELATIONSHIP_DELTA` now commits (1 → 4 against fresh base; 0 → 4 against
the D77 arms) and `relationship_deltas` moves 1 → 4 (0 → 4 vs D77). All committed deltas landed on the
same trust edge (Kael → Barris/agent_0016; trust-graph edges 19 → 20, unchanged between fresh base and
treatment because the base arm also added that one edge). Single seed, single provider:
observability, not a distribution; no threshold.

## A5 — Negative/rejection record — D79-D5

**No negative outcome for feature activation**: 4 `RELATIONSHIP_DELTA` commits, `relationship_deltas=4`.
Recorded honestly:
- One `RELATIONSHIP_DELTA` proposal at produced tick 30 was rejected `E_EVIDENCE_UNRESOLVED`
  (`rejected_by_kind={"RELATIONSHIP_DELTA":1}`; `summary.json:147-155`, `last_rejection` payload excerpt):
  it cited `["agent_0016", "loc_0000", "e_ab:B_d79_s42:13:agent_0016:speak:0",
  "e_ab:B_d79_s42:25:agent_0000:idle"]`; at least one cited event key was not a node key in that tick's
  S2 snapshot. No validation bound or evidence rule was changed (D79-D5/D79-D7).
- Fresh base's single rejection was a `REFLECTION` at produced tick 45, also `E_EVIDENCE_UNRESOLVED`.
- The fresh base already committed one `RELATIONSHIP_DELTA` (stochastic single-seed variation on the
  D76 contract); treatment increases the count to 4 but `relationship_deltas` still moves on only one
  trust edge (19 → 20; base already reached 20). No prompt-tuning loop was run after the measurement.

## A6 — D76 regression guard — D79-D6

D77 baseline (TASKS D77 acceptance): S2 **12 calls / 11 committed** across 2 kinds (`REFLECTION` 10,
`TASK_CREATION` 1; `RELATIONSHIP_DELTA` 0), **1 rejection** (`E_EVIDENCE_UNRESOLVED`).
Treatment at `139e1db`: **14 calls / 13 committed** across 2 kinds (`REFLECTION` 9,
`RELATIONSHIP_DELTA` 4), **1 rejection** (`E_EVIDENCE_UNRESOLVED`). Fresh base at `e540cbd`: **14 calls
/ 13 committed** across 2 kinds (`REFLECTION` 12, `RELATIONSHIP_DELTA` 1), 1 rejection
(`E_EVIDENCE_UNRESOLVED`). S2 commits/kinds are no worse than D77 (13 ≥ 11 commits; 2 kinds; evidence
rejections stay at baseline 1; total rejections equal 1). Change recorded: `RELATIONSHIP_DELTA` is now a
committed kind (1 base → 4 treatment), `TASK_CREATION` moved to the fresh base/treatment not choosing it
in this sample (D77 had 1 `TASK_CREATION`; base/treatment each have 0) — disclosed, no forcing.

## A7 — Behaviour neutrality, suites, lint, mypy, audit, prompt consistency — D79-D7/T4

**Scope of source/harness change.** Between branch base `e540cbd` and implementation `139e1db`:
`src/socius_engine/domain/prompts_pl.py` (only S2 constants `S2_SYSTEM_PROMPT`,
`S2_CONTEXT_KINDS_RULE`, `S2_CONTEXT_RELATIONSHIP_TEMPLATE`, `S2_CONTEXT_EVIDENCE_RULE`);
`src/socius_engine/orchestrator/synthesizer.py` (S2-only diagnostics and kind label); and
`benchmarks/harness/ab_external.py` (additive `s2.rejected_by_kind` + docstring). No change to
`recent_events.cypher`, `context_builder.py`, S1 prompt constants or the S1 event-line path.
`behaviour_sha256`, S1 `system_prompt_sha256`, `structured_hint_sha256`, action schema and S2 proposal
schema are unchanged in the manifest pair (`ab-d79-manifests/base.json` vs `new.json` above).
Non-S2 disclosure: the harness summary JSON/CSV schema gains the additive `s2.rejected_by_kind` key
(`{}` when S2 is off or the attribute is absent); measured mock rows are semantically identical to
`main` except `commit` and `wall_s` (scripted comparison: 30/30 and 40/40 rows, 0 non-commit/wall diffs;
JSON semantic-equal ignoring `commit`/`wall_s`).

**Mock re-stamp at clean implementation commit `139e1db`** (`dirty=False`, `provider=mock`,
`model=scripted-inference`):
```text
PYTHONPATH=<env-only testcontainers loopback shim> .venv/bin/socius bench \
  --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 \
  --out benchmarks/results
# bench complete 30 runs → benchmarks/results/summary.csv (all rows commit 139e1db, dirty False)

PYTHONPATH=<env-only testcontainers loopback shim> .venv/bin/socius bench \
  --scenarios demo --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 \
  --ablations activation,batching,grammar --out benchmarks/results/ablations
# bench complete 40 runs → benchmarks/results/ablations/summary.csv (all rows commit 139e1db, dirty False)
```
(The generator still emits CRLF rows — pre-existing TD-109; the committed files keep the generator’s
format, and the semantic diff above is empty apart from `commit`/`wall_s`.)

**Suites / checks (final tree).**
- Docker-free unit+contract+e2e:
  `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider`
  → **1756 passed, 1 xfailed** (pre-existing strict D64-OBS-1/TD-198 xfail).
- Integration+concurrency (loopback Neo4j test container on the allowed port via the environment-only
  testcontainers shim; cleared before the run after the mock re-stamp had left rows in the shared test
  database): `PYTHONPATH=<shim> env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest
  tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider` → **214 passed, 1 xfailed**
  (`33.97s` first run failed `test_clean_graph_has_no_violations` on leftover C04 ambient rows from the
  bench re-stamp in the shared DB; after `MATCH (n) DETACH DELETE n` on the test DB it passed).
- Coverage ratchet:
  `env -u ... COVERAGE_FILE=.venv/.cache/coverage/.coverage .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider --cov=... --cov-branch --cov-report=json:...`
  → `1756 passed, 1 xfailed`; `tests/coverage_ratchet.py ...` → **PASS: all 5 modules at or above
  recorded baseline** (budget 100, serializer 72.685, writer 53.237, gatekeeper 87.5 (baseline 84.756),
  validators 85.425).
- Lint/format/mypy: `.venv/bin/ruff check .` → `All checks passed!`; `.venv/bin/ruff format --check .`
  → `319 files already formatted`; `.venv/bin/mypy --strict src/socius_engine` → `Success: no issues
  found in 115 source files`; `.venv/bin/mypy --strict --follow-imports=silent tests/conftest.py
  tests/helpers.py` → `Success: no issues found in 2 source files`.
- Audit: `.venv/bin/python tools/audit_repo.py` → `audit: 0 fail, 0 warn, 10 info` before the evidence
  commit; final `make audit` at the evidence commit → `audit: 0 fail, 0 warn, 12 info` (both
  bench rows `stamped 139e1dbd…; only docs/artefacts changed since`, `dead-ref 1637 path-like tokens
  checked in 33 docs; 26 allowlisted/historical`); `gate_status.py --check` → `gate-status: README
  block matches 108 closed gates`.
- Prompt consistency: `node automation/tests/test-prompt-consistency.mjs` → `PASS prompt
  templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)`.
- Scope guard: `bash automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK
  (implementer, base=main)`.

## A8 — Scope boundary, diffs and candidates

**Committed implementation diff (`e540cbd..139e1db`)** — exactly 6 files:
`benchmarks/harness/ab_external.py`, `src/socius_engine/domain/prompts_pl.py`,
`src/socius_engine/orchestrator/synthesizer.py`, `tests/unit/test_d63_contract_split.py`,
`tests/unit/test_d79_ab_s2_diagnostics.py`, `tests/unit/test_d79_s2_contract.py`. No `recent_events.cypher`,
no `context_builder.py`, no S1 prompt constant, no dependency lock/pyproject change, no migration/world/
fixture change, no threshold, no forced proposals, no validation-bound change. Evidence/artefact commit
adds only `docs/engineering/AUDIT_ANSWERS.md`, `benchmarks/results/summary.{csv,json}`,
`benchmarks/results/ablations/summary.{csv,json}`, `benchmarks/results/external/ab-armB-d79-base/summary.json`,
`benchmarks/results/external/d79-scale-probe/B_d79_s42/summary.json` and
`benchmarks/results/external/ab-d79-manifests/{base,new,eligibility}.json` (traces are gitignored).
`TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, README, thesis/DOCX untouched.

**Candidates for the cleaner / future gates (not fixed in D79).**
1. Both arms rejected an `E_EVIDENCE_UNRESOLVED` proposal that cited event keys
   `e_ab:…:13:…` / `e_ab:…:25:…` not in that tick's S2 snapshot while `key=` is rendered on the current
   `ZDARZ` lines; if event-key window staleness is reproducible, a future S2 context/diagnostics gate
   could surface the event-key window explicitly (no rule change in D79).
2. TD-173 remains: `System2Proposal.payload` is still a free-form dict, so the `json_schema` payload
   fields are constrained by the context contract prose, not the JSON schema (schema change would move
   `s2_proposal_schema_sha256`).
3. TD-172 (bare node key vs `a:` handle asymmetry) and TD-176 (three hand-maintained S2 contract texts:
   context block, `S2_SYSTEM_PROMPT`, `_S2_CONTRACT_HINT_TEMPLATE`) remain; D79 intentionally kept the
   non-schema hint bytes unchanged.
4. TD-109 persists: the mock bench writer emits CRLF CSV rows, so a re-stamp produces `git diff --check`
   trailing-whitespace noise on every changed row (pre-existing; no format change in D79).

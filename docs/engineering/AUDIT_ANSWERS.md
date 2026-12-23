Gate: D76
Round: D76-R1
Status: READY_FOR_AUDIT

> **D76 S2 short-horizon social updating (run-quality roadmap #6).** Worktree
> `.worktrees/d76-s2-relationship`, branch `feature/d76-s2-relationship`.
> Implementation commit: `6daf7cce97953845dcefe3204a7a114a7aa37138`
> (`D76-T1/T2: S2 context contract block, prompt clause, S2 summary diagnostics`).
> Branch base/merge: `main` `8fe8eae` (`git merge main` → `Already up to date.`; code baseline
> `56074fd`). Evidence commit: the branch tip containing this file, the D76 manifest pair, the
> recorded treatment summary and the re-stamped mock benchmark summaries.
>
> **Subagents used** (routing table, `agentScope="both"`, `confirmProjectAgents=false`,
> sequential in this same worktree — no parallel writers; no built-in `worker`/`tester`):
> - **impl-orchestrator** — `src/socius_engine/orchestrator/context_builder.py`,
>   `src/socius_engine/orchestrator/synthesizer.py`, `tests/unit/test_d76_s2_contract.py`,
>   and the exact `S2_CONTRACT_HINT` pin in `tests/unit/test_d57_clock_granularity.py`.
> - **impl-bench** — `benchmarks/harness/ab_external.py` and
>   `tests/unit/test_d76_ab_s2_diagnostics.py`.
> The lead implementer reviewed the diff, generated the manifest pair / provider arm / mock
> re-stamp, ran the full suites and wrote this evidence file.
>
> **D76-D1 contract-truthfulness discrepancy (stated, not silently changed).** `TASKS.md`
> D76-D1 illustrates `RELATIONSHIP_DELTA` as `{"target_key": "a:<agent>", ...}`. The actual
> validator (`_target_from_payload`, `synthesizer.py:543-558`, and `validated_actions_for:641-645`)
> compares `target_key` and `agent_id` against exact agent node keys **without** stripping `a:`;
> `"a:barris"`/`"a:kael"` are refused with `E_REF_UNKNOWN_AGENT`, while `"barris"`/`"kael"` are
> accepted. Changing that validation was explicitly out of scope (`TASKS.md` Out of scope), so the
> context block, `S2_SYSTEM_PROMPT` clause and non-schema hint state the truthful exact-key form
> (no `a:` prefix), and `tests/unit/test_d76_s2_contract.py:362` pins both sides. `TASK_CREATION`
> `assignee` does strip the handle (`_strip_agent_handle`), unchanged.
>
> Environment notes: provider arm ran on the loopback Neo4j test container
> (`bolt://localhost:7688`, `neo4j`/`testpass`, database `neo4j`, cleared before use); the mock
> re-stamp and integration/concurrency suites used the environment-only `/private/tmp/d70-shim`
> testcontainers shim pointing at the same loopback container (no concurrent DB use). `UV_CACHE_DIR`
> used `$PWD/.venv/.cache/uv` (or the shared read-only cache where `make bench`/packaging required
> it). The worktree `.env` was not edited.

## A1 — S2 context contract block + `S2_SYSTEM_PROMPT` clause, provider-visible to `json_schema`

**Decision (D76-D1).** `ContextBuilder.build(..., mode="S2")` now appends a compact mandatory
`KONTRAKT S2` block to the never-truncated core (`src/socius_engine/orchestrator/context_builder.py:208-211`,
generator `_s2_contract_lines` at `:966-1021`). It is emitted only for `mode.upper() == "S2"`; S1
output is byte-identical. The block covers:

- allowed kinds `REFLECTION | RELATIONSHIP_DELTA | TASK_CREATION`; `TRUTH_FACT` and agent actions
  forbidden (`:983-984`);
- `scope="AGENT"` required, `agent_id` = exact current agent node key, `WORLD`/`GLOBAL_EVENT`
  refused with `E_UNSUPPORTED_KIND` (`:985-987`);
- payload nested under the JSON key `"payload"` (System2Proposal `extra="forbid"`):
  - `RELATIONSHIP_DELTA`: `target_key` (exact Agent node key, **no** `a:` prefix, another Agent in
    the snapshot), `trust_delta`/`affinity_delta` in `-1..1`, `reason` `<=400` chars (`:988-991`);
  - `TASK_CREATION`: `title <=80`, `assignee`, `priority 0..10`, `due_tick` in the concrete
    `tick+1..tick+ticks_per_day` range derived from `ctx.tick` and `self._ticks_per_day` (`:992-996`);
  - `REFLECTION`: payload omitted/`{}`, summary only (`:997`);
- `evidence_keys` rule: optional (empty allowed), every named key must be an exact node key present
  in the S2 snapshot (no `a:/i:/l:` display prefixes), otherwise `E_EVIDENCE_UNRESOLVED`
  (`:998-1000`), followed by the deterministic visible-key listing (`:1001-1021`).

`S2_SYSTEM_PROMPT` gains a short clause mirroring the scope/evidence rule (`synthesizer.py:45-53`).
The non-schema `_S2_CONTRACT_HINT_TEMPLATE` (`synthesizer.py:59-77`) now also documents the
`RELATIONSHIP_DELTA` payload, `scope="AGENT"` only and the exact-key evidence rule (its
`s2_contract_hint_sha256` moves; the D57 horizon sentinel still renders `1..N`). The provider
`json_schema` path still sends `_contract_hint() == ""` for the system message, so the user
context block is the provider-visible contract.

**Tests.** `tests/unit/test_d76_s2_contract.py:153` (block covers kinds, payload field names,
scope/agent_id/evidence rules, exact keys, concrete horizon), `:184` (due_tick follows configured
day clock), `:192`/`:198` (S2 event line carries `key=`, ambient too), `:209` (S1 has no block and
keeps event format), `:218` (key listing capped at `S2_CONTRACT_KEY_CAP=80`, deterministic), `:254`
(a `supports_json_schema=True` provider receives the block in the **user** message while its
system message has no contract hint), `:399` (prompt clause), `:419` (manifest mock `s2` context
renders the block). Updated pin: `tests/unit/test_d57_clock_granularity.py:593` (exact hint text;
horizon assertions unchanged).

**Command + output.**
```text
$ UV_CACHE_DIR="$PWD/.venv/.cache/uv" env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY uv run pytest \
    tests/unit/test_d76_s2_contract.py tests/unit/test_d57_clock_granularity.py \
    tests/unit/test_synthesizer.py tests/unit/test_d38_s2.py \
    tests/unit/test_d74_question_followthrough.py tests/unit/test_context_builder.py \
    tests/unit/test_rejection_diagnostics.py tests/unit/test_d47_narrator_plans.py \
    -q -o addopts="" -p no:cacheprovider
261 passed in 0.49s
```

## A2 — `evidence_keys` basis (what a proposal can validly cite)

**Claim.** `MemorySynthesizer._evidence_resolves` accepts a citation iff every key is in
`{n.key for n in ctx.nodes}` (`src/socius_engine/orchestrator/synthesizer.py:495-498`) and rejects
otherwise with `E_EVIDENCE_UNRESOLVED` (`:309-312`). The S2 context block lists the admitted
snapshot keys grouped deterministically as `AGENT`, `MIEJSCE`, `PRZEDMIOT`, `FAKT`, `ZADANIE`,
`ZDARZENIE` (`context_builder.py:1001-1021`), names the current agent's exact key, and caps the
enumeration at `S2_CONTRACT_KEY_CAP = 80` with `+N wiecej` while every rendered line still carries
its key: `FAKT <key>`, `ZADANIE <key>`, `ITEM i:<key>`, `MIEJSCE l:<key>`, `AGENT a:<key>`, and
S2-only `ZDARZ t=<t> key=<key> ...` (`context_builder.py:937-963`). The rule tells the model not
to use the display prefixes `a:/i:/l:`. The validator boundary is pinned honestly: exact keys
`e_1`/`f_1` are named and stage without rejection; `ghost_key` and `a:barris` are still refused
`E_EVIDENCE_UNRESOLVED`; `target_key="barris"` is accepted while `"a:barris"` and
`agent_id="a:kael"` are refused `E_REF_UNKNOWN_AGENT`.

**Tests.** `tests/unit/test_d76_s2_contract.py:302`
(`test_contract_named_keys_resolve_for_evidence[e_1|f_1]`), `:334`
(`test_bogus_or_prefixed_evidence_key_is_still_unresolved[ghost_key|a:barris]`), `:362`
(`test_relationship_delta_contract_matches_validation_boundary`).

**Command + output.**
```text
$ UV_CACHE_DIR="$PWD/.venv/.cache/uv" env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY uv run pytest \
    tests/unit/test_d76_s2_contract.py -q -o addopts="" -p no:cacheprovider
18 passed in 0.12s
```

## A3 — S2 diagnostics (per-kind committed, rejected reasons, calls/skipped)

**Claim.** `benchmarks/harness/ab_external.py` `_summary_result()` now emits additive fields inside
the `s2` block: `committed_by_kind` (sorted kind→count computed from `s2_committed`, `:601-606`,
emitted `:668`), `committed_count` (`:669`), `rejected_count` (`:671`) alongside the unchanged
existing `calls`, `skipped` (= cadence/busy + barrier skips, `:590-600`), `barrier_skipped`,
`committed`, `rejected` (`:670`), `rejection_reasons`, `last_rejection`, `id_leakage`. Docstring
updated (`:560-563`).

**Baseline recorded (from the committed arms).**
- D74 `ab-armB-d74`: 14 S2 calls, 6 committed (all `REFLECTION`), 8 rejected
  (`E_EVIDENCE_UNRESOLVED 8`), `relationship_deltas 0`.
- D75 `ab-armB-d75`: 15 S2 calls / skipped 140 / barrier_skipped 75, 5 committed (all
  `REFLECTION`), 10 rejected (`E_EVIDENCE_UNRESOLVED 9`, `E_REF_UNKNOWN_AGENT 1`),
  `relationship_deltas 0`. (D75 summary predates the additive D76 counters; its per-kind counts are
  derived from its `s2.committed` list for the comparison in A5 and the old arm is untouched.)

**Tests.** `tests/unit/test_d76_ab_s2_diagnostics.py:158`
(`test_summary_s2_reports_per_kind_committed_and_rejected_counts`: 2 REFLECTION + 1
RELATIONSHIP_DELTA, 3 rejections, calls=4, skipped=215, barrier_skipped=75, all existing `s2` keys
preserved), `:203` (`test_summary_s2_empty_commits_and_no_synthesizer`).

**Command + output.**
```text
$ UV_CACHE_DIR="$PWD/.venv/.cache/uv" env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY uv run pytest \
    tests/unit/test_d76_ab_s2_diagnostics.py tests/unit/test_d56_ab_scale.py \
    tests/unit/test_ab_external.py tests/unit/test_d75_ab_pacing.py \
    -q -o addopts="" -p no:cacheprovider
58 passed in 0.67s
```

## A4 — Manifest: S2 prompt/context moved, `behaviour_sha256` unchanged, `pair_required`

**Claim.** Manifest pair (`--s2 --ticks 1 --context-budget 1200 --fixture world/demo_v1.json`; base
generated from branch-base `56074fd` via a temp `git archive` with the worktree venv, new generated
at implementation commit `6daf7cc`):
- `benchmarks/results/external/ab-d76-manifests/base.json` — sha256
  `dedab6cd012def1d8d5fdbe8de5089d4a9d6aafb5af361f97c158880d4d0bf39` (byte-identical to the D75
  `new.json`, as expected for the `cleanup-D75` merge baseline).
- `benchmarks/results/external/ab-d76-manifests/new.json` — sha256
  `d2281d675ed23a31de81e041e6d42cece3ea1dacd043f4b9568a11e40399c130`.
- `benchmarks/results/external/ab-d76-manifests/eligibility.json` — sha256
  `ecc2d6319cbe2999879f98167651c5af7ff8792178a56ec8739875853e3a3ec5`; verdict
  `pair_required: true`, `reasons: ["manifest_hash_changed","no_prior_activation"]`,
  `changed_hashes: ["mock_context_sha256.s2_turn_0","s2_contract_hint_sha256",
  "s2_system_prompt_sha256"]`, `changed_fields: []`, `digest_changed: false`,
  `dispatch_changed: false`, `activation_count: 0`.

Hashes moved only on the S2 surface: `s2_system_prompt_sha256` `357a0156…` → `614df28d…`,
`s2_contract_hint_sha256` `e686c34e…` → `dde826b9…`, `mock_context_sha256.s2_turn_0`
`b7031949…` → `4f6ce93a…`. `behaviour_sha256` is equal (`268b0d62…`), and
`system_prompt_sha256` (`6f698ab0…`), `mock_context_sha256.turn_0` (`6a2f8a62…`),
`action_schema_sha256` (`70768d3b…`), repair/fixture/structured-hint hashes are equal — the
non-S2 prompt surface did not move. The recorded `--activation-count 0` is the prior recorded
relationship-delta activation count (0 in D74 and D75); it is also a stated negative result, and
with the manifest hash change it makes the provider pair mandatory.

**Command + output.**
```text
$ .venv/bin/python tools/prompt_manifest.py manifest --s2 --ticks 1 --context-budget 1200 \
    --fixture world/demo_v1.json --out benchmarks/results/external/ab-d76-manifests/new.json
$ .venv/bin/python tools/prompt_manifest.py eligibility \
    --base benchmarks/results/external/ab-d76-manifests/base.json \
    --new benchmarks/results/external/ab-d76-manifests/new.json \
    --activation-count 0 --out benchmarks/results/external/ab-d76-manifests/eligibility.json
# verdict=pair_required; reasons=["manifest_hash_changed","no_prior_activation"];
# changed_hashes=["mock_context_sha256.s2_turn_0","s2_contract_hint_sha256","s2_system_prompt_sha256"]
```

## A5 — Recorded 80-tick pair: relationship deltas still 0 (negative), S2 evidence rejections 10 → 0

**Base (reused, verified — no second base spend).** Per D76-D4 the base is D75's treatment arm
`benchmarks/results/external/ab-armB-d75/summary.json` (`commit=7557b40`, 80/80 ticks, `dirty=false`,
resolved `DeepSeek-V4.1-Flash`, `B_d75`). The non-S2 path is unchanged: the manifest pair above
moves only the three S2 hashes, the mock re-stamped benchmarks move only `commit`/`wall_s` (A6),
and the source delta is S2-gated (`context_builder.py:208-211,285-287,966-1021`,
`synthesizer.py:45-77`) plus additive post-run summary fields (`ab_external.py:560-563,601-606,668-671`).
`ab-armB-d75` is untouched.

**Treatment arm (implementation commit `6daf7cc`, clean tree).** Output
`benchmarks/results/external/ab-armB-d76/summary.json` (sha256
`8de4ff0ba96a4f973a0a4994ea39cd06e3f743ad9ff6daa83668d33ba40c53c6`, `commit=6daf7cc`, `dirty=false`,
`reset_verified=true`, `timestamp=2026-12-23T02:04:27Z`). Canonical command recorded in the summary:
```text
uv run python benchmarks/harness/ab_external.py --arm B_d76 --ticks 80 --seed 42 \
  --scenario scenarios/scale-20.json --s2 --system2-every 5 --batch-size 16 --pause 0 \
  --budget-tokens 12000000 --cognitive-budget 8 --capture-rejections \
  --out benchmarks/results/external/ab-armB-d76 --database neo4j
```
Invoked with `NEO4J_URI=bolt://localhost:7688 NEO4J_USER=neo4j NEO4J_PASSWORD=testpass
NEO4J_DATABASE=neo4j`; `ticks_completed=80`, `incomplete=false`, `budget_ok=true`; model
`deepseek-flash` resolved to `DeepSeek-V4.1-Flash`; `capabilities: {json_schema: true,
json_object: false, grammar: false}` (base's provider metadata recorded `json_object: true`; both
arms have `json_schema: true`, so both take the `json_schema` path where the hint is empty). Traces
are gitignored and not committed.

**Outcome — the gate's intended feature firing count is 0 (negative result).** Committed
`RELATIONSHIP_DELTA` proposals: **0 base → 0 treatment**; `society.trust_graph.relationship_deltas`
**0 → 0** (nodes 20, edges 19 in both — the fixture chain). All 14 treatment S2 commits were
`REFLECTION` (`committed_by_kind={"REFLECTION":14}`), `rejected_count=0`,
`rejection_reasons={}`, `last_rejection=null`. Because no proposal was rejected and no
`RELATIONSHIP_DELTA` committed, no `RELATIONSHIP_DELTA` reached validation: the model chose
`REFLECTION` for every call despite the context contract. The contract did change the measurable
evidence behaviour: `E_EVIDENCE_UNRESOLVED` rejections fell 9 → 0 and S2 commit rate rose 5/15 →
14/14 (base 10 rejected: 9 `E_EVIDENCE_UNRESOLVED`, 1 `E_REF_UNKNOWN_AGENT`).

| S2 diagnostic | Base `ab-armB-d75` | Treatment `ab-armB-d76` |
|---|---|---|
| calls / skipped / barrier_skipped | 15 / 140 / 75 | 14 / 132 / 66 |
| committed total (derived base / explicit treatment) | 5 (all `REFLECTION`) | 14 (all `REFLECTION`) |
| `committed_by_kind` | derived: `REFLECTION 5` | `{"REFLECTION": 14}` |
| rejected total | 10 | 0 |
| `rejection_reasons` | `E_EVIDENCE_UNRESOLVED 9, E_REF_UNKNOWN_AGENT 1` | `{}` |
| committed `RELATIONSHIP_DELTA` | 0 | **0 (negative)** |
| trust-graph `relationship_deltas` (nodes/edges) | 0 (20/19) | **0 (20/19)** |
| S2-summary `id_leakage` (with_id_leakage/scanned) | 1/5 = 0.2000 | **9/14 = 0.6429 (negative)** |

**Standard metric tables (no thresholds).**

| Field | Base `ab-armB-d75` | Treatment `ab-armB-d76` |
|---|---|---|
| ticks completed / requested | 80 / 80 | 80 / 80 |
| turns / degraded / rate | 533 / 12 / 0.0225 | 517 / 8 / 0.0155 |
| degraded_reasons | `E_SCHEMA_TYPE 10, E_REF_UNKNOWN_NODE 2` | `E_SCHEMA_TYPE 8` |
| conflict_retry | 0 | 0 |
| usage calls / attempts | 650 / 652 | 629 / 629 |
| prompt / completion / total tokens | 3,475,183 / 450,516 / 3,925,699 | 3,381,216 / 437,410 / 3,818,626 |
| declared budget / used | 12,000,000 / 3,925,699 (`budget_ok=true`) | 12,000,000 / 3,818,626 (`budget_ok=true`) |
| wall_s | 919.47 | 856.85 |
| verified_task_closures / claims / precision | 35 / 49 / 0.7143 | 40 / 52 / 0.7692 |
| `answered_lexical@5` | 77/118 = 0.6525 [0.5630, 0.7324] | 72/114 = 0.6316 [0.5401, 0.7145] (**negative**) |
| `answered_any@5` | 84/118 = 0.7119 | 81/114 = 0.7105 |
| `answered_lexical@15` / `answered_any@15` | 79/118 = 0.6695 / 92/118 = 0.7797 | 74/114 = 0.6491 / 86/114 = 0.7544 |
| questions / `reply_was_question@5` | 118 / 18 | 114 / 13 |
| `id_leakage` utterances (with/scanned) | 48/323 = 0.1486 | 39/322 = 0.1211 |
| `six_gram_reuse.reused_ratio` | 0.0243 | 0.0235 |
| `distinct_opener_ratio` / `distinct_first_content_token_ratio` | 0.2663 / 0.4551 | 0.2516 / 0.4658 |
| `name_match_ratio` | 0.8607 | 0.8975 |
| effect_changes / stimulus_followups | 1 / 245 | 1 / 241 |
| threads / longest_thread_ticks / both_speakers | 125 / 21 / 58 | 127 / 13 / 57 |
| speak_commits / move_commits / improv_commits / intent_commits | 323 / 73 / 7 / 0 | 322 / 66 / **0** / 0 |
| actions | `SPEAK_TO 323, MOVE_TO 73, BEGIN_TASK 57, COMPLETE_TASK 49, IMPROVISE 7, WAIT 24` | `SPEAK_TO 322, MOVE_TO 66, BEGIN_TASK 56, COMPLETE_TASK 52, WAIT 21` |
| context_tokens mean / max / truncated turns | 1173.1 / 1200 / 496 | 1174.2 / 1200 / 482 |
| tick duration p50 / p95 / mean / max (ms) | 9,546 / 28,619 / 11,492.1 / 54,833 | 10,582 / 22,207 / 10,709.6 / 27,463 |
| ttft p50 / p95 (ms) | 2,067 / 3,866 | 2,149 / 4,030 |
| activation max / ticks_at_cap (budget 8) | 8 / 60 | 8 / 55 |
| `mean_activation_ratio` / routine records | 0.3331 / 1067 | 0.3231 / 1083 |
| speakers / silent agents / fairness entropy | 20 / 0 / 0.9586 | 20 / 0 / 0.9794 |

**Feature firing count.** D76's own target (committed `RELATIONSHIP_DELTA`) = **0** (negative,
stated). The contract-visibility effect fired in the S2 diagnostics: **14/14** S2 calls committed
with **0** E_EVIDENCE_UNRESOLVED rejections (base 5/15, 9 E_EVIDENCE_UNRESOLVED).

**Negatives / regressions (recorded, not hidden).** Relationship deltas remain 0; all commits are
`REFLECTION`; `answered_lexical@5` 0.6525 → 0.6316 and `@15` 0.6695 → 0.6491 fell;
`answered_any@15` 0.7797 → 0.7544; S2-summary `id_leakage` rose 1/5 → 9/14 (agent-ID inflections
such as `agenta_0015`); `distinct_opener_ratio` 0.2663 → 0.2516; `improv_commits` 7 → 0;
`longest_thread_ticks` 21 → 13. Positives: degraded 0.0225 → 0.0155, tokens/wall down, closures
35 → 40, claim precision 0.7143 → 0.7692, S1 `id_leakage` 0.1486 → 0.1211, S2 evidence rejections
9 → 0. No threshold is claimed: single seed (42), one provider/model, one 80-tick run per arm.

## A6 — No-regression suites, lint, mypy, audit, mock re-stamp, pins

**Claim.** After `git merge main` (`Already up to date.`), the tree is green:
- unit/contract/e2e: `1586 passed in 7.03s`;
- integration/concurrency through the loopback shim: `199 passed in 33.37s`;
- `ruff check .` → `All checks passed!`; `ruff format --check .` → `284 files already formatted`;
- `mypy --strict src/socius_engine` → `Success: no issues found in 98 source files`;
- `make audit` → `audit: 0 fail, 0 warn, 7 info` before the evidence/result files were staged and
  `0 fail, 0 warn, 9 info` after (the two bench rows report only docs/artefacts changed since the
  stamp, no re-stamp needed);
- mock re-stamp at clean implementation commit `6daf7cc` (`make bench` 30/30 rows,
  `make bench-ablations` 40/40 rows, both `dirty=False`): programmatic diff vs `main` shows only
  `commit` and `wall_s` changed (30/30 and 40/40 rows; JSON diffs only those two leaf keys), because
  the benchmark matrix is S1-only and S1 is unchanged.

**Commands + output.**
```text
$ UV_CACHE_DIR="$PWD/.venv/.cache/uv" env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY \
    uv run pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1586 passed in 7.03s
$ PYTHONPATH=/private/tmp/d70-shim UV_CACHE_DIR=/Users/marcinnisio/Repos/socius-engine/.runtime/cache \
    env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY \
    .venv/bin/python -m pytest tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider
199 passed in 33.37s
$ UV_CACHE_DIR="$PWD/.venv/.cache/uv" uv run ruff check . && uv run ruff format --check .
All checks passed!
284 files already formatted
$ MYPY_CACHE_DIR="$PWD/.venv/.cache/mypy" UV_CACHE_DIR="$PWD/.venv/.cache/uv" \
    uv run mypy --strict src/socius_engine
Success: no issues found in 98 source files
$ UV_CACHE_DIR="$PWD/.venv/.cache/uv" make audit
audit: 0 fail, 0 warn, 7 info
$ PYTHONPATH=/private/tmp/d70-shim UV_CACHE_DIR="$PWD/.venv/.cache/uv" make bench
bench complete 30 runs → benchmarks/results/summary.csv
$ PYTHONPATH=/private/tmp/d70-shim UV_CACHE_DIR="$PWD/.venv/.cache/uv" make bench-ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv
```

## A7 — Honest reading (single seed, one provider; what the S2 contract can and cannot change)

- **Mechanism proof is deterministic.** The S2 context block, the S2-only event key, the
  `json_schema`-provider visibility, the evidence-key basis and the summary diagnostics are pinned
  by unit tests that fail if the code is removed (`test_d76_s2_contract.py`,
  `test_d76_ab_s2_diagnostics.py`, plus the D57 hint pin). The provider arm is observability: one
  seed (42), one provider/model (`DeepSeek-V4.1-Flash`), one 80-tick run per arm, 20 agents.
- **What the contract fixes.** The S2 model now sees the per-kind payload fields, the `payload`
  wrapper, the `scope="AGENT"`/exact `agent_id` rule, and the exact evidence keys present in its
  snapshot (including event keys, previously hidden in the S2 context). In the recorded treatment
  arm every S2 proposal resolved (`rejected_count=0`, `E_EVIDENCE_UNRESOLVED` 9 → 0) and 14/14
  calls committed, versus D75's 5/15 committed/10 rejected.
- **What it does not fix.** Relationship deltas still did not commit: 0 `RELATIONSHIP_DELTA`
  proposals were emitted or rejected, all 14 commits were `REFLECTION`. The negative is the model's
  kind choice, not a validation bound or evidence-rule refusal. The `System2Proposal` JSON schema
  leaves `payload` free-form; no per-kind schema enforcement, no forcing of proposals, no
  prompt-tuning loop, and no validation-bound relaxation was done (all explicitly out of scope).
- **Other sample movements** (A5) are single-run observations: S1 `id_leakage` improved
  (0.1486 → 0.1211) while S2-summary `id_leakage` rose (1/5 → 9/14, small n), `answered_lexical@5`
  fell (0.6525 → 0.6316), closures/precision improved, `improv_commits` fell 7 → 0. The base was
  D75's arm (non-S2 code identical; mock diff only `commit`/`wall_s`), not a fresh base spend.

## A8 — Scope boundary

**Claim.** Changes stay strictly inside `ImplementerWrite:
src/socius_engine/orchestrator, src/socius_engine/domain, benchmarks/harness, benchmarks/results,
tests, docs/engineering`:
`src/socius_engine/orchestrator/context_builder.py`,
`src/socius_engine/orchestrator/synthesizer.py`, `benchmarks/harness/ab_external.py`,
`tests/unit/test_d57_clock_granularity.py`, `tests/unit/test_d76_s2_contract.py`,
`tests/unit/test_d76_ab_s2_diagnostics.py`, `docs/engineering/AUDIT_ANSWERS.md`,
`benchmarks/results/{summary.csv,summary.json}`,
`benchmarks/results/ablations/{summary.csv,summary.json}`,
`benchmarks/results/external/ab-armB-d76/summary.json`,
`benchmarks/results/external/ab-d76-manifests/{base,new,eligibility}.json`. No `TASKS.md`,
`BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md`, `world/**`, `scenarios/**`,
`docs/thesis/**`, DOCX, `automation/**`, `Makefile`, `pyproject.toml`, `uv.lock`, `.env.example` or
`benchmarks/harness/scale.py` change; no new dependency; no D77+ scope; no S2 cadence default,
validation-bound or evidence-rule change; no forced proposals; no change to the trust-graph metric
itself. Historical arms/traces (including `ab-armB-d75`) are untouched.

**Command + output.**
```text
$ bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)
$ git diff --name-status main...HEAD
M	benchmarks/harness/ab_external.py
M	benchmarks/results/ablations/summary.csv
M	benchmarks/results/ablations/summary.json
A	benchmarks/results/external/ab-armB-d76/summary.json
A	benchmarks/results/external/ab-d76-manifests/base.json
A	benchmarks/results/external/ab-d76-manifests/eligibility.json
A	benchmarks/results/external/ab-d76-manifests/new.json
M	benchmarks/results/summary.csv
M	benchmarks/results/summary.json
M	docs/engineering/AUDIT_ANSWERS.md
M	src/socius_engine/orchestrator/context_builder.py
M	src/socius_engine/orchestrator/synthesizer.py
M	tests/unit/test_d57_clock_granularity.py
A	tests/unit/test_d76_ab_s2_diagnostics.py
A	tests/unit/test_d76_s2_contract.py
$ git diff --name-only main...HEAD -- docs/engineering/TASKS.md docs/engineering/BACKLOG.md \
    docs/engineering/AUDIT_REPORT.md docs/engineering/TECH_DEBT.md README.md world scenarios \
    docs/thesis .pi pyproject.toml uv.lock Makefile automation .env.example
(no output)
```

## A9 — Tech-debt observations (not fixed in-gate)

1. **`a:` handle vs exact-key validation asymmetry.** The S2 context renders agents as
   `a:kael (Kael)` and items/locations with display prefixes, while `_evidence_resolves`,
   `_target_from_payload` and `validated_actions_for` accept only exact node keys (no `a:`
   stripping); `TASK_CREATION.assignee` strips the handle but `target_key`/`agent_id` do not. D76
   documents the truthful bare-key form in the context/prompt/hint and pins the boundary, without
   changing validation. A future gate could normalise handles or add a typed hint; today the
   contract mitigates the mismatch.
2. **Per-kind payload schema is not enforced by `System2Proposal`.** `payload` is a free-form dict
   (`domain/decision.py:596`), so the JSON schema sent to `json_schema` providers still does not
   constrain `RELATIONSHIP_DELTA`/`TASK_CREATION` fields; the context block is prose, not schema.
   A model could emit a malformed payload and only fail at `validated_actions_for`. Adding a
   discriminated payload schema would move `s2_proposal_schema_sha256` and is out of scope here.
3. **S2 summary id leakage.** 9/14 treatment S2 summaries still matched the agent-id regex
   (`agenta_0015`, etc., Polish inflections of names beside keys); D73's naming change did not
   eliminate inflected id leakage in S2 summaries. Recorded as a negative, not fixed.
4. **Base summary predates additive diagnostics.** `ab-armB-d75/summary.json` has no
   `committed_by_kind`/`committed_count`/`rejected_count`; A5 derives its per-kind count from
   `s2.committed` and leaves the historical artefact untouched. Re-running the old arm for
   comparison was avoided by policy.
5. **Line-ref drift.** D76 shifts line numbers in `context_builder.py`, `synthesizer.py` and
   `ab_external.py`; the post-merge cleaner can refresh any stale `TECH_DEBT.md` refs (the
   implementer does not edit `TECH_DEBT.md`).

## Commands / artefacts index

- Provider treatment summary: `benchmarks/results/external/ab-armB-d76/summary.json`
  (`sha256 8de4ff0b…53c6`, `commit=6daf7cc`, `dirty=false`, `reset_verified=true`, 80/80 ticks,
  budget 12,000,000 / 3,818,626 tokens, resolved `DeepSeek-V4.1-Flash`,
  `s2.committed_by_kind={"REFLECTION":14}`, `s2.rejected_count=0`,
  `society.trust_graph.relationship_deltas=0`); reused baseline
  `benchmarks/results/external/ab-armB-d75/summary.json`.
- Manifest pair: `benchmarks/results/external/ab-d76-manifests/{base,new,eligibility}.json`
  (hashes in A4).
- Mock re-stamp: `benchmarks/results/{summary.csv,summary.json}` (30 rows) and
  `benchmarks/results/ablations/{summary.csv,summary.json}` (40 rows), all `commit=6daf7cc`,
  `dirty=False`; diff vs `main` is only `commit` and `wall_s`.
- Suites: unit/contract/e2e `1586 passed`; integration/concurrency `199 passed`; ruff check/format
  clean (`284 files`); mypy strict `98 source files`; `make audit` `0 fail, 0 warn, 7 info`
  (9 info after the evidence/result commit, bench rows only).

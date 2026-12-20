Gate: D43
Round: D43-R1
Status: READY_FOR_AUDIT

# D43-R1 — `memory_proposals` refusals are turn-fatal: drop+record, truthful schema, telemetry, commit-rejection report, recorded provider pair

Implementer handoff for D43 (`docs/engineering/TASKS.md`, contract `main` @ `b26151f`; worktree
`.worktrees/d43-memory-proposals`, branch `feature/d43-memory-proposals`).

Subagents used (with `agentScope="both"`, `confirmProjectAgents=false`):
- **impl-orchestrator** — T1–T4 code+tests slice: `orchestrator/{validators,gatekeeper,turn}.py`,
  `domain/{actions,decision}.py`, rewrites of `tests/unit/test_d35_memory.py` and
  `tests/integration/test_d35_memory.py`, new `tests/unit/test_d43_memory_proposals.py`.
- Lead implementer: reviewed the diff, ran all unit/contract/e2e and real-Neo4j
  integration/concurrency suites, ran both external-provider arms, re-stamped the mock summaries,
  merged `main`, and wrote this evidence.

## Decisions recorded for the auditor

| Decision | Choice in the tree |
|---|---|
| **M1 drop, don't fail the turn** | `SemanticValidator.validate` skips all non-`TRUTH_FACT` memory proposals (`validators.py:327-332`); `to_validated_actions` drops them and records `(index, code)` in the optional `dropped` list while valid proposals still map to `knows_about` (`gatekeeper.py:104-125`); only `E_TRUTH_FACT_FORBIDDEN` still raises `TurnRejected` (`gatekeeper.py:108-109`). `TurnResult` carries `dropped_proposals` (`gatekeeper.py:69-70,322`). |
| **M2 schema tells the truth** | `MemoryProposal.predicate: NonEmpty = Field(description=...)` with no Literal/enum (`domain/actions.py:105-107`); `memory_proposal_rejection` keeps the typed `E_PREDICATE_NOT_ALLOWED` code for any non-`KNOWS_ABOUT` string (`validators.py:70-77`); the `json_object` hint is unchanged and now test-pinned (`turn.py:744-746`). |
| **M3 no extra predicates** | `FEELS_ABOUT`/`OWNS`/`WITNESSED`/`AT_LOCATION` not mapped; `assert_fact` unchanged. |
| **M4 telemetry, digest-neutral** | `AgentTurnReport.dropped_proposals` + `dropped_proposal_reasons` (`domain/decision.py:173-174`) added to the nested `__all__` digest exclusion (`domain/decision.py:364-365`); every report builder in `turn.py` passes them (`:869-870, :902-903, :1085-1086, :1123-1124, :1170-1171`). |
| **M5 commit-time report** | `except TurnRejected` builder now fills `rejected_attempts`, `events_kept`, `events_dropped` (`turn.py:1111-1113`) and `transport_cause=last_transport_cause` (`:1125`, tracked at `:788,827`). |
| **M6 provider pair** | Base arm at branch base `b26151f` (`ab-armB-d43-base`), treatment arm at implementation commit `6d4ac90` (`ab-armB-d43`), both 80 ticks/seed 42/`deepseek-flash`/`--capture-rejections`, clean (`dirty=false`). |
| **Mock benchmark re-stamp (T6 conditional)** | **Re-stamped**: the M2 schema description moved the JSON schema content handed to the model (`domain/actions.py:105-107`) and the turn mapping behaviour changed, so the tracked mock matrix/ablations would otherwise be non-neutral under `check_bench_artifacts`. Re-stamped at implementation commit `6d4ac90`, `dirty=false`, 30 + 40 rows, **0 non-stamp diffs** in every deterministic column. |

## Tree state

| Field | Value |
|---|---|
| Worktree | `.worktrees/d43-memory-proposals` (matches `TASKS.md`) |
| Branch | `feature/d43-memory-proposals` |
| Contract / base | `main` @ `b26151f`; `git merge main` → `Already up to date`; `git merge-base --is-ancestor main HEAD` rc=0 |
| Implementation commit | `6d4ac9058c24714d005164bcfd6d58505958753c` (`D43: drop and record invalid memory_proposals, truthful predicate schema, drop telemetry, complete commit-rejection report`) |
| Evidence commit | this commit (AUDIT_ANSWERS.md + 2 external `summary.json` + 4 re-stamped mock summaries) |
| Provider base arm | `benchmarks/results/external/ab-armB-d43-base/summary.json` — commit `b26151f`, `dirty=false` |
| Provider treatment arm | `benchmarks/results/external/ab-armB-d43/summary.json` — commit `6d4ac90`, `dirty=false` |
| Mock re-stamp | `benchmarks/results/{summary,ablations/summary}.{csv,json}` — stamped `6d4ac90`, `dirty=false` |

---

## A1 — T1 drop semantics — PASS

- **Claim:** a decision whose base action is valid and whose `memory_proposals` contain a
  drop-eligible entry (`FEELS_ABOUT` predicate, unknown target, unknown/absent evidence) commits
  the base action normally, maps **no** `KNOWS_ABOUT` edge for the bad proposal, reports
  `degraded=False`, and records the dropped `(index, code)` in the report. With two proposals (one
  valid, one invalid) the valid one writes and the invalid one is dropped. `SemanticValidator` no
  longer fails the turn on those codes.
- **Code:** `orchestrator/validators.py:327-332` (semantic only refuses `TRUTH_FACT`);
  `orchestrator/gatekeeper.py:90-125` (`to_validated_actions` drops + records),
  `gatekeeper.py:69-70,301-322,352-356` (`TurnResult.dropped_proposals`, commit collection);
  `orchestrator/turn.py:1130-1137,1170-1171` (runner reads and reports drops).
- **Tests:**
  - `tests/unit/test_d43_memory_proposals.py:241`
    `test_turn_runner_commits_action_and_drops_invalid_proposal` (3 params: `FEELS_ABOUT`, unknown
    `target_id`, unknown `evidence_event_id`; asserts `degraded=False`, `decision is not None`,
    `dropped_proposals=1`, reason `{code: 1}`, committed action list `["move"]`, no `knows_about`).
  - `tests/unit/test_d43_memory_proposals.py:257`
    `test_two_proposals_map_one_knows_about_and_record_one_drop` (actions `["idle","knows_about"]`
    for the valid target, drops `[(1, "E_REF_UNKNOWN_NODE")]`).
  - `tests/unit/test_d35_memory.py:241` `test_invalid_proposal_is_dropped_by_gatekeeper`
    (4 params: predicate/target/evidence-None/evidence-wrong-label; semantic `.ok`, mapped
    `["idle"]`, drops `[(0, code)]`).
  - `tests/unit/test_d35_memory.py:164` `test_unknown_evidence_graph_key_is_dropped_typed`;
    `tests/unit/test_d35_memory.py:129` `test_schema_accepts_graph_key_and_has_no_uuid_format`.
  - `tests/integration/test_d35_memory.py:265`
    `test_drop_eligible_proposal_commits_and_records_drop` (real Neo4j, 3 params: `degraded=False`,
    `decision is not None`, `dropped_proposals=1`, reasons match, no `KNOWS_ABOUT` edge and 0
    `llm_claim` facts written).
  - `tests/integration/test_d35_memory.py:334`
    `test_tick_engine_commits_both_agents_when_one_proposal_is_refused` (rewritten: kael not
    degraded, drop counters recorded, both S1 turns + 2 D39 character commits = `gv_before + 4`,
    seed beliefs unchanged at 5).
- **Command/output:**

```text
$ PYTHONPATH=/tmp/d41-shim .venv/bin/python -m pytest tests/integration/test_d35_memory.py -o addopts="" -q
9 passed in 4.18s
```

## A2 — T1 `TRUTH_FACT` still turn-fatal — PASS

- **Claim:** `TRUTH_FACT` proposals remain a whole-turn refusal with `E_TRUTH_FACT_FORBIDDEN`:
  rejected at schema level by `AgentDecision._consistency` through `GrammarValidator`, and still
  refused by `SemanticValidator` when the schema is bypassed (`model_construct`); the turn degrades
  and writes nothing.
- **Code:** `domain/decision.py:254-257` (schema consistency, unchanged);
  `orchestrator/validators.py:327-350` (semantic refuses `TRUTH_FACT`);
  `orchestrator/gatekeeper.py:108-109` (`to_validated_actions` still raises `TurnRejected` for
  `E_TRUTH_FACT_FORBIDDEN`).
- **Tests:** `tests/unit/test_d43_memory_proposals.py:272`
  `test_truth_fact_degrades_through_turn_runner_validation` (`attempts == 3`, `degraded=True`,
  `decision is None`, `E_TRUTH_FACT_FORBIDDEN` in errors/fallback, no turns committed);
  `tests/unit/test_d35_memory.py:258` `test_truth_fact_proposal_is_refused_even_when_schema_bypassed`
  (semantic fails typed + `to_validated_actions` raises `TurnRejected` with
  `E_TRUTH_FACT_FORBIDDEN`); `tests/unit/test_d35_memory.py:177`
  `test_grammar_truth_fact_proposal_is_typed_forbidden`;
  `tests/integration/test_d35_memory.py:281`
  `test_truth_fact_proposal_degrades_turn_and_writes_nothing` (real Neo4j: `degraded=True`,
  `decision is None`, graph version unchanged, no edges/facts written).
- **Command/output:** covered by the runs in A1/A7 (`9 passed`, `680 passed`, `112 passed`).

## A3 — T2 schema permissive + description / hint pinned — PASS

- **Claim:** `MemoryProposal.predicate` is a permissive non-empty string (both `"FEELS_ABOUT"` and
  `"WHATEVER"` parse); the JSON schema handed to the provider has no five-value enum / const and
  its `description` names `"KNOWS_ABOUT"` as the only writable predicate; the `json_object` hint
  still tells the model `predicate tylko "KNOWS_ABOUT"`.
- **Code:** `domain/actions.py:105-107`; `orchestrator/validators.py:70-77` (typed predicate check
  reachable for any non-`KNOWS_ABOUT` string); `orchestrator/turn.py:744-746` (hint unchanged).
- **Tests:** `tests/unit/test_d43_memory_proposals.py:293`
  `test_memory_proposal_predicate_is_permissive_and_described` (asserts both permissive parses,
  no `enum`/`const`, description contains `KNOWS_ABOUT` and not `FEELS_ABOUT`, for both
  `MemoryProposal.model_json_schema()` and
  `AgentDecision.model_json_schema(mode="validation")["$defs"]["MemoryProposal"]`);
  `tests/unit/test_d43_memory_proposals.py:319`
  `test_json_object_hint_pins_the_single_writable_predicate`;
  `tests/unit/test_d35_memory.py:335`
  `test_json_object_hint_mentions_memory_proposals_and_graph_key`.
- **Command/output:** included in `680 passed in 3.37s` (A7).

## A4 — T3 telemetry counters + digest neutrality + report builders — PASS

- **Claim:** `AgentTurnReport` gains `dropped_proposals: int = Field(0, ge=0)` and
  `dropped_proposal_reasons: dict[str, int] = Field(default_factory=dict)`; both are in the nested
  digest-exclusion set; every report builder in `TurnRunner` passes them; a turn with one dropped
  proposal reports `1` and `{"E_PREDICATE_NOT_ALLOWED": 1}`; the fields survive trace serialisation
  and do not change `TickReport.deterministic_digest()`.
- **Code:** `domain/decision.py:171-174` (fields), `domain/decision.py:362-365` (nested digest
  exclusion); `orchestrator/turn.py:869-870,902-903,1085-1086,1123-1124,1170-1171` (all five
  builders pass both fields); `turn.py:1130-1137` (counts from `TurnResult.dropped_proposals`).
- **Tests:** `tests/unit/test_d43_memory_proposals.py:338`
  `test_dropped_proposal_telemetry_is_recorded_and_digest_neutral` (report counters, trace
  `model_dump(mode="json")` contains both fields, digest identical to a copy with counters zeroed);
  `tests/unit/test_d43_memory_proposals.py:241` (counter values per code);
  `tests/integration/test_d35_memory.py:265,334` (counters on real turns). Recorded-trace digest
  tests stay green (A9).
- **Command/output:** included in `680 passed in 3.37s` and `15 passed in 0.12s` (A9).

## A5 — T4 commit-time rejection report completeness — PASS

- **Claim:** the `except TurnRejected` report builder at commit time now fills `rejected_attempts`,
  `events_kept`, `events_dropped`, and `transport_cause` (from the last transport cause observed
  in the attempt loop), instead of dropping them.
- **Code:** `orchestrator/turn.py:1111-1113` (`rejected_attempts`, `events_kept`, `events_dropped`),
  `turn.py:1125` (`transport_cause=last_transport_cause`), `turn.py:788,827` (cause tracked in the
  generation except block).
- **Tests:** `tests/unit/test_d43_memory_proposals.py:372`
  `test_commit_time_rejection_report_carries_attempts_events_and_cause` — attempt 1 raises an
  empty-response `InferenceClientError` carrying `RetryableError(...HTTP 429)`, attempt 2 returns a
  schema-valid `INTERACT_WITH GIVE` that fails at commit with `E_REF_UNKNOWN_AGENT`; asserts
  `report.degraded=True`, `fallback_reason=E_REF_UNKNOWN_AGENT`, `rejected_attempts[-1].error_code
  == E_REF_UNKNOWN_AGENT`, `events_kept/events_dropped` equal the prepared values and
  `events_dropped > 0`, and `transport_cause` contains `RetryableError`/`429`; no turn written.
- **Command/output:** included in `680 passed in 3.37s` (A7).

## A6 — T5 recorded provider pair — PASS (single seed / single provider)

- **Commands (both arms, run in this worktree, `NEO4J_DATABASE=neo4j` against local
  `neo4j:5.26-community` on `bolt://localhost:7687`):**

```text
# base arm, checked out at branch base b26151f (clean):
$ .venv/bin/python benchmarks/harness/ab_external.py --arm B_d43_base --ticks 80 --seed 42 \
    --capture-rejections --out benchmarks/results/external/ab-armB-d43-base
# treatment arm, at implementation commit 6d4ac90 (clean):
$ .venv/bin/python benchmarks/harness/ab_external.py --arm B_d43 --ticks 80 --seed 42 \
    --capture-rejections --out benchmarks/results/external/ab-armB-d43
```

- **Provenance (both `summary.json` tracked):**

| Field | Base (`ab-armB-d43-base`) | Treatment (`ab-armB-d43`) |
|---|---|---|
| Arm | `B_d43_base` | `B_d43` |
| Commit | `b26151f3111cbd2203e80569bd77ed66a6cb9807` | `6d4ac9058c24714d005164bcfd6d58505958753c` |
| `dirty` | `false` | `false` |
| Model / resolved | `deepseek-flash` / `DeepSeek-V4.1-Flash` | `deepseek-flash` / `DeepSeek-V4.1-Flash` |
| Ticks / seed | 80 / 42 | 80 / 42 |
| `capture_rejections` | `true` | `true` |
| Wall s | 386.12 | (in summary) |

- **Metrics from `summary.json` + rejection-detail counts from each arm's gitignored `trace.jsonl`:**

| Metric | Base | Treatment |
|---|---|---|
| turns | 23 | 19 |
| degraded | 4 | **0** |
| attempts | 48 | **23** |
| multi-attempt turns | 18 | **4** |
| schema repairs | 16 | 3 |
| transport failures | 0 | 0 |
| `E_PREDICATE_NOT_ALLOWED` rejections (base 11 / treatment 0) | 11 | 0 |
| `E_REF_UNKNOWN_NODE` rejections in `rejected_attempts` | 4 | 0 |
| drop-eligible **dropped** proposals (`AgentTurnReport.dropped_proposals` in trace) | 0 | **3** (`E_REF_UNKNOWN_NODE` ×3) |
| `E_TRUTH_FACT_FORBIDDEN` | 1 (recovered) | 0 |
| remaining rejection classes | `E_SCHEMA_TYPE` 7, `E_VERB_UNSUPPORTED` 2, `E_TRUNCATED` 1, `E_CYPHER_LEAK` 1 | `E_VERB_UNSUPPORTED` 3 (all recovered on attempt 2), `E_TRUNCATED` 1 (recovered) |

- **Target check:**
  - Zero degraded turns in treatment (`0` vs base `4`) — met.
  - Zero multi-attempt turns **caused by a drop-eligible memory code** in the treatment: all 4
    multi-attempt treatment turns come from `E_VERB_UNSUPPORTED` (3, each recovered on attempt 2)
    and `E_TRUNCATED` (1, recovered); no `E_PREDICATE_NOT_ALLOWED` / `E_REF_UNKNOWN_NODE`
    rejection appears in treatment `rejected_attempts` — met.
  - Multi-attempt turns not worse than base: `4 ≤ 18` — met.
  - `TRUTH_FACT` refusals (if any) still visible: none occurred in the treatment arm; the base arm
    shows 1 `E_TRUTH_FACT_FORBIDDEN` (recovered), and A2 proves the refusal path with unit +
    integration tests.
  - Drop-eligible proposals are now dropped at mapping time and counted (3 `E_REF_UNKNOWN_NODE`
    drops in treatment) instead of spending repair attempts.
- **Honest caveats:** single seed (`42`), single provider (`deepseek-flash` /
  `DeepSeek-V4.1-Flash`, alias repointing possible) — **not** a distribution claim. The treatment
  also had fewer active turns (19 vs 23) because the two runs diverged behaviourally once base
  turns degraded; the treatment arm happened to emit no `E_PREDICATE_NOT_ALLOWED` proposals, so
  the 11→0 predicate count is partly run-to-run variation, not only the drop path. The mechanism
  is covered deterministically by the unit/integration tests (A1/A2/A4) and the drop counters in
  this run. Traces stay gitignored (`benchmarks/results/external/ab-armB-d43*/trace.jsonl`); only
  the two `summary.json` files are committed.

## A7 — T6 no regression — PASS

- **Commands/output (worktree at implementation commit `6d4ac90`, after `git merge main` →
  `Already up to date`; `UV_CACHE_DIR`/`MYPY_CACHE_DIR`/`RUFF_CACHE_DIR` under `.venv/.cache`):**

```text
$ uv run ruff check .
All checks passed!

$ uv run ruff format --check .
196 files already formatted

$ uv run mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference
Success: no issues found in 49 source files

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY uv run pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider
680 passed in 3.37s

# integration/concurrency against real Neo4j 5.26 (local container on loopback 7688 via the
# out-of-repo /tmp/d41-shim, because testcontainers' random mapped port/Ryuk is blocked by the
# Seatbelt sandbox — no repo file depends on the shim):
$ PYTHONPATH=/tmp/d41-shim .venv/bin/python -m pytest tests/integration tests/concurrency -o addopts="" -q -p no:cacheprovider
112 passed in 15.03s

$ UV_CACHE_DIR=$PWD/.venv/.cache/uv make audit
audit: 0 fail, 1 warn, 8 info
WARN thesis DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
INFO bench stamped 6d4ac9058c24714d005164bcfd6d58505958753c; only docs/artefacts changed since benchmarks/results/summary.csv
INFO bench stamped 6d4ac9058c24714d005164bcfd6d58505958753c; only docs/artefacts changed since benchmarks/results/ablations/summary.csv
INFO budget/cli/compose/stub (6 info)
```

- **Notes:** the only worktree `make audit` WARN is the documented fresh-checkout DOCX mtime
  artefact (TD-010); `make audit` on `main` with a writable `UV_CACHE_DIR` reports
  `0 fail, 0 warn, 8 info` (both bench rows `only docs/artefacts changed since`, no thesis link
  FAILs in either tree), so it is not a repo finding. Mock summaries re-stamped at `6d4ac90`:
  30 matrix + 40 ablation rows, all `commit=6d4ac90`, `dirty=false`, and **0 non-stamp diffs** in
  every deterministic column vs the previous tracked files (checked by comparing every key except
  `commit`/`dirty`/`wall_s`); at the evidence tip `make audit` reports the two bench rows
  `stamped 6d4ac90…; only docs/artefacts changed since` (0 fail).
- **Line-count note:** unit/contract/e2e is `680 passed` (was `671 passed` before this gate: +9
  new D43 tests/params in `tests/unit/test_d43_memory_proposals.py`; the rewritten D35 tests keep
  the same count); integration/concurrency is `112 passed`.

## A8 — Scope boundary — PASS

- **Commits on the branch:** implementation `6d4ac90` (code + tests) and the evidence commit
  (`AUDIT_ANSWERS.md` + 2 external `summary.json` + 4 re-stamped mock summaries).
- **Changed paths (all within the gate's declared paths / `ImplementerWrite: benchmarks/results`):**
  - `src/socius_engine/domain/actions.py`, `src/socius_engine/domain/decision.py`
  - `src/socius_engine/orchestrator/validators.py`,
    `src/socius_engine/orchestrator/gatekeeper.py`, `src/socius_engine/orchestrator/turn.py`
  - `tests/unit/test_d43_memory_proposals.py` (new), `tests/unit/test_d35_memory.py`,
    `tests/integration/test_d35_memory.py`
  - `benchmarks/results/external/ab-armB-d43-base/summary.json`,
    `benchmarks/results/external/ab-armB-d43/summary.json`
  - `benchmarks/results/{summary,ablations/summary}.{csv,json}` (conditional T6 re-stamp, see
    Decisions table: the M2 schema description is model-visible content, so the mock stamp was not
    neutral)
  - `docs/engineering/AUDIT_ANSWERS.md`
- **Untouched:** no `automation/**`, `world/**`, `benchmarks/harness/**`, `docs/engineering/TASKS.md`,
  `docs/engineering/BACKLOG.md`, `docs/engineering/AUDIT_REPORT.md`, `docs/engineering/TECH_DEBT.md`,
  `README.md`, thesis sources or DOCX; no dependency/config/CI change; no second worktree; no
  merge/push of `main`.

## A9 — Determinism — PASS

- **Claim:** the new telemetry is digest-neutral, and the determinism / replay / recorded-trace
  digest surfaces stay green.
- **Code:** `domain/decision.py:362-365` (nested `__all__` exclusion of both new fields, like the
  D41 diagnostics).
- **Tests/commands:**

```text
$ PYTHONPATH=/tmp/d41-shim .venv/bin/python -m pytest \
    tests/e2e/test_determinism.py tests/unit/test_replay_view.py tests/unit/test_ab_external.py \
    -o addopts="" -q -p no:cacheprovider
15 passed in 0.12s

# full unit/contract/e2e includes the same files plus the recorded-trace digest tests:
680 passed in 3.37s
```

- `tests/unit/test_d43_memory_proposals.py:338` pins digest neutrality directly (same `TickReport`
  digest with and without `dropped_proposals` / `dropped_proposal_reasons`).

## Open questions

None.

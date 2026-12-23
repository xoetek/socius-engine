# AUDIT_ANSWERS — D82 source-hygiene sweep (deferred-to-code-gate register)

Gate: D82
Round: D82-R1
Status: READY_FOR_AUDIT

Base: `main` @ `77e92bf` (cleanup-D81 merged; gate-setup commit `7eeb229`, gate header
`ImplementerWrite: src, tests, tools, benchmarks/results, docs, docs/engineering`).
Branch: `feature/d82-source-hygiene`; worktree `.worktrees/d82-source-hygiene`.
Implementation commit: `f2abae18fafcfbd6e56c732921fa407bd3252024` (`D82: source-hygiene sweep
(comments/docstrings, dead private symbols, safe local dedupe)`).
Mock re-stamp + V6 manifests commit: `f4e839eccf1fc74d42f46f9af984667cad3ac2f9` (`D82: mock
re-stamp at implementation commit and V6 manifest pair (mock_restamp)`).
Evidence commit: this file's commit on the branch after `f4e839e`.
Waiver: none. `docs/engineering/TECH_DEBT.md` was not edited by the implementer (hard-denied).

Domain subagents used (`agentScope="both"`, `confirmProjectAgents=false`; no built-in
`worker`/`tester`):
- **impl-orchestrator** — `src/socius_engine/orchestrator/**`, `src/socius_engine/api/**`,
  `src/socius_engine/testing/skeleton.py`, `tests/unit/test_d41_decision_contract.py`
  (TD-222, TD-030, TD-056, TD-036, TD-131, TD-049, TD-190, TD-080, TD-081, TD-087, TD-032,
  TD-114).
- **impl-graph** — `src/socius_engine/graph/provisioning.py`,
  `src/socius_engine/graph/writer.py` (TD-084, TD-061, TD-072).
- **impl-simulation** — `src/socius_engine/simulation/scripted_inference.py`,
  `src/socius_engine/simulation/worldgen.py` (TD-071, TD-096).
- **impl-tooling** — `tools/prompt_manifest.py` (TD-147).
- **impl-bench** — `benchmarks/harness/ab_external.py`, `scale.py`, `metrics.py`
  (TD-169, TD-101, TD-067).
- **No subagent** for the mock re-stamp, manifest pair, suite runs and this evidence: lead
  implementer ran them directly.

**Feature firing in this gate (count):** D82 has no runtime feature; its own effect is source
hygiene. **21 of 100** deferred-to-code-gate rows applied as behaviour-identical fixes (11 prose,
5 deleted private symbols/attributes, 2 deleted dead bindings/duplicate helper + unused private
imports/aliases, 3 mechanically safe local refactors); **zero provider arms** ran (recorded as
the gate's explicit zero result, not a caveat; V6 verdict `mock_restamp`, `pair_required: false`).

## A1 — Triage table (D82-D1/D3)

**Claim.** At the baseline (`main` `77e92bf`; gate setup `7eeb229` changes only `.vscode`), the live
register has 155 `candidate` rows, **100** of whose status text contains "code gate". Every one of
the 100 is classified below (`fix-now` / `keep` / `needs-behaviour-gate`) with a reason or change;
none is un-triaged or dropped.

**Reconciliation counts (baseline -> decisions).**
- Baseline status buckets (re-counted, exact): 54 `not changed`, 12 `not refactored`,
  12 `not deleted`, 8 `not deduplicated`, 7 `not removed`, 4 `not consolidated`, 1 `not renamed`,
  1 `not inlined`, 1 `not rewired` = **100**. The gate brief says "3 not renamed": the three
  helper-shape/rename rows are TD-048 (`not renamed`) + TD-184 (`not inlined`) + TD-197
  (`not rewired`).
- Decisions: **21 fix-now + 40 keep + 39 needs-behaviour-gate = 100**.
- Cross-tab (bucket -> decision): changed 11 fix / 8 keep / 35 needs; refactored 3 fix / 8 keep /
  1 needs; deleted 5 fix / 4 keep / 3 needs; removed 2 fix / 5 keep; deduplicated 8 keep;
  consolidated 4 keep; renamed 1 keep; inlined 1 keep; rewired 1 keep.

| Row | Baseline bucket | Decision | What changed / why kept |
|---|---|---|---|
| TD-030 | not changed | fix-now | `gatekeeper.py:429-433` — `_current_location` docstring now names both callers (speak template and `_give_recipient`). |
| TD-032 | not changed | fix-now | `tests/unit/test_d41_decision_contract.py:10-11` — module docstring now lists T7 and A8 sections already present in the file. |
| TD-036 | not changed | fix-now | `context_builder.py:359-361` — added comment documenting the intentional/test-pinned missing-`learned_tick` -> 0 fallback and its divergence from product Cypher filtering. |
| TD-045 | not changed | needs-behaviour-gate | Needs behaviour gate — optional `dropped` sink affects public helper signature/telemetry semantics. |
| TD-046 | not changed | needs-behaviour-gate | Needs behaviour gate — model-facing `E_PREDICATE_NOT_ALLOWED` repair hint is prompt/repair text (manifest-affecting). |
| TD-048 | not renamed | keep | Kept — private naming ambiguity between planner/open task statuses; renaming source symbols deferred (no public rename in D82). |
| TD-049 | not refactored | fix-now | `activation.py:49-52,273-279` — named private need-pressure constants `_NEED_GATE`, `_NEED_REASON_THRESHOLD`, `_NEED_SCORE_DECIMALS`; values/behaviour identical. |
| TD-056 | not changed | fix-now | `validators.py:644-646` — corrected stale schema/verb comment (schema OPEN|READ|USE|DROP|DESTROY; supported TAKE/GIVE/USE/DROP). |
| TD-057 | not deduplicated | keep | Kept — validator->gatekeeper PAY_GOLD precondition duplication is two-layer hardening; deferred. |
| TD-058 | not changed | needs-behaviour-gate | Needs behaviour gate — move-route map clearing/pruning changes executor reuse semantics. |
| TD-060 | not consolidated | keep | Kept — five gatekeeper helpers span three modules; cross-module consolidation forbidden by D82-D3. |
| TD-061 | not deleted | fix-now | `writer.py:815-850` — removed unused `$arrival_tick`/`$from_key` optional bindings (absent from all Cypher templates). |
| TD-062 | not changed | needs-behaviour-gate | Needs behaviour gate — setting `source="system"` changes stored Event data. |
| TD-063 | not deduplicated | keep | Kept — validator/gatekeeper in-transit predicate duplication is two-layer hardening; deferred. |
| TD-064 | not changed | keep | Kept — duplicate default is value-equal (`1200`); aligning tooling constant with `S1_BUDGET` deferred to a tooling gate. |
| TD-065 | not removed | keep | Kept — test-pinned pass-through wrapper methods; `probe` is live. |
| TD-066 | not deduplicated | keep | Kept — `_logical_arm_group` duplication crosses `ab_external`/`metrics` modules; deferred. |
| TD-067 | not removed | fix-now | `metrics.py:2833-2857` — deleted duplicate `_merge_counts`; `_pool_degradation` now uses existing `_merge_histogram` (same loop). |
| TD-068 | not removed | keep | Kept — public helper signature; dropping unused `retry_attempts` is a public API change forbidden by D82-D3. |
| TD-069 | not deduplicated | keep | Kept — shared movement parser would couple fixture and descriptor shapes; deferred. |
| TD-071 | not changed | fix-now | `scripted_inference.py:23` — stale threshold in comment `0.85` corrected to live `0.65`. |
| TD-072 | not deleted | fix-now | `writer.py:815-850` — removed unused `$what` optional binding (template uses `$summary`; action params still supply `what`). |
| TD-074 | not changed | needs-behaviour-gate | Needs behaviour gate — aligning leak pointer with scan scope is diagnostic behaviour refinement. |
| TD-075 | not deleted | keep | Kept — intentionally retained T21 equivalence reference, test/docs/contract pinned. |
| TD-076 | not removed | keep | Kept — `IntentDecisionResolution` fields are exported surface; removal is API change forbidden by D82-D3. |
| TD-077 | not deleted | keep | Kept — defensive IntentAction branches retained as defence-in-depth; deletion deferred. |
| TD-080 | not deleted | fix-now | `adapter_loading.py:96-98` — deleted unreferenced private helper `_registered_adapter_names()`. |
| TD-081 | not deleted | fix-now | `engine.py:258-268` — deleted unreferenced private helper `_close_all()`. |
| TD-082 | not deleted | keep | Kept — public `__all__` export `WORLD_DIR`; public symbol removal forbidden by D82-D3. |
| TD-083 | not refactored | keep | Kept — adapter resolution dedupe crosses `api/adapter_loading` and `api/engine`; deferred. |
| TD-084 | not changed | fix-now | `provisioning.py:79-86` — shortened function docstring to point at module docstring instead of repeating RBAC disclosure. |
| TD-086 | not changed | keep | Kept — write-only mock attribute changes mock object shape; outside D82 prose/dead-symbol set. |
| TD-087 | not deleted | fix-now | `skeleton.py:39,43,65` — deleted write-only private attribute `_last_tick_end` assignments. |
| TD-088 | not refactored | keep | Kept — conformance report construction refactor touches pinned public report fields; deferred. |
| TD-090 | not deleted | needs-behaviour-gate | Needs behaviour gate — always-true defensive `isinstance` guard removal is control-flow change. |
| TD-093 | not deduplicated | keep | Kept — target-id normalisation dedupe crosses `api` -> `orchestrator`; deferred. |
| TD-094 | not deduplicated | keep | Kept — two-layer throttle validation across API factory and engine is intentional; deferred. |
| TD-095 | not deleted | needs-behaviour-gate | Needs behaviour gate — removing always-true deferred/active filter changes custom-plan edge behaviour. |
| TD-096 | not refactored | fix-now | `worldgen.py:326,348-350,404` — shared one agent-location derivation list between LOCATED_IN and PRACUJE_W loops (byte-identical output). |
| TD-097 | not consolidated | keep | Kept — trust-graph construction consolidation crosses harness and CLI; deferred. |
| TD-100 | not changed | keep | Kept — out-of-repo harness import fallback deliberate; CLI simplification deferred. |
| TD-101 | not changed | fix-now | `scale.py:4-8` — docstring now states `--real-provider` is a future placeholder that exits with an error today. |
| TD-102 | not changed | needs-behaviour-gate | Needs behaviour gate — trace append vs truncate/archiving changes observability behaviour. |
| TD-103 | not deleted | keep | Kept — `AMBIENT_CADENCE` is publicly re-exported by `tick_constants.__all__` and `tick_engine.__all__`; D2(b) deletion condition fails. |
| TD-105 | not refactored | keep | Kept — pydantic-settings private-hook refactor is a config code-gate decision. |
| TD-106 | not changed | needs-behaviour-gate | Needs behaviour gate — ambient offset edge at small clock lengths changes world beats. |
| TD-107 | not refactored | keep | Kept — central Clock value object is a cross-module refactor; deferred. |
| TD-109 | not changed | needs-behaviour-gate | Needs behaviour gate — bench CSV writer line-ending normalisation changes generated artefact format. |
| TD-110 | not deduplicated | keep | Kept — two-layer `max_pending_external_events` validation is intentional hardening; deferred. |
| TD-111 | not deleted | needs-behaviour-gate | Needs behaviour gate — redundant session guard removal is defensive control-flow change. |
| TD-112 | not removed | keep | Kept — public convenience API (`__len__`, properties/attrs); removal needs public API decision. |
| TD-113 | not consolidated | keep | Kept — legacy `render_overview` is public/test-pinned compatibility surface; consolidation deferred. |
| TD-114 | not refactored | fix-now | `driver_lock.py:112-149` — extracted local helper `_malformed_lock_age_stale` for the three repeated stale-age blocks (same strings/semantics). |
| TD-116 | not changed | needs-behaviour-gate | Needs behaviour gate — streaming replay changes parse/error semantics. |
| TD-119 | not changed | needs-behaviour-gate | Needs behaviour gate — driver lock mechanism change is behavioural/platform decision. |
| TD-122 | not changed | keep | Kept — worker-path pin is a test-depth addition (D83), not D82 source hygiene. |
| TD-123 | not changed | needs-behaviour-gate | Needs behaviour gate — CLI flag semantics are user-facing behaviour. |
| TD-131 | not changed | fix-now | `tick_player.py:98` — fixed duplicated word in `_process_player_dialogues` docstring. |
| TD-133 | not changed | needs-behaviour-gate | Needs behaviour gate — player receipt semantics contract change. |
| TD-136 | not deduplicated | keep | Kept — point-validator dedupe crosses testing -> simulation layer with different error semantics; deferred. |
| TD-142 | not changed | needs-behaviour-gate | Needs behaviour gate — extending audit digest to DOCX bytes is tooling/behaviour change. |
| TD-144 | not changed | needs-behaviour-gate | Needs behaviour gate — metric definition change alters metric values. |
| TD-145 | not refactored | keep | Kept — `society_from_reports` override changes a public harness helper signature; deferred. |
| TD-146 | not changed | keep | Kept — deduping `_behaviour_payload` changes manifest hash payload; documented duplication kept. |
| TD-147 | not changed | fix-now | `tools/prompt_manifest.py:10-18,149` — module docstring now documents `behaviour_sha256` knobs and Event/KRAW mock contexts; `_signature_default` says named parameter default. |
| TD-149 | not changed | needs-behaviour-gate | Needs behaviour gate — planner task title naming fallback changes `ZADANIE` content. |
| TD-151 | not changed | needs-behaviour-gate | Needs behaviour gate — `id_leakage` metric definition/scope change. |
| TD-153 | not removed | keep | Kept — unused internal `location_key` row field has ambiguous future display intent; deferred. |
| TD-159 | not changed | needs-behaviour-gate | Needs behaviour gate — stimulus/participant prompt read-path change. |
| TD-160 | not changed | needs-behaviour-gate | Needs behaviour gate — graph retrieval/read-path change. |
| TD-161 | not changed | needs-behaviour-gate | Needs behaviour gate — metric/analysis definition change. |
| TD-167 | not changed | needs-behaviour-gate | Needs behaviour gate — harness arm-record Settings resolution changes recorded data. |
| TD-168 | not changed | needs-behaviour-gate | Needs behaviour gate — adding metrics block moves existing metric pins. |
| TD-169 | not changed | fix-now | `ab_external.py:563-565` — `_summary_result` docstring now includes D75 `cognitive_budget` parameter and additive `activation_scheduler` block. |
| TD-173 | not changed | needs-behaviour-gate | Needs behaviour gate — per-kind S2 payload schema/contract change. |
| TD-174 | not changed | needs-behaviour-gate | Needs behaviour gate — S2 naming prompt/context change; recorded artefact immutable. |
| TD-176 | not refactored | needs-behaviour-gate | Needs behaviour gate — prompt/context text changes move manifest hashes and recorded arms. |
| TD-177 | not refactored | keep | Kept — label-rank sharing is prompt-adjacent and crosses `context_builder`/`prompts_pl`; deferred. |
| TD-179 | not changed | needs-behaviour-gate | Needs behaviour gate — harness/instrument change needs its own recorded run. |
| TD-180 | not changed | needs-behaviour-gate | Needs behaviour gate — new summary field/instrument changes measurement output. |
| TD-181 | not changed | needs-behaviour-gate | Needs behaviour gate — S2 commit horizon instrumentation semantics change. |
| TD-184 | not inlined | keep | Kept — inline of live private `_conflict_detail` wrapper crosses `turn.py`/`turn_repair.py`; deferred. |
| TD-185 | not changed | needs-behaviour-gate | Needs behaviour gate — true transaction id requires DB/telemetry change. |
| TD-186 | not changed | needs-behaviour-gate | Needs behaviour gate — conflict taxonomy consolidation is diagnostics contract change. |
| TD-190 | not removed | fix-now | `tick_player.py:23`, `tick_turns.py:18`, `synthesizer.py:37-39,53-56` — removed unused `utc_now`/`player_key_for` imports and unread private S2 aliases; public `DEFAULT_MOVE_ORIGIN` export kept. |
| TD-191 | not refactored | keep | Kept — tick_engine restructuring deferred. |
| TD-192 | not changed | needs-behaviour-gate | Needs behaviour gate — prompt-adjacent line-format move (manifest pins). |
| TD-193 | not changed | keep | Kept — tools typing scope is a future tooling gate, not a prose/dead-symbol defect. |
| TD-194 | not changed | needs-behaviour-gate | Needs behaviour gate — migrating report constructors/schema alias is contract/schema change. |
| TD-195 | not changed | needs-behaviour-gate | Needs behaviour gate — private helper fixture-default semantics decision. |
| TD-196 | not changed | needs-behaviour-gate | Needs behaviour gate — restoring leaf-renderer validation changes direct-call behaviour. |
| TD-197 | not rewired | keep | Kept — private patch-seam routing facade/alias decision deferred. |
| TD-216 | not changed | needs-behaviour-gate | Needs behaviour gate — malformed JSON-object guard changes S2 rejection handling. |
| TD-217 | not changed | keep | Kept — unifying raw kind extraction with `_normalise_aliases` touches pinned label semantics; deferred. |
| TD-218 | not changed | needs-behaviour-gate | Needs behaviour gate — condition DSL/display naming contract change. |
| TD-219 | not changed | needs-behaviour-gate | Needs behaviour gate — metric definition change. |
| TD-220 | not refactored | keep | Kept — `day_clock` duplicate name-collapse helper refactor deferred. |
| TD-221 | not consolidated | keep | Kept — context_builder display-name/ref normaliser consolidation is prompt-adjacent refactor; deferred. |
| TD-222 | not changed | fix-now | `tick_engine.py:520-522` — replay comment now states `batch_ids` are observability-only and excluded from `deterministic_digest` (D81-D2). |
| TD-223 | not changed | keep | Kept — property-strategy duplicate-key test depth belongs to D83. |

## A2 — Fix-now diffs (D82-D2/D4)

**Claim.** All 21 fix-now rows are behaviour-identical: comment/docstring truth fixes (11 rows),
safe deletion of unread/unreferenced private code/bindings (7 rows), and three mechanically safe
local refactors (no public API/signature/naming change). TD-222 is first.

| Row | Before | After | Change |
|---|---|---|---|
| **TD-222** | `tick_engine.py:521` said "replay runs no inference, but the digest covers ``batch_ids``" | `tick_engine.py:520-522` | Comment now says replay runs no inference; `batch_ids` are recorded/replay observability only and excluded from `deterministic_digest` (D81-D2). Executable line `:523` unchanged. |
| TD-030 | `gatekeeper.py:429-430` docstring named only the speak template | `gatekeeper.py:429-433` | `_current_location` docstring names the speak template and `_give_recipient`. |
| TD-032 | `tests/unit/test_d41_decision_contract.py:1-10` header listed A1–A4 only | `tests/unit/test_d41_decision_contract.py:1-12` | Added T7 and A8 bullets matching the existing section comments (`:579`, `:708`). |
| TD-036 | `context_builder.py:359` silent missing-`learned_tick` -> 0 fallback | `context_builder.py:359-361` | Comment documents the intentional test-pinned fallback and its difference from the product Cypher `b.learned_tick <= $tick` filter. |
| TD-056 | `validators.py:644-645` stale schema/verb comment | `validators.py:644-646` | Comment now: schema allows OPEN\|READ\|USE\|DROP\|DESTROY; supported verbs TAKE/GIVE/USE/DROP; OPEN/READ/DESTROY repairable. No repair string changed. |
| TD-071 | `scripted_inference.py:23` comment said threshold `0.85` | `scripted_inference.py:23` | Comment now names live `DIALOGUE_SIMILARITY_THRESHOLD` (0.65). |
| TD-084 | `provisioning.py:79-90` repeated module RBAC disclosure | `provisioning.py:79-86` | Shortened function docstring to idempotency/same-password notes + pointer to module docstring. |
| TD-131 | `tick_player.py:98` "dialogue dialogue" | `tick_player.py:98` | Typo fixed in `_process_player_dialogues` docstring. |
| TD-147 | `tools/prompt_manifest.py:1-24,140` stale surface list / "keyword-only" | `tools/prompt_manifest.py:10-17,149` | Module docstring documents `behaviour_sha256` activation/S2/think-clock knobs and Event/KRAW mock contexts; `_signature_default` says named parameter default. Manifest output byte-identical. |
| TD-169 | `ab_external.py:554-565` omitted D75 fields | `ab_external.py:554-567` | `_summary_result` docstring adds D75 `cognitive_budget` parameter and additive `activation_scheduler` block. |
| TD-101 | `benchmarks/harness/scale.py:6` claimed `--real-provider` runs against `LLM_BASE_URL` | `benchmarks/harness/scale.py:4-8` | Docstring now says mock is default and `--real-provider` is a future placeholder that exits with an error today. |
| TD-049 | `activation.py:269-275` inline `0.3`/`0.1`/`6` | `activation.py:49-52,273-279` | Added private constants `_NEED_GATE=0.3`, `_NEED_REASON_THRESHOLD=0.1`, `_NEED_SCORE_DECIMALS=6`; same arithmetic/values. |
| TD-061 | `writer.py:843,845` optional bindings `arrival_tick`, `from_key` | `writer.py:815-850` | Deleted both unused optional bindings; no Cypher template references them. |
| TD-072 | `writer.py:819` optional binding `what` | `writer.py:815-850` | Deleted unused optional binding; `T17_improv_event` uses `$summary` and `params.update(action.params)` still carries `what` when supplied. |
| TD-080 | `api/adapter_loading.py:96-98` private `_registered_adapter_names` | deleted | No reference in `src`/`tests`/`benchmarks`/`tools`; not in `__all__` (`adapter_loading.py:38-48`). |
| TD-081 | `api/engine.py:258-268` private `_close_all` | deleted | No reference anywhere; not exported; `_close_resource` and `SociusEngine.close` paths unchanged. |
| TD-087 | `testing/skeleton.py:39,43,65` writes `_last_tick_end` | deleted | Write-only private attribute removed from `__init__`, `_initialize`, `on_tick_end`; no reader in `src`/`tests`. |
| TD-190 | `tick_player.py:23` unused `utc_now`; `tick_turns.py:18` unused `player_key_for`; `synthesizer.py:55-56` unread `_S2_*` aliases | `tick_player.py:23`, `tick_turns.py:15-19`, `synthesizer.py:37-49` | Removed dead imports/private aliases and now-unused imports. Kept public `DEFAULT_MOVE_ORIGIN` (`domain/prompts_pl.py:314,358`) per D2(b)/D3. |
| TD-067 | `benchmarks/harness/metrics.py:2836-2838` duplicate `_merge_counts` | `benchmarks/harness/metrics.py:2854-2857` | Deleted `_merge_counts`; `_pool_degradation` uses existing `_merge_histogram` (`:440-442`) with identical addition loop. |
| TD-114 | `api/driver_lock.py:112-141` repeated stale-age block three times | `api/driver_lock.py:112-147` | Extracted private `_malformed_lock_age_stale`; same mtime/OSError/threshold logic and identical `"missing"`/holder strings. |
| TD-096 | `simulation/worldgen.py:347,403` recomputed `locs[i % len(locs)]` | `simulation/worldgen.py:326,348-350,404` | Collected `agent_locations` once in the agent loop and reused it for `LOCATED_IN` + `PRACUJE_W`; byte-identical generated fixture. |

**Targeted commands (at the code tree):**
```
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
  tests/unit/test_d54_recorded_ingress.py::test_existing_tick_digest_is_unchanged \
  tests/unit/test_d64_properties_domain.py::test_digest_ignores_wall_clock_trace_and_tick_observability \
  tests/unit/test_activation_signals.py::test_partial_deficit_boundaries_and_needs_reason \
  tests/unit/test_d56_worldgen.py::test_scale_20_file_matches_generator_exactly \
  tests/unit/test_d49_movement.py::test_writer_move_and_arrive_templates_and_params \
  tests/unit/test_d51_improv_conditions.py::test_improvise_maps_to_one_event_only_write_and_executor_command \
  tests/unit/test_d50_evaluation.py::test_degradation_split_pooling_order_and_baseline_report \
  tests/unit/test_d58_multi_client.py::test_driver_lock_file_contention_and_stale_recovery \
  -q -o addopts="" -p no:cacheprovider
8 passed in 0.30s
```

## A3 — Deletion proof (private / unpinned) per deleted symbol (D82-D2)

**Claim.** Every deleted symbol/binding was private/module-local and unpinned at baseline; none was
a test/export/docs anchor; the suite stayed green.

```
$ for s in _registered_adapter_names _close_all _last_tick_end _merge_counts _S2_TICKS_PER_DAY_SENTINEL _S2_CONTRACT_HINT_TEMPLATE; do
    printf '%s: ' "$s"; git grep -n "$s" -- ':!docs' | wc -l; done
_registered_adapter_names:        0
_close_all:        0
_last_tick_end:        0
_merge_counts:        0
_S2_TICKS_PER_DAY_SENTINEL:        0
_S2_CONTRACT_HINT_TEMPLATE:        0

$ git grep -n '\butc_now\b' -- src/socius_engine/orchestrator/tick_player.py
(no output)
$ git grep -n '\bplayer_key_for\b' -- src/socius_engine/orchestrator/tick_turns.py
(no output)
$ git grep -n 'DEFAULT_MOVE_ORIGIN' -- src/socius_engine/domain/prompts_pl.py
src/socius_engine/domain/prompts_pl.py:314:DEFAULT_MOVE_ORIGIN = ""
src/socius_engine/domain/prompts_pl.py:358:    "DEFAULT_MOVE_ORIGIN",

$ rg -n '\$(arrival_tick|from_key|what)\b' src/socius_engine/graph/cypher || echo '(no matches)'
(no matches)
```

Per-symbol test evidence:
- `_registered_adapter_names` / `_close_all`: adapter/engine unit tests in the full Docker-free
  suite (`1766 passed`), including `tests/unit/test_d53_api_adapters.py`; `__all__` unchanged
  (`adapter_loading.py:38-48`).
- `_last_tick_end`: `tests/unit/test_d54_testing_kit.py` in full suite; `on_tick_end` still updates
  `self._tick` (`skeleton.py:61-62`).
- `_merge_counts` -> `_merge_histogram`: `tests/unit/test_d50_evaluation.py` (TD-067 test named in
  A2 targeted run) and full suite; `_as_histogram` returns `dict[str, int]` (`metrics.py:2770-2777`).
- `_S2_TICKS_PER_DAY_SENTINEL` / `_S2_CONTRACT_HINT_TEMPLATE`: unread compatibility aliases; tests
  `tests/unit/test_d63_contract_split.py` and `tests/unit/test_d79_s2_contract.py` pass in full
  suite; public `DEFAULT_MOVE_ORIGIN` kept.
- `utc_now` / `player_key_for`: AST/ruff-clean imports removed; `docker-free` suite green.
- Writer optional bindings: `test_writer_move_and_arrive_templates_and_params` and
  `test_improvise_maps_to_one_event_only_write_and_executor_command` pass (A2 targeted run), plus
  full suite; no Cypher template contains `$arrival_tick`, `$from_key` or `$what`.

## A4 — Keep / needs-behaviour-gate lists with reasons (D82-D3)

**Claim.** 40 rows are kept with a recorded reason and 39 are classified `needs-behaviour-gate`
(out of D82 scope); the full per-row reasons are in A1. Grouped lists:

- **Keep (40):**
  - D3 structural keep (no cross-module/public-API/rename refactor): TD-057, TD-060, TD-063,
    TD-066, TD-069, TD-083, TD-088, TD-093, TD-094, TD-097, TD-105, TD-107, TD-110, TD-113,
    TD-136, TD-145, TD-146, TD-177, TD-184, TD-191, TD-197, TD-220, TD-221 (cross-module/two-layer
    duplication, public compatibility surfaces, or pinned prompt/label semantics).
  - Public export / public API / test-pinned keeps: TD-048 (private naming ambiguity),
    TD-064 (value-equal tooling default), TD-065 (test-pinned wrapper), TD-068 (public helper
    signature), TD-075 (contract equivalence reference), TD-076 (exported resolution dataclass),
    TD-082 (`WORLD_DIR` in `__all__`), TD-103 (`AMBIENT_CADENCE` re-exported by
    `tick_constants.__all__:8` and `tick_engine.__all__:71`; D2(b) fails), TD-112 (public
    convenience API).
  - Deliberate/deferred non-prose keeps: TD-086 (mock object shape), TD-100 (out-of-repo harness
    fallback), TD-122 and TD-223 (test-depth for D83), TD-153 (ambiguous future field),
    TD-193 (tooling typing scope), TD-217 (pinned label semantics).
- **Needs-behaviour-gate (39):** TD-045, TD-046, TD-058, TD-062, TD-074, TD-090, TD-095, TD-102,
  TD-106, TD-109, TD-111, TD-116, TD-119, TD-123, TD-133, TD-142, TD-144, TD-149, TD-151, TD-159,
  TD-160, TD-161, TD-167, TD-168, TD-173, TD-174, TD-176, TD-179, TD-180, TD-181, TD-185, TD-186,
  TD-192, TD-194, TD-195, TD-196, TD-216, TD-218, TD-219 — these change prompt/repair text,
  schema/contract, handles/normalisation, stored data, write-guard/control-flow, metrics or
  measurement/instrumentation semantics and therefore belong to a behaviour gate.

No `TECH_DEBT.md` edit was made; cleanup-D82 copies the A1 table into the register and flips rows
(`done` for fixed, `done`/reason for kept, `candidate` for needs-behaviour-gate).

## A5 — V6 manifest pair + mock re-stamp + zero provider arms (D82-D5)

**Claim.** No prompt/manifest hash moved; V6 classifies this gate `mock_restamp`
(`pair_required: false`); the four mock summaries are re-stamped at the clean implementation commit
`f2abae18fafcfbd6e56c732921fa407bd3252024` and all non-stamp fields are identical. **Zero provider
arms ran** (the gate's explicit zero result; the pair-artefact trace rule therefore has no provider
run to attach to).

Manifest pair `benchmarks/results/external/ab-d82-manifests/{base,new,eligibility}.json`:
- `base.json` copied from the recorded D81 `new.json` (baseline `77e92bf` is cleanup-D81
  docs/register-only; prompt surface unchanged); `new.json` generated at this tree with
  `tools/prompt_manifest.py manifest --s2`;
- both byte-identical, file sha256
  `d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3`;
- canonical pair sha256 `24544d8859d15fbc3c36f64aacc1394dcaacb6540ed642b4bf99aa2e42d9e91f`
  on both sides; `changed_hashes: []`, `changed_fields: []`, `behaviour_sha256` unchanged;
- `eligibility.json` (`--activation-count 2`, matching D62/D63/D81 precedent; no provider-pair
  activation in D82):
```json
{
  "activation_count": 2,
  "changed_fields": [],
  "changed_hashes": [],
  "digest_changed": false,
  "dispatch_changed": false,
  "manifest_pair": {
    "base_manifest_sha256": "24544d8859d15fbc3c36f64aacc1394dcaacb6540ed642b4bf99aa2e42d9e91f",
    "hashes_equal": true,
    "new_manifest_sha256": "24544d8859d15fbc3c36f64aacc1394dcaacb6540ed642b4bf99aa2e42d9e91f"
  },
  "measurement_gate": false,
  "pair_required": false,
  "reasons": [],
  "verdict": "mock_restamp"
}
```

Mock re-stamp (commit `f4e839e`):
`benchmarks/results/summary.{csv,json}` (30 rows) and
`benchmarks/results/ablations/summary.{csv,json}` (40 rows) regenerated with the mock provider,
`dirty=False`, commit stamp `f2abae18fafcfbd6e56c732921fa407bd3252024`. Non-stamp fields unchanged:
```
$ .venv/bin/python <compare HEAD vs working summaries>
benchmarks/results/summary.csv rows 30 30 -> non-stamp diffs: 0; commits {'f2abae18fafcfbd6e56c732921fa407bd3252024'} dirty {'False'}
benchmarks/results/ablations/summary.csv rows 40 40 -> non-stamp diffs: 0; commits {'f2abae18fafcfbd6e56c732921fa407bd3252024'} dirty {'False'}
benchmarks/results/summary.json rows 30 30 -> non-stamp diffs: 0
benchmarks/results/ablations/summary.json rows 40 40 -> non-stamp diffs: 0
```
The runs used the existing local Neo4j 5.26-community container on allowlisted
`bolt://localhost:7688` through a temporary `/tmp/sitecustomize.py` stand-in for the
testcontainers `Neo4jContainer` wrapper (the sandbox blocks the Ryuk reaper's random loopback
port; no repo file changed). `benchmarks/results/traces` was cleared before re-stamping so traces
were fresh; traces remain gitignored and uncommitted.

## A6 — Behaviour-neutrality + suites/lint/typecheck/audit (D82-D4/D6)

**Claim.** No prompt, schema, dependency, migration, Cypher, world, thesis or DOCX change; digest
contract unchanged; all required suites/checks green.

```
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1766 passed in 9.45s

$ PYTHONPATH=/tmp env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    -p d82_pytest_plugin tests/integration tests/concurrency -q -o addopts="" -p no:cacheprovider
215 passed in 29.12s
```
Integration/concurrency used the same `/tmp/d82_pytest_plugin.py` stand-in returning the local
Neo4j `bolt://localhost:7688` (database cleared first; no repo file changed); the sandbox blocks
the testcontainers Ryuk random loopback port (identical `PermissionError` on `main`, D81
precedent). With state not cleared, `test_consistency_check` sees the previous run's graph; a
clean-DB run is `215 passed`.

```
$ make lint
All checks passed!
320 files already formatted
$ make typecheck
Success: no issues found in 115 source files
Success: no issues found in 2 source files
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make coverage-ratchet
PASS: all 5 modules at or above recorded baseline
(budget 100.0 / serializer 72.685 / writer 53.237 / gatekeeper 87.5 / validators 85.425; total 72.48 %)
$ node automation/tests/test-prompt-consistency.mjs
PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)
$ bash automation/tests/test-workflow.sh
All workflow script tests passed.
$ .venv/bin/python tools/gate_status.py --check
gate-status: README block matches 114 closed gates
$ bash automation/workflow/check-role-scope.sh implementer main
check-role-scope: OK (implementer, base=main)
$ git diff --check
(clean; rc=0)
$ make audit                         # post-evidence commit (same 0 fail at f4e839e)
audit: 0 fail, 0 warn, 12 info
INFO bench  stamped f2abae18fafcfbd6e56c732921fa407bd3252024; only docs/artefacts changed since benchmarks/results/summary.csv
INFO bench  stamped f2abae18fafcfbd6e56c732921fa407bd3252024; only docs/artefacts changed since benchmarks/results/ablations/summary.csv
... (budget, cli, compose, dead-ref 1655 tokens/26 allowlisted, gate-status 114 closed, phony 34, 3 stubs)
```
Digest pins unchanged: `test_existing_tick_digest_is_unchanged` and
`test_digest_ignores_wall_clock_trace_and_tick_observability` pass (A2 targeted run); the golden
trace integration test (`tests/integration/test_d64_golden_trace.py`) passes in the 215-test
integration/concurrency run. Coverage ratchet stayed at baseline or above; no threshold changed.

## A7 — Scope boundary + candidates (D82-D7)

**Claim.** The branch diff vs `main` is confined to the declared write surface (`src`, `tests`,
`tools`, `benchmarks/results`, `docs/engineering/AUDIT_ANSWERS.md`); no forbidden file changed.

Branch files (`git diff --name-status main...HEAD` after the evidence commit):
- Source: `src/socius_engine/api/{adapter_loading,driver_lock,engine}.py`,
  `src/socius_engine/graph/{provisioning,writer}.py`,
  `src/socius_engine/orchestrator/{activation,context_builder,gatekeeper,synthesizer,tick_engine,tick_player,tick_turns,validators}.py`,
  `src/socius_engine/simulation/{scripted_inference,worldgen}.py`,
  `src/socius_engine/testing/skeleton.py`.
- Tests: `tests/unit/test_d41_decision_contract.py` (docstring only).
- Tools: `tools/prompt_manifest.py` (docstrings only).
- Benchmarks/harness + declared results:
  `benchmarks/harness/{ab_external,metrics,scale}.py`,
  `benchmarks/results/{summary,ablations/summary}.{csv,json}`,
  `benchmarks/results/external/ab-d82-manifests/{base,new,eligibility}.json`.
- Evidence: `docs/engineering/AUDIT_ANSWERS.md`.
- Not edited: `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md`,
  `world/**`, `scenarios/**`, `docs/thesis/**`, DOCX, prompts/schema, dependencies,
  `automation/**`, `Makefile`, `.pi/**`.

**Candidates.** No new TD candidate was added by D82: the only public-export nuance found
(`AMBIENT_CADENCE` is re-exported by `tick_constants.__all__`/`tick_engine.__all__`) is already
covered by TD-103 and is recorded as **kept** above. No behavioural row was silently promoted; the
39 `needs-behaviour-gate` rows remain `candidate` for the future behaviour gate.

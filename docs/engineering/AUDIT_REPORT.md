# AUDIT_REPORT

Gate: D91
Commit: bafa4d396ac2d79ecb58444e0b6db1a4e7972fab
Verdict: PASS
Ready for merge: yes
Waiver: none
Benchmark: recorded provider pair `B_d91_base` (`c3712c7`) → `B_d91` (`9fdd67a`); mock re-stamp at `9fdd67a`; manifest `pair_required`

> Round D91-R1 — independent feature audit of **D91** (engine truth: S2 coverage, reflection
> bounds, temporal location history, trust semantics). Contract read from `main`
> (`docs/engineering/TASKS.md`: `Gate: D91`, `Worktree: .worktrees/d91-s2-trust`,
> `Branch: feature/d91-s2-trust`, `Lifecycle: implementing`, `ImplementerWrite: benchmarks/results`,
> no `Waiver:` header). Resolved with `automation/workflow/gate-root.sh --status` → `Gate: D91`,
> `Branch: feature/d91-s2-trust`, `Worktree:
> /Users/marcinnisio/Repos/socius-engine/.worktrees/d91-s2-trust`, `HEAD: bafa4d3`,
> `Contains main: yes`, `Clean: yes`. All evidence was read and every command was run from this
> worktree, not from `main`'s older `AUDIT_REPORT.md`. Feature handoff evidence is
> `docs/engineering/AUDIT_ANSWERS.md` (`Gate: D91`, `Round: D91-R1`,
> `Status: READY_FOR_AUDIT`). Read-only audit: only this report was written and committed on
> `feature/d91-s2-trust`; no source, test, benchmark, harness, tool, `TASKS.md`, `BACKLOG.md`,
> `TECH_DEBT.md`, `README.md`, DOCX or thesis file was edited; nothing was merged or pushed.

---

## Verdict
PASS

D91 satisfies D91-D1..D91-D8 and tasks D91-T1..D91-T6, with the gate-specific boundary caveat
recorded below as a non-blocking contract note. S2 now rotates deterministically over the
located-agent population; reflection summaries use one `S2_SUMMARY_MAX_CHARS = 400` bound
with an explicit `…` cut; return trips keep distinct temporal `LOCATED_IN` stays; trust is
prompt-visible, grows from committed co-located speech/payment in the same turn, gates
negative-trust payments with a repairable typed `E_DISTRUST` refusal before any write, and
modulates social activation deterministically with the new manifest knob. The manifest pair is
verified `pair_required`, the recorded 80-tick pair and mock re-stamp are committed and
consistent with the audited code, and all local gates are green.

Gate feature firing in this audit sample: **88/88 targeted D91 unit tests passed** (new D91
modules plus D88 playback), **2099 passed, 1 skipped** in the clean-env unit/contract/e2e run,
**212/212 integration tests passed**, **6/6 concurrency tests passed**, **5/5 coverage-ratchet
modules PASS**, **0 provider arms re-run by the auditor** (the committed pair is audited from
its artifacts and manifest, not re-billed), **new-behaviour baseline checks fail as claimed**
(3 new unit modules fail collection at `c3712c7`; 3/3 new integration tests fail; modified D38,
D48, D79 and D88 tests fail on the baseline), and **recorded pair counts independently
recomputed**: distinct committed S2 reflecting agents **1 → 13** (14 targets; 13 committed + 1
`E_EVIDENCE_UNRESOLVED` rejection), summary cuts **0 / 0** (max 377 chars), active `KNOWS`
edges **22 → 157** (out-of-chain **3 → 138**, chain missing **0**), `SPEAK_TO` **308 → 356**,
`PAY_GOLD` **0 → 0**, `E_DISTRUST` **0 → 0** (recorded negative results; deterministic tests
prove the gate), degraded **9 (1.83 %) → 4 (0.72 %)**, tokens **3,605,494 → 3,871,248**. No
blockers.

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d91-s2-trust` (matches `TASKS.md`) |
| Branch | `feature/d91-s2-trust` |
| HEAD (audited) | `bafa4d396ac2d79ecb58444e0b6db1a4e7972fab` (`Merge branch 'main' into feature/d91-s2-trust (conductor sync)`) |
| `main` | `38e0c1749fcee088f584aebed851bab908acf659` (`Contains main: yes`; `git merge-base --is-ancestor main HEAD` rc=0) |
| Worktree status | clean at audit start and before writing this report (`git status --porcelain` empty) |
| Branch diff vs `main` | 45 files, +45,811/−589: 16 `src/**`/`tools`/`benchmarks/harness`, 15 `tests/**`, 13 `benchmarks/results/**`, `docs/engineering/AUDIT_ANSWERS.md` |
| Contract in worktree | `TASKS.md` identical to `main`; no waiver header; D91-D6 budget line reconciled on `main` @ `38e0c17` |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| A1 / D91-T1 / D91-D2 deterministic S2 rotation | **PASS** | `src/socius_engine/orchestrator/tick_engine.py:90-96` builds the sorted located pool from activation signals (`in_transit` skipped; `None` fallback to the full sorted list on signal-read failure) and `:679-686` passes it to `maybe_spawn` instead of `agent_key=self.agents[0]`. `src/socius_engine/orchestrator/synthesizer.py:152,205,227-265` keeps a persisted `_last_s2_agent` cursor, resets it in `reset_for_replay`, and advances strictly past the last selected key in sorted cyclic order; cadence, single `_running`/`_staged` slot, S2 ACL/gatekeeper/barrier path are unchanged. Tests in `tests/unit/test_d91_engine.py`: `test_s2_rotation_visits_distinct_sorted_agents_and_is_deterministic` (`:187`), `test_s2_rotation_skips_in_transit_and_falls_back_to_sorted_full_list` (`:203`), `test_s2_rotation_advances_past_last_key_when_located_set_changes` (`:219`), `test_s2_rotation_resets_for_replay` (`:231`), `test_tick_engine_passes_located_pool_from_signals` (`:245`). Independent run: targeted D91 unit suite → **88 passed**; full clean-env suite → **2099 passed, 1 skipped**. Baseline `c3712c7` run of new unit modules → collection `ImportError` for `S2_SUMMARY_MAX_CHARS` / `domain.trust` / `_s2_committed_rows`, and the old engine hard-coded `agent_key=self.agents[0]`. Recorded pair: distinct committed reflecting agents **1 (`agent_0000`, 13/13 Kael summaries) → 13** (`agent_0000..0007,0009..0013`) across **14 distinct rotation targets**; `s2.calls 13→14`, committed `13→13`, rejected `0→1` (`E_EVIDENCE_UNRESOLVED`), kinds base `REFLECTION 8 / RELATIONSHIP_DELTA 5` → post `REFLECTION 8 / RELATIONSHIP_DELTA 4 / TASK_CREATION 1`. |
| A2 / D91-T2 / D91-D3 single 400-char reflection bound | **PASS** | `src/socius_engine/domain/prompts_pl.py:102` defines the single `S2_SUMMARY_MAX_CHARS = 400`; `:105-109` `bound_s2_summary` returns `≤400` verbatim and cuts longer text once to `text[:399].rstrip() + "…"` (explicit ellipsis, never a silent mid-word cut). The prompt/hint/context rule state the bound at `:123-124`, `:133,:140-141`, `:229-231`. `src/socius_engine/orchestrator/synthesizer.py:380-384` bounds the staged reflection action/rationale, `:505-508` uses `redact(bound_s2_summary(...))` for `last_committed` (the old `[:512]` slice is gone; existing X2 redaction is retained per `tests/unit/test_synthesizer.py:352-355`), `:587-590` bounds `_reflection_action`, `:720` bounds the committed `reflect` action. Tests in `tests/unit/test_d91_engine.py`: `test_s2_summary_bound_constant_prompt_and_hint` (`:338`), `test_bound_s2_summary_cuts_once_with_explicit_ellipsis_or_keeps_verbatim` (`:349`), `test_reflection_validation_uses_the_single_bound` (`:366`), `test_reflection_commit_observability_matches_stored_event_summary` (`:380`), `test_short_reflection_summary_is_stored_verbatim` (`:400`); harness rows in `tests/unit/test_d91_pair_fields.py:54-112`. Independent pair artifact check: `summary_cut` true **0/13**, max stored chars **377**, explicit `…` cuts **0**, silent cuts **0**; baseline trace had 8 silent 512-char observability strings. `make test-prompts` green. |
| A3 / D91-T3 / D91-D4 temporal `LOCATED_IN` history | **PASS** | `src/socius_engine/graph/cypher/write/T19_arrive.cypher:11-18` closes every open stay (`valid_to_tick = $tick`) and then **`CREATE`**s a fresh stay edge at the destination (`valid_from_tick = $tick`, `valid_to_tick = NULL`, `version = 1`); no `MERGE`/reopen of an earlier closed edge. Agent version CAS and `e_move:<agent>:<tick>:arrive` replay guards remain (`:6-9,21-33`). `tests/integration/test_d91_graph.py::test_return_trip_keeps_three_temporal_stays_and_stale_arrival_conflicts` (`:76`) verifies A→B→A history exactly `karczma[0..1]`, `rynek[3..4]`, `karczma[6..None]`, C05/C07 empty, and stale arrival replay `E_STALE_SNAPSHOT` with no graph/version/history/event change. `tests/unit/test_d91_graph.py:66,83` pin the template semantics; `tests/unit/test_d88_playback.py::test_d91_return_trip_history_reconstruction_finds_t28_to_t30_window` (`:746`) reconstructs the 28→30 and 63→65 transit windows and `/api/world?tick=...` views. Independent runs: full integration **212 passed** (includes `test_clean_graph_has_no_violations` C01–C14); targeted new tests **88 passed**; baseline `c3712c7`: new integration **3 failed** (history `[{'loc':'karczma','f':0,'t':None}]` instead of three stays, `relation_note` rejected, `trusted_company` `KeyError`), D88 history-window test failed on the old `MERGE` template. Pair `post/locations.json` independently checked: **20/20** agents have multi-stay history; `agent_0000` is `loc_0000 [0..30]`, `loc_0001 [32..43]`, `loc_0000 [45..open]`. |
| A4a / D91-T4 / D91-D5.1 prompt clause | **PASS** | `src/socius_engine/domain/prompts_pl.py:43-45` adds the pinned S1 clause explaining `KRAW …|KNOWS|…|trust=(-1..1)|aff=(0..1)` (stored stance/warmth; weigh trust when approaching, cooperating, sharing information). `KRAW` wire format and outgoing-only rendering are unchanged (`context_builder.py` not in the diff). Test `tests/unit/test_d91_engine.py::test_system_prompt_explains_kraw_knows_trust_fields` (`:418`). |
| A4b / D91-D5.2 emergent acquaintance write path | **PASS** | `src/socius_engine/domain/trust.py:20-50` holds the exact deterministic delta table (`SPEAK_TO` neutral/warm/cold/hostile/pleading; `PAY_GOLD`) and reason helper; `src/socius_engine/domain/writes.py:43` adds `relation_note`; new `src/socius_engine/graph/cypher/write/T24_relation_note.cypher:1-15` `MERGE`-creates absent edges at `trust=0.0, affinity=0.5`, clamps to `[-1,1]`/`[0,1]`, bumps `version`, sets `last_interaction_tick` and `last_reason`; `src/socius_engine/graph/writer.py:53,522-547,890-891` wires and validates params (self-target C03 refused, finite/range deltas, reason ≤400); `src/socius_engine/orchestrator/gatekeeper.py:253-276,403-440` appends `relation_note` in the same turn tuple for co-located S1 `SPEAK_TO` and `PAY_GOLD`. `T2_speak`, `T23_player_speak`, `T20_transfer_gold`, `T8_change_relation` are untouched in the diff. Tests: `tests/unit/test_d91_engine.py:441,465,482`; `tests/unit/test_d91_graph.py:96,118-221,247,286,293`; `tests/integration/test_d91_graph.py::test_relation_note_writer_creates_emergent_knows_edge_and_replays_noop` (`:202`) creates `barris→kael` `trust .10 / affinity .60 / v1 / speak:warm` and proves identical-turn replay is a no-op; updated `tests/unit/test_d48_world_effects.py:305` and `tests/integration/test_d38_relationships.py:375` (renamed `test_s1_actions_only_change_knows_via_d91_acquaintance`, supersession recorded). Baseline: D38 integration test fails `['speak'] != ['speak','relation_note']`, D48 unit test fails `['transfer_gold'] != ['transfer_gold','relation_note']`. Pair artifacts independently recomputed: active `KNOWS` **22 → 157**, fixture chain **19/19** preserved, out-of-chain **3 → 138**, chain missing **0** (examples `agent_0000→agent_0003 trust 0.1 affinity 0.6 last_reason speak:warm last_interaction_tick 70`). |
| A4c / D91-D5.3 `E_DISTRUST` hard deal gate | **PASS** | `src/socius_engine/domain/errors.py:73` adds `E_DISTRUST`; `src/socius_engine/orchestrator/validators.py:240-253` reads active outgoing `KNOWS` trust (`None` absent, missing trust `0.0`); `:704-730` refuses co-located `PAY_GOLD` with active trust below `TRUST_DEAL_FLOOR (0.0)` before any write, with pointer `/action/target_agent_id` and repairable hint (`retryable=True` via `_fail`); absent/zero/positive/closed edges pass. `src/socius_engine/orchestrator/gatekeeper.py:403-406` is the commit-time backstop. Tests `tests/unit/test_d91_engine.py::test_semantic_validator_refuses_pay_gold_to_distrusted_target` (`:499`, asserts `retryable is True`, pointer, actor version untouched), `::test_semantic_validator_allows_absent_zero_positive_or_closed_knows_edge` (`:516`), `::test_turn_runner_distrust_refusal_writes_nothing_and_keeps_actor_version` (`:524`, 3 rejected attempts all `E_DISTRUST`, `gate.calls == 0`, actor version stays 7), `::test_gatekeeper_backstop_refuses_pay_gold_to_distrusted_target` (`:588`); `tests/unit/test_d91_graph.py:303`. Pair counts: `E_DISTRUST` **0 → 0**, `PAY_GOLD` **0 → 0** — recorded negative results; deterministic tests prove the gate. |
| A4d / D91-D5.4 trust shapes social activation | **PASS** | `src/socius_engine/graph/cypher/read/activation_signals.cypher:8-18,29` adds `trusted_company` as mean trust of active outgoing `KNOWS` peers with an open `LOCATED_IN` at the actor's location, `0.0` when none, in-transit peers/actor excluded; `src/socius_engine/orchestrator/activation.py:70,273-288` adds `AgentSignals.trusted_company = 0.0` and scales social need pressure by `clamp(1 + 0.5 * trusted_company, 0.5, 1.5)` (default 0.0 factor 1.0 unchanged; reasons `needs+trusted` / `needs+distrusted` only when factor changes the need term; precision rounding preserved); `src/socius_engine/orchestrator/tick_turns.py:232-243` parses/clamps it; `tools/prompt_manifest.py:223` includes `TRUST_SOCIAL_WEIGHT` in the D72 `behaviour_sha256` payload. Tests `tests/unit/test_d91_engine.py:598,626,653`; `tests/unit/test_d91_graph.py:223`; `tests/integration/test_d91_graph.py::test_trusted_company_signal_uses_active_outgoing_knows_of_co_located_peers` (`:263`, `0.6` for kael, `0.0` for barris/marta/in-transit actor, in-transit trusted peer excluded). Baseline integration fails `KeyError: 'trusted_company'`. |
| A5 / D91-T5 / D91-D6 manifest + recorded pair | **PASS** | Manifest pair independently regenerated with `tools/prompt_manifest.py manifest --fixture world/demo_v1.json --s2` on the audited worktree and on a clean extraction of `c3712c7`: both outputs are **semantically identical** to `benchmarks/results/external/ab-d91-manifests/new.json` and `base.json` (`new.json equal: True`, `base.json equal: True`). Independent `prompt_manifest.py eligibility --activation-count 0` reproduces `verdict: pair_required`, `pair_required: true`, `reasons: ["manifest_hash_changed","no_prior_activation"]`, the 10 changed hashes (`behaviour_sha256`, six `mock_context_sha256`, `s2_contract_hint_sha256`, `s2_system_prompt_sha256`, `system_prompt_sha256`), and both manifest SHAs. Pair artifacts at `benchmarks/results/external/d91-pair/{base,post}/` (`summary.json`, `trace.jsonl` 80 lines each, `knows.json`, post `locations.json`): base `commit=c3712c7…`, post `commit=9fdd67a…`, both `dirty=false`, `reset_verified=true`, `incomplete=false`, `budget_ok=true`, `ticks 80/80`, `seed 42`, `scenario scale-20-42`, `batch_size 16`, `system2_every 5`, `pause_s 0.0`, `workers 1`, `database neo4j`, resolved model `{id: deepseek-flash, name: DeepSeek-V4.1-Flash, owned_by: deepseek}`. Post code commit `9fdd67a` is the feature-complete code; later branch commits are tests/evidence/artifacts only. Actual tokens **3,605,494 / 3,871,248** disclosed under the reconciled D79/D80 `--budget-tokens 12000000` cap (seed 43 not run; not required by the reconciled line on `main` @ `38e0c17`). Recomputed metrics: distinct S2 reflecting agents **1 → 13**, summary cuts **0/0**, `KNOWS` **22 → 157** (out-of-chain **3 → 138**), `SPEAK_TO` **308 → 356**, `PAY_GOLD` **0 → 0**, `E_DISTRUST` **0 → 0**, degraded **9 (1.83 %) → 4 (0.72 %)**, closures verified **41/54 (0.7593) → 41/51 (0.8039)**, activation **55 → 65 ticks at cap 8**. Negatives are recorded as results in `AUDIT_ANSWERS.md` A5 (payment/distrust zero in sample; lexical answerhood/name match/opener reuse slightly worse; single seed/provider/world). |
| A6 / D91-T6 / D91-D7 green gates + re-stamp | **PASS** | All run from this worktree. `make audit` → **`audit: 0 fail, 0 warn, 12 info`** (rc=0), with both bench INFO rows stamped `9fdd67a978c8a10f85fc4e6cbc45df5454712298` and benchmark-neutral cleanup since (tests/imports/deletions). `make lint` → `All checks passed!` / `335 files already formatted` (rc=0). `make typecheck` → `Success: no issues found in 116 source files` + `2 source files` (rc=0). `make test-prompts` → `PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)` (rc=0). Clean-env direct run: `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -rs` → **2099 passed, 1 skipped in 18.45s** (the skip is the named environment loopback-bind skip `tests/unit/test_d87_demo_bridge.py:729`); `env -u … make test-fast` → rc=0. `make coverage-ratchet` → **5/5 modules PASS**, total **94.18 %** ≥ 60 % (budget 100.0, serializer 99.537, writer 100.0, gatekeeper 84.756→89.943, validators 85.425→85.603). Integration: **212 passed in 44.53s** and concurrency **6 passed in 4.93s** against local Neo4j `bolt://localhost:7688` via a temporary `/tmp/audit-d91-shim` `Neo4jContainer` shim (sandbox denies testcontainers Reaper host-port connect with `PermissionError: [Errno 1]`, the same environment-only constraint recorded by the implementer; no repo file changed). Golden trace/D54/D64 integration pins green inside the 212. Mock re-stamp record (old `f2abae18…` → `9fdd67a978…`) and non-stamp metric changes (`context_tokens_mean`, 10 activation rows `context_tokens_max`, mock `society.trust_graph.edges 2→3`, `commit`/`wall_s`) are disclosed in A6. |
| A7 / scope proof | **PASS** | `git diff --name-only main...HEAD` = 45 files. Code/tests/tooling/harness: `src/socius_engine/**` (14 files), `tests/**` (15 files), `tools/prompt_manifest.py` (4 lines), `benchmarks/harness/ab_external.py` (additive S2 rows, disclosed at `:99,522-541,997`), `benchmarks/results/**` (re-stamped summaries + new `ab-d91-manifests/` and `d91-pair/` artifacts), `docs/engineering/AUDIT_ANSWERS.md`. Forbidden-path diff vs `main` (`examples`, `world`, `scenarios`, `migrations`, `README.md`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `AUDIT_REPORT.md`, `automation`, `Makefile`, `pyproject.toml`, `uv.lock`, `docs/thesis`, `.github`) is empty. `bash automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)` (rc=0). `git diff --check` on code/test/tooling diff (excluding re-stamped CRLF CSVs) rc=0. `ImplementerWrite: benchmarks/results` respected; no new dependency; no `examples/`/fixture/world change. |
| A8 / housekeeping candidates | **PASS** | `AUDIT_ANSWERS.md` A8 confines the `System2Proposal.agent_id` optional-observability gap, `T9_idle.cypher` reflection-kind ambiguity, the D91-D6 budget-line wording and the harness edge-list convenience to architect housekeeping-fold candidates only; none was implemented in-gate. `TECH_DEBT.md` is untouched. |

## Findings (non-blocking; recorded for the architect)

1. **D91-D1 write-list vs explicit requirement (contract note, no scope violation).**
   D91-D1's enumerated write paths list `src/socius_engine/**`, `tests/**`,
   `benchmarks/results/external/**` and `docs/engineering/AUDIT_ANSWERS.md`, omitting both
   `tools/prompt_manifest.py` and the non-`external` mock re-stamp files under
   `benchmarks/results/`. However D91-D5.4 explicitly requires recording the new activation
   knob in the D72 manifest payload, D91-D6 requires the manifest classification, and D91-D7
   requires the mock re-stamp (`ImplementerWrite: benchmarks/results`). The implementer touched
   exactly those required files (4 lines in `tools/prompt_manifest.py` plus the declared
   result artefacts) and nothing else; this is a contract text mismatch, not an unauthorized
   scope change.
2. **`last_committed` retains pre-existing `redact()` on observability.**
   The graph Event stores `bound_s2_summary(proposal.summary)` while `last_committed` stores
   `redact(bound_s2_summary(proposal.summary))` (`synthesizer.py:505-508`). They are identical
   for normal summaries (verified by the 900-char and short-summary tests), and the retained
   filter preserves the existing X2 security contract pinned by
   `tests/unit/test_synthesizer.py:352-355`; only a credential-shaped summary would differ.
   No change requested for this gate.
3. **Sandbox-only testcontainers limitation.** Integration/concurrency could not use the
   testcontainers Reaper in this role sandbox (`PermissionError` connecting to its host-mapped
   port). The same suites were run against the existing local Neo4j test container through an
   out-of-repo `/tmp` shim, with **212 integration + 6 concurrency passed**; this is an
   environment constraint already disclosed in the handoff, not a code finding.
4. **Recorded-pair negatives and housekeeping candidates.** `PAY_GOLD`/`E_DISTRUST` fired
   **0** times in the recorded sample (negative result; proof is deterministic unit/Neo4j
   tests), several dialogue metrics moved slightly worse in the single seed, and seed 43 was
   not run per the reconciled budget line. The A8 items remain for the architect's
   housekeeping fold.

## Blockers
None.

## Required remediation for this gate
None. Ready for merge after the human merge approval is recorded. This gate touches `src/`, so
per D84-D1 a full cleaner → auditor cleanup gate follows the merge (not cleanup-skip); the
README milestone/status row stays architect-owned at housekeeping.

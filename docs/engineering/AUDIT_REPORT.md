# AUDIT_REPORT

Gate: D55
Commit: a4158f4f9f0cf1ae1b9c72e8186e8cbd77ace293
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 113 — independent feature audit of **D55** (interactive driver profile: host-paced ticks,
> latency probe, median/p95 tick metric, session save/rewind; integration roadmap #3).
> Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D55`, `Lifecycle: feature`,
> `Worktree: .worktrees/d55-interactive-profile`, `Branch: feature/d55-interactive-profile`),
> resolved with `automation/workflow/gate-root.sh --status`. All evidence was read from the recorded
> worktree, not from `main`'s older `AUDIT_REPORT.md`/`AUDIT_ANSWERS.md`. `TASKS.md` records no
> waiver for this gate.
>
> Audited branch tip `a4158f4f9f0cf1ae1b9c72e8186e8cbd77ace293` (implementation commit
> `3902983d2bbc60423aed4c1ca5289daff2998c04` + evidence commit `a4158f4`). `main` is `96c5e57`
> (gate setup after cleanup-D54 `399b8ce`) and is an ancestor of HEAD. Read-only audit: only this
> report was written and committed; no source, tests, benchmarks, world, automation, tools, Makefile,
> DOCX, README, TASKS, BACKLOG, TECH_DEBT, CLEANUP_ANSWERS or AUDIT_ANSWERS was edited; nothing was
> merged or pushed.

---

## Verdict
PASS

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d55-interactive-profile` (matches `TASKS.md`) |
| Branch | `feature/d55-interactive-profile` (matches `TASKS.md`) |
| Audited HEAD | `a4158f4f9f0cf1ae1b9c72e8186e8cbd77ace293` |
| Implementation commit | `3902983d2bbc60423aed4c1ca5289daff2998c04` |
| `main` | `96c5e57c2a5c2db6ce05d663cc948bee8cebad1b`; `git diff main...HEAD` non-empty, main is ancestor |
| Worktree state | clean (`git status --short` empty) before and after audit commands |

```text
$ automation/workflow/gate-root.sh --status
Gate: D55
Lifecycle: feature
Branch: feature/d55-interactive-profile
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d55-interactive-profile
HEAD: a4158f4
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d55-interactive-profile (write AUDIT_ANSWERS/AUDIT_REPORT/CLEANUP_ANSWERS/TECH_DEBT here)
```

Branch diff `git diff --name-status main...HEAD` (24 files, 7185 insertions, 366 deletions) touches
only the gate's areas: `src/socius_engine/api/{__init__,engine,session}.py`,
`src/socius_engine/orchestrator/{executor,synthesizer,tick_engine,turn}.py`,
`src/socius_engine/config/settings.py`, `.env.example`, `benchmarks/harness/{metrics,latency_probe}.py`,
`benchmarks/results/**` (D55 manifest pair/eligibility, latency probe summary, re-stamped mock
summaries), `tests/unit/test_d55_{interactive_profile,latency_metrics}.py`,
`tests/integration/test_d55_interactive_profile.py`, `docs/engineering/API.md` and
`docs/engineering/AUDIT_ANSWERS.md`. `bash automation/workflow/check-role-scope.sh implementer main`
→ `check-role-scope: OK (implementer, base=main)`. `src/socius_engine/config/settings.py` and
`.env.example` are the explicit D2 "API + settings" companions required by the contract and by the
existing `test_env_example_completeness_matches_settings` packaging test.

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| **Contract / worktree resolution** | PASS | `gate-root.sh --status`: `Gate: D55`, `Lifecycle: feature`, recorded worktree, `Contains main: yes`, `Clean: yes`. Audited HEAD `a4158f4`, implementation `3902983`, `main` `96c5e57`. No waiver, no `Worktree: none`, no `Lifecycle: merged`. |
| **D55-T1 / A1 host-paced driver + D54 ingress** | PASS | `submit_external_event` at `src/socius_engine/api/engine.py:331`, `step()` at `:390`, `run_tick` host pass-through/rollback at `:394-430`; D54 ingress via `TickEngine.run_tick` `host_external`/`replay` guards and live drain + host rows appended in `src/socius_engine/orchestrator/tick_engine.py:333-343,360-391`, `_ingest_external_rows`/`_external_row` at `:739-818` (`deterministic_uuid(session_id, tick, ordinal, canonical_payload)`, tick-derived `occurred_at`, digest-excluded). Tests: `tests/unit/test_d55_interactive_profile.py:426` (`test_host_external_event_is_recorded_through_d54_ingress_and_replayed`), `:492`, `:613`; `tests/integration/test_d55_interactive_profile.py:125` (`test_host_paced_api_step_submit_external_event_and_interactive_profile` asserts deterministic id, `occurred_at == EXTERNAL_EVENT_EPOCH + 0s`, payload reaches the tick prompt, `step`/`run(2)` progression, per-tick commands/world commands and trace JSON). All pass in the suites below. |
| **D55-T1 / A2 interactive profile (repair cap 1 + S2 off barrier)** | PASS | `Settings.interactive = False` / `interactive_system2_every = None` at `src/socius_engine/config/settings.py:72-78`; `INTERACTIVE_MAX_ATTEMPTS = 2` vs `MAX_ATTEMPTS = 3` at `src/socius_engine/orchestrator/turn.py:73-76`; validation at `tick_engine.py:235-243`; `_system2_runs_on_tick` at `:292-298`; barrier gated at `:355-358`; spawn gated at `:671-681`; `create_engine` wiring at `api/engine.py:829-834,854,869`. Tests: `tests/unit/test_d55_interactive_profile.py:200,310,324,372` (`test_interactive_profile_constants_and_settings_defaults`, `test_interactive_repair_cap_1_succeeds_on_second_attempt` — 2 calls, `REPAIR ATTEMPT 2/2`, `test_interactive_repair_cap_1_gives_up_where_default_would_repair` — default succeeds at attempt 3 while interactive degrades at attempt 2 with 3rd response never requested, `test_interactive_default_skips_s2_barrier_and_throttle_runs_every_n` — non-interactive 1/1, interactive default 0/0 over 3 ticks, throttle=2 spawns `[0,2]`); `tests/integration/test_d55_interactive_profile.py:222` (`test_non_interactive_default_profile_keeps_identical_mock_digests`). |
| **D55-T2 / A3 median/p95 tick metric** | PASS | `tick_duration_ms_p50`/`tick_duration_ms_p95` added beside unchanged mean/max at `benchmarks/harness/metrics.py:2285-2294` (same nearest-index `_percentile` as TTFT). Probe per-run `metrics` and explicit `tick_duration_ms` block carry p50/p95 (+p99) at `benchmarks/harness/latency_probe.py:143-157,486-505`. Tests: `tests/unit/test_d55_latency_metrics.py:48` (durations `[111,222,333,444]` → p50 333, p95 444, mean 277.5, max 444, TTFT keys unchanged), `:74` (empty → 0). |
| **D55-T3 / A4 session save/rewind** | PASS | Bundle model/writer/reader in `src/socius_engine/api/session.py:81-350` (`manifest.json` with `bundle_version=1`, canonical `fixture_sha256`, `seed`, `session_id`, profile snapshot, `prompt_manifest_sha256`, `last_tick`, per-tick `tick_digests`, `planner_fixture_refs`; `trace.jsonl`, `decisions.jsonl`, `external_events.jsonl`). `save_session` at `api/engine.py:436-496`; `rewind` at `:498-657` validates fixture/seed/session/profile/prompt/tick-bounds, trace+manifest digest coverage, `recorded_digest == deterministic_digest() == manifest` and per-tick decisions/external coverage **before any reset**; resets world via admin connection, reopens trace, resets adapter/component state, replays `0..tick` with `replay=True` (adapter-free: drain, `apply_actions` and `on_tick_end` skipped at `tick_engine.py:368-380,603-641`; daily fixture refs replay branch at `:1474-1510`) and verifies each replayed digest. Tests: unit `:670` (bundle roundtrip/fields), `:733` (fixture/prompt fingerprint stability/sensitivity), `:753` (tampered manifest/trace and incompatible metadata refused before any reset), `:529` (replay never calls adapter and matches live digest); integration `:261` (`test_save_session_rewind_roundtrip_is_adapter_free_and_verifies_digest_chain`: 5 live ticks with host+adapter ingress, `save_session`, `rewind(2)` leaves `adapter.calls == {}`, replayed digest chain equals `original_digests[:3]`, next live `step()` reproduces `original_digests[3]` and resumes adapter calls, tampered manifest/trace digests raise `SessionIntegrityError` with no extra adapter calls). |
| **D55-T4 / A5 latency probe (recorded provider evidence)** | PASS | Probe harness `benchmarks/harness/latency_probe.py` (1 actor `marta`, 20 ticks × seeds 42,43 × configs `s2_off,s2_on`, `--capture-rejections`, declared budget 600,000 tokens); committed summary `benchmarks/results/external/d55-latency-probe/summary.json` tracked (probe raw traces are gitignored per `.gitignore:43`, as disclosed), SHA-256 `12e47647…`, `commit=3902983d…`, `dirty=false`, all runs `reset_verified=true`, model resolved `DeepSeek-V4.1-Flash`. Verified from the artefact: 4/4 runs, 20 ticks each, 80 total; `s2_off/42` p50 4088/p95 10697/p99 18844, calls 19/attempts 20, 105,475 tokens; `s2_off/43` 5495/8932/14057, calls 22/22, 128,559; `s2_on/42` 4453/10918/19366, calls 20/20, 109,239; `s2_on/43` 5053/10212/27749, calls 24/25, 133,057; aggregate `calls=85`, `attempts=87`, `total_tokens=476,330 <= 600,000`, `budget_ok=true`, `incomplete=false`, `tokens_reported=true`. Decision recomputed independently from raw `durations_ms`: pooled nearest-index p95 `s2_off=10697`, `s2_on=10918` (+2.07%), per-seed +2.07% (42) and +14.33% (43), both `within_15_percent=true` → interactive default stays `s2_off` per D55-D2. Disclosure is honest: S2 activation was negative in this sample (2 calls per `s2_on` run, 4 rejected, 0 committed), active turns 73/80, 4 degraded turns, single provider/two seeds, earlier aborted invocations disclosed (`AUDIT_ANSWERS.md` A7). |
| **D55-T5 / A6 manifest pair + mock re-stamp** | PASS | `benchmarks/results/external/ab-d55-manifests/base.json` and `new.json` are byte-identical (`cmp` → `IDENTICAL`), both SHA-256 `4cac7b21e525c33e6b9266d4ef64735b85c34997850fc6b495910cae4da72222`; `eligibility.json` SHA-256 `19f1ada3…` records `verdict: "mock_restamp"`, `pair_required: false`, `reasons: []`, `hashes_equal: true`, `changed_hashes: []`, `digest_changed: false`, `dispatch_changed: false`, `activation_count: 1`. Mock re-stamp committed at implementation `3902983`: `benchmarks/results/summary.csv` 30 rows and `benchmarks/results/ablations/summary.csv` 40 rows, all `commit=3902983d…`, all `dirty=False`; independent key-matched comparison against `main`'s CSVs shows zero changed columns other than `commit`/`wall_s` (no behavioural field moved). |
| **A7 honest reading** | PASS | The probe summary and `AUDIT_ANSWERS.md` A7 state both what is shown (host-paced 1-actor interactive tick p50 ≈ 4.1–5.5 s, p95 ≈ 8.9–10.9 s, 476,330/600,000 tokens) and what is not: negative S2 activation (0 committed S2 writes), seed-43 +14.33% near the 15% edge, 73/80 active turns due to D49 in-transit isolation, single provider/two seeds (not a distribution), 4 degraded turns, aborted earlier invocations, and save/rewind proven on the mock path rather than a live provider session. Claimed numbers match the committed summary exactly. |
| **A8 no regression** | PASS | Commands run from the worktree: `ruff check .` → `All checks passed!`; `ruff format --check .` → `252 files already formatted`; `mypy --strict src/socius_engine` → `Success: no issues found in 92 source files`; `pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` → `1222 passed in 4.63s`; `pytest tests/integration` (shimmed loopback Neo4j `bolt://127.0.0.1:7688`, `NEO4J_DATABASE=neo4j`) → `171 passed` plus the single packaging test `test_wheel_and_sdist_contents_and_clean_venv_quickstart`, which needs the shared offline uv cache for `hatchling` and passes there (`1 passed in 4.10s`) → **172 passed** total; `pytest tests/concurrency` → `6 passed in 3.45s`; `make audit` → `audit: 0 fail, 1 warn, 9 info` (single WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped 3902983d…; only docs/artefacts changed since`). |
| **A9 scope boundary** | PASS | Changed paths are the D55 areas listed in `Tree audited`; no `TASKS.md`/`BACKLOG.md`/`AUDIT_REPORT.md`/`TECH_DEBT.md`/`README.md`/thesis/DOCX/`world/**`/`src/socius_engine/testing/**`/automation/CI/Makefile edit in the diff. No D56+ item (no scale mode, clock granularity, multi-client/participant, geometry/UI/wire protocol/second provider), no binary graph format, no retention/pruning. `check-role-scope.sh implementer main` → OK. |
| **A10 digest / back-compat** | PASS | No `TickReport` field or `deterministic_digest()` exclusion changed in `src/socius_engine/domain/decision.py` (not in the diff); the pinned D54 digest test `tests/unit/test_d54_recorded_ingress.py::test_existing_tick_digest_is_unchanged` remains green inside `1222 passed`, and `tests/integration/test_d53_api_parity.py` remains green inside the 172 integration passes. Defaults are unchanged (`Settings.interactive=False`, `TurnRunner` `MAX_ATTEMPTS=3`, `TickEngine` non-interactive); the manifest pair is identical (A6). The only additive metric keys are `tick_duration_ms_p50`/`_p95`; existing mean/max and TTFT keys are preserved. |

## Blockers

None.

## Required remediation for this gate

None. `Ready for merge: yes` — the architect may request approval to merge D55
(`feature/d55-interactive-profile`, audited tip `a4158f4`). This report does not merge or push
anything.

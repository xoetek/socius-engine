# AUDIT_ANSWERS

Gate: D55
Round: D55-R1
Status: READY_FOR_AUDIT

Worktree: `.worktrees/d55-interactive-profile`
Branch: `feature/d55-interactive-profile`
Implementation commit: `3902983d2bbc60423aed4c1ca5289daff2998c04` (`D55: interactive driver profile, host-paced API, tick p50/p95 and session save/rewind`)
Branch base / `main` before final runs: `96c5e57c2a5c2db6ce05d663cc948bee8cebad1b`; `git merge main` -> `Already up to date.`
Evidence/results commit: the branch tip containing this file, the D55 manifest pair/eligibility, the committed probe summary and the re-stamped mock summaries

Subagents used (routing table, `agentScope="both"`, `confirmProjectAgents=false`):
- **impl-bench** — `benchmarks/harness/metrics.py` (`tick_duration_ms_p50`/`_p95`), new `benchmarks/harness/latency_probe.py` and `tests/unit/test_d55_latency_metrics.py` (probe pure decision/budget helpers). The provider probe itself was run by the lead in the parent session.
- **impl-orchestrator** — `src/socius_engine/orchestrator/{turn,tick_engine,executor,synthesizer}.py`, `src/socius_engine/api/{engine,session,__init__}.py`, `src/socius_engine/config/settings.py`, `.env.example` and the D55 section of `docs/engineering/API.md`.
The lead wrote all D55 unit/integration tests, reviewed the diff, generated the manifest pair/eligibility, ran the recorded provider probe, re-stamped the mock summaries, ran all suites/lint/mypy/audit and wrote this evidence file. No built-in `worker` or `tester` was used.

Environment notes:
- The worktree `.env` sets `NEO4J_DATABASE=socius_d55_interactive_profile`, but Neo4j 5.26 Community rejects `CREATE DATABASE` (`Neo.ClientError.Statement.UnsupportedAdministrationCommand`) and only exposes `neo4j`/`system`; the probe and mock re-stamp commands were therefore run with `NEO4J_DATABASE=neo4j` (an environment override only; no `.env` edit).
- Integration/concurrency used the environment-only `/private/tmp/d70-shim` pointing at `bolt://127.0.0.1:7688` and were run **sequentially** after resetting that database (they share one shimmed Neo4j database; the sandbox cannot start containers). The wheel/quickstart test ran with `UV_CACHE_DIR=/Users/marcinnisio/Repos/socius-engine/.runtime/cache` (it copies the non-writable shared cache offline so `hatchling` is available); all other commands used the worktree `.venv/.cache/uv`.
- Worktree `make audit` reports the documented TD-010 DOCX checkout-mtime `WARN` and no link `FAIL`s (`audit: 0 fail, 1 warn, 7 info`). No finding is treated from the checkout WARN.

---

## A1 — Host-paced driver (`submit_external_event` via D54 ingress, `step`/`run`, per-tick reports/commands)

**Claim.** `SociusEngine.step()` runs exactly one tick at `next_tick` and returns/reports that tick's `TickReport` + dispatched commands; "pause" is simply not calling `step()`. `SociusEngine.submit_external_event(...)` accepts a mapping or `summary=` keyword, normalises it to the D54 adapter-row shape and queues it for the next live tick. In `TickEngine.run_tick` host rows are appended **after** adapter-drained rows and go through the **same** D54 recorded-ingress path (`_ingest_external_rows`/`_external_row`): deterministic `event_id = deterministic_uuid(session_id, tick, ordinal, canonical_payload)`, tick-derived `occurred_at`, bounded/redacted payload and digest exclusion. `recorded_external` replay plus pending host events, and `replay=True` plus `host_external`, are explicitly refused. `reports`/`commands`/`world_commands` accumulate per tick as before; the D53 API/CLI digest parity and D54 ingress tests stay green.

**Where.** `src/socius_engine/api/engine.py:331` (`submit_external_event`), `:390` (`step`), `:394-430` (`run_tick` pending host rows pass-through/rollback), `src/socius_engine/orchestrator/tick_engine.py:333-343` (`host_external`/`replay` guards), `:360-391` (live drain + host rows appended; replay never drains), `:586-587` (per-tick captured decisions). Tests: `tests/unit/test_d55_interactive_profile.py:426` (`test_host_external_event_is_recorded_through_d54_ingress_and_replayed`), `:492` (`test_host_external_event_and_recorded_external_are_mutually_exclusive`), `:613` (`test_api_step_and_submit_external_event_record_ingress_without_replay`); `tests/integration/test_d55_interactive_profile.py:125` (`test_host_paced_api_step_submit_external_event_and_interactive_profile`, asserts the submitted sentence reaches the tick prompt, the recorded id recomputes from the canonical payload, `step()`/`run(2)` tick progression, per-tick commands/world commands, and trace JSON).

**Command + output.** In the final unit suite (see A8): `tests/unit/test_d55_interactive_profile.py` 10 tests pass, `tests/integration/test_d55_interactive_profile.py` 3 tests pass. The integration test asserts `occurred_at == EXTERNAL_EVENT_EPOCH + timedelta(seconds=0)`, UUID v4, deterministic id from `deterministic_uuid(session_id, "0", "0", canonical)`, and that the prompt contains `"Sekretny sygnał od gospoda"` on the tick the host input was submitted.

---

## A2 — Interactive profile (repair cap 1 + S2 off the interactive barrier by default; non-interactive unchanged)

**Claim.** `interactive=True` is explicit and default-off in both the API (`create_engine(..., interactive=...)`, `None` inherits `Settings.interactive`) and settings (`Settings.interactive = False`, `interactive_system2_every = None`). The interactive profile sets `TurnRunner.max_attempts = INTERACTIVE_MAX_ATTEMPTS = 2` (1 initial + 1 repair, vs the unchanged default `MAX_ATTEMPTS = 3`) and configures the interactive S2 policy: S2 barrier commit and S2 spawn are skipped on every interactive tick by default (`interactive_system2_every is None`); an explicit throttle `interactive_system2_every=N` runs S2 only on `tick_id % N == 0`. Non-interactive behaviour, repair prompt text (the default 3-arg `_repair_instruction` call is byte-identical), report fields and digest are unchanged.

**Where.** `src/socius_engine/config/settings.py:55-78`; `src/socius_engine/orchestrator/turn.py:76` (`INTERACTIVE_MAX_ATTEMPTS = 2`), `:499-510` (`_repair_instruction` default arg), `:570-576` (`TurnRunner.max_attempts` validation), `:1078-1080` (attempt loop uses `self.max_attempts`), `:1360-1372` (default 3-arg repair call kept); `src/socius_engine/orchestrator/tick_engine.py:235-243` (interactive/throttle validation), `:292-298` (`_system2_runs_on_tick`), `:355-358` (barrier gated), `:671-681` (spawn gated); `src/socius_engine/api/engine.py:829-834` (resolve interactive/throttle), `:854` (`max_attempts`), `:869` (TickEngine); `.env.example:38-40`. Tests: `tests/unit/test_d55_interactive_profile.py:200` (`test_interactive_profile_constants_and_settings_defaults`), `:310` (`test_interactive_repair_cap_1_succeeds_on_second_attempt`), `:324` (`test_interactive_repair_cap_1_gives_up_where_default_would_repair`), `:372` (`test_interactive_default_skips_s2_barrier_and_throttle_runs_every_n`); `tests/integration/test_d55_interactive_profile.py:222` (`test_non_interactive_default_profile_keeps_identical_mock_digests`).

**Command + output.** Structurally verified by the unit/integration suite in A8: the synthetic failing-then-succeeding turn succeeds at `attempts == 2` with `"REPAIR ATTEMPT 2/2"` under interactive and degrades after exactly 2 inference calls where the default runner succeeds at attempt 3 with `"REPAIR ATTEMPT 2/3"`. The S2 test asserts default interactive runs 0 barrier commits / 0 spawns over 3 ticks, non-interactive runs 1/1 on tick 0, and throttle=2 spawns on ticks `[0, 2]`. Existing `tests/unit/test_d54_recorded_ingress.py:363` (`test_existing_tick_digest_is_unchanged`) remains green with the pinned digest `503b6fdce56f89fd5b32e409b4d70b9f461bb012f05c5d2b5d3e41b78271e6e3`; the integration test shows default-off and interactive mock digest chains are identical over 3 ticks.

---

## A3 — Median/p95 tick metric

**Claim.** `metrics_from_reports` now reports `tick_duration_ms_p50` and `tick_duration_ms_p95` (nearest-index `_percentile`, same rule as TTFT) beside the preserved `tick_duration_ms_mean`/`tick_duration_ms_max`; empty reports yield 0. The latency probe's per-run `metrics` block carries both and its explicit `tick_duration_ms` block reports p50/p95/p99 (plus mean/max/min/raw durations).

**Where.** `benchmarks/harness/metrics.py:2285-2294` (`tick_duration_ms_p50`/`_p95`); `benchmarks/harness/latency_probe.py:143-157` (`_tick_duration_block`), `:486-505` (run summary with `metrics` + `tick_duration_ms`), `:210-289` (`decide_s2_threshold`); `benchmarks/results/external/d55-latency-probe/summary.json` (per-run `metrics.tick_duration_ms_p50`/`_p95` + `tick_duration_ms.p50/p95/p99`). Tests: `tests/unit/test_d55_latency_metrics.py:48` (`test_metrics_from_reports_adds_tick_duration_p50_p95_and_keeps_mean_max`), `:74` (`test_metrics_from_reports_empty_reports_yield_zero_percentiles`), `:111`/`:143`/`:164` (decision math and probe summary budget guard).

**Command + output.** Covered by `1222 passed` in A8 and the probe summary below; the metrics test uses durations `[111, 222, 333, 444]` and asserts `p50 == 333`, `p95 == 444`, mean `277.5`, max `444`, TTFT keys unchanged, and empty reports all 0. Historical provider summaries are not retroactively edited (no re-run is authorised or needed); every summary block produced by `metrics_from_reports` (the probe now) includes the new fields.

---

## A4 — Save/rewind contract (bundle contents, reset + recorded replay, digest chain verified, adapter not called, round-trip equality)

**Claim.** `await engine.save_session(directory)` writes a plain portable JSON/JSONL bundle (no binary graph format, no retention/pruning):
- `manifest.json` — `bundle_version=1`, canonical `fixture_sha256`, `seed`, `session_id`, `profile` (`interactive`, `interactive_system2_every`, `batch_size`, `depth`, `system2_enabled`, `system2_every`, `max_context_tokens`, `capture_rejections`), `prompt_manifest_sha256` (package-contained deterministic fingerprint of S1/S2 prompts, schemas, structured hints, repeat hint and repair instruction), `last_tick`, per-tick `tick_digests` and `planner_fixture_refs`;
- `trace.jsonl` — every saved `TickReport`;
- `decisions.jsonl` — per-tick recorded `AgentDecision`s plus degraded reports;
- `external_events.jsonl` — per-tick recorded external ingress (adapter + host).

`await engine.rewind(tick, session_dir=None)` validates **before any reset**: fixture hash, seed, session id, profile snapshot, prompt fingerprint, `tick <= last_tick`, contiguous trace and manifest digest coverage, and `report.recorded_digest == report.deterministic_digest() == manifest` for every saved tick; missing decisions/external tick coverage is refused. Tampered manifest or trace digests raise `SessionIntegrityError` and mismatches raise `SessionError` before the world is touched. It then resets the Neo4j world through the admin connection (`reset_world` + migrations + role provisioning + `load_fixture`), truncates/reopens the live trace, resets engine state (`_RecordingAdapter`, monotonic adapter tick guard attribute only, `TickEngine.reset_for_replay`, `TurnRunner`/`Executor`/`MemorySynthesizer` replay resets), clears reports/commands and replays ticks `0..tick` with `replay=True`, `recorded_decisions`, `recorded_external` and saved degraded reports — **no adapter method is called** — verifying each replayed digest against the manifest. The target `TickReport` is returned, `next_tick == tick+1`, and the host can continue with `step()`; the resumed live step reproduces the original next tick digest.

**Where.** `src/socius_engine/api/session.py:73-77` (`SessionError`/`SessionIntegrityError`), `:81-126` (manifest/digest/decisions/external models), `:148-170` (`fixture_sha256`), `:173-212` (`prompt_manifest_sha256`), `:217-303` (`write_session_bundle`), `:306-350` (`read_session_bundle`); `src/socius_engine/api/engine.py:436-496` (`_profile_snapshot`/`save_session`), `:498-657` (`rewind`: validation `:520-565`, admin reset `:568-582`, trace reset `:584-596`, adapter/component resets `:598-621`, replay loop `:623-656`); `src/socius_engine/orchestrator/tick_engine.py:288-322` (replay override/reset), `:425-436` and `:547-558` and `:568-585` (recorded/degraded replay branches), `:603-641` (adapter-free dispatch), `:1474-1510` (planner fixture refs without adapter in replay); `src/socius_engine/orchestrator/turn.py:597-600`, `executor.py:44-46`, `synthesizer.py:182-207` (`reset_for_replay`). Tests: `tests/unit/test_d55_interactive_profile.py:670` (`test_session_bundle_roundtrip_and_manifest_fields`), `:733` (`test_fixture_and_prompt_manifest_fingerprints_are_stable_and_sensitive`), `:753` (`test_save_session_and_rewind_refuse_tampered_bundle_before_world_reset`), `:529` (`test_replay_mode_never_calls_the_adapter_and_matches_live_digest`); `tests/integration/test_d55_interactive_profile.py:261` (`test_save_session_rewind_roundtrip_is_adapter_free_and_verifies_digest_chain`).

**Command + output.** Integration test (A8): 5 batched live ticks (ticks 0..4, host + adapter ingress), `save_session` bundle has 5 lines in each of trace/decisions/external, `rewind(2)` leaves `Counter` adapter calls empty (`adapter.calls == {}`), `rewind_report.deterministic_digest() == original_digests[2]`, reports digest chain equals `original_digests[:3]`, next live `step()` reproduces `original_digests[3]` and calls the adapter again; a tampered `manifest.tick_digests[1]` and a tampered `trace.jsonl` `recorded_digest` both raise `SessionIntegrityError` with no additional adapter calls. Unit test asserts bundle round-trip, malformed-JSON `SessionIntegrityError`, missing-bundle `SessionError`, fixture/prompt hash stability/sensitivity and tampered-bundle/mismatch refusals before any world reset.

---

## A5 — Single-actor latency probe (command, budget used, per-config p50/p95/p99, calls/tokens, S2 decision, caveat)

**Claim.** The D55-T4 probe harness (`benchmarks/harness/latency_probe.py`) ran a clean, recorded 80-tick single-actor probe on `deepseek-flash`: 20 ticks per config × seeds **42,43** × configs **s2_off,s2_on** = 80 ticks, `--capture-rejections`, interactive profile enabled (repair cap 1, `max_attempts=2`), one actor `marta`, one host event submitted per tick through the D54 ingress so the actor is triggered each tick, `s2_on` config = S2 enabled at `every_n_ticks=10` with the interactive barrier enabled every tick (`interactive_system2_every=1`). Declared budget ≤ **600,000** tokens; used **476,330** tokens (`budget_ok: true`, `incomplete: false`). Summary committed at `benchmarks/results/external/d55-latency-probe/summary.json` (SHA-256 `12e47647b1f66bb3b2fd7ec89986ae98d80b7239d5f532b1f48d7bb1a96cfab4`, commit `3902983d...`, `dirty: false`, model resolved `DeepSeek-V4.1-Flash`). Per-run latencies (ms) and usage:

| config | seed | ticks | turns | degraded | calls | attempts | total tokens | p50 | p95 | p99 |
|---|---|---|---|---|---|---|---|---|---|---|
| s2_off | 42 | 20 | 18 | 0 | 19 | 20 | 105,475 | 4,088 | 10,697 | 18,844 |
| s2_off | 43 | 20 | 19 | 2 | 22 | 22 | 128,559 | 5,495 | 8,932 | 14,057 |
| s2_on | 42 | 20 | 17 | 0 | 20 | 20 | 109,239 | 4,453 | 10,918 | 19,366 |
| s2_on | 43 | 20 | 19 | 2 | 24 | 25 | 133,057 | 5,053 | 10,212 | 27,749 |

Aggregate usage: `calls=85`, `attempts=87`, `prompt_tokens=410,037`, `completion_tokens=66,293`, `total_tokens=476,330`, `tokens_reported=true`, `wall_s=611.72`. Per-run `metrics` blocks carry `tick_duration_ms_p50`/`_p95` matching the explicit p50/p95 values above. **S2 decision outcome:** pooled p95 `s2_off=10,697` vs `s2_on=10,918` (delta `+2.07%`); per-seed deltas `+2.07%` (42) and `+14.33%` (43) — both **within 15%** (`within_15_percent: true`), so per the adopted D55-D2 policy the interactive default **stays S2-off** for cost/simplicity; the recorded number states the margin. Two earlier probe invocations were discarded (one raw provider `ssl.SSLError`, one environment stall/timeout before completion); the committed summary is the single clean `rc=0` run at `3902983`.

**Where / command.** `benchmarks/harness/latency_probe.py:90-126` (fixed actor/config/profile descriptors), `:210-289` (decision rule), `:293-367` (probe summary/budget guard), `:402-538` (`_run_one`), `:553-588` (`_run`);
```
$ NEO4J_DATABASE=neo4j UV_CACHE_DIR=$PWD/.venv/.cache/uv uv run python -u benchmarks/harness/latency_probe.py \
    --ticks 20 --seeds 42,43 --configs s2_off,s2_on --capture-rejections \
    --out benchmarks/results/external/d55-latency-probe
rc=0
s2_off_pooled_p95_ms = 10697, s2_on_pooled_p95_ms = 10918, p95_delta_ratio = 0.0207, within_15_percent = true
```
The probe summary is the recorded provider evidence for D55 (not a base/treatment pair; the prompt manifest did not move — see A6).

---

## A6 — Manifest pair + eligibility (`mock_restamp`) + mock re-stamp

**Claim.** The V1 prompt-affecting manifest is byte-identical before and after D55 (`hashes_equal: true`, `changed_hashes: []`, `changed_fields: []`, `digest_changed: false`, `dispatch_changed: false`): no prompt text, structured hint, action/S2 schema, fixture, repair text, budget or dispatch/digest semantics changed. `base.json` was generated from the branch-base commit `96c5e57` (extracted source, `PYTHONPATH=/tmp/d55-base/src`) and matches D54's base manifest; `new.json` was generated from the implementation tree and is byte-identical. Recorded under `benchmarks/results/external/ab-d55-manifests/`: `base.json`/`new.json` SHA-256 `4cac7b21e525c33e6b9266d4ef64735b85c34997850fc6b495910cae4da72222` (canonical manifest hash `71c0f40a246eae8506becf74122d3e061531e6a9ce2cbe6d1a3f91f6c11fc39a`), `eligibility.json` SHA-256 `19f1ada3279187eed8e161d7a27178c3f7ff2d7750cf46eea424791424faf8d7` with `verdict: "mock_restamp"`, `pair_required: false`, `reasons: []`, `activation_count: 1` (the recorded D55 single-actor probe is the recorded activation evidence — 80 ticks, 73 active turns; zero activation is not claimed). No base/treatment provider pair was run or needed because the manifest is identical; the D3 probe is the gate's recorded provider evidence. Mock summaries were regenerated at clean implementation commit `3902983d2bbc60423aed4c1ca5289daff2998c04` (`dirty=False` for all rows): 30/30 main rows and 40/40 ablation rows; compared with the previous D54-stamped summaries, only `commit` (all rows) and `wall_s` changed.

**Command + output.**
```
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/tmp/d55-base/src .venv/bin/python /tmp/d55-base/tools/prompt_manifest.py manifest --s2 --out /tmp/d55-base-manifest.json
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR=$PWD/.venv/.cache/uv uv run python tools/prompt_manifest.py manifest --s2 --out benchmarks/results/external/ab-d55-manifests/new.json
MANIFEST_IDENTICAL
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR=$PWD/.venv/.cache/uv uv run python tools/prompt_manifest.py eligibility \
    --base benchmarks/results/external/ab-d55-manifests/base.json \
    --new benchmarks/results/external/ab-d55-manifests/new.json --activation-count 1 \
    --out benchmarks/results/external/ab-d55-manifests/eligibility.json
# -> "verdict": "mock_restamp", "pair_required": false, "reasons": [], "hashes_equal": true
$ PYTHONPATH=/private/tmp/d70-shim NEO4J_DATABASE=neo4j env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR=$PWD/.venv/.cache/uv uv run socius bench --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 --out benchmarks/results
bench complete 30 runs → benchmarks/results/summary.csv
$ PYTHONPATH=/private/tmp/d70-shim NEO4J_DATABASE=neo4j env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR=$PWD/.venv/.cache/uv uv run socius bench --scenarios demo --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 --ablations activation,batching,grammar --out benchmarks/results/ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv
```
Row audit: `benchmarks/results/summary.csv` 30 rows, commits `{3902983d}`, dirty `{False}`, changed columns vs previous `{'commit': 30, 'wall_s': 30}`; `ablations/summary.csv` 40 rows, commits `{3902983d}`, dirty `{False}`, changed columns `{'commit': 40, 'wall_s': 40}`.

---

## A7 — Honest reading (what the probe shows and does not show; negative results)

**Claim.** The probe shows, on one provider (`deepseek-flash`, resolved `DeepSeek-V4.1-Flash`) and two seeds, that a host-paced single-actor interactive tick on the demo world has p50 ≈ 4.1–5.5 s and p95 ≈ 8.9–10.9 s (p99 ≈ 14.1–27.7 s) over 80 ticks, inside the declared ≤0.6 M-token budget (476,330 used, `tokens_reported=true`). Enabling S2 on the interactive barrier (`s2_on`: S2 every 10 ticks + barrier every tick) stayed within the 15% p95 band (pooled +2.07%; per-seed +2.07% and +14.33%), so the recorded D55-D2 outcome is that the interactive default **stays S2-off** for cost/simplicity. Limits/negative results disclosed: (1) **S2 activation was negative in this sample** — the two `s2_on` runs each made 2 S2 calls, all rejected (4 rejected S2 proposals, 0 committed), so the S2-on latency comparison measures enabling the S2 configuration/calls, not committed S2 **writes**; no S2 write benefit is claimed; (2) the seed-43 S2-on p95 delta (+14.33%) is close to the 15% band edge; (3) active turns were 73/80 (18, 19, 17, 19 per run): the per-tick host event bypasses cooldown/ASLEEP but not the D49 in-transit isolation, so a few ticks had no model call and their low latency is included in the tick distribution; (4) `tick_duration_ms` is wall-clock latency of one live provider-backed tick, not a distribution across providers/seeds, and pause time is excluded; (5) 4 degraded turns occurred (2 in `s2_off` seed 43, 2 in `s2_on` seed 43) — reported, not hidden; (6) the probe run had two discarded earlier invocations (provider SSL error; environment stall), and the committed summary is the clean `rc=0` run at `3902983`; (7) save/rewind was proven deterministically on the mock path and unit rewind coverage, not against a live provider session (no provider-specific retention claim).

**Where.** `benchmarks/results/external/d55-latency-probe/summary.json` (`decision`, `usage`, `budget_ok=true`, `incomplete=false`, per-run `s2`, `turns`/`degraded`); `benchmarks/harness/latency_probe.py:143-157,210-367`. A3/A4 tests above prove the metric and deterministic round-trip independently of the single-provider sample.

---

## A8 — No regression (lint/format/mypy, unit/contract/e2e, integration/concurrency, `make audit` 0 fail)

**Claim.** On the final D55 tree (`main` merged -> `Already up to date.`): `ruff check .` clean; `ruff format --check .` 252 files formatted; `mypy --strict src/socius_engine` clean (92 source files); unit/contract/e2e **1222 passed**; real-Neo4j integration **172 passed**; concurrency **6 passed**; `make audit` `0 fail, 1 warn, 9 info` after the evidence commit (single WARN is the documented TD-010 DOCX checkout-mtime artefact; no link FAILs). `automation/workflow/check-role-scope.sh implementer main` -> `OK`.

**Commands + output.**
```
$ UV_CACHE_DIR=$PWD/.venv/.cache/uv uv run ruff check .
All checks passed!
$ UV_CACHE_DIR=$PWD/.venv/.cache/uv uv run ruff format --check .
252 files already formatted
$ UV_CACHE_DIR=$PWD/.venv/.cache/uv uv run mypy --strict src/socius_engine
Success: no issues found in 92 source files
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR=$PWD/.venv/.cache/uv \
    uv run python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1222 passed in 4.87s
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/private/tmp/d70-shim \
    UV_CACHE_DIR=/Users/marcinnisio/Repos/socius-engine/.runtime/cache \
    .venv/bin/python -m pytest tests/integration -q -o addopts="" -p no:cacheprovider
172 passed in 21.08s
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY PYTHONPATH=/private/tmp/d70-shim \
    UV_CACHE_DIR=/Users/marcinnisio/Repos/socius-engine/.runtime/cache \
    .venv/bin/python -m pytest tests/concurrency -q -o addopts="" -p no:cacheprovider
6 passed in 4.72s
$ UV_CACHE_DIR=$PWD/.venv/.cache/uv make audit   # after the evidence commit
audit: 0 fail, 1 warn, 9 info
WARN thesis             DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
INFO bench              stamped 3902983d2bbc60423aed4c1ca5289daff2998c04; only docs/artefacts changed since benchmarks/results/summary.csv
INFO bench              stamped 3902983d2bbc60423aed4c1ca5289daff2998c04; only docs/artefacts changed since benchmarks/results/ablations/summary.csv
```
The final `make audit` after the evidence commit reports `0 fail, 1 warn, 9 info`; both mock bench rows are stamped at `3902983` with `dirty=False` and only docs/artefacts changed since.

---

## A9 — Scope boundary

**Claim.** Changed paths are the declared `ImplementerWrite` areas plus the necessary Settings/env-example companions for the D55 interactive profile: `src/socius_engine/api/{engine,session,__init__}.py`, `src/socius_engine/orchestrator/{turn,tick_engine,executor,synthesizer}.py`, `src/socius_engine/config/settings.py`, `.env.example` (required by the existing `tests/unit/test_d53_packaging.py::test_env_example_completeness_matches_settings` after adding the two Settings fields), `benchmarks/harness/{metrics,latency_probe}.py`, `benchmarks/results/**` (D55 manifest pair/eligibility, re-stamped mock summaries, probe summary; probe traces are gitignored and not committed), `tests/unit/test_d55_{interactive_profile,latency_metrics}.py`, `tests/integration/test_d55_interactive_profile.py`, `docs/engineering/API.md` and this file. No edit to `docs/engineering/TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md`, `docs/thesis/**`, the DOCX, `world/**`, `src/socius_engine/testing/**` or automation/CI/Makefile; no D56+ feature (no scale mode, clock granularity, multi-client/participant, geometry/UI/wire protocol/second provider); no graph binary format or retention/pruning. `check-role-scope.sh implementer main` -> `OK`.

---

## A10 — Digest/back-compat (no existing digest change; interactive defaults only under `interactive=True`)

**Claim.** No `TickReport` field or `deterministic_digest()` exclusion changed in D55; the D54 pinned digest `503b6fdce56f89fd5b32e409b4d70b9f461bb012f05c5d2b5d3e41b78271e6e3` is unchanged (`tests/unit/test_d54_recorded_ingress.py::test_existing_tick_digest_is_unchanged`) and the D53 API/CLI mock digest parity integration test stays green (all 172 integration tests pass). The V1 prompt manifest pair is byte-identical (A6), so no prompt/schema/fixture/dispatch semantics changed. Interactive repair cap and S2 barrier skip are active only when `interactive=True`/`Settings.interactive=True`; `Settings` defaults are off, `TurnRunner` defaults to `MAX_ATTEMPTS=3`, and `TickEngine` defaults to non-interactive. New session-bundle data (`decisions.jsonl`/`external_events.jsonl`/manifest digests) is host-side bundle state, not a report field; rewind replay reproduces the saved digest chain and the resumed live step matches the uninterrupted run (A4 integration). The only additive metric change is the two summary keys `tick_duration_ms_p50`/`_p95` in `metrics_from_reports`; existing mean/max and all other keys remain.

**Where.** `src/socius_engine/domain/decision.py:383-460` unchanged in D55; `src/socius_engine/api/engine.py:520-657` (manifest validation/digest-chain replay); `src/socius_engine/api/session.py:81-126`; `benchmarks/harness/metrics.py:2285-2294`. Tests: `tests/unit/test_d54_recorded_ingress.py:363`, `tests/integration/test_d53_api_parity.py:64`, `tests/integration/test_d55_interactive_profile.py:222` and `:261` (A8 runs).

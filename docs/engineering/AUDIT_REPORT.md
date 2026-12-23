# AUDIT_REPORT

Gate: D89
Commit: e26c166a4060d4e42ef9e9f4e1440aa5a3a32360
Verdict: PASS
Ready for merge: yes
Waiver: none
Benchmark: neutral — no re-stamp (examples/tests/docs-only; manifest unchanged, zero provider arms)

> Round 179 — independent feature audit of **D89** (indefinite runs, demo-only — `examples/`-only,
> no `src/` change). Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D89`,
> `Worktree: .worktrees/d89-indefinite`, `Branch: feature/d89-indefinite`, `Lifecycle: implementing`,
> `ImplementerWrite: —`, no `Waiver:` header), resolved with
> `automation/workflow/gate-root.sh --status` → `Gate: D89`, `Lifecycle: implementing`, `Branch:
> feature/d89-indefinite`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d89-indefinite`,
> `HEAD: e26c166`, `Contains main: yes`, `Clean: yes`. All evidence was read and all commands were
> run from this worktree, not from `main`'s older `AUDIT_REPORT.md`. Feature evidence is
> `docs/engineering/AUDIT_ANSWERS.md` (`Gate: D89`, `Round: D89-R1`, `Status: READY_FOR_AUDIT`).
> Read-only audit: only this report was written and committed on `feature/d89-indefinite`; no
> source, test, benchmark, world, automation, tool, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`,
> `CLEANUP_ANSWERS.md`, `README.md`, DOCX or thesis file was edited; nothing was merged or pushed.

---

## Verdict
PASS

D89 satisfies D89-D1..D89-D7 and tasks D89-T1..D89-T4. The live bridge now runs indefinitely by
default (`--ticks 0`), has wall-clock and S1-token guards that stop through the D88 stop path with a
typed `stopped_reason` (`"user_stop"` / `"max_wall_minutes"` / `"max_tokens"` / `"ticks"`), exposes
all D88 health fields plus the D89 observability fields (`uptime_s`, `world_day`, `trace_bytes`,
`rss_mb`, `tokens`, `stopped_reason`, `max_wall_minutes`, `max_tokens`,
`tokens_counted_scope: "s1"`), carries DB-free unit coverage (7 tests) including guard/stop/health
and a 60-tick day-rollover loop, records a 420-tick mock soak with linear-growth disclosure in
`AUDIT_ANSWERS.md`, and documents the mode in `RUN_GUIDE.md` §12. The diff is exactly the six
allowed paths (examples/tests/docs), touches no forbidden path, and all required gates are green.
Gate feature firing in this audit sample: **7/7 D89 tests passed**, **40 passed / 1 named
environment skip** across D87+D88+D89, **1990 passed / 1 skipped** in the fast suite, **0 provider
arms** (negative result per D89-D1). No blockers remain.

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d89-indefinite` (matches `TASKS.md`) |
| Branch | `feature/d89-indefinite` |
| HEAD (audited) | `e26c166a4060d4e42ef9e9f4e1440aa5a3a32360` (`feat(D89): indefinite demo runs — wall/token guards, stopped_reason, health, soak, docs`) |
| `main` | `dd89f33087a73c6a5a72cf6624b29a370cf627d8` (`Contains main: yes`; `git merge-base --is-ancestor main HEAD` rc=0) |
| Worktree status | clean at audit start and before writing this report (`git status --porcelain` empty) |
| Branch diff vs `main` | 6 files, +918/−320: `docs/engineering/AUDIT_ANSWERS.md`, `docs/guides/RUN_GUIDE.md`, `examples/bridge/server.py`, `tests/unit/test_d87_demo_bridge.py`, `tests/unit/test_d88_playback.py`, `tests/unit/test_d89_indefinite.py` (new) |
| Contract in worktree | `TASKS.md` identical to `main` (no diff); no waiver recorded |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| A1 / D89-T1 / D89-D2 bridge guards + `stopped_reason` | **PASS** | `examples/bridge/server.py`: `--max-wall-minutes` `:1668-1672`, `--max-tokens` `:1674-1681`, `--ticks` help `:1662-1666`; validation in `DemoBridge.__init__` `:1018-1027` and `_run_live_async` `:1877-1880`; typed stop path `stopped_reason()` `:1091-1093`, `_mark_stopped()` `:1095-1101` (first reason wins), user `stop` sets `"user_stop"` only when no earlier reason `:1356-1361`. `run_stepping_loop` `:1763-1870`: wall limit measured from first `engine.step()` (`first_step_started` `:1840-1841`; checks `:1807-1813`, `:1846-1852`, paused wait timeout `:1825-1831`); token limit checked against `bridge.token_counter.total` (`:1814-1816`, `:1853-1855`); `max_ticks` records `"ticks"` through the same stop path `:1856-1858`. Because `_stopped` is set, `_run_live_async` enters the unchanged D88 stopped branch and keeps the HTTP server serving the trace (`:1954-1960`). S1 counting without `src/`: `_TokenCounter` `:122-139`, `_reported_tokens` (prompt+completion, `total_tokens` fallback only when both absent) `:141-152`, `_CountingInference` `:155-175`, wired around `build_inference(settings, role="s1")` only for non-mock `:1903-1918`; S2 builds its own client inside `create_engine` (`src/socius_engine/api/engine.py:1526-1538`), so S1-only scope is real and disclosed as `tokens_counted_scope: "s1"`. Tests `test_wall_guard_stops_with_max_wall_minutes` (`tests/unit/test_d89_indefinite.py:102`), `test_token_guard_stops_at_threshold_and_counter_matches_injected_usage` (`:125`), `test_counting_inference_records_prompt_plus_completion_usage` (`:149`), `test_no_guards_run_until_user_stop_reports_user_stop` (`:179`), `test_max_ticks_stops_via_stop_path_with_ticks_reason` (`:216`) all pass and would fail if the guard/stop/counting path were removed. |
| A2 / D89-T2 / D89-D3 `health` observability | **PASS** | `DemoBridge.health` (`examples/bridge/server.py:1156-1180`) retains every D88 field (`ok, mode, tick, session_id, running, paused, stopped, ticks_completed, ticks_requested`) and adds `uptime_s` `:1169`, `world_day` `:1157-1159,1170` (matches engine `day_for`: `tick // ticks_per_day + 1`, 0 for tick < 0, `ticks_per_day` from engine else settings `:1115-1120`), `trace_bytes` `:1122-1128,1171`, `rss_mb` via `/proc/self/statm` or stdlib `resource`, `None` when unavailable `:85-119,1172`, `tokens` `:1173`, `stopped_reason` `:1174`, `max_wall_minutes`/`max_tokens` `:1175-1176`, `tokens_counted_scope` `:82,1177`. Replay mode sets `stopped_reason: "replay"` (`:1055`) with `uptime_s` since start, documented in `RUN_GUIDE.md:267-268`. Test `test_health_has_new_observability_fields_with_sane_types` (`tests/unit/test_d89_indefinite.py:250`) passes (replay tick 39 → `world_day: 2`, `trace_bytes == file size`, `stopped_reason: "replay"`, nullable `rss_mb`, sane types). D87 health tests updated additively and green (`tests/unit/test_d87_demo_bridge.py:361,739,957`); D88 control/health test updated additively and green (`tests/unit/test_d88_playback.py:897`). |
| A3 / D89-T3 / D89-D4 soak + unit tests | **PASS** | `AUDIT_ANSWERS.md` §A3 records the bounded mock soak: 420 ticks at `scenarios/scale-20.json`, seed 42, mock, `--ticks 420`, wall 102.1 s, RSS 78.73→114.73 MiB, trace 0→7,546,520 B, days 1→21 (`world_day=21` at tick 419), 45 open/total tasks, max active 8 / 410 ticks at cap / 10 at 0, 5120 routine total, 410 degraded ticks (`E_REF_UNKNOWN_NODE` mock `SPEAK_TO` target on `scale-20`, disclosed as pre-existing mock/fixture interaction, not a D89 path), tokens 0; linear-growth sources and practical ceiling disclosed in `A3` and `RUN_GUIDE.md:285-296,389-390`. Independently reran the DB-free rollover/counter/digest test and the full unit suite (see A4/A7); an independent DB-backed 420-tick soak rerun was not possible from this audit sandbox because loopback connections are denied (same environment restriction recorded by preflight), so the recorded soak table was cross-checked against the `health()`/loop code and the DB-free 60-tick loop rather than re-executed. |
| A4 / D89-T3 unit tests | **PASS** | `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d89_indefinite.py tests/unit/test_d87_demo_bridge.py tests/unit/test_d88_playback.py -o addopts="" -q -rs` → **40 passed, 1 skipped in 0.99 s** (the 1 skip is the named environment loopback-bind skip at `tests/unit/test_d87_demo_bridge.py:727`). All 7 D89 tests named in A4 pass, including the DB-free `TickEngine(repository=None)` 60-tick loop at `ticks_per_day=20` (`tests/unit/test_d89_indefinite.py:287`) asserting days 1/2/3, per-tick dict growth to 60, 60 trace rows, and identical `deterministic_digest()` across two runs. No DB, network or LLM is used by these tests. |
| A5 / D89-T4 / D89-D5 `RUN_GUIDE.md` §12 | **PASS** | `docs/guides/RUN_GUIDE.md:243-296` adds "Run until you stop (indefinite mode)": `--ticks 0` default (`:238-247`), both guards and semantics including first-step wall measurement covering S1+S2 (`:247-258`) and the S1-only token caveat (`:259-266`, `:282`), `"ticks"`/`"user_stop"`/`"replay"` stop reasons (`:267-268`), full `GET /api/health` field list and sources (`:270-283`), soak numbers and linear-growth/practical-ceiling paragraph (`:285-296`). Bridge contract JSON updated `:367-370`; Known limits note `:389-390`. |
| A6 / D89-D1 / D89-D7 scope proof | **PASS** | `git diff --name-only main...HEAD` = the six allowed files above (examples/tests/docs/AUDIT_ANSWERS only). Forbidden-path diff vs `main` (`src`, `benchmarks`, `world`, `migrations`, `scenarios`, `Makefile`, `pyproject.toml`, `uv.lock`, `tools`, `automation`, `.pi`, `docs/engineering/TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `README.md`, `docs/thesis`) is empty (rc=0); `git merge-base --is-ancestor main HEAD` rc=0; `git diff --check main...HEAD` rc=0. Zero provider arms; no external URLs added in bridge/HTML (D87/D88 tests remain green). 0 qualifying cleanup paths (`src/`, `benchmarks/`, `world/`, `migrations/`, `scenarios/` untouched) → cleanup-skip eligible per D84-D1. |
| A7 green gates | **PASS** | `make audit` → `audit: 0 fail, 0 warn, 12 info` (rc=0; bench stamps report benchmark-neutral since stamp). `make lint` → `All checks passed!` / `327 files already formatted` (rc=0). `make typecheck` → `Success: no issues found in 115 source files` + `Success: no issues found in 2 source files` (rc=0). `make test-prompts` → `PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)` (rc=0). `bash automation/workflow/preflight.sh` → `preflight: 0 fail, 1 warn` (rc=0; the warn is the pre-existing 19 headless sandbox network denials recorded in `.runtime/sandbox-denials.jsonl`). Fast suite with provider keys unset: `1990 passed, 1 skipped in 9.40 s` (rc=0). |
| A8 / D89-D6 register discipline | **PASS** | `TECH_DEBT.md` untouched; `AUDIT_ANSWERS.md` §A8 records four candidates for the architect's housekeeping fold (S1-only token accounting; engine in-memory retention + trace rotation; mock `SPEAK_TO` target on `scale-20`; `--ticks N` now taking the stop path / server stays up). The candidates are correctly left unregistered in `TECH_DEBT.md` for the architect per D89-D6; none expands D89 scope. |

## Blockers
None.

## Required remediation for this gate
None. D89 is ready for merge; the architect folds the A8 candidates at housekeeping and skips the
cleanup loop per D84-D1 (0 qualifying paths).

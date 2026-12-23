# AUDIT_REPORT

Gate: D86-a
Commit: 368901400c2e813fbffbd9dcc183eee58e0a1023
Verdict: PASS
Ready for merge: yes
Waiver: none
Benchmark: neutral — no re-stamp (docs/tests-only; prompt manifest unchanged, zero provider arms)

> Round D86-a-R2 — independent feature audit of **D86-a** (docs & claims truth pass —
> docs/tests-only, no `src/` change). Contract read from `main` (`docs/engineering/TASKS.md`:
> `Gate: D86-a`, `Worktree: .worktrees/d86a-docs-truth`, `Branch: feature/d86a-docs-truth`,
> `Lifecycle: implementing`, `ImplementerWrite: —`, no `Waiver:` header). Resolved with
> `automation/workflow/gate-root.sh --status` → `Gate: D86-a`, `Lifecycle: implementing`,
> `Branch: feature/d86a-docs-truth`, `Worktree:
> /Users/marcinnisio/Repos/socius-engine/.worktrees/d86a-docs-truth`, `HEAD: 3689014`,
> `Contains main: yes`, `Clean: yes`. All evidence was read and every command was run from this
> worktree, not from `main`'s older `AUDIT_REPORT.md`. Feature handoff evidence is
> `docs/engineering/AUDIT_ANSWERS.md` (`Gate: D86-a`, `Round: D86-a-R2`,
> `Status: READY_FOR_AUDIT`). Read-only audit: only this report was written and committed on
> `feature/d86a-docs-truth`; no source, test, benchmark, world, automation, tool, `TASKS.md`,
> `BACKLOG.md`, `TECH_DEBT.md`, `README.md`, DOCX or thesis file was edited; nothing was merged
> or pushed.

---

## Verdict
PASS

D86-a satisfies D86-a-D1..D86-a-D8 and tasks D86-a-T1..D86-a-T4. The headline documents now match
the tree: the four README stale claims named in D86-a-D2 plus the two ARCHITECTURE current-state
lines named in D86-a-D3 are corrected to verified tree facts (README fixes applied by the
architect on `main` @ `23a21b8` per D86-a-D8; the branch contains `main` and `git diff main --
README.md` is empty), and `docs/engineering/API.md` documents all **52/52** pinned
`socius_engine.api.__all__` names including the 9 missing at baseline (`IngressStatus`,
`DriverLock`, `ENTRY_POINT_GROUP`, `unregister_adapter`, `validate_adapter`,
`AdapterProtocolError`, `AbstractEnvironmentAdapter`, `AgentTurnReport`, `AdapterFailure`), each
with source `file:line` anchors that I re-verified against the code. The new docs ratchet
`tests/unit/test_d86a_docs_truth.py` (9 cases, docs-only, no DB/network/LLM) passes on the
branch and fails 9/9 on the pre-gate baseline `b52d27f`. The diff is exactly 4 allowed paths
(`docs/engineering/API.md`, `docs/engineering/ARCHITECTURE.md`,
`docs/engineering/AUDIT_ANSWERS.md`, `tests/unit/test_d86a_docs_truth.py`), touches no `src/`,
`benchmarks/`, `world/`, `migrations/`, `scenarios/`, `README.md`, `TECH_DEBT.md`, `TASKS.md` or
`BACKLOG.md`, and all required gates are green. Gate feature firing in this audit sample:
**9/9 ratchet assertions passed**, **9/9 failed on the baseline tree** (API-name coverage, M6
scale pair, 4 README stale phrases, 2 ARCHITECTURE stale phrases, `view` wording); **52/52 API
names documented** (baseline: 9 missing); **0 provider arms** (negative result per D86-a-D1 —
docs/tests-only, no `src/`, prompt, schema, digest or dependency change). No blockers.

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d86a-docs-truth` (matches `TASKS.md`) |
| Branch | `feature/d86a-docs-truth` |
| HEAD (audited) | `368901400c2e813fbffbd9dcc183eee58e0a1023` (`feat(D86-a): docs truth ratchet — API.md 52/52 coverage and R2 evidence (docs/tests-only)`) |
| `main` | `23a21b860288eb699e94fd6a1e48868a3d406b51` (`Contains main: yes`; `git merge-base --is-ancestor main HEAD` rc=0) |
| Worktree status | clean at audit start and before writing this report (`git status --porcelain` empty) |
| Branch diff vs `main` | 4 files, +331/−253: `docs/engineering/API.md`, `docs/engineering/ARCHITECTURE.md`, `docs/engineering/AUDIT_ANSWERS.md`, `tests/unit/test_d86a_docs_truth.py` (new) |
| Contract in worktree | `TASKS.md` identical to `main` (no diff); no waiver recorded |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| A1 / D86-a-T1 / D86-a-D2 README truth fixes | **PASS** | README is byte-identical to `main` (`git diff main -- README.md` empty) and carries the architect's `23a21b8` fixes per D86-a-D8. Verified in the worktree: `README.md:20-23` — mock backend (`--mock` / `AgentMockInference`) or recorded decision-log replay via `SociusEngine.rewind` (D55) / read-only `socius replay` digest verification, noting `socius replay --into-session` is accepted but refused (TD-229); tree fact: `src/socius_engine/cli/commands/replay.py:77-78` raises `SystemExit("--into-session is not implemented (replay stays read-only)")`, `api/engine.py` has `save_session`/`rewind`, `config/settings.py:165-168` are `interactive` / `interactive_system2_every` (no `replay` profile). `README.md:46` M4 row drops the point-in-time "31 unit tests" count (grep for `unit tests` in README: 0 hits). `README.md:48` M6 row: `1 000×100 in 252.73 s @ 9.82 % ACTIVE (mock inference; benchmarks/scale.json)`; `benchmarks/scale.json` 1000-agent row is `wall_s 252.73`, `active_ratio 0.0982` (`commit 81722119…`, `dirty false`). `README.md:108-112` — reads/writes use the `socius_ro`/`socius_rw` pair provisioned by `graph.provisioning.provision_role_users` and wired through `graph/connection.py:122`; admin `neo4j` reserved for migrations/seeding/provisioning/`run_admin_query`; Community enforced by credentials + `READ_ACCESS`. Tree fact: `config/settings.py:109-118` (`neo4j_user=neo4j`, `neo4j_read_user=socius_ro`, `neo4j_write_user=socius_rw`), `graph/connection.py:122` (`RoleConnections` reader/writer pair with `READ_ACCESS`), `graph/provisioning.py:70` `provision_role_users`. `README.md:141` — "uses the configured provider; `--mock` on `socius run` is network-free" (phrase "until the inference client lands" absent). `README.md:160-163` — browser `api`/`ui` pair behind an optional `viewer` profile is *planned, not implemented*; compose provides `neo4j`, two `llama-cpp` provider services and `worker` only; demos under `examples/`. Tree fact: `docker-compose.yml` services are exactly `neo4j:4`, `llama-cpp:25` (`profiles: ["provider"]`), `llama-cpp-s2:60` (`provider`), `worker:84` (`app`) — no `viewer`/`api`/`ui` service. Sweep: `README.md:103` says D86-a active (no "no active gate"); `README.md:27-28` CLI list includes `consistency-check`, matching `make audit` INFO `cli registered commands: bench, conflict-test, consistency-check, db, gen-world, init-world, replay, run, view`. Independent grep for the same family (`unit tests`, `TUI`, `viewer`, `admin user`, `future work`, `until the inference`, `replay/mock`, `no active gate`) found only the corrected statements at `:33`, `:110`, `:160`. |
| A2 / D86-a-T2 / D86-a-D3 ARCHITECTURE.md current-state fixes | **PASS** | `docs/engineering/ARCHITECTURE.md:6` — Status now reads "Core milestones M0–M9 accepted; post-submission gates are recorded in [`DECISIONS.md`](DECISIONS.md) and the README gate-status block." (no drifting gate number; "post-submission X2 in progress" gone). `:38` — CLI bullet now `view` (read-only text trace renderer; `--tui` accepted and discarded). `:386` — M7 row now "read-only text trace renderer (socius view; --tui accepted and discarded)". Tree fact: `src/socius_engine/cli/commands/view.py:148-151` defines `--tui` with help "Accepted for compatibility; the renderer is text." and `del tui  # a full-screen TUI is optional; the text renderer is the committed evidence`; renderer is read-only text/JSON table output. Only those three current-state lines changed (`git diff main -- docs/engineering/ARCHITECTURE.md`); plan-stage mentions (`:404`, `:507`, `:555`) left untouched per D86-a-D3 and recorded as an A7 candidate. |
| A3 / D86-a-T3 / D86-a-D4 API.md 52/52 coverage | **PASS** | Independent measurement: every name in `socius_engine.api.__all__` (52 names) matches `docs/engineering/API.md` (`missing: [] total: 52`). The added 9 entries and their verified source anchors: `AgentTurnReport` `API.md:37-44` ↔ `domain/decision.py:151-303` (class at `:151`, next class `ActivationPlan` at `:306`; flat legacy diagnostic kwargs packed by `_pack_flat_diagnostics` before-validator, `model_copy(update=...)` packs flat diagnostic keys, `_flatten_diagnostics` serializes back flat); `ENTRY_POINT_GROUP` `API.md:67-70` ↔ `api/adapter_loading.py:50` (`"socius_engine.adapters"`, loading order step 4 at `:380`, `available_adapters()` unions registry/entry-points/built-ins at `:150-157`); `unregister_adapter` `API.md:70-73` ↔ `:91-93` (`_REGISTRY.pop(name, None) is not None`); `validate_adapter` `API.md:74-80` ↔ `:173-195` (`_read_capabilities` `:160-170`; class/non-protocol/invalid-capabilities → `AdapterLoadError`, version mismatch → `AdapterProtocolVersionMismatch`, returns adapter); `AbstractEnvironmentAdapter` `API.md:82-92` ↔ `simulation/adapter.py:171-259` (ABC over `capabilities`/`_initialize`/`_get_observations`/`_apply_commands`/`_get_snapshot`; idempotency ledger by `WorldCommand.idempotency_key`, `StaleTickError` when `tick <= _last_applied_tick`, `AdapterNotInitialized`/`AlreadyInitialized`, default no-ops `on_tick_end`/`drain_external_events`/`close`); `NullAdapter` `:262` and `ScriptedAdapter` `simulation/scripted.py:146` subclass it; `AdapterProtocolError` `API.md:90-92` ↔ `simulation/adapter.py:107-108` with `AdapterProtocolVersionMismatch` `:111-116` carrying expected/actual; `AdapterFailure` `API.md:143-146` ↔ `domain/decision.py:472-480` (frozen, `phase`/`error_type`/`reason` max 400/`timeout`); `DriverLock` `API.md:319-328` ↔ `api/driver_lock.py:150-244` (`DriverLockError` `:58-64` `SessionError` subclass with `lock_path`/`session_id`, `driver_lock_path` `:67-70`, `acquire` decorator `:167`/def `:168-223` in-process registry under `_THREAD_GUARD` then `os.open(O_CREAT|O_EXCL)` with `{pid, host, session_id, token, created_at}` and 5-attempt stale reclaim, `release` `:225-238` idempotent token-matched, `__enter__`/`__exit__` `:240-244`); `IngressStatus` `API.md:416-421` ↔ `domain/decision.py:440` (`Literal["accepted","duplicate","rejected","deferred"]`, `ExternalEventReceipt` `:452-469` frozen with `status`, `client_id`, `idempotency_key`, `reason`, `event_id`, `tick_id`, `queue_depth`). No invented behaviour found. |
| A4 / D86-a-T4 / D86-a-D5 docs ratchet | **PASS** | `tests/unit/test_d86a_docs_truth.py` (87 lines, docs-only: reads repo docs/`benchmarks/scale.json`, imports `socius_engine.api`; no DB/network/LLM) has 9 cases: `test_every_pinned_api_name_is_documented_in_api_md`, `test_readme_scale_numbers_match_scale_json_1000_agent_row` (parses README M6 row and compares `Decimal` wall_s and active_ratio/100 against the `agents == 1000` `scale.json` row — no hard-coded numbers), `test_readme_stale_phrases_are_gone[…]` ×4, `test_architecture_stale_phrases_are_gone[…]` ×2, `test_architecture_view_lines_name_text_renderer_and_discarded_tui`. Worktree: `.venv/bin/python -m pytest tests/unit/test_d86a_docs_truth.py -o addopts="" -v` → **9 passed in 0.25s**. Independent pre-gate check: blobs from `b52d27f` (README, ARCHITECTURE, API, scale.json) extracted to `/tmp/d86-base-tree` with the same test module → **9 failed** (API-name coverage; scale numbers; 4 README phrases; 2 ARCHITECTURE phrases; `view` wording assertion failed with `assert 'text trace renderer' in '… view (TUI).'`). Independent baseline measurement: API.md missing 9 names; all 4 stale README phrases present. |
| A5 / D86-a-D1 / D86-a-D7 scope proof | **PASS** | `git diff --name-only main` = exactly `docs/engineering/API.md`, `docs/engineering/ARCHITECTURE.md`, `docs/engineering/AUDIT_ANSWERS.md`, `tests/unit/test_d86a_docs_truth.py` (new). Forbidden-path diff vs `main` (`src`, `benchmarks`, `world`, `migrations`, `scenarios`, `Makefile`, `pyproject.toml`, `uv.lock`, `tools`, `automation`, `.pi`, `docs/engineering/TASKS.md`, `docs/engineering/BACKLOG.md`, `docs/engineering/TECH_DEBT.md`, `README.md`, `docs/thesis`) is empty (rc=0). `git diff --check main` rc=0. `bash automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)`. Prompt surface unchanged (`git diff --name-only main -- src world tools` empty); `tools/prompt_manifest.py manifest --s2` generated twice is byte-identical (`cmp` rc=0; sha256 `d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3`, `manifest_version 2`, `system_prompt_sha256 6f698ab06dbc99019d258118904b61ad2cb2b842738fffcbabe2f841b78b80fe`) and matches A5. No dependency change; zero provider arms. 0 qualifying paths (`src/`, `benchmarks/`, `world/`, `migrations/`, `scenarios/` untouched) → cleanup-skip eligible per D84-D1. `TECH_DEBT.md` untouched. |
| A6 green gates | **PASS** | All run from the worktree: `make audit` → `audit: 0 fail, 0 warn, 12 info` (rc=0; no DOCX WARN in this worktree; `gate-status` INFO confirms README block matches 124 closed gates). `make lint` → `All checks passed!` / `329 files already formatted` (rc=0). `make typecheck` → `Success: no issues found in 115 source files` + `Success: no issues found in 2 source files` (rc=0). `make test-prompts` → `PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)` (rc=0). `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY` counted fast suite `.venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -rs` → **2008 passed, 1 skipped in 27.07s** (rc=0; +9 vs the 1999 on `main`; the 1 skip is the named environment loopback-bind skip at `tests/unit/test_d87_demo_bridge.py:729`). `bash automation/workflow/preflight.sh` → `preflight: 0 fail, 1 warn` (rc=0; warn is the pre-existing 19 headless sandbox network denials in `.runtime/sandbox-denials.jsonl`; the second `WARN uncommitted changes` the implementer recorded is absent because the tree was committed/clean at audit time). Integration/concurrency suites were not re-run: this gate changes no `src/`, schema, migration, fixture or benchmark file (docs/tests-only), and the new tests use no DB/network/LLM. |
| A7 / D86-a-D6 candidates | **PASS** | `TECH_DEBT.md` untouched. `AUDIT_ANSWERS.md` §A7 records five candidates for the architect's housekeeping fold (close TD-236 note incl. the 9th `DriverLock`; ARCHITECTURE plan-stage viewer/TUI wording at `:289`/`:404`/`:507`/`:555` out of scope per D86-a-D3; ratchet granularity — no line-range validation; README ownership per D86-a-D8; parked `--into-session` TD-229). None expands scope; none is registered in `TECH_DEBT.md` by the implementer. |

## Findings (non-blocking; recorded for the architect/owner)

1. **Plan-stage `TUI` wording remains in `ARCHITECTURE.md:404,507,555`** — the ratchet only targets
   the two current-state phrases named in D86-a-D3/D5 (`view` (TUI) and `post-submission X2 in
   progress`). These lines are master-plan/historical design text and explicitly out of scope; the
   implementer records them as an A7 candidate. Not a gate failure.
2. **A6 evidence drift is benign** — the implementer's preflight recorded 2 warns (including
   uncommitted changes) because it ran pre-commit; the audit worktree is clean, so preflight
   reports 0 fail, 1 warn. The `make audit`/lint/typecheck/test-fast counts match exactly.
3. **Ratchet does not pin API.md source-line anchors** — the new test asserts name presence, the
   M6 scale pair, the stale phrases and the `view` wording, not line ranges; A7 candidate 3
   records this. Source line anchors were independently verified correct in this audit.

## Blockers
None.

## Required remediation for this gate
None. Ready for merge after the human merge approval is recorded (the README milestone/status
row stays architect-owned at housekeeping).

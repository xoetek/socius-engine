# AUDIT_ANSWERS

Gate: D86-a
Round: D86-a-R2
Status: READY_FOR_AUDIT

Implementer gate: **D86-a** (docs & claims truth pass — docs/tests-only, no `src/` change).
Branch: `feature/d86a-docs-truth` (worktree `.worktrees/d86a-docs-truth`). Contract: `main`
(`docs/engineering/TASKS.md`, `Gate: D86-a`, `ImplementerWrite: —`). The prior `D86-a-R1` handoff
was `BLOCKED` because `README.md` is architect-owned/deny-listed for the implementer. Per
D86-a-D8 (commit `23a21b8` on `main`) the architect applied the README truth fixes (D86-a-T1/D2)
on `main` and restored the stale handoff (`6a2d2d0`); this round re-verifies the complete gate
contract, corrects API.md source line references, and flips the handoff to `READY_FOR_AUDIT`.
`README.md` stays untouched by the implementer (`git diff main -- README.md` empty); the branch
contains `main` (`git merge-base --is-ancestor main HEAD` rc=0; `main` @ `23a21b8`; `git merge
main` → `Already up to date`).

Gate feature firing counts (recorded sample; zero is a negative result):

- **D86-a docs-truth ratchet: 9/9 assertions pass** in
  `tests/unit/test_d86a_docs_truth.py` (9 test cases; docs-only, no DB/network/LLM). Pre-gate
  baseline `b52d27f`: **9/9 fail** (API-name coverage, scale numbers, 4 README stale phrases, 2
  ARCHITECTURE stale phrases, view-line wording).
- **API coverage**: **52/52** `socius_engine.api.__all__` names appear in
  `docs/engineering/API.md` (pre-gate baseline: 9 missing — `IngressStatus`, `DriverLock`,
  `ENTRY_POINT_GROUP`, `unregister_adapter`, `validate_adapter`, `AdapterProtocolError`,
  `AbstractEnvironmentAdapter`, `AgentTurnReport`, `AdapterFailure`).
- **Provider arms: 0** (negative result per D86-a-D1 — docs/tests-only, no `src/`, prompt, schema,
  digest or dependency change; prompt manifest unchanged/deterministic).
- **Fast suite** (provider keys unset): **2008 passed, 1 skipped** (the 1 skip is the named
  environment loopback-bind skip at `tests/unit/test_d87_demo_bridge.py:729`; `+9` D86-a tests).

Subagents used: **`impl-docs`** (`agentScope="both"`, `confirmProjectAgents=false`) in this round
for the API.md source-line/semantics verification and corrections; the same agent edited
ARCHITECTURE.md/API.md in the prior blocked round. The lead reviewed the diff, wrote/verified the
ratchet tests and this evidence. No `worker`/`tester` was dispatched.

---

## A1. README truth fixes (D86-a-T1/D2 — applied by the architect on `main` @ `23a21b8`)

`README.md` on this branch is byte-identical to `main` (`git diff main -- README.md` empty). The
diff from the pre-gate baseline `b52d27f` to `main` maps each stale claim to the tree fact:

| Claim / before (`b52d27f`) | After (current `main` `README.md`) | Tree fact |
|---|---|---|
| `:20` "byte-identical replay only in the replay/mock profile" | `README.md:20-23` — mock backend (`--mock` / `AgentMockInference`), recorded decision-log replay via `SociusEngine.rewind` (D55) / read-only `socius replay` digest verification; `socius replay --into-session` accepted but refused (TD-229) | No `replay` profile exists (`config/settings.py:166` is the `interactive` flag; `:168` the S2 throttle). Mock backend: `api/mock.py:23`, wired in `cli/commands/run.py:139`. Rewind: `api/engine.py:1096` `save_session`, `:1150` `rewind`. `--into-session` refused: `cli/commands/replay.py:70-79`. |
| `:43` M4 row "31 unit tests" | `README.md:46` — point-in-time count dropped | Suite counts belong to the gate log, not a milestone table (D86-a-D2). |
| `:45` M6 row "1 000×100 in 245 s @ 10.9 % ACTIVE" | `README.md:48` — "1 000×100 in 252.73 s @ 9.82 % ACTIVE (mock inference; `benchmarks/scale.json`)" | `benchmarks/scale.json` 1000-agent row: `wall_s 252.73`, `active_ratio 0.0982` (9.82 %), `commit 81722119…`, `dirty false`. |
| `:105-106` "single `neo4j` admin user … `socius_ro`/`socius_rw` … future work (M5)" | `README.md:108-112` — reads/writes use the provisioned `socius_ro`/`socius_rw` pair; admin `neo4j` reserved for migrations/seeding/provisioning/`run_admin_query`; Community enforces via credentials + `READ_ACCESS` | `config/settings.py:109-118` (admin + reader/writer users), `graph/connection.py:122` (paired reader/writer connections), `graph/provisioning.py:70` `provision_role_users`. |
| `:135` "# 3. Run a 50-tick demo (deterministic WAIT turns until the inference client lands)" | `README.md:141` — "uses the configured provider; `--mock` on `socius run` is network-free" | Inference client exists since M4 (`inference/` client + mock backend); no "until lands" claim remains. |
| `:154` "The `api`/`ui` services are in the `viewer` profile … not implemented yet." | `README.md:160-163` — browser `api`/`ui` pair behind an optional `viewer` compose profile is planned, not implemented; compose provides `neo4j`, two `llama-cpp` provider services and `worker` only; demos live in `examples/` | `docker-compose.yml:3,25,60,84` services are `neo4j`, `llama-cpp` (`profiles: ["provider"]`), `llama-cpp-s2` (`provider`), `worker` (`app`); no `viewer`/`api`/`ui` service. |
| README sweep: `:100` "**no active gate**"; `:24` CLI list omitted `consistency-check` | `README.md:103` says D86-a active; `README.md:27-28` CLI lists `consistency-check` (implemented) | `config`/CLI registry (`make audit` INFO `cli registered commands: bench, conflict-test, consistency-check, db, gen-world, init-world, replay, run, view`). |

No other same-family stale phrase was found in `README.md`; the remaining ARCHITECTURE plan-stage
"TUI"/"viewer" mentions are recorded in A7 and left untouched per D86-a-D3.

## A2. ARCHITECTURE.md current-state fixes (D86-a-T2/D3)

`docs/engineering/ARCHITECTURE.md`:

- `:6` — before: "Core milestones M0–M9 accepted; post-submission X2 in progress." After: "Core
  milestones M0–M9 accepted; post-submission gates are recorded in [`DECISIONS.md`](DECISIONS.md)
  and the README gate-status block." (non-drifting wording; no gate number).
- `:38` — CLI bullet now says `view` is a "read-only text trace renderer; `--tui` accepted and
  discarded" (was "`view` (TUI)").
- `:386` — M7 row now says "read-only text trace renderer (socius view; --tui accepted and
  discarded)" (was "trace viewer (TUI)").

Tree fact: `src/socius_engine/cli/commands/view.py:148-153` defines `--tui` ("Accepted for
compatibility; the renderer is text.") and immediately `del tui`; the renderer is the read-only
text/JSON table output. Only these current-state lines were changed; design/plan text and
`architecture/part*.md` were not rewritten (D86-a-D3).

## A3. API.md — the 9 missing pinned names (D86-a-T3/D4)

`docs/engineering/API.md` now documents all 9 names missing at `b52d27f` (recount including
`DriverLock`; TD-236 said 8). Measured coverage is **52/52** of `socius_engine.api.__all__`.
Source `file:line` and semantics verified against the code (`impl-docs` review; line refs
corrected where the prior draft drifted by a few lines):

| Name | API.md | Source | Documented semantics |
|---|---|---|---|
| `AgentTurnReport` | `API.md:37-44` | `domain/decision.py:151-303` | Frozen per-agent turn report in `TickReport`; flat fields plus nested `diagnostics: TurnDiagnostics`; legacy flat diagnostic kwargs accepted by before-validator, `model_copy(update=...)` packs them, serialization flattens back. |
| `ENTRY_POINT_GROUP` | `API.md:67-70` | `api/adapter_loading.py:50` | Group name `"socius_engine.adapters"`; `available_adapters()` includes its names, `load_adapter()` / string-spec `inspect_adapter()` resolve entry point (step 4). |
| `unregister_adapter` | `API.md:70-73` | `api/adapter_loading.py:91-93` | `unregister_adapter(name) -> bool` pops a registration and returns whether one was popped; unknown name is a no-op `False`. |
| `validate_adapter` | `API.md:74-80` | `api/adapter_loading.py:173-195` (`_read_capabilities` `:160-170`) | `validate_adapter(adapter, *, name="<adapter>")`; class/non-instance/non-protocol/unreadable-or-invalid `capabilities` → `AdapterLoadError`; version mismatch → `AdapterProtocolVersionMismatch`; returns validated adapter. |
| `AbstractEnvironmentAdapter` | `API.md:82-92` | `simulation/adapter.py:171-259` | ABC over abstract `capabilities`, `_initialize`, `_get_observations`, `_apply_commands`, `_get_snapshot`; idempotency ledger by `WorldCommand.idempotency_key`, `StaleTickError` monotonically increasing ticks, `AdapterNotInitialized`/`AlreadyInitialized`, default no-op hooks. `NullAdapter` (`:262`) and `ScriptedAdapter` (`simulation/scripted.py:146`) subclass it. |
| `AdapterProtocolError` | `API.md:90-92` | `simulation/adapter.py:107-108` | Base class for adapter protocol errors; `AdapterProtocolVersionMismatch` (`:111-116`) subclasses it with expected/actual versions. |
| `AdapterFailure` | `API.md:143-146` | `domain/decision.py:472-480` | Frozen failed-adapter-call record: `phase` (`AdapterCallPhase`), `error_type`, bounded `reason` (≤400), `timeout`; attached to `TickReport.adapter_failures`, digest-excluded (D54). |
| `DriverLock` | `API.md:319-328` | `api/driver_lock.py:150-244` (`DriverLockError` `:58-64`, `driver_lock_path` `:67-70`, `acquire` `:167-224`, `release` `:225-238`, context `:240-244`) | Enforces **one writer per session trace**: in-process registry under a thread guard + advisory `<trace>.lock` created `O_CREAT \| O_EXCL` with `{pid, host, session_id, token, created_at}`, stale reclaim (≤5 attempts), second live writer → `DriverLockError` (`SessionError` subclass carrying `lock_path`, `session_id`); idempotent token-matched `release()`. |
| `IngressStatus` | `API.md:416-421` | `domain/decision.py:440` (`ExternalEventReceipt` `:452-469`) | Literal union `"accepted" \| "duplicate" \| "rejected" \| "deferred"`; typed as `ExternalEventReceipt.status` matching the ingress table rows. |

## A4. Docs ratchet tests (D86-a-T4/D5)

New `tests/unit/test_d86a_docs_truth.py` (docs-only; reads the repo's docs/JSON and imports
`socius_engine.api`; no DB/network/LLM), 9 cases:

1. `test_every_pinned_api_name_is_documented_in_api_md` — every name in
   `socius_engine.api.__all__` matches `API.md` (52/52).
2. `test_readme_scale_numbers_match_scale_json_1000_agent_row` — parses the README M6 row and
   compares both `wall_s` and `active_ratio` (percent / 100) as `Decimal` against the
   `agents == 1000` row of `benchmarks/scale.json` (no hard-coded numbers).
3. `test_readme_stale_phrases_are_gone[single `neo4j` admin user]`
4. `test_readme_stale_phrases_are_gone[future work (M5)]`
5. `test_readme_stale_phrases_are_gone[until the inference client lands]`
6. `test_readme_stale_phrases_are_gone[replay/mock profile]`
7. `test_architecture_stale_phrases_are_gone[post-submission X2 in progress]`
8. `test_architecture_stale_phrases_are_gone[`view` (TUI)]`
9. `test_architecture_view_lines_name_text_renderer_and_discarded_tui` — the CLI bullet and M7 row
   both name the text renderer and the accepted-and-discarded `--tui`.

```text
$ .venv/bin/python -m pytest tests/unit/test_d86a_docs_truth.py -o addopts="" -v
9 passed in 0.25s

# Pre-gate baseline b52d27f (blobs extracted to /tmp/d86-base-tree, same test module):
$ .venv/bin/python -m pytest /tmp/d86-base-tree/tests/unit/test_d86a_docs_truth.py -o addopts="" -q
9 failed in 0.56s
FAILED ...::test_every_pinned_api_name_is_documented_in_api_md
FAILED ...::test_readme_scale_numbers_match_scale_json_1000_agent_row
FAILED ...::test_readme_stale_phrases_are_gone[single `neo4j` admin user]
FAILED ...::test_readme_stale_phrases_are_gone[future work (M5)]
FAILED ...::test_readme_stale_phrases_are_gone[until the inference client lands]
FAILED ...::test_readme_stale_phrases_are_gone[replay/mock profile]
FAILED ...::test_architecture_stale_phrases_are_gone[post-submission X2 in progress]
FAILED ...::test_architecture_stale_phrases_are_gone[`view` (TUI)]
FAILED ...::test_architecture_view_lines_name_text_renderer_and_discarded_tui
```

Direct pre-gate measurement: API.md missing 9 names (listed in A3); README contains all 4 stale
phrases and the M6 row quotes `245` s / `10.9` % vs `scale.json` `252.73` / `0.0982`;
ARCHITECTURE contains both stale phrases and the CLI line ends `(TUI)`.

Fast suite (provider keys unset):

```text
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make test-fast
# rc=0 (very-quiet output, 100% dots; equivalent counted run below)
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest \
    tests/unit tests/contract tests/e2e -o addopts="" -q -rs
2008 passed, 1 skipped in 27.60s
SKIPPED [1] tests/unit/test_d87_demo_bridge.py:729: environment-limited: loopback bind denied by sandbox ([Errno 1] Operation not permitted)
```

## A5. Scope proof (D86-a-D1/D7)

`git diff --name-only main` (after commit) is exactly 4 allowed paths:

- `docs/engineering/API.md`
- `docs/engineering/ARCHITECTURE.md`
- `tests/unit/test_d86a_docs_truth.py` (new)
- `docs/engineering/AUDIT_ANSWERS.md` (this evidence)

Forbidden-path diff vs `main` is empty for `src`, `benchmarks`, `world`, `migrations`,
`scenarios`, `Makefile`, `pyproject.toml`, `uv.lock`, `tools`, `automation`, `.pi`,
`docs/engineering/TASKS.md`, `docs/engineering/BACKLOG.md`, `docs/engineering/TECH_DEBT.md`,
`docs/thesis` and `README.md` (`D86-a-D8`: README truth fixes are the architect's `23a21b8` on
`main`). `git diff --check main` rc=0. `bash automation/workflow/check-role-scope.sh implementer
main` → `check-role-scope: OK (implementer, base=main)`.

Prompt-affecting surface unchanged: `git diff --name-only main -- src world tools` empty;
`tools/prompt_manifest.py manifest --s2` generated twice to `/tmp/d86a-manifest.json` and
`/tmp/d86a-manifest2.json` are byte-identical (`cmp` rc=0; sha256
`d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3`, `manifest_version 2`,
`system_prompt_sha256 6f698ab06dbc99019d258118904b61ad2cb2b842738fffcbabe2f841b78b80fe`). No
dependency change; zero provider arms. No `src/`, `benchmarks/`, `world/`, `migrations/` or
`scenarios/` change → cleanup-skip eligible per D84-D1. `TECH_DEBT.md` untouched.

## A6. Green gates

```text
$ make audit
audit: 0 fail, 0 warn, 12 info        (rc=0)

$ make lint
All checks passed!
329 files already formatted           (rc=0)

$ make typecheck
Success: no issues found in 115 source files
Success: no issues found in 2 source files   (rc=0)

$ make test-prompts
PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)   (rc=0)

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY make test-fast
# rc=0; counted equivalent: 2008 passed, 1 skipped in 27.60s

$ bash automation/workflow/preflight.sh   # pre-commit run; rc=0
preflight: 0 fail, 2 warn
  WARN feature worktree has uncommitted changes       (expected pre-commit; clean after commit)
  WARN 19 headless sandbox network denial(s) recorded in .runtime/sandbox-denials.jsonl  (pre-existing)
```

Integration/concurrency suites were not re-run: this gate changes no `src/`, schema, migration,
fixture or benchmark file (docs/tests-only), and the ratchet tests use no DB/network/LLM. The
`docs/thesis` link `FAIL`s and DOCX `WARN` named as worktree artefacts did not appear here
(`make audit` reports 0 fail, 0 warn).

## A7. Candidates for the architect's housekeeping fold (D86-a-D6)

`TECH_DEBT.md` was not edited. Candidates / register notes:

1. **TD-236 remaining note** — `API.md` now covers 52/52 pinned `socius_engine.api.__all__` names
   with source anchors, including the 9th (`DriverLock`) added to the recount; close TD-236 at
   housekeeping (the ratchet test now guards name coverage).
2. **ARCHITECTURE plan-stage viewer wording** — `docs/engineering/ARCHITECTURE.md:289` ("`api` +
   `ui` … `viewer` compose profile only"), `:404` ("TUI viewer"), `:507` ("TUI/trace") and `:555`
   ("TUI is the committed evidence") remain as master-plan/historical design text and are
   explicitly out of scope per D86-a-D3; consider a "Plan documents" banner or a later docs pass if
   those lines are ever read as current state.
3. **Ratchet granularity** — `test_d86a_docs_truth.py` pins API-name presence, the M6 scale pair,
   the listed stale phrases and the `view` wording; it does not validate API.md source-line ranges
   or every README point-in-time claim. A future docs/CI gate could extend the ratchet if line-ref
   drift becomes a recurring issue.
4. **README ownership** — per D86-a-D8 `README.md` remains architect-owned; future docs gates that
   need README edits should keep the README diff on the architect side (this gate's README fixes
   are `23a21b8` on `main`).
5. **Parked `--into-session` flag (TD-229)** — documented in README (accepted but refused) and left
   untouched because D86-a-D1/D7 forbid `src/` edits; remains parked for a future code gate.

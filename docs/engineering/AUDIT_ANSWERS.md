# AUDIT_ANSWERS

Gate: D86-a
Round: D86-a-R1
Status: BLOCKED

Implementer gate: **D86-a** (docs & claims truth pass — docs/tests-only, no `src/` change).
Branch: `feature/d86a-docs-truth` (worktree `.worktrees/d86a-docs-truth`). Contract: `main`
(`docs/engineering/TASKS.md`, `Gate: D86-a`, `ImplementerWrite: —`).

## BLOCKED — README.md truth fixes (D86-a-D1/D2/T1) are denied by the role policy

The gate contract explicitly requires `README.md` edits (`TASKS.md:125-126` D86-a-D1,
`TASKS.md:133-160` D86-a-D2, `TASKS.md:181` D86-a-T1), but the implementer role cannot write
`README.md` under the current contract header and enforcement:

- `docs/engineering/TASKS.md:109` — active gate header is `ImplementerWrite: —`.
- `docs/engineering/WORKFLOW.md:25` — implementer "Never writes ... `README.md`".
- `automation/workflow/prepare-worktree-sandbox.py:37-60` — implementer `ROLE_DENY_WRITE` includes
  `"README.md"`; the generated `.pi/local-sandbox.json` therefore has `README.md` in
  `filesystem.denyWrite`.
- `automation/workflow/check-role-scope.sh:216-224` — for `implementer`, `README.md` is rejected
  unconditionally (it is not covered by the `ImplementerWrite:` allowance, which only applies to
  `benchmarks/results/*`, `benchmarks/evidence/*` and `world/*`); `gate-loop.sh:535` runs this on
  the role delta and stops with `scope_violation`.

Exact command run from the worktree:

```bash
test -w README.md; echo $?            # -> 1 (denied)
test -w docs/engineering/API.md; echo $?      # -> 0 (allowed)
test -w docs/engineering/ARCHITECTURE.md; echo $? # -> 0 (allowed)
```

The blocking approval request was attempted, but the approval queue is outside the sandbox
allowWrite set (the role prompt's command is `node automation/workflow/approvals.mjs request ...`):

```bash
node automation/workflow/approvals.mjs request --role implementer --blocking \
  --question "D86-a requires README.md edits but README.md is deny-listed for the implementer; amend the gate/role policy or assign T1 to the architect" \
  --options "allow-readme,architect-takes-readme,block" --default "block"
# -> EPERM: operation not permitted, open '/Users/marcinnisio/Repos/socius-engine/.runtime/approvals/D86-a.jsonl'
```

`preflight.sh` consequently reports `no pending approvals for D86-a`.

- **Affected file / blocked diff:** `README.md` only; `git diff -- README.md` is empty (no edit
  attempt bypassed the guard). T1/D2 has no diff and no post-fix evidence.
- **Missing evidence:** A1 README diff; the README stale-phrase and scale ratchet assertions are
  written and fail on the unchanged README (5 failed / 4 passed in the new test module); `A6`
  `make test-fast` is red only on those 5 README assertions (5 failed, 2003 passed, 1 skipped).
- **Decision needed from the architect:** either (a) permit implementer `README.md` edits for
  D86-a (update the role/sandbox/scope policy plus the gate header), or (b) take the README truth
  edits into the architect-owned `README.md` housekeeping path. Once either is done, the ratchet
  test module already in this branch goes green with no further code changes.

Proposed README replacements (ready for the architect or for an unblocked implementer; no change
made here):

- `README.md:20`: replace "byte-identical replay only in the replay/mock profile" with the real
  mechanisms — mock backend (`--mock` / `AgentMockInference`) and recorded decision-log replay via
  `SociusEngine.rewind` (D55) / read-only `socius replay` digest verification; note
  `socius replay --into-session` is accepted but refused (TD-229).
- `README.md:43` (M4 row): drop the point-in-time "31 unit tests" count.
- `README.md:45` (M6 row): replace "245 s @ 10.9 % ACTIVE" with "252.73 s @ 9.82 % ACTIVE (mock
  inference; `benchmarks/scale.json`)" (matches the 1000-agent row: `wall_s 252.73`,
  `active_ratio 0.0982`).
- `README.md:105-106`: rewrite the false "Known deviation" as the implemented split — `socius_ro`
  reader / `socius_rw` writer provisioned by `graph.provisioning.provision_role_users`, role
  connections wired in `graph/connection.py:122`, `neo4j` admin reserved for
  migrations/seeding/provisioning/`run_admin_query`; Community lacks RBAC and relies on
  credentials + `READ_ACCESS` (Enterprise grants roles).
- `README.md:135`: reword the quick-start comment — the inference client exists since M4;
  `make run` uses the configured provider and `RUN_GUIDE.md` §6 documents `--mock`.
- `README.md:154`: remove the non-existent `api`/`ui` `viewer` profile claim; `docker-compose.yml`
  services are `neo4j`, `llama-cpp`/`llama-cpp-s2` (`provider` profile) and `worker` (`app`
  profile); the read-only demos live in `examples/` (not a compose service).
- Sweep findings (contradicted by the tree, listed per D2): `README.md:100` says "**no active
  gate**" while `TASKS.md` has D86-a active (architect-owned current-contract block; left for the
  architect); `README.md:24` lists the CLI without `consistency-check` (command exists at
  `src/socius_engine/cli/commands/consistency.py` and README:47 mentions it; incomplete rather
  than false). No same-family stale phrase was found in `docs/guides/RUN_GUIDE.md` (grep clean).

## What was completed in this blocked round

- **A2 (D3) — ARCHITECTURE.md current-state fixes: DONE.** `docs/engineering/ARCHITECTURE.md:6`
  now says `Core milestones M0–M9 accepted; post-submission gates are recorded in
  [DECISIONS.md](DECISIONS.md) and the README gate-status block.`; `:38` and `:386` now name the
  read-only text trace renderer and that `--tui` is accepted and discarded (tree fact:
  `src/socius_engine/cli/commands/view.py:146-153` `del tui`).
- **A3 (D4) — API.md 9 missing names: DONE.** Added accurate entries with source anchors for
  all 9 missing pinned names: `AgentTurnReport` (`docs/engineering/API.md:37-45`,
  `domain/decision.py:151-303`), `ENTRY_POINT_GROUP` (`API.md:67-68`, `adapter_loading.py:50`),
  `unregister_adapter` (`API.md:69-72`, `adapter_loading.py:91-93`), `validate_adapter`
  (`API.md:73-79`, `adapter_loading.py:173-198`), `AbstractEnvironmentAdapter` (`API.md:81-88`,
  `simulation/adapter.py:171-260`), `AdapterProtocolError` (`API.md:89-92`,
  `simulation/adapter.py:107-108`), `AdapterFailure` (`API.md:142-146`,
  `domain/decision.py:472-480`), `DriverLock` (`API.md:318-323`, `api/driver_lock.py:150-244`,
  with `DriverLockError` `:58-66`), `IngressStatus` (`API.md:412-417`,
  `domain/decision.py:440`). Measured coverage: **52/52** `socius_engine.api.__all__` names present
  (pre-gate `main` measurement: 9 missing — `IngressStatus`, `DriverLock`, `ENTRY_POINT_GROUP`,
  `unregister_adapter`, `validate_adapter`, `AdapterProtocolError`,
  `AbstractEnvironmentAdapter`, `AgentTurnReport`, `AdapterFailure`).
- **A4 (D5) — ratchet tests: WRITTEN, README assertions intentionally red pending the blocker.**
  New `tests/unit/test_d86a_docs_truth.py` (9 cases, docs-only, no DB/network/LLM):
  `test_every_pinned_api_name_is_documented_in_api_md` (`:37-42`, passed, 52/52),
  `test_readme_scale_numbers_match_scale_json_1000_agent_row` (`:45-64`, parses `benchmarks/scale.json`
  1000-agent row and the README M6 row; fails on unchanged README 245/10.9 vs 252.73/0.0982),
  `test_readme_stale_phrases_are_gone[...]` (`:67-69`, 4 params, fail on unchanged README),
  `test_architecture_stale_phrases_are_gone[...]` (`:72-74`, 2 params, passed),
  `test_architecture_view_lines_name_text_renderer_and_discarded_tui` (`:77-87`, passed).
  Pre-gate verification against `main` blobs: API.md missing 9 names; README contains all 4 stale
  phrases; ARCHITECTURE contains both stale phrases (`post-submission X2 in progress`,
  `` `view` (TUI) ``).

## Commands / evidence

- Targeted ratchet: `.venv/bin/python -m pytest tests/unit/test_d86a_docs_truth.py -q -o addopts=""`
  → `5 failed, 4 passed in 0.28s`; all 5 failures are README-only (blocker); API + ARCHITECTURE
  assertions pass.
- Fast suite (provider keys unset):
  `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q --tb=no -o addopts=""`
  → `5 failed, 2003 passed, 1 skipped in 26.10s` (same 5 README failures). `make test-fast` with the
  same env unset exits 2 on the same 5 named README tests.
- `make lint` → `All checks passed!` / `329 files already formatted` (rc=0).
- `make typecheck` → `Success: no issues found in 115 source files` / `Success: no issues found in 2 source files` (rc=0).
- `make audit` → `audit: 0 fail, 0 warn, 12 info` (rc=0; in this worktree the thesis-link FAIL/DOCX WARN checkout artefacts named by the role prompt did not appear).
- `make test-prompts` → `PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)` (rc=0).
- `bash automation/workflow/preflight.sh` → `preflight: 0 fail, 2 warn` (rc=0; warns: uncommitted changes before commit and the pre-existing 19 headless sandbox network denials).
- `git diff --name-only main -- src benchmarks world migrations scenarios Makefile pyproject.toml uv.lock tools automation .pi` → empty (no `src/`/benchmark/world/migration/scenario/tooling/dependency change; zero provider arms). Prompt surface unchanged (`git diff main -- src world tools` empty).

## Scope / files changed in this round

`docs/engineering/ARCHITECTURE.md`, `docs/engineering/API.md`,
`tests/unit/test_d86a_docs_truth.py` (new), `docs/engineering/AUDIT_ANSWERS.md`. No `src/`,
`benchmarks/`, `world/`, `migrations/`, `scenarios/`, `Makefile`, dependency, `TASKS.md`,
`BACKLOG.md`, `TECH_DEBT.md` or DOCX edit. `README.md` is untouched because of the blocker above.

Subagents used: **`impl-docs`** (`agentScope="both"`, `confirmProjectAgents=false`) for the
`ARCHITECTURE.md` and `API.md` edits only; the lead reviewed the diff, wrote the ratchet test module
and this evidence. No `worker`/`tester` was dispatched.

## A7 — candidates for the architect's housekeeping fold (TECH_DEBT untouched)

1. **Role-policy mismatch (blocker):** `README.md` is architect-owned and deny-listed for the
   implementer, yet D86-a-D1/D2/T1 assign README truth edits to the implementer; consider a
   gate-scoped `README.md` allowance (or keep README edits architect-only in future docs gates).
2. **TD-236 recount:** API.md now documents all 52 `api.__all__` names including the 9 listed here
   (`DriverLock` is the 9th); the remaining TD-236 note is that `IngressStatus` and some names are
   not referenced by name in tests.
3. **README:100 stale current-contract text:** "no active gate" is now false while D86-a is active;
   this block is architect-owned and should be refreshed in housekeeping.
4. **README:24 CLI list:** omits `consistency-check` even though the command exists and README:47
   documents it; fix opportunistically with the blocked README edits.

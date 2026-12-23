# AUDIT_ANSWERS

Gate: D85
Round: D85-R1
Status: READY_FOR_AUDIT

Implementer gate: D85 (workflow trust hardening + loop robustness — external workflow-harness review
triage). Branch: `feature/d85-workflow-trust` (worktree `.worktrees/d85-workflow-trust`).
Baseline: `main` `b8f87ad` / branch parent `3879576` (`git merge main --no-edit` before the final
test/commit → `Already up to date.`).
Subagents used: `impl-tooling` (`agentScope="both"`, one dispatch; authored the workflow/sandbox/
test changes listed below). The lead authored the `WORKFLOW.md` trust-model/header text and the
small `seatbelt.ts`/`bubblewrap.ts` comment/guardPaths alignment, reviewed the whole diff, ran all
verification commands, and wrote this file.

Gate feature firing counts (recorded sample; zero is a negative result):
- **D2 policy/negative guard: 5/5 agent-level targets blocked** (`bin/pi`, `settings.json`,
  `models-store.json`, `trust.json`, `extensions/foo.ts`), including under a permissive
  `allowWrite` that re-adds the agent dir; tool-layer test PASS + structural Seatbelt policy check
  PASS; the kernel-enforced negative probe is committed for host/CI execution (nested-Seatbelt
  environment-blocked here, see Environment-limited commands).
- **D3 WorkflowWrite enforcement fired**: sandbox policy cases for 3 roles (implementer/cleaner
  allowed with full header, auditor still denied; partial header keeps `.pi` denied); scope check
  denied 2 roles without the header, allowed 2 with it, denied auditor; merge-gate refused 2
  undeclared/partial deltas and passed 1 covered branch.
- **D4 persisted cap fired**: `remediation_rounds=1, steps=3` persisted in `status.json`; resume
  with `--max-rounds 1` stopped at `max-rounds` without a second remediation (1 case).
- **D5 shared key/phase fired**: gate id `G 9(x)` maps to `G_9_x_-feature` on both sides (1 case);
  stale `Branch:` header still resolves `T10-cleanup` from the real `chore/*` worktree (1 case).
- **D6 explicit `--by` fired**: missing `--by` refused (1), `--by cleaner` refused (1),
  `PI_ROLE=architect` accepted (1) — 3 cases.
- **Provider arms: 0** (negative result per D85-D7 — harness/docs/tools/tests-only, no provider pair;
  manifest unchanged, no `src/`, `benchmarks/`, `world/`, `migrations/`, `scenarios/`, `tests/`
  change).

## A1. D2 — Sandbox `~/.pi/agent` write surface

Diff:
- `automation/workflow/prepare-worktree-sandbox.py:266-272` — role policy `allowWrite` is now
  `[workdir, gitdir, "/tmp"]` (removed `~/.pi/agent`).
- `automation/workflow/sandbox-config.mjs:191` — default template `allowWrite: [".", "/tmp"]`.
- `docs/guides/local-sandbox.example.json:37-40` — example `allowWrite` is `[".", "/tmp"]`.
- `.pi/extensions/local-sandbox/index.ts:148` — `DEFAULTS.filesystem.allowWrite` is `[".", DEFAULT_TMP]`.
- `.pi/extensions/local-sandbox/index.ts:182-194` — `guardPaths` now protects `profileDir`,
  `extensions/local-sandbox.json`, `bin`, `settings.json`, `models-store.json`, `trust.json`,
  `extensions/` and the project policy; `refresh()` appends these to layer-2 `denyWrite` and the
  kernel backends emit them last after every allow.
- `.pi/extensions/local-sandbox/index.ts:761-775` — unchanged `write`/`edit` tool_call gate uses
  `denyWrite` then `allowWrite`, so the new guard paths block tool writes as well as shell writes.
- `.pi/extensions/local-sandbox/lib/backends/seatbelt.ts:98-101` and
  `.pi/extensions/local-sandbox/lib/backends/bubblewrap.ts:192-194` — emit `policy.guardPaths` last
  (the old kernel-only duplicate of `extensions/` was removed; `guardPaths` now owns it).
- `.pi/extensions/local-sandbox/README.md:69-85` — self-protection list/allowWrite example updated.

Tests:
- `automation/tests/test-sandbox.ts:351` `sandbox: default policy omits ~/.pi/agent allowWrite and
  guards agent files (tool layer)` — checks default allowWrite, all 5 guardPaths, tool-layer block
  for all 5 target files under a permissive `allowWrite`, and a normal worktree write allowed.
- `automation/tests/test-sandbox.ts:828` `backend: guard paths deny agent-level writes (macOS
  Seatbelt / Linux bubblewrap)` — kernel negative probe for all 5 targets with original contents
  unchanged and a normal root write allowed (committed for host/CI; nested-Seatbelt skip below).
- `automation/tests/test-workflow.sh` `D85 sandbox-config allowWrite excludes ~/.pi/agent` and the
  role policy assertions (`automation/tests/test-workflow.sh:208-210`).

Command + output (temporary standalone policy/Seatbelt-profile structural check, no repo edit):
```text
$ node --experimental-transform-types /tmp/d85-policy-check.mjs
PASS  D85 sandbox policy: ~/.pi/agent removed from allowWrite; guardPaths block bin/settings/models/trust/extensions even under permissive allowWrite; Seatbelt profile denies them after allow
```
The tool-layer test also passed in the partial `test-sandbox.ts` run below before the pre-existing
loopback-bind environment failure.

## A2. D3 — Enforcement-script deny + `WorkflowWrite:` header

Diff:
- `automation/workflow/prepare-worktree-sandbox.py:37-86` — implementer and cleaner deny lists add
  `automation` and `.pi`; auditor adds `.pi` (already denied `automation`).
- `automation/workflow/prepare-worktree-sandbox.py:134-137,273-282` — new `workflow_write_allow()`
  reads `WorkflowWrite:` from main's `TASKS.md` with the same comma-separated semantics as
  `ImplementerWrite:`; implementer gets `ImplementerWrite` + `WorkflowWrite`, cleaner gets
  `WorkflowWrite`, auditor gets neither.
- `automation/workflow/check-role-scope.sh:48,90-93,220-232,245-255` — reads `WorkflowWrite:` from
  main's `TASKS.md`; implementer and cleaner deny `automation/*`/`.pi/*` unless
  `workflow_path_allowed`; auditor remains limited to `AUDIT_REPORT.md` (so `.pi` denied).
- `automation/workflow/merge-gate.sh:84-104,157-171` — reads `WorkflowWrite:` from main's `TASKS.md`
  (empty/`-`/`—` means none), computes `merge-base(main, branch)..branch`, and refuses any branch
  delta touching `automation/**` or `.pi/**` not covered by each declared path; runs regardless of
  whether the branch contains main.
- `docs/engineering/WORKFLOW.md:388-395,465-468,762-769` — documents the `WorkflowWrite:` header,
  semantics, which roles honour it, and merge-gate enforcement. The `TASKS.md` header guidance copy
  is architect-owned (the implementer must not edit `TASKS.md`); handed off to the architect for the
  housekeeping fold — same pattern as D84.

Tests (`automation/tests/test-workflow.sh`):
- `D85 WorkflowWrite policy exception: implementer/cleaner allowed automation+.pi, auditor still
  denied; partial header keeps .pi denied` (`:959-999`).
- `D85 role scope: automation/.pi denied without WorkflowWrite, allowed with it, .pi still denied
  with partial header` (`:1001-1060`) including auditor still denied.
- `D85 merge-gate refuses undeclared automation/.pi branch delta and passes with WorkflowWrite`
  (`:1062-1118`) — no header fails, `WorkflowWrite: automation` fails for `.pi`, full
  `WorkflowWrite: automation, .pi` passes.

Command + output (selected from `bash automation/tests/test-workflow.sh`):
```text
PASS  D85 WorkflowWrite policy exception: implementer/cleaner allowed automation+.pi, auditor still denied; partial header keeps .pi denied
PASS  D85 role scope: automation/.pi denied without WorkflowWrite, allowed with it, .pi still denied with partial header
PASS  D85 merge-gate refuses undeclared automation/.pi branch delta and passes with WorkflowWrite
All workflow script tests passed.
```

## A3. D4 — Persisted remediation cap

Diff:
- `automation/workflow/gate-state.mjs:85-101` — persists numeric `remediation_rounds` and `steps`
  (flags `--remediation-rounds`/`--remediation_rounds`, `--steps`; also maps `--exit-code` to
  `exitCode`); `--reset` clears them unless explicitly passed.
- `automation/workflow/gate-loop.sh:166-170` — `write_state` always forwards the current counters.
- `automation/workflow/gate-loop.sh:177-203,398-400` — `load_persisted_counters` reads
  `status.json` only when its `gate` matches the current gate id; a new gate id starts at 0.
- `automation/workflow/gate-loop.sh:495,498` — increments before each `run-remediate` /
  `run-cleanup-remediate`; `steps` increments after each role step as before; counters are written
  on every state update.
- `automation/workflow/gate-loop.sh:430-435` — startup `--reset` clears other state but preserves
  the loaded counters via `write_state`; direct `gate-state set --reset` clears them.

Tests (`automation/tests/test-workflow.sh`):
- `D85 persisted remediation cap: remediation_rounds/steps survive resume and --max-rounds trips
  without another remediation` (`:1130-1159`) — asserts persisted `status.json`
  `remediation_rounds=1, steps=3`, then resume with `--max-rounds 1` ends at `status=max-rounds`
  with still one `implementer/remediate` run (no restart from zero).
- `D85 gate-state: persists counters/exitCode, --reset clears counters (explicit values kept), snake
  alias works` (`:1161-1186`).
- `D85 new gate id starts persisted counters at 0` (`:1188-1202`).

Command + output:
```text
PASS  D85 persisted remediation cap: remediation_rounds/steps survive resume and --max-rounds trips without another remediation
PASS  D85 gate-state: persists counters/exitCode, --reset clears counters (explicit values kept), snake alias works
PASS  D85 new gate id starts persisted counters at 0
```

## A4. D5 — Shared state-dir derivation + real phase

Diff:
- `automation/workflow/gate-key.mjs:11-13,23-38` (new) — single exported `sanitizeGate` plus direct
  CLI invocation.
- `automation/workflow/gate-supervisor.mjs:25,117-120` — imports the shared `sanitizeGate` for state,
  approvals and log paths.
- `automation/workflow/gate-loop.sh:121-128` — computes `gate_key` through `gate-key.mjs` (POSIX
  `sed -E` fallback only if node/the helper is unavailable) and no longer rewrites spaces to
  hyphens before keying.
- `automation/workflow/gate-supervisor.mjs:75-85,109-115` — reads `Worktree:` from `TASKS.md` when
  no `--worktree` is given and derives the phase from the worktree's actual `HEAD` branch before
  falling back to `Branch:`.

Tests (`automation/tests/test-workflow.sh`):
- `D85 gate-key: gate id G 9(x) maps to the same G_9_x_-feature state dir in loop and supervisor`
  (`:1204-1224`).
- `D85 real phase: stale Branch: header does not change the phase when the worktree branch is
  chore/*` (`:1226-1246`).

Command + output:
```text
PASS  D85 gate-key: gate id G 9(x) maps to the same G_9_x_-feature state dir in loop and supervisor
PASS  D85 real phase: stale Branch: header does not change the phase when the worktree branch is chore/*
```

## A5. D6 — `approvals.mjs answer` requires explicit `--by`

Diff:
- `automation/workflow/approvals.mjs:218-220` — `const by = opts.by || process.env.PI_ROLE; if (!by)
  fail(...)`; non-architect still refused; usage comment updated at `:12-13`.
- Call sites pass `--by architect`: `.pi/prompts/approvals.md:15`, `.pi/prompts/run-gate.md:44`,
  `.pi/roles/architect.md:47` (prose :88-89), `docs/engineering/WORKFLOW.md:194,197`, and the
  conductor hint `automation/workflow/gate-loop.sh:456`.

Tests (`automation/tests/test-workflow.sh:1120-1129`):
- `D85 approvals answer: missing --by fails, non-architect fails, PI_ROLE=architect succeeds`.

Command + output:
```text
PASS  D85 approvals answer: missing --by fails, non-architect fails, PI_ROLE=architect succeeds
```

## A6. D1 — Trust-model paragraph

`docs/engineering/WORKFLOW.md:208-213` states: merge approval is a record written by the trusted
architect agent under explicit owner instruction or recorded standing delegation; `--by human` is a
self-declaration, not authentication; nothing technical blocks a bare `git merge` and
`merge-gate.sh --require-human-approval` (run by the conductor) is the only enforcement; the harness
assumes cooperative LLM roles and the sandbox is defence in depth, not a jail; signed approval is
parked in `BACKLOG.md` § D85-a.

## A7. Scope proof (D7, D8)

- `git diff --name-only main...HEAD` (after the branch commit) touches only `.pi/`, `automation/`,
  `docs/engineering/WORKFLOW.md`, `docs/engineering/AUDIT_ANSWERS.md`,
  `docs/guides/local-sandbox.example.json`; 0 files under `src/`, `benchmarks/`, `world/`,
  `migrations/`, `scenarios/`, Python `tests/`, `Makefile`, `pyproject.toml`, `uv.lock`,
  `docs/thesis`, DOCX, schema or dependencies.
- Manifest unchanged: no engine prompt/schema/fixture/`src/` change; prompt manifest inputs
  untouched. Zero provider arms.
- D85 cleanup-skip eligible per D84-D1 (no qualifying path touched), so no cleanup cycle is opened
  after PASS+merge.
- `TECH_DEBT.md` untouched (D85-D8); candidates/housekeeping are handed off below.

## A8. Commands and outputs

Green commands run from the worktree (after merging `main` and before the branch commit):
```text
$ bash automation/tests/test-workflow.sh
... all existing PASS lines ...
PASS  D85 sandbox-config allowWrite excludes ~/.pi/agent
PASS  D85 WorkflowWrite policy exception: implementer/cleaner allowed automation+.pi, auditor still denied; partial header keeps .pi denied
PASS  D85 role scope: automation/.pi denied without WorkflowWrite, allowed with it, .pi still denied with partial header
PASS  D85 merge-gate refuses undeclared automation/.pi branch delta and passes with WorkflowWrite
PASS  D85 approvals answer: missing --by fails, non-architect fails, PI_ROLE=architect succeeds
PASS  D85 persisted remediation cap: remediation_rounds/steps survive resume and --max-rounds trips without another remediation
PASS  D85 gate-state: persists counters/exitCode, --reset clears counters (explicit values kept), snake alias works
PASS  D85 new gate id starts persisted counters at 0
PASS  D85 gate-key: gate id G 9(x) maps to the same G_9_x_-feature state dir in loop and supervisor
PASS  D85 real phase: stale Branch: header does not change the phase when the worktree branch is chore/*
All workflow script tests passed.

$ node automation/tests/test-prompt-consistency.mjs
PASS  prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)

$ make audit
audit: 0 fail, 0 warn, 12 info
INFO dead-ref           1512 path-like tokens checked in 31 docs; 26 allowlisted/historical
INFO gate-status        README gate-status block matches 119 closed gates README.md

$ make lint
All checks passed!
323 files already formatted

$ make typecheck
Success: no issues found in 115 source files
Success: no issues found in 2 source files

$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1950 passed in 8.35s

$ bash automation/workflow/preflight.sh
preflight: 0 fail, 2 warn
```

Environment-limited commands (named skips, not code failures; see WORKFLOW § "CI-only verifications"):
- **`make test-sandbox`** — the worktree has no `node_modules` (shared `.runtime/node-toolchain` is
  absent) and npm registry access is denied in the role sandbox:
  ```text
  $ make test-sandbox
  npx --yes tsx automation/tests/test-sandbox.ts
  npm error code E403
  npm error 403 403 Forbidden - GET https://registry.npmjs.org/tsx
  ```
  Running the same suite directly with the host node (`node --experimental-transform-types
  automation/tests/test-sandbox.ts`, with a temporary symlink only to the Pi install `node_modules`
  for `typebox` and removed afterwards) passes the new tool-layer test
  `PASS  sandbox: default policy omits ~/.pi/agent allowWrite and guards agent files (tool layer)`
  and then stops at the pre-existing proxy loopback-bind test:
  `Error: listen EPERM: operation not permitted 127.0.0.1` (agent bash runs in proxy-mode
  Seatbelt). The nested-Seatbelt kernel probe is likewise environment-blocked inside the role
  sandbox; the new backend guard test is committed and runs on host/CI, and its policy/profile
  structure was independently verified by the temporary structural check in A1.
- **`make typecheck-extensions`** — same missing offline npm toolchain / registry denial:
  ```text
  $ make typecheck-extensions
  npm error code E403
  npm error 403 403 Forbidden - GET https://registry.npmjs.org/@types%2fnode
  ```
  `automation/tests/test-sandbox.ts` was additionally parsed and executed by Node 22
  `--experimental-transform-types` (syntax/type stripping) up to the environment-bound proxy test;
  the committed strict `tsc` run is CI/host-verified once `typescript/@types/node/typebox` are
  installed by the CI step.

## Housekeeping handoff (architect, cleanup skipped per D84-D1)

- **TASKS.md header guidance (D85-D3):** `TASKS.md` is architect-owned and hard-denied to the
  implementer, so the matching `WorkflowWrite:` header-guidance line was not added to `TASKS.md`.
  `WORKFLOW.md:388-395,465-468` records the rule and the same note pattern as D84; the architect
  should fold the `WorkflowWrite:` header guidance into the housekeeping commit.
- **Candidate (non-blocking, D85-D8):** `.runtime/node-toolchain` is absent on this host, so
  `make test-sandbox` and `make typecheck-extensions` need a networked host/CI warm as documented
  by `worktree.sh`; not a code defect.

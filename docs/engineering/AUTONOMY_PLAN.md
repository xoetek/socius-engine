# Autonomy plan — architect-only interaction

Goal: the human interacts only with the **architect**. Implementer, auditor, and cleaner are launched
and supervised automatically; any decision they need goes to the architect for approval. The final
merge into `main` remains either manual or explicitly approved by the human before the architect runs it.

Status legend: `[x]` done, `[~]` in progress, `[ ]` not started.

## Current status (working tree)

- [x] **Phase 0 — baseline**: dirty vendor/script refactor and directory restructure committed; see
  `docs/REPO_MAP.md`; provenance headers and strict clean-tree guard are in place.
- [~] **Phase 1 — hardening**: subagent trust check fixed to fail closed headless; role-scope guard,
  headless role runner and conductor scope checks added; cross-platform notifier added.
- [~] **Phase 2 — conductor**: detached `gate-supervisor.mjs` + `gate-state.mjs` added with status/events/
  pause/resume/stop; `gate-loop.sh` drives feature/cleanup loops and stops before merge; lock/status/dry-run/
  once/timeout/budgets added; merge-approval binding done; crash recovery still open.
- [x] **Phase 3 — architect approval broker**: approval queue CLI, decision classes, prompts/template wiring,
  `/continue-gate`/`/merge-gate`, `/gate-status`, `gate-watch.ts` wake-on-event, and human-only
  merge approval bound to gate/branch/HEAD are in place with tests.
- [~] **Phase 6 — notifications**: notifier, role-settle and conductor events work; deduplication/cooldown,
  richer payloads and mocked-platform tests are in place; gate-merged event still open.
- [~] **Pre-work gate**: open — do not start project work until the checklist below is green.
- [~] Phases 4, 5 and 7: implementation and tests largely complete; real-`pi` e2e validation and prompt/doc consistency check remain.

---

## Pre-work gate — before starting project work

Security, sandbox and validation work that must be finished before autonomous/project work starts.
This section is the go/no-go list; the detailed phase items below remain the implementation roadmap.

- [x] **Usable WSL2 host on Windows**: Ubuntu WSL2 verified on this host with Linux `pi`, `uv`,
  `node`, `bwrap`, Docker socket, Pi auth and repo trust.
- [~] **Real-`pi` end-to-end validation**: real headless architect smoke passed with the provider
  (`run-role.sh architect ...` exit 0, model reply logged, no tools/files touched). Still to run: the
  full interactive architect `/run-gate` detached journey (keep conversing, `gate-watch` wake-up,
  approval pause → answer → resume, pause/stop, merge-ready) with real implementer/auditor sessions;
  that executes a live gate, so it waits for explicit go-ahead.
- [x] **Cross-platform sandbox/network CI matrix**: workflow-scripts matrix runs policy/proxy +
  `gate-watch` tests on Ubuntu/macOS/Windows; backend smoke tests cover Linux bwrap filesystem +
  `--unshare-net` / proxy Unix-socket relay / raw-TCP fail-closed and macOS Seatbelt filesystem +
  proxy-allowlist/raw-TCP fail-closed. Proxy unit tests cover loopback allowlist, deny precedence,
  ask failure, CONNECT, session cache and Unix-socket relay.
- [x] **Extension tests and typecheck**: `automation/tests/test-workflow.sh` covers worktree env/safe
  loader/sandbox-config/conductor/guards/merge approval; `automation/tests/test-sandbox.ts` (CI via
  `npx tsx`) covers policy, proxy allow/deny/ask-failure/CONNECT/relay, Linux bwrap/macOS Seatbelt
  filesystem+network smoke, subagent trust/approval bridge/output cap, `gate-watch` and `role-notify`;
  CI runs esbuild syntax parse, strict `tsc --strict` with Pi stubs (`make typecheck-extensions`) and shellcheck.
- [x] **Headless network approval policy**: pre-approved `allowDomains` works; headless denials are
  recorded in `.runtime/sandbox-denials.jsonl` and as pending `.runtime/approvals/<gate>.jsonl` requests
  (role `sandbox`, default `deny`), with tests. Answering the queue does not auto-grant; update policy or
  rerun explicitly.
- [x] **Tighter autonomous network/filesystem defaults**: default `envDeny` strips `*_API_KEY`,
  `*_TOKEN`, `*_SECRET`, `AWS_*`, `GH_TOKEN`, `GITHUB_TOKEN`; provider keys are explicitly exempted via
  `envAllow` by default for sandboxed provider arms; `denyRead` now covers `.env`, `*.local.env`,
  `.env.local` and `~/.pi/agent/auth.json`; `sandbox-config.mjs` derives `allowDomains` from `.env`
  plus example config.
- [x] **Narrow loopback access**: proxy mode now allows localhost only on explicit `allowLoopbackPorts`
  (default Neo4j 7687/7688, Browser 7474; proxy port auto-added; the Docker TCP relay/port 2375 was retired
  in D31 in favour of the exact-path `allowUnixSockets` allowlist); Seatbelt proxy profile and
  proxy decision path enforce it, with Linux/macOS backend smoke tests. (`allow`/`ask` direct variants remain
  intentionally governed by their selected mode.)
- [x] **Enforce kernel sandbox for autonomy**: `run-role.sh` guard + `preflight --autonomy` enforce
  Seatbelt/bwrap/WSL2 refusal; cross-platform refusal/override tests in `test-workflow.sh`.
- [x] **Threat-model note**: documented in `.pi/extensions/local-sandbox/README.md`.

---

## Phase 0 — baseline and repository hygiene

- [x] Commit the pending extension/script work coherently, including `automation/workflow/_common.sh`,
  `.pi/extensions/local-sandbox/lib/policy.ts`, `lib/backends/*`, and `lib/linux-netns-relay.mjs`.
- [x] Restructure workflow scripts into `automation/{workflow,runtime,tests}/`, benchmark harness into
  `benchmarks/harness/`, trace viewer into `tools/`, and document the layout in `docs/REPO_MAP.md`.
- [x] Add a clean-tree check to CI/preflight that fails if tracked `.pi/` or `automation/` files are modified
  or required extension modules are untracked (preflight covers this; CI clean-tree guard is in place).
- [x] Add provenance/licence headers or confirmation for vendored `.pi/extensions/local-sandbox` and
  `.pi/extensions/subagents`.
- [x] Confirm no duplicate extension copies exist in `~/.pi/agent/extensions` and `.pi/extensions`
  (`preflight.sh` checks this; strict with `--autonomy`).

## Phase 1 — headless role execution and safety basics

- [x] Add `automation/workflow/run-role.sh`:
  - resolves contract/worktree like `automation/workflow/role.sh`;
  - builds the scoped role prompt from `.pi/prompts/` and runs `pi` headless (`--mode json -p`);
  - writes JSONL logs under `.runtime/logs/<gate>/`;
  - supports timeout and dry-run;
  - reports the evidence-file status after completion.
- [x] Add `automation/workflow/check-role-scope.sh <role> [base]`:
  - checks a role's diff against its forbidden paths;
  - catches contract/audit/source boundary violations before merge;
  - intended to be called by the conductor and/or CI.
- [x] Fix `.pi/extensions/subagents/index.ts` so untrusted project agents are refused in non-interactive
  runs instead of silently skipping confirmation.
- [~] Add non-interactive network approval policy for subagents/roles:
  - use `allowDomains` for pre-approved provider hosts;
  - otherwise consult the architect approval queue;
  - record a visible failure/reason instead of silently hanging or denying without explanation;
  - strip secrets from headless shell env via `envDeny` and keep `requireKernelSandbox`/WSL2 mandatory
    for autonomous runs (see Pre-work gate).
- [x] Add a role-scope hook/check to the conductor before continuing/merge.

## Phase 2 — conductor / gate loop

- [x] Add `automation/workflow/gate-loop.sh` (or `tools/gate_loop.py`) implementing:
  1. resolve active gate/worktree/branch from `TASKS.md`;
  2. run implementer → wait for `AUDIT_ANSWERS.md: READY_FOR_AUDIT`;
  3. run auditor → parse `AUDIT_REPORT.md`;
  4. on `PASS` + `Ready for merge: yes`: stop for human merge approval;
  5. on `FAIL` / `PARTIAL`: feed remediation report to implementer `/remediate`, up to a configured limit;
  6. after merge: create chore worktree and run cleaner;
  7. run cleanup auditor;
  8. on cleanup `PASS`: stop for human merge approval;
  9. on `BLOCKED`, conflict, repeated failure, timeout, or budget exhaustion: stop and notify the architect.
- [x] Add single-run lockfile per gate/worktree.
- [x] Add background conductor (`gate-supervisor.mjs` + `gate-state.mjs`): detached start, status/events,
  pause/resume/stop, wait; gate-loop writes atomic `status.json` + `events.jsonl`.
- [x] Add `gate-watch.ts` Pi extension: status bar progress + wake architect only on actionable events,
  so the human can converse with the architect while roles run.
- [x] Add `gate-loop status` / `--once` / `--dry-run` and evidence/git-state recovery (resume = re-run).
- [~] Add budgets: max remediation rounds, max steps, wall-clock timeout done; turn/token/cost/log-size caps open.
- [x] Keep `automation/workflow/merge-gate.sh` as the deterministic predicate; the conductor never merges/pushes itself.
- [~] Bind merge approval to gate + branch + audited commit and reject stale approval reuse:
  pending approvals now block `merge-gate.sh`; explicit human-approval token/reuse check still open.

## Phase 3 — architect as approval broker

- [x] Add canonical approval queue (`automation/workflow/approvals.mjs`, `.runtime/approvals/<gate>.jsonl`) with
  structured requests: id, role, gate, question, options, default, blocking, context.
- [x] Define decision classes in `docs/engineering/WORKFLOW.md`:
  - auto-approved by policy (normal runs, remediation retries, non-destructive cleanup candidates);
  - architect-approved (waivers, scope clarifications, cleanup deletion decisions, retry extension);
  - human-only (final merge/push, force-push, conflict resolution, outside-gate changes).
- [x] Update role prompts so implementer/auditor/cleaner ask the architect, never the human:
  - cleaner clarification questions go through the approval queue and default to `candidate`/no deletion;
  - architect owns answering/escalating approval requests.
- [x] Add architect templates: `/run-gate`, `/continue-gate`, `/merge-gate`, `/approvals`, `/gate-status`.
- [x] Update `.vscode/tasks.json` so the primary human task is “start architect”; subordinate roles are
  launched by the conductor (manual fallback tasks retained).

## Phase 4 — autonomy safety and role boundaries

- [x] Generate role-specific sandbox policies in `automation/workflow/prepare-worktree-sandbox.py` (where compatible
  with `git merge main`) so forbidden contract/evidence/source files are deny-written for implementer/auditor/cleaner.
- [x] Add pre-commit or conductor checks for contract-file integrity (TASKS/BACKLOG/AUDIT_REPORT/TECH_DEBT): `check-role-scope.sh` runs after every conductor step; role sandbox policy adds kernel-level denyWrite.
- [x] Add a kill/pause switch and a clear “paused because approval needed” state (`gate-supervisor.mjs pause/resume/stop`, `awaiting-approval`).
- [x] Ensure auditor independence: auditor never merges, never edits source, and reports actual commit (`check-role-scope.sh` + role policy + `merge-gate.sh` audit-report commit/HEAD checks).

## Phase 5 — sandbox cross-platform readiness

> See the **Pre-work gate** above for the security/network hardening items that must be green before
> project work starts (CI matrix, headless approvals, `envDeny`/`denyRead`, loopback narrowing, threat model).

- [~] **Linux**: exercise and test the bubblewrap backend on a real Linux host:
  - read/write/denyRead/denyWrite, `--unshare-net`, `/proc`, proxy mode relay and raw-TCP fail-closed
    covered in `test-sandbox.ts`; symlink/temp-dir edge cases still open.
- [~] **Windows**:
  - keep native Windows at layer-2-only + explicitly unconfined shell (documented);
  - autonomous runner now refuses native Windows without usable WSL2/bwrap unless
    `--allow-unsandboxed`/`PI_ALLOW_UNSANDBOXED=1` is passed; `preflight --autonomy` matches;
  - still verify WSL2 re-exec end-to-end (pi, uv, bwrap, Docker, auth) on a real Windows+WSL host.
- [x] **macOS**: keep Seatbelt verification and add regression coverage for the vendored policy code (profile grammar, filesystem and proxy network smoke in `test-sandbox.ts`).
- [x] Automate `/sandbox test` equivalent in preflight and CI (`test-sandbox.ts` policy/proxy/backend tests in `make test-sandbox`).
- [x] Add unit tests for `lib/policy.ts` (POSIX/Windows paths, globs, symlinks, case sensitivity,
  project config walk-up) in `test-sandbox.ts`.
- [x] Make provider allowlist portable instead of hardcoding only `api.deepseek.com`;
  `automation/workflow/sandbox-config.mjs` derives hosts from `.env`/`--allow-host` and
  `docs/guides/local-sandbox.example.json` is the machine policy template.
- [~] Add platform CI matrix: workflow-script matrix (macOS/Ubuntu/Windows) done; sandbox backend matrix
  (bwrap + userns, layer-2 smoke, WSL2 if available) still open.
- [x] Detect duplicate extension copies and warn/fail (`preflight.sh`, strict under `--autonomy`).
- [x] Verify proxy mode fail-closed behavior for SSH/raw TCP and document remaining limits (`test-sandbox.ts` raw-TCP deny/proxy tests; README threat model/limits).

## Phase 6 — cross-platform notifications

- [x] Add `automation/workflow/notify.mjs` zero-dependency cross-platform notifier:
  - macOS: `SociusNotifier.app`/terminal-notifier or `osascript` fallback;
  - Linux: `notify-send` fallback;
  - Windows: PowerShell balloon notification fallback;
  - all: terminal OSC 777 when attached to a TTY;
  - `PI_NOTIFY=0` / `PI_NOTIFY_DESKTOP=0` disable switches.
- [x] Update `.pi/extensions/role-notify.ts` to call the shared notifier and keep `PI_ROLE_SOUND`/suppression.
- [~] Add conductor/loop notification events: approval needed, blocked, merge-ready, role failure,
  audit verdict, cleanup ready done; gate merged and richer payload/dedup still open.
- [x] Add deduplication/cooldown (`PI_NOTIFY_STATE`, `PI_NOTIFY_COOLDOWN`), useful payload (gate/branch/verdict/next action), optional macOS sound (`--sound`).
- [x] Add notifier tests with mocked platform commands (dedup, sanitization, OSC and darwin/linux/win32 dispatch).

## Phase 7 — extension and conductor tests / CI / docs

- [x] Add TypeScript syntax/typecheck and extension smoke tests for `.pi/extensions/**` (esbuild parse, strict tsc with stubs, tsx smoke tests).
- [x] Add tests for `subagents` trust check, approval bridge, output caps, abort handling (trust fail-closed, approval bridge cache/cleanup, UTF-8 output caps and SIGTERM→SIGKILL abort wiring covered).
- [x] Add shellcheck for `automation/**/*.sh` after `_common.sh` extraction (CI `shellcheck` job).
- [~] Add conductor integration tests with fake roles: `automation/tests/test-workflow.sh` covers
  pass, fail→remediate→pass, approval pause, cleanup pass, detached start/wait/status/events,
  detached approval resume, pause/stop, scope violation; blocked/timeout cases open.
- [x] Extend `automation/workflow/preflight.sh` with clean-tree, extension completeness, sandbox capability, headless
  readiness, duplicate-extension and provider reachability checks; `preflight --autonomy` added.
- [~] Update `WORKFLOW.md`, role prompts, slash templates, and README platform docs to match the automated loop
  (conductor/approval queue/templates/preflight done; platform docs and merge-gate template still open).
- [x] Add `automation/tests/test-workflow.sh` + `make test-workflow` + CI matrix job (Ubuntu/macOS/Windows).
- [x] Reduce prompt/doc duplication or add a consistency check (`automation/tests/test-prompt-consistency.mjs`, wired into preflight/CI).

## Definition of done

The human opens the architect session, states a goal, and the architect drives implementer → auditor →
remediation → cleaner → cleanup-audit automatically. The only human prompts are architect approval
requests and the final merge approval; everything else is auto-run or auto-routed to the architect.

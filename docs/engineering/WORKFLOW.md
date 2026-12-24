> **How we run the agent loop — optional for contributors.** This file and the `automation/workflow/`
> scripts describe the multi-agent architect / implementer / auditor / cleaner loop used to build the
> thesis; they are **not** required to build, test or run `socius-engine` (see the README local dev
> loop). The workflow files stay at their current paths because the scripts and `.pi` configuration
> reference them here. The **human owner is the final authority**: the architect merges and pushes
> only after explicit human approval via `merge-gate.sh --require-human-approval`, and no other role
> merges or pushes.

# Workflow — architect, implementer, auditor, cleaner

This is the operating contract for multi-agent work on `socius-engine`. The active product contract is
still [`TASKS.md`](TASKS.md); this file defines **who may write what** and how the roles hand
off. If the two disagree about scope, `TASKS.md` wins; if they disagree about ownership, this file
wins.

The repo already uses a two-role audit loop (`docs/engineering/AUDIT_ANSWERS.md` by the implementer,
`docs/engineering/AUDIT_REPORT.md` by the auditor). This workflow adds an explicit architect and an
event-driven cleaner, without duplicating the existing state files.

## Roles

| Role | Agent file | Writes | Never writes |
|---|---|---|---|
| **Architect** | `.pi/roles/architect.md` | `docs/engineering/TASKS.md`, `docs/engineering/BACKLOG.md`, `docs/engineering/WORKFLOW.md`, `docs/engineering/TECH_DEBT.md` (review only), worktree metadata, `README.md` milestone/status row (housekeeping with the gate's merge record); merge/push after human approval | source, tests, benchmark artefacts, the DOCX; no force-push/conflict resolution |
| **Implementer** | `.pi/roles/implementer.md` | feature branch code/tests, `docs/engineering/AUDIT_ANSWERS.md` | `docs/engineering/TASKS.md`, `docs/engineering/AUDIT_REPORT.md`, `docs/engineering/BACKLOG.md`, `README.md` |
| **Auditor** | `.pi/roles/auditor.md` | `docs/engineering/AUDIT_REPORT.md` | source, tests, worktrees, `docs/engineering/TASKS.md`, `docs/engineering/BACKLOG.md`, `README.md`; **never merges or pushes** |
| **Cleaner** | `.pi/roles/cleaner.md` | `docs/engineering/TECH_DEBT.md`, chore worktree code/tests | generated docs/benchmarks, `docs/engineering/TASKS.md`, `docs/engineering/AUDIT_REPORT.md`; no merge/push |

The human owner is the final authority. The architect agent is a planning assistant with read access
to the code; it is not allowed to “just fix” source.

**Read-only source surveyor.** `.pi/agents/src-surveyor.md` is a project subagent the architect may
dispatch (`agentScope="both"`) to inventory every `src/socius_engine/**` file as wired / partial /
dead-candidate / stub with `file:line` evidence. It never edits files or commits. The architect saves
its report to `docs/engineering/SRC_SURVEY.md` (architect-owned) and triages actionable findings into
`TASKS.md`/`BACKLOG.md` or `TECH_DEBT.md`; the cleaner remains the only role that executes approved
cleanup.

## Starting the role sessions

Each role is a **separate interactive Pi process**, loaded with its prompt via
`--append-system-prompt`. The launcher also chooses the right working directory and the default model
`deepseek/deepseek-flash` (override with `PI_ROLE_MODEL`):

```bash
automation/workflow/role.sh architect
automation/workflow/role.sh implementer             # defaults to the active Worktree: in TASKS.md
automation/workflow/role.sh auditor                 # defaults to the active Worktree: in TASKS.md
automation/workflow/role.sh cleaner                 # defaults to the active Worktree: in TASKS.md
# explicit paths still work: automation/workflow/role.sh implementer .worktrees/<gate>
```

On **Windows**, the launcher re-execs itself inside WSL2 when a usable distro is installed, because the
`local-sandbox` kernel layer (bubblewrap) only exists on Linux; native Git Bash would run with the tool
path policy alone. Install `uv` and `bubblewrap` in the distro (`sudo apt install bubblewrap`) and run
`pi` there once to authenticate and trust the repo — WSL has its own `~/.pi`. `SOCIUS_ROLE_HOST=windows`
forces native Git Bash; `SOCIUS_WSL_DISTRO` selects the distro.

``.gitattributes` forces LF for scripts/config/docs so Windows checkouts run cleanly in WSL.

Before pi starts, `role.sh` runs `prepare-worktree-sandbox.py <workdir> <role>`, generating gitignored
`.pi/local-sandbox.json` for every role (architect on main, implementer/auditor/cleaner in their worktree):
`requireKernelSandbox: true`, `network.mode: "proxy"`, provider hosts derived from main's `.env`
(`*_BASE_URL`) plus `PI_SANDBOX_ALLOW_HOSTS`, an explicit loopback allowlist (7687/7474/7688 plus
`PI_SANDBOX_LOOPBACK_PORTS`), and a Unix-domain socket allowlist (Docker Desktop's resolved socket on
macOS plus `PI_SANDBOX_ALLOW_UNIX_SOCKETS`) so Seatbelt can reach the Docker socket directly. Headless
roles have no UI, so `ask`/`proxy` requests that cannot be approved
fail closed; `proxy` is used because it allows pre-approved HTTP(S) provider hosts and routes unknown
destinations through the architect approval queue instead of asking per shell command. `ask` is only for
interactive debugging (`pi --network-mode ask`), not autonomous role runs.
If an existing Windows clone has CRLF scripts (`set: pipefail` / `$'\r': command not found`),
normalize once from the repo root:

```bash
git config --local core.autocrlf false
git config --local core.eol lf
git checkout -- .        # only with no uncommitted changes
```

The VSCode tasks mirror this:

```text
Terminal → Run Task → start 3 roles   # architect + implementer + auditor
                   → architect
                   → implementer
                   → auditor
                   → cleaner          # only after merge
```

`architect` defaults to the repo root. `implementer`, `auditor` and `cleaner` resolve the active
`Worktree:` through `automation/workflow/gate-root.sh`; they refuse to start if the worktree is missing or on a
different branch. The auditor additionally requires a clean tree that contains `main`. The
implementer and cleaner tasks therefore do not prompt with a cached path that may belong to an old
worktree; they resolve the active worktree from `TASKS.md` at launch.
The architect session is where `/plan-next` is invoked. A slash command in one terminal cannot drive
another terminal; handoff is through the gate worktree, not through a shared live terminal.

The `.pi/roles/` prompts are for these standalone sessions. `.pi/agents/` contains only the domain
subagents (`impl-graph`, `impl-orchestrator`, `impl-inference`, `impl-simulation`, `impl-bench`,
`impl-tooling`, `impl-docs`) that the implementer may dispatch. The project-level `worker` is a
read-only routing guard, not a general editor.

### Short commands

Each role has a project prompt template in `.pi/prompts/`:

| Session | Command | What it pastes |
|---|---|---|
| Architect | `/plan-next [gate]` | Review state and prepare the next gate |
| Architect | `/survey-src` | Refresh the read-only `src` survey |
| Architect | `/run-gate [gate]` | Start the detached conductor |
| Architect | `/continue-gate [gate]` | Inspect/resume a paused or stopped loop safely |
| Architect | `/merge-gate [branch]` | Verify human approval and merge the audited branch |
| Architect | `/approvals` | Review/answer the approval queue |
| Architect | `/gate-status [gate]` | Show conductor status/events |
| Implementer | `/implement [gate]` | Implement the active gate |
| Implementer | `/remediate [gate]` | Fix only the audit findings |
| Auditor | `/audit [gate]` | Verify a feature/implementer gate |
| Auditor | `/audit-cleanup [gate]` | Verify the cleaner's chore branch |
| Cleaner | `/cleanup [area]` | Start the post-merge cleanup review |
| Cleaner | `/remediate [gate]` | Fix only the cleanup audit findings |

Run `/reload` once after adding or changing these templates. The argument is optional; without it,
the command uses the active gate in `TASKS.md`.

`automation/workflow/role.sh` scopes the commands: it launches Pi with `--no-prompt-templates` and only the
matching `--prompt-template`. So the architect session sees `/plan-next`, `/survey-src`, `/run-gate`,
`/continue-gate`, `/merge-gate`, `/approvals`, and `/gate-status`; the implementer sees `/implement`; the auditor
sees `/audit`; and the cleaner sees `/cleanup`. A manually started `pi` without the launcher still discovers all project templates.

For the architect-driven loop, `automation/workflow/run-role.sh <role> [worktree]` runs the same role setup
headlessly (`pi --mode json -p`), writes JSONL logs under `.runtime/logs/<gate>/`, enforces a
timeout, and reports the evidence-file status. `automation/workflow/check-role-scope.sh <role> [base]` guards a
role's diff against its forbidden paths. `automation/workflow/gate-loop.sh` drives implementer → auditor →
remediation (or cleaner → auditor on a `chore/` branch) from evidence files and git state, and
**stops before merge** for human approval. The roadmap for full architect-only autonomy is in
[`AUTONOMY_PLAN.md`](AUTONOMY_PLAN.md).

**Role wall-clock timeouts and probe concurrency (architect decision 2026-12-22, after D56).** The
conductor's per-role wall-clock default is 1800 s. Start feature loops for gates that include a
recorded provider run (probe or pair) with `gate_control(action="start", timeout=10800)` (3 h);
ordinary code gates 7200 s; cleanup gates 3600 s. A role killed by the timeout reports **exit 143** —
its commits survive in the worktree; read the role log for the dangling `tool_execution_start`,
then resume with a larger timeout instead of re-running blind (D56's first implementer step died at
1800 s mid-probe and resumed cleanly at 10800 s). Recorded provider probes use the repo default
`--batch-size 16`, not 4 (D56's `--batch-size 4` spent 45 rounds at 10.4 s/round — 470 s active wall —
where 16 needs 15 rounds), `--workers` up to 4 for multi-arm matrices (per-arm DB isolation, D70 V4),
`--pause 0`, and the evidence records `batch_size`, round count, per-round latency and TTFT under
load. Batch chunking never enters `deterministic_digest()` (`batch_id = f"b{tick}-{len(ordered)}"`,
results mapped by `request_id`, `orchestrator/batching.py:64-76`), so concurrency is digest-safe.

### Background conductor and architect conversation

The architect starts and controls the loop through the `gate_control` extension tool (registered by
`.pi/extensions/gate-watch.ts`; it runs `gate-supervisor.mjs` from the pi process, outside the architect
bash sandbox):

```text
gate_control(action="start")           # returns immediately
gate_control(action="status")          # progress, PID, approvals, log path
gate_control(action="events", limit=10)
gate_control(action="pause")           # stop after the current role
gate_control(action="resume")          # continue (clears pause/stop)
gate_control(action="stop")            # terminate now
```

Do not start `gate-supervisor.mjs` through the architect bash tool: that bash command runs inside
local-sandbox (`bubblewrap`), so detached children are killed with its PID namespace when the call
exits and child roles would inherit the sandbox's masked `auth.json`. The same supervisor CLI remains
available directly from a host shell for debugging.

State lives under `.runtime/gate-loop/<gate>-<feature|cleanup>/` (`status.json`, `events.jsonl`,
`loop.log`) so feature and cleanup runs never share files; the legacy `<gate>` path is kept as a
best-effort alias to the active phase for `gate-watch`. Before every role step the conductor merges
`main` into the recorded worktree when it is behind (`main_sync` event); a dirty worktree or a
conflict stops the loop `blocked` with the git output. `.pi/extensions/gate-watch.ts` is active in the
architect session (`PI_ROLE=architect` or `PI_GATE_WATCH=1`): it shows live progress in the status bar
and injects a message/wakes the architect only on actionable events (`approval_needed`, `audit_verdict`,
`blocked`, `cleanup_result`, `failed`, `max_rounds`, `max_steps`, `merge_ready`, `scope_violation`).
Ordinary progress is intentionally quiet. `gate-loop.sh` remains available for manual debugging but
blocks the current turn; normal work uses `gate_control`. When the loop pauses at `awaiting-approval`,
the architect answers the queue and calls `gate_control(action="resume")`; at `merge-ready` it asks the
human for explicit merge approval and never merges/pushes itself.

### Approval queue and decision classes

Non-architect roles never ask the human directly. They record requests in the gate-scoped queue
(`.runtime/approvals/<gate>.jsonl`, shared by worktrees and gitignored):

```bash
node automation/workflow/approvals.mjs request --role cleaner --blocking \
  --question "Delete this helper?" --options "keep,delete,defer" --default "defer"
node automation/workflow/approvals.mjs pending
node automation/workflow/approvals.mjs answer --id <id> --decision "keep" --by architect --note "public contract"
```

Only the architect answers: `--by architect` is required (or `PI_ROLE=architect`); a missing `--by` and any non-architect value are refused. Decision classes:

| Class | Examples | Who decides |
|---|---|---|
| Auto by policy | normal role runs, remediation retries, non-destructive cleanup candidates | conductor |
| Architect-approved | external-blocker waiver, scope clarification, cleanup deletion decisions, retry budget | architect |
| Human-approved only | final merge/push, force-push, conflict resolution, changes outside the active gate | human (via architect) |

The conductor pauses with `awaiting-approval` when the queue has pending requests and reports
`merge-ready` at PASS; it never merges or pushes itself.

**Trust model (D85-D1).** The merge approval is a record, not a signature. It is written by the
trusted architect agent under an explicit owner instruction or a recorded standing delegation;
`merge-approve --by human` is a self-declaration, not authentication. Nothing technical blocks a
bare `git merge`; `merge-gate.sh --require-human-approval`, run by the conductor before a merge, is
the only enforcement. The harness assumes cooperative LLM roles, and the sandbox is defence in
depth, not a jail. Signed approval is parked in `BACKLOG.md` § D85-a.

### Role notifications

`automation/workflow/role.sh` exports `PI_ROLE`; `.pi/extensions/role-notify.ts` listens for `agent_settled` and
shows a UI notification plus a cross-platform OS notification through `automation/workflow/notify.mjs`:
macOS uses the custom `~/.pi/agent/SociusNotifier.app` (with `osascript` fallback), Linux uses
`notify-send`, Windows uses a PowerShell balloon notification, and terminals get OSC 777 when
attached to a TTY. Standalone `implementer`/`auditor`/`cleaner` sessions notify; the interactive
`architect` session never self-notifies, and roles launched by the conductor carry `PI_CONDUCTOR=1`
so `role-notify.ts` stays silent while `gate-loop.sh` / `gate-watch.ts` own the single notification
per transition. Under WSL, `notify-send` has no notification daemon (WSLg silently drops it), so
`notify.mjs` detects WSL and sends a native Windows 11 toast through `powershell.exe` interop
(`ToastNotificationManager`, persistent in Action Center, with `.pi/assets/socius-icon.png` as the
app-logo override and a PowerShell balloon fallback if WinRT is unavailable). Set
`PI_NOTIFY=0` to disable notifications or `PI_NOTIFY_DESKTOP=0` to keep only
terminal OSC. Each role plays a distinct macOS sound (`Glass`, `Ping`, `Funk`, `Pop`); set
`PI_ROLE_SOUND=0` to silence it. Build the macOS app once with `automation/runtime/build-notifier-app.sh`; it
copies the installed terminal-notifier bundle, replaces the icon with `.pi/assets/socius-icon.png`,
and gives it a unique bundle id. Allow `SociusNotifier` in System Settings → Notifications on first
use. The extension skips subagent children (`PI_SUBAGENT_AGENT`) so `impl-*` workers do not spam you.
The repository must be trusted for the project extension to load.

```bash
automation/runtime/build-notifier-app.sh
```

Rebuild this after changing `.pi/assets/socius-icon.png` or the notification text. Override the icon
source with `PI_NOTIFY_ICON` if needed.

## Communication surface — main vs worktree

The active gate has two clearly separated surfaces:

| Surface | Contains | Who writes | When |
|---|---|---|---|
| **`main`** | `TASKS.md`, `BACKLOG.md` — the contract and active gate identity | Architect (or human) | planning/boundaries only |
| **active gate worktree** | `AUDIT_ANSWERS.md`, `AUDIT_REPORT.md`, `CLEANUP_ANSWERS.md`, `TECH_DEBT.md` and the branch code | Implementer / auditor / cleaner | during the gate |

`main` is the integrated release copy, not a live mailbox. Do not write gate evidence into `main`
while a gate is open, and do not read `main`’s old evidence to decide whether the current gate passed.
The audited commit and evidence must live on the same branch that will be merged.

Resolve the active surface with:

```bash
automation/workflow/gate-root.sh --status
# Gate, Branch, Worktree, HEAD, Contains main, Clean, Contract, Evidence

automation/workflow/gate-root.sh                 # absolute path, for scripts
automation/workflow/gate-root.sh --require-clean --require-main   # auditor preconditions
```

`gate-root.sh` always reads `TASKS.md` from **main**, not from whatever worktree happens to be the
current directory. That is deliberate: it prevents reading a stale branch-local contract. Handoff
means: commit the evidence in the worktree and tell the next role the gate id; the next role resolves
the same path. The architect reads the worktree for PASS/evidence before inventing a merge request.

## Blackboard files — one writer each

These are the canonical state files. Do not create parallel `TODO.md`, `NOTES.md` or another
`AUDIT_*.md`; update the owner file instead.

| File | Owner | Purpose |
|---|---|---|
| `docs/engineering/TASKS.md` | Architect | Active gate, acceptance criteria, evidence format |
| `docs/engineering/SRC_SURVEY.md` | Architect | Latest read-only whole-`src` survey (`src-surveyor`); planning input, not authorization |
| `docs/engineering/BACKLOG.md` | Architect | Parked ideas; not authorized for implementation |
| `docs/engineering/AUDIT_ANSWERS.md` | Implementer | Claim → `file:line` → test → command/output |
| `docs/engineering/CLEANUP_ANSWERS.md` | Cleaner | Cleanup scope, TD mapping, tests, commit SHA |
| `docs/engineering/AUDIT_REPORT.md` | Auditor | PASS/FAIL verdicts, evidence, remediation for the current gate |
| `docs/engineering/TECH_DEBT.md` | Cleaner | Dead code, structural smells, cleanup candidates |
| `README.md` milestone/status row | Architect | Owned by the architect; written in housekeeping with the gate's merge record |

The implementer reads `TASKS.md` and must not edit it. If a requirement is wrong or impossible,
say so in `docs/engineering/AUDIT_ANSWERS.md`; the architect reconciles. The auditor never creates new feature
work; it only verifies the current gate and reports remediation.

`AUDIT_ANSWERS.md`, `AUDIT_REPORT.md`, `CLEANUP_ANSWERS.md` and `TECH_DEBT.md` are written **in the
active worktree** and become canonical on `main` only after the architect merges the branch. Never
edit `main`’s copy from a role session; that would detach the evidence from the audited commit.

## The loop

```text
[Architect]
  reads code/tests/audit, updates TASKS + BACKLOG
  creates the feature worktree with automation/workflow/worktree.sh
        │
        ▼
[Implementer]  recorded feature worktree
  implements, tests, commits, writes audit-answer
        │
        ▼
[Auditor]  read-only audit; runs make audit + tests
  PASS? ── no ──► remediation in implementation-audit ──► Implementer
  │ yes
  ▼
[Architect] summarizes; asks human “merge + push? [y/N]”
  │ yes
  ▼
[Architect] runs merge-gate; merges/pushes after human approval; records the merge-tree check
        │
        ▼
[Architect] creates chore worktree; asks human to start Cleaner
        │
        ▼
[Cleaner]  chore worktree, questions, approved cleanup, commit
  → Architect asks approval; merges after auditor PASS; same rule, no post-merge audit
```

## Worktree lifecycle and approvals

1. **Architect** creates the feature worktree after writing the gate:
   `automation/workflow/worktree.sh <gate-slug>`. The script updates the matching `.vscode/tasks.json` default
   (`featureWorktree` or `choreWorktree`); the architect records `Worktree:`/`Branch:` in `TASKS.md`,
   commits `.vscode/tasks.json`, and asks the human to start the implementer there.
2. **Implementer** works only in that worktree and commits the branch.
3. **Auditor** resolves the recorded worktree with `automation/workflow/gate-root.sh --status`, runs the diff
   and tests **from that worktree**, and writes `Ready for merge: yes` with the audited commit. A
   missing, dirty or main-behind worktree is a FAIL; the auditor does not create or repair one. This is
   not a merge command. `automation/workflow/preflight.sh` is only meaningful while a gate is open: with a merged
   contract (`Worktree: none`) it fails by design — that is not a defect, it means there is no gate.
4. **Architect** reads PASS, summarizes the diff/evidence/risks, and asks the human
   “Merge `<branch>` and push? [y/N]”.
5. **Architect** runs `automation/workflow/merge-gate.sh <branch>`, then merges and pushes after explicit human
   approval. **Implementer** does not merge. There is **no post-merge audit**: see “Why there is no
   post-merge audit” below.
6. **Architect** removes the merged feature worktree and creates the cleanup worktree:
   `automation/workflow/worktree.sh chore-<gate> chore/<gate>`. It asks the human to start the cleaner there.
   **Exception (D84-D1):** a docs/tooling-only gate skips this step and its cleanup loop — the architect
   folds the register updates into housekeeping (see "Docs/tooling-only gates skip the cleanup cycle").
7. **Cleaner** asks its intent questions, records decisions in `TECH_DEBT.md`, fills
   `CLEANUP_ANSWERS.md`, merges current `main` into the chore branch, makes approved cleanup, and
   commits the chore branch. The architect may then set `Lifecycle: cleanup-audit`; execution state is
   already in `CLEANUP_ANSWERS.md`. The same loop applies: auditor PASS on the cleanup diff →
   architect asks human → architect runs merge-gate, merges and pushes. Cleaner never merges or pushes
   itself.

**Audit output depends on where it runs.** One phantom remains. `docs/thesis/README.md` used to link
the gitignored `.pages` draft and the untracked Gemini PDF, so every fresh worktree reported
`FAIL link` twice; those rows are now code spans (`f688a3d`), and a fresh clone reports `0 fail`. What
is left is the DOCX freshness `WARN`: `check_docx_freshness` (`tools/audit_repo.py:134-145`) compares
mtimes, and a checkout stamps `tools/pages_to_docx.py` a few milliseconds after
`docs/thesis/*.docx`, so it warns even when the DOCX is freshly rebuilt — WARN only, never a FAIL
(TD-010b in `BACKLOG.md`).

**The bench-stamp check needs git history, so CI must fetch it.** `check_bench_artifacts` asks whether
the commit stamped in `benchmarks/results/*/summary.csv` is an ancestor of `HEAD`. `actions/checkout`
defaults to `fetch-depth: 1`, where that commit object does not exist and the check reports
`not an ancestor` — a checkout artefact, not a repo finding (reproduced: `--depth 1` → 2 FAILs, full
clone → 0). The `audit` job therefore fetches full history (`.github/workflows/ci.yml`); the other jobs
keep the shallow default. Rule: a link FAIL or a bench-stamp FAIL is environment noise only if the same
command fails identically in a **full** clone; any other difference is real.

If the architect has not created a worktree, the implementer/cleaner must stop and ask rather than
creating one outside its role.

## State model (avoid stale-status confusion)

`TASKS.md` is the **contract and active gate identity**, not a live heartbeat. It carries:

```text
Gate: <id>              # or "<id> (merged)" once it is closed
Worktree: <active path>  # "none — merged at <sha> and removed" when closed
Branch: <branch>
Contract root: main       # where TASKS.md and BACKLOG.md live
Evidence root: <worktree>  # where AUDIT_ANSWERS/AUDIT_REPORT/CLEANUP_ANSWERS/TECH_DEBT live
Lifecycle: planned | implementing | audit-requested | accepted | cleanup | cleanup-audit | merged | blocked
```

`automation/workflow/gate-root.sh` parses only `Gate:`, `Worktree:`, `Branch:` and `Lifecycle:` and resolves the
contract from `main`. The two `root` lines are documentation for the roles — keep them consistent with
`Worktree:`, but do not rely on a script reading them.

Optional gate headers read from main's `TASKS.md` use comma-separated repo-relative paths; an entry
covers that exact file or any path under that directory. `ImplementerWrite: path1, path2` grants the
implementer extra write paths (for example `benchmarks/results`). `WorkflowWrite: path1, path2` is the
gate-level exception for `automation/**` and `.pi/**`: the sandbox policy and
`automation/workflow/check-role-scope.sh` honour it for the implementer and cleaner (never the
auditor), and `automation/workflow/merge-gate.sh` refuses any branch delta under `automation/**` or
`.pi/**` unless each changed path is covered. (The `TASKS.md` header guidance carries the same rule;
`TASKS.md` is architect-owned and written at housekeeping, never by the implementer.)

Only the **architect** (or the human owner) changes `Lifecycle`, and only at boundaries. It may be
stale while an implementer or cleaner is working; that is not a failure. The authoritative execution
state is in the role evidence file:

- implementer: `AUDIT_ANSWERS.md` — `Status: READY_FOR_AUDIT | BLOCKED`
- cleaner: `CLEANUP_ANSWERS.md` — `Verdict: READY | BLOCKED`, plus commit/benchmark/waiver fields
- auditor: `AUDIT_REPORT.md` — the verdict header

The auditor must not fail a gate solely because `TASKS.Lifecycle` is behind. It checks the recorded
worktree/branch, the role evidence status and the actual diff. `merge-gate` checks the audit report,
not the lifecycle label.

## Benchmark-neutral cleanup

Cleanup may remove dead `src` code; that is its purpose. A cleanup diff is **benchmark-neutral** when:

- every removed symbol is unreferenced (`rg`/vulture evidence);
- added `src` lines are imports, comments or blank lines only;
- test changes are additive;
- any `benchmarks/harness/**` change has a test proving identity/output preservation;
- no generated artefact, thesis source or DOCX changed.

The benchmark stamp remains valid for a neutral cleanup. `tools/audit_repo.py` reports it as
`benchmark-neutral cleanup since …`, not as a FAIL. The auditor still verifies the diff and records:

```text
Benchmark: neutral — cleanup-X2 (no re-stamp)
```

If the diff adds real executable behaviour, the cleaner stops and batches that work into the next
code gate for a normal re-stamp. It does not request a waiver.

### Cleanup inside a feature gate (D61-D1)

A feature gate may declare `CleanupAllowance:` in its `TASKS.md` header (a comma-separated path list
before any prose suffix, plus the limits). The implementer may then neutral-clean only files the gate
already touches: **deletions/dedupe/rename only**, **no added executable lines**, **≤ 40 changed
lines**, declared before the gate opens. `automation/workflow/check-role-scope.sh` enforces the
allowance on the implementer delta (declared paths ∩ gate-touched files, deletion-only, ≤ 40 changed
lines — fail otherwise). Files matched by the gate's `ImplementerWrite:` paths are normal feature
writes and are not counted as cleanup allowance.

Each deletion carries a **revert test** in the gate's own suite — an assertion that fails if the
deleted symbol/guard returns. This is an evidence rule checked by the auditor in `AUDIT_ANSWERS.md`,
not a diff check. The implementer stays hard-denied `docs/engineering/TECH_DEBT.md`: the gate records
the `TD id → commit → test` table in its `AUDIT_ANSWERS.md`, and the post-merge **cleanup cleaner**
flips the resolved rows (see "Cleaner rules").

### Docs/tooling-only gates skip the cleanup cycle (D84-D1/D3)

A gate whose **merged diff contains no `src/`, `benchmarks/`, `world/`, `migrations/`, or `scenarios/`
change** (docs, tools, tests, automation are allowed) is a **docs/tooling-only gate**. After the
auditor's PASS and the merge, the **architect folds the register updates** (TD flips, shifted refs,
new candidates) into the housekeeping commit and **does not open a cleanup worktree or loop**. A gate
touching `src/`, `benchmarks/`, `world/`, `migrations/` or `scenarios/` keeps the full
`cleaner -> auditor` cleanup. Trade-off: the clean-room second look on a small docs/tool diff is
traded for one full cycle; `src/` gates keep that second look. (The `TASKS.md` header guidance carries
the same rule; `TASKS.md` is architect-owned and written at housekeeping, never by the implementer.)

**Cleanup gate header slug.** Use `Gate: <slug>` together with `Lifecycle: cleanup`, never
`Gate: cleanup-<slug>` — the conductor matches `cleanup-$gate*`, so a doubled prefix makes it expect
`cleanup-cleanup-<slug>` (cost: one wasted auditor run and a stopped loop at cleanup-D67).

**`ImplementerWrite` for `src`-adding gates.** A gate whose diff adds executable `src/` lines must
declare `benchmarks/results` in its `ImplementerWrite:` header (comma-separated, alongside the other
allowed paths): the mock re-stamp writes under `benchmarks/results/**`, and the bench-stamp rule
otherwise fails the gate (cost: a BLOCKED handoff at D81).

**`WorkflowWrite` for workflow-harness gates.** A gate whose diff touches `automation/**` or
`.pi/**` must declare those paths in its `WorkflowWrite:` header (for example
`WorkflowWrite: automation, .pi`); otherwise `check-role-scope.sh` rejects the implementer/cleaner
delta, the sandbox denies the writes, and `merge-gate.sh` refuses the branch delta.

## Waivers — external exceptions only

A waiver is reserved for a blocker the project cannot resolve by code or policy:

- provider/API unavailable or unstable enough that a required run cannot be produced;
- hardware/VRAM unavailable for a required measurement;
- network sandbox prevents a required external check;
- an environment-only artefact (for example a DOCX mtime warning with identical bytes).

It is **not** for failing tests, schema/policy checks, benchmark-neutral cleanup, missing evidence that
can be regenerated, or an unrun experiment. If the cause is policy, fix the policy; if it is missing
evidence, produce it or defer it to a named gate.

Either worktree contributor may write `BLOCKED` in `AUDIT_ANSWERS.md` / `CLEANUP_ANSWERS.md` only for
such an external blocker. The **architect** triages it with the human, records a waiver (or defer/revert
decision) with the exact commit range and void condition in `TASKS.md`, and only then asks the auditor to
verify. The auditor records the waiver anchor in `AUDIT_REPORT.md` and cannot grant one itself. Waivers
are one per gate, expire at the next behavioural gate, and must include the exact evidence that could
not be produced. Both implementer and cleaner merge current `main` into their branch before the final
test/commit/audit.

Before starting a role, run:

```bash
automation/workflow/preflight.sh
automation/workflow/preflight.sh --autonomy   # strict: node, extension files, kernel sandbox/WSL2, duplicates
automation/workflow/gate-root.sh --status
bash automation/tests/test-workflow.sh     # throwaway-repo self-test of gate-loop/approvals/scope
make typecheck-extensions                  # strict tsc typecheck of .pi/extensions with Pi stubs
make test-prompts                          # prompt templates vs role.sh/run-role.sh/WORKFLOW.md consistency
make test-sandbox                          # npx tsx: sandbox policy/proxy + gate-watch/role-notify tests
```

`preflight` checks the runtime, the Docker endpoint (named pipe, Unix socket or explicit TCP),
uncommitted state files, recorded worktree, whether the
worktree contains `main`, whether its `.pi`/`.vscode`/`automation` match `main`, and `make audit`. With
`--autonomy` it also enforces the headless workflow prerequisites (node, complete extension files, no
duplicate user-level sandbox, kernel sandbox availability/WSL2 on Windows, pending approvals).

### CI runs on demand (D47 N4, 2026-12-20)

`.github/workflows/ci.yml` triggers on **`workflow_dispatch` only** (no `push`, no `pull_request`) and
carries a workflow-level `concurrency` group with `cancel-in-progress: true`. Nothing in CI starts by
itself. **After each gate merge the architect dispatches one `ci.yml` run on `main`** (GitHub API,
`workflow_dispatch`) and records its run id and job count in that gate's merge record; a gate merge
record that cannot cite a dispatched run says "post-merge CI: not dispatched" and why. `make audit`
remains the local gate; `workflow-scripts` (3-OS matrix) runs on every dispatched run. This replaced
per-push CI after 29 consecutive push runs were refused unstarted on GitHub Actions billing (each docs
push produced 10 failure emails and zero executed steps) — the per-push trigger returns only behind a
`paths` filter if it is ever wanted again.

A dispatched run now covers: `lint` (ruff check + format), `typecheck` (`mypy --strict`), `unit`
(`tests/unit -q --cov=socius_engine --cov-fail-under=60`), `coverage-ratchet` (`make coverage-ratchet`,
i.e. `tests/unit` + `tests/contract` + `tests/e2e` with the D64-D3 per-module branch-coverage ratchet in
`tests/coverage_ratchet.py`), `integration` (`tests/integration`), `concurrency` (`tests/concurrency`),
`workflow-scripts` (3-OS matrix), `shellcheck`, and `audit` (`tools/audit_repo.py` with `fetch-depth: 0`).
`tests/contract`, `tests/e2e` and `make coverage-ratchet` are now enforced in CI (D86-b, closes TD-238).

### CI-only verifications

The `workflow-scripts` job verifies behaviours that a role sandbox cannot reliably exercise on its own
host: loopback-bind tests (the `test-sandbox.ts` proxy suite), the nested-Seatbelt kernel probe, and
Windows-only runner behaviour. They are verified in CI on ubuntu-latest, macos-latest and
windows-latest. A role that cannot run one on its host records the named skip and the exact error in its
evidence file rather than treating it as a code failure.
`automation/workflow/run-role.sh` refuses to start an autonomous role without the kernel sandbox (macOS
Seatbelt, Linux bwrap + userns, Windows WSL2 + bwrap) unless `--allow-unsandboxed` /
`PI_ALLOW_UNSANDBOXED=1` explicitly accepts the risk.
`gate-root` is the fast, agent-facing answer to “which tree is the gate?”. `make test-workflow` exercises
`gate-loop.sh`, `gate-supervisor.mjs`, `gate-state.mjs`, `approvals.mjs`, `notify.mjs` and
`check-role-scope.sh` in a throwaway repo with a fake role runner; `automation/tests/test-sandbox.ts`
covers `local-sandbox` policy/proxy behavior plus `gate-watch`/`role-notify` using `tsx`. CI runs both
on Ubuntu, macOS and Windows.

The architect must commit `TASKS.md` / `BACKLOG.md` before creating the worktree. A worktree is a
snapshot: uncommitted gate edits will not be visible there.

For a real-provider run, `automation/workflow/worktree.sh <name>` now creates a gitignored
worktree `.env` copied from main with `NEO4J_DATABASE` overridden to a unique
`socius_<worktree>` value. Use `--no-env` to skip that copy. `automation/workflow/role.sh` also
loads main’s `.env` and exports the same per-worktree `NEO4J_DATABASE` unless you explicitly
exported `NEO4J_DATABASE` beforehand.

### Unattended sessions lose the network, not the work

A role session’s outbound access goes through a per-session proxy that requires a human approval. If
nobody approves in time — the human stepped away — the session degrades to **deny-all**: every host
returns `000`, `https://api.deepseek.com/v1/models` times out, and `pypi.org`/`github.com` fail the same
way. The session itself looks healthy, so the failure shows up late, usually after the implementation is
done and the measurement is due. D23-R1 was blocked exactly this way: all code and integration tests
green, no arm runnable.

Rules that follow:

1. **Probe before you implement.** At the start of any gate that needs provider arms, run
   `PREFLIGHT_NET=1 automation/workflow/preflight.sh` (or the one-liner below). A `200`/`401` means reachable;
   `000` means this session will never measure anything.

   ```bash
   curl -sS -m 8 -o /dev/null -w '%{http_code}\n' https://api.deepseek.com/v1/models
   ```

2. **If the probe fails, report `BLOCKED` immediately** with that output and stop. Do not write the
   feature first and discover the block at measurement time — that is the expensive order, and it makes
   the gate look like a code problem when it is a session problem.3. **The architect’s shell is not evidence.** Each session gets its own proxy, so "it works for me"
   says nothing about the role’s session. Ask for the role’s own probe output.
4. **Batch the measurement into one command block** (baseline arm, `--assemble`, treatment arm,
   `--assemble`, pair table) and ask the human to stay reachable for that ~15-minute window, so one
   approval covers the whole run instead of one prompt per command.

**Recommended sandbox exception (host-side policy).** A repo run needs **one** outbound destination:
`api.deepseek.com:443`, `CONNECT` only. Nothing else leaves the machine — Neo4j is
`bolt://localhost:7687`, Docker is the host's local Unix socket (no TCP relay), and the `uv` cache is local and works
`--offline` (0.25 s for all 44 packages), so `pypi.org`/`github.com` never need to be reachable during a
run. Allowlisting that single host removes the unattended-approval failure above without widening the
rest of the sandbox. Two things to weigh before doing it: it also removes the human gate on provider
**spend**, so keep runs bounded (two 80-tick arms ≈ 10 minutes) and keep the allowlist to that one host;
and if the proxy terminates TLS instead of passing `CONNECT` through, `httpx` will reject the certificate
(`SSLCertVerificationError`) — the exception must be a tunnel, not an interception.

## Merge authority

Only the **architect** merges and pushes, after the auditor has issued PASS **and** the human has
explicitly approved. The auditor’s PASS is not a merge command. The implementer never merges `main`.
If the Linux/architect sandbox has no GitHub credential helper (`could not read Username for
'https://github.com'`), push with the host Windows git binary from WSL
(`"/mnt/c/Program Files/Git/cmd/git.exe" push origin main`): it uses the Windows credential manager.
Never paste or commit tokens; do not force-push.

Immediately before merging, the architect asks the human explicitly and, only after a clear yes,
records that approval bound to the active gate, branch and exact current HEAD:

```bash
head="$(git rev-parse --verify "refs/heads/<branch>^{commit}")"
node automation/workflow/approvals.mjs merge-approve --branch <branch> --commit "$head" \
  --by human --note "explicit human approval in chat"
automation/workflow/merge-gate.sh --require-human-approval <branch>
```

`merge-approve` rejects any `--by` other than `human`, rejects a commit that is not the branch HEAD, and
`merge-gate --require-human-approval` rejects missing, mismatched or stale approvals (any new commit moves
HEAD and invalidates the approval). Without `--require-human-approval`, `merge-gate` remains a readiness
check for the human's manual merge. It reads the report from the active worktree and requires the
`AUDIT_REPORT.md` header (`Gate:`, `Commit:`, `Verdict: PASS`, `Ready for merge: yes`), the audited commit
to be the branch HEAD or its ancestor with only `README.md` / `AUDIT_REPORT.md` / `TASKS.md` changed after
the audit, a clean `main`, and a clean feature worktree. A main-side change limited to the workflow tooling
(`automation/workflow/merge-gate.sh`, `automation/workflow/preflight.sh`, `WORKFLOW.md`) is tolerated so the gate can be
repaired before a pending merge. On conflict the architect stops and hands the branch back to the
implementer; it does not resolve code. After the merge the architect records the merge commit, the
merge-tree equality and the tracked-evidence inventory in `TASKS.md`; no auditor round follows.

### Why there is no post-merge audit

Both worktree roles merge `main` before asking for an audit, and the gate enforces it
(`automation/workflow/preflight.sh`, then `automation/workflow/merge-gate.sh`: the branch must contain `main`, and after the
audited commit only `README.md` / `AUDIT_REPORT.md` / `TASKS.md` may change). With a `--no-ff` merge
of a branch that contains `main`, the merge commit's **tree is identical to the audited branch tree**
(e.g. cleanup-X2: `79374c5^{tree} == 9f5d7be^{tree}` = `070e86d7…`). A second audit on `main` would
therefore re-run the same tests over the same bytes and add nothing.

If `main` advances between audit and merge, the branch stops containing `main` (gate fails) or the
audited commit stops being the tip (gate fails on the post-audit delta). Either way the tree is
re-audited **before** the merge. So the audited tree is exactly the merged tree.

What the architect still checks at merge time, because it is cheap and not covered by the tree hash:

```bash
git rev-parse <merge>^{tree} <branch>^{tree}     # must be equal
git diff --name-only <audited>..<merge>         # only AUDIT_REPORT.md / README.md / TASKS.md
git ls-files benchmarks/results/external benchmarks/evidence   # tracked evidence is in main
make audit                                      # 0 fail
```

The `git ls-files` line exists because **ignored/untracked content can differ between the worktree
and `main`** — that was the one real finding of the last post-merge round (raw A/B traces are
gitignored by policy; a stale local copy was left in the worktree). That is a two-second inventory,
not an audit.

If a future gate is merged with anything but a fast-forward-equivalent `--no-ff` (squash, rebase,
conflict resolution), this equivalence breaks and the rule must be revisited: the auditor then audits
the merged tree explicitly (`automation/workflow/role.sh auditor <main checkout>`) with the trigger recorded in
`AUDIT_REPORT.md`.

## Contract housekeeping (architect)

Closing a gate is not the same as archiving it. The order is:

1. auditor PASS → the architect writes the acceptance/merge record in `TASKS.md`; it stays there;
2. the **next** gate opens → the architect moves the closed gates' text verbatim to
   `docs/engineering/archive/TASKS-HISTORY.md`, leaves the gate-history index in `TASKS.md`, and fixes
   every reference that pointed at the moved headings (README milestone rows, `TECH_DEBT.md` /
   `CLEANUP_ANSWERS.md` citations, role prompts, `.vscode` defaults);
3. `make audit` and `automation/workflow/preflight.sh` must be green after the move, and the new gate branch must
   merge `main`.

Housekeeping is reference maintenance, not new content: during this pass the architect may correct a
stale path, round citation or line reference in any document. README **status rows** remain
architect-owned (written with the gate's merge record) — only their references are maintained here.
Never archive a gate whose acceptance record
has not been written, and never delete history: the archive is the provenance, and `AUDIT_REPORT.md`
stays authoritative for verdicts.

**Cleanup is event-driven:** never run the cleaner while a feature worktree is active. It starts only
after the feature is merged and audited, in the architect-created chore worktree.

## Worktrees and isolation

Use one worktree per feature/cleanup branch:

```bash
automation/workflow/preflight.sh
automation/workflow/worktree.sh x2-s2-contract
cd .worktrees/x2-s2-contract
# implement here, run tests here
```

- `.worktrees/` is gitignored.
- `worktree.sh` creates a gitignored worktree `.env` copied from main with a unique
  `NEO4J_DATABASE=socius_<worktree>` (override `--no-env` to skip); it is a point-in-time copy of
  secrets, so refresh it if main’s `.env` changes. `role.sh` additionally loads main’s `.env` and
  enforces the per-worktree database unless you explicitly export `NEO4J_DATABASE`.
- Use a **unique `NEO4J_DATABASE` per worktree** for live `socius run`/`socius bench` runs. Integration
  tests use testcontainers and are isolated; live runs against the shared `neo4j` database are not.
- Never run two live benchmark/provider runs against the same Neo4j database at once.
- `.runtime` is symlinked by the script when present. The script also warms `.venv` offline from the
  shared uv cache and links/copies extension test deps from `.runtime/node-toolchain` (or
  `SOCIUS_NODE_TOOLCHAIN`) into the worktree's `node_modules`; both warms are non-fatal. If the node
  toolchain cache is missing it prints the one-time host command that fills it (typescript, @types/node,
  typebox, tsx). `make audit`, `make lint` and `make typecheck` default their uv/ruff/mypy caches to
  `.venv/.cache/...` (per-worktree and gitignored) so they work first try in a role sandbox where the
  shared `.runtime/cache` is read-only; explicit environment or command-line overrides still win.
- Docker is shared through the host daemon. `automation/workflow/role.sh` defaults `DOCKER_HOST` to the Docker
  Desktop named pipe on native Windows, `unix:///var/run/docker.sock` inside WSL2 when present, and on
  macOS to `unix://<resolved socket>` (`DOCKER_SOCKET`, then a `unix://` `docker context inspect`
  endpoint, then `~/.docker/run/docker.sock`). The generated worktree policy puts that resolved socket
  in `network.allowUnixSockets`, which the macOS Seatbelt profile allows by exact path; there is no TCP
  relay process and no unauthenticated loopback Docker API. **Inside WSL2, enable Docker Desktop →
  Settings → Resources → WSL integration for the distro** — that integration is what provides
  `/var/run/docker.sock`. The Windows named pipe and the Windows host's loopback are not reachable
  from the distro, so those values are not forwarded; a remote `DOCKER_HOST` is. Each role/subagent
  still gets isolated Neo4j containers or databases; it does not get its own Docker daemon.
- The launcher sources `automation/runtime/use-runtime.sh`, so roles and subagents use the bundled `uv`/Python.
  `uv run` creates a `.venv` inside each worktree from the shared uv cache; that is expected. Do not
  share the main `.venv` or install into system Python.
- **Never pass `--python <version>` in a worktree.** It forces uv to *resolve and install* an
  interpreter: a fresh worktree with no `.venv` and no bundled env sees only `/usr/bin/python3` (3.9),
  rejects it for `requires-python >=3.11`, and then **downloads a managed CPython** — the one remaining
  thing that reaches out to the network. Plain `uv run …` reuses the worktree's `.venv`, which already
  pins the bundled 3.11.17.
- **Telling a cache install from a download:** `+ pydantic==2.x` / `Creating virtual environment` /
  `Using CPython 3.11.17` are *local* hardlinks from `.runtime/cache` (a full 46-package install takes
  ~0.25 s). A download shows as `Downloading cpython-3.11…` or a registry pull for the Neo4j image used
  by `tests/integration` and `tests/concurrency` (that one is Docker, not Python).
- **If a worktree has no `.venv`,** warm it once under the bundled env instead of letting `uv run` guess:
  `. automation/runtime/use-runtime.sh && uv sync --frozen --offline` (~0.25 s, no network). `automation/workflow/worktree.sh`
  already does this at creation, so a new worktree is usable offline immediately; the `--offline` flag is
  load-bearing because without it uv first resolves interpreter metadata over the network (measured: a
  48 s timeout in a sandbox, ending in an empty `.venv`).
- **`uv.toml` (repo root) keeps the cache inside the repo:** `cache-dir = ".runtime/cache"`, so a bare
  `uv run` in a fresh worktree resolves all 46 packages from the shared cache, fully offline
  (~0.25 s), instead of falling back to the unwritable `~/.cache/uv`. It deliberately does **not** set
  `python-downloads`/`python-preference`: doing so would move CI from the 3.11 it downloads today to
  the runner's system Python, which is a test-matrix decision of its own. Consequence for roles: warm a
  new worktree once with `uv sync --frozen` under the bundled env (or just run a `make` target); after
  that `uv run …` works without the env being exported.

## Subagents under the implementer

The implementer may dispatch the domain subagents in `.pi/agents/`. Project agents are **not**
visible by default: the subagent extension defaults to `agentScope: "user"`, which hides `.pi/agents`.
Every dispatch must pass `agentScope: "both"` (or `"project"`):

```text
subagent(agent="impl-graph", task="...", agentScope="both",
         confirmProjectAgents=false)   # false only in a trusted repo / non-interactive run
```

The extension also asks for confirmation before running repo-controlled agents in an untrusted
project. In CI/non-interactive use, either pre-trust the repo or pass `confirmProjectAgents=false`
after reviewing `.pi/agents/`.

Subagent file scope is enforced by the prompt, not by the extension. The sandbox limits *what a
write can reach*, but it does not know that `impl-graph` must not edit `orchestrator/`. Treat scope
rules as mandatory and review the diff; do not assume the tool enforces them.

The implementer may dispatch the domain subagents in `.pi/agents/`:

- `impl-graph` — `domain/`, `graph/`, Cypher, migrations, related tests.
- `impl-orchestrator` — `orchestrator/`, context, validation, tick/commit, CLI, telemetry, API.
- `impl-inference` — `inference/`, provider/config/factory, external-provider bench.
- `impl-simulation` — `simulation/`, world fixtures.
- `impl-bench` — `benchmarks/harness/**`, benchmark runs, evidence, scale, external pilot, bench-only baselines.
- `impl-tooling` — `tools/**` (except `pages_to_docx.py`), `automation/**`, CI, `Makefile`.
- `impl-docs` — docs/thesis sources and conversion tools; not source code.

Rules:

1. **One writer per file at a time.** Subagents may run in parallel only when their file sets are
   disjoint and they operate in separate worktrees. Otherwise run them sequentially.
2. Domain subagents may edit only their directory and its tests. They must not touch `TASKS.md`,
   `AUDIT_REPORT.md`, `BACKLOG.md`, generated benchmarks, or the DOCX unless the active gate header in
   `TASKS.md` declares the extra implementer write paths: `ImplementerWrite: benchmarks/results`
   (comma-separated, repo-relative; currently D27 declares `benchmarks/results`; D23 used
   `world/demo_v1.json, benchmarks/results`). The generated sandbox policy and `check-role-scope.sh`
   both read this header; contract/evidence files and DOCX remain forbidden regardless. The same
   applies to workflow paths under `automation/**` and `.pi/**`, which require an explicit
   `WorkflowWrite:` header (for the implementer and cleaner; the auditor remains denied).
3. A domain subagent that needs a cross-domain change reports it to the implementer; it does not
   “helpfully” edit another domain.
4. The implementer is responsible for the final diff, test run and commit. Subagent output is not a
   commit.
5. Subagents run with `--no-session`: their context is ephemeral. A remediation round is a fresh
   dispatch; it must re-read `TASKS.md`, `AUDIT_REPORT.md` and the relevant files.
6. The installed sandbox uses a network proxy. Subagent shells may not be able to start
   testcontainers/Neo4j integration tests cleanly; run those in the parent session or allow the
   required network path. A subagent failure to start Docker is not a code failure.
7. `subagent` is available to the lead implementer by design, but nested dispatch has not been
   exercised as part of the workflow; prefer one lead level plus read-only/domain workers.

## Cleaner rules

Agent 3 runs after merge and only on deterministic hygiene. It is a **separate interactive session**
because cleanup requires questions: whether a helper is part of a public contract, whether a fixture
is thesis-only, whether a compatibility shim must stay. Those decisions belong to the human/architect,
not to the cleaner’s guess. Record answers in `TECH_DEBT.md` before editing.

- `ruff check`, `ruff format --check`, `mypy --strict`, `pytest`, `make audit`;
- optional `vulture`, `deptry`, `pip-audit` where available;
- no behavioural refactors, no API/schema changes, no deleting “unused” Cypher keys or public
  functions without a human decision;
- never rewrite `benchmarks/results/**`, `traces/**`, `world/**`, `docs/*.docx`, or the thesis sources;
- every cleanup PR must state what was removed, why it is safe, and how tests cover it.
- feature gates may neutral-clean inline under the `CleanupAllowance:` rule above (deletions/dedupe/
  renames only, ≤ 40 changed lines, one revert test per deletion); the implementer stays denied
  `TECH_DEBT.md`, so the cleaner flips the resolved `TD id` rows from the implementer's
  `AUDIT_ANSWERS.md` evidence (row id → commit → revert test) after the gate merges.

## Provider-run eligibility (V6) and base pre-run (V3) — D70

**Prompt manifest (V1).** The prompt-affecting surface is fingerprinted by a standalone,
deterministic tool with no network and no repo mutation: `tools/prompt_manifest.py`. It hashes the
S1 `SYSTEM_PROMPT`, the capability-conditional S1 `_structured_hint`, the `AgentDecision` action
JSON schema, the S2 `S2_SYSTEM_PROMPT` + `_contract_hint` + `System2Proposal` schema, the repair
texts, the world fixture, the context/decision budgets and the tick/mode, and the prompt messages
produced by a deterministic scripted mock run (no provider). Use it at both the branch-base commit
and the implementation commit:

```bash
uv run python tools/prompt_manifest.py manifest --s2 --out benchmarks/results/external/ab-d70-manifests/base.json
uv run python tools/prompt_manifest.py manifest --s2 --out benchmarks/results/external/ab-d70-manifests/new.json
uv run python tools/prompt_manifest.py eligibility --base .../base.json --new .../new.json \
    --activation-count <N> [--measurement-gate] [--digest-changed] [--dispatch-changed]
```

**Eligibility rule (V6).** A recorded provider pair is **mandatory** iff **any** of:

1. a manifest hash moved (prompt/structured hint/action schema/S2 prompt+contract hint+proposal
   schema/repair texts/fixture/context-decision budget/mode/ticks/scripted mock contexts);
2. the feature has **no prior recorded activation** (`--activation-count 0`) — a zero activation
   count is a **negative result**, not a pass, and must be reported as such in gate evidence;
3. it is a **measurement gate**;
4. **digest or dispatch semantics** changed.

Otherwise the gate is eligible for a **mock re-stamp with the manifest pair as justification**
(no provider pair), and `make audit`'s benchmark-stamp rule still applies: if `src/` or
`benchmarks/harness/` changed non-neutrally the mock summaries are re-stamped at the
implementation commit and the manifest pair is recorded as the reason no provider pair was run.
The rule applies to each prompt-affecting gate on its own manifest, never by assumption.

**Gate evidence format (V6).** Every gate's `AUDIT_ANSWERS.md` evidence includes: the manifest pair
paths + their hashes and the eligibility verdict (`verdict`, `reasons`, `changed_hashes`), the
recorded `--activation-count` (zero stated explicitly as a negative result), and — when a pair is
mandatory — both arms' summaries with the V5 `usage`/`incomplete`/`degraded_rate`/`degraded_reasons`/
`conflict_retry` fields. A single-seed, single-provider pair is observability, not a distribution;
the deterministic mechanism tests remain the proof.

**Pair artefacts: commit both arms' `trace.jsonl`.** `benchmarks/results/external/*/*` is
gitignored, so the harness's per-tick `trace.jsonl` (one JSON row per tick: `agents`, `commands`,
`stage_ms`, `system2_*`, `batch_ids`, `recorded_digest`) must be **force-added** next to
`summary.json` for **both** arms of a recorded pair/probe (`git add -f
benchmarks/results/external/<arm>/trace.jsonl`, ~1.2 MB per 80-tick arm); if an arm's trace is
deliberately left out (size, or a scratch base run outside the repo), the gate evidence states the
reason and the path where the trace lived. The worktree is removed after the merge — an
uncommitted trace is gone. (D80's treatment trace was lost this way; D82 records the rule.)

**Base pre-run procedure (V3).** While the implementer works, the architect **pre-runs the base
arm** from the branch-base commit on the host, in a separate checkout of that commit (not the
feature worktree) and on a separate `NEO4J_DATABASE`:

```bash
uv run python benchmarks/harness/ab_external.py --arm B_<gate>_base --ticks 80 --seed 42 \
    --s2 --capture-rejections --out benchmarks/results/external/ab-armB-<gate>-base
```

The architect records the base commit + base manifest in the gate evidence (the implementer copies
the base `summary.json` into the gate worktree's `benchmarks/results/external/ab-armB-<gate>-base/`
and produces the treatment arm at the implementation commit with `dirty=false`,
`reset_verified=true`). If the base drifts (the branch base moves while the gate is open), fall back
to a serial pair and record the reason in the gate evidence. Cross-links: the V1/V4/V5/V6/V3
contract and riders R-a/R-b are in [`TASKS.md`](TASKS.md) (gate D70); the rationale is in
[`BACKLOG.md`](BACKLOG.md) § "Provider-run efficiency track".

## Evidence format

Every claim:

```text
claim
file:line
test name
command + output
```

“Implemented” without a test that fails if the code is removed is not accepted. A benchmark number
without a stamped artifact is not accepted. A PASS without a command is not accepted. Every gate's
evidence states whether the gate's own feature actually fired in the recorded sample, as a count; a
zero is recorded as a negative result, not a caveat.

## When to use all four roles

Use the full loop for multi-file features, provider/benchmark work, schema changes, and thesis-visible
behaviour. For a one-line typo or a docs-only fix, the architect + implementer + auditor loop is
enough; do not pay the coordination cost for ceremony.

## Existing pointers

- Active gate: [`TASKS.md`](TASKS.md)
- Parked ideas: [`BACKLOG.md`](BACKLOG.md)
- Implementer response: [`AUDIT_ANSWERS.md`](AUDIT_ANSWERS.md)
- Audit verdicts: [`AUDIT_REPORT.md`](AUDIT_REPORT.md)
- Cleanup register: [`TECH_DEBT.md`](TECH_DEBT.md)

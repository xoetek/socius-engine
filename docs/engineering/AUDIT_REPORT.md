# AUDIT_REPORT

Gate: D85
Commit: 7cee95555f4e41f5259f358a6806b360de92f647
Verdict: PASS
Ready for merge: yes
Waiver: none
Benchmark: neutral — no re-stamp (harness/docs/tests-only; manifest unchanged, zero provider arms)

> Round 175 — independent feature audit of **D85** (workflow trust hardening + loop robustness:
> D85-D1 trust-model label, D2 sandbox `~/.pi/agent` write surface, D3 enforcement deny +
> `WorkflowWrite:` header, D4 persisted remediation cap, D5 shared state-dir key + real phase,
> D6 explicit `--by` for approval answers). Contract read from `main`
> (`docs/engineering/TASKS.md`: `Gate: D85`, `Worktree: .worktrees/d85-workflow-trust`,
> `Branch: feature/d85-workflow-trust`, `Lifecycle: implementing`,
> `ImplementerWrite: —`, `WorkflowWrite: automation, .pi`, no `Waiver:` header), resolved with
> `automation/workflow/gate-root.sh --status` → `Gate: D85`, `Lifecycle: implementing`,
> `Branch: feature/d85-workflow-trust`, `Worktree:
> /Users/marcinnisio/Repos/socius-engine/.worktrees/d85-workflow-trust`, `HEAD: 7cee955`,
> `Contains main: yes`, `Clean: yes`. All evidence was read and all commands were run from this
> worktree, not from `main`'s older `AUDIT_REPORT.md`. Feature evidence is
> `docs/engineering/AUDIT_ANSWERS.md` (`Gate: D85`, `Round: D85-R1`, `Status: READY_FOR_AUDIT`,
> `:3-5`). Read-only audit: only this report was written and committed on
> `feature/d85-workflow-trust`; no source, test, benchmark, world, automation, tool, `TASKS.md`,
> `BACKLOG.md`, `TECH_DEBT.md`, `CLEANUP_ANSWERS.md`, `README.md`, DOCX or thesis file was edited;
> nothing was merged or pushed.

---

## Verdict
PASS

D85 is complete within its declared workflow-harness/docs/tests-only scope and satisfies every
decision D85-D1–D9 and task D85-T1–T6. The branch diff at the audited commit is 21 files,
+899/−224, all inside `.pi/`, `automation/`, `docs/engineering/WORKFLOW.md`,
`docs/engineering/AUDIT_ANSWERS.md` and `docs/guides/local-sandbox.example.json`. It contains no
`src/`, `benchmarks/`, `world/`, `migrations/`, `scenarios/`, Python `tests/`, `Makefile`,
dependency/lockfile, tooling, schema, fixture, thesis or DOCX change. Under D84-D1 this is
docs/tooling-only (0 qualifying paths), so cleanup-D85 is skipped after merge and the architect
folds the register updates plus the handed-off `TASKS.md` header-guidance line into housekeeping.

The gate's own features fired in the audited sample:

- **D2 sandbox write surface: 5/5 agent-level targets blocked** in the tool layer (`bin/pi`,
  `settings.json`, `models-store.json`, `trust.json`, `extensions/foo.ts`) even under a permissive
  `allowWrite` that re-adds the agent dir; 5/5 guarded paths are emitted as kernel denials after
  every allow in the Seatbelt profile (structural check); kernel probes remain host/CI-verified.
- **D3 `WorkflowWrite` enforcement fired**: sandbox policy cases for 3 roles (implementer/cleaner
  allowed with full header, auditor still denied; partial header keeps `.pi` denied); scope check
  denied implementer+cleaner without header, allowed both with it, denied auditor, denied both with
  partial header; merge-gate refused undeclared and partial deltas, passed fully covered branch.
- **D4 persisted cap fired**: `remediation_rounds=1, steps=3` persisted in `status.json`; resume
  with `--max-rounds 1` stopped at `max-rounds` without running a second remediation (1 case);
  `gate-state --reset` clears counters and new gate id starts at zero.
- **D5 shared key/phase fired**: gate id `G 9(x)` maps to `G_9_x_-feature` on both loop and
  supervisor (1 case); stale `Branch:` header still resolves `T10-cleanup` from the real
  `chore/*` worktree (1 case).
- **D6 explicit `--by` fired**: missing `--by`/`PI_ROLE` refused (1), `--by cleaner` refused (1),
  `PI_ROLE=architect` accepted (1); all four call sites plus the conductor hint pass `--by architect`.
- **Provider arms: 0** (negative result by D85-D7 — harness/docs/tests-only, no provider pair;
  manifest hash unchanged at `d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3`).

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d85-workflow-trust` (matches `TASKS.md`) |
| Branch | `feature/d85-workflow-trust` |
| HEAD (audited) | `7cee95555f4e41f5259f358a6806b360de92f647` (`feat(D85): workflow trust hardening + loop robustness`) |
| Main at audit | `3879576738f374acb3eaa2d250c5ef2eceee2d09` (`Contains main: yes`; `git merge-base --is-ancestor main HEAD` rc=0) |
| Worktree status | clean at audit start and after all checks (`git status --porcelain` empty) |
| Branch diff vs `main` | 21 files, +899/−224 |
| Forbidden / sensitive-path diff | `src/**`, `benchmarks/**`, `world/**`, `migrations/**`, `scenarios/**`, `tests/**`, `Makefile`, `README.md`, `docs/engineering/TASKS.md`, `docs/engineering/BACKLOG.md`, `docs/engineering/TECH_DEBT.md`, `docs/thesis/**`, DOCX, `pyproject.toml`, `uv.lock` → empty |
| Waiver | none |

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| Contract / worktree resolution | PASS | `automation/workflow/gate-root.sh --status` → `Gate: D85`, `Lifecycle: implementing`, `Branch: feature/d85-workflow-trust`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d85-workflow-trust`, `HEAD: 7cee955`, `Contains main: yes`, `Clean: yes`. `git rev-parse HEAD main` → `7cee95555f4e41f5259f358a6806b360de92f647`, `3879576738f374acb3eaa2d250c5ef2eceee2d09`; `git merge-base --is-ancestor main HEAD` rc=0. `bash automation/workflow/check-role-scope.sh implementer main` → `check-role-scope: OK (implementer, base=main)` (rc=0); `git diff --check` clean (rc=0). |
| D85-T1 / D2 sandbox `~/.pi/agent` surface | PASS | Role policy `allowWrite` is now `[workdir, gitdir, "/tmp"]` with `~/.pi/agent` removed (`automation/workflow/prepare-worktree-sandbox.py:267-272`); default template narrowed to `[".", "/tmp"]` (`automation/workflow/sandbox-config.mjs:191`, `.pi/extensions/local-sandbox/index.ts:148`); example JSON narrowed (`docs/guides/local-sandbox.example.json:37-40`). `guardPaths` protects profile dir, policy config, `bin`, `settings.json`, `models-store.json`, `trust.json` and `extensions/` (`.pi/extensions/local-sandbox/index.ts:182-194`), `refresh()` appends them to layer-2 `denyWrite` (`:604`), the tool gate uses `denyWrite` before `allowWrite` (`:766-776`), and both kernel backends emit `policy.guardPaths` last (`.pi/extensions/local-sandbox/lib/backends/seatbelt.ts:98-101`, `bubblewrap.ts:191-193`). Negative tests: `automation/tests/test-sandbox.ts:351` (`sandbox: default policy omits ~/.pi/agent allowWrite and guards agent files (tool layer)` — asserts default allowWrite omits `~/.pi/agent`, all 5 guards present, all 5 tool-layer writes blocked under `allowWrite=[root, agentDir]`, normal worktree file allowed) and `:828` (`backend: guard paths deny agent-level writes ...` — kernel probe for all 5 targets plus normal root write). Workflow policy assertions at `automation/tests/test-workflow.sh:208-210` and `:949-957`. Independent direct run (temp symlink to the installed Pi node_modules, removed afterwards; tree clean): `node --experimental-transform-types automation/tests/test-sandbox.ts` → `PASS  sandbox: default policy omits ~/.pi/agent allowWrite and guards agent files (tool layer)`; independent structural check of `buildSeatbeltProfile` (temp `/tmp` script) → `PASS structural: default allowWrite excludes ~/.pi/agent; Seatbelt profile denies all 5 guarded agent paths after allows`. Nested Seatbelt is environment-blocked in this role session (`sandbox-exec: sandbox_apply: Operation not permitted`, rc=71), matching WORKFLOW § CI-only verifications. |
| D85-T2 / D3 enforcement deny + `WorkflowWrite:` | PASS | Deny lists add `automation`+`.pi` for implementer and cleaner and `.pi` for auditor (`automation/workflow/prepare-worktree-sandbox.py:37-86`); `workflow_write_allow()` reads `WorkflowWrite:` from main's `TASKS.md` and only implementer/cleaner receive it (`:134-137,273-282`), with `filter_deny_write` narrowing/removing matching entries. `check-role-scope.sh` reads `WorkflowWrite:` from main's `TASKS.md` (`automation/workflow/check-role-scope.sh:48`), adds `workflow_path_allowed` (`:91-93`), and rejects `automation/*`/`.pi/*` for implementer and cleaner unless covered (`:220-232,245-255`); auditor remains limited to `AUDIT_REPORT.md` (`.pi` denied). `merge-gate.sh` reads `WorkflowWrite:` (`automation/workflow/merge-gate.sh:84-102`) and refuses any `merge-base..branch` delta under `automation`/`.pi` not covered by the header (`:157-171`). Docs: `docs/engineering/WORKFLOW.md:388-395,465-468,762-769`. Tests (`automation/tests/test-workflow.sh`): `D85 WorkflowWrite policy exception: implementer/cleaner allowed automation+.pi, auditor still denied; partial header keeps .pi denied` (`:959-999`), `D85 role scope: automation/.pi denied without WorkflowWrite, allowed with it, .pi still denied with partial header` (`:1001-1060`), `D85 merge-gate refuses undeclared automation/.pi branch delta and passes with WorkflowWrite` (`:1062-1118`); all PASS in the independent run (`PASS` output at `/tmp/d85-test-workflow.out:151-153`). |
| D85-T3 / D4 persisted remediation cap | PASS | `gate-state.mjs` persists numeric `remediation_rounds` and `steps` with kebab/snake aliases and maps `--exit-code` (`automation/workflow/gate-state.mjs:82-100`); `--reset` clears them unless explicitly passed. `gate-loop.sh` always forwards counters in `write_state` (`automation/workflow/gate-loop.sh:165-169`), loads persisted counters only when `status.json.gate` matches the current gate id (`:177-203,398-400`), increments `remediation_rounds` before each `run-remediate`/`run-cleanup-remediate` (`:495,498`) and persists `steps` after each role step. Tests (`automation/tests/test-workflow.sh`): `D85 persisted remediation cap: remediation_rounds/steps survive resume and --max-rounds trips without another remediation` (`:1133-1159`, asserts `status.json` has `remediation_rounds=1, steps=3` then resume stops `max-rounds` with still one implementer/implement and one implementer/remediate), `D85 gate-state: persists counters/exitCode, --reset clears counters (explicit values kept), snake alias works` (`:1161-1187`), `D85 new gate id starts persisted counters at 0` (`:1188-1200`); all PASS. |
| D85-T4 / D5 shared state-dir key + real phase | PASS | New `automation/workflow/gate-key.mjs:11-13,23-38` exports one `sanitizeGate` (`[^\w.-]+` → `_`) plus CLI direct invocation; supervisor imports it (`automation/workflow/gate-supervisor.mjs:25`) for state/approvals/log paths (`:118,204,321`), and gate-loop computes `gate_key` via that CLI with a matching `sed` fallback (`automation/workflow/gate-loop.sh:121-128`). Supervisor derives phase from the actual worktree branch (`gate-supervisor.mjs:75-85,97-115`), falling back to `Branch:` only when no worktree branch is available. Tests (`automation/tests/test-workflow.sh`): `D85 gate-key: gate id G 9(x) maps to the same G_9_x_-feature state dir in loop and supervisor` (`:1202-1224`), `D85 real phase: stale Branch: header does not change the phase when the worktree branch is chore/*` (`:1226-1245`); both PASS. |
| D85-T5 / D6 explicit `--by` + call sites | PASS | `automation/workflow/approvals.mjs:218-220` removes the `"architect"` default: `by = opts.by || process.env.PI_ROLE`, missing → `fail`, any non-architect still refused; usage text updated (`:12-13`). All call sites updated to `--by architect`: `.pi/prompts/approvals.md:15`, `.pi/prompts/run-gate.md:44`, `.pi/roles/architect.md:46-47,88`, `docs/engineering/WORKFLOW.md:194,197`, plus the conductor hint (`automation/workflow/gate-loop.sh:456`); repo-wide grep for `approvals.mjs answer` finds no un-updated invocation. Test `D85 approvals answer: missing --by fails, non-architect fails, PI_ROLE=architect succeeds` (`automation/tests/test-workflow.sh:1120-1131`) PASS. |
| D85-T6 / D1 trust model + D7/D8 discipline | PASS | `docs/engineering/WORKFLOW.md:208-213` contains the honest trust-model paragraph: merge approval is a record, not a signature; written by the trusted architect under explicit owner instruction or recorded standing delegation; `merge-approve --by human` is self-declaration not authentication; nothing technical blocks bare `git merge`; `merge-gate.sh --require-human-approval` run by the conductor is the only enforcement; cooperative-LLM assumption; sandbox is defence in depth not a jail; signed approval parked in `BACKLOG.md` § D85-a (present on main). `TECH_DEBT.md` untouched (`git diff --name-only main...HEAD -- docs/engineering/TECH_DEBT.md` empty); D85-D9 parked items stay in `BACKLOG.md` § D85-b. |
| Scope proof (D7) / cleanup-skip | PASS | `git diff --name-status main...HEAD` = modified `.pi/extensions/local-sandbox/{README.md,index.ts,lib/backends/bubblewrap.ts,lib/backends/seatbelt.ts}`, `.pi/prompts/{approvals.md,run-gate.md}`, `.pi/roles/architect.md`, `automation/tests/{test-sandbox.ts,test-workflow.sh}`, `automation/workflow/{approvals.mjs,check-role-scope.sh,gate-loop.sh,gate-state.mjs,gate-supervisor.mjs,merge-gate.sh,prepare-worktree-sandbox.py,sandbox-config.mjs}`, added `automation/workflow/gate-key.mjs`, modified `docs/engineering/AUDIT_ANSWERS.md`, `docs/engineering/WORKFLOW.md`, `docs/guides/local-sandbox.example.json`. `git diff --name-only main...HEAD -- src benchmarks world migrations scenarios tests Makefile pyproject.toml uv.lock docs/thesis docs/engineering/TASKS.md docs/engineering/BACKLOG.md docs/engineering/TECH_DEBT.md README.md` → empty; 0 qualifying paths (`src/`, `benchmarks/`, `world/`, `migrations/`, `scenarios/`), so cleanup-D85 is skipped per D84-D1. The two `.pi/prompts` edits are the D85-D6-mandated call-site update, not engine prompt content. |
| Manifest / benchmark neutrality / zero provider arms | PASS | No `src/`, `tools/`, `world/`, `benchmarks/harness/`, `scenarios/` or `migrations/` change (`git diff --name-only main...HEAD -- src tools world benchmarks/harness scenarios migrations` empty). Independently generated manifest `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python tools/prompt_manifest.py manifest --s2 --out /tmp/d85-audit-manifest.json` → sha256 `d2c2f51f003586aa8562b10b12d521b1f09155ba70f69302608761695ae5a7e3` (rc=0), identical to the prior recorded D84/main manifest; zero provider arms, no re-stamp. Bench rows remain `stamped f2abae18fafcfbd6e56c732921fa407bd3252024; benchmark-neutral cleanup since`. |
| `make audit` | PASS | `UV_CACHE_DIR="$PWD/.venv/.cache/uv" make audit` (from worktree) → `audit: 0 fail, 0 warn, 12 info` (rc=0), including `INFO dead-ref 1512 path-like tokens checked in 31 docs; 26 allowlisted/historical` and `INFO gate-status README gate-status block matches 119 closed gates`. |
| Lint / format / typecheck | PASS | `make lint` → `All checks passed!` and `323 files already formatted` (rc=0). `make typecheck` → `Success: no issues found in 115 source files` and `Success: no issues found in 2 source files` (rc=0). |
| Python test suites | PASS | `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` (from worktree) → `1950 passed in 8.50s` (rc=0). Integration/concurrency not re-run: the diff touches no engine, source, migration, fixture, schema or benchmark file. |
| Workflow / prompt / preflight / syntax | PASS | `bash automation/tests/test-workflow.sh` → `All workflow script tests passed.` (rc=0, 45 PASS lines including all 10 D85 cases). `node automation/tests/test-prompt-consistency.mjs` → `PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)` (rc=0). `bash automation/workflow/preflight.sh` → `preflight: 0 fail, 1 warn` (rc=0; warn = 18 recorded headless sandbox denials in `.runtime/sandbox-denials.jsonl`). `node --check` on changed `.mjs` files rc=0; `ast.parse` of `prepare-worktree-sandbox.py` OK. |
| Environment-limited commands | PASS (named skip) | `make test-sandbox` cannot install `tsx` in this role sandbox: `npm error code E403 ... GET https://registry.npmjs.org/tsx` (no local `node_modules`, shared `.runtime/node-toolchain` absent). `make typecheck-extensions` likewise: `npm error code E403 ... GET https://registry.npmjs.org/@types%2fnode`. Independently compensated: direct `node --experimental-transform-types` run of `automation/tests/test-sandbox.ts` (temp symlink to installed Pi node_modules, removed afterwards) executed all changed TS modules and printed `PASS  sandbox: default policy omits ~/.pi/agent allowWrite and guards agent files (tool layer)` before the pre-existing proxy loopback test stopped on `listen EPERM: operation not permitted 127.0.0.1` (nested-sandbox environment limit); the Seatbelt guard profile was independently checked structurally (all 5 guard denials emitted after allows). CI's `workflow-scripts` job installs `typescript@7.1.2`, `@types/node@26.6.12`, `typebox@1.3.27`, runs `tsx automation/tests/test-sandbox.ts` and `tsc -p automation/tests/tsconfig.types.json` on ubuntu/macos/windows (`.github/workflows/ci.yml:85-125`). `shellcheck` is not installed on this host; CI runs it. |

## Blockers

None.

Non-blocking notes:

- **Architect housekeeping (handed off in `AUDIT_ANSWERS.md`):** D85-D3 asks for the
  `WorkflowWrite:` header guidance in `TASKS.md` as well as `WORKFLOW.md`. `TASKS.md` is
  architect-owned and hard-denied to the implementer, so the implementer recorded the rule in
  `WORKFLOW.md:388-395,465-468` and handed the `TASKS.md` header-guidance copy to the architect.
  The architect should fold that line (and any register updates/candidates from
  `AUDIT_ANSWERS.md`) into the housekeeping commit and record the D84-D1 cleanup skip
  (0 qualifying paths). This is the intended D85/architect flow, not an implementer scope miss.
- **Environment-limited verification (not a code finding):** `make test-sandbox` and
  `make typecheck-extensions` fail at local dependency install with npm `E403` because the role
  sandbox has no offline node toolchain; the implementer recorded the named skip and exact errors,
  and the changed tool-layer test plus a structural Seatbelt guard check were independently
  re-run here. CI's `workflow-scripts` job is the host/3-OS verifier for the full `tsx` suite and
  strict `tsc` typecheck.
- **Evidence prose nit:** a few `AUDIT_ANSWERS.md` test line ranges are slightly offset from the
  final file (e.g. D85 workflow test block starts at `automation/tests/test-workflow.sh:949-957`
  for sandbox-config and `:959-1118` for policy/scope/merge-gate, not `:959-999` for the first
  block alone as grouped in A2); every cited test exists and passes, so this is cosmetic only.
- **Recorded candidate (not approved here):** the implementer notes `.runtime/node-toolchain` is
  absent on this host, so local `make test-sandbox` / `make typecheck-extensions` need a networked
  host/CI warm; not a code defect.

## Required remediation for this gate

None. D85 is ready for the architect to request merge approval. Only
`docs/engineering/AUDIT_REPORT.md` was written and committed on `feature/d85-workflow-trust`;
`TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `README.md`, `AUDIT_ANSWERS.md` and all source, test,
tool, benchmark, world, thesis and DOCX files were not edited by the auditor. Per D84-D1, after
merge the architect records the D85 **cleanup skip** in housekeeping and opens no cleanup-D85
worktree or loop.

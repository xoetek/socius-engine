# AUDIT_REPORT

Gate: D31
Commit: e7198448a5a0d93613fcb84bec6b2b4be3aa393b
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 58 — independent feature audit of `feature/d31-docker-socket` for gate **D31** (Docker
> daemon access without the TCP relay, macOS Seatbelt). The contract was read from `main`
> (`docs/engineering/TASKS.md`); all evidence was read from the recorded worktree resolved by
> `automation/workflow/gate-root.sh --status`, never from `main`'s older `AUDIT_REPORT.md`.
> Read-only audit: no `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `automation/**`, `tools/**`,
> `Makefile`, DOCX, `docs/thesis/**`, `TASKS.md`, `BACKLOG.md` or `TECH_DEBT.md` was edited. Only this
> file was written and committed; nothing was merged or pushed and no worktree was created or removed.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `.worktrees/d31-docker-socket` (matches `TASKS.md`; resolved by `gate-root.sh --status`) |
| Branch | `feature/d31-docker-socket` (matches `TASKS.md`) |
| Audited commit (branch HEAD) | `e7198448a5a0d93613fcb84bec6b2b4be3aa393b` |
| `main` | `f0bb5b4f57f526d1c8b459015a03ace53ab6dee9`; branch contains `main` (`yes`) |
| Worktree state | `Clean: yes` before the audit; `git status --short --branch` clean |
| Contract header | `Gate: D31`, `Lifecycle: implementing` (advisory), `Baseline: none` |

```text
$ automation/workflow/gate-root.sh --status
Gate: D31
Lifecycle: implementing
Branch: feature/d31-docker-socket
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d31-docker-socket
HEAD: e719844
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d31-docker-socket (...)

$ git -C <worktree> diff --name-status main...HEAD
M	.pi/extensions/local-sandbox/README.md
M	.pi/extensions/local-sandbox/index.ts
M	.pi/extensions/local-sandbox/lib/backends/seatbelt.ts
M	.pi/extensions/local-sandbox/lib/backends/types.ts
M	automation/tests/test-sandbox.ts
M	automation/tests/test-workflow.sh
M	automation/workflow/_common.sh
M	automation/workflow/preflight.sh
M	automation/workflow/prepare-worktree-sandbox.py
M	automation/workflow/role.sh
M	automation/workflow/sandbox-config.mjs
M	docs/REPO_MAP.md
M	docs/engineering/AUDIT_ANSWERS.md
M	docs/engineering/WORKFLOW.md
D	tools/docker_tcp_relay.py

$ git -C <worktree> diff --check
(empty, rc=0)
```

---

## 2. Acceptance audit

| Task | Verdict | Evidence |
|---|---|---|
| **A1** SBPL rule proven, not guessed | **PASS** (kernel probe environment-blocked locally per contract; CI macOS is verifier) | `seatbelt.ts:70-88` emits the per-path rule only in proxy mode. Pure test `automation/tests/test-sandbox.ts:262` (`seatbelt: unix-socket allow rules are exact and fail closed`) asserts exact rule text and widening guards. Kernel probe committed at `test-sandbox.ts:351` (`seatbelt: unix-socket allowlist connects allowlisted and denies non-allowlisted (macOS kernel probe)`) starts two Unix-socket servers, applies the generated profile via `/usr/bin/sandbox-exec`, and asserts `allowed == "connected"` and `denied == "error:EPERM"`; non-macOS/missing binary/nested-sandbox return named strings printed as `SKIP ... — environment-blocked: ...`, never a silent pass. Operator recorded in `AUDIT_ANSWERS.md:4852-4888`: modern `(allow network-outbound (remote unix-socket (path-literal "<path>")))`. Independently verified on owner macOS 26.6.2: Apple profile `/usr/share/sandbox/mds.sb:120-121` uses the same operator; `sandbox-exec` parses the generated rule (invalid SBPL rc=65, generated only fails at nested apply rc=71); nested Unix-socket listen returns `EPERM`. |
| **A2** Policy field + config wiring | **PASS** | `SandboxPolicy.allowUnixSockets` at `lib/backends/types.ts:37`; `Config` + parser/default at `index.ts:95,126-129,219,237-238`; pure `buildSandboxPolicy()` carries it at `index.ts:267-291` and is used by extension `buildPolicy()` at `index.ts:503-511`. Tilde/symlink resolution happens once in `buildSeatbeltProfile()` via `realPath(expand(p, policy.cwd))` at `seatbelt.ts:82-87`, matching filesystem-path treatment. Config→policy→profile test `test-sandbox.ts:305` loads a real `.pi/local-sandbox.json` with `~/...sock` and a symlinked directory, and asserts resolved real paths and absence of the link path. Generated worktree policy adds resolved macOS socket + `PI_SANDBOX_ALLOW_UNIX_SOCKETS` at `prepare-worktree-sandbox.py:172-224,215-224,272` (env override named `PI_SANDBOX_ALLOW_UNIX_SOCKETS`); user-level generator emits it at `sandbox-config.mjs:64-117,169-170`. Workflow test assertions at `test-workflow.sh:209-236,343-345`. |
| **A3** Seatbelt emission narrow / fail-closed | **PASS** | `seatbelt.ts:69-90`: `deny` still emits `(deny network*)` only; `proxy` emits `(deny network*)`, TCP loopback rules, then exactly one `remote unix-socket (path-literal ...)` per deduplicated non-empty socket path; `allow` branch unchanged (`(allow network*)` + deny ports). Test `test-sandbox.ts:262-303` asserts: empty allowlist contains no `unix-socket` rule; one socket yields the exact single-rule array; no path-less/unfiltered regex/subpath/prefix rule; no `(allow network*)` in proxy mode; deny output identical with/without sockets; allow output identical with/without sockets. Independent mutation check in a temporary `/tmp` copy (repo untouched): deleting rule emission made `test-sandbox.ts` fail rc=1; widening to `(allow network-outbound (remote unix-socket))` also failed rc=1. |
| **A4** macOS default `DOCKER_HOST` is the socket; preflight understands `unix://` | **PASS** | `_common.sh:286-303` resolves `DOCKER_SOCKET` (strips `unix://`) → `docker context inspect` only when endpoint starts `unix://` → `${HOME}/.docker/run/docker.sock`; `default_docker_host()` at `_common.sh:315-325` returns `unix://<resolved>` on Darwin, keeps Windows `npipe:////./pipe/docker_engine` and WSL2 `unix:///var/run/docker.sock`; `role.sh:324-327` exports `DOCKER_HOST` unchanged. `preflight.sh:71-115` handles `npipe://`, explicit `tcp://`, and `unix://` (`[ -S ]` socket check) with Windows/WSL branches preserved. Test `test-workflow.sh:349-414` passes under `PASS D31: macOS default Docker socket, overrides, Windows/WSL2 defaults and unix:// preflight`; live check in this worktree printed `default=unix:///Users/marcinnisio/.docker/run/docker.sock`, `resolved=/Users/marcinnisio/.docker/run/docker.sock`. |
| **A5** Relay retired | **PASS** | `DEFAULT_LOOPBACK_PORTS = [7687, 7474, 7688]` at `prepare-worktree-sandbox.py:32`; extension default `allowLoopbackPorts: [7687, 7474, 7688]` and `allowUnixSockets: []` at `index.ts:126-129`; `sandbox-config.mjs:169-170` no 2375 and emits socket field; `tools/docker_tcp_relay.py` deleted; `docs/REPO_MAP.md:12` and `docs/engineering/WORKFLOW.md:55-60,420-421,472,582-592` describe the socket path/no relay; extension README updated at `.pi/extensions/local-sandbox/README.md:94-97,180-201`. `test-workflow.sh:211,224,344` assert no 2375 in generated configs (passed). grep over allowed workflow/extension/docs paths finds no remaining 2375 default or relay reference (only negative assertions and a fake tcp context test fixture). |
| **A6** Scope | **PASS** | All 15 changed files map to the A6 allowed paths. `git diff --name-only main...HEAD -- src tests benchmarks world docs/thesis '*.docx' Makefile .github docs/engineering/TASKS.md docs/engineering/BACKLOG.md docs/engineering/TECH_DEBT.md` is empty. No CI job/step removed or weakened; no ruff/mypy/shellcheck/warning weakening; benchmark stamps remain valid (`INFO bench ... stamped b15a2d4...; only docs/artefacts changed since` for both summary files; no re-stamp). |
| **A7** Mechanical gate | **PASS** (one reproduced pre-existing pytest failure; Docker/loopback checks environment-only) | `make audit`: `0 fail, 1 warn, 8 info` (DOCX checkout-mtime WARN; `main` same tool: `0 fail, 0 warn, 8 info`); `ruff check` + `ruff format --check`: `All checks passed!` / `166 files already formatted`; `mypy --strict`: `Success: no issues found in 47 source files`; `test-prompt-consistency.mjs`: PASS; `test-workflow.sh`: `All workflow script tests passed.`; `bash -n` rc=0; `node --check sandbox-config.mjs` rc=0. pytest unit/contract/e2e: `1 failed, 350 passed`; sole failure `test_tracked_table_is_reproducible_and_labels_indistinguishable` is a pre-existing D25 generator-string mismatch (`bench/measurement_v2.py` vs `benchmarks/harness/measurement_v2.py`) reproduced identically on `main` (`1 failed in 0.15s`); no tests/benchmarks changed by D31. `test-sandbox.ts` via cached jiti/typebox: both new pure tests PASS, kernel probe prints named environment-blocked SKIP, then the pre-existing proxy suite hits outer-Seatbelt `listen EPERM: operation not permitted 127.0.0.1` before completing. Docker integration/concurrency remain daemon-gated (outer sandbox also cannot connect to `~/.docker/run/docker.sock`: `error:EPERM`). |
| **A8** Post-merge CI verification | **Deferred post-merge (architect's record)** | Not runnable from the feature worktree before merge; `.github/workflows/ci.yml` remains the intact 10-job workflow (`workflow-scripts` matrix includes `macos-latest`, running `npx --yes tsx automation/tests/test-sandbox.ts`). This is the expected post-merge verification step for the architect's merge record, not a pre-merge blocker. |

---

## 3. Commands run (in the active worktree at `e719844`)

| Command | Output |
|---|---|
| `automation/workflow/gate-root.sh --status` | `Gate: D31`, `Branch: feature/d31-docker-socket`, `HEAD: e719844`, `Contains main: yes`, `Clean: yes` |
| `make audit UV_CACHE_DIR=/tmp/d31-audit-uv-cache` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is documented DOCX checkout mtime; both bench rows `INFO ... stamped b15a2d4...; only docs/artefacts changed since` |
| `main` tree `.worktrees/d31-docker-socket/.venv/bin/python tools/audit_repo.py` | `audit: 0 fail, 0 warn, 8 info` (`rc=0`) |
| `.venv/bin/ruff check . && .venv/bin/ruff format --check .` | `All checks passed!` / `166 files already formatted` (`rc=0`) |
| `.venv/bin/mypy --strict src/socius_engine/{domain,graph,orchestrator,inference}` | `Success: no issues found in 47 source files` (`rc=0`) |
| `node automation/tests/test-prompt-consistency.mjs` | `PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)` (`rc=0`) |
| `bash automation/tests/test-workflow.sh` | All checks passed, including `PASS D31: macOS default Docker socket, overrides, Windows/WSL2 defaults and unix:// preflight` (`rc=0`) |
| `bash -n automation/workflow/*.sh automation/runtime/*.sh automation/tests/*.sh` | OK (`rc=0`) |
| `node --check automation/workflow/sandbox-config.mjs` | OK (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1 failed, 350 passed` — sole failure `test_tracked_table_is_reproducible_and_labels_indistinguishable` |
| same targeted D25 test on `main` (`f0bb5b4`) | `1 failed in 0.15s` — identical pre-existing failure |
| `NODE_PATH=<pi-release>/node_modules node <pi-release>/node_modules/jiti/lib/jiti-cli.mjs automation/tests/test-sandbox.ts` | `PASS seatbelt: unix-socket allow rules are exact and fail closed`; `PASS policy: config -> SandboxPolicy -> Seatbelt profile resolves ~ and symlinked sockets`; `SKIP seatbelt: ... macOS kernel probe — environment-blocked: nested Seatbelt (listen EPERM: EPERM)`; then pre-existing outer-sandbox `listen EPERM: operation not permitted 127.0.0.1` in proxy suite |
| mutation check in `/tmp` copy: drop socket-rule emission; widen to pathless `(remote unix-socket)` | both `rc=1` with assertion failures at `test-sandbox.ts:278` (repo tree untouched) |
| `/usr/bin/sandbox-exec -f /tmp/d31-invalid.sb /usr/bin/true` vs generated profile | invalid SBPL `rc=65`; valid modern unix-socket rule gives only `sandbox_apply: Operation not permitted`, `rc=71` |
| `node` listen on `/tmp/d31-probe.sock` / connect to `~/.docker/run/docker.sock` | `listen_error=EPERM ...`; `error:EPERM` (outer role Seatbelt) |
| `sh -c '. automation/workflow/_common.sh; ...'` | `os=Darwin`, `default=unix:///Users/marcinnisio/.docker/run/docker.sock`, `resolved=/Users/marcinnisio/.docker/run/docker.sock` |
| `git diff --check` / forbidden-path diff / `git status` | clean (`rc=0`); forbidden-path diff empty; no tracked changes before this report |

---

## 4. Environment-blocked notes (per D31 BLOCKED clause)

The auditor session runs inside the role's outer Seatbelt profile, so the local kernel probe cannot
apply a nested profile or bind a Unix socket:

```text
$ /usr/bin/sandbox-exec -f /tmp/d31-generated.sb /usr/bin/true
sandbox-exec: sandbox_apply: Operation not permitted   (rc=71)
$ node -e 'createServer().listen("/tmp/d31-probe.sock", ...)'
listen_error=EPERM listen EPERM: operation not permitted /tmp/d31-probe.sock
```

This is the contract's named environment-blocked condition, not a silent pass or a policy failure.
The committed probe (`test-sandbox.ts:351-420`) reports it explicitly via the harness `SKIP`, and
`workflow-scripts (macos-latest)` runs the same test outside this outer sandbox as the kernel-level
connect/deny verifier. Docker-backed integration/concurrency tests are likewise daemon/socket-gated
here and no D31 change touches `src/**` or `tests/**`.

Non-blocking observation outside A6's allowed path list: `docs/guides/local-sandbox.example.json:14`
and `docs/engineering/AUTONOMY_PLAN.md:60` still mention the old relay/2375. They are not generated
profiles and are outside the files A6 permits D31 to edit; leaving them untouched is correct scope
discipline, not a D31 finding.

---

## 5. Blockers

None for D31.

---

## 6. Required remediation for this gate

None.

---

## 7. Verdict

**PASS.** Every D31 acceptance item A1–A7 is implemented within the A6 scope with a test that
asserts the contract (A1 rule text + explicit-skip kernel probe; A2 config→policy→profile with
`~`/symlink resolution; A3 narrow/fail-closed emission proven by assertions and independent
mutation checks; A4 macOS socket default/overrides + Windows/WSL2 + `unix://` preflight; A5 relay
deleted and 2375 removed from defaults/docs; A6 scope/stamps clean; A7 mechanical gates green except
one pre-existing failure reproduced on `main`, with kernel/Docker checks environment-blocked per the
contract's BLOCKED clause). The SBPL operator is recorded and independently matched against Apple's
macOS 26.6.2 system profile and parser behaviour. A8 (10/10 post-merge CI) is the architect's
post-merge verification, not a pre-merge blocker. Ready for merge: **yes**.

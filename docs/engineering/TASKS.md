# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence, thesis), README status row updated in it. History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates accepted (M0–M9)**; submission artefact `v1.0-thesis`. P0-2 event injection (Round 31, `4386cac`). X2 (Round 41, merged `5b49a3e`); cleanup-X2 (`79374c5`); **D16** (Round 44, `99ef2b2`) — no measured repair-rate improvement; **D20** (Round 46, `a4c1d2a`) — classes classified, repeat gate wired, degeneracy not improved; **D21** (Round 48, `5e1d837`) — `rationale` advertised once, ambiguity moved not eliminated; **D25** (Round 49, `1bfdbb6`) — the instruments are now honest and they say **no run has ever changed the world**; **D23** (Round 51, `3ca01b5`) — accepted as an honestly reported **negative result**, **not merged** per A15 (`merge nothing`); **D27** (Round 52, merged `8610093`; cleanup-D27 Round 53, merged `ce06d95`); **D28** (Round 54, merged `96f0d29`; cleanup-D28 Round 55, merged `753f61a`) — CI Python 3.11 pin, script modes, extension-test deps, first notification dedupe; post-merge CI was 9/10, Windows `workflow-scripts` failure queued as D29; **D29** (Round 56, merged `da80ce7`; cleanup-D29 Round 57, merged `71d6ef2`) — Windows `expand` path test + gate-watch seen-marking/busy coalescing; A7 verified: run `50518359301` 10/10 green. **D31** (Round 58, merged `05e2ed8`; cleanup-D31 in progress) — Seatbelt Unix-socket allowlist, `DOCKER_HOST=unix://…` on macOS, relay retired; **A8 CI run `50521434284` is RED (9/10, Windows `test-workflow.sh`) → D32 remediation queued next**. Full records in `archive/TASKS-HISTORY.md`. Optional post-submission extension: **X1**. **Active gate: cleanup-D31 — docs/dead-code cleanup of D31.** **D31 round labels:** `D31-R1`, `D31-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace. D32 (D31 A8 remediation) is queued next; D30 (D23 agency capability) stays queued in `BACKLOG.md` behind it.

Gate: cleanup-D31
Worktree: .worktrees/chore-d31
Branch: chore/d31
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/chore-d31 (CLEANUP_ANSWERS.md, AUDIT_REPORT.md, TECH_DEBT.md)
Lifecycle: cleanup-audit
Baseline: none — sandbox-tooling gate; no product behaviour, benchmark or provider-arm change. D23's retained branch is untouched; D30 is queued in `BACKLOG.md`.

---

# D31 (active) — Docker daemon access without the TCP relay (macOS Seatbelt)

Human-owner decision 2026-12-19 (at the D29 merge boundary): the relay workaround is the next gate.
Goal: a sandboxed role on macOS reaches Docker Desktop's real Unix socket through the Seatbelt policy,
with no relay process running and no unauthenticated Docker TCP API on loopback.

## Where this gate starts (read from the tree)

1. `tools/docker_tcp_relay.py:1-9` — Docker Desktop 4.x removed the “expose on
   `tcp://localhost:2375`” checkbox; the daemon socket is `~/.docker/run/docker.sock`. The relay binds
   `127.0.0.1:2375` and forwards to that socket; it must be started by hand on the host and kept
   running.
2. `.pi/extensions/local-sandbox/lib/backends/seatbelt.ts:66-84` — `buildSeatbeltProfile()` in
   `proxy` mode emits `(deny network*)` and then only
   `(allow network-outbound (remote tcp "localhost:<port>"))` per `policy.allowLoopbackPorts`. A
   Unix-domain socket `connect()` is `network-outbound` too, so Seatbelt denies it — that is the whole
   reason the relay exists.
3. `automation/workflow/prepare-worktree-sandbox.py:29,157-166,213` —
   `DEFAULT_LOOPBACK_PORTS = [2375, 7687, 7474, 7688]` becomes `network.allowLoopbackPorts` in the
   generated `.pi/local-sandbox.json`; `.pi/extensions/local-sandbox/index.ts:95,126,197,213-214,456-460`
   parses it and adds the proxy port; `.pi/extensions/local-sandbox/lib/backends/types.ts:17-35` is
   `SandboxPolicy`. `automation/workflow/sandbox-config.mjs:111` writes the same field for the
   user-level config.
4. `automation/workflow/_common.sh:277-289` `default_docker_host()` — Windows native
   `npipe:////./pipe/docker_engine`, WSL2 `unix:///var/run/docker.sock` when present, **else**
   `tcp://localhost:2375`. `automation/workflow/role.sh:323-326` exports
   `DOCKER_HOST=${DOCKER_HOST:-$(default_docker_host)}`; `automation/workflow/preflight.sh:65-95`
   probes the endpoint and lines 72-75 say the relay is a macOS workaround (“no relay required” on
   Windows).
5. Measured cost of the workaround: roles blocked whenever the manual daemon is not running
   (`AUDIT_ANSWERS.md:1198-1201`, `:2738`; D29 audit Round 56 again found the relay down), and a fixed
   unauthenticated root-equivalent Docker API on `127.0.0.1:2375` reachable by every local process for
   as long as the relay runs (the real socket is owner-only — `srwxr-xr-x` on the owner's macOS host).
6. `docs/engineering/WORKFLOW.md:582-589` documents the relay as the macOS default;
   `docs/REPO_MAP.md:12` lists `tools/docker_tcp_relay.py`.

## D31-T1. Probe first: prove the Seatbelt Unix-socket allow rule (macOS)

The architect could not verify the SBPL syntax from a pi session: a nested `sandbox-exec` fails with
`sandbox_apply: Operation not permitted`, and a Unix-socket `bind` from the sandboxed shell fails with
`EPERM` (measured 2026-12-19). Do not write product policy on an unverified operator.

Deliverable: a **committed** test in `automation/tests/test-sandbox.ts` that
- builds the profile through `buildSeatbeltProfile()` for an allowlisted socket path and asserts the
  emitted rule text (pure function; runs everywhere);
- on macOS, when `sandbox-exec` and a Unix socket can actually be used (i.e. not inside an outer
  Seatbelt), starts a throwaway Unix-domain socket server under the temp dir, applies the generated
  profile to a probe process, and asserts **both** the successful `connect()` to the allowlisted socket
  **and** the denial of a second, non-allowlisted socket. `workflow-scripts (macos-latest)` in CI is the
  kernel-level verifier;
- when the apply cannot run (nested sandbox: `sandbox_apply: Operation not permitted` or `listen EPERM`),
  it reports that as an explicit, named environment-blocked skip — never a silent pass.

Record in `AUDIT_ANSWERS.md` which SBPL operator works on the owner's macOS version — modern
`(allow network-outbound (remote unix-socket (path-literal "<path>")))` or the older
`(allow network-outbound (literal "<path>"))` — with the probe command and its output.

## D31-T2. Policy field, config wiring and Seatbelt emission

Add an explicit socket allowlist to the sandbox policy (suggested name `network.allowUnixSockets:
string[]`, default `[]`; a Docker-specific field is acceptable if the implementer argues it is
narrower, state the choice):

- `SandboxPolicy` (`lib/backends/types.ts`) and the config parser (`index.ts`) with the same
  `expand`/`realPath` treatment as the filesystem paths, so `~` and symlinks resolve once;
- `buildSeatbeltProfile()` proxy branch emits the allow rule for exactly those paths, in addition to
  the existing allowed TCP ports; `deny` mode still emits `(deny network*)` only; `allow` mode is
  unchanged;
- `automation/workflow/prepare-worktree-sandbox.py` emits the macOS Docker socket path (resolved, not
  hardcoded — see T3) into the generated `.pi/local-sandbox.json`, plus an env override following the
  `PI_SANDBOX_*` convention;
- the bubblewrap backend's behaviour is unchanged (`--unshare-net` + the proxy Unix-socket relay).

Fail-closed is binding: an empty allowlist must emit no socket rule, and a non-allowlisted socket must
stay denied (A3/A5 below).

## D31-T3. Host default `DOCKER_HOST` on macOS and the relay retirement

- `_common.sh:default_docker_host()` returns `unix://<socket>` on macOS when `DOCKER_HOST` is unset,
  resolving the socket in this order: `DOCKER_SOCKET` env → `docker context inspect` (if `docker` is on
  PATH) → `~/.docker/run/docker.sock`; Windows npipe and WSL2 Unix-socket defaults stay exactly as
  they are.
- `preflight.sh` understands the `unix://` value (checks the socket exists instead of a TCP connect)
  and keeps the Windows/WSL2 branches.
- Retire the relay: remove `2375` from `DEFAULT_LOOPBACK_PORTS` and delete
  `tools/docker_tcp_relay.py` (with the `WORKFLOW.md`/`REPO_MAP.md` references). If the implementer
  judges a fallback is still needed for non-Docker-Desktop runtimes, stop and ask the architect before
  keeping it — do not leave a silent manual daemon in the default path.

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | SBPL rule proven, not guessed | test in `automation/tests/test-sandbox.ts` asserting the emitted rule text, plus a macOS kernel-level probe (allowlisted socket connects; non-allowlisted socket denied) that runs for real in `workflow-scripts (macos-latest)`; the exact operator recorded in `AUDIT_ANSWERS.md` with command + output; a nested-sandbox skip is explicit and named, never a silent pass |
| A2 | Policy field + config wiring | `SandboxPolicy` + parser + generated worktree policy carry the socket allowlist; a policy test asserts config → policy → profile for `~`-relative and symlinked paths |
| A3 | Seatbelt emission is narrow | profile text for a policy with one allowed socket contains exactly one allow rule for that path; with an empty allowlist it contains none; `deny` mode still denies all network; `allow` mode unchanged; a test fails if the rule were widened (e.g. bug `(allow network-outbound (remote unix-socket))` without a path filter, or allow-all) |
| A4 | macOS default `DOCKER_HOST` is the socket | `_common.sh` test (in `test-workflow.sh` or a policy test) covering macOS → `unix://<resolved socket>`, `DOCKER_SOCKET` override, Windows npipe and WSL2 `/var/run/docker.sock` unchanged; `preflight.sh` handles the `unix://` value |
| A5 | Relay retired | `2375` gone from `DEFAULT_LOOPBACK_PORTS` (no profile allows `localhost:2375`); `tools/docker_tcp_relay.py` deleted (or an explicit architect-approved fallback); `WORKFLOW.md`/`REPO_MAP.md` updated to the socket path |
| A6 | Scope | only `.pi/extensions/local-sandbox/**`, `automation/workflow/{_common.sh,role.sh,preflight.sh,prepare-worktree-sandbox.py,sandbox-config.mjs}`, `automation/tests/{test-sandbox.ts,test-workflow.sh}`, `tools/docker_tcp_relay.py`, `docs/REPO_MAP.md`, `docs/engineering/{WORKFLOW.md,AUDIT_ANSWERS.md}`, `README.md` status row; **no** `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `docs/thesis/**`, DOCX, `TASKS.md`/`BACKLOG.md`, CI step removal or warning/shellcheck/ruff/mypy weakening; benchmark stamps remain valid without a re-stamp |
| A7 | Mechanical gate | `node automation/tests/test-prompt-consistency.mjs`, `bash automation/tests/test-workflow.sh`, `test-sandbox.ts`, `bash -n` on automation scripts, ruff check+format, mypy strict, pytest unit/contract/e2e (Docker-dependent integration/concurrency only if a daemon/socket is reachable), `python3 tools/audit_repo.py` 0 fail |
| A8 | Post-merge CI verification | after the merge push, **all 10** GitHub Actions jobs on `main` (ubuntu/macos/windows `workflow-scripts` included) conclude success; the architect records the run id/URL in the merge record (any red job = remediation, not a pass) |

**BLOCKED, not FAIL, when:** the role sandbox cannot apply a nested Seatbelt profile or bind a Unix
socket (`sandbox_apply: Operation not permitted`, `listen EPERM`); record the exact error and the
committed probe, and let `workflow-scripts (macos-latest)` in CI be the kernel verifier. If the probe
shows the SBPL operator is unsupported on the owner's macOS version, stop and report the output — the
architect then chooses the documented fallback (a per-session ephemeral bridge inside the extension,
mirroring `linux-netns-relay.mjs`, killing the manual fixed-port daemon) before more code is written.

## Evidence format (binding for D31)

```text
claim
file:line
test name
command + output
```

Plus the probe output (SBPL rule + connect/deny result) and, for A3, the exact profile lines emitted
before and after the change.

## Out of scope (explicit)

- D30 agency work, `feature/d23-settleable-debt`, D26 sampling probe, TD-017 (scripted.py unpack
  defect), TD-018 (worktree `.venv`/uv cache), TD-019 (`check-role-scope` main-side false positive),
  TD-022 (`gate-watch.ts:178` always-true condition), TD-023 (cleaner main-sync sandbox denyWrite).
- No widening of the sandbox: the allow rule is per-path, loopback TCP stays as it is for
  Neo4j/Browser/proxy, no domain or port allowlisted beyond today, no `allow` network mode by default.
- No Windows npipe / WSL2 behaviour change beyond keeping the existing defaults green; no provider
  calls, benchmark re-stamp, thesis or DOCX change.

## Definition of done

A1–A8 hold; a sandboxed macOS role reaches Docker through the socket path with no relay process
running; the non-allowlisted socket stays denied by a test that fails if the rule is removed or
widened; Windows/WSL2 defaults unchanged; CI on `main` is 10/10 green after the merge push; the
auditor's PASS is the only thing that closes D31.

---

## D31 acceptance and merge record (architect, Round 58)

**Auditor verdict.** `AUDIT_REPORT.md` Round 58, audited commit
`e7198448a5a0d93613fcb84bec6b2b4be3aa393b`, branch tip
`fc319302e39c6f9401978d044dd066ff9953393f` (adds only `AUDIT_REPORT.md`), `Verdict: PASS`,
`Ready for merge: yes`, `Waiver: none`. A1–A7 verified; A8 is the post-merge CI check. Environment-only
gaps per the gate's BLOCKED clause: nested-Seatbelt kernel probe (`sandbox_apply: Operation not
permitted`, `listen EPERM`) — the committed probe runs for real in `workflow-scripts (macos-latest)`;
Docker integration/concurrency daemon-gated. Non-blocking observation left out of A6 scope:
`.pi/roles/implementer.md:25`, `docs/guides/local-sandbox.example.json:14`,
`docs/engineering/AUTONOMY_PLAN.md:60` still mentioned the old relay/2375 (fixed by the architect after
this merge, commit `…`).

**Human approval.** `approvals.mjs merge-approve` record `M-mxuqbq34-3fde`, approved by **human**,
bound to `feature/d31-docker-socket@fc319302e39c6f9401978d044dd066ff9953393f` ("y, try reaching github
again"); `merge-gate.sh --require-human-approval` -> `OK`.

**Merge record (no post-merge audit).** Merge commit `05e2ed8c9a2578301897b1e6b3cba38866ad85df`
(`--no-ff` of `feature/d31-docker-socket` into `main`), pushed (`origin/main` `f0bb5b4..05e2ed8`).

```text
$ git rev-parse HEAD^{tree} feature/d31-docker-socket^{tree}
4a012be23d5a8364261c2c2ca8000d6a9e8dba16  (merge tree == audited branch tree)
4a012be23d5a8364261c2c2ca8000d6a9e8dba16
$ git diff --stat e719844..05e2ed8
docs/engineering/AUDIT_REPORT.md | 224 +++++-----  (audit artefact only)
$ git ls-files benchmarks/results/external benchmarks/evidence | wc -l
17                                          (untouched)
$ .venv/bin/python tools/audit_repo.py
audit: 0 fail, 0 warn, 8 info
```

**What shipped.** `.pi/extensions/local-sandbox/lib/backends/seatbelt.ts` proxy branch emits one
`(allow network-outbound (remote unix-socket (path-literal "<resolved>")))` per allowlisted socket;
`SandboxPolicy.allowUnixSockets` + config parse/default (`index.ts`), `buildSandboxPolicy()`, generated
worktree policy (`prepare-worktree-sandbox.py`, env `PI_SANDBOX_ALLOW_UNIX_SOCKETS`) and
`sandbox-config.mjs`; `_common.sh` resolves the macOS socket (`DOCKER_SOCKET` → `docker context
inspect` → `~/.docker/run/docker.sock`) and `default_docker_host()` returns `unix://…` on Darwin
(Windows npipe / WSL2 Unix socket unchanged); `preflight.sh` handles `unix://`; `2375` removed from
`DEFAULT_LOOPBACK_PORTS`/extension defaults; `tools/docker_tcp_relay.py` deleted; tests in
`test-sandbox.ts` (exact rule text + fail-closed widening guards + macOS kernel probe) and
`test-workflow.sh`; docs updated. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`, thesis/DOCX,
CI or contract edit; benchmark stamps remain valid without a re-stamp.

**A8 post-merge CI check (RED — remediation required, not a pass).** GitHub Actions run
**`50521434284`** on `05e2ed8` (<https://github.com/xoetek/socius-engine/actions/runs/50521434284>)
concluded **failure: 9/10 jobs success**. Green: `unit`, `integration`, `concurrency`, `lint`,
`typecheck`, `shellcheck`, `audit`, `workflow-scripts` ubuntu + **macos** (the macOS job is the kernel
verifier for the new Unix-socket probe — it passed). Red: **`workflow-scripts (windows-latest)`**,
step 8 `bash automation/tests/test-workflow.sh`; steps 9–11 (`tsx test-sandbox.ts`, `esbuild`, `tsc`)
were skipped.

Most likely cause (the job log is unreachable from the architect sandbox — the log URL redirects to
`productionresultssa7.blob.core.windows.net`, which the proxy cannot reach, `curl` -> timeout): the new
D31 assertion `automation/tests/test-workflow.sh:225-229` checks
`net.allowUnixSockets.some((p) => p.endsWith("/d31-extra.sock"))`, but
`prepare-worktree-sandbox.py:unix_sockets()` emits `os.path.realpath(...)`, which on Windows returns
`C:\...\d31-extra.sock` (backslashes). Proof of the logic:
`["C:\\tmp\\tmp.X\\d31-extra.sock"].some(p => p.endsWith("/d31-extra.sock")) === false`, while the
same path with `endsWith("d31-extra.sock")` is true; the companion `every()` check in the same block is
already drive-letter/separator aware. **Unconfirmed until the exact `FAIL ...` line from the Windows
log is pasted by the owner.**

**Remediation.** Queued as **D32** in `BACKLOG.md` (next gate after cleanup-D31): make the D31
socket-path assertions separator-portable (and cover a Windows-style path explicitly), re-run the
workflow tests, and verify **10/10** CI on `main` after the fix merge.

**Post-merge cleanup.** `feature/d31-docker-socket` worktree and branch removed; cleanup worktree
`chore-d31` (branch `chore/d31`) created for the docs/dead-code pass. D23's unmerged branch retained.

## cleanup-D31 blocked-handoff triage (architect, 2026-12-19)

**Handoff.** `CLEANUP_ANSWERS.md` (cleanup commits `102e896`, `da92e67`) reported `Verdict: BLOCKED`
for the known **TD-023** friction: the cleaner sandbox `denyWrite` protects
`docs/engineering/TASKS.md`, so the required `git merge main` (`main` at `4d6243e`) failed with
`unable to unlink old ...: Operation not permitted`. No content conflict; the docs-only cleanup work
is complete on the branch (`TECH_DEBT.md`: TD-024/TD-025 candidate; `TECH_DEBT.md` + `CLEANUP_ANSWERS.md`
replaced D28-derived content with the D31 review).

**Decision: resolve, not waiver.** Not an external blocker; the architect performs the `main` sync.
Commit range under review: `05e2ed8..da92e67` (cleaner commits `102e896`, `da92e67`).

**Resolution.**

- Architect merges `main` (carrying the A8 RED record and this triage) into `chore/d31`;
  `git merge-base --is-ancestor main HEAD` rc=0.
- The stale `BLOCKED` handoff file is removed from the branch (content preserved in history at
  `da92e67`) so the conductor re-runs the cleaner; the cleaner re-verifies on the synced tree and
  rewrites `CLEANUP_ANSWERS.md` with `Verdict: READY`, `Main merge: <sha>`, `contains main=yes`.
- Missing evidence to produce: the synced-tree `CLEANUP_ANSWERS.md` (`Verdict: READY` + merge SHA) and
  the cleanup auditor's PASS.
- Void condition: if the synced tree changes anything beyond the docs-only delta
  (`docs/engineering/TECH_DEBT.md`, `docs/engineering/CLEANUP_ANSWERS.md`) plus the synced `main`
  files, or if the re-run checks fail, this triage is void and the auditor treats the handoff as FAIL.
- Note: D31's A8 CI is red on Windows (above). The cleanup merge is docs-only and does not fix it; its
  own CI run will show the same Windows red until **D32** lands. That is expected and recorded, not a
  cleanup failure.

---

## Gate history index

Full text (acceptance and merge records, D29/cleanup-D29, D28/cleanup-D28, D27/cleanup-D27, D23, D25,
D21, D20, D16, the X2/X1 gates, M9–M4) is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md).
This table is the index; it is not a contract.

| Gate | Verdict round | Outcome | Where |
|---|---|---|---|
| M4 inference client (API-only) | Round 10 | accepted | archive |
| M5 turn pipeline, S2 endpoint | Round 13 | accepted | archive |
| M6 activation, batching, scale, CI | Round 16 | accepted | archive |
| M7 replay, view, 50-tick evidence | Round 18 | accepted | archive |
| M8 consistency checker, baselines, matrix | Round 23 | accepted | archive |
| M9 submission readiness | Round 25 | accepted | archive |
| X1 external provider pilot | Round 26 | delivered post-submission; archived | archive |
| X2 narrator + repair A/B | Rounds 30–41 | accepted; merged `5b49a3e` | archive |
| cleanup-X2 | cleanup audits 1–2 | accepted; merged `79374c5` | archive |
| D16 decision-envelope normalisation | Round 44 | accepted; merged `99ef2b2` — no measured improvement | archive |
| D20 technical soundness | Round 46 | accepted; merged `a4c1d2a` — classes classified, degeneracy not improved | archive |
| D21 prompt-contract clarity | Round 48 | accepted; merged `5e1d837` — mechanism confirmed, ambiguity moved | archive |
| D25 measurement honesty | Round 49 | accepted; merged `1bfdbb6` — **no run ever changed the world**; A13 review gap | archive |
| D23 settleable debt | Round 51 | accepted as **negative result; not merged** (A15 `merge nothing`) | archive |
| D27 benchmark/test runtime | Round 52 | accepted; merged `8610093` — one-row bench 5.2 s, re-stamp 8.8 min, 0 diffs | archive |
| cleanup-D27 | cleanup Round 53 | accepted; merged `ce06d95` — docs-only, benchmark-neutral | archive |
| D28 CI green + notification hygiene | Round 54 | accepted; merged `96f0d29` — Python 3.11 pin, script modes, deps order, notification dedupe; CI 9/10 | archive |
| cleanup-D28 | cleanup Round 55 | accepted; merged `753f61a` — docs-only (TD-020/TD-021 candidates), benchmark-neutral | archive |
| D29 CI Windows green + gate-watch hardening | Round 56 | accepted; merged `da80ce7` — Windows `expand` test, seen-marking, busy coalescing; A7 CI run id pending | archive |
| cleanup-D29 | cleanup Round 57 | accepted; merged `71d6ef2` — docs-only (TD-020/021 done, TD-022 candidate), benchmark-neutral | archive |
| **D31 Docker socket without the TCP relay** | Round 58 | accepted; merged `05e2ed8` — Seatbelt Unix-socket allowlist, macOS `DOCKER_HOST=unix://…`, relay deleted, port 2375 dropped | archive |
| cleanup-D31 | — | in progress, this file | — |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.

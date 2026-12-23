# local-sandbox

Zero-download, OS-level sandboxing for pi on **macOS, Linux and Windows**. Nothing is installed:
it uses Node built-ins plus whatever kernel sandbox the OS already provides.

| Platform | Kernel layer (layer 1) | Tool path policy (layer 2) | Prerequisite |
|---|---|---|---|
| macOS | Apple Seatbelt (`/usr/bin/sandbox-exec`, ships with macOS) | yes | none |
| Linux | bubblewrap (`bwrap`) | yes | `bwrap` on `PATH` + unprivileged user namespaces |
| Windows | — (no zero-download kernel sandbox exists) | yes | none |

On Windows (or on a Linux host without `bwrap`) the extension still arms layer 2: `read`,
`write`, `edit`, `grep`, `find` and `ls` are confined by the path policy, while shell commands
run with the surrounding OS permissions. Startup and `/sandbox` say so explicitly. Set
`"requireKernelSandbox": true` to refuse shell commands instead of running them unconfined.

## Files

| Path | Purpose |
|---|---|
| `index.ts` | extension entry point: config, approvals, proxy lifecycle, tool policy, commands |
| `lib/policy.ts` | platform-neutral path expansion, symlink resolution, glob/prefix matching |
| `lib/backends/types.ts` | backend contract (`SandboxBackend`, `SandboxPolicy`, …) |
| `lib/backends/seatbelt.ts` | macOS Seatbelt backend (SBPL profiles) |
| `lib/backends/bubblewrap.ts` | Linux bubblewrap backend (bind mounts + network namespaces) |
| `lib/backends/none.ts` | fallback backend: layer 1 off, layer 2 only |
| `lib/backends/select.ts` | picks the backend for the current OS / config |
| `lib/local-sandbox-proxy.ts` | internal HTTP/HTTPS CONNECT proxy (TCP and Unix socket) |
| `lib/linux-netns-relay.mjs` | in-sandbox TCP→Unix relay for proxy mode on Linux (not an extension) |
| `~/.pi/agent/extensions/local-sandbox.json` | global policy |
| `<project>/.pi/local-sandbox.json` | nearest project policy (walks up from cwd), merged over global |
| `~/.pi/agent/sandbox/pi-sandbox-<pid>-<hash>*` | generated profile (macOS) and proxy socket (Linux) — read it to see the truth |

Generated files are per **process + working directory**, so concurrent pi sessions, subagents
and second terminals never overwrite each other's policy. Files of exited processes are pruned
on the next `refresh()`. (`~/.pi/agent/local-sandbox-profile.sb` is the old shared macOS path;
if it still exists from a previous version, delete it once every pi session has been restarted
— `/sandbox` warns while it is present.)

## Commands

- `/sandbox` — active policy, backend, platform + warnings
- `/sandbox test` — self-test the real kernel sandbox (PASS/FAIL)
- `pi --no-sandbox` — disable for one run (both layers)
- `pi --network-mode <mode>` — override network mode for one run (`allow`, `deny`, `ask`, `proxy`)
- `"enabled": false` in config — disable everywhere

## Two enforcement layers

1. **Kernel layer (macOS/Linux, when available).** The `bash` tool and your `!` commands run
   inside the OS sandbox. Denials are real `EPERM` from the kernel — they hold for python,
   perl, node, `cc`, anything the shell runs, and they survive symlinks. On session start the
   configuration is validated by actually running a probe; if it cannot be armed (missing
   helper, nested sandbox, disabled user namespaces) layer 1 is reported off with a warning
   instead of failing silently.
   - **macOS:** `sandbox-exec -f <agentDir>/sandbox/pi-sandbox-<pid>-<hash>*.sb`. One SBPL
     profile per session and network variant.
   - **Linux:** one `bwrap` invocation per command. The host filesystem is mounted read-only;
     `allowWrite` entries and the temp dir are re-bound read-write; `denyWrite` entries are
     re-bound read-only (missing ones are pinned with an empty read-only placeholder that is
     removed after the command); `denyRead` directories are replaced by an empty tmpfs and
     files are hidden behind `/dev/null`; the command runs in its own PID/IPC namespace with a
     fresh `/proc`.
2. **Tool policy (all platforms).** `read`, `write`, `edit`, `grep`, `find`, `ls` do not go
   through a shell, so their `path` argument is checked in `tool_call` and the call is blocked
   with a reason. Nested calls from extensions and `codemode` scripts pass through the same
   handler. This layer also works where no kernel sandbox exists.

## Self-protection (not configurable)

A sandboxed command or tool that can edit the policy it is about to load, or the agent files a
later command runs, governs the *next* command. So the sandbox always protects these paths last,
after every allow:

- `<agentDir>/sandbox/` — generated profiles, sockets
- `~/.pi/agent/extensions/local-sandbox.json` and the nearest project `local-sandbox.json` — the policies
- `<agentDir>/bin/` — the installed pi binary and wrappers
- `<agentDir>/settings.json`, `<agentDir>/models-store.json`, `<agentDir>/trust.json` — agent-level state
- `<agentDir>/extensions/` — the extension source

Every protected path is added to the layer-2 `denyWrite` list as well as the kernel policy, so
both shell commands and pi's `write`/`edit` tools refuse to modify them, even if a permissive
user policy re-adds `~/.pi/agent` to `allowWrite`. Deliberately **not** configurable: a hostile
project config must not be able to switch this off. New sessions still write their own generated
profiles under `<agentDir>/sandbox/` outside the sandbox.

## Config reference

```jsonc
{
  "enabled": true,
  "backend": "auto",            // "auto" | "seatbelt" | "bubblewrap" | "none"
  "requireKernelSandbox": false, // true = refuse shell commands when layer 1 is unavailable
  "network": {
    "mode": "allow",            // "allow" | "deny" | "ask" | "proxy"
    "offline": false,           // legacy alias: true = deny (mode wins when set)
    "denyPorts": [],            // e.g. [25, 3306] — outbound TCP+UDP ports denied (macOS/proxy)
    "denyDomains": [],          // exact/wildcard domains; enforced only in proxy mode
    "allowDomains": [],         // proxy mode: pre-approved hosts, checked after denyDomains
    "allowLoopbackPorts": [7687, 7474, 7688], // proxy mode: loopback TCP allowlist (proxy port auto-added)
    "allowUnixSockets": []      // proxy mode: exact Unix-domain socket paths (e.g. ~/.docker/run/docker.sock)
  },
  "filesystem": {
    "denyRead":   ["~/.ssh", "~/.aws", "~/.gnupg", "~/.config/gcloud", "~/.docker/config.json", "~/.pi/agent/auth.json", ".env", "**/.env", "**/*.local.env"],
    "allowWrite": [".", "/tmp"],                  // directory prefixes (agent files stay protected)
    "denyWrite":  [".env", ".env.*", "*.pem", "*.key", "~/.pi/agent/auth.json"],
    "allowWriteAll": false      // true = no write restriction at all
  },
  "envDeny": ["*_API_KEY", "*_TOKEN", "*_SECRET", "AWS_*", "GH_TOKEN", "GITHUB_TOKEN"],
  "envAllow": ["LLM_API_KEY", "LLM_SYSTEM2_API_KEY"], // never stripped; remove to hide provider keys from shell
  "notify": true
}
```

The example machine policy lives at [`docs/guides/local-sandbox.example.json`](../../docs/guides/local-sandbox.example.json). It is
a template for `~/.pi/agent/extensions/local-sandbox.json`, not a committed machine policy. Set
`network.allowDomains` to your provider's hostname (or export a machine-local file generated from
`LLM_BASE_URL`) rather than editing code.

Default `denyRead` protects `.env`, `*.local.env`, `~/.pi/agent/auth.json` and the usual cloud credential
directories. `envDeny` strips generic secrets from sandboxed shell commands; model-provider keys
(`LLM_API_KEY`, `LLM_SYSTEM2_API_KEY`) are exempt through `envAllow` by default so provider-backed gates can run
inside the role sandbox. If you do not run provider arms from shell commands, remove them from `envAllow` (or set
`envDeny` to also strip `LLM_*`). Headless `ask`/`proxy` denials are appended to `.runtime/sandbox-denials.jsonl` and recorded as a pending
request in `.runtime/approvals/<gate>.jsonl` (role `sandbox`, default `deny`), so the architect sees them in
`approvals.mjs pending` and the conductor pauses. Answering the queue does not auto-grant network: update
`allowDomains`/`allowLoopbackPorts`/`allowUnixSockets` or rerun with explicit policy.

Semantics:

- `~` is expanded; relative paths resolve from the working directory; symlinks are resolved on
  both sides (`/tmp` → `/private/tmp` on macOS). Matching is case-insensitive on Windows and
  accepts both `/` and `\`.
- On Windows, POSIX-flavoured config paths still work: `/tmp` maps to the user temp directory
  and `/c/Users/me` maps to `C:\Users\me`.
- Project policy discovery walks up from the working directory to the nearest
  `.pi/local-sandbox.json`, so pi started in a subdirectory (and a subagent pointed at one)
  still gets the repo policy.
- `backend: "auto"` picks Seatbelt on macOS and bubblewrap on Linux. `"none"` is valid
  everywhere and disables only the kernel layer.
- `network.mode` controls shell network access:
  - `"allow"` — network allowed (subject to `denyPorts` where the backend supports port filtering).
  - `"deny"` — all shell network blocked (Seatbelt: `(deny network*)`; Linux: `--unshare-net`).
    Same as legacy `offline: true`.
  - `"ask"` — before each **agent** `bash` command, prompt:
    `Allow once / Allow for session / Deny / Deny for session`. Denying still runs the
    command, but with network denied. `!` commands you type yourself are not prompted; they use
    the network-allowed variant. Approval is per command, not per socket: once a command is
    allowed it can open any number of connections until it exits.
  - `"proxy"` — per-connection prompt through a local HTTP/HTTPS proxy. See **Proxy mode**.
    This is the only mode where `denyDomains` is enforced.
- `network.mode: "ask"` and `"proxy"` are fail-closed: they need layer 1. If the kernel
  sandbox cannot be armed, agent bash commands are refused rather than run unsandboxed.
  `"allow"`/`"deny"` fall back to unconfined shell execution unless `requireKernelSandbox` is
  true, and warn about it.
- In a subagent, ask/proxy prompts are tunneled over a local Unix socket to the parent pi
  process, because the child runs headless. The parent shows the command or destination,
  cwd, and agent name. If the parent has no UI (print/JSON mode), no bridge exists and the
  request is denied.
- `network.offline` is the legacy way to select `deny` when `mode` is absent. Neither
  `offline` nor `mode` blocks pi's own provider API calls or in-process extension/MCP
  traffic.
- `network.denyPorts` denies outbound TCP and UDP on those ports at the kernel level on macOS.
  Bubblewrap cannot filter ports; Linux warns and suggests proxy mode (where the proxy
  enforces the list before forwarding).
- `network.denyDomains` **cannot be enforced by a kernel layer that matches addresses only**
  (Seatbelt accepts only `*` or `localhost` as host; bubblewrap has no host filter). Use
  `network.mode: "proxy"` for exact/wildcard HTTP(S) domain filtering; in other modes a
  non-empty list produces a warning and is ignored rather than generating a broken policy.
- `denyWrite` and `denyRead` win over `allowWrite`.
- Glob patterns (`*`, `?`) are enforced by the **tool layer only** — no kernel backend can
  express them. Use exact paths when you need kernel enforcement.
- Always writable regardless of `allowWrite`: the temp directory (`os.tmpdir()`, i.e. `$TMPDIR`
  on macOS/Linux) and standard devices. macOS keeps the `/dev/*` entries writable in the
  profile (`null`, `zero`, `random`, `urandom`, `tty`, plus macOS-only `dtracehelper`);
  bubblewrap supplies a fresh `/dev` with `--dev`. Needed by git, cc, make, npm, pip. Without
  them those tools fail with confusing `EPERM`s.

## Proxy mode

`network.mode: "proxy"` is the per-connection option:

- The sandboxed shell may only reach the local proxy.
- The proxy runs in the pi process, outside the kernel sandbox, and asks before forwarding each
  new `host:port` destination (`Allow once / Allow for session / Deny / Deny for session`).
- `denyDomains`, `allowDomains`, `allowLoopbackPorts` and `denyPorts` are enforced by the proxy in this mode.
  Loopback destinations are allowed only on `allowLoopbackPorts` (plus the proxy port itself); Neo4j (7687),
  Neo4j Browser (7474) and Neo4j backup (7688) are in the default list. Integration tests that map containers to
  random host ports may need those ports added, or run in the parent session with `!`.
- `allowUnixSockets` is an exact path allowlist for Unix-domain sockets (default `[]`, fail-closed). On macOS
  the Seatbelt profile emits one `(allow network-outbound (remote unix-socket (path-literal "<resolved>")))` rule
  per path, so a role can reach Docker Desktop's `~/.docker/run/docker.sock` directly; no TCP relay is needed.
  Paths undergo the same `~` expansion and symlink resolution as filesystem policy entries.
- Only proxy-aware HTTP(S) clients work: curl, wget, git over HTTP(S), npm, pip, and similar
  tools that honor `HTTP_PROXY`/`HTTPS_PROXY`/`ALL_PROXY`. Raw TCP, SSH, and clients that
  resolve DNS locally fail closed because direct network is denied.
- `!` commands you type yourself use the direct-network variant, as in ask mode.
- In a subagent, the child runs its own proxy and forwards approval prompts to the parent UI
  over the existing local socket.
- Platform plumbing: macOS profiles allow only the proxy port, `allowLoopbackPorts` and the exact
  `allowUnixSockets` paths, so clients talk to `127.0.0.1:<port>` or the allowlisted socket directly
  (Docker uses the socket). Linux sandboxes live in their own network namespace, so the proxy also
  listens on a Unix socket and a small Node relay inside the namespace listens on `127.0.0.1` and
  forwards to that socket. bubblewrap brings loopback up in the new namespace, which is what makes
  this work without extra privileges.

## Platform notes and limits

### macOS

- Seatbelt is deprecated by Apple but functional on current macOS (verified on macOS 26 in the
  original implementation). `sandbox-exec` prints no audit log; denials surface only as
  `Operation not permitted`.
- The generated SBPL profile is byte-for-byte the same as the previous macOS-only version.

### Linux

- Requires `bubblewrap` (`apt install bubblewrap`, `dnf install bubblewrap`, …) and
  unprivileged user namespaces. Some distributions restrict them (for example Ubuntu 24.04's
  AppArmor policy); the startup probe then reports "bubblewrap probe failed" and layer 1 stays
  off rather than pretending to be active.
- `denyPorts` is not enforceable at the kernel level; use proxy mode.
- Missing `denyWrite` files are pinned by bwrap with an empty read-only placeholder created on
  the host and removed after the command. If a path appears between preparation and execution,
  the sandbox still wins.
- `--unshare-pid` and a fresh `/proc` isolate processes. Clients cannot see host processes.
- Proxy mode needs the `lib/linux-netns-relay.mjs` script (shipped) and `process.execPath`
  (the Node binary running pi); both are visible inside the sandbox through the read-only root.

### Windows

- There is no zero-download kernel sandbox available to a Node process: no `sandbox-exec`
  equivalent, and firewall/ACL tricks need administrator rights or permanently mutate the
  system. Layer 1 is therefore off by design.
- Layer 2 still applies to `read`/`write`/`edit`/`grep`/`find`/`ls`, including `denyRead` of
  `~/.ssh` and friends, `denyWrite` of `.env`/keys, and the `allowWrite` allowlist.
- Shell commands use pi's normal Git Bash backend and are **not** confined. `network.mode`
  cannot be enforced either; a warning is shown at startup and in `/sandbox`.
- For a real boundary on Windows, run pi inside WSL2 (where the Linux backend applies) or a
  container/VM.

## Threat model

This is **defense in depth for a semi-trusted coding agent**, not a VM/container-grade boundary against a
hostile same-user process or prompt injection. Kernel layer + tool path policy + approvals reduce
accidental damage and make network/file access auditable; they do not change OS-level ownership or give
CPU/memory isolation. The kernel policy files/profiles are self-protected; role prompts and extension
source remain files on disk and should be reviewed by the auditor/architect (role-specific write scopes
are part of the autonomy pre-work gate).

## Known limits (not bugs)

- Not a container or VM: same user, same kernel, no CPU/memory/PID limits on macOS, no process
  isolation on macOS in the sense Linux's namespaces provide.
- Reads are **allow-by-default**. `denyRead` is a blocklist. Browser profiles, mail, other
  dotfiles, other repos are readable unless listed.
- `read`/`write`/`edit`/`grep`/`find`/`ls` gating is pi-side policy, not a kernel boundary.
- **Not covered:** MCP tools, extension code calling `pi.exec()`, language servers, package
  installers run at startup, anything an extension does in-process. A subagent spawned by an
  extension runs in a fresh pi process: it loads this extension and builds its **own** policy
  from its own cwd, and it inherits the parent's full environment (`envDeny` does not apply).
- `network.mode: "ask"` and `"proxy"` cover agent `bash` commands only. They do not prompt
  for MCP servers, in-process extension network calls, or pi's own provider traffic.
- Proxy mode is HTTP(S)-only. Clients that ignore `*_PROXY` (SSH, raw TCP, some Node
  `fetch`/undici builds, database drivers) fail closed. Use `allow`/`deny`/`ask` mode, or
  configure the client to use the proxy, for those protocols.
- Proxy mode does not decrypt TLS. It approves the `CONNECT host:port` destination and then
  tunnels bytes, so it cannot filter individual URLs inside an HTTPS connection.
- Domain filtering is only possible in proxy mode for proxy-aware HTTP(S) clients.
- Provider credentials stay in the environment unless stripped by `envDeny` (and not exempted by
  `envAllow`). Even then, pi itself (not the shell) still holds them.
- `allowWrite: ["."]` means "the directory pi was started in". Start pi in a throwaway clone
  if that is too broad; start it in a repo root, not a parent of many repos.
- Nested sandboxing (pi started from inside a sandboxed command) usually cannot arm layer 1;
  the extension reports that and falls back instead of throwing.

## Verified behaviour

macOS (unchanged from the previous implementation): blocked `echo > ~/file`,
`echo > ../other-repo/file`, `python3 -c 'open(...,"w")'`, `perl -e 'open F,">",...'`, writes
through a symlink pointing outside, `cat` of a `denyRead` path, `curl` when network is denied,
`write`/`edit` tools outside `allowWrite`, `write` to `.env` / `auth.json`, `read` of
`denyRead` paths. Still working: `git init/add/commit/clone`, `node`, `npm install`, `npx`,
`pip install`, `cc` + run, `make`, `rg`, `curl` (when online), `tar`, `brew`, `osascript`.
Proxy mode was exercised with plain HTTP, HTTPS `CONNECT`, allow/deny decisions, per-host
session caching, `denyDomains`, `denyPorts`, and subagent prompt forwarding.

Linux: the backend is implemented against bubblewrap's documented primitives (bind mounts,
`--unshare-net`, `--proc`); it has not yet been exercised on a Linux host in this repository.

Windows: layer 2 (path policy), the fail-closed `requireKernelSandbox` switch and the
unconfined shell fallback are covered by a smoke test; `/sandbox` and the startup warnings
report layer 1 as off.

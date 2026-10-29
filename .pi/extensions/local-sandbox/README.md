# local-sandbox

Zero-download sandboxing for pi on macOS. Nothing is installed: it uses Node built-ins and
Apple's own `/usr/bin/sandbox-exec` (Seatbelt), which ships with macOS.

## Files

| Path | Purpose |
|---|---|
| `~/.pi/agent/extensions/local-sandbox.ts` | the extension (auto-loads in every session) |
| `~/.pi/agent/extensions/lib/local-sandbox-proxy.ts` | internal HTTP/HTTPS CONNECT proxy helper (not auto-loaded) |
| `~/.pi/agent/extensions/local-sandbox.json` | global policy |
| `<project>/.pi/local-sandbox.json` | nearest project policy (walks up from cwd), merged over global |
| `~/.pi/agent/sandbox/pi-sandbox-<pid>-<hash>.sb` | generated Seatbelt profile — read it to see the truth |

One profile per **process + working directory**, so concurrent pi sessions, subagents, and
second terminals never overwrite each other's policy. Profiles of exited processes are pruned
on the next `refresh()`. (`~/.pi/agent/local-sandbox-profile.sb` is the old shared path; if it
still exists from a previous version, delete it once every pi session has been restarted —
`/sandbox` warns while it is present.)

## Commands

- `/sandbox` — active policy + warnings
- `/sandbox test` — self-test the generated profile (PASS/FAIL)
- `pi --no-sandbox` — disable for one run
- `pi --network-mode <mode>` — override network mode for one run (`allow`, `deny`, `ask`, `proxy`)
- `"enabled": false` in config — disable everywhere

## Proxy mode

`network.mode: "proxy"` is the per-connection option:

- The sandboxed shell may only reach `127.0.0.1` (a local HTTP/HTTPS proxy).
- The proxy runs in the pi process, outside Seatbelt, and asks before forwarding each new
  `host:port` destination (`Allow once / Allow for session / Deny / Deny for session`).
- `denyDomains` and `denyPorts` are enforced by the proxy in this mode.
- Only proxy-aware HTTP(S) clients work: curl, wget, git over HTTP(S), npm, pip, and similar
  tools that honor `HTTP_PROXY`/`HTTPS_PROXY`/`ALL_PROXY`. Raw TCP, SSH, and clients that
  resolve DNS locally fail closed because direct network is denied.
- `!` commands you type yourself use the direct-network profile, as in ask mode.
- In a subagent, the child runs its own proxy and forwards approval prompts to the parent UI
  over the existing local socket.

## Two enforcement layers

1. **OS boundary (Seatbelt).** The `bash` tool and your `!` commands run under
   `sandbox-exec -f <agentDir>/sandbox/pi-sandbox-<pid>-<hash>.sb`. Denials are real
   `EPERM` from the kernel — they hold for python, perl, node, `cc`, anything the shell
   runs, and they survive symlinks. On session start the generated profile is applied to
   `/usr/bin/true` as a validation step; if it cannot be applied (invalid profile or an
   outer sandbox), layer 1 is disabled with a warning and bash falls back to the
   surrounding policy.
2. **Tool policy (JS).** `read`, `write`, `edit`, `grep`, `find`, `ls` do not go through a
   shell, so their `path` argument is checked in `tool_call` and the call is blocked with a
   reason. Nested calls from extensions and `codemode` scripts pass through the same handler.

## Self-protection (not configurable)

A sandboxed command that can edit the profile it is about to load governs the *next* command.
So the generated profile always ends with write denials on:

- `~/.pi/agent/sandbox/` — the profiles themselves
- `~/.pi/agent/extensions/local-sandbox.json` and the nearest project `local-sandbox.json` — the policies
- `~/.pi/agent/extensions/` — the extension source (shell commands only)

The first two are also added to the layer-2 `denyWrite` list, so `write`/`edit` refuse them too.
Deliberately **not** configurable: a hostile project config must not be able to switch this off.
pi's own `write`/`edit` tools can still edit extension `.ts` source, because that is loaded at
startup rather than at command time — it is a next-session vector, not a current one.

## Config reference

```jsonc
{
  "enabled": true,
  "network": {
    "mode": "allow",           // "allow" | "deny" | "ask" | "proxy"
    "offline": false,          // legacy alias: true = deny (mode wins when set)
    "denyPorts": [],           // e.g. [25, 3306] — outbound TCP+UDP ports denied
    "denyDomains": []          // exact/wildcard domains; enforced only in proxy mode
  },
  "filesystem": {
    "denyRead":   ["~/.ssh", "~/.aws", "~/.gnupg", "~/.config/gcloud", "~/.docker/config.json"],
    "allowWrite": [".", "/tmp", "~/.pi/agent"],   // directory prefixes
    "denyWrite":  [".env", ".env.*", "*.pem", "*.key", "~/.pi/agent/auth.json"],
    "allowWriteAll": false     // true = no write restriction at all
  },
  "envDeny": [],               // e.g. ["*_API_KEY", "AWS_*", "GH_TOKEN"] — unset in sandboxed commands
  "notify": true
}
```

Semantics:

- `~` expanded; relative paths resolve from the working directory; symlinks resolved on both
  sides (`/tmp` → `/private/tmp`).
- Project policy discovery walks up from the working directory to the nearest
  `.pi/local-sandbox.json`, so pi started in a subdirectory (and a subagent pointed at one)
  still gets the repo policy.
- `network.mode` controls shell network access:
  - `"allow"` — network allowed (subject to `denyPorts`).
  - `"deny"` — all shell network blocked. Same as legacy `offline: true`.
  - `"ask"` — before each **agent** `bash` command, prompt:
    `Allow once / Allow for session / Deny / Deny for session`. Denying still runs the
    command, but with a network-denied Seatbelt profile. `!` commands you type yourself are
    not prompted; they use the network-allowed profile. Approval is per command, not per
    socket: once a command is allowed it can open any number of connections until it exits.
  - `"proxy"` — per-connection prompt through a local HTTP/HTTPS proxy. See **Proxy mode**
    above. This is the only mode where `denyDomains` is enforced.
- `network.mode: "ask"` and `"proxy"` are fail-closed: they need layer 1. If the profile
  cannot be applied, agent bash commands are refused rather than run unsandboxed.
- In a subagent, ask/proxy prompts are tunneled over a local Unix socket to the parent pi
  process, because the child runs headless. The parent shows the command or destination,
  cwd, and agent name. If the parent has no UI (print/JSON mode), no bridge exists and the
  request is denied.
- `network.offline` is the legacy way to select `deny` when `mode` is absent. Neither
  `offline` nor `mode` blocks pi's own provider API calls or in-process extension/MCP
  traffic.
- `network.denyPorts` denies outbound TCP and UDP on those ports at the kernel level in
  allow/deny/ask profiles. In proxy mode the proxy enforces it before forwarding.
- `network.denyDomains` **cannot be enforced by Seatbelt**: its network address filter only
  accepts `*` or `localhost` as the host, never arbitrary domains or IPs. Use
  `network.mode: "proxy"` for exact/wildcard HTTP(S) domain filtering; in other modes a
  non-empty list produces a warning and is ignored rather than generating a broken profile.
  For non-HTTP(S) domain filtering use the official `@anthropic-ai/sandbox-runtime` example.
- `denyWrite` and `denyRead` win over `allowWrite`.
- Glob patterns (`*`, `?`) are enforced by the **tool layer only** — Seatbelt cannot express
  them. Use exact paths when you need kernel enforcement.
- Always writable regardless of `allowWrite`: `/dev/null`, `/dev/zero`, `/dev/random`,
  `/dev/urandom`, `/dev/tty`, `/dev/dtracehelper`, and `$TMPDIR`. Needed by git, cc, make,
  npm, pip. Without them those tools fail with confusing `EPERM`s.

## Verified behaviour

Blocked: `echo > ~/file`, `echo > ../other-repo/file`, `python3 -c 'open(...,"w")'`,
`perl -e 'open F,">",...'`, writes through a symlink pointing outside, `cat` of a `denyRead`
path, `curl` when `network.offline: true`, `write`/`edit` tools outside `allowWrite`,
`write` to `.env` / `auth.json`, `read` of `denyRead` paths.

Still working: `git init/add/commit/clone`, `node`, `npm install`, `npx`, `pip install`,
`cc` + run, `make`, `rg`, `curl` (when online), `tar`, `brew`, `osascript`.

Proxy mode was exercised with plain HTTP, HTTPS `CONNECT`, allow/deny decisions, per-host
session caching, `denyDomains`, `denyPorts`, and subagent prompt forwarding.

## Known limits (not bugs)

- Not a container or VM: same user, same kernel, no CPU/memory/PID limits, no process isolation.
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
- Domain filtering is only possible in proxy mode for proxy-aware HTTP(S) clients. Seatbelt
  itself cannot match arbitrary domains or IPs, and non-HTTP domain filtering requires a
  network filter such as the `@anthropic-ai/sandbox-runtime` example.
- Provider credentials stay in the environment unless you set `envDeny`. Even then, pi itself
  (not the shell) still holds them.
- `allowWrite: ["."]` means "the directory pi was started in". Start pi in a throwaway clone
  if that is too broad; start it in a repo root, not a parent of many repos.
- Seatbelt is deprecated by Apple but functional on macOS 26.
- `sandbox-exec` prints no audit log; denials surface only as `Operation not permitted`.

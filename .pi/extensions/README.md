# Project extensions (loaded automatically when this repo is trusted)

Pi loads every `.ts` file and every subdirectory containing an `index.ts` from this directory. Project
trust is recorded per path in `~/.pi/agent/trust.json` and **walks up**, so a session started in
`.worktrees/<gate>` inherits the trust granted to the repo root — no per-worktree prompt.

## What lives here

| entry | purpose |
|---|---|
| `local-sandbox/` | OS-agnostic sandbox: kernel layer (Seatbelt on macOS, bubblewrap on Linux) for `bash` + a `CONNECT` proxy with per-destination approval, plus a path policy for the non-shell tools on every platform (`local-sandbox/README.md`). Vendored here so the policy code is versioned with the repo instead of living only in `~/.pi/agent/extensions`. |
| `subagents/` | the `subagent` tool (`single` / `parallel` / `chain`) used by the implementer for read-only domain reviews. |
| `role-notify.ts` | UI + cross-platform OS notification when a role finishes (uses `automation/workflow/notify.mjs`: macOS notifier/osascript, Linux `notify-send`, Windows PowerShell balloon, plus terminal OSC). |
| `gate-watch.ts` | Architect-session watcher for the detached gate loop: live status bar + message injection only on actionable events (`PI_ROLE=architect` or `PI_GATE_WATCH=1`). |

## The one local patch

`local-sandbox/lib/local-sandbox-proxy.ts` carries a small addition upstream does not have:
`network.allowDomains` — a host that is **pre-approved without prompting**, checked *after*
`denyDomains` so a deny rule still wins.

It exists because role sessions stalled on an approval prompt whenever the human was away: the session
degrades to deny-all (every host returns `000`) and a gate blocks *after* the implementation is written.
The allowlist contains exactly one host:

```json
{ "network": { "mode": "proxy", "allowDomains": ["api.deepseek.com"] } }
```

## Platform support (read this before cloning on Windows)

| extension | macOS | Windows | Linux |
|---|---|---|---|
| `subagents` | works | **works** (spawns `process.execPath` + script; no shell) | works |
| `local-sandbox` | works — Seatbelt kernel layer + `CONNECT` proxy + tool path policy | layer 2 only — path policy for `read`/`write`/`edit`/`grep`/`find`/`ls`; **no kernel sandbox** and no network enforcement | works — bubblewrap kernel layer + `CONNECT` proxy + tool path policy (needs `bwrap`) |
| `role-notify.ts` | works (SociusNotifier.app or osascript) | works (PowerShell balloon + terminal OSC) | works (`notify-send` when installed + terminal OSC) |

`local-sandbox` picks its kernel backend from the OS (`backend: "auto"`): Seatbelt on macOS,
bubblewrap on Linux. On Windows no zero-download kernel sandbox exists, so layer 1 stays off — but
the extension still arms the **tool path policy** (layer 2): `write`/`edit` outside `allowWrite`,
writes to `.env`/keys, and reads of `denyRead` paths are blocked. Shell commands use pi's normal Git
Bash backend and are **not** confined, and `network.mode` cannot be enforced; startup and `/sandbox`
both say so. Set `"requireKernelSandbox": true` if you would rather have shell commands refused.

For a real kernel/network boundary on Windows, run pi inside WSL2 (where the Linux backend applies) or
a container/VM. `automation/workflow/role.sh` now re-execs into WSL2 automatically when a usable distro exists;
`SOCIUS_ROLE_HOST=windows` opts out. On Linux, install `bubblewrap` and make sure unprivileged user
namespaces are enabled; the startup probe reports layer 1 OFF if either is missing.

The **rest of the repo is macOS-flavoured too**, and that matters more than the extensions: `.runtime/`
holds macOS `uv`/CPython binaries, `automation/**/*.sh` are bash and symlink-based, and `make` is assumed.
On Windows use **WSL2** (everything works as-is, including `automation/workflow/worktree.sh` and `make`) or native
Windows with Git Bash + a system `uv` on `PATH` (the `Makefile` prefers it over `.runtime/bin/uv`) and
expect to skip `.runtime`-specific steps. Neo4j and Docker are unaffected — they are containers either way.

Project extensions load only in a **trusted** project. On a fresh Windows clone, pi asks once; answer
"Trust" and `.pi/extensions/` comes alive. Trust is stored per path in `~/.pi/agent/trust.json`
(`%USERPROFILE%\.pi\agent\trust.json` on Windows).

## Config stays local — deliberately

- The live config is **`~/.pi/agent/extensions/local-sandbox.json`** (machine-level, not in this repo).
- `.pi/local-sandbox.json` in this repo is **gitignored** (`.gitignore:3`) and may be used for
  repo-specific overrides; it wins over the global file.
- Nothing machine-specific belongs in this directory: this repo is public, and a committed allowlist
  would silently become someone else's sandbox policy.

## Do not run two copies

If the same extension also sits in `~/.pi/agent/extensions/`, both load and you get two proxies and two
kernel wrappers. Keep the user-level copies disabled (rename or move them) when vendoring here.

## Provenance

`local-sandbox` and `subagents` are internal, owner-authored workflow tooling vendored from the
owner's agent directory (no third-party package installs them); they carry a provenance header and are
distributed under the repository's MIT license.

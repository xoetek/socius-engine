# Project extensions (loaded automatically when this repo is trusted)

Pi loads every `.ts` file and every subdirectory containing an `index.ts` from this directory. Project
trust is recorded per path in `~/.pi/agent/trust.json` and **walks up**, so a session started in
`.worktrees/<gate>` inherits the trust granted to the repo root — no per-worktree prompt.

## What lives here

| entry | purpose |
|---|---|
| `local-sandbox/` | Seatbelt sandbox for `bash` + a `CONNECT` proxy with per-destination approval (see `~/.pi/agent/extensions/local-sandbox.README.md` for the full model). Vendored here so the policy code is versioned with the repo instead of living only in `~/.pi/agent/extensions`. |
| `subagents/` | the `subagent` tool (`single` / `parallel` / `chain`) used by the implementer for read-only domain reviews. |
| `role-notify.ts` | desktop notification when a role finishes. |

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

## Config stays local — deliberately

- The live config is **`~/.pi/agent/extensions/local-sandbox.json`** (machine-level, not in this repo).
- `.pi/local-sandbox.json` in this repo is **gitignored** (`.gitignore:3`) and may be used for
  repo-specific overrides; it wins over the global file.
- Nothing machine-specific belongs in this directory: this repo is public, and a committed allowlist
  would silently become someone else's sandbox policy.

## Do not run two copies

If the same extension also sits in `~/.pi/agent/extensions/`, both load and you get two proxies and two
Seatbelt wrappers. Keep the user-level copies disabled (rename or move them) when vendoring here.

## Provenance

`local-sandbox` and `subagents` are vendored from the owner's agent directory. Confirm authorship and
licence before publishing this repository, or add a source header — nothing here is a third-party
dependency and no package manager installs it.

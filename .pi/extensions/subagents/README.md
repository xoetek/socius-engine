# Subagents extension

Delegate coding work to isolated `pi` subprocesses. Each subagent gets its own
context window, tools, and (optionally) model. Results stream back into the
parent transcript.

## Load

Place this directory in `~/.pi/agent/extensions/subagents/` (already done), or
pass it explicitly:

```bash
pi --extension ~/.pi/agent/extensions/subagents/index.ts
```

Use `/agents` to list built-in and discovered agents.

## Tool modes

```text
# One agent
{ task: "find where auth is implemented", agent: "scout" }

# Parallel — independent tasks
{
  tasks: [
    { agent: "scout", task: "find the session store implementation" },
    { agent: "scout", task: "find the provider registry implementation" }
  ],
  concurrency: 4
}

# Chain — later steps can use {previous}
{
  chain: [
    { agent: "scout", task: "investigate the auth flow" },
    { agent: "planner", task: "write a plan from this context:\n{previous}" },
    { agent: "worker", task: "implement this plan:\n{previous}" }
  ]
}
```

Single mode also accepts `cwd`. Parallel/chain items accept `cwd` too.

## Built-in agents

| Agent | Purpose | Tools |
|---|---|---|
| `worker` | General coding (default) | all |
| `scout` | Fast codebase recon | read, grep, find, ls, bash |
| `planner` | Implementation plan, no edits | read, grep, find, ls |
| `reviewer` | Read-only review | read, grep, find, ls, bash |
| `tester` | Run and fix tests | all |

Built-ins inherit the parent session's model and thinking level. Omitting
`agent` defaults to `worker`.

## Custom agents

Add markdown files to `~/.pi/agent/agents/`:

```markdown
---
name: migrations
description: Database migration specialist
tools: read, grep, find, ls, edit, write, bash
model: deepseek/deepseek-v4-pro
---

You are a database migration specialist...
```

`tools` may be a comma-separated string or YAML list. `model` is optional; when
omitted the subagent inherits the parent model. The frontmatter body becomes an
additional system prompt.

Project-local agents in `<repo>/.pi/agents/` are only loaded with
`agentScope: "project"` or `"both"`. Because they are repo-controlled, the tool
asks for confirmation in untrusted projects by default.

Precedence: project > user > built-in.

## Sandbox inheritance

Subagents do **not** run outside the sandbox. Every child process is started with
the same sandbox extension that is loaded in the parent (for example
`~/.pi/agent/extensions/local-sandbox.ts`), passed explicitly with
`--extension`. This also works when the parent was started with
`--no-extensions` or loaded the sandbox from a non-standard path.

If the parent was started with `--no-sandbox`, subagents receive
`--no-sandbox` too, so the parent's explicit choice is mirrored instead of
children silently becoming sandboxed. Run `/agents` to see which sandbox
extension will be inherited and whether it is disabled.

Override the detected sandbox extension path if needed:

```bash
PI_SUBAGENT_SANDBOX_EXTENSION=/path/to/sandbox.ts pi
```

Each child resolves sandbox config for its own `cwd`. `local-sandbox` walks up
to the nearest `.pi/local-sandbox.json`, so a task pointed at a subdirectory
still inherits the repository policy. A `cwd` in a separate git worktree uses
that worktree's own policy; put a `.pi/local-sandbox.json` there if it needs
something different from the defaults. Global policy always applies.

Network rules are inherited the same way: `network.mode` (or legacy
`network.offline`), `network.denyPorts`, and `network.denyDomains` apply to
every child's sandboxed bash commands. Pi's own model provider calls are not
shell commands, so they are not blocked by the network mode.

If `local-sandbox` uses `network.mode: "ask"`, each child's network approval
request is forwarded to the parent UI over a local Unix socket. The prompt
shows the agent name, working directory, and exact bash command.

If it uses `network.mode: "proxy"`, each child runs its own local HTTP/HTTPS
proxy and the prompt shows the destination (`GET https://...` or
`CONNECT host:port`) instead of the bash command. Only proxy-aware HTTP(S)
clients are covered; SSH and raw TCP fail closed. The parent serializes
prompts when parallel subagents ask at the same time, and “for session”
decisions are cached per destination.

## Parallel safety

Parallel subagents share the same filesystem unless each task supplies a
different `cwd`. For concurrent edits, give each agent its own git worktree:

```bash
git worktree add ../feature-a -b feature-a
git worktree add ../feature-b -b feature-b
```

```text
{ tasks: [
  { agent: "worker", task: "implement A", cwd: "../feature-a" },
  { agent: "worker", task: "implement B", cwd: "../feature-b" }
] }
```

## Limits

- Up to 8 tasks per parallel call; 4 run at a time by default (`concurrency`).
- Subagent output returned to the model is capped at 30 KB per task and 120 KB
  total; full output is retained in tool details.
- Subagents run with `--no-session`, so their transcripts are ephemeral. The
  parent stores the summary in the `subagent` tool result.
- Ctrl+C in the parent aborts child processes (SIGTERM, then SIGKILL).

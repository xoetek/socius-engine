#!/usr/bin/env bash
# Create an isolated worktree for a feature/cleanup branch.
#
# Usage: scripts/worktree.sh [--with-env] <name> [branch]
# Example: scripts/worktree.sh x2-s2-contract
#
# .env is not copied by default. --with-env creates a symlink to the main .env; only use it when you
# accept sharing the provider keys and database. Set NEO4J_DATABASE per worktree for live runs.
set -euo pipefail

with_env=0
if [[ "${1:-}" == "--with-env" ]]; then
  with_env=1
  shift
fi
name="${1:?usage: scripts/worktree.sh [--with-env] <name> [branch]}"
branch="${2:-feature/$name}"
root="$(git rev-parse --show-toplevel)"
target="$root/.worktrees/$name"

if [[ -e "$target" ]]; then
  echo "worktree already exists: $target" >&2
  exit 1
fi

mkdir -p "$root/.worktrees"
git worktree add -b "$branch" "$target" main

if [[ -d "$root/.runtime" ]]; then
  ln -s "$root/.runtime" "$target/.runtime"
fi

# Create the worktree's .venv now, from the shared cache, under the bundled runtime.
# Without this the first `uv run` in the worktree has to *resolve an interpreter*: it sees only
# /usr/bin/python3 (3.9), rejects it for requires-python >=3.11, and downloads a managed CPython —
# the one operation that still reaches the network. With the env sourced and a warm cache the install
# is hardlinks only (~0.25 s for all 44 packages) and offline-capable. Non-fatal by design: a missing
# or cold cache must never block worktree creation.
if [[ -d "$root/.runtime" ]]; then
  # --offline is deliberate: with a warm cache the install needs no network, and without it uv
  # resolves interpreter metadata over the internet first (measured: a 48 s timeout in a sandbox).
  if ( cd "$target" && . scripts/use-runtime.sh >/dev/null 2>&1 && uv sync --frozen --offline --quiet ); then
    echo "warmed .venv in $target from the shared uv cache"
  else
    echo "warning: could not warm .venv in $target; run 'uv sync --frozen' there (see WORKFLOW.md)" >&2
  fi
fi

if [[ -f "$root/.vscode/tasks.json" ]]; then
  python3 "$root/scripts/update-vscode-worktree.py" "$root/.vscode/tasks.json" "$name"
fi
if [[ "$with_env" == "1" ]]; then
  if [[ ! -f "$root/.env" ]]; then
    echo "warning: --with-env requested but $root/.env does not exist" >&2
  else
    ln -s "$root/.env" "$target/.env"
  fi
fi

cat <<EOF

Worktree: $target
Branch:   $branch

Next:
  cd "$target"
  . scripts/use-runtime.sh

Live-run isolation (required if you run socius run/bench against Neo4j):
  export NEO4J_DATABASE="socius_${name//[^A-Za-z0-9_]/_}"

Do not symlink .env unless you accept sharing its secrets and database.
Integration tests use testcontainers and do not need the shared database.
EOF

#!/usr/bin/env bash
# Create an isolated worktree for a feature/cleanup branch.
#
# Usage: automation/workflow/worktree.sh [--no-env] <name> [branch]
# Example: automation/workflow/worktree.sh x2-s2-contract
#
# By default, creates a gitignored worktree .env copied from main with NEO4J_DATABASE overridden
# to a unique per-worktree database (socius_<name>). --no-env skips this. --with-env is accepted
# for backwards compatibility (same as default).
set -euo pipefail

script_path="$(printf '%s' "$0" | tr '\\' '/')"
script_dir="$(cd "$(dirname "$script_path")" && pwd -P)"
# shellcheck source=automation/workflow/_common.sh
. "$script_dir/_common.sh"
detect_python || true

with_env=1
case "${1:-}" in
  --with-env) shift ;;
  --no-env) with_env=0; shift ;;
esac
name="${1:?usage: automation/workflow/worktree.sh [--no-env] <name> [branch]}"
branch="${2:-feature/$name}"
root="$(git_main_root)" || { echo "worktree: not inside a git checkout" >&2; exit 2; }
target="$root/.worktrees/$name"

if [[ -e "$target" ]]; then
  echo "worktree already exists: $target" >&2
  exit 1
fi

mkdir -p "$root/.worktrees"
git worktree add -b "$branch" "$target" main

if [[ -d "$root/.runtime" ]]; then
  if ! link_dir "$root/.runtime" "$target/.runtime"; then
    echo "warning: could not link .runtime into $target (Windows junctions need cmd/cygpath)" >&2
  fi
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
  if ( cd "$target" && . automation/runtime/use-runtime.sh >/dev/null 2>&1 && uv sync --frozen --offline --quiet ); then
    echo "warmed .venv in $target from the shared uv cache"
  else
    echo "warning: could not warm .venv in $target; run 'uv sync --frozen' there (see WORKFLOW.md)" >&2
  fi
fi

# Warm the extension test toolchain (typescript/@types/node/typebox/tsx) from a shared host cache
# if one exists. Offline-safe and non-fatal like the .venv warm: a missing cache only prints the
# one-time host install command. Override the cache location with SOCIUS_NODE_TOOLCHAIN.
node_cache="${SOCIUS_NODE_TOOLCHAIN:-$root/.runtime/node-toolchain}"
if [[ -d "$node_cache/node_modules" ]]; then
  if link_dir "$node_cache/node_modules" "$target/node_modules"; then
    echo "linked node_modules in $target from $node_cache"
  elif cp -R "$node_cache/node_modules" "$target/node_modules" 2>/dev/null; then
    echo "copied node_modules into $target from $node_cache"
  else
    echo "warning: could not warm node_modules in $target from $node_cache" >&2
  fi
else
  echo "note: no shared node toolchain cache at $node_cache; extension tests need it offline."
  echo "  fill it once from a networked host:"
  echo "    mkdir -p '$node_cache' && npm --prefix '$node_cache' install --no-save --no-package-lock --no-audit --no-fund typescript@7.1.2 @types/node@26.6.12 typebox@1.3.27 tsx"
fi

if [[ -f "$root/.vscode/tasks.json" ]]; then
  if [[ -n "$SOCIUS_PYTHON" ]]; then
    run_python "$root/automation/workflow/update-vscode-worktree.py" "$root/.vscode/tasks.json" "$name"
  else
    echo "warning: no usable Python; .vscode/tasks.json default was not updated" >&2
  fi
fi
db_name="$(worktree_database_name "$target")"
if [[ "$with_env" == "1" ]]; then
  if [[ -f "$root/.env" ]]; then
    # Copy (not symlink) so NEO4J_DATABASE can be overridden per worktree without touching main.
    # The file is gitignored and created with restrictive permissions; secrets still live here too.
    tr -d '\r' < "$root/.env" | awk -v db="$db_name" '
      BEGIN { done = 0 }
      /^NEO4J_DATABASE=/ { print "NEO4J_DATABASE=" db; done = 1; next }
      { print }
      END { if (!done) print "NEO4J_DATABASE=" db }
    ' > "$target/.env"
    chmod 600 "$target/.env" 2>/dev/null || true
    echo "created worktree .env with NEO4J_DATABASE=$db_name (copy of main .env; gitignored)"
  else
    echo "note: no .env in main; worktree will use exported env/defaults (NEO4J_DATABASE=$db_name)"
  fi
fi

cat <<EOF

Worktree: $target
Branch:   $branch

Next:
  cd "$target"
  . automation/runtime/use-runtime.sh

Live-run isolation:
  NEO4J_DATABASE=$db_name
  $(if [[ "$with_env" == "1" && -f "$target/.env" ]]; then echo "already written to worktree .env (gitignored copy of main)"; else echo "worktree .env skipped; export NEO4J_DATABASE manually for live runs"; fi)

Integration tests use testcontainers and do not need the shared database.
Worktree .env is a point-in-time copy; re-run worktree.sh or refresh it if main's .env changes.
EOF

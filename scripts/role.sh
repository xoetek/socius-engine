#!/usr/bin/env bash
# Start one workflow role in its own Pi terminal session.
#
# Usage:
#   scripts/role.sh architect
#   scripts/role.sh implementer .worktrees/feature-x
#   scripts/role.sh auditor [worktree]
#   scripts/role.sh cleaner .worktrees/chore-cleanup
set -euo pipefail

role="${1:?usage: scripts/role.sh <architect|implementer|auditor|cleaner> [worktree]}"
shift || true
root="$(git rev-parse --show-toplevel)"
common="$(git rev-parse --git-common-dir)"
case "$common" in
  /*) ;;
  *) common="$root/$common" ;;
esac
contract_root="$(cd "$(dirname "$common")" && pwd -P)"
# Run the launcher from the main checkout so role prompts/scripts are shared by every worktree.
root="$contract_root"

# Make the bundled uv/Python available to the role and every subagent it spawns.
if ! . "$root/scripts/use-runtime.sh"; then
  echo "could not load the bundled runtime from $root/.runtime" >&2
  exit 2
fi

lifecycle="$(awk -F': *' '/^Lifecycle:/{print $2; exit}' "$contract_root/docs/engineering/TASKS.md" 2>/dev/null || true)"
if [[ "$role" != "architect" && "$lifecycle" == "merged" ]]; then
  echo "$role: the active gate is merged; ask the architect to open the next gate" >&2
  exit 2
fi

case "$role" in
  architect)
    workdir="${1:-$root}"
    ;;
  auditor)
    if [[ $# -gt 0 ]]; then
      workdir="$1"
    else
      workdir="$("$root/scripts/gate-root.sh" --require-clean --require-main)"
    fi
    ;;
  implementer)
    if [[ $# -gt 0 ]]; then
      workdir="$1"
    else
      workdir="$("$root/scripts/gate-root.sh")"
    fi
    ;;
  cleaner)
    if [[ $# -gt 0 ]]; then
      workdir="$1"
    else
      workdir="$("$root/scripts/gate-root.sh")"
    fi
    ;;
  *)
    echo "unknown role: $role (expected architect|implementer|auditor|cleaner)" >&2
    exit 2
    ;;
esac

case "$workdir" in
  /*) ;;
  *) workdir="$root/$workdir" ;;
esac

# The worktree argument has been consumed; pass anything after it to pi.
if [[ $# -gt 0 ]]; then
  shift
fi

if [[ ! -d "$workdir" ]]; then
  echo "worktree does not exist: $workdir" >&2
  echo "create it with: scripts/worktree.sh <name>" >&2
  exit 2
fi

workdir="$(cd "$workdir" && pwd -P)"

if [[ "$role" == "implementer" || "$role" == "cleaner" ]]; then
  python3 "$root/scripts/prepare-worktree-sandbox.py" "$workdir"
fi

prompt="$root/.pi/roles/$role.md"
if [[ ! -f "$prompt" ]]; then
  echo "missing role prompt: $prompt" >&2
  exit 2
fi

case "$role" in
  architect)   templates=("$root/.pi/prompts/plan-next.md") ;;
  implementer) templates=("$root/.pi/prompts/implement.md" "$root/.pi/prompts/remediate.md") ;;
  auditor)     templates=("$root/.pi/prompts/audit.md" "$root/.pi/prompts/audit-cleanup.md") ;;
  cleaner)     templates=("$root/.pi/prompts/cleanup.md" "$root/.pi/prompts/cleaner/remediate.md") ;;
esac
for template in "${templates[@]}"; do
  if [[ ! -f "$template" ]]; then
    echo "missing role command template: $template" >&2
    exit 2
  fi
done

if ! command -v pi >/dev/null 2>&1; then
  echo "pi is not on PATH" >&2
  exit 2
fi

cd "$workdir"
# Each role gets only its own slash command; discovered project templates are disabled.
export PI_ROLE="$role"
# The active gate worktree is the evidence surface; main is the integrated contract copy.
export PI_GATE_ROOT="$workdir"
export PI_CONTRACT_ROOT="$contract_root"
# All roles share the host Docker relay; isolation comes from separate containers/databases.
export DOCKER_HOST="${DOCKER_HOST:-tcp://localhost:2375}"
model="${PI_ROLE_MODEL:-deepseek/deepseek-flash}"
args=(
  --name "$role"
  --model "$model"
  --append-system-prompt "$prompt"
  --no-prompt-templates
)
for template in "${templates[@]}"; do
  args+=(--prompt-template "$template")
done
exec pi "${args[@]}" "$@"

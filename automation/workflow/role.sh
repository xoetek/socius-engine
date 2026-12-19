#!/usr/bin/env bash
# Start one workflow role in its own Pi terminal session.
#
# On Windows this re-execs itself inside WSL2 by default, because the local-sandbox
# kernel layer (bubblewrap) only exists on Linux; a native Git Bash session would
# only get the tool path policy. Controls:
#   SOCIUS_ROLE_HOST=auto|windows|wsl  auto (default) prefers a usable WSL2 distro
#                                      and falls back to native Windows with a warning
#   SOCIUS_WSL_DISTRO=<name>           distro to use (default: the WSL default)
#   SOCIUS_WSL_ENV="NAME NAME/p"       extra variables to forward into WSL
#                                      (/p = translate the value as a path list)
#
# Usage:
#   automation/workflow/role.sh architect
#   automation/workflow/role.sh implementer .worktrees/feature-x
#   automation/workflow/role.sh auditor [worktree]
#   automation/workflow/role.sh cleaner .worktrees/chore-cleanup
set -euo pipefail

script_path="$(printf '%s' "$0" | tr '\\' '/')"
script_dir="$(cd "$(dirname "$script_path")" && pwd -P)"
# shellcheck source=automation/workflow/_common.sh
. "$script_dir/_common.sh"

# ---------------------------------------------------------------------------
# Windows: run the role inside WSL2 so the kernel sandbox is really armed.
# ---------------------------------------------------------------------------

field_of() {
  printf '%s\n' "$1" | sed -n "s/^$2=//p" | head -n 1
}

# WSL drops the Windows environment unless names are listed in WSLENV. PATH, HOME
# and shell/Windows system variables are never forwarded; callers can add more
# names with SOCIUS_WSL_ENV (including WSLENV path flags such as NAME/p).
wslenv_for_role() {
  local name list="${WSLENV:-}"
  add_name() {
    case ":$list:" in
      *":$1:"*|*":$1/"*) ;;
      *) list="${list:+$list:}$1" ;;
    esac
  }
  for name in $(compgen -e); do
    case "$name" in
      SOCIUS_PYTHON|SOCIUS_ROLE_HOST|SOCIUS_WSL_*) continue ;;
      PI_SESSION_*|PI_MODEL|PI_PROVIDER|PI_REASONING_LEVEL|PI_CODING_AGENT) continue ;;
      PI_MANAGED_INSTALL_ROOT|PI_GATE_ROOT|PI_CONTRACT_ROOT|PI_SUBAGENT_*|PI_SANDBOX_*) continue ;;
      SOCIUS_*|PI_ROLE_MODEL|PI_CONDUCTOR|NEO4J_*|*_API_KEY|*_API_TOKEN|*_TOKEN) ;;
      HTTP_PROXY|HTTPS_PROXY|ALL_PROXY|NO_PROXY|http_proxy|https_proxy|all_proxy|no_proxy) ;;
      *) continue ;;
    esac
    add_name "$name"
  done
  # A Windows named pipe or the Windows host's loopback is not reachable inside
  # WSL2 (the distro has its own 127.0.0.1); let the WSL-side default pick the
  # Docker Desktop socket. Remote daemons are forwarded as-is.
  if [ -n "${DOCKER_HOST:-}" ]; then
    case "$DOCKER_HOST" in
      npipe:*|unix:*|tcp://localhost*|tcp://127.0.0.1*|http://localhost*|http://127.0.0.1*) ;;
      *) add_name DOCKER_HOST ;;
    esac
  fi
  for name in ${SOCIUS_WSL_ENV:-}; do
    add_name "$name"
  done
  printf '%s' "$list"
}

# Re-exec this script in WSL2. Returns 0 only when the caller should continue on
# native Windows (auto mode and no usable distro); exits with code 2 otherwise.
reexec_in_wsl() {
  local mode selected="" cli distro candidates probe wsl2 pi_path bwrap_path auth
  local win_cwd win_script distro_list
  mode="$1"
  shift

  if ! cli="$(wsl_cli)"; then
    if [ "$mode" = "wsl" ]; then
      echo "role: SOCIUS_ROLE_HOST=wsl but wsl.exe was not found on PATH" >&2
      exit 2
    fi
    echo "role: warning: WSL2 is not installed; running on native Windows." >&2
    return 0
  fi

  if [ -n "${SOCIUS_WSL_DISTRO:-}" ]; then
    candidates="$SOCIUS_WSL_DISTRO"
  else
    candidates="$(wsl_candidate_distros 2>/dev/null || true)"
  fi

  # Only a WSL2 distro gives us the namespaces the Linux sandbox needs.
  for distro in $candidates; do
    probe="$(wsl_probe_distro "$distro" 2>/dev/null || true)"
    [ -n "$probe" ] || continue
    wsl2="$(field_of "$probe" wsl2)"
    [ "$wsl2" = "yes" ] || continue
    selected="$distro"
    break
  done

  if [ -z "$selected" ]; then
    if [ "$mode" = "wsl" ]; then
      echo "role: SOCIUS_ROLE_HOST=wsl but no usable WSL2 distro was found" >&2
      distro_list="$(wsl_list_distros 2>/dev/null || true)"
      if [ -n "$distro_list" ]; then
        echo "role: installed distros: $(printf '%s' "$distro_list" | tr '\n' ' ')" >&2
      fi
      echo "role: install one with: wsl --install -d Ubuntu" >&2
      exit 2
    fi
    echo "role: warning: no usable WSL2 distro found; running on native Windows." >&2
    echo "role: warning: the local-sandbox kernel layer is OFF there, so shell commands are" >&2
    echo "role: warning: not confined. Install WSL2 (wsl --install -d Ubuntu) or set" >&2
    echo "role: warning: SOCIUS_ROLE_HOST=windows to silence this." >&2
    return 0
  fi

  pi_path="$(field_of "$probe" pi)"
  bwrap_path="$(field_of "$probe" bwrap)"
  auth="$(field_of "$probe" auth)"

  if [ -z "$pi_path" ]; then
    echo "role: WSL2 distro '$selected' has no 'pi' on PATH" >&2
    echo "role: install pi inside WSL2 and sign in once there, or set" >&2
    echo "role: SOCIUS_ROLE_HOST=windows to run natively without the kernel sandbox." >&2
    exit 2
  fi
  if [ "$(field_of "$probe" pi_windows)" = "yes" ]; then
    echo "role: WSL2 resolves 'pi' to the Windows install ($pi_path), which would run" >&2
    echo "role: natively and therefore unsandboxed. Install pi inside WSL2 instead, sign in" >&2
    echo "role: there once, or set SOCIUS_ROLE_HOST=windows." >&2
    exit 2
  fi
  if [ -z "$bwrap_path" ]; then
    echo "role: warning: bubblewrap is not installed in WSL2 '$selected'; the kernel sandbox" >&2
    echo "role: warning: will be OFF (tool path policy only). Install it with:" >&2
    echo "role: warning:   sudo apt install bubblewrap   (or your distro's equivalent)" >&2
  fi
  if [ "$auth" != "yes" ]; then
    echo "role: note: WSL2 has its own ~/.pi; run 'pi' once in '$selected' to authenticate." >&2
  fi
  if [ "$(field_of "$probe" dockersock)" != "yes" ]; then
    case "${DOCKER_HOST:-}" in
      ''|npipe:*|unix:*|tcp://localhost*|tcp://127.0.0.1*|http://localhost*|http://127.0.0.1*)
        echo "role: note: no /var/run/docker.sock in WSL2 '$selected'; enable Docker Desktop" >&2
        echo "role: note: Settings -> Resources -> WSL integration if this role needs containers." >&2
        ;;
    esac
  fi

  export WSLENV="$(wslenv_for_role)"
  win_cwd="$(to_windows_path "$PWD")"
  win_script="$(to_windows_path "$script_dir/${script_path##*/}")"

  # --cd translates the checkout path; wslpath translates the script path. The
  # role arguments are forwarded unchanged.
  # Use --exec (not legacy --): the legacy mode routes through the distro's default shell and
  # drops positional arguments after the -c script, which broke role/script paths on Windows.
  exec "$cli" -d "$selected" --cd "$win_cwd" --exec bash -lc '
    script="$(wslpath -u "$1")" || exit 1
    shift
    exec bash "$script" "$@"
  ' socius-role "$win_script" "$@"
}

role_host="${SOCIUS_ROLE_HOST:-auto}"
case "$role_host" in
  auto|windows|wsl) ;;
  *)
    echo "role: SOCIUS_ROLE_HOST must be auto, windows or wsl (got: $role_host)" >&2
    exit 2
    ;;
esac
if [ "$role_host" = "wsl" ] && ! is_windows; then
  echo "role: SOCIUS_ROLE_HOST=wsl is only supported on Windows" >&2
  exit 2
fi
if is_windows && [ "$role_host" != "windows" ]; then
  reexec_in_wsl "$role_host" "$@"
fi

role="${1:?usage: automation/workflow/role.sh <architect|implementer|auditor|cleaner> [worktree]}"
shift || true
contract_root="$(git_main_root)" || { echo "role: not inside a git checkout" >&2; exit 2; }
# Run the launcher from the main checkout so role prompts/scripts are shared by every worktree.
root="$contract_root"

# Make the bundled uv/Python available to the role and every subagent it spawns.
# When there is no bundled .runtime this accepts a system uv on PATH.
if ! . "$root/automation/runtime/use-runtime.sh"; then
  echo "role: no uv runtime found; install uv or add $root/.runtime" >&2
  echo "role: https://docs.astral.sh/uv/getting-started/installation/" >&2
  exit 2
fi

detect_python || true

lifecycle="$(read_field "$contract_root/docs/engineering/TASKS.md" Lifecycle)"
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
      workdir="$("$root/automation/workflow/gate-root.sh" --require-clean --require-main)"
    fi
    ;;
  implementer)
    if [[ $# -gt 0 ]]; then
      workdir="$1"
    else
      workdir="$("$root/automation/workflow/gate-root.sh")"
    fi
    ;;
  cleaner)
    if [[ $# -gt 0 ]]; then
      workdir="$1"
    else
      workdir="$("$root/automation/workflow/gate-root.sh")"
    fi
    ;;
  *)
    echo "unknown role: $role (expected architect|implementer|auditor|cleaner)" >&2
    exit 2
    ;;
esac

workdir="$(to_slash "$workdir")"
# A Windows absolute path recorded in TASKS.md/passed by hand still works in WSL.
workdir="$(to_host_path "$workdir")"
if ! is_abs_path "$workdir"; then
  workdir="$root/$workdir"
fi

# The worktree argument has been consumed; pass anything after it to pi.
if [[ $# -gt 0 ]]; then
  shift
fi

if [[ ! -d "$workdir" ]]; then
  echo "worktree does not exist: $workdir" >&2
  echo "create it with: automation/workflow/worktree.sh <name>" >&2
  exit 2
fi

workdir="$(cd "$workdir" && pwd -P)"

# Worktrees keep secrets out of git, so load main's .env into the role environment and
# enforce a unique per-worktree Neo4j database unless the caller explicitly exported one.
preset_neo4j_database="${NEO4J_DATABASE:-}"
# A role spawned by the architect/conductor inherits PI_ROLE=architect and main's NEO4J_DATABASE
# from the loaded .env; do not let that override the worktree's isolated database.
if [[ -n "${PI_ROLE:-}" ]]; then
  preset_neo4j_database=""
fi
load_dotenv_file "$root/.env"
if [[ -n "$preset_neo4j_database" ]]; then
  export NEO4J_DATABASE="$preset_neo4j_database"
elif [[ "$workdir" != "$root" ]]; then
  export NEO4J_DATABASE="$(worktree_database_name "$workdir")"
fi

if [[ "$role" == "architect" || "$role" == "implementer" || "$role" == "auditor" || "$role" == "cleaner" ]]; then
  if [[ -z "$SOCIUS_PYTHON" ]]; then
    echo "role: Python is required to prepare the sandbox policy" >&2
    exit 2
  fi
  run_python "$root/automation/workflow/prepare-worktree-sandbox.py" "$workdir" "$role"
fi

prompt="$root/.pi/roles/$role.md"
if [[ ! -f "$prompt" ]]; then
  echo "missing role prompt: $prompt" >&2
  exit 2
fi

personality=""
if [[ "$role" == "architect" ]]; then
  personality="$root/jarvis/PERSONALITY.md"
  if [[ ! -f "$personality" ]]; then
    echo "missing architect personality: $personality" >&2
    exit 2
  fi
fi

case "$role" in
  architect)   templates=("$root/.pi/prompts/plan-next.md" "$root/.pi/prompts/survey-src.md" "$root/.pi/prompts/run-gate.md" "$root/.pi/prompts/continue-gate.md" "$root/.pi/prompts/merge-gate.md" "$root/.pi/prompts/approvals.md" "$root/.pi/prompts/gate-status.md") ;;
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

# Pi's installer puts the binary under ~/.pi/agent/bin and often appends PATH only in
# ~/.bashrc (skipped by non-interactive/login shells used by WSL re-exec). Prefer the
# Linux install over a Windows pi reached through /mnt/c interop.
for extra in "$HOME/.pi/agent/bin" "$HOME/.local/bin"; do
  if [[ -d "$extra" ]]; then
    case ":$PATH:" in
      *":$extra:"*) ;;
      *) PATH="$extra:$PATH" ;;
    esac
  fi
done
export PATH
pi_bin="$(command -v pi 2>/dev/null || true)"
if [[ -z "$pi_bin" ]]; then
  echo "pi is not on PATH" >&2
  exit 2
fi

cd "$workdir"
# Each role gets only its own slash command; discovered project templates are disabled.
export PI_ROLE="$role"
# The active gate worktree is the evidence surface; main is the integrated contract copy.
export PI_GATE_ROOT="$workdir"
export PI_CONTRACT_ROOT="$contract_root"
# All roles share the host Docker daemon; isolation comes from separate containers/databases.
# macOS defaults to Docker Desktop's real Unix socket (allowlisted through Seatbelt); native
# Windows uses Docker Desktop's named pipe; WSL2 defaults to the Docker Desktop/WSL Unix
# socket. An explicit DOCKER_HOST always wins.
export DOCKER_HOST="${DOCKER_HOST:-$(default_docker_host)}"
model="${PI_ROLE_MODEL:-deepseek/deepseek-flash}"
args=(
  --name "$role"
  --model "$model"
  --append-system-prompt "$prompt"
)
if [[ -n "$personality" ]]; then
  args+=(--append-system-prompt "$personality")
fi
args+=(--no-prompt-templates)
for template in "${templates[@]}"; do
  args+=(--prompt-template "$template")
done
exec "$pi_bin" "${args[@]}" "$@"

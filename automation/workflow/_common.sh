#!/bin/sh
# Shared helpers for automation/workflow/*.sh (sourced, never executed directly).
#
# The workflow runs on macOS and on native Windows through Git Bash. Keep this file
# POSIX-sh compatible and free of platform-specific commands outside the helpers that
# explicitly branch on the host OS.

SOCIUS_PYTHON=

# Git for Windows reports drive-letter paths (E:/...) instead of MSYS paths (/e/...).
# Treat both forms, plus UNC paths, as absolute.
is_abs_path() {
  case "${1:-}" in
    /*) return 0 ;;
    [A-Za-z]:/*|[A-Za-z]:\\*) return 0 ;;
    *) return 1 ;;
  esac
}

# Convert Windows separators so bash builtins (dirname/cd/test) understand the path.
to_slash() {
  printf '%s' "${1:-}" | tr '\\' '/'
}

# True inside a WSL2 distribution (the Linux side of a Windows machine).
is_wsl() {
  if [ -n "${WSL_DISTRO_NAME:-}" ] || [ -n "${WSL_INTEROP:-}" ]; then
    return 0
  fi
  grep -qiE '(microsoft|wsl)' /proc/version 2>/dev/null
}

# Translate a Windows drive path (E:/repo) to the path WSL uses (/mnt/e/repo).
# A no-op on macOS, native Linux and native Windows. `wslpath` honours custom
# mount roots; the /mnt/<drive> mapping is only a fallback.
to_host_path() {
  local p drive rest
  p="${1:-}"
  if is_wsl; then
    case "$p" in
      [A-Za-z]:/*|[A-Za-z]:\\*)
        if command -v wslpath >/dev/null 2>&1; then
          wslpath -u "$p"
        else
          drive="$(printf '%s' "${p%%:*}" | tr 'A-Z' 'a-z')"
          rest="$(printf '%s' "${p#*:}" | tr '\\' '/')"
          printf '/mnt/%s%s\n' "$drive" "$rest"
        fi
        return 0
        ;;
    esac
  fi
  printf '%s\n' "$p"
}

# Windows path for wsl.exe arguments (cygpath ships with Git for Windows).
to_windows_path() {
  local p drive rest
  if command -v cygpath >/dev/null 2>&1; then
    cygpath -w "${1:-}"
    return
  fi
  case "${1:-}" in
    /[A-Za-z]/*)
      p="${1#/}"
      drive="$(printf '%s' "${p%%/*}" | tr 'a-z' 'A-Z')"
      rest="${p#*/}"
      printf '%s:\\%s\n' "$drive" "$(printf '%s' "$rest" | tr '/' '\\')"
      ;;
    *) printf '%s\n' "${1:-}" ;;
  esac
}

# Read the value of a leading "Key: value" line. Only the first colon (the separator)
# is removed, so a Windows drive path in the value (Worktree: E:/...) survives.
read_field() {
  awk -v key="$2" 'index($0, key ":") == 1 { line=$0; sub(/^[^:]*:[[:space:]]*/, "", line); print line; exit }' "$1" 2>/dev/null | tr -d '\r'
}

# Same as read_field, but strip Markdown emphasis/code markers used in evidence headers
# (e.g. "Status: **READY_FOR_AUDIT**" -> "READY_FOR_AUDIT") and surrounding whitespace.
# Safely load simple KEY=VALUE lines from a .env file without executing shell code.
# Ignores comments, blank lines and malformed lines (e.g. a bare pasted secret with no KEY=).
load_dotenv_file() {
  local file="${1:-}" line key value
  [[ -f "$file" ]] || return 0
  while IFS= read -r line || [[ -n "$line" ]]; do
    line="${line%$'\r'}"
    line="${line#"${line%%[![:space:]]*}"}"
    [[ -z "$line" || "$line" == \#* ]] && continue
    [[ "$line" == export\ * ]] && line="${line#export }"
    [[ "$line" == *=* ]] || continue
    key="${line%%=*}"
    value="${line#*=}"
    [[ "$key" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]] || continue
    case "$value" in
      \"*\"|\'*\')
        if [[ ${#value} -ge 2 ]]; then
          value="${value:1:${#value}-2}"
        fi
        ;;
    esac
    export "$key=$value"
  done < "$file"
}

read_field_clean() {
  awk -v key="$2" 'index($0, key ":") == 1 { line=$0; sub(/^[^:]*:[[:space:]]*/, "", line); print line; exit }' "$1" 2>/dev/null \
    | tr -d '\r`*' \
    | sed 's/^[[:space:]]*//; s/[[:space:]]*$//'
}

host_os() {
  uname -s 2>/dev/null || printf 'unknown\n'
}

is_windows() {
  case "$(host_os)" in
    MINGW*|MSYS*|CYGWIN*) return 0 ;;
    *) return 1 ;;
  esac
}

# The wsl.exe launcher (Windows only). Git Bash exposes it as wsl.exe.
wsl_cli() {
  if command -v wsl.exe >/dev/null 2>&1; then
    printf 'wsl.exe\n'
  elif command -v wsl >/dev/null 2>&1; then
    printf 'wsl\n'
  else
    return 1
  fi
}

# Distros that exist only to back Docker/containers are not development hosts.
wsl_is_usable_distro() {
  case "${1:-}" in
    ''|docker-desktop|docker-desktop-data|rancher-desktop|rancher-desktop-data) return 1 ;;
    *) return 0 ;;
  esac
}

# One distro name per line. WSL_UTF8 keeps the output UTF-8 instead of UTF-16,
# which Git Bash would otherwise mangle.
wsl_list_distros() {
  local cli
  cli="$(wsl_cli)" || return 1
  WSL_UTF8=1 "$cli" -l -q 2>/dev/null \
    | tr -d '\r\000' \
    | sed '1s/^\xEF\xBB\xBF//;1s/^\xFF\xFE//' \
    | sed 's/^[[:space:]]*//;s/[[:space:]]*$//' \
    | sed '/^$/d'
}

# The distro used when no -d flag is given; empty when it cannot be parsed.
wsl_default_distro() {
  local cli
  cli="$(wsl_cli)" || return 1
  WSL_UTF8=1 "$cli" -l -v 2>/dev/null \
    | tr -d '\r\000' \
    | sed '1s/^\xEF\xBB\xBF//;1s/^\xFF\xFE//' \
    | awk '/^\*/ { sub(/^\*[[:space:]]+/, ""); print $1; exit }'
}

# Default distro first, then the other usable ones.
wsl_candidate_distros() {
  local default_distro d
  default_distro="$(wsl_default_distro 2>/dev/null || true)"
  if [ -n "$default_distro" ] && wsl_is_usable_distro "$default_distro"; then
    printf '%s\n' "$default_distro"
  fi
  wsl_list_distros 2>/dev/null | while IFS= read -r d; do
    wsl_is_usable_distro "$d" || continue
    [ "$d" = "$default_distro" ] && continue
    printf '%s\n' "$d"
  done
  return 0
}

# Start the distro and report what the role needs. Lines:
#   wsl2=yes|no  pi=<path|empty>  pi_windows=yes|no  bwrap=<path|empty>  auth=yes|no
#   dockersock=yes|no
wsl_probe_distro() {
  local cli
  cli="$(wsl_cli)" || return 1
  WSL_UTF8=1 "$cli" -d "${1:?distro name}" --exec bash -lc '
    case "$(uname -r)" in
      *[Ww][Ss][Ll]2*) printf "wsl2=yes\n" ;;
      *) printf "wsl2=no\n" ;;
    esac
    # Prefer the Linux install in ~/.pi/agent/bin; ~/.bashrc sets PATH too late for
    # non-interactive login shells and Windows interop can otherwise expose pi.exe.
    if [ -x "$HOME/.pi/agent/bin/pi" ]; then
      printf "pi=%s\n" "$HOME/.pi/agent/bin/pi"
      printf "pi_windows=no\n"
    elif command -v pi >/dev/null 2>&1; then
      printf "pi=%s\n" "$(command -v pi)"
      # A Windows install reached through interop (or symlinked from /mnt) would run
      # natively and therefore unsandboxed; require a Linux binary/script.
      if [ "$(head -c 2 "$(command -v pi)" 2>/dev/null)" = "MZ" ] || readlink -f "$(command -v pi)" | grep -q '^/mnt/'; then
        printf "pi_windows=yes\n"
      else
        printf "pi_windows=no\n"
      fi
    else
      printf "pi=\n"
      printf "pi_windows=no\n"
    fi
    printf "bwrap=%s\n" "$(command -v bwrap 2>/dev/null || true)"
    if [ -f "$HOME/.pi/agent/auth.json" ]; then printf "auth=yes\n"; else printf "auth=no\n"; fi
    if [ -S /var/run/docker.sock ]; then printf "dockersock=yes\n"; else printf "dockersock=no\n"; fi
  ' 2>/dev/null
}

# Print the main checkout root, even when called from a linked worktree.
# `git rev-parse --git-common-dir` is absolute in worktrees on Windows (E:/.../.git)
# and on macOS/Linux (/.../.git), so an absolute-path check must accept drive letters.
git_main_root() {
  local top common parent
  top="$(git rev-parse --show-toplevel 2>/dev/null)" || return 1
  common="$(git rev-parse --git-common-dir 2>/dev/null)" || return 1
  top="$(to_slash "$top")"
  common="$(to_slash "$common")"
  is_abs_path "$common" || common="$top/$common"
  parent="$(dirname "$common")" || return 1
  ( cd "$parent" 2>/dev/null && pwd -P )
}

# Pick a working Python. On Windows `python3` is often the Microsoft Store stub,
# which exists on PATH but exits non-zero, so test execution instead of only lookup.
detect_python() {
  if command -v python3 >/dev/null 2>&1 && python3 -c 'import sys; raise SystemExit(sys.version_info < (3, 7))' >/dev/null 2>&1; then
    SOCIUS_PYTHON=python3
  elif command -v python >/dev/null 2>&1 && python -c 'import sys; raise SystemExit(sys.version_info < (3, 7))' >/dev/null 2>&1; then
    SOCIUS_PYTHON=python
  elif command -v py >/dev/null 2>&1 && py -3 -c 'import sys; raise SystemExit(sys.version_info < (3, 7))' >/dev/null 2>&1; then
    SOCIUS_PYTHON='py -3'
  else
    SOCIUS_PYTHON=
    return 1
  fi
}

run_python() {
  if [ -z "$SOCIUS_PYTHON" ]; then
    printf 'run_python: no usable Python interpreter\n' >&2
    return 127
  fi
  # SOCIUS_PYTHON may be "py -3"; the word splitting is intentional.
  $SOCIUS_PYTHON "$@"
}

# Windows' git checkout has symlinks disabled by default. A Git Bash `ln -s` on a
# directory silently copies it, which is catastrophic for .runtime, so use an NTFS
# junction instead. macOS/Linux keep the normal symlink.
link_dir() {
  local src dst dst_win src_win
  src="$1"
  dst="$2"
  if [ -e "$dst" ] || [ -L "$dst" ]; then
    return 0
  fi
  if is_windows; then
    command -v cygpath >/dev/null 2>&1 || return 1
    command -v cmd >/dev/null 2>&1 || return 1
    dst_win="$(cygpath -w "$dst")" || return 1
    src_win="$(cygpath -w "$src")" || return 1
    # `//J` keeps MSYS from rewriting the switch as a path.
    cmd //c mklink //J "$dst_win" "$src_win" >/dev/null 2>&1 && return 0
    return 1
  fi
  ln -s "$src" "$dst"
}

# Per-worktree Neo4j database name: socius_<sanitized-worktree-name>.
worktree_database_name() {
  local name
  name="$(basename "${1:-worktree}")"
  printf 'socius_%s\n' "$(printf '%s' "$name" | tr -c 'A-Za-z0-9_' '_')"
}

# Resolve Docker Desktop's Unix socket on macOS. Resolution order: DOCKER_SOCKET
# (a leading unix:// is stripped) -> `docker context inspect` when docker is on
# PATH and reports a unix:// endpoint (tcp/npipe contexts are ignored) -> Docker
# Desktop's default socket. Prints the socket path without a unix:// prefix.
resolve_docker_socket() {
  local candidate
  if [ -n "${DOCKER_SOCKET:-}" ]; then
    candidate="${DOCKER_SOCKET#unix://}"
    printf '%s\n' "$candidate"
    return 0
  fi
  if command -v docker >/dev/null 2>&1; then
    candidate="$(docker context inspect --format '{{.Endpoints.docker.Host}}' 2>/dev/null || true)"
    case "$candidate" in
      unix://*)
        printf '%s\n' "${candidate#unix://}"
        return 0
        ;;
    esac
  fi
  printf '%s\n' "${HOME}/.docker/run/docker.sock"
}

# WSL2 exposes Docker Desktop's socket at the standard path inside the distro.
# Separate helper so tests can override the probe.
wsl_has_docker_socket() {
  [ -S /var/run/docker.sock ]
}

# Docker Desktop on Windows exposes a named pipe. Inside WSL2 the Docker Desktop
# integration (or a daemon in the distro) exposes a Unix socket. On macOS the
# sandbox reaches Docker Desktop's real Unix socket through the Seatbelt
# allowlist, so there is no TCP relay.
default_docker_host() {
  if is_windows; then
    printf '%s\n' 'npipe:////./pipe/docker_engine'
  elif is_wsl && wsl_has_docker_socket; then
    printf '%s\n' 'unix:///var/run/docker.sock'
  elif [ "$(host_os)" = "Darwin" ]; then
    printf '%s\n' "unix://$(resolve_docker_socket)"
  else
    printf '%s\n' 'unix:///var/run/docker.sock'
  fi
}

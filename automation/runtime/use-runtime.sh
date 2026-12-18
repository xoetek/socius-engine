#!/bin/sh
# Use the repo-bundled uv + CPython.  Must be sourced:
#   . automation/runtime/use-runtime.sh
# Works from any subdirectory of the repo (walks up to the directory containing .runtime).
# Windows terminals default to a legacy code page; force UTF-8 stdio so the CLI cannot
# crash on arrows/ellipsis (for example `run complete … → traces/…`).
if [ -z "${PYTHONIOENCODING:-}" ]; then
  PYTHONIOENCODING=utf-8
  export PYTHONIOENCODING
fi
# If there is no bundled .runtime, a system `uv` on PATH is used instead (native Windows
# and macOS installs; the workflow does not require a bundled runtime).
RUNTIME_ROOT=
dir="$(pwd -P)"
while :; do
  # A Windows checkout needs uv.exe; an extensionless uv from a macOS runtime must not
  # be put on PATH on Windows, so probe that it actually runs before accepting it.
  if [ -x "$dir/.runtime/bin/uv.exe" ]; then
    RUNTIME_ROOT="$dir"
    break
  fi
  if [ -x "$dir/.runtime/bin/uv" ] && "$dir/.runtime/bin/uv" --version >/dev/null 2>&1; then
    RUNTIME_ROOT="$dir"
    break
  fi
  parent="$(dirname "$dir")"
  [ "$parent" = "$dir" ] && break
  dir="$parent"
done

if [ -n "$RUNTIME_ROOT" ]; then
  case ":$PATH:" in
    *":$RUNTIME_ROOT/.runtime/bin:"*) ;;
    *) PATH="$RUNTIME_ROOT/.runtime/bin:$PATH" ;;
  esac
  export PATH
  export UV_PYTHON_INSTALL_DIR="$RUNTIME_ROOT/.runtime/python"
  export UV_CACHE_DIR="$RUNTIME_ROOT/.runtime/cache"
  export SOCIUS_RUNTIME_ROOT="$RUNTIME_ROOT"
  return 0 2>/dev/null || exit 0
fi

if command -v uv >/dev/null 2>&1; then
  # System uv: leave its cache/interpreter settings alone.
  return 0 2>/dev/null || exit 0
fi

echo "use-runtime: no .runtime/bin/uv and no uv on PATH" >&2
echo "use-runtime: install uv (https://docs.astral.sh/uv/) or add the bundled .runtime" >&2
return 1 2>/dev/null || exit 1

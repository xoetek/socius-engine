#!/bin/sh
# Use the repo-bundled uv + CPython.  Must be sourced:
#   . scripts/use-runtime.sh
# Works from any subdirectory of the repo (walks up to the directory containing .runtime).
ROOT="$PWD"
while [ "$ROOT" != "/" ] && [ ! -x "$ROOT/.runtime/bin/uv" ]; do
  ROOT="$(dirname "$ROOT")"
done
if [ ! -x "$ROOT/.runtime/bin/uv" ]; then
  echo "use-runtime: .runtime/bin/uv not found (is this a clone without the local runtime?)" >&2
  return 1 2>/dev/null || exit 1
fi
export PATH="$ROOT/.runtime/bin:$PATH"
export UV_PYTHON_INSTALL_DIR="$ROOT/.runtime/python"
export UV_CACHE_DIR="$ROOT/.runtime/cache"

#!/bin/sh
# Use the repo-bundled uv + CPython (Linux/macOS).  Usage:  . scripts/use-runtime.sh
SRC="${BASH_SOURCE[0]:-$0}"
ROOT="$(cd "$(dirname "$SRC")/.." && pwd)"
export PATH="$ROOT/.runtime/bin:$PATH"
export UV_PYTHON_INSTALL_DIR="$ROOT/.runtime/python"
export UV_CACHE_DIR="$ROOT/.runtime/cache"

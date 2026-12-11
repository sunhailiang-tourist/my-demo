#!/usr/bin/env bash
# pyproject.toml ↔ uv.lock 同步检查（有 uv 时）。
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
if ! command -v uv >/dev/null 2>&1; then
  echo "uv not installed — skip lock check"
  exit 0
fi
uv lock --check

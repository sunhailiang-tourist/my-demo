#!/usr/bin/env bash
# 宿主仓库用：优先走 .venv/bin/python 执行模块或脚本。
# Usage: scripts/venv_exec.sh -m aegis_govern.core.checks.comment_cli --staged
#        scripts/venv_exec.sh path/to/script.py …
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
if [[ -x "$ROOT/.venv/bin/python" ]]; then
  PY="$ROOT/.venv/bin/python"
else
  PY="${PYTHON:-python3}"
fi
exec "$PY" "$@"

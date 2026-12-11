#!/usr/bin/env bash
# 把档案里的 jsonl 拷到这台机器的 Cursor 转录目录，并安装继续工作的规则。
# 不会重建侧边栏里的旧聊天。
#
# 用法: ./restore-to-cursor.sh /新机器上的工作区绝对路径
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
TARGET="${1:-}"
if [[ -z "$TARGET" || ! -d "$TARGET" ]]; then
  echo "用法: $0 /新机器上的工作区绝对路径" >&2
  exit 1
fi
TARGET="$(cd "$TARGET" && pwd)"

copy_into() {
  local slug="$1"
  local dest="$HOME/.cursor/projects/$slug/agent-transcripts"
  mkdir -p "$dest"
  python3 - "$ROOT/transcripts" "$dest" << 'PY'
import shutil, sys
from pathlib import Path
src_root = Path(sys.argv[1])
dest = Path(sys.argv[2])
n = 0
for f in src_root.rglob("*.jsonl"):
    parts = f.relative_to(src_root).parts
    if len(parts) >= 3 and parts[-2] == "subagents":
        out = dest / parts[-3] / "subagents" / f.name
    else:
        out = dest / f.stem / f.name
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(f, out)
    n += 1
print(n)
PY
}

slug_of() {
  local p="${1#/}"
  p="${p// /-}"
  p="${p//\//-}"
  printf '%s' "$p"
}

slug_keep="$(slug_of "$TARGET")"
slug_hyphen="${slug_keep//_/-}"

echo "工作区: $TARGET"
for slug in "$slug_keep" "$slug_hyphen"; do
  count="$(copy_into "$slug")"
  echo "已写入 $count 个转录到 ~/.cursor/projects/$slug/agent-transcripts"
  if [[ "$slug" == "$slug_hyphen" ]]; then
    break
  fi
done

mkdir -p "$TARGET/.cursor/rules"
cp "$ROOT/cursor-rule/agent-memory.mdc" "$TARGET/.cursor/rules/agent-memory.mdc"
echo "已安装规则: $TARGET/.cursor/rules/agent-memory.mdc"
echo "旧聊天不会出现在侧边栏。新开一条 Agent 对话，说明要继续的项目即可。"

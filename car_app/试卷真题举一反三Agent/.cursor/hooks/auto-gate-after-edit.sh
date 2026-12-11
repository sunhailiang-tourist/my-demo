#!/usr/bin/env bash
# afterFileEdit：举一反三 JSON 写入后自动跑内容门禁 npm run gate（防递归：.gate.lock）
# 节点：编辑保存 → gate；会话 stop → finalize（见 auto-finalize-on-stop.sh）
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
if [[ -d "$SCRIPT_DIR/../../试卷真题举一反三Agent/scripts" ]]; then
  AGENT_ROOT="$(cd "$SCRIPT_DIR/../../试卷真题举一反三Agent" && pwd)"
elif [[ -d "$SCRIPT_DIR/../../scripts" ]]; then
  AGENT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
else
  echo '{}'
  exit 0
fi

INPUT=$(cat || true)

FILE=$(printf '%s' "$INPUT" | node -e '
let s=""; process.stdin.on("data",d=>s+=d); process.stdin.on("end",()=>{
  try {
    const j=JSON.parse(s||"{}");
    const picks=[
      j.path, j.file_path, j.file, j.uri,
      j.tool_input&&j.tool_input.path,
      j.edits&&j.edits[0]&&(j.edits[0].path||j.edits[0].file_path),
      j.filePath,
    ].filter(Boolean).map(String);
    process.stdout.write(picks[0]||"");
  } catch { process.stdout.write(""); }
});
')

case "$FILE" in
  *举一反三*.json|*_举一反三.json) ;;
  *)
    echo '{}'
    exit 0
    ;;
esac

# 忽略结论/验算旁路文件
case "$FILE" in
  *.gate-conclusion.json|*.verify-compute.json|*_verify*.json)
    echo '{}'
    exit 0
    ;;
esac

if [[ -f "$AGENT_ROOT/.gate.lock" ]]; then
  echo '{}'
  exit 0
fi

# 记录本会话待 finalize 的批次（stop 钩子读取）
printf '%s\n' "$FILE" > "$AGENT_ROOT/.gate.last-batch"
date -u +%Y-%m-%dT%H:%M:%SZ > "$AGENT_ROOT/.gate.last-edit-at" 2>/dev/null || true

cd "$AGENT_ROOT"
OUT=$(node scripts/auto-gate.mjs --batch "$FILE" 2>&1) || true
OK=$(printf '%s' "$OUT" | node -e '
let s="";process.stdin.on("data",d=>s+=d);process.stdin.on("end",()=>{
  const m=s.match(/"conclusion":\s*"(PASS_DELIVERABLE|FAIL_BLOCKED)"/);
  process.stdout.write(m?m[1]:"UNKNOWN");
});
')

node -e '
const ok=process.argv[1];
const out=process.argv[2];
const ctx = ok === "PASS_DELIVERABLE"
  ? "【自动门禁·gate】内容校验已通过。会话结束将自动 finalize（导出 PDF + PDF 硬检）。禁止要求用户手动跑 gate/finalize。"
  : "【自动门禁·gate】未通过（"+ok+"）。禁止交付。根据失败项修复后再次保存 JSON 即可自动复检。\\n"+String(out).slice(-2500);
process.stdout.write(JSON.stringify({ additional_context: ctx }));
' "$OK" "$OUT"
exit 0

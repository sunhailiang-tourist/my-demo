#!/usr/bin/env bash
# stop：若本会话改过举一反三批次，自动 npm run finalize（内容→导出→PDF硬检）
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

# 吞掉 stop hook stdin
cat >/dev/null || true

if [[ -f "$AGENT_ROOT/.gate.lock" ]]; then
  echo '{}'
  exit 0
fi

BATCH=""
if [[ -f "$AGENT_ROOT/.gate.last-batch" ]]; then
  BATCH=$(head -n 1 "$AGENT_ROOT/.gate.last-batch" | tr -d '\r')
fi

# 无标记则尝试最近修改的批次 JSON
if [[ -z "$BATCH" || ! -f "$BATCH" ]]; then
  BATCH=$(find "$AGENT_ROOT/workspace" -name '*_举一反三.json' -type f 2>/dev/null \
    | xargs ls -t 2>/dev/null | head -n 1 || true)
fi

if [[ -z "$BATCH" || ! -f "$BATCH" ]]; then
  echo '{"additional_context":"【自动finalize】未发现待交付批次，已跳过。"}'
  exit 0
fi

# 若从未在本会话编辑过，且已有 pdf_hard_check 通过结论，可跳过（避免无关 stop 反复导 PDF）
CONCL="${BATCH%.json}.gate-conclusion.json"
if [[ ! -f "$AGENT_ROOT/.gate.last-batch" && -f "$CONCL" ]]; then
  SKIP=$(node -e '
const fs=require("fs");
try {
  const j=JSON.parse(fs.readFileSync(process.argv[1],"utf8"));
  process.stdout.write(j.ok && j.pdf_hard_check ? "1" : "0");
} catch { process.stdout.write("0"); }
' "$CONCL")
  if [[ "$SKIP" == "1" ]]; then
    echo '{"additional_context":"【自动finalize】最近批次已 pdf_hard_check 通过且本会话未改 JSON，已跳过。"}'
    exit 0
  fi
fi

cd "$AGENT_ROOT"
OUT=$(node scripts/finalize-batch.mjs --batch "$BATCH" 2>&1) || true
OK=$(printf '%s' "$OUT" | node -e '
let s="";process.stdin.on("data",d=>s+=d);process.stdin.on("end",()=>{
  const m=s.match(/"conclusion":\s*"(PASS_DELIVERABLE|FAIL_BLOCKED)"/);
  process.stdout.write(m?m[1]:"UNKNOWN");
});
')

# 成功后清编辑标记，避免下一次无关 stop 重复重导
if [[ "$OK" == "PASS_DELIVERABLE" ]]; then
  rm -f "$AGENT_ROOT/.gate.last-batch" "$AGENT_ROOT/.gate.last-edit-at" 2>/dev/null || true
fi

node -e '
const ok=process.argv[1];
const out=process.argv[2];
const batch=process.argv[3];
const ctx = ok === "PASS_DELIVERABLE"
  ? "【自动finalize】一步到位通过（PASS_DELIVERABLE + PDF 硬检）。批次: "+batch+"。请把结论告知用户，禁止再要求手动 gate/finalize。"
  : "【自动finalize】未通过（"+ok+"）。禁止交付。修复后保存 JSON（触发 gate）或继续本轮修复；下一轮 stop 会再 finalize。\\n"+String(out).slice(-2800);
process.stdout.write(JSON.stringify({ additional_context: ctx }));
' "$OK" "$OUT" "$BATCH"
exit 0

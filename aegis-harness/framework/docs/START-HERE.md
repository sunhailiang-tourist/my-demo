# START HERE — Aegis 步步流驾驶指南（v0.5.2）

> **新用户**：先读 [QUICKSTART.md](./QUICKSTART.md)。  
> **陌生人盲测**：只读 [STRANGER-BLIND-TEST.md](./STRANGER-BLIND-TEST.md)。  
> 开源门禁：[PRE-OSS-CHECKLIST.md](./PRE-OSS-CHECKLIST.md)。

## 你在用什么

**Agentic SDLC 控制面**：管「能不能写、写到哪、何时验」。  
不管模型编排（Cursor / Claude / Codex 仍是执行 harness）。

**步步流不变**：

```text
材料已齐 → materials.ok
可以继续 → phase=PLANNING
确认规划 → plan.ok
升 CAN_TEST → test.ok
升 CAN_CODE → 可以开始 → code.ok
Dev→Test→Verify → gate step（作废 code.ok）
可以提交 → delivery + check
```

phase 用 CLI（勿手改伪造 stamp）：

```bash
aegisctl phase set PLANNING|CAN_TEST|CAN_CODE|DELIVERY
# 或 aegisctl go   # 当 next 指向 phase 时
```

## 日常四动词

```bash
aegisctl solo     # 态势舱
aegisctl next     # 下一句口令（solo hotfix 可自动 materials --na）
aegisctl go       # 执行 next（gate 或 phase set）
aegisctl check    # 提交前硬门
aegisctl drive    # 打印四动词帮助
```

迷路：`aegisctl ready` · `doctor` · `status`  
失败：`trajectory export --denies-only` · `instinct`  
场景：`aegisctl scenario list`

## 双轨（fullstack）

```bash
aegisctl --lane backend …
aegisctl --lane frontend …
```

见 [HOSTED-CODING.md](./HOSTED-CODING.md)。

## Solo 默认

- Pack `solo` → **hotfix**（材料 N/A 等）
- 写路径可推断角色；隔离规则仍生效

## Console

```bash
aegisctl console   # http://127.0.0.1:8765/
```

## 术语极简

| 词 | 意思 |
|----|------|
| stamp | `.gates/*.ok`，仅 CLI 可写 |
| phase | STEP0 → PLANNING → CAN_TEST → CAN_CODE → DELIVERY |
| lane | 前后端并行状态机 |
| ceremony | hotfix / standard / regulated |
| PDR | 每次 allow/deny 的决策记录 |

## 不要做

- Agent 手写 `.gates/*`
- 跳过 stamp 垂直链 / 无 stamp 写业务码
- 把 Aegis 当成又一个 coding agent

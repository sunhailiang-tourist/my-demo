# EU AI Act Art.12 / Art.14 — Aegis Evidence Checklist

## Art.12 Record-keeping（可重建）

| 要求 | Aegis 证据 | 命令 |
|------|-----------|------|
| 事件时间线 | PDR + Evidence chain | `aegisctl audit reconstruct` |
| 输入/决策 | PDR `input_hash` · `verdict` | `aegisctl explain <pdr-id>` |
| 身份 | `human_principal` · `agent_id` · `session_id` | `AEGIS_HUMAN` · `audit session` |
| 留存 | Pack `retention_days` | `aegisctl audit retain` |

## Art.14 Human oversight（人审）

| 要求 | Aegis 证据 | 命令 |
|------|-----------|------|
| 可中断 | halt / resume | `aegisctl halt` · `resume --token` |
| 人审批准 | `require_approval` · `human_override` | `AEGIS_HITL_APPROVED=1` |
| 双人 break-glass | regulated dual resume | `AEGIS_BREAK_GLASS_SECOND` |

**声明**：本清单用于尽调映射，不构成监管机关认证。

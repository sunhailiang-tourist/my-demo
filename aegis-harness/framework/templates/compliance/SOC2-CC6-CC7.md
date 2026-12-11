# SOC2 CC6 / CC7 — Aegis Evidence Checklist

## CC6.1 Logical access

| 控制点 | Aegis |
|--------|-------|
| 身份归因 | `identity_context` · regulated `AEGIS_HUMAN` |
| 写路径授权 | `write_policy` · stamp 垂直链 |
| 判决审计 | PDR append-only |

## CC7 System monitoring

| 控制点 | Aegis |
|--------|-------|
| 遥测 | `aegis.otel.v1` · `.aegis/telemetry/events.jsonl` |
| 红队 | `aegisctl gate red-team` |
| 对抗审 | Guardian · `gate step --guardian` |

**声明**：映射包 ≠ SOC2 Type II 报告。

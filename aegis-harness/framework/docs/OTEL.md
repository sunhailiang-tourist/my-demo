# Aegis OpenTelemetry 语义约定（稳定版 v1）

> Schema：`aegis.otel.v1`  
> 默认 sink：`.aegis/telemetry/events.jsonl`  
> 可选：`AEGIS_OTEL_ENDPOINT`（OTLP/HTTP JSON，失败静默）

## 开关

```bash
export AEGIS_TELEMETRY=1          # 默认开；设 0/false/off 关闭
export AEGIS_OTEL_ENDPOINT=http://localhost:4318/v1/logs
```

## 事件名（稳定，勿改语义）

| Event | 含义 |
|-------|------|
| `aegis.gate.decision` | PolicyEngine 判决 |
| `aegis.gate.step` | gate step 结果 |
| `aegis.gate.stamp` | stamp 写入（若接入） |
| `aegis.tool.call` | 工具调用审计 |
| `aegis.tool.deny` | 工具拒绝 |
| `aegis.audit.export` | audit bundle 导出 |
| `aegis.audit.reconstruct` | session 重建 |
| `aegis.halt` / `aegis.resume` | kill switch |
| `aegis.guardian.review` | Guardian 结论 |
| `aegis.certify` | 证书出具 |
| `aegis.inventory` | AIBOM 生成 |

## 关联字段

每条 `attributes` 尽量含：

| Key | 说明 |
|-----|------|
| `session_id` | Audit Session（Art.12 join） |
| `human_principal` | 触发人 |
| `agent_id` | Agent |
| `verdict` / `policy_id` / `path` / `pdr_id` | 判决上下文 |

## 示例

```json
{
  "ts": "2026-08-03T03:00:00Z",
  "event": "aegis.gate.decision",
  "schema": "aegis.otel.v1",
  "lane": "default",
  "attributes": {
    "session_id": "…",
    "verdict": "deny",
    "policy_id": "write_policy",
    "path": "src/app.py"
  }
}
```

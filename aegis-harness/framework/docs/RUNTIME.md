# Runtime Port — 与 Agent 运行时共生

> Aegis **不**自研 Seatbelt/bubblewrap。硬隔离委托宿主；本端口只做探测与门禁。

## 探测结果

```json
{
  "sandbox": true,
  "network_policy": "restricted",
  "policy_engine": true,
  "kill_switch": true,
  "host": "cursor|claude|ci|agt|unknown"
}
```

## CLI

```bash
aegisctl runtime check
export AEGIS_RUNTIME_SANDBOX=1
export AEGIS_RUNTIME_NETWORK=restricted
```

## 配置

`.aegis/config.yaml` 或 Pack：

```yaml
runtime:
  require_sandbox: true   # regulated Pack 默认 true
  missing_sandbox: warn   # warn | deny
```

## AGT / 外部引擎（可选，无 pip 依赖）

```bash
export AEGIS_AGT_STATUS_FILE=.aegis/agt-status.json
# 或
export AEGIS_AGT_SANDBOX=1
export AEGIS_AGT_NETWORK=restricted
export AEGIS_AGT_ENDPOINT=https://agt.example/status
```

状态文件示例：

```json
{ "sandbox": true, "network_policy": "restricted", "kill_switch": true }
```

无 AGT 时，`spec/owasp-coverage.yaml` 中 ASI05 保持 **Delegated** — 诚实披露。

## 审批疲劳（ceremony）

| 档位 | auto_low_risk | hitl_high_risk |
|------|---------------|----------------|
| hotfix | 开 | 关 |
| standard | 开 | 关 |
| regulated | 开 | 开（业务写/MCP → require_approval） |

覆盖：

```yaml
approval_fatigue:
  auto_low_risk: true
  hitl_high_risk: true
```

人审批通过：`export AEGIS_HITL_APPROVED=1` 或 payload `meta.approved=1`。

## Guardian

```bash
aegisctl gate step --step N --guardian
aegisctl gate step --step N --no-guardian   # 覆盖 regulated 默认
```

regulated 默认开启；只读审 step 证据 / git diff，高危 finding 阻断 step。

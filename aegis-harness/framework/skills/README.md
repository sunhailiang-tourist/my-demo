# `skills/` — 内置 Skill 清单（v0.2.1）

| Skill | Agent | 说明 |
|-------|-------|------|
| `plan-review.skill.yaml` | Verify / PM | 审 plan AC · 需 `plan.ok` |
| `step-stop.skill.yaml` | Dev | step-stop 证据 · 需 `code.ok` |
| `test-plan.skill.yaml` | Test | 测试计划 / regression · 需 `plan.ok` |

校验：`aegisctl skill validate skills/<name>.skill.yaml`  
规范：[docs/MCP-SKILL-SPEC.md](../docs/MCP-SKILL-SPEC.md)

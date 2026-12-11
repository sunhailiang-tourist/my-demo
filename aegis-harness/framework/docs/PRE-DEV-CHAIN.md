# PRE-DEV 链（材料 → 规划 → 测试就绪）

> 与 `STEP0.md` · `GATES.md` · `SH-STEP-FLOW.md` 配套。  
> 目标：开写业务码前，证据链可机械校验。

## 分层真源

| 层 | 内容 |
|----|------|
| Spec | contracts（可选）· plan AC · architecture.lock |
| Workflow | 本页 · STEP0 · GATES 关键词 |
| Rules | Aegis-Core / Dev / Test / Comments / Structure / Registry |
| Scripts | `aegisctl gate` · harness · taxonomy |
| Pipeline | `_aegis_pipeline` 或 `_web_pipeline` 落盘 |

## 顺序（不可跳）

```mermaid
flowchart LR
  M[材料已齐 / materials.ok] --> P[确认规划 / plan.ok]
  P --> T[Test 就绪 / test.ok]
  T --> C[可以开始 / code.ok]
  C --> S[Step N 实现与验收]
```

1. **材料准入**（新功能）：落盘 `materials-*.md` → `材料已齐` → `aegisctl gate materials`
2. **Step0**：读 STEP0 · 写 plan（后端 v2 / 前端 web-lite）
3. **确认规划** → `aegisctl gate plan`（内含 plan spec）
4. **Test**：写 test-plan → `aegisctl gate test`
5. **可以开始** → `aegisctl gate start --step N`

无对应 stamp → protect-paths / WritePolicy **fail closed**。

## 前端轨差异

- Pipeline：`_web_pipeline`
- Plan：`gate.plan_structure: web-lite`
- step-stop：额外 **层界/追踪链** 自检（FT-STEP-STOP-SELF）
- 终轮：profile `delivery_cmd`（通常 activate/check），非后端 pytest

## 阻断口令

`测试不通过` · `风险接受并继续`（需改进时须书面）

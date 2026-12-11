# Failure Taxonomy（Aegis Harness）

> 代码真源：`aegis_govern/taxonomy.py` · 本文件为人类镜像。  
> 纪律：先归类 FT-* 再修业务码；同一码 ≥2 次 → 开 harness 回灌 PR。  
> 前后端共用同一 FT-* 命名空间（无独立前端税则前缀）。

## 税则表（15）

| Code | Summary | 检测面 | 建议回灌 |
|------|---------|--------|----------|
| FT-MATERIALS-MISSING | 材料准入缺失或新功能滥用 N/A | materials.ok · HE-03/04/09 · WHE-03/04 | gate materials · STEP0 |
| FT-STAMP-CHAIN | stamp 垂直链断裂或伪造 | GateStamps · protect-paths · HE-09 · WHE-09 | GATES · gate plan/test/start |
| FT-PLAN-STRUCTURE | plan 缺总览/Step 详表 | PlanSpec · HE-01/02 · WHE-01/02 | plan-template · DEV-GATES Gate3 |
| FT-PLAN-UI | UI 对账命中但状态非法/缺表 | PlanSpec UI · HE-05 · WHE-05 | STEP0 UI · plan §8 |
| FT-STEP-STOP-UI | step-stop 缺 UI 字段对账 | StepChain · HE-06 | step-stop-template |
| FT-STEP-STOP-SELF | step-stop 缺层界/追踪链自检表 | StepChain · WHE-06 | step-stop 自检表 · frontend lane |
| FT-RUNTIME-EVIDENCE | step-stop 缺运行时证据 | StepChain · HE-07 · WHE-07 | step-stop 运行时证据节 |
| FT-TEST-FAIL | Test 结论非通过或缺落盘 | RegressionChecker · WHE-11 | TEST-GATES |
| FT-VERIFY-BLOCK | Verify 阻断被当通过 | check_conclusion · HE-08 · WHE-08 | VERIFY-GATES |
| FT-CONTRACT-AC | AC/OpenAPI 与 plan 不对账 | PlanSpec.check_contracts | contracts/acceptance |
| FT-BOUNDARY | 前后端边界或架构锁失败 | architecture_lock · sectors/imports | architecture.lock · 确认结构变更/越权 |
| FT-CLAIM-GREEN | 未过验收盘却宣称通过 | delivery/activate 未绿 | gate delivery · 禁止口头绿 |
| FT-SENSOR-LINT | 编辑后传感器发现语法/静态问题 | post-edit-sensor · ruff · eslint | sensor 修复说明书 |
| FT-TAXONOMY | 税则表自身不完整 | validate · HE-10 · WHE-10 | taxonomy.py · 本文件 |
| FT-HARNESS-DRIFT | 文档死链/过期 draft/规则漂移 | harness-gc | harness-gc · 删死引用 |

## CLI

```bash
aegisctl taxonomy list
aegisctl taxonomy validate
aegisctl taxonomy classify < fail.log
aegisctl taxonomy draft --codes FT-PLAN-UI FT-BOUNDARY
```

改门禁后：`aegisctl gate conformance`（含 HE）；前端 lane：`aegisctl --lane frontend gate harness-eval`（WHE）。

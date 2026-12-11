# Harness Eval · L4 黄金题（Aegis Conformance）

> 代码真源：`aegis_govern/conformance/eval.py` · `eval_frontend.py`  
> CLI：`aegisctl gate conformance` / `aegisctl gate harness-eval`  
> 前后端自治：HE（共享/后端）与 WHE（前端 ceremony）并行，互不阻塞。

## HE-01..10（共享 / 后端 plan v2）

| ID | 期望 | 税则 | 名称 |
|----|------|------|------|
| HE-01 | FAIL | FT-PLAN-STRUCTURE | plan 缺 Step 总览应失败 |
| HE-02 | PASS | FT-PLAN-STRUCTURE | 最小合法 plan v2 应通过 |
| HE-03 | FAIL | FT-MATERIALS-MISSING | 新功能材料 N/A 应失败 |
| HE-04 | PASS | FT-MATERIALS-MISSING | 新功能+materials 文件应通过 |
| HE-05 | FAIL | FT-PLAN-UI | UI 待实现应失败 |
| HE-06 | FAIL | FT-STEP-STOP-UI | step-stop 缺 UI 对账应失败 |
| HE-07 | FAIL | FT-RUNTIME-EVIDENCE | step-stop 缺运行时证据应失败 |
| HE-08 | FAIL | FT-VERIFY-BLOCK | Verify 结论阻断不可当通过 |
| HE-09 | FAIL | FT-STAMP-CHAIN | 新功能禁止 materials mode=na |
| HE-10 | PASS | FT-TAXONOMY | 失败税则表完整可回灌 |

## WHE-01..11（前端 ceremony=web · web-lite）

| ID | 期望 | 税则 | 名称 |
|----|------|------|------|
| WHE-01 | FAIL | FT-PLAN-STRUCTURE | plan 缺 Step 总览/列表 |
| WHE-02 | PASS | FT-PLAN-STRUCTURE | 最小合法 web-lite plan |
| WHE-03 | FAIL | FT-MATERIALS-MISSING | 新功能材料 N/A |
| WHE-04 | PASS | FT-MATERIALS-MISSING | 新功能+materials |
| WHE-05 | FAIL | FT-PLAN-UI | UI 待实现 |
| WHE-06 | FAIL | FT-STEP-STOP-SELF | step-stop 缺层界/追踪链自检 |
| WHE-07 | FAIL | FT-RUNTIME-EVIDENCE | step-stop 缺运行时证据 |
| WHE-08 | FAIL | FT-VERIFY-BLOCK | Verify 阻断 |
| WHE-09 | FAIL | FT-STAMP-CHAIN | materials mode=na 禁用于新功能 |
| WHE-10 | PASS | FT-TAXONOMY | 税则完整 |
| WHE-11 | FAIL | FT-TEST-FAIL | 缺 test regression 联动失败 |

```bash
aegisctl gate conformance
aegisctl --lane frontend gate harness-eval
```

## 何时必跑

改以下任一真源后 **必须** conformance / WHE 全绿：

- `gate/stamps.py` · `gate/step_chain.py` · `plan/spec.py`
- `hook/protect_paths.py` · `hook/sensor.py`
- `docs/GATES.md` · `docs/STEP0.md` · `docs/SH-STEP-FLOW.md` · plan/step-stop 模板
- `taxonomy.py` · `docs/FAILURE-TAXONOMY.md`
- `conformance/eval_frontend.py` · frontend-react profile

正常业务 Step **不**强制跑（省时）；周更可跑 `aegisctl gate harness-gc`。

## CLI

```bash
aegisctl gate conformance
aegisctl gate conformance --case HE-01 --case HE-07
aegisctl gate harness-eval
aegisctl gate harness-gc
aegisctl taxonomy validate
aegisctl taxonomy classify < log.txt
```

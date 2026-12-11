# `src/tests/` — 业务测试

**是什么**：针对 `src/server` / `src/apps` 的测试与契约用例。

**不负责**：Aegis 引擎自测（见 `aegis_govern/tests/`）；替代 Test Agent 步步流落盘（`_aegis_pipeline/.../test/`）。

## 建议

- Test Agent 写此处（须 `plan.ok`）；禁止改业务实现
- 与引擎 pytest 分离：`aegis_govern/tests/` = 框架；本目录 = 产品

## 上下游

- 上游：plan AC · `gate test` / Step 验收
- 下游：`gate step` · `gate delivery` 回归证据

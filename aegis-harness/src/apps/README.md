# `src/apps/` — 客户端

**是什么**：前端/客户端应用（Web Admin · H5 · 桌面壳等）。

**不负责**：服务端业务规则（见 `src/server/`）；Aegis 引擎。

## 建议

- 多应用时用子目录区分，例如 `web-admin/` · `h5-worker/`，各子目录先有 `README.md`
- 若走前端独立车道，使用 `frontend-react` profile 与 `_web_pipeline/`
- 页面勿直接绕过约定的 API/query 层（以宿主红线为准）

## 上下游

- 上游：服务端 API · 设计/原型材料
- 下游：用户界面 · `src/tests`（含前端验收若有）

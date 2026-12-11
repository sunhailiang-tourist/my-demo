# `src/server/` — 服务端

**是什么**：后端业务实现（API · domain · 基础设施）。

**不负责**：Aegis 控制面（见仓库根 `aegis_govern/`）；前端 UI（见 `src/apps/`）。

## 建议

- 新子模块目录先补本层或子目录 `README.md`，再写实现
- 仅路由/注入的薄层与领域逻辑分层（按你方宿主架构约定）
- 合入前：`aegisctl gate` 链与 `commit-check`

## 上下游

- 上游：plan / `code.ok` · contracts（若有）
- 下游：`src/apps` 调用的 API · `src/tests` 验收

# `src/` — 宿主业务代码

本目录**不是** Aegis 引擎（引擎与资产均在仓库 [`framework/`](../framework/README.md)）。

| 子目录 | 用途 |
|--------|------|
| [`server/`](./server/README.md) | 服务端 |
| [`apps/`](./apps/README.md) | 客户端（Web/Admin/H5 等） |
| [`tests/`](./tests/README.md) | 业务/契约测试 |

写业务码须过步步流 stamp（`materials → plan → test → code`）。默认 `PathPolicy.business_prefixes` 含 `src/`。

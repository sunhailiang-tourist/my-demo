# `stacks/` — 官方业务脚手架

**是什么**：预置前后端模板，由 `aegisctl setup` / `aegisctl scaffold` / Console 安装到 `src/server`、`src/apps`。

**不负责**：运行时部署、任意在线乱装第三方栈。

## 清单

| ID | 目标目录 | lane |
|----|----------|------|
| `fastapi` | `src/server/` | backend |
| `react-ts` | `src/apps/web/` | frontend |
| `vue3-ts` | `src/apps/web/` | frontend（与 react-ts 互斥） |

## 门禁

安装后路径落在 Profile / lane 的 `business_prefixes` 内 → IDE hooks 按双轨 stamp 拦截写码。

```bash
aegisctl setup --yes --mode solo --profile fullstack --stack fastapi --stack react-ts
aegisctl scaffold --list
aegisctl doctor
```

## 变更纪律

改模板后跑 `pytest aegis_govern/tests/test_hosted_coding.py`；同步 `../docs/HOSTED-CODING.md`。

# `profiles/` — 布局 / 检查 Profile

**核心问题**：不同仓库骨架（制造单体 / 前端 React / minimal）如何共用内核 stamp？

| Profile | 说明 |
|---------|------|
| `minimal/` | 演示宿主（见 examples/minimal） |
| `manufacturing/` | 16 项静态检查 + contracts 布局 |
| `frontend-react/` | `_web_pipeline` 双轨 |
| `fullstack/` | **自动托管**：`src/server` + `src/apps` · backend/frontend lanes |

```bash
aegisctl setup --profile fullstack --mode solo .
# 或
aegisctl init --profile fullstack --mode solo .
```

真源：[HOSTED-CODING.md](../docs/HOSTED-CODING.md)

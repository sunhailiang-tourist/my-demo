# 预开发说明：frontend-todos

- **类型**：新功能
- **材料准入**：materials-todos.md
- **Lane**：frontend
- **依赖**：backend `materials.ok`（depends_on）

## 4. Step 总览

| Step | 名称 |
|------|------|
| 1 | Todos 列表渲染 |

### Step 1 — Todos list

- 路径：`src/apps/web/Todos.tsx`
- 验收：组件导出 `Todos`，渲染 title 文本
- AC-01：给定 `[{id,title}]` 可见 title

## 8. UI / 原型字段对账

| 字段 | 来源 |
|------|------|
| id | 后端 list_todos |
| title | 后端 list_todos |

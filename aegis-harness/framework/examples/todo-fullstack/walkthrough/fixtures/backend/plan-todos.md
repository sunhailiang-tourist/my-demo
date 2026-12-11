# 预开发说明：backend-todos

- **类型**：新功能
- **材料准入**：materials-todos.md
- **Lane**：backend

## 4. Step 总览

| Step | 名称 |
|------|------|
| 1 | GET 风格 list_todos |

### Step 1 — list_todos

#### 函数

| 函数 | 职责 |
|------|------|
| list_todos | 返回 todo 列表 |

#### 文件落位

| 文件 | 说明 |
|------|------|
| src/server/todos.py | 业务入口 |

#### 入参

| 参数 | 类型 | 说明 |
|------|------|------|
| 无 | — | 无入参 |

#### 返回

| 字段 | 类型 |
|------|------|
| list[dict] | 含 id, title |

- 验收：`tests/test_todos.py` 绿
- AC-01：`list_todos()` 返回 list[dict]，至少含 id/title

## 8. UI / 原型字段对账

UI对账：N/A（纯后端；字段 id/title 与前端对齐）

# Test Plan：<slug>

- **日期**：YYYY-MM-DD
- **对照 plan**：`_aegis_pipeline/<date>/plan/plan-*.md`
- **Agent**：Test（`【Test模式启动】` 后编写）

---

## 1. 覆盖 AC

| AC ID | pytest -k | 类型 |
|-------|-----------|------|
| G-01 | G-01 | 正向 |

---

## 2. 每 Step 回归策略

| Step | 回归文件 | 触发 |
|------|----------|------|
| 1 | test-*-step1-regression.md | 【Test·Step 1 验收】 |

---

## 3. 终轮回归

- 文件：`test-*-final-regression.md`
- 触发：全部 Step gate step 绿后 · `【Test·终轮回归】`

---

## 4. 不在 Test 范围

- 业务实现修改（Test Agent 禁止）

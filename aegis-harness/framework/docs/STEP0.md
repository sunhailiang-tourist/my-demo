# Step 0 · 全量理解闭环（Dev · Aegis）

> 通过后才允许 Gate 1 或合并规划。结束时等你 `可以继续`。  
> **新功能**：须先过 **材料准入绝对门禁**，才允许进入本页 0-A / 0-DB / 0-B。

## 呈现方式

先 **≤8 行执行摘要**（落点模块 · 风险 1–3 · 文档是否对齐 · 是否缺材料），再附附录证据。

---

## 材料准入 · 绝对门禁（仅类型 = 新功能 · 先于 Step 0）

模板：`templates/pipeline/materials-intake-template.md`

### 强制顺序（不可跳）

```text
定类型 = 新功能
  → ① 功能需求文案（必给）
  → ② 需求资料（必给 · ≥1）
  → ③ Agent 追问「是否还有补充需求资料？」→ 用户答有/无补充
  → ④ 用户：材料已齐
  → ⑤ aegisctl gate materials（写 materials.ok）
  → 才允许 Step 0-A / 0-DB / 0-B / 写 plan-*.md
```

| # | 要求 | 硬失败 |
|---|------|--------|
| ① | 功能需求文案：一句话目标 + 2～4 条可测验收 | 无文案 |
| ② | 需求资料表至少 1 行有效（PRD/AC/原型/Figma/说明） | 无资料 |
| ③ | **必须追问补充**；用户明确「有补充+列表」或「无补充」 | 未追问或用户未答 |
| ④ | 用户确认 `材料已齐` | 未确认 |
| ⑤ | **`aegisctl gate materials`** 绿 | 无 materials.ok |

落盘：`{pipeline}/<YYYY-MM-DD>/plan/materials-<HHmm>-<slug>.md`。

**禁止**：无 materials.ok 时写 `plan-*.md`、升 phase≥PLANNING、跑 `gate plan`、输出「全量理解确认单」冒充可规划。

非新功能（Bug / 联调 / 纯重构）：材料门禁 **N/A** → `aegisctl gate materials --na --reason '…'`。

---

## Step 0-0（可选）需求诊断

输入明显不足以落地时触发。输出 ≤5 条：目标一句话 · 缺口 A/B/C · 默认推断+证据 · 材料待补 · 等你 `可以继续`/`补齐`。

> **新功能**：若尚未过材料准入，**先跑材料准入**，不要用 0-0 代替①②③④。  
> 功能/原型/范围不清时，优先 `【PM模式启动】` → 落盘 `pm/`，再回 Dev（仍须材料准入）。

---

## Step 0-A · 架构与落点

- 一句话目标 + 可测验收草案（有 contracts 则对齐 AC ID）
- 非目标 / 边界
- 落点模块 · 写路径 · import 边界（Profile）
- 变更清单 / 状态机（若有）

## Step 0-DB · 数据库只读（有 PG/Alembic 时）

有迁移/ORM 的仓库：写码前只读核对 schema/migration 现状；**A 类 schema 缺口停机**，禁止边猜边写迁移。

无 DB 的 Profile → 本节 N/A。

## Step 0-B · 契约与红线

- contracts / OpenAPI / acceptance 对账
- Profile 红线本轮触及项
- **缺口分级**：A=阻断规划 · B=须补材料 · C=可默认推断并标注

可选：docs-baseline Tier-A 漂移（若宿主启用 `gate docs-sync`）。

## UI / 原型字段对账（命中时强制）

**命中判定**：本轮新增/改接口字段 **且** 资料含原型图/Figma。未命中写 `UI对账：N/A`。

命中须产出：

1. 图片/画面清单  
2. 各画面字段表  
3. 未映射字段 → A/B 级缺口  

plan §8 命中=是 → §8.2 接口字段对账表，禁止「待实现/未知/未确认」。

---

## Step 0 输出

- 更新 `workflow_state.md`（phase=STEP0 → 等你 `可以继续`）
- 不写 plan 正文（材料草稿除外）、不写业务码、不写 stamp

## 下一步

用户 `可以继续` → phase=PLANNING → Dev 写 plan → 用户 `确认规划` → `aegisctl gate plan`

详见 [GATES.md](./GATES.md) · [DEV-GATES.md](./DEV-GATES.md) · [DEVELOPER-JOURNEY.md](./DEVELOPER-JOURNEY.md)

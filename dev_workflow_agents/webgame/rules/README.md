# Cursor Agent 规则（web-games）

## 文件一览

| 文件 | 激活词 | 职责 |
|------|--------|------|
| `game-2d-expert-init.mdc` | `【2D游戏专家】` | 2D 预加载、必读文档与路径 |
| `game-2d-expert-workflow.mdc` | 同上 | Step0→需求核对→plan→编码门禁 |
| `game-3d-expert-init.mdc` | `【3D游戏专家】` | 3D 预加载（Three） |
| `game-3d-expert-workflow.mdc` | 同上 | 同 2D，含 3D/scene/dispose |
| `testing-expert-init.mdc` | `【测试模式启动】` | Gate A～G、pnpm test 烟雾 |
| `testing-expert-workflow.mdc` | 同上 | test 落盘 → 改动面优先 |

`alwaysApply: false` — 仅在使用对应激活词的新对话中启用完整工作流。

## 绝对门禁（开发）

1. 全量核对项目现状 + `dev-guide/files/01`～`04`
2. **Step 0 通过判据 P1～P6**（Fail 不得 `可以继续`）
3. **全量理解确认单** 必含 **dev-guide 章节锚点表**（01～04 各 ≥1，防假读）
4. 需求 **100% 掌握**；A 类缺口 = 0
5. Gate 1～3 必须按 **「一次性规划确认」固定模板** 输出（Mermaid 节点 ↔ Step 名）
6. **未 `确认规划` 禁止落盘 plan；未 `可以开始` 禁止编码**
7. Figma demo → 四表齐全（plan §5）
8. **唯一实现真源**：`_ai_dev_pipeline/<date>/plan/plan-*.md`
9. Step N 自检含 **`resetGameStores@unmount`**（2D 第 9 项 / 3D 第 10 项）

## 目录约定

| 目录 | 用途 |
|------|------|
| `_ai_workspace/` | 需求、流程图（读） |
| `_ai_dev_pipeline/` | plan + test（写） |
| `staging/figma-export/<gameId>/` | Figma Make 原始导出 |

## 常用命令（单游戏）

```bash
pnpm game
pnpm test:game <gameId>
pnpm build
```

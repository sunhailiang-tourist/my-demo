# 新人 Fullstack 验证纪要（v0.5.2）

对照验证卡点已在 **0.5.2** 修复。命令真源：[../examples/todo-fullstack/WALKTHROUGH.md](../examples/todo-fullstack/WALKTHROUGH.md)。

| 卡点 | 修复 |
|------|------|
| setup 无 git → BLOCKER | 默认 `git init` + 尝试 pre-commit |
| 手改 workflow_state | `aegisctl phase set` · `next`/`go` |
| frontend harness 脚本 | `AEGIS_LANE` + 回退 frontend-react |
| ruff `tests` E902 | 只 lint 存在目录 |
| 示例 fixtures 过时 | materials/plan/step-stop 已对齐 |
| 缺 activate.sh | setup 写 stub |

陌生人**不必**跑 fullstack；主盲测见 [STRANGER-BLIND-TEST.md](./STRANGER-BLIND-TEST.md)。

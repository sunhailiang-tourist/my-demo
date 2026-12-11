# Aegis 完全激活清单

> 宿主仓库首次接入 Aegis Harness 时按本页勾选。  
> **可用性收尾**（拦截 / Pack / 核验）：见 [USABLE.md](./USABLE.md)。

## 一、安装

```bash
pip install -e path/to/aegis-harness/[dev]
# 单人成军（推荐）：
aegisctl init --mode solo --profile minimal .
pre-commit install
# 或标准：
# aegisctl init --profile minimal .
aegisctl doctor
aegisctl freeze status
aegisctl solo    # 或 next
aegisctl status
```

## 二、Cursor + Claude Hooks

`aegisctl init` 会落盘：

- `.cursor/hooks/protect-paths.py` — Cursor 写路径绝对门禁
- `.cursor/hooks/post-edit-sensor.py` — 业务编辑后 py_compile/ruff
- `.claude/hooks/protect-paths.py` — Claude Code 同引擎拦截
- （可选）合并 `templates/claude/settings.hooks.json` 到 Claude 项目 settings

确认 `.cursor/hooks.json` 已挂载 Cursor hooks。  
**regulated Pack**：`managed-hooks.enforce=true` → 缺 hook 则业务写 / `gate pr` 红。

## 三、关键词 → workflow_state → gate

| 用户关键词 | 更新 workflow_state | 机械命令 |
|------------|---------------------|----------|
| `材料已齐` | `materials=<path>` 或 `na` | `aegisctl gate materials …` |
| `可以继续`（Step0 后） | `phase=PLANNING` | — |
| `确认规划` | `plan=<path>` · `phase=CAN_TEST`（plan 后） | `aegisctl gate plan` |
| Test test-plan 就绪 | `test_plan=<path>` | `aegisctl gate test` |
| `可以开始` | `phase=CAN_CODE` · `step=N` · `agent=dev` | `aegisctl gate start --step N` |
| Step 验收链闭合 | — | `aegisctl gate step --step N` |
| 终轮 | `phase=DELIVERY` | `aegisctl gate delivery` |
| `可以提交` | — | 仅 delivery 绿后允许 commit |

## 四、pre-commit（可选 · 推荐）

复制 `templates/git/pre-commit-config.yaml` 到宿主仓库根，按 Profile 调整 hooks。  
辅助脚本：`templates/git/venv_exec.sh` · `templates/git/check_uv_lock.sh`。

## 五、验收盘速查

```bash
aegisctl harness --tier auto
aegisctl gate pr          # 含 usability：hooks enforce
aegisctl gate delivery    # 含 independence DSSE + require_ring（Pack 后）
aegisctl gate conformance
aegisctl --lane frontend gate harness-eval
aegisctl audit verify
aegisctl audit transparency
aegisctl cab
```

## 六、双轨（可选）

复制 `templates/aegis/config.dual-lane.yaml` → `.aegis/config.yaml`。  
后端与前端各有 pipeline / stamp / harness，互不阻塞。

## 七、排障

| 症状 | 处置 |
|------|------|
| Hook 拒写 `.gates/*` | 正常 — 只用 `aegisctl gate` |
| phase 升 CAN_CODE 被拒 | 缺 materials/plan/test/code stamp |
| gate plan 失败 | PlanSpec：v2 或 web-lite / materials / UI |
| manufacturing checks 找不到根 | 设 `AEGIS_PROJECT_ROOT` 或在消费方根跑 CLI |
| 前端缺层界自检 | step-stop 填「层界/追踪链」表格行 |

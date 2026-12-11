# Dogfood v0.3 — 5 人走查记录模板

> **HISTORICAL**：现役盲测请用 [STRANGER-BLIND-TEST.md](./STRANGER-BLIND-TEST.md) · [DOGFOOD-v0.5.md](./DOGFOOD-v0.5.md)。

> **发布 0.3.0 前**：找 5 名未用过 Aegis 的开发者，**无人指导**，完成 minimal walkthrough + `commit-check` 绿。

## 环境

- macOS / Linux · Python 3.11+ · Cursor 已安装
- `pip install aegis-govern`（或 editable）

## 任务脚本（发给走查者）

```bash
aegisctl new dogfood-app-XXX
cd dogfood-app-XXX
aegisctl ready
aegisctl solo
# 跟跑 framework/examples/minimal/WALKTHROUGH.md（或内置 README）
aegisctl commit-check
```

## 记录表

| # | 完成？ | 耗时(min) | 卡在哪一步 | BLOCKER 原文 | 自愈？ |
|---|--------|-----------|------------|--------------|--------|
| 1 | | | | | |
| 2 | | | | | |
| 3 | | | | | |
| 4 | | | | | |
| 5 | | | | | |

## 发布门槛

- **≥ 4/5** 在 **45 分钟内** `commit-check` 绿 → 可发 0.3.0
- 若 hook/MCP 成批失败 → 优先修 `cursor sync` / QUICKSTART，不发版

## 走查后填写

- 日期：
- 版本：0.3.0
- 结论：通过 / 阻塞（原因）：

# 60 分钟第一功能（minimal · 步步流不变）

日常四动词：`aegisctl solo` · `next` · `go` · `check`（`check` = commit-check）。

## 0. 准备（5 min）

```bash
cd framework/examples/minimal
python3 -m venv .venv && source .venv/bin/activate
pip install -e ../../..
# 若已有 .aegis，可跳过 init
aegisctl init --profile minimal --mode solo .
aegisctl doctor --skip-conformance
aegisctl next
```

## 1. 材料 → 规划（10 min）

```bash
aegisctl gate materials --na --reason "walkthrough demo"
```

将 `walkthrough/fixtures/plan-greet.md` 复制到当日 plan 目录（或按 `aegisctl next` 提示路径），更新 `workflow_state.md` 的 plan 字段后：

```bash
aegisctl gate plan --plan <你的 plan 路径>
aegisctl next
```

## 2. 测试就绪（10 min）

```bash
# Test Agent：确认 tests/test_core.py 存在
aegisctl gate test
aegisctl next
```

## 3. 开始写码（15 min）

```bash
aegisctl gate start --step 1
# Dev：改 src/minapp/core.py（须 code.ok）
aegisctl solo
```

复制 `walkthrough/fixtures/` 下 step-stop / test-regression / verify 到 pipeline 对应目录（文件名按当日日期与 step 约定）。

## 4. 关 Step → 交付（15 min）

```bash
aegisctl gate step --step 1
aegisctl gate delivery
aegisctl commit-check
aegisctl solo
```

## 失败时

DENY 消息含 `[FT-*]` 与 `修复: …`。先跑：

```bash
aegisctl next
aegisctl doctor
```

**不改**：stamp 垂直链、四 Agent 写隔离、口令节奏。

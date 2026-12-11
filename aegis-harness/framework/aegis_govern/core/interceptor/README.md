# `interceptor/` — 统一策略引擎

**核心问题**：各 IDE/CI 的写盘意图如何归一成同一套 allow/deny？

## 职责

- `engine.py`：PolicyEngine（halt · circuit · runtime · credential · WritePolicy · **radius** · HITL）
- `types.py`：Action / Decision / Verdict
- Shell 改盘：`evaluate_shell`（Reach）

## 用法

宿主 hook / adapter 调 `PolicyEngine.evaluate_write` / `evaluate_shell`。

关联：[docs/REACH-RADIUS.md](../../../docs/REACH-RADIUS.md) · [docs/ADAPTERS.md](../../../docs/ADAPTERS.md)

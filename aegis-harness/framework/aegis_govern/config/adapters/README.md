# `adapters/` — IDE/CI 薄适配

**核心问题**：不同工具 payload 如何变成统一 `Action`？

## 内置

Cursor · Claude · Codex · OpenHands（薄）· CI

**Solo 上限**：三宿主 + CI，禁止扩到 ~22 IDE（见 ADAPTERS.md）。

## 扩展

实现 `adapters.base.Adapter.to_action`。

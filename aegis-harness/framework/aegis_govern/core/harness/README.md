# `harness/` — 检查编排

**核心问题**：profile 声明的一串检查如何按 tier 跑完并汇总？

## 职责

- `runner.py`：按 profile `harness.checks` 执行
- `launch.py` · `gc.py`：启动辅助 / 证据 GC

## 用法

```bash
aegisctl harness --tier auto
aegisctl gate pr   # 含 harness
```

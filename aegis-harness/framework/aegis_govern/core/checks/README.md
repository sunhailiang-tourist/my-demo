# `checks/` — 可插拔检查实现

**核心问题**：注释、架构锁、静态质量等如何被 harness/commit-check 复用？

## 代表

- `comments.py`：文件头四要素（作用/业务关联/上游/下游）
- `architecture_lock.py` · `static_quality.py` · `deptry.py` · `docs_baseline.py`

Profile 的 `harness.checks` 引用本目录能力；制造域 16 项脚本仍可在 `profiles/manufacturing/scripts/`。

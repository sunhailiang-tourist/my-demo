# `pipeline/` — 证据与验收落盘

**核心问题**：每步「做了什么」如何离开聊天黑盒、可机械核验？

## 职责

- `evidence.py`：证据链 / PDR 关联
- `verify.py` · `regression.py` · `check.py`：Verify / 回归 / pipeline 检查
- `artifacts.py`：落盘模板路径

## 用法

随 `gate step` / `gate delivery` / `audit *` 写入 `_aegis_pipeline/`（或 lane 配置目录）。

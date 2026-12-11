# `hook/` — 宿主拦截到达

**核心问题**：缺 hook / 哈希漂移时，业务写如何被强制拦住？

## 职责

- `protect_paths.py`：Write + Shell 改盘（包内实现，模板同步到 `.cursor`/`.claude`）
- `managed.py`：managed-hooks enforce
- `sensor.py`：post-edit 传感器

## 用法

`aegisctl init --mode solo` 安装宿主 hook；`doctor` / `gate pr` 校验存在性。

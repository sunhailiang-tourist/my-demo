# `config/` — 可配置扩展面

**一句话**：Pack / Adapter 等**可替换**能力；不改 stamp 垂直链。

## 核心问题

行业默认与 IDE 差异如何配置，而不污染内核？

## 注册

见 [`registry.py`](./registry.py) 的 `CONFIG_MODULES`。

```bash
aegisctl pack apply solo
aegisctl init --mode solo   # 安装 adapters 对应宿主 hook
```

```python
from aegis_govern.config.adapters import CursorAdapter
from aegis_govern.config.packs import apply_pack
```

仓库级配置资源仍在顶层：`packs/` · `profiles/` · `templates/`（非 Python 包内）。

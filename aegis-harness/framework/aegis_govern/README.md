# `aegis_govern` — 引擎包

**一句话**：Agentic SDLC **控制面**实现（stamp / PolicyEngine / evidence / CLI）。

| 路径 | 性质 |
|------|------|
| [`core/`](./core/README.md) | 内核（不宜随意改） |
| [`config/`](./config/README.md) | adapters / packs 扩展 |
| `cli/` | `aegisctl` |
| [`tests/`](./tests/README.md) | 引擎自测（框架维护用 · 非业务） |
| `compat/` | FactoryOS 兼容（legacy；新集成勿用） |

**唯一导入规范**（0.2+ 已拆除顶层镜像树）：

```python
from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.project import ProjectContext
from aegis_govern.config.adapters import CursorAdapter
from aegis_govern.config.packs import apply_pack
```

`-m` 入口示例：`python -m aegis_govern.core.checks.architecture_lock` · `python -m aegis_govern.core.harness.launch …`

配送资产与文档同在本目录树 [`framework/`](../README.md)；业务码在仓库 [`src/`](../../src/README.md)。

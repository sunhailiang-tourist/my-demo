# `core/` — 内核（不宜随意改）

**一句话**：步步流 stamp、PolicyEngine、证据链、harness 等**控制面真源**。

## 核心问题

如何把「AI 不可越权」做成机械门禁，而不是文档自觉？

## 注册

见 [`registry.py`](./registry.py) 的 `CORE_MODULES`（summary / problem / usage）。

```python
from aegis_govern.core.registry import CORE_MODULES, get_core_module
from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.interceptor.engine import PolicyEngine
```

## 变更纪律

Feature Freeze：默认只修漏洞/回归；扩表面积须走 Pack/红队，不新开 G/H。

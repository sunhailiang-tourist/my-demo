"""aegisctl mcp serve。

作用：mcp_cmd 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

from aegis_govern.core.mcp.server import serve
from aegis_govern.core.project import ProjectContext


def mcp_serve(ctx: ProjectContext) -> int:
    return serve(ctx)

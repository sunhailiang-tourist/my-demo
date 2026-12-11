"""Runtime 包入口。

作用：__init__ 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

from aegis_govern.core.runtime.port import (
    AgtRuntimePort,
    CiRuntimePort,
    ClaudeRuntimePort,
    CursorRuntimePort,
    EnvRuntimePort,
    RuntimePolicy,
    RuntimePort,
    RuntimePresence,
    detect_runtime,
    load_runtime_policy,
    runtime_gate_decision,
)

__all__ = [
    "AgtRuntimePort",
    "CiRuntimePort",
    "ClaudeRuntimePort",
    "CursorRuntimePort",
    "EnvRuntimePort",
    "RuntimePolicy",
    "RuntimePort",
    "RuntimePresence",
    "detect_runtime",
    "load_runtime_policy",
    "runtime_gate_decision",
]

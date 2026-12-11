"""Interceptor 包 — Universal Tool Interceptor 内核 API。

作用：__init__ 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.interceptor.pdr import PDRStore, explain_pdr
from aegis_govern.core.interceptor.types import Action, ActionType, Decision, Verdict

__all__ = [
    "Action",
    "ActionType",
    "Decision",
    "PolicyEngine",
    "PDRStore",
    "Verdict",
    "explain_pdr",
]

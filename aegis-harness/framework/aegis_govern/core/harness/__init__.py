"""Harness 静态检查 tier runner。

作用：__init__ 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from aegis_govern.core.harness.runner import run_harness

__all__ = ["run_harness"]

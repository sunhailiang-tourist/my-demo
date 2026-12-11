"""Aegis 内核包（core）— 不宜随意改动的控制面真源。

作用：集中 stamp / PolicyEngine / pipeline / harness 等内核模块。
业务关联：Feature Freeze 内核面 · OPEN-SPEC 不变式。
上游：cli · adapters（经兼容路径）· hooks。
下游：宿主仓库 gate/doctor/commit-check。
"""

from __future__ import annotations

from aegis_govern.core.registry import CORE_MODULES, get_core_module

__all__ = ["CORE_MODULES", "get_core_module"]

"""Aegis 可配置面（config）— Pack / Adapter 等扩展注册。

作用：集中可配置、可替换的扩展点，与 core 内核隔离。
业务关联：solo/finance packs · IDE adapters。
上游：aegisctl pack / init --mode。
下游：core.PolicyEngine（经 adapter）· 宿主 defaults。
"""

from __future__ import annotations

from aegis_govern.config.registry import CONFIG_MODULES, get_config_module

__all__ = ["CONFIG_MODULES", "get_config_module"]

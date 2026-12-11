"""Config 扩展注册表。

作用：枚举可配置扩展（adapters · packs）。
业务关联：一人成军 Pack · 宿主三件套适配器。
上游：init / pack apply / Solo Closure。
下游：动态导入扩展实现。
"""

from __future__ import annotations

from dataclasses import dataclass
from importlib import import_module
from typing import Any


@dataclass(frozen=True)
class ConfigModule:
    """可配置扩展登记项。

    功能：描述 Pack/Adapter 等可替换能力。
    业务含义：内核不变、场景可配。
    上游：registry 消费者。
    下游：实际扩展包。
    参数：name/package/summary/problem/usage。
    返回：不可变登记。
    """

    name: str
    package: str
    summary: str
    problem: str
    usage: str


CONFIG_MODULES: tuple[ConfigModule, ...] = (
    ConfigModule(
        name="adapters",
        package="aegis_govern.config.adapters",
        summary="Cursor/Claude/Codex/CI 等薄适配器",
        problem="各 IDE payload 形状不一",
        usage="from aegis_govern.config.adapters.cursor import CursorAdapter",
    ),
    ConfigModule(
        name="packs",
        package="aegis_govern.config.packs",
        summary="Pack 发现与 apply（solo/finance/…）",
        problem="行业默认 enforce 不能写死在内核",
        usage="aegisctl pack apply solo",
    ),
)


def get_config_module(name: str) -> Any:
    """按登记名导入配置扩展包。

    功能：动态加载 CONFIG_MODULES。
    业务含义：扩展发现。
    上游：doctor / 调试。
    下游：import_module。
    参数：name — adapters|packs。
    返回：模块对象。
    异常：KeyError。
    """
    for m in CONFIG_MODULES:
        if m.name == name:
            return import_module(m.package)
    raise KeyError(f"unknown config module: {name}")

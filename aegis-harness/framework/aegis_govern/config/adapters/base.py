"""Adapter 基类 — IDE / CI 接入 Interceptor。

作用：base 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.interceptor.types import Action, Decision
from aegis_govern.core.project import ProjectContext


class Adapter(ABC):
    """将宿主事件转为 Action，交给 PolicyEngine。"""

    name: str = "base"

    def __init__(self, ctx: ProjectContext) -> None:
        self.ctx = ctx
        self.engine = PolicyEngine(ctx)

    @abstractmethod
    def to_action(self, payload: dict[str, Any]) -> Action | None:
        """无法识别则返回 None（由宿主决定 fail-open/closed）。"""

    def evaluate_payload(self, payload: dict[str, Any]) -> Decision | None:
        action = self.to_action(payload)
        if action is None:
            return None
        return self.engine.evaluate(action)

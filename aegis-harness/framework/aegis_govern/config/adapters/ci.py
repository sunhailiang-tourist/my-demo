"""CI / pre-commit 适配器 — 对变更路径批量 evaluate_write。

作用：ci 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

from typing import Any

from aegis_govern.config.adapters.base import Adapter
from aegis_govern.core.interceptor.types import Action, ActionType, Decision


class CiAdapter(Adapter):
    name = "ci"

    def to_action(self, payload: dict[str, Any]) -> Action | None:
        path = payload.get("path")
        if not path:
            return None
        return Action(
            type=ActionType.WRITE,
            path=str(path).replace("\\", "/").lstrip("./"),
            agent=str(payload.get("agent") or "dev"),
            adapter=self.name,
            tool="ci",
        )

    def evaluate_paths(self, paths: list[str], *, agent: str = "dev") -> list[Decision]:
        out: list[Decision] = []
        for p in paths:
            action = self.to_action({"path": p, "agent": agent})
            if action:
                out.append(self.engine.evaluate(action))
        return out

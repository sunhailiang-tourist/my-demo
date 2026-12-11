"""OpenHands Runtime action 适配器（H14）。

作用：openhands 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

from typing import Any

from aegis_govern.config.adapters.base import Adapter
from aegis_govern.core.interceptor.types import Action, ActionType


class OpenHandsAdapter(Adapter):
    name = "openhands"

    def to_action(self, payload: dict[str, Any]) -> Action | None:
        # OpenHands: action action="write" | "edit" | "run" with args
        action = str(payload.get("action") or "").lower()
        args = payload.get("args") or payload.get("parameters") or {}
        if not isinstance(args, dict):
            args = {}
        if action in ("write", "edit", "create"):
            path = args.get("path") or args.get("file_path")
            if not path:
                return None
            return Action(
                type=ActionType.WRITE,
                path=str(path).replace("\\", "/").lstrip("./"),
                tool=action,
                adapter=self.name,
                agent=str(payload.get("agent") or "dev"),
            )
        if action in ("run", "browse"):
            # non-file: treat as MCP-like high risk passthrough for policy
            return Action(
                type=ActionType.MCP_CALL,
                path=None,
                tool=action,
                adapter=self.name,
                agent=str(payload.get("agent") or "dev"),
                meta={"command": str(args.get("command") or "")[:200]},
            )
        return None

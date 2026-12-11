"""Cursor preToolUse 适配器 — 薄封装 PolicyEngine。

完整 Cursor 链路仍由 hook/protect_paths.py 处理复杂 pipeline 规则；
本适配器供 MCP/测试/未来统一入口复用 WritePolicy+halt+PDR。

作用：cursor 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

from typing import Any

from aegis_govern.config.adapters.base import Adapter
from aegis_govern.core.interceptor.types import Action, ActionType


class CursorAdapter(Adapter):
    name = "cursor"

    def to_action(self, payload: dict[str, Any]) -> Action | None:
        tool = str(payload.get("tool_name") or payload.get("tool") or "")
        if tool not in ("Write", "StrReplace", "Delete", "ApplyPatch", "edit_file"):
            return None
        tool_input = payload.get("tool_input") or payload.get("arguments") or {}
        if not isinstance(tool_input, dict):
            return None
        path = None
        for key in ("path", "file_path", "target_file"):
            if key in tool_input:
                path = str(tool_input[key])
                break
        if not path:
            return None
        delete = tool == "Delete"
        return Action(
            type=ActionType.DELETE if delete else ActionType.WRITE,
            path=path.replace("\\", "/").lstrip("./"),
            tool=tool,
            adapter=self.name,
            agent=(payload.get("agent") or None),
        )

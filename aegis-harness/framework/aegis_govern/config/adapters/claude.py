"""Claude Code hooks 适配器（PreToolUse 风格 payload）。

作用：claude 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

from typing import Any

from aegis_govern.config.adapters.base import Adapter
from aegis_govern.core.interceptor.types import Action, ActionType, Decision


class ClaudeAdapter(Adapter):
    name = "claude"

    def to_action(self, payload: dict[str, Any]) -> Action | None:
        tool = str(payload.get("tool_name") or payload.get("tool") or "")
        tool_input = payload.get("tool_input") or payload.get("input") or {}
        if not isinstance(tool_input, dict):
            return None
        # Reach：Bash/Shell 改盘走 evaluate_shell（见 evaluate_payload）
        if tool in ("Bash", "Shell", "bash", "shell"):
            return None
        if tool not in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
            return None
        path = tool_input.get("file_path") or tool_input.get("path")
        if not path:
            return None
        return Action(
            type=ActionType.WRITE,
            path=str(path).replace("\\", "/").lstrip("./"),
            tool=tool,
            adapter=self.name,
            agent=str(payload.get("agent") or "dev"),
        )

    def evaluate_payload(self, payload: dict[str, Any]) -> Decision | None:
        tool = str(payload.get("tool_name") or payload.get("tool") or "")
        tool_input = payload.get("tool_input") or payload.get("input") or {}
        if tool in ("Bash", "Shell", "bash", "shell") and isinstance(tool_input, dict):
            cmd = str(tool_input.get("command") or tool_input.get("cmd") or "")
            return self.engine.evaluate_shell(
                cmd,
                agent=str(payload.get("agent") or "dev"),
                adapter=self.name,
            )
        return super().evaluate_payload(payload)

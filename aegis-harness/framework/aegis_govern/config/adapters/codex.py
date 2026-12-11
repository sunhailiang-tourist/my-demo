"""Codex CLI / IDE 适配器（H14）。

作用：codex 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

from typing import Any

from aegis_govern.config.adapters.base import Adapter
from aegis_govern.core.interceptor.types import Action, ActionType, Decision


class CodexAdapter(Adapter):
    name = "codex"

    def to_action(self, payload: dict[str, Any]) -> Action | None:
        # Codex-like: { "type": "write_file"|"apply_patch", "path": "...", ... }
        kind = str(payload.get("type") or payload.get("tool") or "").lower()
        if kind not in ("write_file", "write", "apply_patch", "edit"):
            return None
        path = payload.get("path") or payload.get("file_path")
        if not path:
            return None
        return Action(
            type=ActionType.WRITE,
            path=str(path).replace("\\", "/").lstrip("./"),
            tool=kind,
            adapter=self.name,
            agent=str(payload.get("agent") or "dev"),
        )

    def evaluate_paths(self, paths: list[str], *, agent: str = "dev") -> list[Decision]:
        """O4：与 CI 同款批量门禁，供 Codex wrapper / 本地脚本调用。"""
        out: list[Decision] = []
        for p in paths:
            action = self.to_action({"type": "write_file", "path": p, "agent": agent})
            if action:
                out.append(self.engine.evaluate(action))
        return out


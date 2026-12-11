"""Interceptor 公共类型。

作用：types 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Verdict(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    REQUIRE_APPROVAL = "require_approval"


class ActionType(str, Enum):
    WRITE = "write"
    DELETE = "delete"
    SHELL = "shell"
    MCP_CALL = "mcp_call"
    SKILL_LOAD = "skill_load"
    GATE = "gate"
    HALT = "halt"
    RESUME = "resume"


@dataclass(frozen=True)
class Action:
    """一次待判决动作（适配器归一化后传入引擎）。"""

    type: ActionType
    path: str | None = None
    agent: str | None = None
    tool: str | None = None
    adapter: str | None = None
    meta: dict[str, str] = field(default_factory=dict)

    def canonical(self) -> dict[str, Any]:
        return {
            "type": self.type.value,
            "path": self.path,
            "agent": self.agent,
            "tool": self.tool,
            "adapter": self.adapter,
            "meta": dict(sorted(self.meta.items())),
        }


@dataclass(frozen=True)
class Decision:
    verdict: Verdict
    reason: str
    policy_id: str
    required_stamp: str | None = None
    ft_codes: tuple[str, ...] = ()
    next_hint: str | None = None
    pdr_id: str | None = None

    @property
    def allowed(self) -> bool:
        return self.verdict == Verdict.ALLOW

    def format_deny(self) -> str:
        """人话 DENY：原因 + FT 码 + 修复命令 + 可选 pdr（单行兼容）。"""
        return self.format_deny_screen(compact=True)

    def format_deny_screen(self, *, compact: bool = False, cursor_phrase: str | None = None) -> str:
        """一屏修复：原因 · FT · Cursor 口令 · 可复制命令。"""
        if compact:
            parts = [self.reason]
            if self.ft_codes:
                parts.append(f"[{','.join(self.ft_codes)}]")
            if self.next_hint:
                parts.append(f"修复: {self.next_hint}")
            if self.pdr_id:
                parts.append(f"pdr={self.pdr_id}")
            return " — ".join(parts)
        lines = [f"DENY: {self.reason}"]
        if self.ft_codes:
            lines.append(f"FT: {', '.join(self.ft_codes)}")
        if cursor_phrase:
            lines.append(f"Cursor 口令:「{cursor_phrase}」")
        if self.next_hint:
            lines.append(f"终端: {self.next_hint}")
        if self.pdr_id:
            lines.append(f"pdr: {self.pdr_id}")
        return "\n".join(lines)

"""MCP 消费方 policy（allowlist · stamp · audit）。

作用：policy 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.project import ProjectContext


@dataclass(frozen=True)
class McpDecision:
    allowed: bool
    reason: str
    server: str
    tool: str


def _load_mcp_policy(ctx: ProjectContext) -> dict[str, Any]:
    profile_yaml = ctx.profile_dir() / "profile.yaml"
    if not profile_yaml.is_file():
        return {}
    data = yaml.safe_load(profile_yaml.read_text(encoding="utf-8")) or {}
    return data.get("mcp") or {}


class McpPolicy:
    def __init__(self, ctx: ProjectContext) -> None:
        self.ctx = ctx
        self.stamps = GateStamps(ctx)
        self.policy = _load_mcp_policy(ctx)

    def _server_rule(self, server: str) -> dict[str, Any] | None:
        for item in self.policy.get("allowlist") or []:
            if str(item.get("server")) == server:
                return item
        return None

    def _stamp_snapshot(self) -> dict[str, bool]:
        status = self.stamps.stamp_status()
        return {k: bool(v) for k, v in status.items()}

    def _stamps_satisfied(self, required: list[str]) -> tuple[bool, str]:
        status = self.stamps.stamp_status()
        missing = [s for s in required if not status.get(s.replace(".ok", ""), False)]
        if missing:
            return False, f"missing stamps: {', '.join(missing)}"
        return True, "ok"

    def check_tool(
        self,
        *,
        server: str,
        tool: str,
        agent: str | None = None,
    ) -> McpDecision:
        rule = self._server_rule(server)
        if rule is None:
            return McpDecision(False, "server not in allowlist", server, tool)
        if rule.get("always"):
            return McpDecision(True, "always allowed", server, tool)

        agents = rule.get("agents")
        if agents and agent and agent not in agents:
            return McpDecision(False, f"agent {agent!r} not allowed", server, tool)

        required = [str(x) for x in (rule.get("stamps_required") or [])]
        if required:
            ok, msg = self._stamps_satisfied(required)
            if not ok:
                return McpDecision(False, msg, server, tool)

        # per-tool stamps（tools_stamps: {tool_name: [plan.ok, …]}）
        tools_stamps = rule.get("tools_stamps") or self.policy.get("tools_stamps") or {}
        if isinstance(tools_stamps, dict) and tool in tools_stamps:
            tool_req = [str(x) for x in (tools_stamps.get(tool) or [])]
            if tool_req:
                ok, msg = self._stamps_satisfied(tool_req)
                if not ok:
                    return McpDecision(False, f"tool stamps: {msg}", server, tool)

        deny = [str(x) for x in (rule.get("tools_deny") or [])]
        if tool in deny:
            return McpDecision(False, "tool denied by profile", server, tool)

        allow = rule.get("tools_allow")
        if allow is not None and tool not in [str(x) for x in allow]:
            return McpDecision(False, "tool not in tools_allow", server, tool)

        return McpDecision(True, "allowed", server, tool)

    def audit_log(
        self,
        *,
        server: str,
        tool: str,
        agent: str | None,
        decision: McpDecision,
    ) -> None:
        if not (self.policy.get("audit") or {}).get("enabled", True):
            return
        audit_cfg = self.policy.get("audit") or {}
        rel = str(audit_cfg.get("path", f"{self.ctx.pipeline_relpath}/mcp"))
        audit_dir = self.ctx.root / rel
        audit_dir.mkdir(parents=True, exist_ok=True)
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        log_file = audit_dir / f"mcp-audit-{day}.jsonl"
        record = {
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "server": server,
            "tool": tool,
            "agent": agent or "unknown",
            "allowed": decision.allowed,
            "reason": decision.reason,
            "stamp_snapshot": self._stamp_snapshot(),
        }
        with log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")

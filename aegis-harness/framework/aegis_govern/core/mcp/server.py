"""Aegis MCP Server — stdio JSON-RPC（研发治理 tools + resources）。

作用：server 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from aegis_govern.core.conformance.eval import run_all, summary_line
from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.gate.step_chain import StepChain
from aegis_govern.core.harness.runner import run_harness
from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.interceptor.types import Verdict
from aegis_govern.core.mcp.policy import McpPolicy
from aegis_govern.core.plan.spec import PlanSpec
from aegis_govern.core.project import ProjectContext

SERVER_NAME = "aegis-harness"
SERVER_VERSION = "0.5.2"
PROTOCOL_VERSION = "2024-11-05"


def _tool_schemas() -> list[dict[str, Any]]:
    return [
        {
            "name": "aegis_stamp_status",
            "description": "当前 stamp 链状态（materials/plan/test/code）",
            "inputSchema": {"type": "object", "properties": {}},
        },
        {
            "name": "aegis_workflow_state",
            "description": "解析 workflow_state.md phase/agent/step/plan",
            "inputSchema": {"type": "object", "properties": {}},
        },
        {
            "name": "aegis_gate_check",
            "description": "写前预检（与 protect-paths 共用 PolicyEngine：halt/stamp/trust/radius/HITL）",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "agent": {"type": "string"},
                    "operation": {
                        "type": "string",
                        "enum": ["write", "delete"],
                        "description": "默认 write",
                    },
                },
                "required": ["path"],
            },
        },
        {
            "name": "aegis_plan_validate",
            "description": "plan spec 结构 / materials / UI 门禁",
            "inputSchema": {
                "type": "object",
                "properties": {"plan_path": {"type": "string"}},
            },
        },
        {
            "name": "aegis_harness_run",
            "description": "运行 profile harness tier",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "tier": {
                        "type": "string",
                        "enum": ["contracts", "boundaries", "step", "full", "auto"],
                    },
                    "pytest_k": {"type": "string"},
                },
            },
        },
        {
            "name": "aegis_mcp_policy_check",
            "description": "消费方 MCP allowlist + stamp 绑定预检",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "server": {"type": "string"},
                    "tool": {"type": "string"},
                    "agent": {"type": "string"},
                },
                "required": ["server", "tool"],
            },
        },
        {
            "name": "aegis_gate_conformance",
            "description": "L4 黄金题 HE-01..10",
            "inputSchema": {"type": "object", "properties": {}},
        },
        {
            "name": "aegis_gate_step",
            "description": "Step N 联动链预检（step-stop → Test → Verify）",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "step": {"type": "integer"},
                    "require_pass": {"type": "boolean"},
                },
                "required": ["step"],
            },
        },
    ]


def _resources() -> list[dict[str, str]]:
    return [
        {"uri": "aegis://workflow/state", "name": "workflow_state", "mimeType": "text/markdown"},
        {
            "uri": "aegis://architecture/lock",
            "name": "architecture_lock",
            "mimeType": "application/yaml",
        },
        {"uri": "aegis://plan/current", "name": "current_plan", "mimeType": "text/markdown"},
        {
            "uri": "aegis://pipeline/index",
            "name": "pipeline_index",
            "mimeType": "application/json",
        },
    ]


class McpServer:
    def __init__(self, ctx: ProjectContext) -> None:
        self.ctx = ctx
        self.stamps = GateStamps(ctx)
        self.engine = PolicyEngine(ctx)
        self.mcp_policy = McpPolicy(ctx)
        self.plan_spec = PlanSpec(ctx)

    def _ok(self, req_id: Any, result: Any) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    def _err(self, req_id: Any, code: int, message: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}

    def _text_content(self, text: str) -> dict[str, Any]:
        return {"content": [{"type": "text", "text": text}]}

    def handle(self, message: dict[str, Any]) -> dict[str, Any] | None:
        req_id = message.get("id")
        method = message.get("method", "")
        params = message.get("params") or {}

        if method == "initialize":
            return self._ok(
                req_id,
                {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {"tools": {}, "resources": {}},
                    "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                },
            )

        if method == "notifications/initialized":
            return None

        if method == "tools/list":
            return self._ok(req_id, {"tools": _tool_schemas()})

        if method == "resources/list":
            return self._ok(req_id, {"resources": _resources()})

        if method == "resources/read":
            uri = str(params.get("uri", ""))
            body, mime = self._read_resource(uri)
            return self._ok(
                req_id,
                {"contents": [{"uri": uri, "mimeType": mime, "text": body}]},
            )

        if method == "tools/call":
            name = str(params.get("name", ""))
            args = params.get("arguments") or {}
            return self._ok(req_id, self._call_tool(name, args))

        if method == "ping":
            return self._ok(req_id, {})

        return self._err(req_id, -32601, f"Method not found: {method}")

    def _read_resource(self, uri: str) -> tuple[str, str]:
        if uri == "aegis://workflow/state":
            p = self.ctx.state_file
            return (
                p.read_text(encoding="utf-8") if p.is_file() else "",
                "text/markdown",
            )
        if uri == "aegis://architecture/lock":
            p = self.ctx.aegis_dir / "architecture.lock.yaml"
            return (
                p.read_text(encoding="utf-8") if p.is_file() else "",
                "application/yaml",
            )
        if uri == "aegis://plan/current":
            state = self.stamps.read_workflow_state()
            plan = self.stamps.resolve_plan_path(state)
            if plan and plan.is_file():
                return plan.read_text(encoding="utf-8"), "text/markdown"
            return "", "text/markdown"
        if uri == "aegis://pipeline/index":
            index: list[dict[str, str]] = []
            root = self.ctx.pipeline_dir
            if root.is_dir():
                for path in sorted(root.rglob("*")):
                    if path.is_file():
                        index.append({"relpath": self.ctx.rel(path)})
            return json.dumps(index, indent=2, ensure_ascii=False), "application/json"
        return "", "text/plain"

    def _call_tool(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name == "aegis_stamp_status":
            status = self.stamps.stamp_status()
            return self._text_content(json.dumps(status, indent=2, ensure_ascii=False))

        if name == "aegis_workflow_state":
            state = self.stamps.read_workflow_state()
            return self._text_content(json.dumps(state, indent=2, ensure_ascii=False))

        if name == "aegis_gate_check":
            path = str(args.get("path", ""))
            agent = args.get("agent")
            op = str(args.get("operation") or "write").lower()
            delete = op in ("delete", "unlink", "rm")
            decision = self.engine.evaluate_write(
                path,
                agent=str(agent) if agent else None,
                adapter="mcp",
                tool="aegis_gate_check",
                delete=delete,
            )
            payload = {
                "allowed": decision.allowed,
                "verdict": decision.verdict.value,
                "reason": decision.reason,
                "required_stamp": decision.required_stamp,
                "policy_id": decision.policy_id,
                "ft_codes": list(decision.ft_codes),
                "next_hint": decision.next_hint,
                "pdr_id": decision.pdr_id,
                "deny_message": (
                    None
                    if decision.verdict == Verdict.ALLOW
                    else decision.format_deny()
                ),
            }
            return self._text_content(json.dumps(payload, indent=2, ensure_ascii=False))

        if name == "aegis_plan_validate":
            plan_path = args.get("plan_path")
            if plan_path:
                p = Path(str(plan_path))
                if not p.is_absolute():
                    p = self.ctx.root / p
            else:
                state = self.stamps.read_workflow_state()
                p = self.stamps.resolve_plan_path(state)
            if p is None or not p.is_file():
                return self._text_content(json.dumps({"ok": False, "errors": ["plan not found"]}))
            errors = self.plan_spec.check_plan(p.resolve())
            return self._text_content(
                json.dumps({"ok": not errors, "errors": errors}, ensure_ascii=False, indent=2)
            )

        if name == "aegis_harness_run":
            tier = str(args.get("tier", "auto"))
            pytest_k = args.get("pytest_k")
            results, label = run_harness(
                self.ctx, tier=tier, pytest_k=str(pytest_k) if pytest_k else None
            )
            payload = {
                "tier": label,
                "ok": all(r.ok for r in results),
                "checks": [
                    {"id": r.check_id, "ok": r.ok, "label": r.label, "detail": r.detail}
                    for r in results
                ],
            }
            return self._text_content(json.dumps(payload, indent=2, ensure_ascii=False))

        if name == "aegis_mcp_policy_check":
            server = str(args.get("server", ""))
            tool = str(args.get("tool", ""))
            agent = args.get("agent")
            decision = self.mcp_policy.check_tool(
                server=server, tool=tool, agent=str(agent) if agent else None
            )
            self.mcp_policy.audit_log(
                server=server, tool=tool, agent=str(agent) if agent else None, decision=decision
            )
            payload = {
                "allowed": decision.allowed,
                "reason": decision.reason,
                "server": server,
                "tool": tool,
            }
            return self._text_content(json.dumps(payload, indent=2, ensure_ascii=False))

        if name == "aegis_gate_conformance":
            results = run_all()
            payload = {
                "summary": summary_line(results),
                "ok": all(r.ok for r in results),
                "cases": [{"id": r.id, "ok": r.ok, "detail": r.detail} for r in results],
            }
            return self._text_content(json.dumps(payload, indent=2, ensure_ascii=False))

        if name == "aegis_gate_step":
            step = int(args.get("step", 1))
            require_pass = bool(args.get("require_pass", True))
            errors = StepChain(self.ctx).validate_step_chain_closed(
                step, require_pass=require_pass
            )
            return self._text_content(
                json.dumps(
                    {"ok": not errors, "step": step, "errors": errors},
                    ensure_ascii=False,
                    indent=2,
                )
            )

        return self._text_content(json.dumps({"error": f"unknown tool: {name}"}))

    def serve_stdio(self) -> int:
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                continue
            response = self.handle(message)
            if response is not None:
                sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
                sys.stdout.flush()
        return 0


def serve(ctx: ProjectContext | None = None) -> int:
    ctx = ctx or ProjectContext.discover()
    return McpServer(ctx).serve_stdio()

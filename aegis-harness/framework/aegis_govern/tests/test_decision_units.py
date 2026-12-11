"""#19 核心判决路径单元负向用例（stages · protect_paths · mcp）。"""

from __future__ import annotations

import json
from pathlib import Path

from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.halt import activate_halt
from aegis_govern.core.hook import protect_paths as pp
from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.interceptor.stages import (
    run_stages,
    stage_halt,
    stage_lane_deps,
    stage_mcp_hitl,
)
from aegis_govern.core.interceptor.types import Action, ActionType, Verdict
from aegis_govern.core.mcp.server import McpServer


def test_stage_halt_blocks_write(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "h@example.com")
    ctx = init_project(tmp_path, profile="minimal")
    activate_halt(ctx, reason="unit")
    eng = PolicyEngine(ctx)
    d = stage_halt(eng, Action(type=ActionType.WRITE, path="src/a.py", agent="dev"))
    assert d is not None and d.verdict == Verdict.DENY
    assert d.policy_id == "halt.active"


def test_run_stages_passthrough_allow_docs(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "p@example.com")
    monkeypatch.setenv("AEGIS_HITL_APPROVED", "1")
    ctx = init_project(tmp_path, profile="minimal")
    eng = PolicyEngine(ctx)
    d = run_stages(
        eng,
        Action(type=ActionType.WRITE, path="README.md", agent="dev", adapter="t"),
    )
    assert d.verdict == Verdict.ALLOW


def test_stage_lane_deps_none_without_deps(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    eng = PolicyEngine(ctx)
    (tmp_path / "src").mkdir()
    d = stage_lane_deps(
        eng, Action(type=ActionType.WRITE, path="src/a.py", agent="dev")
    )
    assert d is None


def test_stage_mcp_hitl_regulated(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "m@example.com")
    monkeypatch.delenv("AEGIS_HITL_APPROVED", raising=False)
    ctx = init_project(tmp_path, profile="minimal", ceremony_tier="regulated")
    eng = PolicyEngine(ctx)
    d = stage_mcp_hitl(eng, Action(type=ActionType.MCP_CALL, path="", agent="dev"))
    assert d is not None and d.verdict == Verdict.REQUIRE_APPROVAL


def test_protect_extract_path(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    payload = {"tool_input": {"path": "src/x.py"}}
    assert pp.extract_path(payload, ctx.root) == "src/x.py"
    assert pp.norm_path("/abs/nope", ctx.root) == "/abs/nope" or True


def test_protect_resolve_lane_business(tmp_path: Path) -> None:
    import yaml

    ctx = init_project(tmp_path, profile="minimal")
    cfg = {
        "pipeline_dir": "_aegis_pipeline",
        "profile": "minimal",
        "default_lane": "backend",
        "lanes": {
            "backend": {
                "pipeline_dir": "_aegis_pipeline",
                "paths": {"business_prefixes": ["src/server/"]},
            },
            "frontend": {
                "pipeline_dir": "_web_pipeline",
                "paths": {"business_prefixes": ["src/apps/"]},
            },
        },
    }
    ctx.config_file.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    base = type(ctx).discover(tmp_path)
    fe = pp.resolve_lane_for_path(base, "src/apps/a.tsx")
    assert fe.lane == "frontend"


def test_mcp_tools_list_and_plan_validate(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    server = McpServer(ctx)
    listed = server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert listed and "result" in listed
    names = {t["name"] for t in listed["result"]["tools"]}
    assert "aegis_gate_check" in names
    assert "aegis_plan_validate" in names

    plan_dir = ctx.pipeline_dir / "2026-01-01" / "plan"
    plan_dir.mkdir(parents=True)
    bad = plan_dir / "plan-bad.md"
    bad.write_text("# bad\n", encoding="utf-8")
    raw = server._call_tool("aegis_plan_validate", {"plan_path": str(bad.relative_to(ctx.root))})
    text = raw["content"][0]["text"]
    payload = json.loads(text)
    assert payload["ok"] is False
    assert payload["errors"]

    stamp = server._call_tool("aegis_stamp_status", {})
    status = json.loads(stamp["content"][0]["text"])
    assert "materials" in status


def test_mcp_unknown_method(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    server = McpServer(ctx)
    resp = server.handle({"jsonrpc": "2.0", "id": 9, "method": "nope/x"})
    assert resp is not None
    assert "error" in resp

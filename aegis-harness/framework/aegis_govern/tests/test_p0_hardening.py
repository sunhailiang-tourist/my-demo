"""P0 hardening: PolicyEngine 统一入口 · redteam index · freeze layout · deny format."""

from __future__ import annotations

import json
from pathlib import Path

from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.conformance.redteam import index_consistency_errors, sync_index_yaml
from aegis_govern.core.freeze import freeze_status, kernel_layout_errors
from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.interceptor.types import Verdict
from aegis_govern.core.mcp.server import McpServer


def test_mcp_gate_check_uses_policy_engine(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal", ceremony_tier="standard")
    (ctx.root / "src").mkdir(exist_ok=True)
    server = McpServer(ctx)
    raw = server._call_tool("aegis_gate_check", {"path": "src/app.py", "agent": "dev"})
    text = raw["content"][0]["text"]
    payload = json.loads(text)
    assert payload["allowed"] is False
    assert payload["verdict"] == Verdict.DENY.value
    assert "FT-STAMP-CHAIN" in payload["ft_codes"]
    assert payload["next_hint"]
    assert payload["deny_message"]
    assert "修复:" in payload["deny_message"]
    assert payload["pdr_id"]  # PolicyEngine records PDR


def test_decision_format_deny_includes_fix(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal", ceremony_tier="standard")
    (ctx.root / "src").mkdir(exist_ok=True)
    d = PolicyEngine(ctx).evaluate_write("src/x.py", agent="dev", adapter="test")
    assert not d.allowed
    msg = d.format_deny()
    assert "FT-STAMP-CHAIN" in msg
    assert "修复:" in msg


def test_redteam_index_consistent() -> None:
    errs = index_consistency_errors()
    assert errs == [], errs


def test_redteam_sync_index_idempotent(tmp_path: Path) -> None:
    # sync against real framework cases; must remain consistent
    sync_index_yaml()
    assert index_consistency_errors() == []


def test_freeze_kernel_layout_clean() -> None:
    assert freeze_status().frozen is True
    assert kernel_layout_errors() == []


def test_shim_mirror_tree_removed() -> None:
    """#16：顶层镜像已拆除；仅 core/config/cli/compat/tests 保留。"""
    import importlib.util

    import aegis_govern

    root = Path(aegis_govern.__file__).resolve().parent
    forbidden = {
        "gate",
        "interceptor",
        "hook",
        "pipeline",
        "adapters",
        "checks",
        "conformance",
        "ceremony.py",
        "project.py",
        "solo.py",
    }
    present = {p.name for p in root.iterdir()}
    assert not (forbidden & present), f"shim leftovers: {forbidden & present}"
    assert importlib.util.find_spec("aegis_govern.core.gate.stamps")
    assert importlib.util.find_spec("aegis_govern.gate") is None


def test_harness_shell_defaults_false() -> None:
    import inspect

    from aegis_govern.core.harness import runner

    src = inspect.getsource(runner.run_check)
    assert 'chk.get("shell", False)' in src

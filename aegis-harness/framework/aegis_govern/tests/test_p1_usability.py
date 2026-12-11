"""P1: feedback · flow · agent infer · stages · solo hotfix · radius template."""

from __future__ import annotations

from pathlib import Path

from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.agent_infer import infer_agent_for_path
from aegis_govern.core.feedback import build_remediation
from aegis_govern.core.flow_view import flow_ascii, guides_sensors_summary
from aegis_govern.core.interceptor.stages import run_stages
from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.interceptor.types import Action, ActionType
from aegis_govern.core.reach import load_radius
from aegis_govern.core.solo import apply_solo_mode, format_solo_cockpit, is_solo


def test_agent_infer_solo_prefers_path(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal", mode="solo")
    assert is_solo(ctx)
    assert infer_agent_for_path(ctx, "tests/test_x.py", declared="dev") == "test"
    assert infer_agent_for_path(ctx, "src/app.py", declared="test") == "dev"


def test_feedback_pack_on_errors(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    pack = build_remediation(ctx, stage="gate.step:1", errors=["missing verify"], ok=False)
    assert pack.ok is False
    assert "FT-STAMP-CHAIN" in pack.ft_codes
    assert pack.command
    assert "修复" in pack.format_text() or "命令" in pack.format_text()


def test_flow_ascii_and_guides(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal", mode="solo")
    text = flow_ascii(ctx)
    assert "materials.ok" in text
    guides, sensors, score = guides_sensors_summary(ctx)
    assert isinstance(score, float)
    assert guides or sensors


def test_solo_cockpit_contains_drive_and_flow(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal", mode="solo")
    text = format_solo_cockpit(ctx).text()
    assert "flow:" in text or "materials.ok" in text
    assert "solo ·" in text or "drive:" in text
    assert "guides" in text.lower() or "Guides" in text or "guides / sensors" in text


def test_solo_hotfix_and_radius_template(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "a", profile="minimal")
    apply_solo_mode(ctx, hard=False)
    from aegis_govern.core.ceremony import load_tier

    assert load_tier(ctx).value == "hotfix"
    cfg = load_radius(ctx)
    assert cfg.enforce is False
    assert "1" in cfg.steps
    assert any(str(p).startswith("src") for p in cfg.steps["1"])


def test_policy_engine_uses_stages(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    (ctx.root / "src").mkdir(exist_ok=True)
    eng = PolicyEngine(ctx)
    action = Action(type=ActionType.WRITE, path="src/x.py", agent="dev", adapter="test")
    d1 = eng._decide(action)
    d2 = run_stages(eng, action)
    assert d1.verdict == d2.verdict
    assert d1.policy_id == d2.policy_id

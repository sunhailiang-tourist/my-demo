"""#12/#13/#14 surface — HITL fatigue · Skill/MCP · standard PR gates."""

from __future__ import annotations

from pathlib import Path

import yaml

from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.ceremony import load_policy
from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.interceptor.types import Verdict
from aegis_govern.core.mcp.policy import McpPolicy
from aegis_govern.core.project import FRAMEWORK_ROOT
from aegis_govern.core.skill.activate import activate_skill


def test_standard_delete_requires_hitl(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "del@example.com")
    monkeypatch.delenv("AEGIS_HITL_APPROVED", raising=False)
    ctx = init_project(tmp_path, profile="minimal", ceremony_tier="standard")
    (tmp_path / "README.md").write_text("# t\n", encoding="utf-8")
    d = PolicyEngine(ctx).evaluate_write("README.md", agent="dev", adapter="t", delete=True)
    assert d.verdict == Verdict.REQUIRE_APPROVAL, (d.verdict, d.policy_id, d.reason)
    assert d.policy_id in ("gateway.escalate", "fatigue.delete", "reversibility.irreversible")


def test_hotfix_low_risk_delete_allowed(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "hf@example.com")
    monkeypatch.delenv("AEGIS_HITL_APPROVED", raising=False)
    ctx = init_project(tmp_path, profile="minimal", ceremony_tier="hotfix")
    (tmp_path / "README.md").write_text("# t\n", encoding="utf-8")
    d = PolicyEngine(ctx).evaluate_write("README.md", agent="dev", adapter="t", delete=True)
    assert d.verdict == Verdict.ALLOW, (d.verdict, d.policy_id, d.reason)


def test_init_seeds_approval_fatigue(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    data = yaml.safe_load(ctx.config_file.read_text(encoding="utf-8"))
    assert "approval_fatigue" in data
    p = load_policy(ctx)
    assert p.auto_allow_low_risk is True


def test_skill_activate_stamp_and_path(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    skill = tmp_path / "s.skill.yaml"
    skill.write_text(
        "apiVersion: aegis.dev/v1\nkind: Skill\nmetadata:\n  id: s\n  version: 1.0.0\n"
        "  summary: t\nspec:\n  agents: [verify]\n  stamps_required: [plan.ok]\n"
        "  permissions:\n    forbidden_paths: [src/**]\n",
        encoding="utf-8",
    )
    r1 = activate_skill(ctx, skill, agent="verify")
    assert not r1.ok
    from aegis_govern.core.gate.stamps import GateStamps

    GateStamps(ctx).plan_gate.parent.mkdir(parents=True, exist_ok=True)
    GateStamps(ctx).plan_gate.write_text("ok=1\n", encoding="utf-8")
    r2 = activate_skill(ctx, skill, agent="verify", write_path="src/x.py")
    assert not r2.ok
    assert any("forbidden" in e for e in r2.errors)


def test_mcp_tools_stamps(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    prof = ctx.aegis_dir / "profiles" / "minimal" / "profile.yaml"
    data = yaml.safe_load(prof.read_text(encoding="utf-8")) or {}
    data["mcp"] = {
        "allowlist": [
            {
                "server": "figma",
                "tools_stamps": {"get_design_context": ["plan.ok"]},
            }
        ]
    }
    prof.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    d = McpPolicy(ctx).check_tool(server="figma", tool="get_design_context")
    assert not d.allowed
    assert "stamp" in d.reason.lower()


def test_standard_profiles_include_arch_and_pr_diff() -> None:
    for name in ("minimal", "fullstack"):
        path = FRAMEWORK_ROOT / "profiles" / name / "profile.yaml"
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        checks = {
            str(c.get("id"))
            for c in ((data.get("gate") or {}).get("pr") or {}).get("extra_checks") or []
        }
        assert "architecture_lock" in checks, name
        assert "pr_diff" in checks, name
        assert (data.get("gate") or {}).get("pr_traceability")

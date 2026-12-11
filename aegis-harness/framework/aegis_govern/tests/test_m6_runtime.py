"""M6：Runtime Port · 审批疲劳 · Guardian。"""

from __future__ import annotations

import json
from pathlib import Path

from aegis_govern.core.ceremony import load_policy, set_tier
from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.guardian import guardian_enabled, run_guardian
from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.interceptor.types import Verdict
from aegis_govern.core.runtime.port import (
    AgtRuntimePort,
    detect_runtime,
    load_runtime_policy,
    runtime_gate_decision,
)


def test_runtime_detect_ci(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("CI", "true")
    monkeypatch.delenv("AEGIS_RUNTIME_SANDBOX", raising=False)
    ctx = init_project(tmp_path, profile="minimal")
    presence = detect_runtime(ctx)
    assert presence.host == "ci"
    assert presence.sandbox is True
    assert presence.kill_switch is True
    assert presence.policy_engine is True


def test_runtime_agt_status_file(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("CI", raising=False)
    status = tmp_path / "agt.json"
    status.write_text(
        json.dumps({"sandbox": True, "network_policy": "restricted", "kill_switch": True}),
        encoding="utf-8",
    )
    monkeypatch.setenv("AEGIS_AGT_STATUS_FILE", str(status))
    ctx = init_project(tmp_path, profile="minimal")
    presence = AgtRuntimePort(ctx).check()
    assert presence.host == "agt"
    assert presence.sandbox is True
    assert presence.network_policy == "restricted"


def test_runtime_policy_warn_vs_deny(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("AEGIS_RUNTIME_SANDBOX", raising=False)
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.delenv("AEGIS_AGT_STATUS_FILE", raising=False)
    ctx = init_project(tmp_path, profile="minimal", ceremony_tier="regulated")
    # apply pack-like config
    cfg = ctx.config_file.read_text(encoding="utf-8")
    ctx.config_file.write_text(
        cfg + "\nruntime:\n  require_sandbox: true\n  missing_sandbox: warn\n",
        encoding="utf-8",
    )
    policy = load_runtime_policy(ctx)
    assert policy.require_sandbox is True
    verdict, _ = runtime_gate_decision(ctx)
    assert verdict == "warn"

    ctx.config_file.write_text(
        cfg + "\nruntime:\n  require_sandbox: true\n  missing_sandbox: deny\n",
        encoding="utf-8",
    )
    verdict2, _ = runtime_gate_decision(ctx)
    assert verdict2 == "deny"


def test_hitl_high_risk_regulated(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "reg@example.com")
    monkeypatch.setenv("AEGIS_RUNTIME_SANDBOX", "1")
    monkeypatch.delenv("AEGIS_HITL_APPROVED", raising=False)
    ctx = init_project(tmp_path, profile="minimal", ceremony_tier="regulated")
    (tmp_path / "src").mkdir()
    from aegis_govern.core.gate.stamps import GateStamps

    stamps = GateStamps(ctx)
    plan_rel = f"{ctx.pipeline_relpath}/plan/demo.md"
    (ctx.pipeline_dir / "plan").mkdir(parents=True, exist_ok=True)
    (ctx.pipeline_dir / "plan" / "demo.md").write_text("# plan\n", encoding="utf-8")
    (ctx.pipeline_dir / "test").mkdir(parents=True, exist_ok=True)
    (ctx.pipeline_dir / "test" / "plan.md").write_text("# test\n", encoding="utf-8")
    ctx.state_file.write_text(
        "\n".join(
            [
                "# Aegis workflow state",
                "",
                "```yaml",
                "phase: CAN_CODE",
                "agent: dev",
                "step: 1",
                f"plan: {plan_rel}",
                f"test_plan: {ctx.pipeline_relpath}/test/plan.md",
                "materials: null",
                "updated: null",
                "goal: demo",
                "```",
                "",
            ]
        ),
        encoding="utf-8",
    )
    (tmp_path / "m.md").write_text("# materials\n", encoding="utf-8")
    stamps.write_materials_gate_stamp(materials_rel="m.md", mode="file")
    stamps.write_plan_gate_stamp(plan_rel)
    stamps.write_test_gate_stamp(plan_rel=plan_rel, test_plan_rel=f"{ctx.pipeline_relpath}/test/plan.md")
    stamps.write_code_gate_stamp(plan_rel=plan_rel, step=1)

    d = PolicyEngine(ctx).evaluate_write("src/app.py", agent="dev")
    assert d.verdict == Verdict.REQUIRE_APPROVAL, (d.verdict, d.reason, d.policy_id)
    assert "hitl" in d.policy_id

    monkeypatch.setenv("AEGIS_HITL_APPROVED", "1")
    d2 = PolicyEngine(ctx).evaluate_write("src/app.py", agent="dev")
    assert d2.verdict == Verdict.ALLOW, (d2.verdict, d2.reason, d2.policy_id)


def test_auto_low_risk_docs(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "a@example.com")
    ctx = init_project(tmp_path, profile="minimal", ceremony_tier="regulated")
    d = PolicyEngine(ctx).evaluate_write("README.md", agent="dev")
    assert d.allowed
    assert "auto_low_risk" in d.reason or d.reason == "always_ok"


def test_guardian_claim_green(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "g@example.com")
    ctx = init_project(tmp_path, profile="minimal")
    stop = ctx.pipeline_dir / "step-stop"
    stop.mkdir(parents=True, exist_ok=True)
    (stop / "step1-stop.md").write_text(
        "# stop\n\n测试全部通过，无需验收。\n", encoding="utf-8"
    )
    report = run_guardian(ctx, 1, record=True)
    assert not report.ok
    assert any(f.code == "FT-CLAIM-GREEN" for f in report.findings)
    assert guardian_enabled(ctx, flag=True) is True
    set_tier(ctx, "regulated")
    assert guardian_enabled(ctx, flag=None) is True
    assert guardian_enabled(ctx, flag=False) is False


def test_fatigue_config_override(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal", ceremony_tier="standard")
    cfg = ctx.config_file.read_text(encoding="utf-8")
    ctx.config_file.write_text(
        cfg + "\napproval_fatigue:\n  hitl_high_risk: true\n  auto_low_risk: true\n",
        encoding="utf-8",
    )
    p = load_policy(ctx)
    assert p.require_approval_high_risk is True
    assert p.auto_allow_low_risk is True

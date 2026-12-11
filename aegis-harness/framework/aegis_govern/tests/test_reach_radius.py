"""Reach & Radius：Shell 同策 · 爆炸半径 · advance（步步流 stamp 不变）。"""

from __future__ import annotations

from pathlib import Path

from aegis_govern.core.advance import advance_apply, advance_message
from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.reach import extract_mutative_paths, load_radius, radius_errors, set_step_allow
from aegis_govern.core.solo import apply_solo_mode, is_solo


def test_extract_shell_redirect() -> None:
    paths = extract_mutative_paths("echo hi > src/app.py")
    assert "src/app.py" in paths
    paths2 = extract_mutative_paths("cat a | tee src/x.py")
    assert any("src/x.py" in p for p in paths2)
    assert extract_mutative_paths("ls -la src/") == []


def test_shell_denied_without_code_ok(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "r1", profile="minimal", mode="solo")
    (ctx.root / "src").mkdir(exist_ok=True)
    d = PolicyEngine(ctx).evaluate_shell("echo x > src/hack.py", agent="dev")
    assert d.allowed is False
    assert "code.ok" in d.reason or "stamp" in d.reason.lower() or "Gate" in d.reason


def test_shell_readonly_allowed(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "r2", profile="minimal", mode="solo")
    d = PolicyEngine(ctx).evaluate_shell("ls -la src/", agent="dev")
    assert d.allowed is True


def test_radius_blocks_outside_allow(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "solo@example.com")
    monkeypatch.setenv("AEGIS_RUNTIME_SANDBOX", "1")
    monkeypatch.setenv("AEGIS_HITL_APPROVED", "1")
    ctx = init_project(tmp_path / "r3", profile="minimal", mode="solo")
    (ctx.root / "src" / "allowed").mkdir(parents=True)
    stamps = GateStamps(ctx)
    plan_rel = f"{ctx.pipeline_relpath}/plan/demo.md"
    (ctx.pipeline_dir / "plan").mkdir(parents=True, exist_ok=True)
    (ctx.pipeline_dir / "plan" / "demo.md").write_text("# plan\n", encoding="utf-8")
    (ctx.pipeline_dir / "test").mkdir(parents=True, exist_ok=True)
    (ctx.pipeline_dir / "test" / "plan.md").write_text("# test\n", encoding="utf-8")
    ctx.state_file.write_text(
        "\n".join(
            [
                "```yaml",
                "phase: CAN_CODE",
                "agent: dev",
                "step: 1",
                f"plan: {plan_rel}",
                f"test_plan: {ctx.pipeline_relpath}/test/plan.md",
                "materials: na",
                "```",
                "",
            ]
        ),
        encoding="utf-8",
    )
    stamps.write_materials_gate_stamp(mode="na", reason="test")
    stamps.write_plan_gate_stamp(plan_rel)
    stamps.write_test_gate_stamp(
        plan_rel=plan_rel, test_plan_rel=f"{ctx.pipeline_relpath}/test/plan.md"
    )
    stamps.write_code_gate_stamp(plan_rel=plan_rel, step=1)
    set_step_allow(ctx, 1, ["src/allowed/"], enforce=True)
    assert radius_errors(ctx, "src/allowed/a.py") == []
    errs = radius_errors(ctx, "src/other/b.py")
    assert errs
    d_ok = PolicyEngine(ctx).evaluate_write("src/allowed/a.py", agent="dev")
    assert d_ok.allowed, (d_ok.policy_id, d_ok.reason)
    d = PolicyEngine(ctx).evaluate_write("src/other/b.py", agent="dev")
    assert d.allowed is False
    assert d.policy_id == "radius.enforce"


def test_advance_preview_and_materials(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "r4", profile="minimal", mode="solo")
    msg = advance_message(ctx)
    assert "advance preview" in msg
    assert "materials" in msg
    # without --na refuse
    assert advance_apply(ctx, na=False) == 2
    assert advance_apply(ctx, na=True) == 0
    assert GateStamps(ctx).stamp_status()["materials"] is True


def test_hard_solo_enables_radius(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "r5", profile="minimal")
    apply_solo_mode(ctx, hard=True)
    assert is_solo(ctx)
    cfg = load_radius(ctx)
    assert cfg.enforce is True

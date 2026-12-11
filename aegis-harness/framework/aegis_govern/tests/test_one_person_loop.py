"""一人闭环：next · commit-check。"""

from __future__ import annotations

from pathlib import Path

from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.loop import commit_check_errors, compute_next, format_next
from aegis_govern.core.phase import set_phase


def test_next_starts_at_materials(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "n1", profile="minimal")
    nxt = compute_next(ctx)
    assert nxt.stage == "materials"
    assert "材料已齐" in nxt.human
    assert "gate materials" in nxt.command
    text = format_next(ctx, nxt)
    assert "ONE-PERSON LOOP" in text


def test_next_advances_after_stamps(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "n2", profile="minimal")
    stamps = GateStamps(ctx)
    stamps.write_materials_gate_stamp(mode="na", reason="test")
    assert compute_next(ctx).stage == "phase"
    assert set_phase(ctx, "PLANNING") == 0
    assert compute_next(ctx).stage == "plan"

    plan = ctx.pipeline_dir / "plan.md"
    plan.write_text("# plan\n", encoding="utf-8")
    test_plan = ctx.pipeline_dir / "test.md"
    test_plan.write_text("# test\n", encoding="utf-8")
    plan_rel = f"{ctx.pipeline_relpath}/plan.md"
    test_rel = f"{ctx.pipeline_relpath}/test.md"
    ctx.state_file.write_text(
        "\n".join(
            [
                "phase: PLANNING",
                "agent: dev",
                "step: 1",
                f"plan: {plan_rel}",
                f"test_plan: {test_rel}",
                "materials: na",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    stamps.invalidate_cache()
    stamps.write_plan_gate_stamp(plan_rel)
    assert compute_next(ctx).stage == "phase"
    assert set_phase(ctx, "CAN_TEST") == 0
    assert compute_next(ctx).stage == "test"
    stamps.write_test_gate_stamp(plan_rel=plan_rel, test_plan_rel=test_rel)
    assert compute_next(ctx).stage == "phase"
    assert set_phase(ctx, "CAN_CODE") == 0
    assert compute_next(ctx).stage == "start"


def test_commit_check_runs(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "n3", profile="minimal")
    errs = commit_check_errors(ctx)
    assert isinstance(errs, list)

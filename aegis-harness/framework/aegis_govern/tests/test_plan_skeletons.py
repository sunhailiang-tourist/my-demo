"""#29 plan/step 填空骨架可过门 + 保存反馈。"""

from __future__ import annotations

from pathlib import Path

from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.gate.step_chain import StepChain
from aegis_govern.core.plan.spec import PlanSpec
from aegis_govern.core.project import FRAMEWORK_ROOT


def _tpl(name: str) -> Path:
    return FRAMEWORK_ROOT / "templates" / "pipeline" / name


def test_plan_v2_skeleton_passes_check_plan(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    dest = ctx.pipeline_dir / "d" / "plan"
    dest.mkdir(parents=True)
    path = dest / "plan-skel.md"
    path.write_text(_tpl("plan-v2-skeleton.md").read_text(encoding="utf-8"), encoding="utf-8")
    errs = PlanSpec(ctx).check_plan(path)
    assert errs == [], errs


def test_plan_web_lite_skeleton_passes(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="frontend-react")
    dest = ctx.pipeline_dir / "d" / "plan"
    dest.mkdir(parents=True)
    path = dest / "plan-web.md"
    path.write_text(
        _tpl("plan-web-lite-skeleton.md").read_text(encoding="utf-8"), encoding="utf-8"
    )
    assert PlanSpec(ctx).plan_structure_mode() == "web-lite"
    errs = PlanSpec(ctx).check_plan(path)
    assert errs == [], errs


def test_step_stop_and_verify_skeletons(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    sp = tmp_path / "step-stop.md"
    sp.write_text(_tpl("step-stop-skeleton.md").read_text(encoding="utf-8"), encoding="utf-8")
    vp = tmp_path / "verify.md"
    vp.write_text(_tpl("verify-skeleton.md").read_text(encoding="utf-8"), encoding="utf-8")
    assert StepChain.check_step_stop_ui_gate(sp) == []
    assert StepChain.check_step_stop_runtime_evidence(sp) == []
    assert StepChain.check_step_stop_self_check(sp) == []
    assert StepChain.check_conclusion(vp, require_pass=True) == []


def test_plan_feedback_on_edit(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    dest = ctx.pipeline_dir / "d" / "plan"
    dest.mkdir(parents=True)
    bad = dest / "plan-bad.md"
    bad.write_text("# nope\n", encoding="utf-8")
    msg = PlanSpec(ctx).feedback_on_edit(ctx.rel(bad))
    assert msg and "FAILED" in msg
    good = dest / "plan-good.md"
    good.write_text(_tpl("plan-v2-skeleton.md").read_text(encoding="utf-8"), encoding="utf-8")
    ok = PlanSpec(ctx).feedback_on_edit(ctx.rel(good))
    assert ok and "OK" in ok

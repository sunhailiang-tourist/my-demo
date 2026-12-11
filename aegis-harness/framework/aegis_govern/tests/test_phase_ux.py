"""phase 推进与 next 导航（fullstack 易用性修复）。"""

from __future__ import annotations

from pathlib import Path

from aegis_govern.cli.gate import gate_materials
from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.advance import advance_apply
from aegis_govern.core.checks.static_quality import _lint_targets, run_static_quality
from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.loop import compute_next
from aegis_govern.core.phase import set_phase


def test_phase_set_planning_after_materials(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "p1", profile="minimal", mode="solo")
    assert gate_materials(ctx, None, na=True, reason="t") == 0
    nxt = compute_next(ctx)
    assert nxt.stage == "phase"
    assert "phase set PLANNING" in nxt.command
    assert set_phase(ctx, "PLANNING") == 0
    assert GateStamps(ctx).read_workflow_state().get("phase") == "PLANNING"


def test_advance_applies_phase(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "p2", profile="minimal", mode="solo")
    assert gate_materials(ctx, None, na=True, reason="t") == 0
    assert advance_apply(ctx) == 0  # phase set PLANNING
    assert GateStamps(ctx).read_workflow_state().get("phase") == "PLANNING"


def test_static_quality_skips_missing_tests_dir(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "p3", profile="minimal", mode="solo")
    targets = _lint_targets(ctx)
    assert "tests" not in targets
    assert run_static_quality(ctx, allow_missing=True) == 0

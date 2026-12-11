"""Pipeline checker unit tests."""

from __future__ import annotations

from pathlib import Path

from aegis_govern.core.pipeline.check import PipelineChecker, VALID_PHASES
from aegis_govern.core.project import ProjectContext


def test_valid_phases_non_empty() -> None:
    assert "STEP0" in VALID_PHASES
    assert "DELIVERY" in VALID_PHASES


def test_check_gate_state_missing_file(tmp_path: Path) -> None:
    ctx = ProjectContext(root=tmp_path, pipeline_relpath="_aegis_pipeline")
    errors = PipelineChecker(ctx).check_gate_state()
    assert any("workflow_state" in e for e in errors)


def test_check_gate_plan_no_plan(tmp_path: Path) -> None:
    pipeline = tmp_path / "_aegis_pipeline"
    pipeline.mkdir()
    (pipeline / "workflow_state.md").write_text("phase: PLANNING\nagent: dev\n", encoding="utf-8")
    ctx = ProjectContext(root=tmp_path)
    errors = PipelineChecker(ctx).check_gate_plan()
    assert any("missing plan" in e for e in errors)

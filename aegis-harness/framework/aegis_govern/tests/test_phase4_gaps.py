"""comments · taxonomy · PR 追溯单元测试。"""

from __future__ import annotations

from pathlib import Path

from aegis_govern.core.pipeline.pr_traceability import check_pr_body
from aegis_govern.core.project import ProjectContext
from aegis_govern.core.taxonomy import (
    TAXONOMY,
    classify_from_text,
    format_feedback_stub,
    validate_taxonomy_integrity,
)


def test_taxonomy_has_fifteen_codes() -> None:
    assert len(TAXONOMY) >= 15
    assert "FT-SENSOR-LINT" in TAXONOMY
    assert "FT-HARNESS-DRIFT" in TAXONOMY
    assert "FT-BOUNDARY" in TAXONOMY
    assert "FT-CLAIM-GREEN" in TAXONOMY
    assert "FT-STEP-STOP-SELF" in TAXONOMY
    assert validate_taxonomy_integrity() == []


def test_classify_and_draft() -> None:
    hits = classify_from_text("缺少 materials.ok 且 Step 总览失败 ruff error")
    assert "FT-MATERIALS-MISSING" in hits
    assert "FT-PLAN-STRUCTURE" in hits
    assert "FT-SENSOR-LINT" in hits
    stub = format_feedback_stub(hits)
    assert "Harness 回灌" in stub


def test_pr_traceability(tmp_path: Path) -> None:
    ctx = ProjectContext(root=tmp_path, pipeline_relpath="_aegis_pipeline")
    bad = check_pr_body(ctx, "no plan here")
    assert any("plan" in e.lower() for e in bad)
    ok = check_pr_body(
        ctx,
        "plan: _aegis_pipeline/2026-07-31/plan/plan-demo.md AC G-01",
    )
    assert ok == []


def test_comment_header_check(tmp_path: Path) -> None:
    from aegis_govern.core.checks.comments import check_file_rules

    py = tmp_path / "mod.py"
    py.write_text("x = 1\n", encoding="utf-8")
    errs = check_file_rules(py, check_fields=False, check_blocks=False, check_platform_error=False)
    assert any("file header" in e or "module docstring" in e for e in errs)

"""内核模块单元测试：gc · runner · plan spec AC 规则。"""

from __future__ import annotations

from pathlib import Path

import pytest

from aegis_govern.core.harness.gc import run_gc
from aegis_govern.core.harness.runner import expand_command, tier_from_paths
from aegis_govern.core.plan.spec import PlanSpec
from aegis_govern.core.project import ProjectContext


def test_expand_command_templates(tmp_path: Path) -> None:
    ctx = ProjectContext(root=tmp_path, profile="minimal")
    cmd = expand_command(ctx, "{python} -m foo --root {root}")
    assert str(tmp_path) in cmd
    assert "python" in cmd.lower() or "foo" in cmd


def test_tier_from_paths_contracts(tmp_path: Path) -> None:
    ctx = ProjectContext(root=tmp_path, profile="minimal")
    assert tier_from_paths(ctx, ["contracts/foo.yaml"]) == "contracts"
    assert tier_from_paths(ctx, ["src/app.py"]) == "step"
    assert tier_from_paths(ctx, []) == "full"


def test_plan_spec_ac_required_when_contracts(tmp_path: Path) -> None:
    contracts = tmp_path / "contracts" / "acceptance"
    contracts.mkdir(parents=True)
    (contracts / "G-01.md").write_text("G-01", encoding="utf-8")
    plan_dir = tmp_path / "_aegis_pipeline" / "2026-07-31" / "plan"
    plan_dir.mkdir(parents=True)
    plan = plan_dir / "plan-test.md"
    plan.write_text("## 4. Step 总览\n\n### Step 1\n函数\n文件落位\n入参\n返回\n", encoding="utf-8")
    ctx = ProjectContext(root=tmp_path, contracts_dir="contracts")
    errors = PlanSpec(ctx).check_plan(plan)
    assert any("no AC IDs" in e for e in errors)


def test_harness_gc_no_critical(tmp_path: Path) -> None:
    (tmp_path / ".aegis").mkdir()
    ctx = ProjectContext(root=tmp_path)
    assert run_gc(ctx, strict=False) == 0

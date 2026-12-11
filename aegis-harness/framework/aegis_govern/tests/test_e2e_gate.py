"""examples/minimal 全链路 gate E2E（materials → … → step → delivery）。"""

from __future__ import annotations

import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from aegis_govern.core.project import FRAMEWORK_ROOT, REPO_ROOT

EXAMPLE = FRAMEWORK_ROOT / "examples" / "minimal"


def _run(args: list[str], *, cwd: Path) -> subprocess.CompletedProcess[str]:
    import os

    env = dict(os.environ)
    # editable 布局：包在 framework/aegis_govern
    env["PYTHONPATH"] = str(REPO_ROOT / "framework") + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
    )
    return subprocess.run(
        [sys.executable, "-m", "aegis_govern.cli.main", "--root", str(cwd), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        env=env,
    )


def _bootstrap(dest: Path) -> tuple[Path, str]:
    import shutil

    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(EXAMPLE, dest)
    day = date.today().isoformat()
    plan_dir = dest / "_aegis_pipeline" / day / "plan"
    plan_dir.mkdir(parents=True)
    materials = plan_dir / "materials-1200-demo.md"
    materials.write_text(
        "功能需求文案\n一句话目标：demo\n需求资料\n| 资料 | 路径 |\n| PRD | docs/x |\n",
        encoding="utf-8",
    )
    plan = plan_dir / "plan-demo.md"
    plan.write_text(
        "\n".join(
            [
                "**类型**：新功能",
                f"**材料准入**：{materials.name}",
                "",
                "## 4. Step 总览",
                "",
                "### Step 1",
                "函数",
                "文件落位",
                "入参",
                "返回",
            ]
        ),
        encoding="utf-8",
    )
    test_plan = dest / "_aegis_pipeline" / day / "test" / "test-plan-demo.md"
    test_plan.parent.mkdir(parents=True)
    test_plan.write_text("# test plan\n", encoding="utf-8")
    wf = dest / "_aegis_pipeline" / "workflow_state.md"
    wf.write_text(
        "\n".join(
            [
                "phase: PLANNING",
                "agent: dev",
                "step: 1",
                f"materials: _aegis_pipeline/{day}/plan/{materials.name}",
                f"plan: _aegis_pipeline/{day}/plan/{plan.name}",
                f"test_plan: _aegis_pipeline/{day}/test/{test_plan.name}",
            ]
        ),
        encoding="utf-8",
    )
    return dest, day


@pytest.fixture
def minimal_workspace(tmp_path: Path) -> Path:
    dest, _ = _bootstrap(tmp_path / "proj")
    return dest


def test_gate_chain_materials_plan_test_start(minimal_workspace: Path) -> None:
    root = minimal_workspace
    day = date.today().isoformat()
    mat = root / "_aegis_pipeline" / day / "plan" / "materials-1200-demo.md"

    r = _run(["gate", "materials", "--materials", str(mat)], cwd=root)
    assert r.returncode == 0, r.stderr + r.stdout

    r = _run(["gate", "plan"], cwd=root)
    assert r.returncode == 0, r.stderr + r.stdout

    wf = (root / "_aegis_pipeline" / "workflow_state.md").read_text(encoding="utf-8")
    wf = wf.replace("phase: PLANNING", "phase: CAN_TEST")
    (root / "_aegis_pipeline" / "workflow_state.md").write_text(wf, encoding="utf-8")

    r = _run(["gate", "test"], cwd=root)
    assert r.returncode == 0, r.stderr + r.stdout

    wf = (root / "_aegis_pipeline" / "workflow_state.md").read_text(encoding="utf-8")
    wf = wf.replace("phase: CAN_TEST", "phase: CAN_CODE")
    (root / "_aegis_pipeline" / "workflow_state.md").write_text(wf, encoding="utf-8")

    r = _run(["gate", "start", "--step", "1"], cwd=root)
    assert r.returncode == 0, r.stderr + r.stdout

    assert (root / "_aegis_pipeline" / ".gates" / "code.ok").is_file()


def test_gate_step_and_delivery(minimal_workspace: Path) -> None:
    root = minimal_workspace
    day = date.today().isoformat()
    mat = root / "_aegis_pipeline" / day / "plan" / "materials-1200-demo.md"
    base = root / "_aegis_pipeline" / day

    assert _run(["gate", "materials", "--materials", str(mat)], cwd=root).returncode == 0
    assert _run(["gate", "plan"], cwd=root).returncode == 0
    wf_path = root / "_aegis_pipeline" / "workflow_state.md"
    text = wf_path.read_text(encoding="utf-8").replace("phase: PLANNING", "phase: CAN_TEST")
    wf_path.write_text(text, encoding="utf-8")
    assert _run(["gate", "test"], cwd=root).returncode == 0
    text = wf_path.read_text(encoding="utf-8").replace("phase: CAN_TEST", "phase: CAN_CODE")
    wf_path.write_text(text, encoding="utf-8")
    assert _run(["gate", "start", "--step", "1"], cwd=root).returncode == 0

    (base / "step-stop").mkdir(parents=True, exist_ok=True)
    (base / "step-stop" / "step-stop-1200-step1.md").write_text(
        "\n".join(
            [
                "# Step 1 stop",
                "UI字段对账：N/A",
                "运行时证据：N/A — unit only",
            ]
        ),
        encoding="utf-8",
    )
    (base / "test" / "test-1200-step1-regression.md").write_text(
        "# Test Step 1\n结论：通过\n",
        encoding="utf-8",
    )
    (base / "verify").mkdir(parents=True, exist_ok=True)
    (base / "verify" / "verify-1200-step1.md").write_text(
        "# Verify Step 1\n结论：通过\n",
        encoding="utf-8",
    )

    r = _run(["gate", "step", "--step", "1"], cwd=root)
    assert r.returncode == 0, r.stderr + r.stdout
    assert not (root / "_aegis_pipeline" / ".gates" / "code.ok").is_file()

    (base / "test" / "test-1200-final-regression.md").write_text(
        "# Final\n结论：通过\n",
        encoding="utf-8",
    )
    (base / "summary").mkdir(parents=True, exist_ok=True)
    (base / "summary" / "change-summary-1200.md").write_text("# summary\n", encoding="utf-8")
    text = wf_path.read_text(encoding="utf-8").replace("phase: CAN_CODE", "phase: DELIVERY")
    wf_path.write_text(text, encoding="utf-8")

    r = _run(["gate", "delivery"], cwd=root)
    assert r.returncode == 0, r.stderr + r.stdout

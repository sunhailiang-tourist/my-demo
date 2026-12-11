"""前端仪式黄金题（WHE-01..11 · ceremony=web · 与后端 HE-* 自治并行）。

HE-* = 后端/共享 plan v2；WHE-* = 前端 web-lite + 自检/运行时证据增量。
税则统一 FT-*（无独立 WFT 命名空间）。

作用：eval_frontend 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from aegis_govern.core import taxonomy as ftl
from aegis_govern.core.conformance.eval import EvalCase, EvalResult, run_case
from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.gate.step_chain import StepChain
from aegis_govern.core.plan.spec import PlanSpec
from aegis_govern.core.project import ProjectContext

MIN_PLAN = """# 预开发说明：whe-eval

- **类型**：Bug修复
- **材料准入**：N/A（eval）

## Step 总览

| Step | 名称 |
|------|------|
| 1 | demo |

### Step 1 — demo

- 路径：`src/pages/demo/index.tsx`
- 验收：vitest + activate

## 8. UI / 原型字段对账

- **命中判定**：否（无图）
"""

NEW_FEATURE_NA = """# 预开发说明：whe-new-na

- **类型**：新功能
- **材料准入**：N/A

## Step 总览

| Step | 名称 |
|------|------|
| 1 | x |

### Step 1 — x

- 路径：src/x.tsx
- 验收：vitest
"""

NEW_FEATURE_OK = """# 预开发说明：whe-new-ok

- **类型**：新功能
- **材料准入**：materials-demo.md

## Step 总览

| Step | 名称 |
|------|------|
| 1 | x |

### Step 1 — x

- 路径：src/x.tsx
- 验收：vitest
"""

UI_BAD = """# 预开发说明：whe-ui

- **类型**：Bug修复
- **材料准入**：N/A

## Step 总览

| Step | 名称 |
|------|------|
| 1 | x |

### Step 1 — x

- 路径：src/x.tsx
- 验收：vitest

## 8. UI

- **命中判定**：是
- 状态：待实现
"""


def _web_ctx(base: Path) -> ProjectContext:
    return ProjectContext(
        root=base,
        pipeline_relpath="_web_pipeline",
        profile="frontend-react",
        lane="frontend",
    )


def _write_profile(base: Path) -> None:
    """使 PlanSpec.plan_structure_mode 读到 web-lite。"""
    prof = base / ".aegis" / "profiles" / "frontend-react"
    # ProjectContext.profile_dir looks at aegis_dir/profiles then builtin
    # For temp dirs without package profiles, write config + use builtin via profile name
    (base / ".aegis").mkdir(parents=True, exist_ok=True)
    (base / ".aegis" / "config.yaml").write_text(
        "profile: frontend-react\npipeline_dir: _web_pipeline\n",
        encoding="utf-8",
    )


def _case_whe01() -> list[str]:
    """缺 Step 总览应失败。"""
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        _write_profile(base)
        ctx = ProjectContext.from_root(base, lane="frontend")
        p = base / "plan-bad.md"
        p.write_text("# plan\n- **类型**：Bug修复\n\n### Step 1\n路径：a\n验收：x\n", encoding="utf-8")
        return PlanSpec(ctx).check_structure_web(p, p.read_text(encoding="utf-8"))


def _case_whe02() -> list[str]:
    """最小合法 web-lite plan 应通过 structure+materials+ui。"""
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        _write_profile(base)
        ctx = ProjectContext.from_root(base)
        p = base / "plan-ok.md"
        p.write_text(MIN_PLAN, encoding="utf-8")
        return PlanSpec(ctx).check_plan(p)


def _case_whe03() -> list[str]:
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        _write_profile(base)
        ctx = ProjectContext.from_root(base)
        p = base / "plan-na.md"
        p.write_text(NEW_FEATURE_NA, encoding="utf-8")
        return PlanSpec(ctx).check_materials(p, p.read_text(encoding="utf-8"))


def _case_whe04() -> list[str]:
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        _write_profile(base)
        ctx = ProjectContext.from_root(base)
        p = base / "plan-mat.md"
        p.write_text(NEW_FEATURE_OK, encoding="utf-8")
        (base / "materials-demo.md").write_text("# materials\n", encoding="utf-8")
        return PlanSpec(ctx).check_materials(p, p.read_text(encoding="utf-8"))


def _case_whe05() -> list[str]:
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        p = base / "plan-ui.md"
        p.write_text(UI_BAD, encoding="utf-8")
        return PlanSpec.check_ui_web(p, p.read_text(encoding="utf-8"))


def _case_whe06() -> list[str]:
    """step-stop 缺自检应失败。"""
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "step-stop-0900-step1.md"
        p.write_text(
            "# stop\n| 11 | UI字段对账 | N/A |\n\n运行时证据：vitest ok\n",
            encoding="utf-8",
        )
        return StepChain.check_step_stop_self_check(p)


def _case_whe07() -> list[str]:
    """有自检但缺运行时证据应失败。"""
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "step-stop-0900-step1.md"
        p.write_text(
            "# stop\n| 层界 | 通过 |\n| 追踪链 | 通过 |\n\n## 运行时证据\n\n（空）\n",
            encoding="utf-8",
        )
        return StepChain.check_step_stop_runtime_evidence(p)


def _case_whe08() -> list[str]:
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "verify-0900-step1.md"
        p.write_text("# verify\n结论：阻断\n", encoding="utf-8")
        return StepChain.check_conclusion(p, require_pass=True)


def _case_whe09() -> list[str]:
    """新功能禁止 materials mode=na。"""
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        pipe = base / "_web_pipeline"
        gates = pipe / ".gates"
        gates.mkdir(parents=True)
        (pipe / "workflow_state.md").write_text(
            "phase: PLANNING\nmaterials: na\n",
            encoding="utf-8",
        )
        (gates / "materials.ok").write_text(
            "mode=na\nreason=eval\nat=2026-01-01T00:00:00Z\n",
            encoding="utf-8",
        )
        plan = pipe / "2026-07-31" / "plan" / "plan-whe09.md"
        plan.parent.mkdir(parents=True)
        plan.write_text(NEW_FEATURE_NA, encoding="utf-8")
        ctx = ProjectContext(
            root=base,
            pipeline_relpath="_web_pipeline",
            profile="frontend-react",
            lane="frontend",
        )
        return GateStamps(ctx).validate_materials_for_plan(plan)


def _case_whe10() -> list[str]:
    return ftl.validate_taxonomy_integrity()


def _case_whe11() -> list[str]:
    """缺 test regression 时联动链失败（前端增量）。"""
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        ctx = _web_ctx(base)
        plan_dir = ctx.pipeline_dir / "2026-07-31" / "plan"
        plan_dir.mkdir(parents=True)
        plan = plan_dir / "plan-whe11.md"
        plan.write_text(MIN_PLAN, encoding="utf-8")
        (ctx.pipeline_dir / "workflow_state.md").write_text(
            f"phase: CAN_CODE\nplan: {ctx.rel(plan)}\n",
            encoding="utf-8",
        )
        stop_dir = plan_dir.parent / "step-stop"
        stop_dir.mkdir(parents=True)
        (stop_dir / "step-stop-0900-step1.md").write_text(
            "# stop\n| 11 | UI字段对账 | N/A |\n| 层界 | ok |\n| 追踪链 | ok |\n\n"
            "运行时证据：vitest tests/unit/foo.test.ts 绿\n",
            encoding="utf-8",
        )
        return StepChain(ctx).validate_step_test_done(1, require_pass=True)


CASES: list[EvalCase] = [
    EvalCase("WHE-01", "frontend plan 缺 Step 总览应失败", True, "FT-PLAN-STRUCTURE", _case_whe01),
    EvalCase("WHE-02", "frontend 最小合法 plan 应通过", False, "FT-PLAN-STRUCTURE", _case_whe02),
    EvalCase("WHE-03", "frontend 新功能材料 N/A 应失败", True, "FT-MATERIALS-MISSING", _case_whe03),
    EvalCase("WHE-04", "frontend 新功能+materials 应通过", False, "FT-MATERIALS-MISSING", _case_whe04),
    EvalCase("WHE-05", "frontend UI 待实现应失败", True, "FT-PLAN-UI", _case_whe05),
    EvalCase("WHE-06", "frontend step-stop 缺自检应失败", True, "FT-STEP-STOP-SELF", _case_whe06),
    EvalCase("WHE-07", "frontend step-stop 缺运行时证据应失败", True, "FT-RUNTIME-EVIDENCE", _case_whe07),
    EvalCase("WHE-08", "frontend Verify 阻断不可通过", True, "FT-VERIFY-BLOCK", _case_whe08),
    EvalCase("WHE-09", "frontend 新功能禁 materials mode=na", True, "FT-STAMP-CHAIN", _case_whe09),
    EvalCase("WHE-10", "失败税则表完整可回灌", False, "FT-TAXONOMY", _case_whe10),
    EvalCase("WHE-11", "frontend 缺 test regression 联动失败", True, "FT-TEST-FAIL", _case_whe11),
]


def run_all(*, case_ids: set[str] | None = None) -> list[EvalResult]:
    out: list[EvalResult] = []
    for case in CASES:
        if case_ids and case.id not in case_ids:
            continue
        out.append(run_case(case))
    return out


def summary_line(results: list[EvalResult]) -> str:
    passed = sum(1 for r in results if r.ok)
    return f"frontend-conformance {passed}/{len(results)} passed"


def should_run_whe(ctx: ProjectContext) -> bool:
    """ceremony=web 或 lane=frontend 时跑 WHE。"""
    if ctx.lane in ("frontend", "web"):
        return True
    try:
        import yaml

        py = ctx.profile_dir() / "profile.yaml"
        if py.is_file():
            data = yaml.safe_load(py.read_text(encoding="utf-8")) or {}
            return str(data.get("ceremony") or "") == "web"
    except OSError:
        return False
    return False

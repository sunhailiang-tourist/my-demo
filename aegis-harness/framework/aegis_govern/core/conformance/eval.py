"""Harness 黄金题回归（L4 · Aegis conformance 真源）。

作用：eval 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from aegis_govern.core.gate.step_chain import StepChain
from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.plan.spec import PlanSpec
from aegis_govern.core.project import ProjectContext
from aegis_govern.core import taxonomy as ftl

MIN_PLAN = """# 预开发说明：harness-eval

- **类型**：Bug修复
- **材料准入**：N/A（eval）

## 2. AC 对账表（必填）

| AC ID | 标题 |
|-------|------|
| G-01 | gate |

## 4. Step 总览（必填 · 一眼看全部分步）

| Step | 名称 |
|------|------|
| 1 | demo |

## 6. 分步详表

### Step 1 — demo

#### 6.3 函数（新增 / 修改）

| 符号 | 文件路径 |
|------|----------|
| `f` | x.py |

#### 6.4 文件落位

| 路径 | 是否合理 |
|------|----------|
| x.py | 是 |

#### 6.6 入参数据结构

| 字段 |
|------|
| — |

#### 6.7 返回数据结构

| 字段 |
|------|
| status |

## 8. UI / 原型字段对账

- **命中判定**：否（无图）
"""


@dataclass(frozen=True)
class EvalCase:
    id: str
    name: str
    expect_errors: bool
    taxonomy: str
    run: Callable[[], list[str]]


@dataclass(frozen=True)
class EvalResult:
    id: str
    name: str
    ok: bool
    expect_errors: bool
    error_count: int
    detail: str
    taxonomy: str


def _dummy_ctx(base: Path) -> ProjectContext:
    return ProjectContext(root=base, pipeline_relpath="_aegis_pipeline")


def _case_he01() -> list[str]:
    text = MIN_PLAN.replace("## 4. Step 总览（必填 · 一眼看全部分步）", "## 4. 其他")
    return PlanSpec.check_structure_v2(Path("plan-he01.md"), text)


def _case_he02() -> list[str]:
    with tempfile.TemporaryDirectory() as td:
        ctx = _dummy_ctx(Path(td))
        spec = PlanSpec(ctx)
        p = Path("plan-he02.md")
        errs: list[str] = []
        errs.extend(spec.check_structure_v2(p, MIN_PLAN))
        errs.extend(spec.check_materials(p, MIN_PLAN))
        errs.extend(spec.check_ui_reconcile(p, MIN_PLAN))
        return errs


def _case_he03() -> list[str]:
    with tempfile.TemporaryDirectory() as td:
        ctx = _dummy_ctx(Path(td))
        spec = PlanSpec(ctx)
        text = MIN_PLAN.replace("**类型**：Bug修复", "**类型**：新功能").replace(
            "**材料准入**：N/A（eval）", "**材料准入**：N/A"
        )
        return spec.check_materials(Path("plan-he03.md"), text)


def _case_he04() -> list[str]:
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        ctx = _dummy_ctx(base)
        spec = PlanSpec(ctx)
        mat = base / "_aegis_pipeline" / "2026-07-31" / "plan" / "materials-0900-eval.md"
        mat.parent.mkdir(parents=True)
        mat.write_text("# materials\n", encoding="utf-8")
        text = MIN_PLAN.replace("**类型**：Bug修复", "**类型**：新功能").replace(
            "**材料准入**：N/A（eval）", f"**材料准入**：`{mat.name}`"
        )
        plan = mat.parent / "plan-he04.md"
        plan.write_text(text, encoding="utf-8")
        return spec.check_materials(plan, text)


def _case_he05() -> list[str]:
    text = MIN_PLAN.replace(
        "- **命中判定**：否（无图）",
        "- **命中判定**：是\n\n### 8.2 接口字段对账表\n\n| UI字段 | 状态 |\n| a | 待实现 |\n",
    )
    return PlanSpec.check_ui_reconcile(Path("plan-he05.md"), text)


def _case_he06() -> list[str]:
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "step-stop-0900-step1.md"
        p.write_text("# stop\n## 4. 自检\n无 UI 项\n", encoding="utf-8")
        return StepChain.check_step_stop_ui_gate(p)


def _case_he07() -> list[str]:
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "step-stop-0900-step1.md"
        p.write_text("# stop\n| 11 | UI字段对账 | N/A |\n", encoding="utf-8")
        return StepChain.check_step_stop_runtime_evidence(p)


def _case_he08() -> list[str]:
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "verify-0900-step1.md"
        p.write_text("# verify\n结论：阻断\n", encoding="utf-8")
        return StepChain.check_conclusion(p, require_pass=True)


def _case_he09() -> list[str]:
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        ctx = ProjectContext(root=base, pipeline_relpath="_aegis_pipeline")
        ctx.gates_dir.mkdir(parents=True)
        plan_dir = ctx.pipeline_dir / "2026-07-31" / "plan"
        plan_dir.mkdir(parents=True)
        plan = plan_dir / "plan-he09.md"
        plan.write_text(MIN_PLAN.replace("**类型**：Bug修复", "**类型**：新功能"), encoding="utf-8")
        (ctx.gates_dir / "materials.ok").write_text(
            "mode=na\nreason=eval-wrong\nat=2026-01-01T00:00:00Z\n", encoding="utf-8"
        )
        return GateStamps(ctx).validate_materials_for_plan(plan)


def _case_he10() -> list[str]:
    return ftl.validate_taxonomy_integrity()


CASES: list[EvalCase] = [
    EvalCase("HE-01", "plan 缺 Step 总览应失败", True, "FT-PLAN-STRUCTURE", _case_he01),
    EvalCase("HE-02", "最小合法 plan v2 应通过", False, "FT-PLAN-STRUCTURE", _case_he02),
    EvalCase("HE-03", "新功能材料 N/A 应失败", True, "FT-MATERIALS-MISSING", _case_he03),
    EvalCase("HE-04", "新功能+materials 文件应通过", False, "FT-MATERIALS-MISSING", _case_he04),
    EvalCase("HE-05", "UI 待实现应失败", True, "FT-PLAN-UI", _case_he05),
    EvalCase("HE-06", "step-stop 缺 UI 对账应失败", True, "FT-STEP-STOP-UI", _case_he06),
    EvalCase("HE-07", "step-stop 缺运行时证据应失败", True, "FT-RUNTIME-EVIDENCE", _case_he07),
    EvalCase("HE-08", "Verify 结论阻断不可当通过", True, "FT-VERIFY-BLOCK", _case_he08),
    EvalCase("HE-09", "新功能禁止 materials mode=na", True, "FT-STAMP-CHAIN", _case_he09),
    EvalCase("HE-10", "失败税则表完整可回灌", False, "FT-TAXONOMY", _case_he10),
]


def run_case(case: EvalCase) -> EvalResult:
    try:
        errs = case.run()
    except Exception as exc:  # noqa: BLE001
        return EvalResult(case.id, case.name, False, case.expect_errors, 1, f"EXCEPTION: {exc}", case.taxonomy)
    has_err = bool(errs)
    ok = has_err if case.expect_errors else not has_err
    detail = "; ".join(errs[:3]) if errs else "no errors"
    if len(errs) > 3:
        detail += f" …(+{len(errs) - 3})"
    return EvalResult(case.id, case.name, ok, case.expect_errors, len(errs), detail, case.taxonomy)


def run_all(*, case_ids: set[str] | None = None) -> list[EvalResult]:
    out: list[EvalResult] = []
    for case in CASES:
        if case_ids and case.id not in case_ids:
            continue
        out.append(run_case(case))
    return out


def summary_line(results: list[EvalResult]) -> str:
    passed = sum(1 for r in results if r.ok)
    return f"conformance {passed}/{len(results)} passed"

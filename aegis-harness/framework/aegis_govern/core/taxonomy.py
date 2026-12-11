"""失败税则（L4 外环 · classify / draft / validate）。

统一 FT-* 为前后端共用 SSOT；前端仪式另加 BOUNDARY / CLAIM-GREEN / STEP-STOP-SELF。

作用：taxonomy 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from aegis_govern.core.project import PACKAGE_ROOT, ProjectContext

TAXONOMY: dict[str, dict[str, str]] = {
    "FT-MATERIALS-MISSING": {
        "summary": "材料准入缺失或新功能滥用 N/A",
        "detect": "materials.ok 缺失 · HE-03/04/09 · WHE-03/04",
        "feedback": "gate materials · STEP0 · protect-paths",
    },
    "FT-STAMP-CHAIN": {
        "summary": "stamp 垂直链断裂或伪造",
        "detect": "GateStamps.validate_* · protect-paths · HE-09 · WHE-09",
        "feedback": "GATES.md · gate plan/test/start",
    },
    "FT-PLAN-STRUCTURE": {
        "summary": "plan 缺总览/Step 详表",
        "detect": "PlanSpec structure · HE-01/02 · WHE-01/02",
        "feedback": "plan-template · DEV-GATES Gate 3",
    },
    "FT-PLAN-UI": {
        "summary": "UI 对账命中但状态非法/缺表",
        "detect": "PlanSpec UI · HE-05 · WHE-05",
        "feedback": "STEP0 UI 门禁 · plan §8",
    },
    "FT-STEP-STOP-UI": {
        "summary": "step-stop 缺 UI 字段对账",
        "detect": "StepChain.check_step_stop_ui_gate · HE-06",
        "feedback": "step-stop-template · DEV-GATES",
    },
    "FT-STEP-STOP-SELF": {
        "summary": "step-stop 缺层界/追踪链自检表",
        "detect": "StepChain.check_step_stop_self_check · WHE-06",
        "feedback": "step-stop-template 自检表 · frontend lane",
    },
    "FT-RUNTIME-EVIDENCE": {
        "summary": "step-stop 缺运行时证据合同",
        "detect": "StepChain.check_step_stop_runtime_evidence · HE-07 · WHE-07",
        "feedback": "step-stop 运行时证据节 · gate step",
    },
    "FT-TEST-FAIL": {
        "summary": "Test 单步/终轮结论非通过或缺落盘",
        "detect": "RegressionChecker · validate_step_test_done · WHE-11",
        "feedback": "TEST-GATES · test-*-regression.md",
    },
    "FT-VERIFY-BLOCK": {
        "summary": "Verify 阻断/需改进被当成通过",
        "detect": "StepChain.check_conclusion · HE-08 · WHE-08",
        "feedback": "VERIFY-GATES · gate verify",
    },
    "FT-CONTRACT-AC": {
        "summary": "AC/OpenAPI 与 plan 不对账",
        "detect": "PlanSpec.check_contracts",
        "feedback": "contracts/acceptance · OpenAPI",
    },
    "FT-BOUNDARY": {
        "summary": "前后端边界或架构锁失败",
        "detect": "architecture_lock · sectors/imports · WEB-00",
        "feedback": "architecture.lock.yaml · 确认结构变更/确认越权",
    },
    "FT-CLAIM-GREEN": {
        "summary": "未过验收盘却宣称通过/可提交",
        "detect": "delivery/activate 未绿 · 口头宣称",
        "feedback": "gate delivery · activate/check · 禁止口头绿",
    },
    "FT-SENSOR-LINT": {
        "summary": "PostToolUse 传感器发现语法/静态问题",
        "detect": "post-edit-sensor · hook.sensor · ruff · eslint",
        "feedback": "强化修复说明书 · scoped check",
    },
    "FT-TAXONOMY": {
        "summary": "税则表自身不完整",
        "detect": "validate_taxonomy_integrity · HE-10 · WHE-10",
        "feedback": "taxonomy.py · FAILURE-TAXONOMY.md",
    },
    "FT-HARNESS-DRIFT": {
        "summary": "文档死链/过期 draft/规则漂移",
        "detect": "harness.gc",
        "feedback": "harness-gc · 删除死引用",
    },
}


@dataclass(frozen=True)
class TaxonomyEntry:
    code: str
    summary: str
    detect: str
    feedback: str


def all_entries() -> list[TaxonomyEntry]:
    return [
        TaxonomyEntry(code=code, summary=m["summary"], detect=m["detect"], feedback=m["feedback"])
        for code, m in sorted(TAXONOMY.items())
    ]


def lookup(code: str) -> TaxonomyEntry | None:
    meta = TAXONOMY.get(code)
    if not meta:
        return None
    return TaxonomyEntry(code=code, **meta)


def classify_from_text(text: str) -> list[str]:
    """从失败日志/Verify 正文启发式归类（可多码）。"""
    hits: list[str] = []
    rules = (
        ("materials.ok", "FT-MATERIALS-MISSING"),
        ("材料准入", "FT-MATERIALS-MISSING"),
        ("plan.ok", "FT-STAMP-CHAIN"),
        ("code.ok", "FT-STAMP-CHAIN"),
        ("test.ok", "FT-STAMP-CHAIN"),
        ("Step 总览", "FT-PLAN-STRUCTURE"),
        ("待实现", "FT-PLAN-UI"),
        ("UI字段对账", "FT-STEP-STOP-UI"),
        ("层界", "FT-STEP-STOP-SELF"),
        ("追踪链", "FT-STEP-STOP-SELF"),
        ("运行时证据", "FT-RUNTIME-EVIDENCE"),
        ("结论：阻断", "FT-VERIFY-BLOCK"),
        ("结论：需改进", "FT-VERIFY-BLOCK"),
        ("contracts/acceptance", "FT-CONTRACT-AC"),
        ("architecture.lock", "FT-BOUNDARY"),
        ("forbidden import", "FT-BOUNDARY"),
        ("确认越权", "FT-BOUNDARY"),
        ("确认结构变更", "FT-BOUNDARY"),
        ("宣称通过", "FT-CLAIM-GREEN"),
        ("claim green", "FT-CLAIM-GREEN"),
        ("ruff", "FT-SENSOR-LINT"),
        ("eslint", "FT-SENSOR-LINT"),
        ("SyntaxError", "FT-SENSOR-LINT"),
        ("py_compile", "FT-SENSOR-LINT"),
        ("死链", "FT-HARNESS-DRIFT"),
        ("harness-gc", "FT-HARNESS-DRIFT"),
    )
    for needle, code in rules:
        if needle.lower() in text.lower() and code not in hits:
            hits.append(code)
    return hits


def format_feedback_stub(codes: list[str], *, evidence: str = "") -> str:
    lines = ["## Harness 回灌（自动草稿）", "", f"税则：{', '.join(codes) or '（未识别）'}", ""]
    for code in codes:
        entry = lookup(code)
        if not entry:
            continue
        lines.append(f"### {code} — {entry.summary}")
        lines.append(f"- 检测面：{entry.detect}")
        lines.append(f"- 建议回灌：{entry.feedback}")
        lines.append("")
    if evidence:
        lines.append("## 证据摘录")
        lines.append("```")
        lines.append(evidence[:2000])
        lines.append("```")
    return "\n".join(lines)


def _taxonomy_md_path(ctx: ProjectContext | None) -> Path:
    if ctx is not None:
        custom = ctx.root / "docs" / "FAILURE-TAXONOMY.md"
        if custom.is_file():
            return custom
        bundled = ctx.aegis_dir / "docs" / "FAILURE-TAXONOMY.md"
        if bundled.is_file():
            return bundled
    return PACKAGE_ROOT / "docs" / "FAILURE-TAXONOMY.md"


def validate_taxonomy_integrity(ctx: ProjectContext | None = None) -> list[str]:
    errors: list[str] = []
    if len(TAXONOMY) < 12:
        errors.append(f"TAXONOMY 条目过少：{len(TAXONOMY)} < 12")
    for code, meta in TAXONOMY.items():
        if not code.startswith("FT-"):
            errors.append(f"{code}: 码须以 FT- 开头")
        for key in ("summary", "detect", "feedback"):
            if len((meta.get(key) or "").strip()) < 4:
                errors.append(f"{code}: 缺 {key} 或过短")
    md = _taxonomy_md_path(ctx)
    if not md.is_file():
        errors.append(f"缺少人类镜像：{md.name}")
    else:
        text = md.read_text(encoding="utf-8")
        for code in TAXONOMY:
            if code not in text:
                errors.append(f"{md.name}: 未登记 {code}")
    return errors

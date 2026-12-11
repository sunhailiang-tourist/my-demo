"""流程 phase 推进 — 人机口令「可以继续」等的机械落盘（不改 stamp 垂直链）。

作用：安全改写 workflow_state.phase，并走 GateStamps.validate_workflow_state_content。
业务关联：usability_navigation · ONE-PERSON-LOOP · fullstack 新人路径。
上游：aegisctl phase · advance · loop.compute_next
下游：workflow_state.md
"""

from __future__ import annotations

import re
from pathlib import Path

from aegis_govern.core.gate.stamps import PHASE_ORDER, GateStamps
from aegis_govern.core.project import ProjectContext

ALLOWED = frozenset(PHASE_ORDER)


def set_phase(ctx: ProjectContext, phase: str) -> int:
    """将 workflow_state.phase 设为目标值；失败打印错误并返回非 0。"""
    target = (phase or "").strip().upper()
    if target not in ALLOWED:
        print(
            f"phase FAILED: unknown {phase!r} — allow {', '.join(PHASE_ORDER)}",
            flush=True,
        )
        return 2

    stamps = GateStamps(ctx)
    # 人口令推进：CAN_CODE 不要求已有 code.ok（code.ok 由 gate start 写入）
    errors: list[str] = []
    if target in ("PLANNING", "CAN_TEST", "CAN_CODE", "DELIVERY"):
        errors.extend(stamps.validate_materials_stamp())
    if target in ("CAN_TEST", "CAN_CODE", "DELIVERY"):
        errors.extend(stamps.validate_plan_stamp())
    if target in ("CAN_CODE", "DELIVERY"):
        errors.extend(stamps.validate_test_stamp())
    if errors:
        print(f"phase FAILED → {target}:", flush=True)
        for e in errors:
            print(f"  {e}", flush=True)
        print(
            f"  tip: {ctx.cli_name} solo · {ctx.cli_name} next · "
            f"补齐 stamp 后再 phase set {target}",
            flush=True,
        )
        return 1

    path = ctx.state_file
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "# Aegis workflow state\n\n```yaml\n"
            f"phase: {target}\nagent: dev\nstep: 1\n"
            "plan: null\ntest_plan: null\nmaterials: null\n```\n",
            encoding="utf-8",
        )
    else:
        text = path.read_text(encoding="utf-8")
        if re.search(r"^phase:\s*", text, re.MULTILINE):
            new_text = re.sub(
                r"^phase:\s*.*$",
                f"phase: {target}",
                text,
                count=1,
                flags=re.MULTILINE,
            )
        elif "```yaml" in text:
            new_text = text.replace("```yaml\n", f"```yaml\nphase: {target}\n", 1)
        else:
            new_text = f"phase: {target}\n" + text
        path.write_text(new_text, encoding="utf-8")

    stamps.invalidate_cache()
    print(f"phase OK → {target} ({ctx.pipeline_relpath}/workflow_state.md)")
    return 0


def show_phase(ctx: ProjectContext) -> int:
    stamps = GateStamps(ctx)
    state = stamps.read_workflow_state()
    print(f"phase: {state.get('phase') or 'STEP0'}")
    print(f"lane:  {ctx.lane}")
    print(f"pipe:  {ctx.pipeline_relpath}")
    print(f"step:  {state.get('step') or '—'}")
    print(f"agent: {state.get('agent') or '—'}")
    return 0

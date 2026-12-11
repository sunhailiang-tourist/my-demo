"""流程推进辅助 — 只调用既有 gate_*，不改 stamp 语义 / 垂直链。

作用：把 compute_next 的机械命令一键执行（人仍可只确认）。
业务关联：REACH-RADIUS R3 · 步步流不变。
上游：loop.compute_next · gate.*
下游：materials/plan/test/start/step 既有实现
"""

from __future__ import annotations

from pathlib import Path

from aegis_govern.core.loop import compute_next
from aegis_govern.core.project import ProjectContext


def advance_message(ctx: ProjectContext) -> str:
    nxt = compute_next(ctx)
    return (
        f"advance preview\n"
        f"  stage:  {nxt.stage}\n"
        f"  human:  {nxt.human}\n"
        f"  run:    {nxt.command}\n"
        f"  why:    {nxt.why}\n"
        f"\nApply: {ctx.cli_name} advance --apply"
        + (" [--na]  # materials 阶段需要" if nxt.stage == "materials" else "")
    )


def advance_apply(
    ctx: ProjectContext,
    *,
    na: bool = False,
    materials: Path | None = None,
    plan: Path | None = None,
    step: int | None = None,
) -> int:
    """执行当前 next 对应的 gate；stamp 规则完全委托既有 gate_*。"""
    from aegis_govern.cli import gate as gate_mod
    from aegis_govern.core.gate.stamps import GateStamps

    nxt = compute_next(ctx)
    stamps = GateStamps(ctx)
    state = stamps.read_workflow_state()
    cur_step = step
    if cur_step is None:
        try:
            cur_step = int(state.get("step") or "1")
        except ValueError:
            cur_step = 1

    if nxt.stage == "materials":
        if not na and materials is None:
            print(
                "advance materials 需要 --na 或 --materials <path>（不自动跳过材料门禁）",
            )
            return 2
        return gate_mod.gate_materials(ctx, materials=materials, na=na, reason="advance")
    if nxt.stage == "phase":
        # command like: aegisctl phase set PLANNING
        parts = nxt.command.split()
        target = "PLANNING"
        if "set" in parts:
            i = parts.index("set")
            if i + 1 < len(parts):
                target = parts[i + 1]
        from aegis_govern.core.phase import set_phase

        return set_phase(ctx, target)
    if nxt.stage == "plan":
        return gate_mod.gate_plan(ctx, plan)
    if nxt.stage == "test":
        return gate_mod.gate_test(ctx)
    if nxt.stage == "start":
        return gate_mod.gate_start(ctx, cur_step)
    if nxt.stage == "step":
        return gate_mod.gate_step(ctx, cur_step)
    if nxt.stage == "delivery":
        return gate_mod.gate_delivery(ctx)
    print(f"advance: unknown stage {nxt.stage}")
    return 2

"""一人高速闭环导航 — 下一步口令/命令（非新机制，读 stamp 真源）。

作用：根据 materials→plan→test→code 与 phase，告诉人「下一句说什么、下一命令跑什么」。
业务关联：可控极速生产 · ONE-PERSON-LOOP · 人机协调。
上游：GateStamps · workflow_state
下游：aegisctl status · aegisctl next · commit-check
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.project import ProjectContext


@dataclass(frozen=True)
class NextStep:
    stage: str
    human: str
    agent: str
    command: str
    why: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def compute_next(ctx: ProjectContext) -> NextStep:
    stamps = GateStamps(ctx)
    status = stamps.stamp_status()
    state = stamps.read_workflow_state()
    cli = ctx.cli_name
    phase = (state.get("phase") or "").strip() or "—"
    step = (state.get("step") or "").strip() or "1"
    agent = (state.get("agent") or "").strip() or "—"

    if not status.get("materials"):
        return NextStep(
            stage="materials",
            human="材料已齐",
            agent="【PM模式启动】或【Dev模式启动】整理材料",
            command=f"{cli} gate materials",
            why="无 materials.ok — 禁止写 plan / 升 PLANNING",
        )

    phase_u = (phase or "STEP0").strip().upper()
    if phase_u == "—" or not phase_u:
        phase_u = "STEP0"

    if not status.get("plan"):
        if phase_u == "STEP0":
            return NextStep(
                stage="phase",
                human="可以继续",
                agent="升 PLANNING 后写 plan（勿手改伪造 stamp）",
                command=f"{cli} phase set PLANNING",
                why="materials.ok 已有，phase 仍为 STEP0 — 须「可以继续」再确认规划",
            )
        return NextStep(
            stage="plan",
            human="确认规划",
            agent="【Dev模式启动】写 plan（AC 可验收）",
            command=f"{cli} gate plan",
            why="无 plan.ok — 禁止写 src 业务码",
        )
    if not status.get("test"):
        if phase_u in ("STEP0", "PLANNING"):
            return NextStep(
                stage="phase",
                human="测试就绪（升 CAN_TEST）",
                agent="【Test模式启动】写 test-plan / failing tests",
                command=f"{cli} phase set CAN_TEST",
                why="plan.ok 已有 — gate test 要求 phase≥CAN_TEST",
            )
        return NextStep(
            stage="test",
            human="（Test 就绪后）",
            agent="【Test模式启动】写 test-plan / failing tests",
            command=f"{cli} gate test",
            why="无 test.ok — 禁止 gate start",
        )
    if not status.get("code"):
        if phase_u not in ("CAN_CODE", "DELIVERY"):
            return NextStep(
                stage="phase",
                human=f"可以开始前升 CAN_CODE（Step {step}）",
                agent="【Dev模式启动】仅本 Step 实现",
                command=f"{cli} phase set CAN_CODE",
                why="test.ok 已有 — gate start 要求 phase=CAN_CODE",
            )
        return NextStep(
            stage="start",
            human=f"可以开始（Step {step}）",
            agent="【Dev模式启动】仅本 Step 实现",
            command=f"{cli} gate start --step {step}",
            why="无 code.ok — 禁止写业务码",
        )

    # code.ok 有效：在实现/验收中
    if phase_u == "DELIVERY":
        return NextStep(
            stage="delivery",
            human="可以提交（须 delivery 绿）",
            agent="【Test·终轮回归】→ Verify",
            command=f"{cli} gate delivery && {cli} commit-check",
            why="终轮：回归 + 注释 + harness 提交门禁",
        )

    return NextStep(
        stage="step",
        human="可以继续（本 Step 验收绿后）",
        agent=(
            f"Dev step-stop → 【Test·Step {step} 验收】→ 【Verify回合】Step {step}"
            if agent != "test"
            else f"【Test·Step {step} 验收】→ 【Verify回合】Step {step}"
        ),
        command=f"{cli} gate step --step {step}",
        why="code.ok 有效：完成 Dev→Test→Verify 后 gate step 作废 code.ok",
    )


def format_next(ctx: ProjectContext, nxt: NextStep | None = None) -> str:
    nxt = nxt or compute_next(ctx)
    stamps = GateStamps(ctx)
    st = stamps.stamp_status()
    state = stamps.read_workflow_state()
    lines = [
        "Aegis ONE-PERSON LOOP — next",
        f"  phase:  {state.get('phase') or '—'}",
        f"  step:   {state.get('step') or '—'}",
        f"  agent:  {state.get('agent') or '—'}",
        f"  stamps: m={st['materials']} p={st['plan']} t={st['test']} c={st['code']}",
        "",
        f"  stage:  {nxt.stage}",
        f"  human:  {nxt.human}",
        f"  agent:  {nxt.agent}",
        f"  run:    {nxt.command}",
        f"  why:    {nxt.why}",
        "",
        f"  tip:    {ctx.cli_name} commit-check  # 提交前：注释+harness+hooks",
    ]
    return "\n".join(lines)


def apply_safe_next(ctx: ProjectContext) -> tuple[int, str]:
    """D1：solo hotfix 下仅自动执行无风险 gate（materials --na）。"""
    from aegis_govern.core.ceremony import load_tier
    from aegis_govern.core.solo import is_solo

    nxt = compute_next(ctx)
    if nxt.stage == "materials" and is_solo(ctx) and load_tier(ctx).value == "hotfix":
        from aegis_govern.cli import gate as gate_mod

        rc = gate_mod.gate_materials(
            ctx, None, na=True, reason="next --apply-safe (solo hotfix)"
        )
        return rc, f"applied: {nxt.command} (materials --na)"
    return (
        2,
        f"apply-safe 仅支持 solo hotfix 的 materials 阶段；当前 stage={nxt.stage} — 请手动: {nxt.command}",
    )


def commit_check_errors(ctx: ProjectContext) -> list[str]:
    """提交前硬门：usability pr + comments changed + harness auto（脚本层）。"""
    errs: list[str] = []
    from aegis_govern.core.usability import enforcement_errors

    errs.extend(enforcement_errors(ctx, stage="pr"))

    from aegis_govern.core.checks.comment_cli import run_check

    try:
        cerr, _, _ = run_check(ctx, "changed")
        errs.extend(cerr[:30])
        if len(cerr) > 30:
            errs.append(f"... +{len(cerr) - 30} more comment violations")
    except Exception as exc:  # noqa: BLE001
        errs.append(f"comments check error: {exc}")

    from aegis_govern.core.harness.runner import run_harness

    try:
        results, _ = run_harness(ctx, tier="auto", skip_pytest=True)
        for r in results:
            if not r.ok:
                errs.append(f"harness:{r.check_id}: {r.detail}")
    except Exception as exc:  # noqa: BLE001
        errs.append(f"harness error: {exc}")

    return errs

"""步步流状态机视图（ASCII）— 驾驶面可视化，不改垂直链语义。"""

from __future__ import annotations

from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.project import ProjectContext

_PHASE_NODES = (
    ("STEP0", "materials"),
    ("PLANNING", "plan"),
    ("CAN_TEST", "test"),
    ("CAN_CODE", "code"),
    ("DELIVERY", "delivery"),
)


def flow_ascii(ctx: ProjectContext) -> str:
    """高亮当前 stamp/phase 的步步流 ASCII。"""
    stamps = GateStamps(ctx)
    st = stamps.stamp_status()
    state = stamps.read_workflow_state()
    phase = (state.get("phase") or "STEP0").upper()
    step = state.get("step") or "1"

    def mark(key: str, label: str) -> str:
        done = bool(st.get(key)) if key in st else False
        # delivery 无 stamp 键
        if key == "delivery":
            done = phase == "DELIVERY"
        token = "●" if done else "○"
        here = ""
        if key == "materials" and not st.get("materials"):
            here = " ←"
        elif key == "plan" and st.get("materials") and not st.get("plan"):
            here = " ←"
        elif key == "test" and st.get("plan") and not st.get("test"):
            here = " ←"
        elif key == "code" and st.get("test") and not st.get("code"):
            here = " ←"
        elif key == "code" and st.get("code") and phase != "DELIVERY":
            here = " ←"
        elif key == "delivery" and phase == "DELIVERY":
            here = " ←"
        return f"{token}{label}{here}"

    chain = " → ".join(
        [
            mark("materials", "materials.ok"),
            mark("plan", "plan.ok"),
            mark("test", "test.ok"),
            mark("code", f"code.ok(s{step})"),
            mark("delivery", "delivery"),
        ]
    )
    return (
        f"flow: {chain}\n"
        f"      phase={phase} · agent={state.get('agent') or '—'} · "
        f"lane={ctx.lane or 'default'}"
    )


def guides_sensors_summary(ctx: ProjectContext) -> tuple[list[str], list[str], float]:
    """返回 (guides, sensors, score) 文本行。"""
    from aegis_govern.core.coherence import assess_coherence

    rep = assess_coherence(ctx)
    guides = [
        f"{c.id}: {'OK' if c.present else 'GAP'} ({c.detail})"
        for c in rep.controls
        if c.direction == "guide"
    ]
    sensors = [
        f"{c.id}: {'OK' if c.present else 'GAP'} ({c.detail})"
        for c in rep.controls
        if c.direction == "sensor"
    ]
    return guides, sensors, float(rep.score)

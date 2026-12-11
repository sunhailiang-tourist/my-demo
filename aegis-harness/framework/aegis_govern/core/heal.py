"""传感器自愈 — 自动重跑 harness/pytest，禁止写 stamp / 升 phase。

作用：验证环失败后一键重跑传感器；步步流垂直链不变。
业务关联：P2 heal · gate step · commit-check。
上游：harness.runner · feedback
下游：aegisctl heal
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from aegis_govern.core.feedback import build_remediation
from aegis_govern.core.harness.runner import run_harness
from aegis_govern.core.project import ProjectContext


@dataclass
class HealResult:
    ok: bool
    actions: list[str] = field(default_factory=list)
    check_ids: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def heal_sensors(
    ctx: ProjectContext,
    *,
    tier: str = "auto",
    skip_pytest: bool = False,
    pytest_k: str | None = None,
) -> HealResult:
    """重跑 profile harness（及可选 pytest）。永不调用 gate stamp 写入。"""
    notes = [
        "heal 只跑传感器（harness/pytest），不写 .gates/*，不升 phase",
        f"stamp 推进仍须人类口令 + {ctx.cli_name} gate *",
    ]
    results, label = run_harness(
        ctx, tier=tier, pytest_k=pytest_k, skip_pytest=skip_pytest
    )
    actions = [f"harness tier={label}"]
    check_ids = [r.check_id for r in results]
    errors = [f"{r.check_id}: {r.detail}" for r in results if not r.ok]
    ok = all(r.ok for r in results) if results else True
    if not ok:
        pack = build_remediation(ctx, stage="heal.sensors", errors=errors, ok=False)
        notes.append(pack.format_text())
    return HealResult(
        ok=ok,
        actions=actions,
        check_ids=check_ids,
        errors=errors,
        notes=notes,
    )

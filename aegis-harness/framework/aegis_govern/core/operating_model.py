"""Operating Model（H9）— who performs vs who decides。

作用：声明非委托人类决策地板；Agent 不得代签投资/合规门。
业务关联：Seichi operating model · EU 人审。
上游：.aegis/operating-model.yaml
下游：CLI · gate · certify
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml

from aegis_govern.core.project import ProjectContext

DEFAULT_NON_DELEGABLE = (
    "investment_gate",
    "compliance_signoff",
    "production_release",
    "halt_resume_regulated",
    "data_retention_change",
)


@dataclass
class OperatingModel:
    performers_default: str = "agent_assist"  # human_drive | agent_assist | agent_execute
    decidors_default: str = "human"
    non_delegable: list[str] = field(default_factory=lambda: list(DEFAULT_NON_DELEGABLE))
    enforce: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def ensure_operating_model(ctx: ProjectContext) -> Path:
    path = ctx.aegis_dir / "operating-model.yaml"
    if path.is_file():
        return path
    body = OperatingModel().to_dict()
    path.write_text(yaml.safe_dump(body, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return path


def load_operating_model(ctx: ProjectContext) -> OperatingModel:
    path = ctx.aegis_dir / "operating-model.yaml"
    if not path.is_file():
        return OperatingModel()
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        return OperatingModel()
    return OperatingModel(
        performers_default=str(data.get("performers_default") or "agent_assist"),
        decidors_default=str(data.get("decidors_default") or "human"),
        non_delegable=[str(x) for x in (data.get("non_delegable") or DEFAULT_NON_DELEGABLE)],
        enforce=bool(data.get("enforce", False)),
    )


def check_decision_authority(ctx: ProjectContext, decision_kind: str, *, actor: str) -> list[str]:
    """actor: human | agent。non_delegable 仅 human 可决。"""
    model = load_operating_model(ctx)
    if not model.enforce:
        return []
    if decision_kind in model.non_delegable and actor != "human":
        return [
            f"operating_model: `{decision_kind}` is non-delegable — human must decide "
            f"(performers={model.performers_default}, decidors={model.decidors_default})"
        ]
    return []

"""Decision Gateway（H7）— 后果 × 信任 → proceed / escalate / abort。

作用：在策略允许之外，做人审升级判决（非二进制 PDP）。
业务关联：EU Art.14 · HITL 产品化 · Venkat Peri AGT 缺口。
上游：trust · reversibility · Action
下游：PolicyEngine · CLI gateway
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
from typing import Any

from aegis_govern.core.project import ProjectContext
from aegis_govern.core.reversibility import Reversibility, classify_path
from aegis_govern.core.trust import load_trust


class GatewayVerdict(str, Enum):
    PROCEED = "proceed"
    ESCALATE = "escalate"
    ABORT = "abort"


@dataclass(frozen=True)
class GatewayDecision:
    verdict: GatewayVerdict
    reason: str
    trust_score: float
    reversibility: str
    consequence: str  # low|medium|high

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["verdict"] = self.verdict.value
        return d


def _consequence(level: Reversibility, *, delete: bool, business: bool) -> str:
    if delete or level == Reversibility.IRREVERSIBLE:
        return "high"
    if business or level == Reversibility.COMPENSABLE:
        return "medium"
    return "low"


def decide_gateway(
    ctx: ProjectContext,
    path: str,
    *,
    delete: bool = False,
    business: bool = False,
    approved: bool = False,
) -> GatewayDecision:
    trust = load_trust(ctx)
    rev = classify_path(ctx, path, delete=delete)
    cons = _consequence(rev.level, delete=delete, business=business)

    if trust.score < 0.2 and cons != "low":
        return GatewayDecision(
            GatewayVerdict.ABORT,
            f"trust_too_low={trust.score:.2f} for consequence={cons}",
            trust.score,
            rev.level.value,
            cons,
        )
    if cons == "high" and not approved:
        return GatewayDecision(
            GatewayVerdict.ESCALATE,
            f"high consequence ({rev.reason}) requires human approval",
            trust.score,
            rev.level.value,
            cons,
        )
    if cons == "medium" and trust.score < trust.min_score_for_business and not approved:
        return GatewayDecision(
            GatewayVerdict.ESCALATE,
            "medium consequence with sub-threshold trust",
            trust.score,
            rev.level.value,
            cons,
        )
    return GatewayDecision(
        GatewayVerdict.PROCEED,
        "within trust×consequence envelope",
        trust.score,
        rev.level.value,
        cons,
    )

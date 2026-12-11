"""Ceremony tiers — 严谨可调，不劝退。

作用：按 hotfix / standard / regulated 开关策略强度。
业务关联：易用性核心 · 金融 regulated 默认。
上游：.aegis/config.yaml ceremony_tier · CLI --tier
下游：Interceptor · certify · Pack
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

import yaml

from aegis_govern.core.perf.cache import invalidate_project, project_memo, read_yaml
from aegis_govern.core.project import ProjectContext


class CeremonyTier(str, Enum):
    HOTFIX = "hotfix"
    STANDARD = "standard"
    REGULATED = "regulated"


@dataclass(frozen=True)
class CeremonyPolicy:
    """某 tier 下的开关（内核最小集；Pack 可叠加）。"""

    tier: CeremonyTier
    allow_materials_na: bool
    require_human_principal: bool
    require_evidence_sign: bool
    require_dual_resume: bool
    require_owasp_redteam_subset: bool
    soft_verify: bool  # hotfix 可放宽 Verify 文案强度（仍要落盘）
    # M6 审批疲劳：低风险自动放行；高风险业务写需 HITL
    auto_allow_low_risk: bool
    require_approval_high_risk: bool


_POLICIES: dict[CeremonyTier, CeremonyPolicy] = {
    CeremonyTier.HOTFIX: CeremonyPolicy(
        tier=CeremonyTier.HOTFIX,
        allow_materials_na=True,
        require_human_principal=False,
        require_evidence_sign=False,
        require_dual_resume=False,
        require_owasp_redteam_subset=False,
        soft_verify=True,
        auto_allow_low_risk=True,
        require_approval_high_risk=False,
    ),
    CeremonyTier.STANDARD: CeremonyPolicy(
        tier=CeremonyTier.STANDARD,
        allow_materials_na=False,
        require_human_principal=False,
        require_evidence_sign=False,
        require_dual_resume=False,
        require_owasp_redteam_subset=False,
        soft_verify=False,
        auto_allow_low_risk=True,
        require_approval_high_risk=False,
    ),
    CeremonyTier.REGULATED: CeremonyPolicy(
        tier=CeremonyTier.REGULATED,
        allow_materials_na=False,
        require_human_principal=True,
        require_evidence_sign=True,
        require_dual_resume=True,
        require_owasp_redteam_subset=True,
        soft_verify=False,
        auto_allow_low_risk=True,
        require_approval_high_risk=True,
    ),
}


def parse_tier(raw: str | None) -> CeremonyTier:
    if not raw:
        return CeremonyTier.STANDARD
    key = str(raw).strip().lower()
    try:
        return CeremonyTier(key)
    except ValueError as exc:
        raise ValueError(
            f"未知 ceremony_tier={raw!r}；允许：hotfix | standard | regulated"
        ) from exc


def policy_for(tier: CeremonyTier) -> CeremonyPolicy:
    return _POLICIES[tier]


def load_tier(ctx: ProjectContext) -> CeremonyTier:
    def _load() -> CeremonyTier:
        if not ctx.config_file.is_file():
            return CeremonyTier.STANDARD
        data = read_yaml(ctx.config_file)
        return parse_tier(data.get("ceremony_tier"))

    return project_memo(ctx, "tier", (), _load)


def load_policy(ctx: ProjectContext) -> CeremonyPolicy:
    def _load() -> CeremonyPolicy:
        base = policy_for(load_tier(ctx))
        fatigue: dict[str, Any] = {}
        try:
            profile_yaml = ctx.profile_dir() / "profile.yaml"
            if profile_yaml.is_file():
                pdata = read_yaml(profile_yaml)
                pf = pdata.get("approval_fatigue") or pdata.get("fatigue") or {}
                if isinstance(pf, dict):
                    fatigue.update(pf)
        except OSError:
            pass
        if ctx.config_file.is_file():
            data = read_yaml(ctx.config_file)
            cf = data.get("approval_fatigue") or data.get("fatigue") or {}
            if isinstance(cf, dict):
                fatigue.update(cf)
        if not fatigue:
            return base
        auto_low = fatigue.get("auto_low_risk")
        hitl_high = fatigue.get("hitl_high_risk")
        if auto_low is None and hitl_high is None:
            return base
        return CeremonyPolicy(
            tier=base.tier,
            allow_materials_na=base.allow_materials_na,
            require_human_principal=base.require_human_principal,
            require_evidence_sign=base.require_evidence_sign,
            require_dual_resume=base.require_dual_resume,
            require_owasp_redteam_subset=base.require_owasp_redteam_subset,
            soft_verify=base.soft_verify,
            auto_allow_low_risk=bool(auto_low) if auto_low is not None else base.auto_allow_low_risk,
            require_approval_high_risk=bool(hitl_high)
            if hitl_high is not None
            else base.require_approval_high_risk,
        )

    return project_memo(ctx, "policy", (), _load)


def set_tier(ctx: ProjectContext, tier: CeremonyTier | str) -> CeremonyTier:
    """写入 config.yaml ceremony_tier（保留其余字段）。"""
    t = tier if isinstance(tier, CeremonyTier) else parse_tier(str(tier))
    data: dict[str, Any] = {}
    if ctx.config_file.is_file():
        data = yaml.safe_load(ctx.config_file.read_text(encoding="utf-8")) or {}
    data["ceremony_tier"] = t.value
    ctx.aegis_dir.mkdir(parents=True, exist_ok=True)
    ctx.config_file.write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    invalidate_project(ctx)
    return t


def describe(tier: CeremonyTier) -> str:
    p = policy_for(tier)
    lines = [
        f"ceremony_tier: {tier.value}",
        f"  allow_materials_na:           {p.allow_materials_na}",
        f"  require_human_principal:      {p.require_human_principal}",
        f"  require_evidence_sign:        {p.require_evidence_sign}",
        f"  require_dual_resume:          {p.require_dual_resume}",
        f"  require_owasp_redteam_subset: {p.require_owasp_redteam_subset}",
        f"  soft_verify:                 {p.soft_verify}",
        f"  auto_allow_low_risk:         {p.auto_allow_low_risk}",
        f"  require_approval_high_risk:  {p.require_approval_high_risk}",
    ]
    return "\n".join(lines)

"""Trust score + delegation enforcement（G6）。

作用：为人机委托打分分档；低信任禁止高后果写；delegation_scope 写入判决。
业务关联：ASI03 · regulated Pack · Decision BOM。
上游：.aegis/config.yaml trust · AEGIS_TRUST_SCORE · AEGIS_DELEGATION_SCOPE
下游：PolicyEngine · identity · decision_bom
"""

from __future__ import annotations

import os
from dataclasses import dataclass

import yaml

from aegis_govern.core.perf.cache import env_trust_key, project_memo, read_yaml
from aegis_govern.core.project import ProjectContext


@dataclass(frozen=True)
class TrustContext:
    score: float  # 0.0–1.0
    tier: str  # high | medium | low
    delegation_scope: str | None
    source: str
    min_score_for_business: float


def _tier(score: float) -> str:
    if score >= 0.8:
        return "high"
    if score >= 0.5:
        return "medium"
    return "low"


def load_trust(ctx: ProjectContext) -> TrustContext:
    def _load() -> TrustContext:
        score = 0.7
        scope = os.environ.get("AEGIS_DELEGATION_SCOPE") or "sdlc-write"
        source = "default"
        min_biz = 0.5

        env_score = os.environ.get("AEGIS_TRUST_SCORE")
        if env_score is not None and str(env_score).strip():
            try:
                score = float(env_score)
                source = "env"
            except ValueError:
                pass

        if ctx.config_file.is_file():
            data = read_yaml(ctx.config_file)
            t = data.get("trust") or {}
            if isinstance(t, dict):
                if t.get("score") is not None and source == "default":
                    score = float(t["score"])
                    source = "config"
                if t.get("delegation_scope"):
                    scope = str(t["delegation_scope"])
                if t.get("min_score_for_business") is not None:
                    min_biz = float(t["min_score_for_business"])

        score = max(0.0, min(1.0, score))
        return TrustContext(
            score=score,
            tier=_tier(score),
            delegation_scope=scope,
            source=source,
            min_score_for_business=min_biz,
        )

    return project_memo(ctx, "trust", env_trust_key(), _load)


def trust_blocks_business(ctx: ProjectContext) -> list[str]:
    """低信任写业务路径时返回错误列表。"""
    t = load_trust(ctx)
    if t.score < t.min_score_for_business:
        return [
            f"trust_score={t.score:.2f} < min={t.min_score_for_business:.2f} "
            f"(tier={t.tier}) — 提高 AEGIS_TRUST_SCORE 或 config.trust.score"
        ]
    return []

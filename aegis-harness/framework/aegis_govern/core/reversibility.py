"""可逆性分级（G5）— reversible / compensable / irreversible。

作用：按路径/动作后果分级；irreversible 默认 HITL。
业务关联：EU Art.14 · fatigue.hitl · Decision BOM。
上游：config.reversibility · path 启发式
下游：PolicyEngine
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import yaml

from aegis_govern.core.project import ProjectContext


class Reversibility(str, Enum):
    REVERSIBLE = "reversible"
    COMPENSABLE = "compensable"
    IRREVERSIBLE = "irreversible"


@dataclass(frozen=True)
class ReversibilityDecision:
    level: Reversibility
    reason: str


_DEFAULT_IRREVERSIBLE_PREFIXES = (
    ".gates/",
    "src/server/db/migrations/",
    "infra/",
    "deploy/",
    ".github/workflows/",
)
_DEFAULT_COMPENSABLE_PREFIXES = (
    "src/",
    "contracts/",
)
_DEFAULT_REVERSIBLE_PREFIXES = (
    "docs/",
    "tests/",
    "_aegis_pipeline/",
    "_web_pipeline/",
    ".aegis/",
)


def classify_path(ctx: ProjectContext, path: str, *, delete: bool = False) -> ReversibilityDecision:
    path = path.replace("\\", "/").lstrip("./")
    if delete:
        return ReversibilityDecision(Reversibility.IRREVERSIBLE, "delete_action")

    irrev: list[str] = list(_DEFAULT_IRREVERSIBLE_PREFIXES)
    comp: list[str] = list(_DEFAULT_COMPENSABLE_PREFIXES)
    rev: list[str] = list(_DEFAULT_REVERSIBLE_PREFIXES)

    if ctx.config_file.is_file():
        data = yaml.safe_load(ctx.config_file.read_text(encoding="utf-8")) or {}
        cfg = data.get("reversibility") or {}
        if isinstance(cfg, dict):
            if cfg.get("irreversible_prefixes"):
                irrev = [str(x) for x in cfg["irreversible_prefixes"]]
            if cfg.get("compensable_prefixes"):
                comp = [str(x) for x in cfg["compensable_prefixes"]]
            if cfg.get("reversible_prefixes"):
                rev = [str(x) for x in cfg["reversible_prefixes"]]

    pipe = f"{ctx.pipeline_relpath}/"
    if path.startswith(f"{pipe}.gates/") or path.endswith(".ok") and ".gates" in path:
        return ReversibilityDecision(Reversibility.IRREVERSIBLE, "stamp_path")

    for p in irrev:
        if path.startswith(p) or f"/{p}" in f"/{path}":
            return ReversibilityDecision(Reversibility.IRREVERSIBLE, f"prefix:{p}")
    for p in rev:
        if path.startswith(p):
            return ReversibilityDecision(Reversibility.REVERSIBLE, f"prefix:{p}")
    for p in comp:
        if path.startswith(p):
            return ReversibilityDecision(Reversibility.COMPENSABLE, f"prefix:{p}")

    # business extensions default compensable
    if any(path.endswith(ext) for ext in ctx.path_policy.business_extensions):
        if any(path.startswith(bp) for bp in ctx.path_policy.business_prefixes):
            return ReversibilityDecision(Reversibility.COMPENSABLE, "business_path")

    return ReversibilityDecision(Reversibility.REVERSIBLE, "default")

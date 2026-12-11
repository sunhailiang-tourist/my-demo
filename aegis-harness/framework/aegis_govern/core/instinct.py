"""失败→约束 Instinct 环（H8）· **experimental**。

作用：从 FT 码 / PDR deny 模式起草 managed-hook 与红线补丁。
业务关联：Hashimoto steering · SCALE Cortex · Fowler feedback→guide。
上游：taxonomy · PDRStore · managed-hooks
下游：aegisctl instinct evolve · drafts/
状态：实验面（见 capability.EXPERIMENTAL）；不纳入 certify 硬化门禁。
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from aegis_govern.core.interceptor.pdr import PDRStore
from aegis_govern.core.project import ProjectContext
from aegis_govern.core.taxonomy import TAXONOMY


@dataclass
class Instinct:
    id: str
    ft_code: str | None
    confidence: float
    guide_draft: str
    sensor_draft: str
    source: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class InstinctReport:
    instincts: list[Instinct] = field(default_factory=list)
    path: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"instincts": [i.to_dict() for i in self.instincts], "path": self.path}


def evolve_instincts(ctx: ProjectContext, *, min_denies: int = 2) -> InstinctReport:
    store = PDRStore(ctx)
    pdrs = store.latest(100)
    deny_by_policy: dict[str, int] = {}
    ft_hits: dict[str, int] = {}
    for p in pdrs:
        if p.verdict != "deny":
            continue
        deny_by_policy[p.policy_id] = deny_by_policy.get(p.policy_id, 0) + 1
        for ft in p.ft_codes or []:
            ft_hits[ft] = ft_hits.get(ft, 0) + 1

    instincts: list[Instinct] = []
    for policy_id, n in sorted(deny_by_policy.items(), key=lambda x: -x[1]):
        if n < min_denies:
            continue
        conf = min(0.9, 0.3 + 0.1 * n)
        instincts.append(
            Instinct(
                id=f"pol-{policy_id.replace('.', '-')}",
                ft_code=None,
                confidence=round(conf, 2),
                guide_draft=f"Avoid actions that trigger policy `{policy_id}` (seen {n} denies).",
                sensor_draft=f"CI assert: PolicyEngine deny rate for {policy_id} monitored.",
                source="pdr_deny_cluster",
            )
        )
    for ft, n in sorted(ft_hits.items(), key=lambda x: -x[1]):
        if n < min_denies:
            continue
        meta = TAXONOMY.get(ft) or {}
        name = meta.get("summary") or ft
        conf = min(0.9, 0.35 + 0.1 * n)
        instincts.append(
            Instinct(
                id=f"ft-{ft.lower()}",
                ft_code=ft,
                confidence=round(conf, 2),
                guide_draft=f"Hard guide for {ft} ({name}): do not repeat the failure mode.",
                sensor_draft=f"Red-team / guardian must keep covering {ft}.",
                source="ft_cluster",
            )
        )

    out_dir = ctx.aegis_dir / "instincts"
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = out_dir / f"instincts-{stamp}.yaml"
    payload = {
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "instincts": [i.to_dict() for i in instincts],
    }
    path.write_text(yaml.safe_dump(payload, allow_unicode=True, sort_keys=False), encoding="utf-8")
    (out_dir / "latest.yaml").write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    # also machine json
    (out_dir / "latest.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return InstinctReport(instincts=instincts, path=str(path))

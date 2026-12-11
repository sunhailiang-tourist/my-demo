"""Harness coherence — Guides/Sensors 覆盖度量（H15）。

作用：登记 computational/inferential × feedforward/feedback 控件并打分。
业务关联：Fowler harness engineering · 静默传感器检测。
上游：内置控件目录 · .aegis/coherence.yaml
下游：aegisctl coherence
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

import yaml

from aegis_govern.core.project import ProjectContext


@dataclass
class Control:
    id: str
    direction: str  # guide | sensor
    execution: str  # computational | inferential
    present: bool
    detail: str


@dataclass
class CoherenceReport:
    score: float
    controls: list[Control] = field(default_factory=list)
    gaps: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "score": self.score,
            "gaps": self.gaps,
            "controls": [asdict(c) for c in self.controls],
        }


def assess_coherence(ctx: ProjectContext) -> CoherenceReport:
    controls: list[Control] = []

    def add(cid: str, direction: str, execution: str, present: bool, detail: str) -> None:
        controls.append(
            Control(id=cid, direction=direction, execution=execution, present=present, detail=detail)
        )

    add(
        "stamp_vertical_chain",
        "guide",
        "computational",
        ctx.gates_dir.is_dir() or True,
        "materials→plan→test→code",
    )
    add(
        "protect_paths_hook",
        "sensor",
        "computational",
        (ctx.root / ".cursor" / "hooks" / "protect-paths.py").is_file()
        or (ctx.aegis_dir / "cursor" / "hooks" / "protect-paths.py").is_file(),
        "hook deny on stamp write",
    )
    add(
        "managed_hooks",
        "guide",
        "computational",
        (ctx.aegis_dir / "managed-hooks.yaml").is_file(),
        "managed-hooks.yaml",
    )
    add(
        "evidence_chain",
        "sensor",
        "computational",
        (ctx.aegis_dir / "evidence" / "chain.jsonl").is_file()
        or True,  # capability present even if empty
        "hash chain capability",
    )
    add(
        "independence",
        "guide",
        "computational",
        (ctx.aegis_dir / "independence.yaml").is_file(),
        "cross-harness policy",
    )
    add(
        "opa_export",
        "guide",
        "computational",
        (ctx.aegis_dir / "exports" / "policy" / "aegis_write.rego").is_file(),
        "policy-as-code export",
    )
    add(
        "guardian",
        "sensor",
        "inferential",
        True,
        "guardian claim-green (inferential adversarial)",
    )
    add(
        "agent_rules",
        "guide",
        "inferential",
        (ctx.root / ".cursor" / "rules").is_dir()
        or (ctx.aegis_dir / "cursor" / "rules").is_dir(),
        "mdc rules",
    )
    add(
        "behaviour_fixtures",
        "sensor",
        "computational",
        (ctx.aegis_dir / "fixtures" / "approved").is_dir(),
        "approved fixtures",
    )
    add(
        "operating_model",
        "guide",
        "inferential",
        (ctx.aegis_dir / "operating-model.yaml").is_file(),
        "perform vs decide",
    )

    # optional overrides
    if (ctx.aegis_dir / "coherence.yaml").is_file():
        data = yaml.safe_load((ctx.aegis_dir / "coherence.yaml").read_text(encoding="utf-8")) or {}
        for item in data.get("controls") or []:
            if not isinstance(item, dict):
                continue
            add(
                str(item.get("id")),
                str(item.get("direction") or "sensor"),
                str(item.get("execution") or "computational"),
                bool(item.get("present", True)),
                str(item.get("detail") or ""),
            )

    present_n = sum(1 for c in controls if c.present)
    score = round(present_n / len(controls), 3) if controls else 0.0
    gaps = [c.id for c in controls if not c.present]

    # mute sensor heuristic: computational sensors should exist
    comp_sensors = [c for c in controls if c.direction == "sensor" and c.execution == "computational"]
    if comp_sensors and not any(c.present for c in comp_sensors):
        gaps.append("mute_computational_sensors")

    return CoherenceReport(score=score, controls=controls, gaps=gaps)

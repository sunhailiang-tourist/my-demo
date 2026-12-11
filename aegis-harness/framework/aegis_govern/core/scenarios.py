"""产品场景 — hotfix-solo / pr-team / regulated-delivery（v0.5）。

不改 stamp 语义：仅映射 ceremony + pack + 常用 enforce 默认。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Scenario:
    id: str
    title: str
    ceremony_tier: str
    pack: str | None
    mode: str | None
    summary: str
    commands: tuple[str, ...]


SCENARIOS: dict[str, Scenario] = {
    "hotfix-solo": Scenario(
        id="hotfix-solo",
        title="Hotfix Solo",
        ceremony_tier="hotfix",
        pack="solo",
        mode="solo",
        summary="一人极速：材料可 NA · 默认 hookd · next 自动安全步",
        commands=(
            "aegisctl new my-app",
            "aegisctl ready",
            "aegisctl solo",
            "aegisctl next",
            "aegisctl go",
            "aegisctl check",
        ),
    ),
    "pr-team": Scenario(
        id="pr-team",
        title="PR Team",
        ceremony_tier="standard",
        pack=None,
        mode=None,
        summary="团队 PR：architecture_lock + pr_diff + commit-check",
        commands=(
            "aegisctl init --profile fullstack --tier standard --strict .",
            "aegisctl ready",
            "aegisctl next",
            "aegisctl gate pr",
            "aegisctl check",
        ),
    ),
    "regulated-delivery": Scenario(
        id="regulated-delivery",
        title="Regulated Delivery",
        ceremony_tier="regulated",
        pack="finance",
        mode=None,
        summary="强合规交付：finance Pack final_defaults + certify gold",
        commands=(
            "aegisctl init --tier regulated --strict .",
            "aegisctl pack apply finance",
            "aegisctl ready",
            "aegisctl gate red-team --ci-subset",
            "aegisctl certify --level gold",
            "aegisctl audit pilot",
        ),
    ),
}


def list_scenarios() -> list[Scenario]:
    return list(SCENARIOS.values())


def get_scenario(scenario_id: str) -> Scenario | None:
    return SCENARIOS.get(scenario_id.strip().lower())


def scenario_to_dict(s: Scenario) -> dict[str, Any]:
    return {
        "id": s.id,
        "title": s.title,
        "ceremony_tier": s.ceremony_tier,
        "pack": s.pack,
        "mode": s.mode,
        "summary": s.summary,
        "commands": list(s.commands),
    }

"""验证/门禁失败回灌包 — 给宿主 Agent 的结构化修复提示（不改 stamp 语义）。

作用：把 gate/harness/deny 失败变成可复制的 next 动作 + 证据路径。
业务关联：步步流 · ONE-PERSON-LOOP · P1 验证环闭环。
上游：gate CLI · PolicyEngine Decision · harness
下游：stdout · solo cockpit · Console API
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from aegis_govern.core.loop import compute_next
from aegis_govern.core.project import ProjectContext


@dataclass
class RemediationPack:
    ok: bool
    stage: str
    errors: list[str] = field(default_factory=list)
    ft_codes: list[str] = field(default_factory=list)
    human_phrase: str = ""
    command: str = ""
    evidence_hints: list[str] = field(default_factory=list)
    agent_brief: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def format_text(self) -> str:
        lines = [
            f"Aegis remediation [{self.stage}] — {'OK' if self.ok else 'FAIL'}",
        ]
        if self.errors:
            lines.append("errors:")
            lines.extend(f"  - {e}" for e in self.errors[:12])
        if self.ft_codes:
            lines.append(f"ft: {', '.join(self.ft_codes)}")
        if self.human_phrase:
            lines.append(f"口令: 「{self.human_phrase}」")
        if self.command:
            lines.append(f"命令: {self.command}")
        if self.evidence_hints:
            lines.append("证据/路径:")
            lines.extend(f"  - {h}" for h in self.evidence_hints)
        if self.agent_brief:
            lines.append(f"Agent: {self.agent_brief}")
        return "\n".join(lines)


def build_remediation(
    ctx: ProjectContext,
    *,
    stage: str,
    errors: list[str] | None = None,
    ft_codes: list[str] | None = None,
    ok: bool | None = None,
) -> RemediationPack:
    errs = list(errors or [])
    nxt = compute_next(ctx)
    pipeline = ctx.pipeline_relpath
    step = nxt.command
    evidence = [
        f"{pipeline}/.gates/",
        f"{pipeline}/workflow_state.md",
        f".aegis/evidence/pdr.jsonl",
        f"{ctx.cli_name} next · {ctx.cli_name} solo · {ctx.cli_name} doctor",
    ]
    if "step" in stage:
        evidence.insert(
            0,
            f"{pipeline}/**/step-stop-* · test-*-regression.md · verify-*.md",
        )
    return RemediationPack(
        ok=bool(ok if ok is not None else not errs),
        stage=stage,
        errors=errs,
        ft_codes=list(ft_codes or (["FT-STAMP-CHAIN"] if errs else [])),
        human_phrase=nxt.human,
        command=nxt.command if errs else step,
        evidence_hints=evidence,
        agent_brief=nxt.agent,
    )


def print_remediation(ctx: ProjectContext, *, stage: str, errors: list[str]) -> None:
    if not errors:
        return
    pack = build_remediation(ctx, stage=stage, errors=errors, ok=False)
    print(pack.format_text())

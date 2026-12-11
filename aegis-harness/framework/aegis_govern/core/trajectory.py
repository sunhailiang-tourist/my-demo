"""失败轨迹包 — Harness is the Dataset（不改 stamp 语义）。

作用：从 PDR + evidence + workflow 导出可复现失败轨迹，供评测/回灌宿主。
业务关联：P2 轨迹资产 · audit · solo。
上游：PDRStore · EvidenceChain · GateStamps
下游：aegisctl trajectory export · .aegis/exports/trajectories/
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.interceptor.pdr import PDRStore
from aegis_govern.core.pipeline.evidence import EvidenceChain
from aegis_govern.core.project import ProjectContext


@dataclass
class TrajectoryEvent:
    kind: str
    ts: str
    detail: dict[str, Any] = field(default_factory=dict)


@dataclass
class TrajectoryPack:
    schema: str
    exported_at: str
    root: str
    session_id: str | None
    stamps: dict[str, bool]
    phase: str
    events: list[TrajectoryEvent]
    denies: list[dict[str, Any]]
    evidence_tail: list[dict[str, Any]]
    reproduce: list[str]

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        return d


def build_trajectory(
    ctx: ProjectContext,
    *,
    limit_pdr: int = 50,
    limit_evidence: int = 30,
    denies_only: bool = False,
) -> TrajectoryPack:
    stamps = GateStamps(ctx)
    state = stamps.read_workflow_state()
    store = PDRStore(ctx)
    pdrs = store.latest(limit_pdr)
    if denies_only:
        pdrs = [p for p in pdrs if p.verdict == "deny"]

    denies = [
        {
            "id": p.id,
            "ts": p.ts,
            "policy_id": p.policy_id,
            "reason": p.reason,
            "path": p.path,
            "ft_codes": list(p.ft_codes or []),
            "next_hint": p.next_hint,
        }
        for p in pdrs
        if p.verdict == "deny"
    ]

    events: list[TrajectoryEvent] = []
    for p in reversed(pdrs):
        events.append(
            TrajectoryEvent(
                kind=f"pdr.{p.verdict}",
                ts=p.ts or "",
                detail={
                    "id": p.id,
                    "policy_id": p.policy_id,
                    "reason": p.reason,
                    "path": p.path,
                    "action_type": p.action_type,
                    "ft_codes": list(p.ft_codes or []),
                },
            )
        )

    evidence_tail: list[dict[str, Any]] = []
    chain = EvidenceChain(ctx)
    try:
        entries = chain._read_entries()[-limit_evidence:]
        for e in entries:
            evidence_tail.append(
                {
                    "kind": e.kind,
                    "relpath": e.relpath,
                    "hash": e.hash,
                    "ts": e.ts,
                }
            )
            events.append(
                TrajectoryEvent(
                    kind="evidence",
                    ts=str(e.ts or ""),
                    detail={"kind": e.kind, "relpath": e.relpath},
                )
            )
    except Exception:  # noqa: BLE001
        pass

    events.sort(key=lambda x: x.ts or "")
    sid = None
    try:
        from aegis_govern.core.pipeline.session import current_session_id

        sid = current_session_id(ctx)
    except Exception:  # noqa: BLE001
        pass

    cli = ctx.cli_name
    return TrajectoryPack(
        schema="aegis.trajectory.v1",
        exported_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        root=str(ctx.root),
        session_id=sid,
        stamps=stamps.stamp_status(),
        phase=str(state.get("phase") or ""),
        events=events,
        denies=denies,
        evidence_tail=evidence_tail,
        reproduce=[
            f"{cli} trajectory export",
            f"{cli} audit reconstruct",
            f"{cli} next",
            f"{cli} solo",
        ],
    )


def export_trajectory(
    ctx: ProjectContext,
    *,
    out: Path | None = None,
    denies_only: bool = False,
) -> Path:
    pack = build_trajectory(ctx, denies_only=denies_only)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest = out or (ctx.aegis_dir / "exports" / "trajectories" / f"traj-{ts}.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(
        json.dumps(pack.to_dict(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    md = dest.with_suffix(".md")
    lines = [
        f"# Trajectory `{dest.name}`",
        "",
        f"- schema: `{pack.schema}`",
        f"- phase: `{pack.phase}`",
        f"- stamps: {pack.stamps}",
        f"- events: {len(pack.events)}",
        f"- denies: {len(pack.denies)}",
        "",
        "## Denies",
        "",
    ]
    for d in pack.denies[:20]:
        lines.append(f"- `{d.get('policy_id')}` — {d.get('reason')}")
    lines.extend(["", "## Reproduce", ""])
    lines.extend(f"- `{c}`" for c in pack.reproduce)
    lines.append("")
    md.write_text("\n".join(lines), encoding="utf-8")
    return dest

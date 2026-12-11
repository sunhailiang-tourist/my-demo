"""Audit Reconstruction — 按 session 重建时间线（Art.12 子集）。

作用：给 session_id，输出谁授权、写了什么、依据哪次判决、人审覆盖。
业务关联：audit reconstruct · certify platinum · 监管 15 分钟取证。
上游：PDR · Evidence · halt.json · session.json
下游：CLI · audit bundle timeline.json
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from aegis_govern.core.pipeline.session import session_file
from aegis_govern.core.project import ProjectContext


@dataclass
class TimelineEvent:
    ts: str
    source: str  # pdr | evidence | halt | session
    kind: str
    summary: str
    session_id: str | None = None
    human_principal: str | None = None
    agent_id: str | None = None
    path: str | None = None
    verdict: str | None = None
    plan_ref: str | None = None
    ac_ref: str | None = None
    override_kind: str | None = None
    ref_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass
class ReconstructReport:
    session_id: str
    ok: bool
    event_count: int
    pdr_count: int
    evidence_count: int
    override_count: int
    started_at: str | None
    ended_at: str | None
    events: list[TimelineEvent] = field(default_factory=list)
    gaps: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "ok": self.ok,
            "event_count": self.event_count,
            "pdr_count": self.pdr_count,
            "evidence_count": self.evidence_count,
            "override_count": self.override_count,
            "started_at": self.started_at,
            "ended_at": self.ended_at,
            "gaps": self.gaps,
            "events": [e.to_dict() for e in self.events],
        }

    def to_markdown(self) -> str:
        lines = [
            f"# Audit Reconstruct — `{self.session_id}`",
            "",
            f"- status: `{'OK' if self.ok else 'GAPS'}`",
            f"- events: {self.event_count} (pdr={self.pdr_count}, evidence={self.evidence_count}, overrides={self.override_count})",
            f"- window: `{self.started_at or '—'}` → `{self.ended_at or '—'}`",
            "",
            "## Timeline",
            "",
        ]
        for ev in self.events:
            bits = [f"`{ev.ts}`", f"**{ev.source}/{ev.kind}**", ev.summary]
            if ev.verdict:
                bits.append(f"verdict={ev.verdict}")
            if ev.path:
                bits.append(f"path=`{ev.path}`")
            if ev.override_kind:
                bits.append(f"override={ev.override_kind}")
            lines.append("- " + " · ".join(bits))
        if self.gaps:
            lines.extend(["", "## Gaps", ""])
            for g in self.gaps:
                lines.append(f"- {g}")
        lines.append("")
        return "\n".join(lines)


def _parse_ts(ts: str) -> datetime | None:
    if not ts:
        return None
    raw = ts.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        return None


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    out: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def reconstruct(
    ctx: ProjectContext,
    session_id: str,
    *,
    include_unscoped: bool = False,
) -> ReconstructReport:
    """按 session_id 拼时间线；缺失关键字段记入 gaps。"""
    events: list[TimelineEvent] = []
    gaps: list[str] = []
    pdr_n = 0
    ev_n = 0
    ov_n = 0

    evidence_dir = ctx.aegis_dir / "evidence"
    pdr_rows = _load_jsonl(evidence_dir / "pdr.jsonl")
    chain_rows = _load_jsonl(evidence_dir / "chain.jsonl")

    for row in pdr_rows:
        sid = row.get("session_id")
        if sid != session_id and not (include_unscoped and not sid):
            continue
        pdr_n += 1
        if not row.get("human_principal"):
            gaps.append(f"pdr {row.get('id')}: missing human_principal")
        if not row.get("ts"):
            gaps.append(f"pdr {row.get('id')}: missing ts")
        events.append(
            TimelineEvent(
                ts=str(row.get("ts") or ""),
                source="pdr",
                kind=str(row.get("action_type") or "decision"),
                summary=str(row.get("reason") or row.get("policy_id") or "pdr"),
                session_id=str(sid) if sid else None,
                human_principal=row.get("human_principal"),
                agent_id=row.get("agent_id"),
                path=row.get("path"),
                verdict=row.get("verdict"),
                plan_ref=row.get("plan_ref"),
                ac_ref=row.get("ac_ref"),
                override_kind=row.get("override_kind"),
                ref_id=row.get("id"),
            )
        )

    for row in chain_rows:
        meta = row.get("meta") or {}
        if not isinstance(meta, dict):
            meta = {}
        sid = meta.get("session_id")
        if sid != session_id and not (include_unscoped and not sid):
            continue
        ev_n += 1
        kind = str(row.get("kind") or "evidence")
        override = meta.get("override_kind")
        if override or kind == "human_override":
            ov_n += 1
        events.append(
            TimelineEvent(
                ts=str(row.get("ts") or ""),
                source="evidence",
                kind=kind,
                summary=str(meta.get("note") or row.get("relpath") or kind),
                session_id=str(sid) if sid else None,
                human_principal=meta.get("human_principal"),
                agent_id=meta.get("agent_id"),
                path=str(row.get("relpath") or "") or None,
                verdict=meta.get("verdict"),
                plan_ref=meta.get("plan_ref"),
                ac_ref=meta.get("ac_ref"),
                override_kind=str(override) if override else None,
                ref_id=str(row.get("seq")),
            )
        )

    halt_path = ctx.aegis_dir / "halt.json"
    if halt_path.is_file():
        try:
            halt = json.loads(halt_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            halt = {}
        # halt 文件本身无 session；若本会话有 halt/resume evidence 已覆盖；仅作补充
        if halt.get("active") and not any(e.override_kind == "halt" for e in events):
            gaps.append("halt.json active but no human_override halt event in session")

    sf = session_file(ctx)
    if sf.is_file():
        try:
            sess = json.loads(sf.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            sess = {}
        if sess.get("session_id") == session_id:
            events.append(
                TimelineEvent(
                    ts=str(sess.get("started_at") or ""),
                    source="session",
                    kind="session_start",
                    summary="audit session started",
                    session_id=session_id,
                    human_principal=sess.get("human_principal"),
                    agent_id=sess.get("agent_id"),
                )
            )

    events.sort(key=lambda e: (_parse_ts(e.ts) or datetime.min, e.source, e.kind))

    if pdr_n == 0 and ev_n == 0:
        gaps.append(f"no PDR or evidence for session {session_id}")

    started = events[0].ts if events else None
    ended = events[-1].ts if events else None
    # Art.12 子集自检：有事件且能归因（至少一条带 human 或 override）
    attributable = any(e.human_principal or e.override_kind for e in events)
    if events and not attributable:
        gaps.append("timeline has events but none attributable to human/override")

    ok = len(gaps) == 0 and len(events) > 0
    return ReconstructReport(
        session_id=session_id,
        ok=ok,
        event_count=len(events),
        pdr_count=pdr_n,
        evidence_count=ev_n,
        override_count=ov_n,
        started_at=started,
        ended_at=ended,
        events=events,
        gaps=gaps,
    )


def write_reconstruct_artifact(ctx: ProjectContext, report: ReconstructReport) -> Path:
    out_dir = ctx.aegis_dir / "exports" / "reconstruct"
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / f"{report.session_id}.json"
    md_path = out_dir / f"{report.session_id}.md"
    json_path.write_text(
        json.dumps(report.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    md_path.write_text(report.to_markdown(), encoding="utf-8")
    return json_path

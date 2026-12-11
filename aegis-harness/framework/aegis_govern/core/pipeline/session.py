"""Audit Session — 审计会话贯穿 PDR / Evidence / Override。

作用：保证每次研发活动有稳定 session_id（EU AI Act Art.12 重建入口）。
业务关联：audit reconstruct · certify platinum · 监管取证。
上游：AEGIS_SESSION · Cursor session · 本地 .aegis/session.json
下游：identity · evidence · pdr · reconstruct
"""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from aegis_govern.core.project import ProjectContext


@dataclass(frozen=True)
class AuditSession:
    """一次可重建审计会话。"""

    session_id: str
    started_at: str
    human_principal: str | None
    agent_id: str | None
    lane: str
    source: str  # env | persisted | generated


def session_file(ctx: ProjectContext) -> Path:
    return ctx.aegis_dir / "session.json"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _env_session() -> str | None:
    for name in ("AEGIS_SESSION", "CURSOR_SESSION_ID"):
        raw = os.environ.get(name)
        if raw is not None and str(raw).strip():
            return str(raw).strip()
    return None


def _read_persisted(ctx: ProjectContext) -> AuditSession | None:
    path = session_file(ctx)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    sid = str(data.get("session_id") or "").strip()
    if not sid:
        return None
    return AuditSession(
        session_id=sid,
        started_at=str(data.get("started_at") or ""),
        human_principal=data.get("human_principal"),
        agent_id=data.get("agent_id"),
        lane=str(data.get("lane") or ctx.lane),
        source="persisted",
    )


def _persist(ctx: ProjectContext, session: AuditSession) -> None:
    ctx.aegis_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "session_id": session.session_id,
        "started_at": session.started_at,
        "human_principal": session.human_principal,
        "agent_id": session.agent_id,
        "lane": session.lane,
        "updated_at": _now(),
    }
    session_file(ctx).write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def ensure_session(ctx: ProjectContext) -> AuditSession:
    """返回当前会话：优先环境变量 → 本地持久化 → 新生成。"""
    env_sid = _env_session()
    if env_sid:
        human = os.environ.get("AEGIS_HUMAN") or os.environ.get("USER")
        agent = os.environ.get("AEGIS_AGENT") or "agent"
        session = AuditSession(
            session_id=env_sid,
            started_at=_now(),
            human_principal=human,
            agent_id=agent,
            lane=ctx.lane,
            source="env",
        )
        # keep local mirror for reconstruct when env disappears mid-session
        existing = _read_persisted(ctx)
        if not existing or existing.session_id != env_sid:
            _persist(ctx, session)
        return session

    existing = _read_persisted(ctx)
    if existing:
        return existing

    human = os.environ.get("AEGIS_HUMAN") or os.environ.get("USER")
    agent = os.environ.get("AEGIS_AGENT") or "agent"
    session = AuditSession(
        session_id=uuid.uuid4().hex,
        started_at=_now(),
        human_principal=human,
        agent_id=agent,
        lane=ctx.lane,
        source="generated",
    )
    _persist(ctx, session)
    return session


def current_session_id(ctx: ProjectContext) -> str:
    return ensure_session(ctx).session_id


def rotate_session(ctx: ProjectContext) -> AuditSession:
    """显式开启新会话（例如新功能开工）。"""
    human = os.environ.get("AEGIS_HUMAN") or os.environ.get("USER")
    agent = os.environ.get("AEGIS_AGENT") or "agent"
    session = AuditSession(
        session_id=uuid.uuid4().hex,
        started_at=_now(),
        human_principal=human,
        agent_id=agent,
        lane=ctx.lane,
        source="generated",
    )
    _persist(ctx, session)
    return session

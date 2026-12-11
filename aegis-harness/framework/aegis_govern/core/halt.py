"""Kill Switch / Break-glass — 紧急停写。

作用：全局（或按 lane）冻结业务写路径；resume 可配置令牌。
业务关联：EU AI Act Art.14 可中断；事故响应。
上游：aegisctl halt|resume
下游：Interceptor Engine · PDR
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from aegis_govern.core.ceremony import load_policy
from aegis_govern.core.project import ProjectContext


@dataclass(frozen=True)
class HaltState:
    active: bool
    reason: str
    ts: str
    lane: str | None
    token_hash: str | None
    by: str | None


def halt_file(ctx: ProjectContext) -> Path:
    return ctx.aegis_dir / "halt.json"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def read_halt(ctx: ProjectContext) -> HaltState | None:
    path = halt_file(ctx)
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return HaltState(
        active=bool(data.get("active")),
        reason=str(data.get("reason") or ""),
        ts=str(data.get("ts") or ""),
        lane=data.get("lane"),
        token_hash=data.get("token_hash"),
        by=data.get("by"),
    )


def is_halted(ctx: ProjectContext, *, lane: str | None = None) -> bool:
    state = read_halt(ctx)
    if not state or not state.active:
        return False
    active_lane = lane or ctx.lane
    if state.lane in (None, "*", ""):
        return True
    return state.lane == active_lane


def activate_halt(
    ctx: ProjectContext,
    *,
    reason: str,
    lane: str | None = None,
    by: str | None = None,
) -> tuple[HaltState, str]:
    """激活 halt；返回 (state, plaintext_resume_token) — token 仅此次打印。"""
    token = secrets.token_urlsafe(16)
    state = {
        "active": True,
        "reason": reason or "unspecified",
        "ts": _now(),
        "lane": lane or "*",
        "token_hash": _hash_token(token),
        "by": by or os.environ.get("AEGIS_HUMAN") or os.environ.get("USER"),
    }
    ctx.aegis_dir.mkdir(parents=True, exist_ok=True)
    halt_file(ctx).write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return read_halt(ctx) or HaltState(True, reason, state["ts"], state["lane"], state["token_hash"], state["by"]), token


def resume_halt(ctx: ProjectContext, *, token: str, second_token: str | None = None) -> list[str]:
    """解除 halt。regulated 要求 dual token（环境 AEGIS_RESUME_SECOND 或参数）。"""
    errors: list[str] = []
    state = read_halt(ctx)
    if not state or not state.active:
        return ["当前未处于 halt"]
    if not state.token_hash or _hash_token(token) != state.token_hash:
        return ["resume token 无效"]

    policy = load_policy(ctx)
    if policy.require_dual_resume:
        second = second_token or os.environ.get("AEGIS_RESUME_SECOND")
        expected = os.environ.get("AEGIS_BREAK_GLASS_SECOND")
        if not second or not expected or second != expected:
            errors.append(
                "regulated 要求双人 resume：设置 AEGIS_BREAK_GLASS_SECOND 与 --second-token / AEGIS_RESUME_SECOND"
            )
            return errors

    path = halt_file(ctx)
    cleared = {
        "active": False,
        "reason": state.reason,
        "ts": _now(),
        "lane": state.lane,
        "token_hash": None,
        "by": state.by,
        "resumed_at": _now(),
    }
    path.write_text(json.dumps(cleared, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return []

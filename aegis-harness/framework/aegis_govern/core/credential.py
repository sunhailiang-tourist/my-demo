"""短时委托凭证（H6）— TTL agent credential。

作用：为 Agent 签发带过期时间的 HMAC 凭证；过期 fail-closed。
业务关联：ASI03 · AGT short-lived scoped credentials。
上游：AEGIS_AGENT_CRED · aegisctl identity issue
下游：PolicyEngine · identity
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from aegis_govern.core.pipeline.signing import load_or_create_key
from aegis_govern.core.project import ProjectContext


@dataclass(frozen=True)
class AgentCredential:
    agent_id: str
    scope: str
    exp: int  # unix ts
    issued_at: int
    token: str

    @property
    def expired(self) -> bool:
        return int(time.time()) >= self.exp

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "scope": self.scope,
            "exp": self.exp,
            "issued_at": self.issued_at,
            "token": self.token,
            "expired": self.expired,
        }


def _sign(key: bytes, agent_id: str, scope: str, exp: int, issued_at: int) -> str:
    payload = f"{agent_id}|{scope}|{exp}|{issued_at}"
    return hmac.new(key, payload.encode(), hashlib.sha256).hexdigest()


def issue_credential(
    ctx: ProjectContext,
    *,
    agent_id: str,
    scope: str = "sdlc-write",
    ttl_seconds: int = 3600,
) -> AgentCredential:
    key = load_or_create_key(ctx)
    now = int(time.time())
    exp = now + max(60, ttl_seconds)
    token = _sign(key, agent_id, scope, exp, now)
    cred = AgentCredential(agent_id=agent_id, scope=scope, exp=exp, issued_at=now, token=token)
    out = ctx.aegis_dir / "runtime" / "agent_credential.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(cred.to_dict(), indent=2) + "\n", encoding="utf-8")
    return cred


def parse_credential_env(ctx: ProjectContext) -> AgentCredential | None:
    raw = os.environ.get("AEGIS_AGENT_CRED")
    if not raw:
        path = ctx.aegis_dir / "runtime" / "agent_credential.json"
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                return AgentCredential(
                    agent_id=str(data["agent_id"]),
                    scope=str(data.get("scope") or "sdlc-write"),
                    exp=int(data["exp"]),
                    issued_at=int(data.get("issued_at") or 0),
                    token=str(data["token"]),
                )
            except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError):
                return None
        return None
    # format: agent_id:scope:exp:issued_at:token
    parts = raw.strip().split(":")
    if len(parts) != 5:
        return None
    try:
        return AgentCredential(
            agent_id=parts[0],
            scope=parts[1],
            exp=int(parts[2]),
            issued_at=int(parts[3]),
            token=parts[4],
        )
    except ValueError:
        return None


def verify_credential(ctx: ProjectContext, cred: AgentCredential | None = None) -> list[str]:
    cred = cred or parse_credential_env(ctx)
    require = os.environ.get("AEGIS_REQUIRE_AGENT_CRED", "").lower() in ("1", "true", "yes")
    # also check config
    if ctx.config_file.is_file():
        import yaml

        cfg = yaml.safe_load(ctx.config_file.read_text(encoding="utf-8")) or {}
        idcfg = cfg.get("identity") or {}
        if isinstance(idcfg, dict) and idcfg.get("require_agent_cred"):
            require = True
    if not require:
        return []
    if not cred:
        return ["missing agent credential — run aegisctl identity issue"]
    if cred.expired:
        return [f"agent credential expired at {cred.exp}"]
    key = load_or_create_key(ctx)
    expected = _sign(key, cred.agent_id, cred.scope, cred.exp, cred.issued_at)
    if not hmac.compare_digest(expected, cred.token):
        return ["agent credential signature invalid"]
    return []


def credential_export_env(cred: AgentCredential) -> str:
    return f"{cred.agent_id}:{cred.scope}:{cred.exp}:{cred.issued_at}:{cred.token}"

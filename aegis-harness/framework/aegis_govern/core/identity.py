"""身份上下文 — 人机双归因（Evidence / PDR）。

作用：从环境变量读取触发人与 Agent 标识，供审计字段填充。
业务关联：SOC2 / EU AI Act 归因；regulated 强制 human；session 贯穿重建。
上游：AEGIS_HUMAN · AEGIS_AGENT · AEGIS_SESSION · USER · pipeline.session
下游：PDR · Evidence v3 · certify · reconstruct
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from aegis_govern.core.ceremony import CeremonyPolicy, load_policy
from aegis_govern.core.project import ProjectContext


@dataclass(frozen=True)
class IdentityContext:
    human_principal: str | None
    agent_id: str | None
    delegation_scope: str | None
    session_id: str | None

    def missing_for(self, policy: CeremonyPolicy) -> list[str]:
        errs: list[str] = []
        if policy.require_human_principal and not self.human_principal:
            errs.append(
                "regulated 要求设置 AEGIS_HUMAN（或 USER）作为 human_principal"
            )
        return errs


def resolve_identity(ctx: ProjectContext | None = None) -> IdentityContext:
    def _env(*names: str) -> str | None:
        for name in names:
            raw = os.environ.get(name)
            if raw is not None and str(raw).strip():
                return str(raw).strip()
        return None

    human = _env("AEGIS_HUMAN", "GIT_AUTHOR_EMAIL", "USER")
    agent = _env("AEGIS_AGENT", "CURSOR_AGENT") or "agent"
    scope = _env("AEGIS_DELEGATION_SCOPE") or "sdlc-write"
    session = _env("AEGIS_SESSION", "CURSOR_SESSION_ID")
    if not session and ctx is not None:
        from aegis_govern.core.pipeline.session import current_session_id

        session = current_session_id(ctx)
    return IdentityContext(
        human_principal=human,
        agent_id=agent,
        delegation_scope=scope,
        session_id=session,
    )


def identity_errors(ctx: ProjectContext) -> list[str]:
    return resolve_identity(ctx).missing_for(load_policy(ctx))

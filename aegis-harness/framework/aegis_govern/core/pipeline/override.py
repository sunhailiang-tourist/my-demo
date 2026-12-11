"""人工覆盖 / 人审事件写入 Evidence（Art.14 对齐）。

作用：halt / resume / require_approval 结论可重建。
业务关联：reconstruct · certify platinum · ASI09 Full。
上游：CLI halt|resume · Verify
下游：EvidenceChain kind=human_override
"""

from __future__ import annotations

from aegis_govern.core.identity import resolve_identity
from aegis_govern.core.pipeline.evidence import EvidenceChain
from aegis_govern.core.pipeline.session import ensure_session
from aegis_govern.core.project import ProjectContext


def record_human_override(
    ctx: ProjectContext,
    *,
    override_kind: str,
    reason: str,
    path: str | None = None,
    verdict: str | None = None,
    plan_ref: str | None = None,
    ac_ref: str | None = None,
    extra: dict[str, str] | None = None,
) -> None:
    """落一条 human_override evidence（失败不抛到调用方关键路径以外）。"""
    ensure_session(ctx)
    ident = resolve_identity(ctx)
    meta: dict[str, str] = {
        "override_kind": override_kind,
        "note": reason,
        "action": override_kind,
    }
    if verdict:
        meta["verdict"] = verdict
    if path:
        meta["path"] = path
    if plan_ref:
        meta["plan_ref"] = plan_ref
    if ac_ref:
        meta["ac_ref"] = ac_ref
    if ident.human_principal:
        meta["human_principal"] = ident.human_principal
    if ident.agent_id:
        meta["agent_id"] = ident.agent_id
    if ident.session_id:
        meta["session_id"] = ident.session_id
    if extra:
        meta.update({str(k): str(v) for k, v in extra.items()})
    EvidenceChain(ctx).append(
        kind="human_override",
        relpath=path or f".aegis/overrides/{override_kind}",
        content=f"{override_kind}:{reason}",
        meta=meta,
    )

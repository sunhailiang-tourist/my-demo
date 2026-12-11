"""Solo 单人模式：按写路径推断 Agent 角色（不改四 Agent 写隔离规则）。

作用：减少口令记忆；判决仍走 WritePolicy/PolicyEngine。
业务关联：ONE-PERSON-LOOP · protect-paths · MCP gate_check。
"""

from __future__ import annotations

from aegis_govern.core.gate.policy import WritePolicy
from aegis_govern.core.project import ProjectContext


def infer_agent_for_path(ctx: ProjectContext, path: str, *, declared: str | None = None) -> str:
    """根据路径推断角色；solo 下优先路径；非 solo 尊重 declared。"""
    from aegis_govern.core.solo import is_solo

    wp = WritePolicy(ctx)
    norm = wp.norm_path(path)
    path_agent: str | None = None
    if wp.is_test_path(norm):
        path_agent = "test"
    elif wp.is_pipeline_evidence_path(norm):
        if "/verify/" in norm or "/verify-" in norm.split("/")[-1]:
            path_agent = "verify"
        elif "/pm/" in norm:
            path_agent = "pm"
        elif "/test/" in norm:
            path_agent = "test"
        else:
            path_agent = "dev"
    elif wp.is_business_path(norm):
        path_agent = "dev"

    declared_n = (declared or "").strip().lower() or None
    if not is_solo(ctx):
        return declared_n or path_agent or "dev"
    # solo：路径角色优先（一人扮演多角色）
    return path_agent or declared_n or "dev"

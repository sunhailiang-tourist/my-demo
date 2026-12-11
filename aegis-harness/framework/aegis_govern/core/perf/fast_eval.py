"""热路径快速判决（P3 Python 内核）— 常见 ALLOW 短路。

不替代完整 run_stages；仅在 halt/circuit 通过后、重阶段之前拦截明确低风险场景。
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from aegis_govern.core.interceptor.types import Action, ActionType, Decision, Verdict

if TYPE_CHECKING:
    from aegis_govern.core.interceptor.engine import PolicyEngine


def needs_heavy_stages(engine: PolicyEngine, action: Action) -> bool:
    if action.type in (ActionType.DELETE, ActionType.MCP_CALL):
        return True
    if action.type not in (ActionType.WRITE,) or not action.path:
        return False
    path = engine.write_policy.norm_path(action.path)
    wp = engine.write_policy
    if wp.is_business_path(path) or wp.is_test_path(path):
        return True
    from aegis_govern.core.reversibility import Reversibility, classify_path

    rev = classify_path(engine.ctx, path, delete=False)
    if rev.level == Reversibility.IRREVERSIBLE:
        return True
    return False


def try_fast_allow(engine: PolicyEngine, action: Action) -> Decision | None:
    """仅 always_ok 的 WRITE 快速放行（不经 gateway/HITL）。"""
    if action.type != ActionType.WRITE or not action.path:
        return None
    wp = engine.write_policy
    path = wp.norm_path(action.path)
    if not wp.is_always_ok(path):
        return None
    wd = wp.check_write(path, agent=action.agent)
    if wd.allowed:
        from aegis_govern.core.circuit import record_write_attempt

        record_write_attempt(engine.ctx, path, denied=False)
        return Decision(
            verdict=Verdict.ALLOW,
            reason=wd.reason,
            policy_id="write_policy",
        )
    return None

"""PolicyEngine 判决阶段 — 有序 fail-closed 管道（不改步步流语义）。

每阶段返回 Decision（终局）或 None（继续下一阶段）。
"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

from aegis_govern.core.ceremony import load_policy
from aegis_govern.core.halt import is_halted
from aegis_govern.core.identity import identity_errors
from aegis_govern.core.interceptor.types import Action, ActionType, Decision, Verdict
from aegis_govern.core.reversibility import Reversibility, classify_path
from aegis_govern.core.runtime.port import detect_runtime, runtime_gate_decision
from aegis_govern.core.trust import load_trust, trust_blocks_business

if TYPE_CHECKING:
    from aegis_govern.core.interceptor.engine import PolicyEngine
    from aegis_govern.core.project import ProjectContext


def _hitl_approved(action: Action) -> bool:
    if (action.meta or {}).get("approved") in ("1", "true", "yes"):
        return True
    return os.environ.get("AEGIS_HITL_APPROVED", "").strip().lower() in ("1", "true", "yes")


def stage_halt(engine: PolicyEngine, action: Action) -> Decision | None:
    if action.type in (ActionType.HALT, ActionType.RESUME, ActionType.GATE):
        return None
    if is_halted(engine.ctx):
        cli = engine.ctx.cli_name
        return Decision(
            verdict=Verdict.DENY,
            reason="全局 halt 生效：业务写路径已冻结",
            policy_id="halt.active",
            ft_codes=("FT-STAMP-CHAIN",),
            next_hint=f"{cli} resume --token <halt时打印的token>",
        )
    return None


def stage_circuit(engine: PolicyEngine, action: Action) -> Decision | None:
    if action.type not in (ActionType.WRITE, ActionType.DELETE):
        return None
    from aegis_govern.core.circuit import circuit_blocks

    c_errs = circuit_blocks(engine.ctx)
    if c_errs:
        return Decision(
            verdict=Verdict.DENY,
            reason=c_errs[0],
            policy_id="circuit.tripped",
            ft_codes=("FT-STAMP-CHAIN",),
            next_hint=f"{engine.ctx.cli_name} circuit reset  # after human review",
        )
    return None


def stage_runtime(engine: PolicyEngine, action: Action) -> tuple[Decision | None, str | None]:
    """返回 (终局Decision|None, runtime_note)。"""
    runtime_note: str | None = None
    if action.type not in (ActionType.WRITE, ActionType.DELETE, ActionType.MCP_CALL):
        return None, None
    path = action.path or ""
    if not (engine.write_policy.is_business_path(path) or action.type == ActionType.MCP_CALL):
        return None, None
    from aegis_govern.core.runtime.port import require_ring_errors

    ring_errs = require_ring_errors(engine.ctx)
    if ring_errs:
        return (
            Decision(
                verdict=Verdict.DENY,
                reason=ring_errs[0],
                policy_id="runtime.ring",
                ft_codes=("FT-STAMP-CHAIN",),
                next_hint=f"{engine.ctx.cli_name} runtime attest · set AEGIS_RUNTIME_RING",
            ),
            None,
        )
    presence = detect_runtime(engine.ctx)
    verdict, reason = runtime_gate_decision(engine.ctx, presence)
    if verdict == "deny":
        return (
            Decision(
                verdict=Verdict.DENY,
                reason=reason,
                policy_id="runtime.sandbox",
                ft_codes=("FT-STAMP-CHAIN",),
                next_hint=(
                    f"{engine.ctx.cli_name} runtime check · export AEGIS_RUNTIME_SANDBOX=1 "
                    "或配置 AEGIS_AGT_STATUS_FILE"
                ),
            ),
            None,
        )
    if verdict == "warn":
        runtime_note = reason
    return None, runtime_note


def stage_identity(engine: PolicyEngine, action: Action) -> Decision | None:
    id_errs = identity_errors(engine.ctx)
    if id_errs and action.type in (ActionType.WRITE, ActionType.DELETE, ActionType.MCP_CALL):
        path = action.path or ""
        if engine.write_policy.is_business_path(path) or engine.write_policy.is_test_path(path):
            return Decision(
                verdict=Verdict.DENY,
                reason=id_errs[0],
                policy_id="identity.required",
                ft_codes=("FT-STAMP-CHAIN",),
                next_hint="export AEGIS_HUMAN=you@company.com",
            )
    if action.type in (ActionType.WRITE, ActionType.DELETE) and action.path:
        if engine.write_policy.is_business_path(action.path):
            from aegis_govern.core.credential import verify_credential

            cred_errs = verify_credential(engine.ctx)
            if cred_errs:
                return Decision(
                    verdict=Verdict.DENY,
                    reason=cred_errs[0],
                    policy_id="identity.credential",
                    ft_codes=("FT-STAMP-CHAIN",),
                    next_hint=f"{engine.ctx.cli_name} identity issue --agent <id>",
                )
    return None


def stage_managed_hooks(engine: PolicyEngine, action: Action) -> Decision | None:
    if action.type not in (ActionType.WRITE, ActionType.DELETE) or not action.path:
        return None
    if not engine.write_policy.is_business_path(action.path):
        return None
    from aegis_govern.core.hook.managed import check_managed_hooks

    mh = check_managed_hooks(engine.ctx)
    if mh.enforced and not mh.ok:
        return Decision(
            verdict=Verdict.DENY,
            reason=(
                "managed_hooks_enforce: "
                + ("; ".join(mh.missing + mh.hash_mismatch) or "hooks incomplete")
            ),
            policy_id="managed_hooks.enforce",
            ft_codes=("FT-STAMP-CHAIN",),
            next_hint=f"{engine.ctx.cli_name} doctor · 修复 .aegis/managed-hooks.yaml",
        )
    return None


def stage_trust(engine: PolicyEngine, action: Action) -> Decision | None:
    if action.type not in (ActionType.WRITE, ActionType.DELETE) or not action.path:
        return None
    if not engine.write_policy.is_business_path(action.path):
        return None
    t_errs = trust_blocks_business(engine.ctx)
    if t_errs:
        t = load_trust(engine.ctx)
        return Decision(
            verdict=Verdict.DENY,
            reason=t_errs[0],
            policy_id="trust.score",
            ft_codes=("FT-STAMP-CHAIN",),
            next_hint=(
                f"export AEGIS_TRUST_SCORE>={t.min_score_for_business:.2f} "
                f"(scope={t.delegation_scope})"
            ),
        )
    return None


def stage_write_policy(
    engine: PolicyEngine,
    action: Action,
    *,
    runtime_note: str | None,
) -> Decision | None:
    if action.type not in (ActionType.WRITE, ActionType.DELETE) or not action.path:
        return None
    ctx = engine.ctx
    cli = ctx.cli_name
    lane_hint = f" --lane {ctx.lane}" if ctx.lane not in ("", "default") else ""
    policy = load_policy(ctx)

    wd = engine.write_policy.check_write(action.path, agent=action.agent)
    if not wd.allowed:
        hint = f"{cli} next{lane_hint}  # 看下一步口令与命令"
        if wd.required_stamp == "code.ok":
            hint = (
                f"{cli} gate start --step <N>{lane_hint} "
                f"· 或 {cli} next{lane_hint}"
            )
        elif wd.required_stamp == "plan.ok":
            hint = f"{cli} gate plan{lane_hint} · 或 {cli} next{lane_hint}"
        elif wd.required_stamp == "materials.ok":
            hint = f"{cli} gate materials{lane_hint} · 或 {cli} next{lane_hint}"
        elif wd.required_stamp == "test.ok":
            hint = f"{cli} gate test{lane_hint} · 或 {cli} next{lane_hint}"
        elif wd.required_stamp == "gate_cli_only":
            hint = f"仅通过 {cli} gate * 写入 stamp（Agent 禁写 .gates/*）"
        elif wd.required_stamp == "agent_role":
            hint = f"切换 workflow_state.agent 角色后重试 · {cli} status{lane_hint}"
        from aegis_govern.core.circuit import record_write_attempt

        record_write_attempt(ctx, action.path, denied=True)
        return Decision(
            verdict=Verdict.DENY,
            reason=wd.reason,
            policy_id="write_policy",
            required_stamp=wd.required_stamp,
            ft_codes=("FT-STAMP-CHAIN",),
            next_hint=hint,
        )

    from aegis_govern.core.reach import radius_errors

    r_errs = radius_errors(ctx, action.path)
    if r_errs:
        from aegis_govern.core.circuit import record_write_attempt

        record_write_attempt(ctx, action.path, denied=True)
        return Decision(
            verdict=Verdict.DENY,
            reason=r_errs[0],
            policy_id="radius.enforce",
            ft_codes=("FT-STAMP-CHAIN",),
            next_hint=(
                f"{cli} radius set --step N --allow <prefix>/  "
                f"# 或 {cli} radius show · 收窄本 Step 范围"
            ),
        )

    rev = classify_path(
        ctx,
        action.path,
        delete=action.type == ActionType.DELETE,
    )
    high_risk = (
        engine.write_policy.is_business_path(action.path)
        or action.type == ActionType.DELETE
        or rev.level == Reversibility.IRREVERSIBLE
    )
    low_risk = (
        engine.write_policy.is_always_ok(action.path)
        or engine.write_policy.is_pipeline_evidence_path(action.path)
        or engine.write_policy.is_test_path(action.path)
    ) and rev.level == Reversibility.REVERSIBLE

    from aegis_govern.core.gateway import GatewayVerdict, decide_gateway

    gw = decide_gateway(
        ctx,
        action.path,
        delete=action.type == ActionType.DELETE,
        business=engine.write_policy.is_business_path(action.path),
        approved=_hitl_approved(action),
    )
    if gw.verdict == GatewayVerdict.ABORT:
        return Decision(
            verdict=Verdict.DENY,
            reason=f"gateway_abort: {gw.reason}",
            policy_id="gateway.abort",
            ft_codes=("FT-STAMP-CHAIN",),
            next_hint="raise AEGIS_TRUST_SCORE or reduce consequence path",
        )

    need_hitl = False
    hitl_reason = ""
    hitl_policy = "fatigue.hitl_high_risk"
    if gw.verdict == GatewayVerdict.ESCALATE and not _hitl_approved(action):
        # hotfix：always_ok 路径删除不强制 HITL；standard+ 删除仍要人审
        if not (
            policy.tier.value == "hotfix"
            and action.type == ActionType.DELETE
            and engine.write_policy.is_always_ok(action.path)
        ):
            need_hitl = True
            hitl_reason = f"gateway_escalate: {gw.reason}"
            hitl_policy = "gateway.escalate"
    elif rev.level == Reversibility.IRREVERSIBLE and not _hitl_approved(action):
        need_hitl = True
        hitl_reason = f"irreversible:{rev.reason}"
        hitl_policy = "reversibility.irreversible"
    elif policy.require_approval_high_risk and high_risk and not _hitl_approved(action):
        need_hitl = True
        hitl_reason = "hitl_high_risk：业务写需人审批准"

    if need_hitl:
        return Decision(
            verdict=Verdict.REQUIRE_APPROVAL,
            reason=((f"WARN:{runtime_note}; " if runtime_note else "") + hitl_reason),
            policy_id=hitl_policy,
            ft_codes=("FT-STAMP-CHAIN",),
            next_hint=(
                "人工确认后 export AEGIS_HITL_APPROVED=1 重试，或 payload meta.approved=1"
            ),
        )

    reason = wd.reason
    if policy.auto_allow_low_risk and low_risk:
        reason = f"auto_low_risk:{wd.reason}"
    reason = f"{reason}; rev={rev.level.value}; gw={gw.verdict.value}"
    if runtime_note:
        reason = f"WARN:{runtime_note}; {reason}"
    from aegis_govern.core.circuit import record_write_attempt

    record_write_attempt(ctx, action.path, denied=False)
    return Decision(
        verdict=Verdict.ALLOW,
        reason=reason,
        policy_id="write_policy",
    )


def stage_lane_deps(engine: PolicyEngine, action: Action) -> Decision | None:
    """跨 lane depends_on：依赖 lane 缺 stamp 则 DENY（不写本 lane stamp）。"""
    if action.type not in (ActionType.WRITE, ActionType.DELETE):
        return None
    path = action.path or ""
    if not engine.write_policy.is_business_path(path):
        return None
    from aegis_govern.core.lane_deps import lane_dependency_deny_reason

    reason = lane_dependency_deny_reason(engine.ctx)
    if not reason:
        return None
    cli = engine.ctx.cli_name
    dep_hint = ""
    try:
        from aegis_govern.core.lane_deps import depends_on_names

        deps = depends_on_names(engine.ctx)
        if deps:
            dep_hint = f"{cli} --lane {deps[0]} gate materials  # 或补齐依赖 stamp"
    except Exception:  # noqa: BLE001
        dep_hint = f"{cli} gate status  # 检查 depends_on 车道 stamp"
    return Decision(
        verdict=Verdict.DENY,
        reason=reason,
        policy_id="lane.depends_on",
        ft_codes=("FT-STAMP-CHAIN",),
        next_hint=dep_hint or f"{cli} --lane <dep> gate status",
    )


def stage_mcp_hitl(engine: PolicyEngine, action: Action) -> Decision | None:
    policy = load_policy(engine.ctx)
    if action.type == ActionType.MCP_CALL and policy.require_approval_high_risk:
        if not _hitl_approved(action):
            return Decision(
                verdict=Verdict.REQUIRE_APPROVAL,
                reason="hitl_high_risk：MCP 调用需人审",
                policy_id="fatigue.mcp",
                next_hint="export AEGIS_HITL_APPROVED=1 或 meta.approved=1",
            )
    return None


def run_stages(engine: PolicyEngine, action: Action) -> Decision:
    from aegis_govern.core.perf.fast_eval import needs_heavy_stages, try_fast_allow

    for stage in (stage_halt, stage_circuit):
        d = stage(engine, action)
        if d is not None:
            return d

    if not needs_heavy_stages(engine, action):
        allow = try_fast_allow(engine, action)
        if allow is not None:
            return allow
        w = stage_write_policy(engine, action, runtime_note=None)
        if w is not None:
            return w
        return Decision(
            verdict=Verdict.ALLOW,
            reason="passthrough",
            policy_id="default.passthrough",
        )

    d, runtime_note = stage_runtime(engine, action)
    if d is not None:
        return d
    for stage in (stage_identity, stage_managed_hooks, stage_trust, stage_lane_deps):
        x = stage(engine, action)
        if x is not None:
            return x
    w = stage_write_policy(engine, action, runtime_note=runtime_note)
    if w is not None:
        return w
    m = stage_mcp_hitl(engine, action)
    if m is not None:
        return m
    return Decision(
        verdict=Verdict.ALLOW,
        reason="passthrough",
        policy_id="default.passthrough",
    )

"""统一策略引擎 — Interceptor 内核。

作用：halt + runtime + 身份 + trust + 可逆性 + managed-hooks + WritePolicy + HITL，并强制落 PDR。
业务关联：可靠 fail-closed · 易用 next_hint · G1–G6 控制面。
上游：adapters / hook / MCP / CLI
下游：PDRStore · Decision
"""

from __future__ import annotations

from aegis_govern.core.ceremony import load_tier
from aegis_govern.core.gate.policy import WritePolicy
from aegis_govern.core.identity import resolve_identity
from aegis_govern.core.interceptor.pdr import PDRStore, build_pdr
from aegis_govern.core.interceptor.types import Action, ActionType, Decision, Verdict
from aegis_govern.core.project import ProjectContext
from aegis_govern.core.telemetry import emit


class PolicyEngine:
    """无状态判决 + 有副作用的 PDR 落盘（fail-closed）。"""

    def __init__(self, ctx: ProjectContext, *, record: bool = True) -> None:
        self.ctx = ctx
        self.record = record
        self.write_policy = WritePolicy(ctx)
        self.store = PDRStore(ctx)

    def evaluate(self, action: Action) -> Decision:
        try:
            decision = self._decide(action)
        except Exception as exc:  # noqa: BLE001 — fail-closed
            decision = Decision(
                verdict=Verdict.DENY,
                reason=f"policy_engine_error: {exc}",
                policy_id="runtime_error",
                ft_codes=("FT-STAMP-CHAIN",),
                next_hint=f"修复配置后重试；或运行 {self.ctx.cli_name} doctor",
            )
        if self.record:
            ident = resolve_identity(self.ctx)
            pdr = build_pdr(
                action=action,
                decision=decision,
                ceremony_tier=load_tier(self.ctx).value,
                lane=self.ctx.lane,
                human_principal=ident.human_principal,
                agent_id=ident.agent_id,
                delegation_scope=ident.delegation_scope,
                session_id=ident.session_id,
            )
            self.store.append(pdr)
            decision = Decision(
                verdict=decision.verdict,
                reason=decision.reason,
                policy_id=decision.policy_id,
                required_stamp=decision.required_stamp,
                ft_codes=decision.ft_codes,
                next_hint=decision.next_hint,
                pdr_id=pdr.id,
            )
            emit(
                self.ctx,
                "aegis.gate.decision",
                {
                    "verdict": decision.verdict.value,
                    "policy_id": decision.policy_id,
                    "path": action.path or "",
                    "pdr_id": decision.pdr_id or "",
                    "adapter": action.adapter or "",
                },
            )
        return decision

    def evaluate_write(
        self,
        path: str,
        *,
        agent: str | None = None,
        tool: str | None = None,
        adapter: str = "api",
        delete: bool = False,
    ) -> Decision:
        from aegis_govern.core.agent_infer import infer_agent_for_path

        resolved = infer_agent_for_path(self.ctx, path, declared=agent)
        action = Action(
            type=ActionType.DELETE if delete else ActionType.WRITE,
            path=path,
            agent=resolved,
            tool=tool,
            adapter=adapter,
        )
        return self.evaluate(action)

    def evaluate_shell(
        self,
        command: str,
        *,
        agent: str | None = None,
        adapter: str = "shell",
    ) -> Decision:
        """Reach：改盘 Shell → 对抽出路径逐条按 WRITE 判决；无改盘则放行。"""
        from aegis_govern.core.reach import extract_mutative_paths, looks_mutative

        if not looks_mutative(command):
            return Decision(
                verdict=Verdict.ALLOW,
                reason="shell_readonly_or_unclassified",
                policy_id="shell.pass",
            )
        paths = extract_mutative_paths(command)
        if not paths:
            return Decision(
                verdict=Verdict.ALLOW,
                reason="shell_no_paths",
                policy_id="shell.pass",
            )
        last = Decision(verdict=Verdict.ALLOW, reason="shell_ok", policy_id="shell.ok")
        for p in paths:
            d = self.evaluate_write(p, agent=agent, tool="shell", adapter=adapter)
            if not d.allowed:
                return Decision(
                    verdict=d.verdict,
                    reason=f"shell→{p}: {d.reason}",
                    policy_id=d.policy_id,
                    required_stamp=d.required_stamp,
                    ft_codes=d.ft_codes,
                    next_hint=d.next_hint,
                    pdr_id=d.pdr_id,
                )
            last = d
        return last

    def _decide(self, action: Action) -> Decision:
        from aegis_govern.core.interceptor.stages import run_stages

        return run_stages(self, action)

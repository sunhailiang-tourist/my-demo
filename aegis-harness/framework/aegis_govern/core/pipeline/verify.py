"""Verify 回合门禁（Test 通过后落盘 · plan 目录隔离）。

作用：verify 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.gate.step_chain import StepChain
from aegis_govern.core.project import ProjectContext


class VerifyChecker:
    def __init__(self, ctx: ProjectContext) -> None:
        self.ctx = ctx
        self.stamps = GateStamps(ctx)
        self.chain = StepChain(ctx)

    def run(self, step: int, *, require_pass: bool = True) -> list[str]:
        errors: list[str] = []
        errors.extend(self.stamps.validate_plan_confirmed(require_phase_min="CAN_TEST"))
        errors.extend(self.chain.validate_step_test_done(step, require_pass=True))
        if errors:
            return errors
        vf = self.chain.find_verify(step)
        if vf is None:
            plan_dir = self.chain.plan_pipeline_dir()
            hint = plan_dir.name if plan_dir else "<date>"
            errors.append(
                f"Verify MISSING: {self.ctx.pipeline_relpath}/{hint}/verify/"
                f"verify-*-step{step}.md"
            )
            return errors
        errors.extend(self.chain.check_conclusion(vf, require_pass=require_pass))
        return errors

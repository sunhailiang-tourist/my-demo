"""Test 单步/终轮回归落盘门禁。

作用：regression 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.gate.step_chain import StepChain
from aegis_govern.core.project import ProjectContext


class RegressionChecker:
    def __init__(self, ctx: ProjectContext) -> None:
        self.ctx = ctx
        self.stamps = GateStamps(ctx)
        self.chain = StepChain(ctx)

    def run_step(self, step: int, *, require_pass: bool = True) -> list[str]:
        errors: list[str] = []
        errors.extend(self.stamps.validate_plan_confirmed(require_phase_min="CAN_TEST"))
        errors.extend(self.chain.validate_step_dev_done(step))
        if errors:
            return errors
        reg = self.chain.find_test_regression(step)
        if reg is None:
            plan_dir = self.chain.plan_pipeline_dir()
            hint = plan_dir.name if plan_dir else "<date>"
            errors.append(
                f"Test step regression MISSING: {self.ctx.pipeline_relpath}/{hint}/test/"
                f"test-*-step{step}-regression.md"
            )
            return errors
        errors.extend(self.chain.check_conclusion(reg, require_pass=require_pass))
        return errors

    def run_final(self, *, require_pass: bool = True) -> list[str]:
        errors: list[str] = []
        errors.extend(self.stamps.validate_plan_confirmed(require_phase_min="CAN_TEST"))
        final = self.chain.find_final_regression()
        if final is None:
            plan_dir = self.chain.plan_pipeline_dir()
            hint = plan_dir.name if plan_dir else "<date>"
            errors.append(
                f"Test final regression MISSING: {self.ctx.pipeline_relpath}/{hint}/test/"
                "test-*-final-regression.md"
            )
            return errors
        errors.extend(self.chain.check_conclusion(final, require_pass=require_pass))
        return errors

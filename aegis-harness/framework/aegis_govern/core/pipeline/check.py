"""Pipeline 落盘与 workflow_state 机械校验（Aegis pipeline 真源）。

作用：check 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import re
from pathlib import Path

from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.gate.step_chain import StepChain
from aegis_govern.core.project import ProjectContext

VALID_PHASES = frozenset(
    {"STEP0", "PLANNING", "CAN_TEST", "CAN_CODE", "DELIVERY", "READY_FOR_W5_PLAN"}
)


class PipelineChecker:
    """SH-步步流 pipeline 证据存在性 + phase 对齐。"""

    def __init__(self, ctx: ProjectContext) -> None:
        self.ctx = ctx
        self.stamps = GateStamps(ctx)
        self.chain = StepChain(ctx)

    def read_state(self) -> dict[str, str]:
        return self.stamps.read_workflow_state()

    def glob_any(self, pattern: str) -> list[Path]:
        return sorted(self.ctx.pipeline_dir.glob(pattern))

    def check_gate_plan(self) -> list[str]:
        errors: list[str] = []
        plans = self.glob_any("*/plan/plan-*.md")
        if not plans:
            errors.append(
                f"missing plan: {self.ctx.pipeline_relpath}/<date>/plan/plan-*.md"
            )
        state = self.read_state()
        if state.get("phase") == "STEP0":
            errors.append("workflow_state phase still STEP0 — need 可以继续 → PLANNING")
        return errors

    def check_gate_test(self) -> list[str]:
        errors: list[str] = []
        errors.extend(self.stamps.validate_plan_confirmed(require_phase_min="CAN_TEST"))
        tests = self.glob_any("*/test/test-*.md")
        if not tests:
            errors.append(
                f"missing test-plan: {self.ctx.pipeline_relpath}/<date>/test/test-*.md"
            )
        return errors

    def check_gate_step(self, step: int) -> list[str]:
        errors: list[str] = []
        errors.extend(self.stamps.validate_plan_confirmed(require_phase_min="CAN_CODE"))
        errors.extend(self.chain.validate_step_chain_closed(step, require_pass=True))
        state = self.read_state()
        if state.get("phase") != "CAN_CODE":
            errors.append("phase must be CAN_CODE for step gate (用户 可以开始 后)")
        return errors

    def check_gate_delivery(self) -> list[str]:
        errors: list[str] = []
        errors.extend(self.stamps.validate_plan_confirmed(require_phase_min="CAN_TEST"))
        if not self.glob_any("*/test/test-*-final-regression.md"):
            errors.append(
                "missing Test final regression: */test/test-*-final-regression.md "
                "(【Test·终轮回归】落盘)"
            )
        if not self.glob_any("*/summary/change-summary-*.md"):
            errors.append("missing change-summary: */summary/change-summary-*.md")
        state = self.read_state()
        if state.get("phase") != "DELIVERY":
            errors.append("phase must be DELIVERY before gate delivery / commit")
        return errors

    def check_gate_state(self) -> list[str]:
        errors: list[str] = []
        if not self.ctx.state_file.is_file():
            errors.append(f"missing {self.ctx.pipeline_relpath}/workflow_state.md")
            return errors
        state = self.read_state()
        phase = state.get("phase")
        if phase not in VALID_PHASES:
            errors.append(f"invalid phase={phase!r}; allowed: {sorted(VALID_PHASES)}")
        agent = state.get("agent", "dev")
        if agent not in ("dev", "test", "pm", "verify"):
            errors.append(f"invalid agent={agent!r}")
        return errors

    def run(self, gate: str, *, step: int = 1) -> list[str]:
        errors: list[str] = []
        if gate in ("plan", "all"):
            errors.extend(self.check_gate_plan())
        if gate in ("test", "all"):
            errors.extend(self.check_gate_test())
        if gate in ("step", "all"):
            errors.extend(self.check_gate_step(step))
        if gate in ("delivery", "all"):
            errors.extend(self.check_gate_delivery())
        if gate in ("state", "all"):
            errors.extend(self.check_gate_state())
        return errors

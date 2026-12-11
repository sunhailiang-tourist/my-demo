"""FactoryOS scripts/* 兼容 API — legacy shim（不推荐新集成）。

新消费方请直接使用 `aegisctl` CLI 与 `.aegis/config.yaml`。

作用：factoryos 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

from pathlib import Path

from aegis_govern.core.gate.stamps import (
    BLOCKED_WITHOUT_PLAN,
    CODE_PHASES,
    EMPTY_PLAN_TOKENS,
    PHASE_ORDER,
    GateStamps,
    format_gate_errors,
    parse_state_yaml,
)
from aegis_govern.core.gate.step_chain import StepChain
from aegis_govern.core.project import ProjectContext

_ctx0 = ProjectContext.discover()
ROOT = _ctx0.root
PIPELINE = _ctx0.pipeline_dir
PLAN_GATE = _ctx0.gates_dir / "plan.ok"
MATERIALS_GATE = _ctx0.gates_dir / "materials.ok"
TEST_GATE = _ctx0.gates_dir / "test.ok"
CODE_GATE = _ctx0.gates_dir / "code.ok"
STATE_FILE = _ctx0.state_file

# 历史常量（protect-paths / 测试引用）

def _ctx() -> ProjectContext:
    return ProjectContext.discover()


def _stamps() -> GateStamps:
    return GateStamps(_ctx())


def _chain() -> StepChain:
    return StepChain(_ctx())


def read_workflow_state() -> dict[str, str]:
    return _stamps().read_workflow_state()


def parse_gate_stamp(path: Path) -> dict[str, str] | None:
    return _stamps().parse_gate_stamp(path)


def resolve_plan_path(state: dict[str, str] | None = None) -> Path | None:
    state = state or read_workflow_state()
    return _stamps().resolve_plan_path(state)


def resolve_test_plan_path(state: dict[str, str] | None = None) -> Path | None:
    state = state or read_workflow_state()
    return _stamps().resolve_test_plan_path(state)


def write_materials_gate_stamp(
    *,
    materials_rel: str | None = None,
    mode: str = "file",
    reason: str = "",
) -> None:
    _stamps().write_materials_gate_stamp(
        materials_rel=materials_rel, mode=mode, reason=reason
    )


def write_plan_gate_stamp(plan_rel: str) -> None:
    _stamps().write_plan_gate_stamp(plan_rel)


def write_test_gate_stamp(*, plan_rel: str, test_plan_rel: str) -> None:
    _stamps().write_test_gate_stamp(plan_rel=plan_rel, test_plan_rel=test_plan_rel)


def write_code_gate_stamp(*, plan_rel: str, step: int) -> None:
    _stamps().write_code_gate_stamp(plan_rel=plan_rel, step=step)


def clear_code_gate_stamp() -> None:
    _stamps().clear_code_gate_stamp()


def validate_materials_stamp() -> list[str]:
    return _stamps().validate_materials_stamp()


def validate_materials_for_plan(plan_path: Path | None) -> list[str]:
    return _stamps().validate_materials_for_plan(plan_path)


def validate_plan_stamp() -> list[str]:
    return _stamps().validate_plan_stamp()


def validate_test_stamp() -> list[str]:
    return _stamps().validate_test_stamp()


def validate_code_stamp(*, step: int) -> list[str]:
    return _stamps().validate_code_stamp(step=step)


def validate_src_test_write() -> list[str]:
    return _stamps().validate_src_test_write()


def validate_src_business_write(*, step: int) -> list[str]:
    return _stamps().validate_src_business_write(step=step)


def validate_workflow_state_content(text: str) -> list[str]:
    return _stamps().validate_workflow_state_content(text)


def validate_plan_confirmed(*, require_phase_min: str = "CAN_TEST") -> list[str]:
    return _stamps().validate_plan_confirmed(require_phase_min=require_phase_min)


def format_plan_gate_errors(errors: list[str]) -> str:
    return format_gate_errors(errors)


# --- step_chain_lib 兼容 ---


def plan_pipeline_dir(state: dict[str, str] | None = None) -> Path | None:
    return _chain().plan_pipeline_dir(state)


def find_step_stop(step: int, plan_dir: Path | None = None) -> Path | None:
    return _chain().find_step_stop(step, plan_dir)


def find_test_regression(step: int, plan_dir: Path | None = None) -> Path | None:
    return _chain().find_test_regression(step, plan_dir)


def find_verify(step: int, plan_dir: Path | None = None) -> Path | None:
    return _chain().find_verify(step, plan_dir)


def find_final_regression(plan_dir: Path | None = None) -> Path | None:
    return _chain().find_final_regression(plan_dir)


def check_conclusion(path: Path, *, require_pass: bool) -> list[str]:
    return StepChain.check_conclusion(path, require_pass=require_pass)


def validate_step_dev_done(step: int) -> list[str]:
    return _chain().validate_step_dev_done(step)


def validate_step_test_done(step: int, *, require_pass: bool = True) -> list[str]:
    return _chain().validate_step_test_done(step, require_pass=require_pass)


def validate_step_verify_done(step: int, *, require_pass: bool = True) -> list[str]:
    return _chain().validate_step_verify_done(step, require_pass=require_pass)


def validate_step_chain_closed(step: int, *, require_pass: bool = True) -> list[str]:
    return _chain().validate_step_chain_closed(step, require_pass=require_pass)


def validate_can_start_step_dev(step: int) -> list[str]:
    return _chain().validate_can_start_step_dev(step)


def parse_step_from_pipeline_path(path: str) -> int | None:
    return StepChain.parse_step_from_pipeline_path(path)


def format_chain_errors(errors: list[str]) -> str:
    return errors[0] if len(errors) == 1 else " | ".join(errors)

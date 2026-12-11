"""Stamp 垂直链真源（Aegis stamp 真源）。

作用：stamps 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import re
from pathlib import Path

from aegis_govern.core.project import ProjectContext


def _record_stamp(ctx: ProjectContext, path: Path, kind: str) -> None:
    from aegis_govern.core.pipeline.evidence import EvidenceChain

    if path.is_file():
        EvidenceChain(ctx).append(
            kind=f"stamp:{kind}",
            relpath=ctx.rel(path),
            content=path.read_text(encoding="utf-8"),
        )

PHASE_ORDER = ("STEP0", "PLANNING", "CAN_TEST", "CAN_CODE", "DELIVERY")
BLOCKED_WITHOUT_PLAN = frozenset({"STEP0", "PLANNING"})
EMPTY_PLAN_TOKENS = frozenset({"", "null", "None", "~", "—", "-"})
CODE_PHASES = frozenset({"CAN_CODE", "DELIVERY"})


def _mtime_ns(path: Path) -> int:
    try:
        return path.stat().st_mtime_ns
    except OSError:
        return -1


class GateStamps:
    """绑定 ProjectContext 的 stamp 读写与校验。"""

    def __init__(self, ctx: ProjectContext) -> None:
        self.ctx = ctx
        self._state_cache: tuple[int, dict[str, str]] | None = None
        self._stamp_cache: dict[str, tuple[int, dict[str, str] | None]] = {}

    @property
    def materials_gate(self) -> Path:
        return self.ctx.gates_dir / "materials.ok"

    @property
    def plan_gate(self) -> Path:
        return self.ctx.gates_dir / "plan.ok"

    @property
    def test_gate(self) -> Path:
        return self.ctx.gates_dir / "test.ok"

    @property
    def code_gate(self) -> Path:
        return self.ctx.gates_dir / "code.ok"

    def invalidate_cache(self) -> None:
        self._state_cache = None
        self._stamp_cache.clear()

    def read_workflow_state(self) -> dict[str, str]:
        path = self.ctx.state_file
        if not path.is_file():
            self._state_cache = None
            return {}
        mtime = _mtime_ns(path)
        if self._state_cache is not None and self._state_cache[0] == mtime:
            return self._state_cache[1]
        data = parse_state_yaml(path.read_text(encoding="utf-8"))
        self._state_cache = (mtime, data)
        return data

    def parse_gate_stamp(self, path: Path) -> dict[str, str] | None:
        if not path.is_file():
            self._stamp_cache.pop(str(path), None)
            return None
        key = str(path)
        mtime = _mtime_ns(path)
        hit = self._stamp_cache.get(key)
        if hit is not None and hit[0] == mtime:
            return hit[1]
        out: dict[str, str] = {}
        for line in path.read_text(encoding="utf-8").splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
        parsed = out or None
        self._stamp_cache[key] = (mtime, parsed)
        return parsed

    def resolve_plan_path(self, state: dict[str, str]) -> Path | None:
        raw = state.get("plan", "").strip()
        if raw in EMPTY_PLAN_TOKENS:
            return None
        path = Path(raw)
        if not path.is_absolute():
            path = self.ctx.root / path
        return path

    def resolve_test_plan_path(self, state: dict[str, str]) -> Path | None:
        raw = state.get("test_plan", "").strip()
        if raw in EMPTY_PLAN_TOKENS:
            return None
        path = Path(raw)
        if not path.is_absolute():
            path = self.ctx.root / path
        return path

    def invalidate_downstream_stamps(self, *, through: str = "plan") -> None:
        if through in ("materials", "plan", "test") and self.code_gate.is_file():
            self.code_gate.unlink()
        if through in ("materials", "plan") and self.test_gate.is_file():
            self.test_gate.unlink()
        if through == "materials" and self.plan_gate.is_file():
            self.plan_gate.unlink()
        self.invalidate_cache()

    def write_materials_gate_stamp(
        self,
        *,
        materials_rel: str | None = None,
        mode: str = "file",
        reason: str = "",
    ) -> None:
        from datetime import datetime, timezone

        self.ctx.gates_dir.mkdir(parents=True, exist_ok=True)
        self.invalidate_downstream_stamps(through="materials")
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if mode == "na":
            self.materials_gate.write_text(
                f"mode=na\nreason={reason or 'non-feature'}\nat={ts}\n",
                encoding="utf-8",
            )
            _record_stamp(self.ctx, self.materials_gate, "materials")
            return
        self.materials_gate.write_text(
            f"mode=file\nmaterials={materials_rel}\nat={ts}\n",
            encoding="utf-8",
        )
        _record_stamp(self.ctx, self.materials_gate, "materials")

    def write_plan_gate_stamp(self, plan_rel: str) -> None:
        from datetime import datetime, timezone

        self.ctx.gates_dir.mkdir(parents=True, exist_ok=True)
        self.invalidate_downstream_stamps(through="plan")
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.plan_gate.write_text(f"plan={plan_rel}\nat={ts}\n", encoding="utf-8")
        _record_stamp(self.ctx, self.plan_gate, "plan")

    def write_test_gate_stamp(self, *, plan_rel: str, test_plan_rel: str) -> None:
        from datetime import datetime, timezone

        self.ctx.gates_dir.mkdir(parents=True, exist_ok=True)
        self.invalidate_downstream_stamps(through="test")
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.test_gate.write_text(
            f"plan={plan_rel}\ntest_plan={test_plan_rel}\nat={ts}\n",
            encoding="utf-8",
        )
        _record_stamp(self.ctx, self.test_gate, "test")

    def write_code_gate_stamp(self, *, plan_rel: str, step: int) -> None:
        from datetime import datetime, timezone

        self.ctx.gates_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.code_gate.write_text(
            f"plan={plan_rel}\nstep={step}\nat={ts}\n",
            encoding="utf-8",
        )
        _record_stamp(self.ctx, self.code_gate, "code")

    def clear_code_gate_stamp(self) -> None:
        if self.code_gate.is_file():
            self.code_gate.unlink()

    def _stamp_plan_matches_state(self, gate: dict[str, str], state: dict[str, str]) -> list[str]:
        errors: list[str] = []
        state_rel = state.get("plan", "")
        gated = gate.get("plan", "")
        if gated not in ("latest", state_rel):
            errors.append(
                "绝对门禁：plan stamp 与 workflow_state.plan 不一致 — "
                f"stamp={gated!r} state.plan={state_rel!r}；须重新 gate plan"
            )
        return errors

    def validate_materials_stamp(self) -> list[str]:
        cli = self.ctx.cli_name
        errors: list[str] = []
        gate = self.parse_gate_stamp(self.materials_gate)
        if gate is None:
            errors.append(
                f"绝对门禁：缺少 {self.ctx.pipeline_relpath}/.gates/materials.ok — "
                f"须用户「材料已齐」后执行 {cli} gate materials"
            )
            return errors
        mode = gate.get("mode", "file")
        if mode == "na":
            if not gate.get("reason"):
                errors.append("绝对门禁：materials.ok mode=na 须含 reason")
            return errors
        raw = gate.get("materials", "").strip()
        if not raw:
            errors.append("绝对门禁：materials.ok 缺少 materials= 路径")
            return errors
        path = self.ctx.resolve_in_repo(raw)
        if not path.is_file():
            errors.append(f"绝对门禁：materials 文件不存在 — {raw}")
        state = self.read_workflow_state()
        state_mat = state.get("materials", "")
        if state_mat and state_mat not in ("na", "n/a") and state_mat != raw:
            errors.append(
                "绝对门禁：materials.ok 与 workflow_state.materials 不一致 — "
                f"stamp={raw!r} state.materials={state_mat!r}"
            )
        return errors

    def validate_materials_for_plan(self, plan_path: Path | None) -> list[str]:
        errors = self.validate_materials_stamp()
        if plan_path is None or not plan_path.is_file():
            return errors
        text = plan_path.read_text(encoding="utf-8")
        type_m = re.search(r"\*\*类型\*\*[：:]\s*(.+)", text)
        type_val = type_m.group(1).strip() if type_m else ""
        gate = self.parse_gate_stamp(self.materials_gate) or {}
        if "新功能" in type_val and gate.get("mode") == "na":
            errors.append(
                f"{plan_path.name}: 类型=新功能 禁止 materials.ok mode=na — "
                f"须 {self.ctx.cli_name} gate materials --materials <path>"
            )
        return errors

    def validate_plan_stamp(self) -> list[str]:
        errors: list[str] = []
        state = self.read_workflow_state()
        plan_path = self.resolve_plan_path(state)
        if plan_path is None:
            errors.append("绝对门禁：workflow_state.plan 未填写 — 无规划禁止写业务代码")
        elif not plan_path.is_file():
            errors.append(f"绝对门禁：plan 文件不存在 — {state.get('plan')}")
        gate = self.parse_gate_stamp(self.plan_gate)
        if gate is None:
            errors.append(
                f"绝对门禁：缺少 {self.ctx.pipeline_relpath}/.gates/plan.ok — "
                "须用户「确认规划」后执行 gate plan"
            )
        elif plan_path is not None:
            errors.extend(self._stamp_plan_matches_state(gate, state))
        return errors

    def validate_test_stamp(self) -> list[str]:
        errors = self.validate_plan_stamp()
        state = self.read_workflow_state()
        test_path = self.resolve_test_plan_path(state)
        if test_path is None:
            errors.append("绝对门禁：workflow_state.test_plan 未填写 — 须 Test 落 test-plan")
        elif not test_path.is_file():
            errors.append(f"绝对门禁：test-plan 不存在 — {state.get('test_plan')}")
        gate = self.parse_gate_stamp(self.test_gate)
        if gate is None:
            errors.append(
                f"绝对门禁：缺少 {self.ctx.pipeline_relpath}/.gates/test.ok — "
                "须 gate test 绿后再「可以开始」"
            )
        else:
            errors.extend(self._stamp_plan_matches_state(gate, state))
            state_tp = state.get("test_plan", "")
            gated_tp = gate.get("test_plan", "")
            if gated_tp != state_tp:
                errors.append(
                    "绝对门禁：test.ok 与 workflow_state.test_plan 不一致 — "
                    f"test.ok={gated_tp!r} state.test_plan={state_tp!r}"
                )
        return errors

    def validate_code_stamp(self, *, step: int) -> list[str]:
        errors = self.validate_test_stamp()
        state = self.read_workflow_state()
        gate = self.parse_gate_stamp(self.code_gate)
        if gate is None:
            errors.append(
                f"绝对门禁：缺少 {self.ctx.pipeline_relpath}/.gates/code.ok — "
                f"须用户「可以开始」后执行 gate start --step {step}"
            )
            return errors
        errors.extend(self._stamp_plan_matches_state(gate, state))
        gated_step = gate.get("step", "")
        if str(gated_step) != str(step):
            errors.append(
                "绝对门禁：code.ok step 与 workflow_state.step 不一致 — "
                f"code.ok step={gated_step!r} state.step={step}"
            )
        return errors

    def validate_src_test_write(self) -> list[str]:
        """写 tests/** 前：须 plan.ok（确认规划）。"""
        return self.validate_plan_stamp()

    def validate_src_business_write(self, *, step: int) -> list[str]:
        """写业务码/迁移前：须 plan + test + code stamp。"""
        return self.validate_code_stamp(step=step)

    def validate_workflow_state_content(self, text: str) -> list[str]:
        errors: list[str] = []
        new_state = parse_state_yaml(text)
        new_phase = new_state.get("phase", "STEP0")
        if new_phase in ("PLANNING", "CAN_TEST", "CAN_CODE", "DELIVERY"):
            errors.extend(self.validate_materials_stamp())
        if new_phase in ("CAN_TEST", "CAN_CODE", "DELIVERY"):
            errors.extend(self.validate_plan_stamp())
        if new_phase in ("CAN_CODE", "DELIVERY"):
            errors.extend(self.validate_test_stamp())
        if new_phase == "CAN_CODE":
            try:
                step_n = int(new_state.get("step", "1") or "1")
            except ValueError:
                errors.append(f"绝对门禁：workflow_state step 非法 — {new_state.get('step')!r}")
                step_n = 1
            errors.extend(self.validate_code_stamp(step=step_n))
        return errors

    def validate_plan_confirmed(self, *, require_phase_min: str = "CAN_TEST") -> list[str]:
        errors = self.validate_materials_stamp()
        errors.extend(self.validate_plan_stamp())
        state = self.read_workflow_state()
        phase = state.get("phase", "STEP0")
        if phase in BLOCKED_WITHOUT_PLAN:
            errors.append(
                f"绝对门禁：phase={phase} — 须 Step0 后「确认规划」+ gate plan，禁止跳过"
            )
        if require_phase_min in PHASE_ORDER and phase in PHASE_ORDER:
            if PHASE_ORDER.index(phase) < PHASE_ORDER.index(require_phase_min):
                errors.append(
                    f"绝对门禁：phase={phase} 未达到 {require_phase_min} — "
                    "须按关键词顺序：材料已齐 → gate materials → 确认规划 → gate plan → "
                    "gate test → 可以开始 → gate start"
                )
        return errors

    def stamp_status(self) -> dict[str, bool]:
        return {
            "materials": self.materials_gate.is_file(),
            "plan": self.plan_gate.is_file(),
            "test": self.test_gate.is_file(),
            "code": self.code_gate.is_file(),
        }


def parse_state_yaml(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for key in ("phase", "agent", "step", "plan", "test_plan", "materials"):
        m = re.search(rf"^{key}:\s*(.*)$", text, re.MULTILINE)
        if not m:
            continue
        value = m.group(1).strip()
        if key == "materials" and value.lower() in ("na", "n/a"):
            out[key] = "na"
            continue
        if value and value not in EMPTY_PLAN_TOKENS:
            out[key] = value
    return out


def format_gate_errors(errors: list[str]) -> str:
    return " | ".join(errors)

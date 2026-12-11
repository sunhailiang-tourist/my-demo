"""Dev → Test → Verify 联动门禁。

作用：step_chain 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import re
from pathlib import Path

from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.project import ProjectContext

CONCLUSION_RE = re.compile(r"结论[：:]\s*(通过|需改进|阻断|PASS|BLOCK)", re.IGNORECASE)
STEP_STOP_RE = re.compile(r"step-stop-.*-step(\d+)\.md$")
TEST_STEP_RE = re.compile(r"test-.*-step(\d+)-regression\.md$")
VERIFY_STEP_RE = re.compile(r"verify-.*-step(\d+)\.md$")


class StepChain:
    """按 plan 日期目录隔离的 Step 证据链校验。"""

    def __init__(self, ctx: ProjectContext) -> None:
        self.ctx = ctx
        self.stamps = GateStamps(ctx)

    def plan_pipeline_dir(self, state: dict[str, str] | None = None) -> Path | None:
        state = state or self.stamps.read_workflow_state()
        plan_path = self.stamps.resolve_plan_path(state)
        if plan_path is None:
            return None
        if plan_path.parent.name != "plan":
            return None
        return plan_path.parent.parent

    def _glob_in_plan(self, plan_dir: Path, pattern: str) -> list[Path]:
        return sorted(plan_dir.glob(pattern), key=lambda p: p.stat().st_mtime)

    def find_step_stop(self, step: int, plan_dir: Path | None = None) -> Path | None:
        plan_dir = plan_dir or self.plan_pipeline_dir()
        if plan_dir is None:
            return None
        hits = self._glob_in_plan(plan_dir, f"step-stop/step-stop-*-step{step}.md")
        return hits[-1] if hits else None

    def find_test_regression(self, step: int, plan_dir: Path | None = None) -> Path | None:
        plan_dir = plan_dir or self.plan_pipeline_dir()
        if plan_dir is None:
            return None
        hits = self._glob_in_plan(plan_dir, f"test/test-*-step{step}-regression.md")
        return hits[-1] if hits else None

    def find_verify(self, step: int, plan_dir: Path | None = None) -> Path | None:
        plan_dir = plan_dir or self.plan_pipeline_dir()
        if plan_dir is None:
            return None
        hits = self._glob_in_plan(plan_dir, f"verify/verify-*-step{step}.md")
        return hits[-1] if hits else None

    def find_final_regression(self, plan_dir: Path | None = None) -> Path | None:
        plan_dir = plan_dir or self.plan_pipeline_dir()
        if plan_dir is None:
            return None
        hits = self._glob_in_plan(plan_dir, "test/test-*-final-regression.md")
        return hits[-1] if hits else None

    @staticmethod
    def read_conclusion(path: Path) -> str | None:
        text = path.read_text(encoding="utf-8")
        if "结论" not in text and "conclusion" not in text.lower():
            return None
        m = CONCLUSION_RE.search(text)
        return m.group(1).upper() if m else None

    @staticmethod
    def check_conclusion(path: Path, *, require_pass: bool) -> list[str]:
        errors: list[str] = []
        conclusion = StepChain.read_conclusion(path)
        if conclusion is None:
            errors.append(f"{path.name}: missing 结论 (通过/需改进/阻断)")
            return errors
        norm = conclusion.lower()
        if norm in ("pass",):
            norm = "通过"
        if norm in ("block",):
            norm = "阻断"
        if require_pass and norm != "通过":
            errors.append(f"{path.name}: 结论={conclusion} — 须「通过」才能继续联动链")
        return errors

    @staticmethod
    def check_step_stop_ui_gate(path: Path) -> list[str]:
        text = path.read_text(encoding="utf-8")
        if "UI字段对账" not in text and "UI 字段对账" not in text:
            return [
                f"{path.name}: 缺少「UI字段对账」自检项（第 11 项或 §4b；未命中须填 N/A）"
            ]
        return []

    @staticmethod
    def check_step_stop_runtime_evidence(path: Path) -> list[str]:
        text = path.read_text(encoding="utf-8")
        if "运行时证据" not in text:
            return [
                f"{path.name}: 缺少「运行时证据」节（须填健康检查/日志/截图路径，或 `N/A`+理由）"
                " — 税则 FT-RUNTIME-EVIDENCE"
            ]
        if re.search(r"运行时证据\s*[：:]\s*N/?A", text, re.IGNORECASE):
            return []
        if re.search(r"运行时证据[\s\S]{0,400}N/?A", text, re.IGNORECASE):
            return []
        # backend traces · frontend ceremony (vitest/playwright/activate)
        if re.search(
            r"https?://|\.png|\.jpg|/logs/|health|curl |日志|"
            r"vitest|playwright|activate\.sh|pnpm (?:test|check)|npm test",
            text,
            re.IGNORECASE,
        ):
            return []
        return [f"{path.name}: 「运行时证据」须含 N/A+理由，或可复检痕迹"]

    @staticmethod
    def check_step_stop_self_check(path: Path) -> list[str]:
        """前端仪式：step-stop 须含层界/追踪链自检表。"""
        text = path.read_text(encoding="utf-8")
        if "层界" not in text and "追踪链" not in text:
            return [
                f"{path.name}: 缺少自检表（须含层界/追踪链等项） — 税则 FT-STEP-STOP-SELF"
            ]
        if "|" not in text:
            return [f"{path.name}: 自检须为表格 — 税则 FT-STEP-STOP-SELF"]
        return []

    def _profile_ceremony(self) -> str:
        try:
            import yaml

            profile_yaml = self.ctx.profile_dir() / "profile.yaml"
            if not profile_yaml.is_file():
                return "standard"
            data = yaml.safe_load(profile_yaml.read_text(encoding="utf-8")) or {}
            return str(data.get("ceremony") or "standard")
        except OSError:
            return "standard"

    def validate_step_dev_done(self, step: int) -> list[str]:
        errors: list[str] = []
        plan_dir = self.plan_pipeline_dir()
        if plan_dir is None:
            return ["联动门禁：无法解析 plan 目录 — 须先确认规划"]
        stop = self.find_step_stop(step, plan_dir)
        if stop is None:
            errors.append(
                f"联动门禁 Step {step}：缺少 Dev step-stop "
                f"({plan_dir.name}/step-stop/step-stop-*-step{step}.md)"
            )
            return errors
        errors.extend(self.check_step_stop_ui_gate(stop))
        if self._profile_ceremony() == "web" or self.ctx.lane in ("frontend", "web"):
            errors.extend(self.check_step_stop_self_check(stop))
        errors.extend(self.check_step_stop_runtime_evidence(stop))
        return errors

    def validate_step_test_done(self, step: int, *, require_pass: bool = True) -> list[str]:
        errors: list[str] = []
        plan_dir = self.plan_pipeline_dir()
        if plan_dir is None:
            return ["联动门禁：无法解析 plan 目录 — 须先确认规划"]
        reg = self.find_test_regression(step, plan_dir)
        if reg is None:
            errors.append(
                f"联动门禁 Step {step}：缺少 Test 单步验收 "
                f"({plan_dir.name}/test/test-*-step{step}-regression.md) — "
                f"Dev 完成后须【Test·Step {step} 验收】"
            )
            return errors
        errors.extend(self.check_conclusion(reg, require_pass=require_pass))
        return errors

    def validate_step_verify_done(self, step: int, *, require_pass: bool = True) -> list[str]:
        errors: list[str] = []
        plan_dir = self.plan_pipeline_dir()
        if plan_dir is None:
            return ["联动门禁：无法解析 plan 目录 — 须先确认规划"]
        vf = self.find_verify(step, plan_dir)
        if vf is None:
            errors.append(
                f"联动门禁 Step {step}：缺少 Verify 落盘 "
                f"({plan_dir.name}/verify/verify-*-step{step}.md) — "
                f"Test 通过后须【Verify回合】Step {step}"
            )
            return errors
        errors.extend(self.check_conclusion(vf, require_pass=require_pass))
        return errors

    def validate_step_chain_closed(self, step: int, *, require_pass: bool = True) -> list[str]:
        errors: list[str] = []
        errors.extend(self.validate_step_dev_done(step))
        errors.extend(self.validate_step_test_done(step, require_pass=require_pass))
        errors.extend(self.validate_step_verify_done(step, require_pass=require_pass))
        return errors

    def validate_can_start_step_dev(self, step: int) -> list[str]:
        if step <= 1:
            return []
        return self.validate_step_chain_closed(step - 1, require_pass=True)

    @staticmethod
    def parse_step_from_pipeline_path(path: str) -> int | None:
        """从落盘文件名解析 Step 号。"""
        name = Path(path).name
        for regex in (TEST_STEP_RE, VERIFY_STEP_RE, STEP_STOP_RE):
            m = regex.match(name)
            if m:
                return int(m.group(1))
        return None

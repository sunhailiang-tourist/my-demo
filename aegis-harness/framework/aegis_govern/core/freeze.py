"""Feature Freeze 状态（S0）— 机制收尾，不再扩 kernel 表面积。

作用：freeze 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


FREEZE_VERSION = "0.1.0-freeze"
FROZEN_AT = "2026-08-03"
KERNEL_CLOSED = (
    "stamp_vertical_chain",
    "policy_engine_pdr",
    "evidence_merkle_bom",
    "g1_g7",
    "h1_h15",
)
ALLOWED_DELTA = (
    "packs_profiles",
    "redteam_cases",
    "contract_adapters",
    "docs_templates",
    "security_fixes",
    "solo_closure_o1_o7",
    "reach_radius_r1_r4",
    "policy_path_unification",  # MCP/hook/CI 共用 PolicyEngine；不改 stamp 语义
    "usability_navigation",  # solo/next/doctor/deny hints；不改步步流
    "shim_tree_removal",  # 拆除顶层镜像；唯一 core/config/cli 导入；不改 stamp
)
FORBIDDEN_DELTA = (
    "new_gap_mechanism_tables",
    "self_built_sandbox_orchestrator",
    "fake_asi05_full",
    "unique_trustworthy_marketing_without_cab",
    "endless_solo_gap_rounds_after_closure",
    "breaking_step_flow_stamp_chain",
)


@dataclass(frozen=True)
class FreezeStatus:
    frozen: bool
    version: str
    frozen_at: str
    kernel_closed: tuple[str, ...]
    allowed: tuple[str, ...]
    forbidden: tuple[str, ...]
    next: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_text(self) -> str:
        lines = [
            f"Aegis Feature Freeze: {'ACTIVE' if self.frozen else 'inactive'}",
            f"  version: {self.version}",
            f"  since:   {self.frozen_at}",
            f"  doc:     framework/docs/FEATURE-FREEZE.md",
            "",
            "Kernel closed:",
            *[f"  - {x}" for x in self.kernel_closed],
            "",
            "Still allowed:",
            *[f"  - {x}" for x in self.allowed],
            "",
            "Forbidden:",
            *[f"  - {x}" for x in self.forbidden],
            "",
            f"Next: {self.next}",
        ]
        return "\n".join(lines)


def freeze_status() -> FreezeStatus:
    return FreezeStatus(
        frozen=True,
        version=FREEZE_VERSION,
        frozen_at=FROZEN_AT,
        kernel_closed=KERNEL_CLOSED,
        allowed=ALLOWED_DELTA,
        forbidden=FORBIDDEN_DELTA,
        next="REACH-RADIUS · SOLO-CLOSURE · dogfood(S3) · ONE-PERSON-LOOP",
    )


# 禁止在 core/ 新增的顶层机制包名（机械 Freeze 门禁用）
FORBIDDEN_NEW_CORE_PACKAGES = frozenset(
    {
        "gap",
        "gaps",
        "mechanism_table",
        "sandbox_orch",
        "sandbox_orchestrator",
        "agent_loop",
        "orchestrator",
    }
)


def kernel_layout_errors(core_dir: Path | None = None) -> list[str]:
    """若 core/ 下出现 Freeze 禁止的新机制包目录，返回错误。"""
    from aegis_govern.core.registry import CORE_MODULES

    root = core_dir or Path(__file__).resolve().parent
    allowed_dirs = {m.name for m in CORE_MODULES} | {"__pycache__"}
    known_files = {
        "advance.py",
        "behaviour.py",
        "benchmark.py",
        "ceremony.py",
        "certify.py",
        "circuit.py",
        "coherence.py",
        "credential.py",
        "freeze.py",
        "gateway.py",
        "guardian.py",
        "halt.py",
        "hosting.py",
        "identity.py",
        "independence.py",
        "instinct.py",
        "loop.py",
        "monitoring.py",
        "operating_model.py",
        "phase.py",
        "policy_export.py",
        "project.py",
        "reach.py",
        "registry.py",
        "reversibility.py",
        "solo.py",
        "taxonomy.py",
        "telemetry.py",
        "trust.py",
        "usability.py",
        "feedback.py",
        "flow_view.py",
        "agent_infer.py",
        "trajectory.py",
        "host_contract.py",
        "heal.py",
        "capability.py",
        "lane_deps.py",
        "scenarios.py",
        "__init__.py",
        "README.md",
    }
    errs: list[str] = []
    if not root.is_dir():
        return ["core dir missing"]
    for child in root.iterdir():
        name = child.name
        if name.startswith(".") or name in known_files or name == "__pycache__":
            continue
        if child.is_dir():
            pkg = name
            if pkg in FORBIDDEN_NEW_CORE_PACKAGES:
                errs.append(f"forbidden core package: {pkg}")
            elif pkg not in allowed_dirs:
                errs.append(
                    f"unregistered core package dir: {pkg} "
                    "(Feature Freeze — register via RFC or use packs/profiles)"
                )
    return errs

"""能力面声明 — 版本与已硬化能力诚实对齐（P2）。"""

from __future__ import annotations

from typing import Any

# 与 pip/包版本同步；硬化面变更时递增
CAPABILITY_VERSION = "0.5.2"

HARDENED = (
    "stamp_vertical_chain",
    "policy_engine_stages",
    "pdr_evidence_chain",
    "mcp_policy_engine_parity",
    "solo_hotfix_drive",
    "trajectory_export",
    "host_contract_v1",
    "sensor_heal",
    "redteam_handler_registry",
    "conformance_he_whe",
    "lane_depends_on",
    "evidence_verify_strict",
    "hitl_delete_standard",
    "skill_activate_gate",
    "mcp_tools_stamps",
    "standard_pr_arch_diff",
    "plan_fill_skeletons",
    "decision_path_unit_tests",
    "scale_dual_lane_pr_diff",
    "hookd_daemon_default",
    "daily_drive_four_verbs",
    "gatestamps_mtime_cache",
)

EXPERIMENTAL = (
    "instinct_evolve",
    "monitoring_pack_export",
    "peer_benchmark_matrix",
    "cab_bundle",
)

NON_GOALS = (
    "agent_loop",
    "self_built_sandbox_orchestrator",
    "model_routing",
    "auto_write_stamps",
)


def capability_surface() -> dict[str, Any]:
    return {
        "aegis_version": CAPABILITY_VERSION,
        "hardened": list(HARDENED),
        "experimental": list(EXPERIMENTAL),
        "non_goals": list(NON_GOALS),
        "daily_drive": ["solo", "next", "go", "check"],
        "scenarios": ["hotfix-solo", "pr-team", "regulated-delivery"],
    }

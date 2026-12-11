"""Host Capability 契约 — 执行 harness 与控制面的双向接口（不编排 Agent）。

作用：声明/探测 Cursor·Claude·Codex·OpenHands·CI 适配能力版本。
业务关联：P2 meta-control-plane · adapters。
上游：templates/hooks · config/adapters
下游：aegisctl host check · doctor · certify
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from aegis_govern.core.project import ProjectContext

HOST_CONTRACT_VERSION = "1.0.0"
REQUIRED_CAPABILITIES = (
    "write_intercept",
    "policy_engine",
    "stamp_respect",
    "session_id",
)


@dataclass
class HostAdapterStatus:
    id: str
    present: bool
    path: str | None
    capabilities: list[str] = field(default_factory=list)
    detail: str = ""


@dataclass
class HostContractReport:
    contract_version: str
    ok: bool
    adapters: list[HostAdapterStatus]
    missing_required: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _probe(ctx: ProjectContext) -> list[HostAdapterStatus]:
    items: list[HostAdapterStatus] = []
    cursor = ctx.root / ".cursor" / "hooks" / "protect-paths.py"
    aegis_cursor = ctx.aegis_dir / "cursor" / "hooks" / "protect-paths.py"
    cur_ok = cursor.is_file() or aegis_cursor.is_file()
    items.append(
        HostAdapterStatus(
            id="cursor",
            present=cur_ok,
            path=str(cursor if cursor.is_file() else aegis_cursor) if cur_ok else None,
            capabilities=["write_intercept", "shell_intercept", "policy_engine", "stamp_respect"],
            detail="preToolUse protect-paths",
        )
    )
    claude = ctx.root / ".claude" / "hooks" / "protect-paths.py"
    items.append(
        HostAdapterStatus(
            id="claude",
            present=claude.is_file(),
            path=str(claude) if claude.is_file() else None,
            capabilities=["write_intercept", "policy_engine", "stamp_respect"],
            detail="Claude Code PreToolUse",
        )
    )
    codex = ctx.aegis_dir / "codex" / "aegis_write_gate.py"
    items.append(
        HostAdapterStatus(
            id="codex",
            present=codex.is_file(),
            path=str(codex) if codex.is_file() else None,
            capabilities=["write_intercept", "policy_engine", "stamp_respect"],
            detail="Codex write gate",
        )
    )
    # OpenHands / CI are library adapters — always "capability present" if importable
    try:
        from aegis_govern.config.adapters.openhands import OpenHandsAdapter  # noqa: F401
        from aegis_govern.config.adapters.ci import CiAdapter  # noqa: F401

        items.append(
            HostAdapterStatus(
                id="openhands",
                present=True,
                path="aegis_govern.config.adapters.openhands",
                capabilities=["write_intercept", "policy_engine", "stamp_respect", "session_id"],
                detail="runtime Action adapter",
            )
        )
        items.append(
            HostAdapterStatus(
                id="ci",
                present=True,
                path="aegis_govern.config.adapters.ci",
                capabilities=["write_intercept", "policy_engine", "stamp_respect"],
                detail="batch path evaluate",
            )
        )
    except Exception as exc:  # noqa: BLE001
        items.append(
            HostAdapterStatus(
                id="openhands",
                present=False,
                path=None,
                detail=str(exc),
            )
        )
    return items


def write_host_contract(ctx: ProjectContext) -> Path:
    """落盘 .aegis/host-contract.json（契约声明，非执行）。"""
    path = ctx.aegis_dir / "host-contract.json"
    ctx.aegis_dir.mkdir(parents=True, exist_ok=True)
    body = {
        "schema": "aegis.host_contract.v1",
        "version": HOST_CONTRACT_VERSION,
        "required_capabilities": list(REQUIRED_CAPABILITIES),
        "policy_surface": "PolicyEngine",
        "stamp_chain": ["materials.ok", "plan.ok", "test.ok", "code.ok"],
        "non_goals": ["agent_loop", "sandbox_orchestrator", "model_routing"],
        "adapters": ["cursor", "claude", "codex", "openhands", "ci"],
    }
    path.write_text(json.dumps(body, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def check_host_contract(ctx: ProjectContext) -> HostContractReport:
    if not (ctx.aegis_dir / "host-contract.json").is_file():
        write_host_contract(ctx)
    adapters = _probe(ctx)
    # 至少一条 IDE hook 具备 write_intercept
    ide = [a for a in adapters if a.id in ("cursor", "claude", "codex") and a.present]
    errors: list[str] = []
    missing: list[str] = []
    if not ide:
        errors.append("no IDE write_intercept hook (cursor/claude/codex)")
        missing.append("write_intercept")
    # union capabilities from present adapters
    caps: set[str] = set()
    for a in adapters:
        if a.present:
            caps.update(a.capabilities)
    for req in REQUIRED_CAPABILITIES:
        if req not in caps and req != "session_id":
            # session_id may come from env; soft
            if req not in caps:
                missing.append(req)
    # session_id soft: present if openhands or env
    if "session_id" not in caps:
        import os

        if os.environ.get("AEGIS_SESSION_ID") or os.environ.get("AEGIS_HUMAN"):
            caps.add("session_id")
        else:
            missing.append("session_id")
    ok = not errors and "write_intercept" in caps and "policy_engine" in caps
    return HostContractReport(
        contract_version=HOST_CONTRACT_VERSION,
        ok=ok,
        adapters=adapters,
        missing_required=sorted(set(missing)),
        errors=errors,
    )


def multi_host_consistency_errors(ctx: ProjectContext) -> list[str]:
    """多宿主：hooks 必须都能到达同一 PolicyEngine 语义（文件存在性检查）。"""
    errs: list[str] = []
    rep = check_host_contract(ctx)
    present_ide = [a.id for a in rep.adapters if a.id in ("cursor", "claude") and a.present]
    if len(present_ide) >= 2:
        # both present — OK for consistency; warn if only one of dual solo expected
        pass
    if not any(a.present for a in rep.adapters if a.id == "cursor"):
        errs.append("multi-host: cursor hook missing — policy surface incomplete for Cursor")
    # contract file must declare single policy surface
    path = ctx.aegis_dir / "host-contract.json"
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if data.get("policy_surface") != "PolicyEngine":
                errs.append("host-contract policy_surface must be PolicyEngine")
        except json.JSONDecodeError:
            errs.append("host-contract.json invalid JSON")
    return errs

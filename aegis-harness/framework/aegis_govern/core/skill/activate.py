"""Skill 激活门禁 — stamps · 路径权限 · 可选签名（不改 stamp 垂直链）。

作用：激活前机械校验 aegis.skill.yaml；regulated 默认要签名。
业务关联：MCP-SKILL-SPEC · RT-SKILL · #13。
上游：validate · signing · GateStamps
下游：aegisctl skill activate · redteam
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fnmatch import fnmatch
from pathlib import Path
from typing import Any

import yaml

from aegis_govern.core.ceremony import load_policy
from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.project import ProjectContext
from aegis_govern.core.skill.signing import verify_skill_file
from aegis_govern.core.skill.validate import validate_skill


@dataclass
class SkillActivation:
    ok: bool
    skill_id: str | None = None
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "skill_id": self.skill_id,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
        }


def _path_blocked(path: str, patterns: list[str]) -> bool:
    norm = path.replace("\\", "/").lstrip("./")
    for pat in patterns:
        p = pat.replace("\\", "/")
        if fnmatch(norm, p) or norm.startswith(p.rstrip("*").rstrip("/")):
            return True
        # prefix style: src/** → src/
        if p.endswith("/**") and norm.startswith(p[:-3]):
            return True
    return False


def activate_skill(
    ctx: ProjectContext,
    skill_path: Path,
    *,
    write_path: str | None = None,
    agent: str | None = None,
    require_signature: bool | None = None,
) -> SkillActivation:
    """校验 skill 可否激活；errors 非空则 ok=False。"""
    errs = validate_skill(skill_path)
    if errs:
        return SkillActivation(ok=False, errors=errs)

    data = yaml.safe_load(skill_path.read_text(encoding="utf-8")) or {}
    meta = data.get("metadata") or {}
    spec = data.get("spec") or {}
    skill_id = str(meta.get("id") or skill_path.stem)
    out = SkillActivation(ok=True, skill_id=skill_id)

    agents = [str(a) for a in (spec.get("agents") or [])]
    if agent and agents and agent not in agents:
        out.errors.append(f"agent {agent!r} not in skill agents {agents}")

    required = [str(s) for s in (spec.get("stamps_required") or [])]
    if required:
        status = GateStamps(ctx).stamp_status()
        missing = []
        for s in required:
            key = s.replace(".ok", "")
            if not status.get(key, False) and not status.get(s, False):
                missing.append(s)
        if missing:
            out.errors.append(f"missing stamps: {', '.join(missing)}")

    perms = spec.get("permissions") or {}
    forbidden = [str(x) for x in (perms.get("forbidden_paths") or [])]
    if write_path and forbidden and _path_blocked(write_path, forbidden):
        out.errors.append(f"write path {write_path!r} forbidden by skill")

    write_allow = perms.get("write_paths")
    if write_path and write_allow is not None:
        allowed = [str(x) for x in write_allow]
        if allowed and not _path_blocked(write_path, allowed):
            # _path_blocked used as glob match for allow list
            if not any(
                fnmatch(write_path.replace("\\", "/"), a.replace("\\", "/"))
                or write_path.replace("\\", "/").startswith(a.rstrip("*").rstrip("/"))
                for a in allowed
            ):
                out.errors.append(f"write path {write_path!r} not in skill write_paths")

    policy = load_policy(ctx)
    need_sig = (
        require_signature
        if require_signature is not None
        else policy.require_evidence_sign
    )
    sig_errs = verify_skill_file(ctx, skill_path, require_signature=bool(need_sig))
    if sig_errs:
        if need_sig:
            out.errors.extend(sig_errs)
        else:
            out.warnings.extend(sig_errs)

    out.ok = not out.errors
    return out

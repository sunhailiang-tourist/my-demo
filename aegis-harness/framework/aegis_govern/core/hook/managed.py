"""Managed hooks 策略 + CI 旁证（G2）。

作用：组织级声明「必须启用的 hook」；CI/doctor 核验存在性与完整性哈希。
业务关联：Claude/Codex managed hooks · regulated fail-closed。
上游：.aegis/managed-hooks.yaml · config.managed_hooks
下游：doctor · certify · gate red-team · PolicyEngine（可选 enforce）
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from aegis_govern.core.project import ProjectContext


@dataclass
class ManagedHookSpec:
    id: str
    path: str
    required: bool = True
    sha256: str | None = None


@dataclass
class ManagedHooksReport:
    ok: bool
    enforced: bool
    missing: list[str] = field(default_factory=list)
    hash_mismatch: list[str] = field(default_factory=list)
    present: list[str] = field(default_factory=list)
    attestation_path: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "enforced": self.enforced,
            "missing": self.missing,
            "hash_mismatch": self.hash_mismatch,
            "present": self.present,
            "attestation_path": self.attestation_path,
        }


def managed_hooks_file(ctx: ProjectContext) -> Path:
    return ctx.aegis_dir / "managed-hooks.yaml"


def default_specs(ctx: ProjectContext) -> list[ManagedHookSpec]:
    return [
        ManagedHookSpec(
            id="protect-paths",
            path=".cursor/hooks/protect-paths.py",
            required=True,
        ),
        ManagedHookSpec(
            id="protect-paths-aegis",
            path=".aegis/cursor/hooks/protect-paths.py",
            required=False,
        ),
    ]


def load_specs(ctx: ProjectContext) -> tuple[list[ManagedHookSpec], bool]:
    """返回 (specs, enforce)。"""
    enforce = False
    specs = default_specs(ctx)
    path = managed_hooks_file(ctx)
    data: dict[str, Any] = {}
    if path.is_file():
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    elif ctx.config_file.is_file():
        cfg = yaml.safe_load(ctx.config_file.read_text(encoding="utf-8")) or {}
        data = cfg.get("managed_hooks") or {}
        if not isinstance(data, dict):
            data = {}

    if data.get("enforce") is not None:
        enforce = bool(data["enforce"])
    hooks = data.get("hooks")
    if isinstance(hooks, list) and hooks:
        specs = []
        for h in hooks:
            if not isinstance(h, dict):
                continue
            specs.append(
                ManagedHookSpec(
                    id=str(h.get("id") or h.get("path") or "hook"),
                    path=str(h.get("path") or ""),
                    required=bool(h.get("required", True)),
                    sha256=str(h["sha256"]) if h.get("sha256") else None,
                )
            )
    # regulated pack / ceremony → default enforce warn via caller
    return specs, enforce


def _sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_managed_hooks(ctx: ProjectContext, *, enforce: bool | None = None) -> ManagedHooksReport:
    specs, cfg_enforce = load_specs(ctx)
    do_enforce = cfg_enforce if enforce is None else enforce
    missing: list[str] = []
    mismatch: list[str] = []
    present: list[str] = []

    for spec in specs:
        if not spec.path:
            continue
        target = ctx.root / spec.path
        # either host hook OR aegis copy satisfies protect-paths family
        if spec.id in ("protect-paths", "protect-paths-cursor") and not target.is_file():
            alt = ctx.aegis_dir / "cursor" / "hooks" / "protect-paths.py"
            if alt.is_file():
                present.append(f"{spec.id}->{ctx.rel(alt)}")
                continue
        if spec.id in ("protect-paths-claude", "protect-paths-claude-host") and not target.is_file():
            alt = ctx.aegis_dir / "claude" / "hooks" / "protect-paths.py"
            if alt.is_file():
                present.append(f"{spec.id}->{ctx.rel(alt)}")
                continue
        if not target.is_file():
            if spec.required:
                missing.append(spec.path)
            continue
        present.append(spec.path)
        if spec.sha256:
            got = _sha_file(target)
            if got != spec.sha256:
                mismatch.append(f"{spec.path} expected={spec.sha256[:12]}… got={got[:12]}…")

    structural_ok = not missing and not mismatch
    # enforce=false：不阻断（CI/doctor 仍可 WARN）；enforce=true：结构必须绿
    ok = structural_ok if do_enforce else True
    att_path = None
    att = {
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ok": structural_ok,
        "gate_ok": ok,
        "present": present,
        "missing": missing,
        "hash_mismatch": mismatch,
        "enforced": do_enforce,
    }
    out = ctx.aegis_dir / "runtime"
    out.mkdir(parents=True, exist_ok=True)
    p = out / "hooks-attestation.json"
    p.write_text(json.dumps(att, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    att_path = str(p)

    return ManagedHooksReport(
        ok=ok,
        enforced=do_enforce,
        missing=missing,
        hash_mismatch=mismatch,
        present=present,
        attestation_path=att_path,
    )


def ensure_managed_hooks_template(ctx: ProjectContext) -> Path:
    path = managed_hooks_file(ctx)
    if path.is_file():
        return path
    ctx.aegis_dir.mkdir(parents=True, exist_ok=True)
    body = {
        "enforce": False,
        "hooks": [
            {"id": "protect-paths", "path": ".cursor/hooks/protect-paths.py", "required": True},
            {
                "id": "protect-paths-aegis",
                "path": ".aegis/cursor/hooks/protect-paths.py",
                "required": False,
            },
            {
                "id": "protect-paths-claude",
                "path": ".claude/hooks/protect-paths.py",
                "required": False,
            },
        ],
    }
    path.write_text(yaml.safe_dump(body, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return path

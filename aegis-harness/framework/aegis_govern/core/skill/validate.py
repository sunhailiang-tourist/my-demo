"""aegis.skill.yaml 校验。

作用：validate 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

REQUIRED_TOP = ("apiVersion", "kind", "metadata", "spec")
REQUIRED_META = ("id", "version", "summary")
REQUIRED_SPEC = ("agents", "stamps_required", "permissions")


def validate_skill(path: Path) -> list[str]:
    errors: list[str] = []
    if not path.is_file():
        return [f"skill file not found: {path}"]
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        return ["skill root must be mapping"]

    for key in REQUIRED_TOP:
        if key not in data:
            errors.append(f"missing top-level {key}")

    meta: dict[str, Any] = data.get("metadata") or {}
    for key in REQUIRED_META:
        if key not in meta:
            errors.append(f"missing metadata.{key}")

    spec: dict[str, Any] = data.get("spec") or {}
    for key in REQUIRED_SPEC:
        if key not in spec:
            errors.append(f"missing spec.{key}")

    agents = spec.get("agents")
    if agents is not None and not isinstance(agents, list):
        errors.append("spec.agents must be list")

    perms: dict[str, Any] = spec.get("permissions") or {}
    forbidden = perms.get("forbidden_paths")
    if forbidden is not None and not isinstance(forbidden, list):
        errors.append("spec.permissions.forbidden_paths must be list")

    if data.get("apiVersion") != "aegis.dev/v1":
        errors.append("apiVersion must be aegis.dev/v1")
    if data.get("kind") != "Skill":
        errors.append("kind must be Skill")

    return errors

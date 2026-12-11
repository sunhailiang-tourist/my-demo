"""aegisctl skill 子命令。

作用：skill_cmd 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import sys
from pathlib import Path

from aegis_govern.core.project import ProjectContext
from aegis_govern.core.skill.activate import activate_skill
from aegis_govern.core.skill.signing import sign_skill_file, verify_skill_file
from aegis_govern.core.skill.validate import validate_skill


def skill_validate(path: Path, ctx: ProjectContext | None = None) -> int:
    errors = validate_skill(path)
    if ctx is not None:
        errors.extend(verify_skill_file(ctx, path))
    if errors:
        print(f"Skill validate FAILED: {path}", file=sys.stderr)
        for e in errors:
            print(f"  {e}", file=sys.stderr)
        return 1
    print(f"Skill validate OK: {path}")
    return 0


def skill_activate(
    ctx: ProjectContext,
    path: Path,
    *,
    write_path: str | None = None,
    agent: str | None = None,
) -> int:
    res = activate_skill(ctx, path, write_path=write_path, agent=agent)
    for w in res.warnings:
        print(f"  warn: {w}")
    if not res.ok:
        print(f"Skill activate FAILED: {path}", file=sys.stderr)
        for e in res.errors:
            print(f"  {e}", file=sys.stderr)
        return 1
    print(f"Skill activate OK: {res.skill_id or path}")
    return 0


def skill_sign(ctx: ProjectContext, path: Path) -> int:
    errs = validate_skill(path)
    if errs:
        print(f"Skill sign FAILED (validate): {path}", file=sys.stderr)
        for e in errs:
            print(f"  {e}", file=sys.stderr)
        return 1
    side = sign_skill_file(ctx, path)
    print(f"Skill signed: {side}")
    return 0

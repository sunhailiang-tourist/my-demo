#!/usr/bin/env python3
"""Cursor postToolUse：业务路径编辑后强传感器（L4 P1 · Aegis 通用）。

作用：调用 aegis_govern.core.hook.sensor，把 py_compile/ruff 结果注入 Agent 上下文。
上游：.cursor/hooks.json postToolUse
下游：Agent 下一轮；税则 FT-SENSOR-LINT
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

# 向上查找消费方仓库根（含 .aegis/config.yaml）
def _find_root(start: Path) -> Path:
    for directory in (start, *start.parents):
        if (directory / ".aegis" / "config.yaml").is_file():
            return directory
    return start.parents[2]


ROOT = _find_root(Path(__file__).resolve())
sys.path.insert(0, str(ROOT / ".venv" / "lib" / "python3.11" / "site-packages"))
sys.path.insert(0, str(ROOT))

try:
    from aegis_govern.core.hook.sensor import is_business_path, scoped_check
    from aegis_govern.core.project import ProjectContext
except ImportError:
    # editable install 或 pip install aegis-govern
    import importlib.util

    pkg = importlib.util.find_spec("aegis_govern")
    if pkg and pkg.origin:
        sys.path.insert(0, str(Path(pkg.origin).parents[2]))
    from aegis_govern.core.hook.sensor import is_business_path, scoped_check
    from aegis_govern.core.project import ProjectContext


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        print("{}")
        return

    tool_input = payload.get("tool_input") or payload.get("arguments") or {}
    path = ""
    if isinstance(tool_input, dict):
        path = str(tool_input.get("path") or tool_input.get("file_path") or "")

    norm = path.replace("\\", "/").lstrip("./")
    try:
        abs_p = Path(norm)
        if abs_p.is_absolute():
            norm = str(abs_p.resolve().relative_to(ROOT)).replace("\\", "/")
    except (ValueError, OSError):
        pass

    ctx = ProjectContext.discover(ROOT)
    parts: list[str] = []

    # plan 保存即时反馈（不写 stamp）
    try:
        from aegis_govern.core.plan.spec import PlanSpec

        plan_msg = PlanSpec(ctx).feedback_on_edit(norm)
        if plan_msg:
            parts.append(plan_msg)
    except Exception:  # noqa: BLE001
        pass

    if is_business_path(ctx, norm):
        _ok, msg = scoped_check(ctx, norm)
        if msg:
            parts.append(msg)

    if not parts:
        print("{}")
        return
    print(json.dumps({"additional_context": "\n\n".join(parts)}, ensure_ascii=False))


if __name__ == "__main__":
    main()

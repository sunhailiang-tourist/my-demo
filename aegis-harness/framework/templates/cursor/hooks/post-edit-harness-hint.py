#!/usr/bin/env python3
"""Cursor postToolUse：业务路径编辑后软提示跑 harness auto（L4 可选）。

强传感器见 post-edit-sensor.py；本 hook 仅注入「建议跑 harness」提示。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def _find_root(start: Path) -> Path:
    for directory in (start, *start.parents):
        if (directory / ".aegis" / "config.yaml").is_file():
            return directory
    return start.parents[2] if len(start.parents) > 2 else start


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
        from aegis_govern.core.hook.sensor import is_business_path
        from aegis_govern.core.project import ProjectContext

        root = _find_root(Path(__file__).resolve())
        ctx = ProjectContext.discover(root)
        if not is_business_path(ctx, norm):
            print("{}")
            return
        cli = ctx.cli_name
    except Exception:
        if not (norm.endswith(".py") and ("/src/" in f"/{norm}" or norm.startswith("src/"))):
            print("{}")
            return
        cli = "aegisctl"

    msg = f"【Harness】已编辑业务路径 `{norm}` → 建议运行：`{cli} harness --tier auto`"
    print(json.dumps({"additional_context": msg}, ensure_ascii=False))


if __name__ == "__main__":
    main()

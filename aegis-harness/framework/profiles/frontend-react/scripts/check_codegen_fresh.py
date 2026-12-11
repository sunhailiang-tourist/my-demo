#!/usr/bin/env python3
"""Codegen freshness gate — yaml-driven（缺配置则 skip OK）。

配置（.aegis/frontend-harness.yaml）::

  codegen:
    command: "pnpm codegen:api"
    output: "src/api/generated"
"""

from __future__ import annotations

import shlex
import subprocess
import sys
from pathlib import Path

from _aegis_root import load_frontend_harness, project_root


def _git_dirty(root: Path, rel: str) -> list[str]:
    try:
        r = subprocess.run(
            ["git", "status", "--porcelain", "--", rel],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
    except OSError:
        return []
    if r.returncode != 0:
        return []
    return [ln for ln in r.stdout.splitlines() if ln.strip()]


def main() -> int:
    root = project_root()
    cfg = load_frontend_harness(root)
    section = cfg.get("codegen") or {}
    command = section.get("command")
    output = section.get("output")
    if not command or not output:
        print("codegen_fresh SKIP (no codegen.command + codegen.output)")
        return 0

    out_rel = str(output).replace("\\", "/")
    cmd = shlex.split(str(command)) if isinstance(command, str) else list(command)
    print(f"codegen_fresh: running {cmd!r}")
    result = subprocess.run(cmd, cwd=root)
    if result.returncode != 0:
        print(f"codegen_fresh FAIL: command exit {result.returncode}", file=sys.stderr)
        return 1

    dirty = _git_dirty(root, out_rel)
    if dirty:
        print(
            f"codegen_fresh FAIL: dirty git for {out_rel!r} after codegen — commit or regenerate",
            file=sys.stderr,
        )
        for ln in dirty:
            print(f"  {ln}", file=sys.stderr)
        return 1

    print(f"OK: codegen fresh ({out_rel})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

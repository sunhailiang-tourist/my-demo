#!/usr/bin/env python3
"""Resource chain gate — yaml-driven（缺配置则 skip OK）。

配置（.aegis/frontend-harness.yaml）::

  resource_chain:
    module_dirs:
      - "src/pages"
    required_siblings:
      - "contracts/README.md"
      - "index.tsx"

每个 module_dirs 下的一级子目录视为一个 module，须含 required_siblings。
"""

from __future__ import annotations

import sys
from pathlib import Path

from _aegis_root import load_frontend_harness, project_root


def main() -> int:
    root = project_root()
    cfg = load_frontend_harness(root)
    section = cfg.get("resource_chain") or {}
    module_dirs = section.get("module_dirs")
    if not module_dirs:
        print("resource_chain SKIP (no resource_chain.module_dirs)")
        return 0

    required = [str(s) for s in (section.get("required_siblings") or [])]
    if not required:
        print("resource_chain SKIP (no resource_chain.required_siblings)")
        return 0

    errors: list[str] = []
    for raw in module_dirs:
        base = root / str(raw)
        if not base.is_dir():
            errors.append(f"module_dirs missing — {raw}")
            continue
        modules = sorted(p for p in base.iterdir() if p.is_dir())
        if not modules:
            errors.append(f"no modules under {raw}")
            continue
        for mod in modules:
            for sib in required:
                target = mod / sib
                if not target.exists():
                    rel = target.relative_to(root).as_posix()
                    errors.append(f"missing sibling — {rel}")

    if errors:
        print("resource_chain FAIL:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1
    print("OK: resource chain siblings present")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

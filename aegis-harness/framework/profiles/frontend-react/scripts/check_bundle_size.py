#!/usr/bin/env python3
"""Bundle size gate — yaml-driven（缺配置则 skip OK）。

配置（.aegis/frontend-harness.yaml）::

  bundle_size:
    dist_glob: "dist/assets/*.js"
    limits:
      vendor-react: 260000
      default: 1500000
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from _aegis_root import load_frontend_harness, project_root


def _chunk_limit(name: str, limits: dict[str, int], default: int) -> int:
    for prefix, limit in limits.items():
        if prefix == "default":
            continue
        if name.startswith(prefix) or f"-{prefix}" in name or prefix in name:
            return int(limit)
    return default


def main() -> int:
    root = project_root()
    cfg = load_frontend_harness(root)
    section = cfg.get("bundle_size") or {}
    dist_glob = section.get("dist_glob")
    limits_raw = section.get("limits")
    if not dist_glob or not limits_raw:
        print("bundle_size SKIP (no bundle_size.dist_glob + limits)")
        return 0

    limits = {str(k): int(v) for k, v in dict(limits_raw).items()}
    default_max = int(limits.get("default", 1_500_000))
    named = {k: v for k, v in limits.items() if k != "default"}

    files = sorted(root.glob(str(dist_glob)))
    if not files:
        print(f"bundle_size FAIL: no files match {dist_glob!r}", file=sys.stderr)
        return 1

    report: list[dict[str, int | str]] = []
    errors: list[str] = []
    for path in files:
        if not path.is_file():
            continue
        size = path.stat().st_size
        limit = _chunk_limit(path.name, named, default_max)
        report.append({"file": path.name, "bytes": size, "limit": limit})
        if size > limit:
            errors.append(f"{path.name}: {size} > {limit} bytes")

    print(json.dumps({"chunks": report}, ensure_ascii=False, indent=2))
    if errors:
        print("bundle_size FAIL:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print("OK: bundle size within limits")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

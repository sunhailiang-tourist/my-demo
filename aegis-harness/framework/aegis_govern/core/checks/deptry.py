"""依赖声明门禁（deptry · profile 可配置路径）。

作用：deptry 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import yaml

from aegis_govern.core.project import ProjectContext


def _deptry_paths(ctx: ProjectContext) -> list[str]:
    profile_yaml = ctx.profile_dir() / "profile.yaml"
    if profile_yaml.is_file():
        data = yaml.safe_load(profile_yaml.read_text(encoding="utf-8")) or {}
        cfg = (data.get("gate") or {}).get("deptry") or {}
        paths = cfg.get("paths")
        if paths:
            return list(paths)
    return ["src", "tests"]


def run_deptry(ctx: ProjectContext) -> int:
    paths = [p for p in _deptry_paths(ctx) if (ctx.root / p).exists()]
    if not paths:
        print("deptry: no paths — skip")
        return 0
    cmd = [
        sys.executable,
        "-m",
        "deptry",
        *paths,
        "--ignore",
        "DEP002,DEP003,DEP004,DEP005",
    ]
    print(f"\n── deptry\n  $ {' '.join(cmd)}")
    r = subprocess.run(cmd, cwd=ctx.root)
    if r.returncode != 0:
        print("\ndeptry FAILED — declare deps in pyproject.toml", file=sys.stderr)
        return 1
    print("deptry OK")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Aegis deptry gate")
    p.add_argument("--root", type=Path, default=None)
    args = p.parse_args(argv)
    ctx = ProjectContext.discover(args.root or Path.cwd())
    return run_deptry(ctx)


if __name__ == "__main__":
    raise SystemExit(main())

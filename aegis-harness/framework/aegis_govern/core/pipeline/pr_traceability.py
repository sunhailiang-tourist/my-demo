"""PR 追溯门禁：body 须含 plan 路径与 AC ID（Profile 可配置正则）。

作用：pr_traceability 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml

from aegis_govern.core.project import ProjectContext

DEFAULT_PLAN_RE = r"_aegis_pipeline/[^\s)]+/plan/plan-[^\s)]+\.md"
DEFAULT_AC_RE = r"\b[A-Z][A-Z0-9]*-\d{2}\b"


def _cfg(ctx: ProjectContext) -> dict:
    profile_yaml = ctx.profile_dir() / "profile.yaml"
    if not profile_yaml.is_file():
        return {}
    data = yaml.safe_load(profile_yaml.read_text(encoding="utf-8")) or {}
    return dict((data.get("gate") or {}).get("pr_traceability") or {})


def check_pr_body(ctx: ProjectContext, body: str) -> list[str]:
    cfg = _cfg(ctx)
    pipe = ctx.pipeline_relpath
    plan_pat = str(cfg.get("plan_re") or DEFAULT_PLAN_RE.replace("_aegis_pipeline", pipe))
    # also accept configured pipeline aliases
    alt = cfg.get("plan_re_alt")
    ac_pat = str(cfg.get("ac_re") or DEFAULT_AC_RE)
    errors: list[str] = []
    if not re.search(plan_pat, body):
        if alt and re.search(str(alt), body):
            pass
        else:
            errors.append(
                f"PR body missing plan path matching /{plan_pat}/ "
                f"(e.g. {pipe}/…/plan/plan-*.md)"
            )
    if not re.search(ac_pat, body):
        errors.append(f"PR body missing AC ID matching /{ac_pat}/ (e.g. G-01, STU-01)")
    return errors


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Aegis PR traceability gate")
    p.add_argument("--body-file", type=argparse.FileType("r", encoding="utf-8"))
    p.add_argument("--root", type=Path, default=None)
    args = p.parse_args(argv)
    ctx = ProjectContext.discover(args.root or Path.cwd())
    body = args.body_file.read() if args.body_file else sys.stdin.read()
    errors = check_pr_body(ctx, body)
    if errors:
        print("PR traceability FAILED:", file=sys.stderr)
        for e in errors:
            print(f"  {e}", file=sys.stderr)
        return 1
    print("PR traceability OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

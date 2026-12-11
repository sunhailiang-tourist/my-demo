"""PR diff 门禁：业务改动须伴随测试；Test 专 PR 不得改业务。

Profile 通过 ProjectContext.path_policy 配置 business_prefixes / test_prefixes。

Usage:
  python -m aegis_govern.core.pipeline.pr_diff --base origin/main
  aegisctl pr-diff --base origin/main

Exit 0 = pass; 1 = policy violation.

作用：pr_diff 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from aegis_govern.core.project import PathPolicy, ProjectContext


def changed_files(root: Path, base: str) -> list[str]:
    r = subprocess.run(
        ["git", "diff", "--name-only", f"{base}...HEAD"],
        cwd=root,
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        r2 = subprocess.run(
            ["git", "diff", "--name-only", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
        )
        raw = r2.stdout
    else:
        raw = r.stdout
    return [ln.strip().replace("\\", "/") for ln in raw.splitlines() if ln.strip()]


def is_business_file(path: str, policy: PathPolicy) -> bool:
    if not any(path.startswith(p) for p in policy.business_prefixes):
        return False
    if policy.business_extensions:
        return path.endswith(tuple(policy.business_extensions))
    return True


def is_test_file(path: str, policy: PathPolicy) -> bool:
    return any(path.startswith(p) for p in policy.test_prefixes)


def check_pr_diff(
    files: list[str],
    policy: PathPolicy,
    *,
    test_only_title: str | None = None,
) -> list[str]:
    """返回策略违规列表（空 = 通过）。"""
    if not files:
        return []

    business = [f for f in files if is_business_file(f, policy)]
    tests = [f for f in files if is_test_file(f, policy)]
    errors: list[str] = []

    if business and not tests:
        tp = ", ".join(policy.test_prefixes) or "tests/"
        errors.append(
            f"business files changed without test changes ({tp}) — "
            "add/regress tests or split PR"
        )

    title_flag = (test_only_title or "").strip()
    if title_flag and business:
        errors.append(f"title indicates Test-only ({title_flag}) but business files changed")

    return errors


def classify_kind(files: list[str], policy: PathPolicy) -> str:
    business = [f for f in files if is_business_file(f, policy)]
    tests = [f for f in files if is_test_file(f, policy)]
    if files and not business and tests:
        return "test-only"
    return "dev"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Aegis PR diff policy (profile-configurable)")
    p.add_argument("--base", default="origin/main")
    p.add_argument(
        "--test-only-title",
        help="PR title prefix meaning Test-only, e.g. [Test]",
    )
    p.add_argument("--root", type=Path, default=None)
    p.add_argument(
        "--files",
        nargs="*",
        default=None,
        help="显式文件列表（跳过 git；测试用）",
    )
    args = p.parse_args(argv)

    ctx = ProjectContext.discover(args.root or Path.cwd())
    files = list(args.files) if args.files is not None else changed_files(ctx.root, args.base)
    if not files:
        print("PR diff OK (no changes)")
        return 0

    errors = check_pr_diff(files, ctx.path_policy, test_only_title=args.test_only_title)
    if errors:
        print("PR diff policy FAILED:", file=sys.stderr)
        for e in errors:
            print(f"  {e}", file=sys.stderr)
        return 1

    kind = classify_kind(files, ctx.path_policy)
    print(f"PR diff OK ({kind}, {len(files)} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

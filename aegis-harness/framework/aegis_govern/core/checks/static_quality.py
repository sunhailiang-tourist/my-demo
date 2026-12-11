"""Ruff + Pyright 静态质量（可选合体 comments · Profile lint_targets）。

作用：static_quality 模块职责（见同目录 README）。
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


def _lint_targets(ctx: ProjectContext) -> list[str]:
    profile_yaml = ctx.profile_dir() / "profile.yaml"
    raw: list[str] = ["src", "tests"]
    if profile_yaml.is_file():
        data = yaml.safe_load(profile_yaml.read_text(encoding="utf-8")) or {}
        sq = (data.get("gate") or {}).get("static_quality") or {}
        targets = sq.get("lint_targets")
        if targets:
            raw = list(targets)
    # 只把存在的目录交给 ruff/pyright，避免「tests: No such file」误杀
    return [rel for rel in raw if (ctx.root / rel).exists()]


def _collect_py_files(ctx: ProjectContext, targets: list[str]) -> list[Path]:
    out: list[Path] = []
    for rel in targets:
        base = ctx.root / rel
        if base.is_dir():
            out.extend(base.rglob("*.py"))
    return out


def _run_module(module: str, args: list[str], cwd: Path, *, allow_missing: bool) -> int | None:
    r = subprocess.run(
        [sys.executable, "-m", module, *args],
        cwd=cwd,
        capture_output=True,
        text=True,
    )
    if r.returncode != 0 and "No module named" in (r.stderr or ""):
        if allow_missing:
            return None
        print(f"{module} not installed", file=sys.stderr)
        return 1
    if r.stdout:
        print(r.stdout, end="")
    if r.stderr:
        print(r.stderr, end="", file=sys.stderr)
    return r.returncode


def run_static_quality(
    ctx: ProjectContext,
    *,
    ruff_only: bool = False,
    allow_missing: bool = False,
    with_comments: bool = False,
) -> int:
    targets = _lint_targets(ctx)
    if not targets or not _collect_py_files(ctx, targets):
        print("Static quality: no Python files — skip")
        return 0

    failed = False
    for module, margs, label in [
        ("ruff", ["check", *targets], "ruff"),
        *([] if ruff_only else [("pyright", targets, "pyright")]),
    ]:
        print(f"\n── {label}")
        code = _run_module(module, margs, ctx.root, allow_missing=allow_missing)
        if code is None:
            print(f"  skip {label} (not installed)")
            continue
        if code != 0:
            failed = True

    if with_comments:
        print("\n── comments (full · CMNT-C)")
        from aegis_govern.core.checks.comment_cli import run_check

        errors, py_n = run_check(ctx, "full")
        if errors:
            failed = True
            for e in errors[:40]:
                print(f"  {e}", file=sys.stderr)
            if len(errors) > 40:
                print(f"  … +{len(errors) - 40} more", file=sys.stderr)
        else:
            print(f"  Comment gate OK ({py_n} py)")

    if failed:
        print("\nStatic quality FAILED", file=sys.stderr)
        return 1
    msg = "Static quality OK"
    if not with_comments:
        msg += " (comments skipped — use --with-comments or comment_cli --full)"
    print(f"\n{msg}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Aegis static quality")
    p.add_argument("--ruff-only", action="store_true")
    p.add_argument("--allow-missing", action="store_true")
    p.add_argument(
        "--with-comments",
        action="store_true",
        help="合体跑 comment gate --full（gate pr 用）",
    )
    p.add_argument(
        "--no-comments",
        action="store_true",
        help="显式跳过 comments（pre-commit 默认行为）",
    )
    p.add_argument("--root", type=Path, default=None)
    args = p.parse_args(argv)
    ctx = ProjectContext.discover(args.root or Path.cwd())
    with_comments = args.with_comments and not args.no_comments
    return run_static_quality(
        ctx,
        ruff_only=args.ruff_only,
        allow_missing=args.allow_missing,
        with_comments=with_comments,
    )


if __name__ == "__main__":
    raise SystemExit(main())

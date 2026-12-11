"""统一注释验收入口（CMNT-C · staged / changed / full）。

作用：commit 用 --staged；PR 用 --full；本地可选 --changed。
业务关联：编码绝对门禁注释层 · Profile gate.comments · 可选 TS/JS。
上游：checks.comments · comments_ts · comment_git
下游：pre-commit · static_quality --with-comments · gate pr
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from aegis_govern.core.checks import comments as cg
from aegis_govern.core.checks import comment_git as cgg
from aegis_govern.core.checks import comments_ts as cts
from aegis_govern.core.project import ProjectContext

_TS_SUFFIXES = (".ts", ".tsx", ".js", ".jsx")


def _profile_ceremony(ctx: ProjectContext) -> str | None:
    profile_yaml = ctx.profile_dir() / "profile.yaml"
    if not profile_yaml.is_file():
        return None
    data = yaml.safe_load(profile_yaml.read_text(encoding="utf-8")) or {}
    raw = data.get("ceremony")
    return str(raw) if raw else None


def _should_run_ts(ctx: ProjectContext, *, with_ts: bool) -> bool:
    if with_ts:
        return True
    return _profile_ceremony(ctx) == "web"


def _filter_ts_paths(ctx: ProjectContext, rels: list[str]) -> list[Path]:
    prefixes = ctx.path_policy.business_prefixes
    out: list[Path] = []
    seen: set[str] = set()
    for rel in sorted(rels):
        if rel in seen:
            continue
        seen.add(rel)
        if not any(rel.endswith(s) for s in _TS_SUFFIXES):
            continue
        if not any(rel.startswith(p) for p in prefixes):
            continue
        path = (ctx.root / rel).resolve()
        if path.is_file():
            out.append(path)
    return out


def _collect_full_ts(ctx: ProjectContext) -> list[Path]:
    bases = [ctx.root / p.rstrip("/") for p in ctx.path_policy.business_prefixes]
    skip = frozenset({"node_modules", "dist", "generated", ".git"})
    out: list[Path] = []
    for base in bases:
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if path.suffix not in _TS_SUFFIXES:
                continue
            if any(part in skip for part in path.parts):
                continue
            if cts._should_skip(path):
                continue
            out.append(path)
    return sorted(out)


def run_check(
    ctx: ProjectContext,
    mode: str,
    *,
    check_fields: bool = True,
    check_blocks: bool = True,
    check_platform_error: bool = True,
    with_ts: bool = False,
) -> tuple[list[str], int, int]:
    """返回 (errors, py_count, ts_count)。"""
    if mode == "staged":
        rels = cgg.git_staged_relpaths(ctx)
        py = cgg.filter_python_paths(ctx, rels)
        ts = _filter_ts_paths(ctx, rels) if _should_run_ts(ctx, with_ts=with_ts) else []
    elif mode == "changed":
        rels = cgg.git_changed_relpaths(ctx)
        py = cgg.filter_python_paths(ctx, rels)
        ts = _filter_ts_paths(ctx, rels) if _should_run_ts(ctx, with_ts=with_ts) else []
    elif mode == "full":
        py = cgg.collect_full_python(ctx)
        ts = _collect_full_ts(ctx) if _should_run_ts(ctx, with_ts=with_ts) else []
    else:
        raise ValueError(mode)

    errors = cg.check_files(
        py,
        check_fields=check_fields,
        check_blocks=check_blocks,
        check_platform_error=check_platform_error,
    )
    if ts:
        errors.extend(cts.check_files(ts))

    root_prefix = str(ctx.root.resolve()).rstrip("/") + "/"
    rel_errors: list[str] = []
    for err in errors:
        if err.startswith(root_prefix):
            rel_errors.append(err[len(root_prefix) :])
        else:
            rel_errors.append(err)
    return rel_errors, len(py), len(ts)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Aegis unified comment gate (CMNT-C)")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--staged", action="store_true")
    g.add_argument("--changed", action="store_true")
    g.add_argument("--full", action="store_true")
    p.add_argument("--no-fields", action="store_true")
    p.add_argument("--no-blocks", action="store_true")
    p.add_argument("--no-platform-error", action="store_true")
    p.add_argument(
        "--with-ts",
        action="store_true",
        help="同时跑 TS/JS comment gate（ceremony=web 时默认开启）",
    )
    p.add_argument("--root", type=Path, default=None)
    args = p.parse_args(argv)

    ctx = ProjectContext.discover(args.root or Path.cwd())
    mode = "staged" if args.staged else "changed" if args.changed else "full"
    errors, py_n, ts_n = run_check(
        ctx,
        mode,
        check_fields=not args.no_fields,
        check_blocks=not args.no_blocks,
        check_platform_error=not args.no_platform_error,
        with_ts=args.with_ts,
    )
    ts_note = f", {ts_n} ts" if ts_n else ""
    if not errors:
        print(f"Comment gate OK ({mode}: {py_n} py{ts_note})")
        return 0
    print(f"Comment gate FAILED ({mode}: {py_n} py{ts_note}):", file=sys.stderr)
    for e in errors:
        print(f"  {e}", file=sys.stderr)
    print(f"\n{len(errors)} violation(s).", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

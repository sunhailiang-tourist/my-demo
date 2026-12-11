"""Git 路径解析（CMNT-C staged/changed · Profile 可配置前缀）。

作用：comment_git 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import yaml

from aegis_govern.core.project import ProjectContext


def _run_git(ctx: ProjectContext, args: list[str]) -> list[str]:
    try:
        r = subprocess.run(
            ["git", *args],
            cwd=ctx.root,
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
    except OSError:
        return []
    if r.returncode != 0:
        return []
    return [ln.strip().replace("\\", "/") for ln in r.stdout.splitlines() if ln.strip()]


def git_staged_relpaths(ctx: ProjectContext) -> list[str]:
    return _run_git(ctx, ["diff", "--cached", "--name-only", "--diff-filter=ACMR"])


def git_changed_relpaths(ctx: ProjectContext) -> list[str]:
    rels: set[str] = set()
    for args in (
        ["diff", "--name-only", "HEAD"],
        ["diff", "--name-only", "--cached"],
        ["ls-files", "--others", "--exclude-standard"],
    ):
        rels.update(_run_git(ctx, args))
    return sorted(rels)


def _comment_config(ctx: ProjectContext) -> dict:
    profile_yaml = ctx.profile_dir() / "profile.yaml"
    if not profile_yaml.is_file():
        return {}
    data = yaml.safe_load(profile_yaml.read_text(encoding="utf-8")) or {}
    return dict((data.get("gate") or {}).get("comments") or {})


def python_prefixes(ctx: ProjectContext) -> tuple[str, ...]:
    cfg = _comment_config(ctx)
    if cfg.get("python_prefixes"):
        return tuple(str(p) for p in cfg["python_prefixes"])
    # 默认：业务前缀
    return ctx.path_policy.business_prefixes


def filter_python_paths(ctx: ProjectContext, rels: list[str]) -> list[Path]:
    prefixes = python_prefixes(ctx)
    out: list[Path] = []
    seen: set[str] = set()
    for rel in sorted(rels):
        if rel in seen:
            continue
        seen.add(rel)
        if not rel.endswith(".py"):
            continue
        if not any(rel.startswith(p) for p in prefixes):
            continue
        path = (ctx.root / rel).resolve()
        if path.is_file():
            out.append(path)
    return out


def collect_full_python(ctx: ProjectContext) -> list[Path]:
    cfg = _comment_config(ctx)
    roots = cfg.get("full_roots")
    if roots:
        bases = [ctx.root / r for r in roots]
    else:
        bases = [ctx.root / p.rstrip("/") for p in python_prefixes(ctx)]
    skip = frozenset({"__pycache__", "migrations", ".venv", "node_modules"})
    out: list[Path] = []
    for base in bases:
        if not base.is_dir():
            continue
        for py in base.rglob("*.py"):
            if any(part in skip for part in py.parts):
                continue
            out.append(py)
    return sorted(out)

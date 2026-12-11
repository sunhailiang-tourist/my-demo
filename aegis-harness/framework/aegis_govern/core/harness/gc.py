"""Harness 熵清理（L4 · 死链 · draft · 税则镜像）。

作用：gc 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from aegis_govern.core.project import ProjectContext
from aegis_govern.core.taxonomy import validate_taxonomy_integrity


def scan_dead_refs(ctx: ProjectContext, patterns: tuple[str, ...]) -> list[str]:
    hits: list[str] = []
    roots = [ctx.root / ".cursor", ctx.root / ".aegis", ctx.profile_dir()]
    for base in roots:
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix not in {".md", ".mdc", ".py", ".json", ".yml", ".yaml"}:
                continue
            if "node_modules" in path.parts or "__pycache__" in path.parts:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except OSError:
                continue
            for pat in patterns:
                if re.search(pat, text):
                    rel = ctx.rel(path)
                    if any(x in rel for x in ("harness/gc.py", "FAILURE-TAXONOMY", "conformance/")):
                        continue
                    hits.append(f"死链引用 {pat} → {rel}")
                    break
    return hits


def scan_stale_drafts(ctx: ProjectContext, *, days: int = 14) -> list[str]:
    warnings: list[str] = []
    now = datetime.now(timezone.utc).timestamp()
    cutoff = days * 86400
    pipe = ctx.pipeline_dir
    if not pipe.is_dir():
        return warnings
    for p in pipe.glob("*/plan/*draft*"):
        if not p.is_file():
            continue
        age = now - p.stat().st_mtime
        if age > cutoff:
            warnings.append(
                f"过期 draft（>{days}d）：{ctx.rel(p)} — 确认后删除或归档"
            )
    return warnings


def run_gc(ctx: ProjectContext, *, strict: bool = False, draft_days: int = 14) -> int:
    profile = ctx.profile_dir() / "profile.yaml"
    patterns: tuple[str, ...] = ()
    if profile.is_file():
        import yaml

        data = yaml.safe_load(profile.read_text(encoding="utf-8")) or {}
        gc_cfg = (data.get("gate") or {}).get("harness_gc") or {}
        if isinstance(gc_cfg, str):
            gc_cfg = {}
        raw = gc_cfg.get("dead_ref_patterns") or []
        patterns = tuple(str(p) for p in raw)
    if not patterns:
        patterns = (
            r"(?<![\w./-])rules/coder-expert-workflow",
            r"coder-expert-workflow\.mdc",
        )

    critical: list[str] = []
    warnings: list[str] = []
    critical.extend(scan_dead_refs(ctx, patterns))
    critical.extend(validate_taxonomy_integrity())
    warnings.extend(scan_stale_drafts(ctx, days=draft_days))

    for w in warnings:
        print(f"WARN  {w}")
    for c in critical:
        stream = sys.stderr if strict else sys.stdout
        print(f"CRIT  {c}", file=stream)

    print(f"\nharness-gc: {len(critical)} critical, {len(warnings)} warnings")
    if strict and critical:
        return 1
    print("Gate harness-gc OK" if not critical else "Gate harness-gc DONE (has findings)")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Aegis harness GC（只读）")
    p.add_argument("--strict", action="store_true")
    p.add_argument("--draft-days", type=int, default=14)
    p.add_argument("--root", type=Path, default=None)
    args = p.parse_args(argv)
    ctx = ProjectContext.discover(args.root or Path.cwd())
    return run_gc(ctx, strict=args.strict, draft_days=args.draft_days)


if __name__ == "__main__":
    raise SystemExit(main())

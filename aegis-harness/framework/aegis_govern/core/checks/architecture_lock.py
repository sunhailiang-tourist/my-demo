"""Architecture lock 校验 — 读 `.aegis/architecture.lock.yaml`。

最小有用集：
  - required layers 的 paths 目录须存在（若 lock 列出 layers）
  - forbidden_write_prefixes 下不得有被检路径（可选）
  - sectors：src 一级子目录集合锁死（可选）
  - forbidden_import_patterns：扫描 TS/JS import（可选）
  - forbidden_write_outside_app：越权写路径（可选）
  - doc_revision_checks：文档漂移（可选）

Usage:
  python -m aegis_govern.core.checks.architecture_lock
  python -m aegis_govern.core.checks.architecture_lock --paths src/foo.py vendor/x

作用：architecture_lock 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import yaml

from aegis_govern.core.project import FRAMEWORK_ROOT, PACKAGE_ROOT, ProjectContext

_JS_SUFFIXES = frozenset({".ts", ".tsx", ".js", ".mjs"})


def resolve_lock_path(ctx: ProjectContext) -> Path | None:
    """优先项目 `.aegis/architecture.lock.yaml`，否则内置模板。"""
    project_lock = ctx.aegis_dir / "architecture.lock.yaml"
    if project_lock.is_file():
        return project_lock
    template = FRAMEWORK_ROOT / "templates" / "aegis" / "architecture.lock.yaml"
    if template.is_file():
        return template
    return None


def load_lock(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def _app_root(ctx: ProjectContext, lock: dict[str, Any]) -> Path:
    rel = str(lock.get("app_root") or ".").strip() or "."
    return (ctx.root / rel).resolve()


def _check_sectors(ctx: ProjectContext, lock: dict[str, Any], errors: list[str]) -> None:
    sectors = lock.get("sectors")
    if not sectors:
        return
    expected = {str(s) for s in sectors}
    app = _app_root(ctx, lock)
    src = app / "src"
    if not src.is_dir():
        errors.append(f"architecture.lock: sectors set but missing src/ under app_root — {src}")
        return
    actual = {p.name for p in src.iterdir() if p.is_dir()}
    missing = sorted(expected - actual)
    extra = sorted(actual - expected)
    if missing:
        errors.append(f"architecture.lock: sectors missing dirs — {', '.join(missing)}")
    if extra:
        errors.append(f"architecture.lock: sectors unexpected dirs — {', '.join(extra)}")


def _pattern_matches(pattern: str, text: str) -> bool:
    """regex 优先；非法 regex 则按字面包含。"""
    try:
        return re.search(pattern, text) is not None
    except re.error:
        return pattern in text


def _check_forbidden_imports(
    ctx: ProjectContext, lock: dict[str, Any], errors: list[str]
) -> None:
    patterns = [str(p) for p in (lock.get("forbidden_import_patterns") or [])]
    if not patterns:
        return
    app = _app_root(ctx, lock)
    src = app / "src"
    if not src.is_dir():
        return
    for path in sorted(src.rglob("*")):
        if path.suffix not in _JS_SUFFIXES:
            continue
        if "generated" in path.parts:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        rel = path.relative_to(ctx.root).as_posix() if path.is_relative_to(ctx.root) else str(path)
        for pat in patterns:
            if _pattern_matches(pat, text):
                errors.append(
                    f"architecture.lock: forbidden import pattern `{pat}` in {rel}"
                )


def _under_app(norm: str, app_prefix: str) -> bool:
    if app_prefix in ("", "."):
        return True
    return norm == app_prefix.rstrip("/") or norm.startswith(app_prefix.rstrip("/") + "/")


def _check_forbidden_write_outside_app(
    ctx: ProjectContext,
    lock: dict[str, Any],
    written_paths: list[str] | None,
    errors: list[str],
) -> None:
    prefixes = [str(p) for p in (lock.get("forbidden_write_outside_app") or [])]
    if not prefixes or written_paths is None:
        return
    app_rel = str(lock.get("app_root") or ".").strip().replace("\\", "/")
    if app_rel in (".", ""):
        app_prefix = ""
    else:
        app_prefix = app_rel.rstrip("/")
    for path in written_paths:
        norm = path.replace("\\", "/")
        if _under_app(norm, app_prefix):
            continue
        for prefix in prefixes:
            if norm.startswith(prefix):
                errors.append(
                    f"architecture.lock: write outside app_root matching `{prefix}` — {norm} "
                    f"（须用户关键词「确认越权」）"
                )


def _check_doc_revision(ctx: ProjectContext, lock: dict[str, Any], errors: list[str]) -> None:
    checks = lock.get("doc_revision_checks") or []
    for item in checks:
        if not isinstance(item, dict):
            continue
        file_rel = item.get("file")
        must = item.get("must_contain")
        if not file_rel or must is None:
            continue
        path = ctx.root / str(file_rel)
        if not path.is_file():
            errors.append(f"architecture.lock: doc_revision missing file — {file_rel}")
            continue
        text = path.read_text(encoding="utf-8")
        needle = str(must)
        if needle not in text:
            errors.append(
                f"architecture.lock: doc_revision `{file_rel}` missing required text — {needle!r}"
            )


def check_architecture_lock(
    ctx: ProjectContext,
    *,
    lock: dict[str, Any] | None = None,
    written_paths: list[str] | None = None,
) -> list[str]:
    """返回违规列表。无 lock 文件 → 跳过（空列表）。"""
    if lock is None:
        lock_path = resolve_lock_path(ctx)
        if lock_path is None:
            return []
        lock = load_lock(lock_path)

    errors: list[str] = []

    # required layers: each named layer's paths must exist
    layers = lock.get("layers") or []
    required = lock.get("required_layers")
    layer_by_name = {
        str(L.get("name")): L for L in layers if isinstance(L, dict) and L.get("name")
    }
    if required:
        for name in required:
            layer = layer_by_name.get(str(name))
            if layer is None:
                errors.append(f"architecture.lock: required layer missing — {name}")
                continue
            for prefix in layer.get("paths") or []:
                target = ctx.root / str(prefix)
                if not target.exists():
                    errors.append(
                        f"architecture.lock: layer `{name}` path missing — {prefix}"
                    )

    forbidden = [str(p) for p in (lock.get("forbidden_write_prefixes") or [])]
    if forbidden and written_paths is not None:
        for path in written_paths:
            norm = path.replace("\\", "/")
            for prefix in forbidden:
                if norm.startswith(prefix):
                    errors.append(
                        f"architecture.lock: forbidden write under `{prefix}` — {norm}"
                    )

    _check_sectors(ctx, lock, errors)
    _check_forbidden_imports(ctx, lock, errors)
    _check_forbidden_write_outside_app(ctx, lock, written_paths, errors)
    _check_doc_revision(ctx, lock, errors)

    return errors


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Aegis architecture.lock gate")
    p.add_argument("--root", type=Path, default=None)
    p.add_argument(
        "--paths",
        nargs="*",
        default=None,
        help="本次写入路径（校验 forbidden_write_prefixes / forbidden_write_outside_app）",
    )
    p.add_argument(
        "--lock",
        type=Path,
        default=None,
        help="显式 lock 文件（默认 .aegis/architecture.lock.yaml）",
    )
    args = p.parse_args(argv)
    ctx = ProjectContext.discover(args.root or Path.cwd())

    lock_data: dict[str, Any] | None = None
    if args.lock is not None:
        if not args.lock.is_file():
            print(f"architecture.lock FAILED: not found — {args.lock}", file=sys.stderr)
            return 1
        lock_data = load_lock(args.lock)

    errors = check_architecture_lock(ctx, lock=lock_data, written_paths=args.paths)
    if errors:
        print("architecture.lock FAILED:", file=sys.stderr)
        for e in errors:
            print(f"  {e}", file=sys.stderr)
        return 1
    print("architecture.lock OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""宿主 IDE 同步 — Cursor hooks/rules/MCP · pre-commit 自动安装（v0.3 UX）。

作用：init/new/solo 后把 .aegis/cursor 落到 .cursor/，避免治理软失效。
业务关联：QUICKSTART · ready · solo doctor。
上游：templates/cursor · ProjectContext
下游：init_cmd · new_cmd · cursor_cmd · solo.apply_solo_mode
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from aegis_govern.core.project import FRAMEWORK_ROOT, ProjectContext


@dataclass
class HostSyncReport:
    ok: bool
    copied: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _copy_tree_merge(src: Path, dst: Path, *, report: HostSyncReport) -> None:
    if not src.is_dir():
        report.errors.append(f"missing template dir: {src}")
        return
    for item in src.rglob("*"):
        rel = item.relative_to(src)
        target = dst / rel
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)
            report.copied.append(str(rel))


def sync_cursor_host(ctx: ProjectContext) -> HostSyncReport:
    """B1/B2：.aegis/cursor → .cursor（hooks · rules · mcp.json）。"""
    report = HostSyncReport(ok=True)
    src = ctx.aegis_dir / "cursor"
    if not src.is_dir():
        src = FRAMEWORK_ROOT / "templates" / "cursor"
    dst = ctx.root / ".cursor"
    try:
        _copy_tree_merge(src, dst, report=report)
    except OSError as exc:
        report.notes.append(f".cursor write limited ({exc}); using .aegis/cursor copy")

    hook_host = dst / "hooks" / "protect-paths.py"
    hook_aegis = ctx.aegis_dir / "cursor" / "hooks" / "protect-paths.py"
    if not hook_host.is_file() and not hook_aegis.is_file():
        report.ok = False
        report.errors.append(
            f"missing protect-paths hook — run `{ctx.cli_name} cursor sync`"
        )
    elif not hook_host.is_file() and hook_aegis.is_file():
        report.notes.append(
            "hook in .aegis/cursor only — run `aegisctl cursor sync` when .cursor is writable"
        )
    mcp = dst / "mcp.json"
    if mcp.is_file():
        report.notes.append(
            "Reload Cursor MCP after first init (Settings → MCP → refresh)"
        )
    return report


def sync_claude_host(ctx: ProjectContext) -> HostSyncReport:
    report = HostSyncReport(ok=True)
    src = ctx.aegis_dir / "claude"
    if not src.is_dir():
        src = FRAMEWORK_ROOT / "templates" / "claude"
    if not src.is_dir():
        return report
    dst = ctx.root / ".claude"
    try:
        _copy_tree_merge(src, dst, report=report)
    except OSError as exc:
        report.ok = False
        report.errors.append(f"claude sync failed: {exc}")
    return report


def sync_codex_artifact(ctx: ProjectContext) -> HostSyncReport:
    report = HostSyncReport(ok=True)
    src = FRAMEWORK_ROOT / "templates" / "codex" / "aegis_write_gate.py"
    dst = ctx.aegis_dir / "codex" / "aegis_write_gate.py"
    if not src.is_file():
        return report
    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.is_file():
            shutil.copy2(src, dst)
            report.copied.append(".aegis/codex/aegis_write_gate.py")
    except OSError as exc:
        report.ok = False
        report.errors.append(f"codex artifact: {exc}")
    return report


def sync_all_hosts(ctx: ProjectContext) -> HostSyncReport:
    merged = HostSyncReport(ok=True)
    for part in (sync_cursor_host(ctx), sync_claude_host(ctx), sync_codex_artifact(ctx)):
        merged.copied.extend(part.copied)
        merged.errors.extend(part.errors)
        merged.notes.extend(part.notes)
        if not part.ok:
            merged.ok = False
    return merged


def pre_commit_hooks_installed(ctx: ProjectContext) -> bool:
    git_hook = ctx.root / ".git" / "hooks" / "pre-commit"
    if not git_hook.is_file():
        return False
    try:
        text = git_hook.read_text(encoding="utf-8", errors="ignore")
        return "pre-commit" in text or "aegisctl" in text
    except OSError:
        return False


def install_pre_commit_hooks(
    ctx: ProjectContext,
    *,
    skip_if_no_binary: bool = False,
) -> HostSyncReport:
    """B3：有 pre-commit 二进制且存在 .pre-commit-config.yaml 时自动 install。"""
    report = HostSyncReport(ok=True)
    cfg = ctx.root / ".pre-commit-config.yaml"
    if not cfg.is_file():
        return report
    if pre_commit_hooks_installed(ctx):
        report.notes.append("pre-commit hooks already installed")
        return report
    if shutil.which("pre-commit") is None:
        if skip_if_no_binary:
            report.notes.append(
                "pre-commit not in PATH — pip install pre-commit && pre-commit install"
            )
            return report
        report.ok = False
        report.errors.append(
            "pre-commit not in PATH — pip install pre-commit && pre-commit install"
        )
        return report
    if not (ctx.root / ".git").is_dir():
        report.notes.append("not a git repo — skip pre-commit install (run git init)")
        return report
    try:
        subprocess.run(
            ["pre-commit", "install"],
            cwd=ctx.root,
            check=True,
            capture_output=True,
            text=True,
            timeout=120,
        )
        subprocess.run(
            ["pre-commit", "install", "--hook-type", "pre-push"],
            cwd=ctx.root,
            check=True,
            capture_output=True,
            text=True,
            timeout=120,
        )
        report.copied.append(".git/hooks/pre-commit")
        report.notes.append("pre-commit install OK")
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        report.ok = False
        report.errors.append(f"pre-commit install failed: {exc}")
    return report


def cursor_hook_at_host(ctx: ProjectContext) -> bool:
    return (ctx.root / ".cursor" / "hooks" / "protect-paths.py").is_file() or (
        ctx.aegis_dir / "cursor" / "hooks" / "protect-paths.py"
    ).is_file()


def mcp_config_at_host(ctx: ProjectContext) -> bool:
    return (ctx.root / ".cursor" / "mcp.json").is_file() or (
        ctx.aegis_dir / "cursor" / "mcp.json"
    ).is_file()

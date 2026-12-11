"""aegisctl setup / scaffold — 自动托管 coding 接入。

作用：CLI 封装 hosting.setup_hosted_coding / install_stack。
业务关联：fullstack · 官方 stacks · Console。
上游：main.py。
下游：hosting · init_project。
"""

from __future__ import annotations

from pathlib import Path

from aegis_govern.cli.init_cmd import init_readiness_errors
from aegis_govern.core.hosting import (
    apply_dual_lanes,
    ensure_business_layout,
    format_setup_report,
    get_stack,
    install_stack,
    list_stacks,
    setup_hosted_coding,
)
from aegis_govern.core.project import ProjectContext


def cmd_setup(
    root: Path,
    *,
    profile: str = "fullstack",
    tier: str = "standard",
    mode: str = "solo",
    stacks: list[str] | None = None,
    no_mcp: bool = False,
    force: bool = False,
) -> int:
    report = setup_hosted_coding(
        root,
        profile=profile,
        ceremony_tier=tier,
        mode=mode,
        stacks=stacks,
        enable_mcp=not no_mcp,
        force_stacks=force,
    )
    print(format_setup_report(report))
    ctx = ProjectContext.from_root(root)
    blockers = init_readiness_errors(ctx)
    if blockers:
        print("")
        print("— BLOCKERS —")
        for b in blockers:
            print(f"  BLOCKER: {b}")
        print(f"\nRun: aegisctl ready")
        return 1
    # soft fail if stack notes
    if any(m.startswith("stack ") for m in report.messages):
        return 1
    return 0


def cmd_scaffold(
    ctx: ProjectContext,
    *,
    list_only: bool = False,
    layout: bool = False,
    lanes: bool = False,
    stack: str | None = None,
    force: bool = False,
) -> int:
    if list_only:
        print("Official stacks:")
        for s in list_stacks():
            print(f"  {s.id:12} → {s.target:20} [{s.lane}]  {s.label}")
        return 0
    did = False
    if layout:
        created = ensure_business_layout(ctx)
        print(f"layout: {', '.join(created) or 'ok (present)'}")
        did = True
    if lanes:
        names = apply_dual_lanes(ctx)
        print(f"lanes: {', '.join(names) or '(profile has no hosting.lanes)'}")
        did = True
    if stack:
        info = get_stack(stack)
        if info is None:
            print(f"ERR: unknown stack {stack}")
            return 1
        dst = install_stack(ctx, stack, force=force)
        print(f"installed {stack} → {dst.relative_to(ctx.root)}")
        did = True
    if not did:
        print("Usage: scaffold --list | --layout | --lanes | --stack ID")
        return 2
    return 0

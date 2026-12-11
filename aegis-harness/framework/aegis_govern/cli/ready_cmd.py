"""aegisctl ready — 开源就绪检查 + QUICKSTART 下一步。"""

from __future__ import annotations

from pathlib import Path

from aegis_govern.cli.doctor import doctor
from aegis_govern.cli.init_cmd import init_readiness_errors
from aegis_govern.core.hook.host_sync import mcp_config_at_host
from aegis_govern.core.project import ProjectContext


def cmd_ready(
    root: Path,
    *,
    skip_conformance: bool = False,
) -> int:
    ctx = ProjectContext.discover(root)
    cli = ctx.cli_name
    print("Aegis Open Source Readiness v0.5")
    print("  guide:  framework/docs/QUICKSTART.md")
    print(f"  drive:  {cli} solo · {cli} next · {cli} go · {cli} check")
    if mcp_config_at_host(ctx):
        print("  mcp:    .cursor/mcp.json present — Reload Cursor MCP if first run")
    else:
        print(f"  mcp:    missing — run `{cli} cursor sync`")
    print("")

    blockers = init_readiness_errors(ctx)
    if blockers:
        print("— BLOCKERS (fix before coding) —")
        for b in blockers:
            print(f"  BLOCKER: {b}")
        print("")
        print(f"Fix: {cli} cursor sync && {cli} ready")
        return 1

    return doctor(ctx, skip_conformance=skip_conformance)

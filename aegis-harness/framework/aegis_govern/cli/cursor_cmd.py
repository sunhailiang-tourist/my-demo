"""aegisctl cursor sync — 同步 Cursor hooks/rules/MCP。"""

from __future__ import annotations

from pathlib import Path

from aegis_govern.core.hook.host_sync import sync_cursor_host
from aegis_govern.core.project import ProjectContext


def cmd_cursor_sync(root: Path) -> int:
    ctx = ProjectContext.discover(root)
    rep = sync_cursor_host(ctx)
    print(f"Cursor sync @ {ctx.root}")
    for c in rep.copied[:12]:
        print(f"  copied: {c}")
    if len(rep.copied) > 12:
        print(f"  ... +{len(rep.copied) - 12} more")
    for n in rep.notes:
        print(f"  note: {n}")
    for e in rep.errors:
        print(f"  BLOCKER: {e}")
    return 0 if rep.ok else 1

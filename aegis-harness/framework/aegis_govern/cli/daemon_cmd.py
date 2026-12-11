"""aegisctl daemon — hookd 生命周期。"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
from pathlib import Path

from aegis_govern.core.daemon.client import socket_path
from aegis_govern.core.project import ProjectContext


def _pid_file(ctx: ProjectContext) -> Path:
    return ctx.aegis_dir / "runtime" / "hookd.pid"


def cmd_daemon_start(ctx: ProjectContext, *, foreground: bool = False) -> int:
    sock = socket_path(ctx.root)
    if sock.is_socket():
        print(f"hookd already running @ {sock}")
        return 0
    ctx.aegis_dir.mkdir(parents=True, exist_ok=True)
    (ctx.aegis_dir / "runtime").mkdir(parents=True, exist_ok=True)
    mod = "aegis_govern.core.daemon.hookd"
    if foreground:
        from aegis_govern.core.daemon.hookd import HookDaemon

        print(f"hookd foreground @ {sock}")
        HookDaemon(ctx.root).serve_forever()
        return 0
    proc = subprocess.Popen(
        [sys.executable, "-m", mod, str(ctx.root)],
        cwd=ctx.root,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    pid_path = _pid_file(ctx)
    pid_path.write_text(str(proc.pid) + "\n", encoding="utf-8")
    print(f"hookd started pid={proc.pid} @ {sock}")
    return 0


def cmd_daemon_stop(ctx: ProjectContext) -> int:
    pid_path = _pid_file(ctx)
    if not pid_path.is_file():
        print("hookd not running")
        return 0
    try:
        pid = int(pid_path.read_text(encoding="utf-8").strip())
        os.kill(pid, signal.SIGTERM)
        print(f"hookd stopped pid={pid}")
    except (OSError, ValueError) as exc:
        print(f"hookd stop: {exc}")
    if socket_path(ctx.root).exists():
        try:
            socket_path(ctx.root).unlink()
        except OSError:
            pass
    if pid_path.is_file():
        pid_path.unlink(missing_ok=True)
    return 0


def cmd_daemon_status(ctx: ProjectContext) -> int:
    sock = socket_path(ctx.root)
    if sock.is_socket():
        from aegis_govern.core.daemon.client import call

        resp = call("ping", root=ctx.root)
        if resp and resp.get("pong"):
            print(f"hookd up @ {sock}")
            return 0
        print(f"hookd socket present but unresponsive @ {sock}")
        return 1
    print("hookd down")
    return 1

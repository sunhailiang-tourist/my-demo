"""aegis-hookd — 本地 Unix socket 守护进程（P1/P3）。

协议：每行一个 JSON 请求 `{"method": "...", "params": {...}}`
响应：`{"ok": true, "exit_code": 0, "stdout": "..."}` 或 `{"ok": false, "error": "..."}`
"""

from __future__ import annotations

import json
import os
import socket
import sys
import threading
from pathlib import Path
from typing import Any

from aegis_govern.core.project import ProjectContext


class HookDaemon:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.sock_path = self.root / ".aegis" / "runtime" / "hookd.sock"
        self.pid_path = self.root / ".aegis" / "runtime" / "hookd.pid"
        self._engines: dict[str, Any] = {}
        self._lock = threading.Lock()

    def _ctx(self, params: dict[str, Any]) -> ProjectContext:
        raw = params.get("root")
        root = Path(raw).resolve() if raw else self.root
        lane = params.get("lane")
        return ProjectContext.discover(root, lane=lane)

    def _engine(self, ctx: ProjectContext):
        key = f"{ctx.root}:{ctx.lane}"
        with self._lock:
            eng = self._engines.get(key)
            if eng is None:
                from aegis_govern.core.interceptor.engine import PolicyEngine

                eng = PolicyEngine(ctx)
                self._engines[key] = eng
            return eng

    def handle(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        try:
            if method == "ping":
                return {"ok": True, "pong": True}
            if method == "shutdown":
                return {"ok": True, "shutdown": True}
            if method == "gate_write":
                ctx = self._ctx(params)
                eng = self._engine(ctx)
                path = str(params.get("path") or "")
                agent = params.get("agent")
                d = eng.evaluate_write(path, agent=agent, adapter=str(params.get("adapter") or "daemon"))
                return {
                    "ok": True,
                    "allowed": d.allowed,
                    "verdict": d.verdict.value,
                    "reason": d.reason,
                    "deny_message": d.format_deny() if not d.allowed else "",
                    "pdr_id": d.pdr_id,
                }
            if method == "gate_shell":
                ctx = self._ctx(params)
                eng = self._engine(ctx)
                cmd = str(params.get("command") or "")
                d = eng.evaluate_shell(cmd, agent=params.get("agent"), adapter="daemon")
                return {
                    "ok": True,
                    "allowed": d.allowed,
                    "verdict": d.verdict.value,
                    "deny_message": d.format_deny() if not d.allowed else "",
                }
            if method in ("solo", "next", "ready", "doctor"):
                return self._cli(method, params)
            return {"ok": False, "error": f"unknown method {method}"}
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": str(exc), "exit_code": 1}

    def _cli(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        import io

        buf = io.StringIO()
        old = sys.stdout
        sys.stdout = buf
        try:
            ctx = self._ctx(params)
            if method == "solo":
                from aegis_govern.core.solo import format_solo_cockpit

                print(format_solo_cockpit(ctx))
                code = 0
            elif method == "next":
                from aegis_govern.core.loop import compute_next

                nxt = compute_next(ctx)
                print(nxt.human)
                print(nxt.command)
                code = 0
            elif method == "ready":
                from aegis_govern.cli.ready_cmd import cmd_ready

                code = cmd_ready(ctx)
            else:
                from aegis_govern.cli.doctor import doctor

                code = doctor(ctx)
        finally:
            sys.stdout = old
        return {"ok": True, "exit_code": code, "stdout": buf.getvalue()}

    def serve_forever(self) -> None:
        self.sock_path.parent.mkdir(parents=True, exist_ok=True)
        if self.sock_path.exists():
            self.sock_path.unlink()
        server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        server.bind(str(self.sock_path))
        server.listen(8)
        self.pid_path.write_text(str(os.getpid()) + "\n", encoding="utf-8")
        try:
            while True:
                conn, _ = server.accept()
                threading.Thread(target=self._client, args=(conn,), daemon=True).start()
        finally:
            server.close()
            if self.sock_path.exists():
                self.sock_path.unlink()
            if self.pid_path.is_file():
                self.pid_path.unlink()

    def _client(self, conn: socket.socket) -> None:
        try:
            data = b""
            while b"\n" not in data:
                chunk = conn.recv(65536)
                if not chunk:
                    break
                data += chunk
            line = data.split(b"\n", 1)[0].decode("utf-8")
            req = json.loads(line)
            method = str(req.get("method") or "")
            params = req.get("params") or {}
            resp = self.handle(method, params)
            conn.sendall((json.dumps(resp, ensure_ascii=False) + "\n").encode("utf-8"))
            if resp.get("shutdown"):
                os._exit(0)
        except Exception as exc:  # noqa: BLE001
            err = json.dumps({"ok": False, "error": str(exc)}) + "\n"
            conn.sendall(err.encode("utf-8"))
        finally:
            conn.close()


def main() -> int:
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
    HookDaemon(root).serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

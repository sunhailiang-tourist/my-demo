"""Unix socket daemon client — Hook + CLI 快路径（P1/P3）。"""

from __future__ import annotations

import json
import os
import socket
from pathlib import Path
from typing import Any

_DEFAULT_TIMEOUT = float(os.environ.get("AEGIS_DAEMON_TIMEOUT", "2.0"))


def daemon_enabled() -> bool:
    mode = os.environ.get("AEGIS_DAEMON", "auto").lower()
    if mode in ("0", "false", "off", "no"):
        return False
    return True


def socket_path(root: Path | None = None) -> Path:
    if root is not None:
        return root / ".aegis" / "runtime" / "hookd.sock"
    env = os.environ.get("AEGIS_HOOKD_SOCK")
    if env:
        return Path(env)
    return Path.cwd() / ".aegis" / "runtime" / "hookd.sock"


def daemon_available(root: Path | None = None) -> bool:
    if not daemon_enabled():
        return False
    sock = socket_path(root)
    return sock.is_socket()


def call(
    method: str,
    params: dict[str, Any] | None = None,
    *,
    root: Path | None = None,
    timeout: float | None = None,
) -> dict[str, Any] | None:
    """调用 hookd；不可用时返回 None（调用方 fallback）。"""
    if not daemon_enabled():
        return None
    sock_path = socket_path(root)
    if not sock_path.is_socket():
        return None
    payload = json.dumps({"method": method, "params": params or {}}) + "\n"
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
            client.settimeout(timeout or _DEFAULT_TIMEOUT)
            client.connect(str(sock_path))
            client.sendall(payload.encode("utf-8"))
            chunks: list[bytes] = []
            while True:
                part = client.recv(65536)
                if not part:
                    break
                chunks.append(part)
                if b"\n" in part:
                    break
        raw = b"".join(chunks).split(b"\n", 1)[0].decode("utf-8")
        return json.loads(raw)
    except (OSError, json.JSONDecodeError, TimeoutError):
        return None


def try_cli_dispatch(argv: list[str], *, root: Path | None = None) -> int | None:
    """solo/next/ready/doctor 快路径。"""
    if not argv or not daemon_available(root):
        return None
    cmd = argv[0]
    if cmd not in ("solo", "next", "ready", "doctor"):
        return None
    params: dict[str, Any] = {"argv": argv}
    if root is not None:
        params["root"] = str(root)
    resp = call(cmd, params, root=root)
    if resp is None:
        return None
    if resp.get("ok"):
        text = resp.get("stdout") or ""
        if text:
            print(text, end="" if text.endswith("\n") else "\n")
        return int(resp.get("exit_code", 0))
    err = resp.get("error") or "daemon error"
    print(f"ERR: {err}")
    return int(resp.get("exit_code", 1))

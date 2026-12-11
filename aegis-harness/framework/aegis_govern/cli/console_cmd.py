"""aegisctl console — 本地上手台（配置壳 · 不写 stamp）。

作用：静态双页 + 本机 HTTP API，编排 init/setup/scaffold/doctor。
业务关联：HOSTED-CODING · 一人成军接入。
上游：main.py · framework/console/。
下游：hosting · init · skill validate。
"""

from __future__ import annotations

import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from aegis_govern.core.project import FRAMEWORK_ROOT, ProjectContext


def console_root() -> Path:
    return FRAMEWORK_ROOT / "console"


def _json_body(handler: BaseHTTPRequestHandler) -> dict[str, Any]:
    length = int(handler.headers.get("Content-Length") or 0)
    if length <= 0:
        return {}
    raw = handler.rfile.read(length)
    try:
        data = json.loads(raw.decode("utf-8"))
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def _send(handler: BaseHTTPRequestHandler, code: int, payload: Any, *, ctype: str = "application/json") -> None:
    body = (
        payload
        if isinstance(payload, (bytes, bytearray))
        else json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
    )
    handler.send_response(code)
    handler.send_header("Content-Type", f"{ctype}; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.end_headers()
    handler.wfile.write(body)


def make_handler(project_root: Path) -> type[BaseHTTPRequestHandler]:
    static = console_root()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:  # noqa: A003
            return

        def do_OPTIONS(self) -> None:  # noqa: N802
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path
            if path.startswith("/api/"):
                self._api_get(path, parse_qs(parsed.query))
                return
            rel = "index.html" if path in ("/", "") else path.lstrip("/")
            if ".." in rel:
                _send(self, 400, {"error": "bad path"})
                return
            file = static / rel
            if not file.is_file():
                _send(self, 404, {"error": "not found"})
                return
            ctype = "text/html"
            if rel.endswith(".js"):
                ctype = "application/javascript"
            elif rel.endswith(".css"):
                ctype = "text/css"
            elif rel.endswith(".svg"):
                ctype = "image/svg+xml"
            _send(self, 200, file.read_bytes(), ctype=ctype)

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if not parsed.path.startswith("/api/"):
                _send(self, 404, {"error": "not found"})
                return
            self._api_post(parsed.path, _json_body(self))

        def _api_get(self, path: str, _qs: dict[str, list[str]]) -> None:
            ctx = ProjectContext.discover(project_root)
            if path == "/api/status":
                from aegis_govern.core.flow_view import flow_ascii, guides_sensors_summary
                from aegis_govern.core.gate.stamps import GateStamps
                from aegis_govern.core.hosting import hosting_status, list_stacks
                from aegis_govern.core.loop import compute_next
                from aegis_govern.core.solo import is_solo, recent_deny_tips

                stamps = GateStamps(ctx) if ctx.config_file.is_file() else None
                nxt = None
                denies: list[str] = []
                guides: list[str] = []
                sensors: list[str] = []
                score = 0.0
                flow = ""
                if stamps:
                    n = compute_next(ctx)
                    nxt = {
                        "stage": n.stage,
                        "human": n.human,
                        "agent": n.agent,
                        "command": n.command,
                        "why": n.why,
                    }
                    denies = recent_deny_tips(ctx)
                    guides, sensors, score = guides_sensors_summary(ctx)
                    flow = flow_ascii(ctx)
                _send(
                    self,
                    200,
                    {
                        "root": str(ctx.root),
                        "initialized": ctx.config_file.is_file(),
                        "profile": ctx.profile,
                        "solo": is_solo(ctx) if ctx.config_file.is_file() else False,
                        "lane": ctx.lane,
                        "stamps": {
                            "materials": stamps.materials_gate.is_file() if stamps else False,
                            "plan": stamps.plan_gate.is_file() if stamps else False,
                            "test": stamps.test_gate.is_file() if stamps else False,
                            "code": stamps.code_gate.is_file() if stamps else False,
                        }
                        if stamps
                        else None,
                        "next": nxt,
                        "flow": flow,
                        "denies": denies,
                        "coherence": {"score": score, "guides": guides, "sensors": sensors},
                        "drive": ["solo", "next", "commit-check"],
                        "hosting": hosting_status(ctx),
                        "stacks": [
                            {
                                "id": s.id,
                                "label": s.label,
                                "target": s.target,
                                "lane": s.lane,
                            }
                            for s in list_stacks()
                        ],
                    },
                )
                return
            if path == "/api/cockpit":
                from aegis_govern.core.solo import format_solo_cockpit, is_solo

                if not ctx.config_file.is_file():
                    _send(self, 400, {"error": "not initialized — run setup first"})
                    return
                text = format_solo_cockpit(ctx).text() if is_solo(ctx) or True else ""
                _send(self, 200, {"text": text, "solo": is_solo(ctx)})
                return
            if path == "/api/skills":
                skills_dir = ctx.aegis_dir / "skills"
                items = []
                if skills_dir.is_dir():
                    for p in sorted(skills_dir.glob("*.skill.yaml")):
                        items.append({"name": p.name, "path": str(p.relative_to(ctx.root))})
                _send(self, 200, {"skills": items})
                return
            if path == "/api/mcp":
                mcp = ctx.root / ".cursor" / "mcp.json"
                data = None
                if mcp.is_file():
                    try:
                        data = json.loads(mcp.read_text(encoding="utf-8"))
                    except json.JSONDecodeError:
                        data = {"error": "invalid json"}
                _send(self, 200, {"path": ".cursor/mcp.json", "config": data})
                return
            _send(self, 404, {"error": "unknown api"})

        def _api_post(self, path: str, body: dict[str, Any]) -> None:
            if path == "/api/setup":
                from aegis_govern.core.hosting import format_setup_report, setup_hosted_coding

                stacks = body.get("stacks")
                if isinstance(stacks, str):
                    stacks = [s.strip() for s in stacks.split(",") if s.strip()]
                report = setup_hosted_coding(
                    project_root,
                    profile=str(body.get("profile") or "fullstack"),
                    ceremony_tier=str(body.get("tier") or "standard"),
                    mode=str(body.get("mode") or "solo"),
                    stacks=list(stacks) if isinstance(stacks, list) else None,
                    enable_mcp=bool(body.get("mcp", True)),
                    force_stacks=bool(body.get("force", False)),
                )
                _send(
                    self,
                    200,
                    {
                        "ok": True,
                        "report": format_setup_report(report),
                        "stacks": report.stacks_installed,
                        "lanes": report.lanes,
                    },
                )
                return
            if path == "/api/init":
                from aegis_govern.cli.init_cmd import init_message, init_project

                ctx = init_project(
                    project_root,
                    profile=str(body.get("profile") or "minimal"),
                    ceremony_tier=str(body.get("tier") or "standard"),
                    mode=body.get("mode"),
                )
                _send(self, 200, {"ok": True, "message": init_message(ctx)})
                return
            if path == "/api/scaffold":
                from aegis_govern.core.hosting import install_stack

                ctx = ProjectContext.from_root(project_root)
                sid = str(body.get("stack") or "")
                try:
                    dst = install_stack(ctx, sid, force=bool(body.get("force", False)))
                    _send(self, 200, {"ok": True, "target": str(dst.relative_to(ctx.root))})
                except Exception as exc:  # noqa: BLE001
                    _send(self, 400, {"ok": False, "error": str(exc)})
                return
            if path == "/api/mcp":
                from aegis_govern.core.hosting import ensure_mcp_template

                ctx = ProjectContext.from_root(project_root)
                changed = ensure_mcp_template(ctx)
                _send(self, 200, {"ok": True, "changed": changed})
                return
            _send(self, 404, {"error": "unknown api"})

    return Handler


def cmd_console(
    root: Path,
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    open_browser: bool = True,
) -> int:
    static = console_root()
    if not (static / "index.html").is_file():
        print(f"ERR: console assets missing at {static}")
        return 1
    handler = make_handler(root.resolve())
    server = ThreadingHTTPServer((host, port), handler)
    url = f"http://{host}:{port}/"
    print(f"Aegis Console → {url}")
    print(f"  project: {root.resolve()}")
    print("  pages:   /  (setup) · /guide.html  (commands)")
    print("  Ctrl+C to stop")
    if open_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nconsole stopped")
    finally:
        server.server_close()
    return 0

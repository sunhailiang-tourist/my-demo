"""本地 / OTLP 遥测 sink（语义稳定版 · session 关联）。

作用：记录 aegis.gate.* / aegis.tool.* / aegis.audit.* 结构化事件。
业务关联：SIEM · OTel · Art.12 可关联 session。
上游：PolicyEngine · CLI · Guardian
下游：.aegis/telemetry/events.jsonl · 可选 AEGIS_OTEL_ENDPOINT
真源文档：docs/OTEL.md
"""

from __future__ import annotations

import atexit
import json
import os
import queue
import threading
from datetime import datetime, timezone
from typing import Any

from aegis_govern.core.project import ProjectContext

# 稳定语义约定（勿随意改名；新增可追加）
SEMANTIC_EVENTS = frozenset(
    {
        "aegis.gate.decision",
        "aegis.gate.step",
        "aegis.gate.stamp",
        "aegis.tool.call",
        "aegis.tool.deny",
        "aegis.audit.export",
        "aegis.audit.reconstruct",
        "aegis.halt",
        "aegis.resume",
        "aegis.guardian.review",
        "aegis.certify",
        "aegis.inventory",
        "aegis.test",  # tests only
    }
)

_queue: queue.Queue[tuple[ProjectContext, dict[str, Any]] | None] | None = None
_worker: threading.Thread | None = None
_lock = threading.Lock()


def _ensure_worker() -> None:
    global _queue, _worker
    if os.environ.get("AEGIS_TELEMETRY", "1") in ("0", "false", "off"):
        return
    if os.environ.get("AEGIS_TELEMETRY_SYNC", "").lower() in ("1", "true", "yes"):
        return
    if os.environ.get("AEGIS_TELEMETRY_ASYNC", "").lower() not in ("1", "true", "yes"):
        return
    with _lock:
        if _worker is not None and _worker.is_alive():
            return
        _queue = queue.Queue(maxsize=int(os.environ.get("AEGIS_TELEMETRY_QUEUE", "4096")))

        def _run() -> None:
            assert _queue is not None
            while True:
                item = _queue.get()
                if item is None:
                    break
                ctx, record = item
                _write_record(ctx, record)

        _worker = threading.Thread(target=_run, name="aegis-telemetry", daemon=True)
        _worker.start()
        atexit.register(flush_telemetry)


def _write_record(ctx: ProjectContext, record: dict[str, Any]) -> None:
    tel_dir = ctx.aegis_dir / "telemetry"
    tel_dir.mkdir(parents=True, exist_ok=True)
    path = tel_dir / "events.jsonl"
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    endpoint = os.environ.get("AEGIS_OTEL_ENDPOINT")
    if endpoint:
        try:
            import urllib.request

            attrs = record.get("attributes") or {}
            body = json.dumps(
                {
                    "resourceLogs": [
                        {
                            "resource": {
                                "attributes": [
                                    {"key": "service.name", "value": {"stringValue": "aegis-govern"}},
                                    {
                                        "key": "aegis.session_id",
                                        "value": {"stringValue": str(attrs.get("session_id") or "")},
                                    },
                                ]
                            },
                            "scopeLogs": [
                                {
                                    "scope": {"name": "aegis.otel.v1"},
                                    "logRecords": [
                                        {
                                            "timeUnixNano": str(
                                                int(datetime.now(timezone.utc).timestamp() * 1e9)
                                            ),
                                            "body": {"stringValue": record.get("event")},
                                            "attributes": [
                                                {"key": k, "value": {"stringValue": str(v)}}
                                                for k, v in attrs.items()
                                            ],
                                        }
                                    ],
                                }
                            ],
                        }
                    ]
                }
            ).encode()
            req = urllib.request.Request(
                endpoint,
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            urllib.request.urlopen(req, timeout=1)  # noqa: S310
        except Exception:  # noqa: BLE001
            pass


def flush_telemetry() -> None:
    global _queue, _worker
    with _lock:
        if _queue is None:
            return
        _queue.put(None)
    if _worker is not None:
        _worker.join(timeout=2.0)
    with _lock:
        _queue = None
        _worker = None


def emit(ctx: ProjectContext, event_type: str, attributes: dict[str, Any] | None = None) -> None:
    if os.environ.get("AEGIS_TELEMETRY", "1") in ("0", "false", "off"):
        return
    attrs = dict(attributes or {})
    if "session_id" not in attrs:
        try:
            from aegis_govern.core.pipeline.session import current_session_id

            attrs["session_id"] = current_session_id(ctx)
        except Exception:  # noqa: BLE001
            pass
    if "human_principal" not in attrs:
        try:
            from aegis_govern.core.identity import resolve_identity

            ident = resolve_identity(ctx)
            if ident.human_principal:
                attrs["human_principal"] = ident.human_principal
            if ident.agent_id:
                attrs.setdefault("agent_id", ident.agent_id)
        except Exception:  # noqa: BLE001
            pass

    record = {
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "event": event_type,
        "schema": "aegis.otel.v1",
        "root": str(ctx.root),
        "lane": ctx.lane,
        "profile": ctx.profile,
        "attributes": attrs,
    }

    if os.environ.get("AEGIS_TELEMETRY_SYNC", "").lower() in ("1", "true", "yes"):
        _write_record(ctx, record)
        return

    if os.environ.get("AEGIS_TELEMETRY_ASYNC", "").lower() not in ("1", "true", "yes"):
        _write_record(ctx, record)
        return

    _ensure_worker()
    if _queue is None:
        _write_record(ctx, record)
        return
    try:
        _queue.put_nowait((ctx, record))
    except queue.Full:
        _write_record(ctx, record)

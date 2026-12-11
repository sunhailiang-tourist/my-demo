"""透明日志外锚（H4 / S2 收尾）— sealed 可离线核验；可选 webhook 外送。

作用：Merkle root 写入 append-only log；`sealed` 生成独立核验收据。
业务关联：第三方时间 · Sigstore/Rekor 对接点（webhook，非自研账本）。
上游：merkle · EvidenceChain
下游：audit transparency · certify · cab
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from aegis_govern.core.pipeline.merkle import compute_chain_merkle, write_merkle
from aegis_govern.core.pipeline.signing import load_or_create_key, sign_payload, verify_signature
from aegis_govern.core.project import ProjectContext


def transparency_log_path(ctx: ProjectContext) -> Path:
    return ctx.aegis_dir / "anchors" / "transparency.jsonl"


def seal_path(ctx: ProjectContext) -> Path:
    return ctx.aegis_dir / "anchors" / "seal-latest.json"


def resolve_method(ctx: ProjectContext | None = None, explicit: str | None = None) -> str:
    if explicit:
        return explicit
    env = os.environ.get("AEGIS_ANCHOR_METHOD", "").strip()
    if env:
        return env
    if ctx is not None and ctx.config_file.is_file():
        try:
            import yaml

            cfg = yaml.safe_load(ctx.config_file.read_text(encoding="utf-8")) or {}
            tr = cfg.get("transparency") if isinstance(cfg, dict) else None
            if isinstance(tr, dict) and tr.get("method"):
                return str(tr["method"])
        except (OSError, ValueError):
            pass
    return "sealed"


def append_transparency_entry(
    ctx: ProjectContext,
    *,
    note: str = "",
    method: str | None = None,
) -> dict[str, Any]:
    method = resolve_method(ctx, method)
    write_merkle(ctx)
    m = compute_chain_merkle(ctx)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    body: dict[str, Any] = {
        "schema": "aegis.transparency.v2",
        "ts": ts,
        "merkle_root": m["root"],
        "leaf_count": m["leaf_count"],
        "method": method,
        "note": note or f"anchor:{method}",
        "rekor_uuid": None,
        "cosign_bundle": None,
        "webhook_status": None,
    }
    key = load_or_create_key(ctx)
    payload = json.dumps({k: v for k, v in body.items() if k != "signature"}, sort_keys=True)
    body["signature"] = sign_payload(key, payload)

    webhook = os.environ.get("AEGIS_ANCHOR_WEBHOOK", "").strip()
    if webhook and method in ("sealed", "rekor", "cosign", "webhook"):
        try:
            req = urllib.request.Request(
                webhook,
                data=json.dumps(
                    {
                        "merkle_root": body["merkle_root"],
                        "ts": body["ts"],
                        "leaf_count": body["leaf_count"],
                        "signature": body["signature"],
                    }
                ).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5) as resp:  # noqa: S310
                body["webhook_status"] = f"http_{resp.status}"
                raw = resp.read().decode("utf-8", errors="replace")[:500]
                try:
                    remote = json.loads(raw)
                    if isinstance(remote, dict):
                        if remote.get("uuid") or remote.get("rekor_uuid"):
                            body["rekor_uuid"] = str(
                                remote.get("uuid") or remote.get("rekor_uuid")
                            )
                            body["method"] = "rekor"
                        if remote.get("bundle"):
                            body["cosign_bundle"] = remote.get("bundle")
                            body["method"] = "cosign"
                except json.JSONDecodeError:
                    body["webhook_status"] = f"http_{resp.status}_non_json"
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            body["webhook_status"] = f"error:{type(exc).__name__}"

    payload2 = json.dumps({k: v for k, v in body.items() if k != "signature"}, sort_keys=True)
    body["signature"] = sign_payload(key, payload2)

    path = transparency_log_path(ctx)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(body, ensure_ascii=False) + "\n")
    latest = path.parent / "transparency-latest.json"
    latest.write_text(json.dumps(body, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    seal = {
        "schema": "aegis.seal.v1",
        "merkle_root": body["merkle_root"],
        "leaf_count": body["leaf_count"],
        "ts": body["ts"],
        "method": body["method"],
        "signature": body["signature"],
        "rekor_uuid": body.get("rekor_uuid"),
        "verify": [
            "aegisctl audit merkle",
            "aegisctl audit transparency --verify",
            "Compare merkle_root with seal-latest.json",
        ],
    }
    seal_path(ctx).write_text(json.dumps(seal, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return body


def verify_transparency(ctx: ProjectContext) -> list[str]:
    path = transparency_log_path(ctx)
    if not path.is_file():
        return ["missing transparency.jsonl — run aegisctl audit transparency"]
    errs: list[str] = []
    key = load_or_create_key(ctx)
    fresh = compute_chain_merkle(ctx)
    last: dict[str, Any] | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        data = json.loads(line)
        last = data
        sig = data.get("signature")
        payload = json.dumps({k: v for k, v in data.items() if k != "signature"}, sort_keys=True)
        if not sig or not verify_signature(key, payload, str(sig)):
            errs.append(f"bad signature at ts={data.get('ts')}")
    if last and last.get("merkle_root") != fresh.get("root"):
        errs.append(
            "latest transparency merkle_root stale vs chain — re-run audit transparency"
        )
    seal = seal_path(ctx)
    if seal.is_file() and last:
        try:
            s = json.loads(seal.read_text(encoding="utf-8"))
            if s.get("merkle_root") != last.get("merkle_root"):
                errs.append("seal-latest merkle_root mismatch vs transparency log")
            if s.get("signature") != last.get("signature"):
                errs.append("seal-latest signature mismatch vs transparency log")
        except (OSError, json.JSONDecodeError) as exc:
            errs.append(f"seal unreadable: {exc}")
    return errs

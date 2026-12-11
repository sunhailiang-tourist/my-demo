"""Merkle 根 + 可选外锚（G4）— HMAC 仍为默认签名。

作用：对 evidence chain 叶子算 Merkle root；可选写入外部 timestamp 锚。
业务关联：Art.12 独立核验 · audit verify --merkle。
上游：EvidenceChain
下游：.aegis/evidence/merkle.json · anchors/
"""

from __future__ import annotations

import hashlib
import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from aegis_govern.core.project import ProjectContext

_lock = threading.RLock()
_incr: dict[str, dict[str, Any]] = {}


def _hash_pair(a: str, b: str) -> str:
    return hashlib.sha256(f"{a}|{b}".encode()).hexdigest()


def merkle_root(leaves: list[str]) -> str:
    if not leaves:
        return hashlib.sha256(b"empty").hexdigest()
    level = list(leaves)
    while len(level) > 1:
        nxt: list[str] = []
        for i in range(0, len(level), 2):
            left = level[i]
            right = level[i + 1] if i + 1 < len(level) else left
            nxt.append(_hash_pair(left, right))
        level = nxt
    return level[0]


def _root_key(ctx: ProjectContext) -> str:
    return str(ctx.root.resolve())


def _load_incr_disk(ctx: ProjectContext) -> dict[str, Any] | None:
    path = ctx.aegis_dir / "evidence" / "merkle_incr.json"
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _save_incr_disk(ctx: ProjectContext, state: dict[str, Any]) -> None:
    path = ctx.aegis_dir / "evidence" / "merkle_incr.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _finalize_peaks(peaks: list[str]) -> str:
    if not peaks:
        return hashlib.sha256(b"empty").hexdigest()
    level = list(peaks)
    while len(level) > 1:
        nxt: list[str] = []
        for i in range(0, len(level), 2):
            left = level[i]
            right = level[i + 1] if i + 1 < len(level) else left
            nxt.append(_hash_pair(left, right))
        level = nxt
    return level[0]


def _append_incr(state: dict[str, Any] | None, leaf_hash: str) -> dict[str, Any]:
    count = int((state or {}).get("count") or 0)
    peaks = list((state or {}).get("peaks") or [])
    idx = count
    h = leaf_hash
    while idx % 2 == 1:
        if peaks:
            h = _hash_pair(peaks.pop(), h)
        idx //= 2
    peaks.append(h)
    return {
        "schema": "aegis.merkle.incr.v1",
        "count": count + 1,
        "peaks": peaks,
        "root": _finalize_peaks(peaks),
        "last_leaf": leaf_hash,
    }


def note_chain_leaf(ctx: ProjectContext, leaf_hash: str) -> None:
    """Evidence append 时增量更新 Merkle（P3）。"""
    key = _root_key(ctx)
    with _lock:
        state = _incr.get(key) or _load_incr_disk(ctx)
        state = _append_incr(state, leaf_hash)
        _incr[key] = state
    _save_incr_disk(ctx, state)


def compute_chain_merkle(ctx: ProjectContext) -> dict[str, Any]:
    key = _root_key(ctx)
    with _lock:
        state = _incr.get(key) or _load_incr_disk(ctx)
    chain = ctx.aegis_dir / "evidence" / "chain.jsonl"
    leaves: list[str] = []
    if chain.is_file():
        for line in chain.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            data = json.loads(line)
            leaves.append(str(data.get("hash") or ""))
    if state and int(state.get("count") or state.get("leaf_count") or 0) == len(leaves) and leaves:
        root = str(state.get("root") or merkle_root(leaves))
    else:
        root = merkle_root(leaves)
    return {
        "schema": "aegis.merkle.v1",
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "leaf_count": len(leaves),
        "root": root,
        "alg": "sha256-pair",
        "incremental": bool(state),
    }


def write_merkle(ctx: ProjectContext) -> Path:
    payload = compute_chain_merkle(ctx)
    out = ctx.aegis_dir / "evidence" / "merkle.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out


def verify_merkle(ctx: ProjectContext) -> list[str]:
    path = ctx.aegis_dir / "evidence" / "merkle.json"
    if not path.is_file():
        return ["missing merkle.json — run aegisctl audit merkle"]
    stored = json.loads(path.read_text(encoding="utf-8"))
    fresh = compute_chain_merkle(ctx)
    if stored.get("root") != fresh.get("root"):
        return [
            f"merkle root mismatch stored={stored.get('root','')[:16]}… "
            f"computed={fresh.get('root','')[:16]}…"
        ]
    if int(stored.get("leaf_count") or -1) != int(fresh.get("leaf_count") or -2):
        return ["merkle leaf_count mismatch"]
    return []


def write_anchor(ctx: ProjectContext, *, note: str = "") -> Path:
    """外锚：把当前 merkle root 固化到 anchors/（可再对接 TSA/cosign）。"""
    payload = compute_chain_merkle(ctx)
    write_merkle(ctx)
    stamp = payload["ts"].replace(":", "").replace("-", "")
    out_dir = ctx.aegis_dir / "anchors"
    out_dir.mkdir(parents=True, exist_ok=True)
    anchor = {
        "schema": "aegis.anchor.v1",
        "anchored_at": payload["ts"],
        "merkle_root": payload["root"],
        "leaf_count": payload["leaf_count"],
        "note": note or "local_anchor",
        "method": "file_timestamp",  # placeholder for cosign/TSA
    }
    path = out_dir / f"anchor-{stamp}.json"
    path.write_text(json.dumps(anchor, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out_dir / "latest.json").write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    return path

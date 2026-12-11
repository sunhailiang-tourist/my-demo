"""Skill 签名校验（Ed25519 可选 · HMAC 默认易上手）。

作用：regulated 强制验签；standard 可警告。
业务关联：ASI04 供应链 · Pack finance。
上游：aegisctl skill validate/sign
下游：certify · red-team
"""

from __future__ import annotations

import hashlib
import hmac
import json
from pathlib import Path

from aegis_govern.core.ceremony import load_policy
from aegis_govern.core.pipeline.signing import load_or_create_key, sign_payload, verify_signature
from aegis_govern.core.project import ProjectContext


def skill_sidecar(path: Path) -> Path:
    return path.with_suffix(path.suffix + ".sig")


def content_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sign_skill_file(ctx: ProjectContext, path: Path) -> Path:
    key = load_or_create_key(ctx)
    digest = content_digest(path)
    sig = sign_payload(key, digest)
    side = skill_sidecar(path)
    side.write_text(
        json.dumps({"alg": "hmac-sha256", "digest": digest, "signature": sig}, indent=2)
        + "\n",
        encoding="utf-8",
    )
    return side


def verify_skill_file(
    ctx: ProjectContext, path: Path, *, require_signature: bool | None = None
) -> list[str]:
    policy = load_policy(ctx)
    need = require_signature if require_signature is not None else policy.require_evidence_sign
    side = skill_sidecar(path)
    if not side.is_file():
        if need:
            return [f"skill unsigned (missing {side.name}) — run aegisctl skill sign"]
        return []
    try:
        data = json.loads(side.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return ["skill signature file corrupt"]
    digest = content_digest(path)
    if data.get("digest") != digest:
        return ["skill content digest mismatch (tampered?)"]
    key = load_or_create_key(ctx)
    if not verify_signature(key, digest, str(data.get("signature") or "")):
        return ["skill signature invalid"]
    return []

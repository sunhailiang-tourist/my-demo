"""证据签名（HMAC）— Evidence v2 可选防篡改。

作用：regulated 档强制对 chain 条目 meta 附加 signature。
业务关联：金融取证 · certify silver/gold。
上游：AEGIS_EVIDENCE_KEY 或 .aegis/keys/evidence.hmac
下游：EvidenceChain.append · verify
"""

from __future__ import annotations

import hashlib
import hmac
import os
from pathlib import Path

from aegis_govern.core.project import ProjectContext


def evidence_key_path(ctx: ProjectContext) -> Path:
    return ctx.aegis_dir / "keys" / "evidence.hmac"


def load_or_create_key(ctx: ProjectContext) -> bytes:
    env = os.environ.get("AEGIS_EVIDENCE_KEY")
    if env:
        return env.encode("utf-8")
    path = evidence_key_path(ctx)
    if path.is_file():
        return path.read_bytes().strip()
    path.parent.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(os.urandom(32)).hexdigest().encode("utf-8")
    path.write_bytes(key + b"\n")
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return key


def sign_payload(key: bytes, payload: str) -> str:
    return hmac.new(key, payload.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_signature(key: bytes, payload: str, signature: str) -> bool:
    expected = sign_payload(key, payload)
    return hmac.compare_digest(expected, signature)

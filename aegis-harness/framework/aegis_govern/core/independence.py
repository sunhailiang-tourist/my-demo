"""跨 harness 独立性 + DSSE 旁证信封（H1）。

作用：实现方 harness 不得兼任审查方；签发可核验审查证明。
业务关联：AI-SDLC IndependenceViolated · Maker≠Checker 机械层。
上游：.aegis/independence.yaml · attestations/
下游：gate delivery/pr · certify · CLI independence
"""

from __future__ import annotations

import base64
import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from aegis_govern.core.pipeline.signing import load_or_create_key, sign_payload, verify_signature
from aegis_govern.core.project import ProjectContext

HARNESS_ALIASES = {
    "claude": {"claude", "claude-code", "anthropic"},
    "codex": {"codex", "openai-codex", "openai"},
    "cursor": {"cursor", "composer"},
    "openhands": {"openhands", "oh"},
    "human": {"human", "manual", "reviewer"},
}


@dataclass
class IndependencePolicy:
    enforce: bool = False
    implement_harness: str | None = None
    review_harnesses: list[str] = field(default_factory=list)
    require_dsse: bool = True


@dataclass
class IndependenceReport:
    ok: bool
    violated: bool
    reason: str
    implement: str | None
    reviewers: list[str]
    attestation_path: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _norm(name: str) -> str:
    n = name.strip().lower()
    for canon, aliases in HARNESS_ALIASES.items():
        if n == canon or n in aliases:
            return canon
    return n


def load_independence_policy(ctx: ProjectContext) -> IndependencePolicy:
    path = ctx.aegis_dir / "independence.yaml"
    data: dict[str, Any] = {}
    if path.is_file():
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    elif ctx.config_file.is_file():
        cfg = yaml.safe_load(ctx.config_file.read_text(encoding="utf-8")) or {}
        data = cfg.get("independence") or {}
    if not isinstance(data, dict):
        data = {}
    return IndependencePolicy(
        enforce=bool(data.get("enforce", False)),
        implement_harness=str(data["implement_harness"]) if data.get("implement_harness") else None,
        review_harnesses=[str(x) for x in (data.get("review_harnesses") or [])],
        require_dsse=bool(data.get("require_dsse", True)),
    )


def ensure_independence_template(ctx: ProjectContext) -> Path:
    path = ctx.aegis_dir / "independence.yaml"
    if path.is_file():
        return path
    body = {
        "enforce": False,
        "implement_harness": "cursor",
        "review_harnesses": ["codex", "human"],
        "require_dsse": True,
    }
    path.write_text(yaml.safe_dump(body, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return path


def check_independence(
    ctx: ProjectContext,
    *,
    implement: str | None = None,
    reviewers: list[str] | None = None,
) -> IndependenceReport:
    pol = load_independence_policy(ctx)
    impl = _norm(implement or pol.implement_harness or "")
    revs = [_norm(r) for r in (reviewers if reviewers is not None else pol.review_harnesses)]
    if not pol.enforce:
        return IndependenceReport(
            ok=True,
            violated=False,
            reason="enforce=false",
            implement=impl or None,
            reviewers=revs,
        )
    if not impl:
        return IndependenceReport(
            False, True, "IndependenceViolated: missing implement_harness", None, revs
        )
    if not revs:
        return IndependenceReport(
            False, True, "IndependenceViolated: no review_harnesses", impl, revs
        )
    if any(r == impl for r in revs):
        return IndependenceReport(
            False,
            True,
            f"IndependenceViolated: reviewer harness '{impl}' collides with implementer",
            impl,
            revs,
        )
    return IndependenceReport(
        ok=True,
        violated=False,
        reason="independent",
        implement=impl,
        reviewers=revs,
    )


def build_dsse_envelope(
    ctx: ProjectContext,
    *,
    payload: dict[str, Any],
    predicate_type: str = "https://aegis.dev/attestation/v1",
) -> dict[str, Any]:
    """简化 DSSE：payloadType + base64 payload + HMAC signatures（非 in-toto 全量）。"""
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    b64 = base64.b64encode(raw).decode("ascii")
    key = load_or_create_key(ctx)
    sig = sign_payload(key, f"DSSEv1|{predicate_type}|{b64}")
    return {
        "payloadType": predicate_type,
        "payload": b64,
        "signatures": [{"keyid": "aegis-hmac", "sig": sig}],
        "schema": "aegis.dsse.v1",
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def verify_dsse(ctx: ProjectContext, envelope: dict[str, Any]) -> list[str]:
    errs: list[str] = []
    if envelope.get("schema") != "aegis.dsse.v1":
        errs.append("unsupported DSSE schema")
    payload_type = str(envelope.get("payloadType") or "")
    b64 = str(envelope.get("payload") or "")
    sigs = envelope.get("signatures") or []
    if not b64 or not sigs:
        errs.append("missing payload or signatures")
        return errs
    key = load_or_create_key(ctx)
    expected_ok = False
    for s in sigs:
        sig = str((s or {}).get("sig") or "")
        if verify_signature(key, f"DSSEv1|{payload_type}|{b64}", sig):
            expected_ok = True
            break
    if not expected_ok:
        errs.append("DSSE signature verify failed")
    try:
        base64.b64decode(b64.encode("ascii"), validate=True)
    except Exception as exc:  # noqa: BLE001
        errs.append(f"payload b64 invalid: {exc}")
    return errs


def write_review_attestation(
    ctx: ProjectContext,
    *,
    implement: str,
    reviewers: list[str],
    subject: str,
    verdict: str = "approved",
) -> Path:
    report = check_independence(ctx, implement=implement, reviewers=reviewers)
    if report.violated:
        raise ValueError(report.reason)
    payload = {
        "subject": subject,
        "implement_harness": _norm(implement),
        "review_harnesses": [_norm(r) for r in reviewers],
        "verdict": verdict,
        "content_digest": hashlib.sha256(subject.encode()).hexdigest(),
    }
    env = build_dsse_envelope(ctx, payload=payload)
    out = ctx.aegis_dir / "attestations"
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = out / f"review-{stamp}.dsse.json"
    path.write_text(json.dumps(env, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "latest-review.dsse.json").write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    report.attestation_path = str(path)
    return path


def verify_latest_review(ctx: ProjectContext) -> list[str]:
    path = ctx.aegis_dir / "attestations" / "latest-review.dsse.json"
    if not path.is_file():
        pol = load_independence_policy(ctx)
        if pol.enforce and pol.require_dsse:
            return ["missing latest-review.dsse.json"]
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    errs = verify_dsse(ctx, data)
    # also decode and check independence inside payload
    try:
        raw = base64.b64decode(data["payload"].encode("ascii"))
        payload = json.loads(raw.decode("utf-8"))
        rep = check_independence(
            ctx,
            implement=str(payload.get("implement_harness")),
            reviewers=[str(x) for x in payload.get("review_harnesses") or []],
        )
        if rep.violated:
            errs.append(rep.reason)
    except Exception as exc:  # noqa: BLE001
        errs.append(f"payload decode: {exc}")
    return errs

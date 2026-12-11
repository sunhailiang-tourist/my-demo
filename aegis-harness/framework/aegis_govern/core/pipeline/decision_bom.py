"""Decision BOM — 按需完备重建单次治理判决（G1 · AGT ADR-0018 对齐）。

作用：给定 pdr_id / decision_id，从 PDR·Evidence·Runtime·Trust·OTel 信号重建 BOM。
业务关联：Art.12 15 分钟取证 · certify · audit bom。
上游：PDRStore · EvidenceChain · runtime attestation · trust
下游：CLI · compliance pack · completeness_score
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from aegis_govern.core.interceptor.pdr import PDR, PDRStore
from aegis_govern.core.project import ProjectContext

REQUIRED_FIELDS = (
    "agent_identity",
    "action_type",
    "decision_outcome",
    "policy_id",
    "human_principal",
)


@dataclass
class BomField:
    name: str
    value: str | None
    present: bool
    source: str


@dataclass
class DecisionBOM:
    decision_id: str
    timestamp: str
    completeness_score: float
    fields: list[BomField]
    sources_queried: list[str]
    gaps: list[str] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision_id": self.decision_id,
            "timestamp": self.timestamp,
            "completeness_score": self.completeness_score,
            "gaps": self.gaps,
            "sources_queried": self.sources_queried,
            "fields": [asdict(f) for f in self.fields],
            "raw": self.raw,
        }

    def to_markdown(self) -> str:
        lines = [
            f"# Decision BOM — `{self.decision_id}`",
            "",
            f"- completeness: **{self.completeness_score:.2f}**",
            f"- timestamp: `{self.timestamp}`",
            f"- sources: {', '.join(self.sources_queried) or '—'}",
            "",
            "## Fields",
            "",
        ]
        for f in self.fields:
            mark = "OK" if f.present else "MISSING"
            lines.append(f"- [{mark}] `{f.name}` = {f.value or '—'} _(src={f.source})_")
        if self.gaps:
            lines.extend(["", "## Gaps", ""])
            for g in self.gaps:
                lines.append(f"- {g}")
        lines.append("")
        return "\n".join(lines)


def _field(name: str, value: Any, source: str) -> BomField:
    present = value is not None and str(value).strip() != ""
    return BomField(name=name, value=str(value) if present else None, present=present, source=source)


def _load_pdr(ctx: ProjectContext, decision_id: str) -> PDR | None:
    return PDRStore(ctx).get(decision_id)


def _evidence_meta_for_session(ctx: ProjectContext, session_id: str | None) -> dict[str, str]:
    path = ctx.aegis_dir / "evidence" / "chain.jsonl"
    if not path.is_file() or not session_id:
        return {}
    for line in reversed(path.read_text(encoding="utf-8").splitlines()):
        if not line.strip():
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            continue
        meta = data.get("meta") or {}
        if str(meta.get("session_id") or "") == session_id:
            return {str(k): str(v) for k, v in meta.items()}
    return {}


def _runtime_attestation(ctx: ProjectContext) -> dict[str, str]:
    path = ctx.aegis_dir / "runtime" / "attestation.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return {str(k): str(v) for k, v in data.items()}


def _trust_snapshot(ctx: ProjectContext) -> dict[str, str]:
    from aegis_govern.core.trust import load_trust

    t = load_trust(ctx)
    return {
        "score": f"{t.score:.2f}",
        "tier": t.tier,
        "delegation_scope": t.delegation_scope or "",
    }


def build_decision_bom(ctx: ProjectContext, decision_id: str) -> DecisionBOM:
    sources: list[str] = []
    gaps: list[str] = []
    fields: list[BomField] = []
    raw: dict[str, Any] = {}

    pdr = _load_pdr(ctx, decision_id)
    if pdr:
        sources.append("pdr")
        raw["pdr"] = {
            "id": pdr.id,
            "ts": pdr.ts,
            "verdict": pdr.verdict,
            "policy_id": pdr.policy_id,
            "action_type": pdr.action_type,
            "path": pdr.path,
            "reason": pdr.reason,
            "session_id": pdr.session_id,
            "human_principal": pdr.human_principal,
            "agent_id": pdr.agent_id,
            "delegation_scope": pdr.delegation_scope,
            "adapter": pdr.adapter,
            "required_stamp": pdr.required_stamp,
            "plan_ref": pdr.plan_ref,
            "ac_ref": pdr.ac_ref,
            "override_kind": pdr.override_kind,
        }
        fields.extend(
            [
                _field("agent_identity", pdr.agent_id, "pdr"),
                _field("action_type", pdr.action_type, "pdr"),
                _field("decision_outcome", pdr.verdict, "pdr"),
                _field("policy_id", pdr.policy_id, "pdr"),
                _field("human_principal", pdr.human_principal, "pdr"),
                _field("path", pdr.path, "pdr"),
                _field("session_id", pdr.session_id, "pdr"),
                _field("delegation_scope", pdr.delegation_scope, "pdr"),
                _field("required_stamp", pdr.required_stamp, "pdr"),
                _field("plan_ref", pdr.plan_ref, "pdr"),
                _field("ac_ref", pdr.ac_ref, "pdr"),
                _field("reason", pdr.reason, "pdr"),
            ]
        )
        ts = pdr.ts
        sid = pdr.session_id
    else:
        gaps.append(f"PDR not found: {decision_id}")
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        sid = None
        for name in REQUIRED_FIELDS:
            fields.append(_field(name, None, "missing"))

    ev_meta = _evidence_meta_for_session(ctx, sid)
    if ev_meta:
        sources.append("evidence")
        raw["evidence_meta"] = ev_meta
        if not any(f.name == "session_id" and f.present for f in fields):
            fields.append(_field("session_id", ev_meta.get("session_id"), "evidence"))

    att = _runtime_attestation(ctx)
    if att:
        sources.append("runtime_attestation")
        raw["runtime_attestation"] = att
        fields.append(_field("runtime_sandbox", att.get("sandbox"), "runtime_attestation"))
        fields.append(_field("runtime_host", att.get("host"), "runtime_attestation"))
    else:
        gaps.append("runtime attestation missing")

    trust = _trust_snapshot(ctx)
    sources.append("trust")
    raw["trust"] = trust
    fields.append(_field("trust_score", trust.get("score"), "trust"))
    fields.append(_field("trust_tier", trust.get("tier"), "trust"))

    # OTel correlation (latest matching session if any)
    tel = ctx.aegis_dir / "telemetry" / "events.jsonl"
    otel_id = None
    if tel.is_file() and sid:
        sources.append("otel")
        for line in reversed(tel.read_text(encoding="utf-8").splitlines()):
            if not line.strip():
                continue
            try:
                data = json.loads(line)
            except json.JSONDecodeError:
                continue
            attrs = data.get("attributes") or {}
            if str(attrs.get("session_id") or "") == sid and attrs.get("pdr_id") == decision_id:
                otel_id = data.get("ts")
                break
            if str(attrs.get("session_id") or "") == sid and otel_id is None:
                otel_id = data.get("ts")
        fields.append(_field("otel_correlated", otel_id or "session_only", "otel"))

    # completeness over required + important optional
    scored = [
        "agent_identity",
        "action_type",
        "decision_outcome",
        "policy_id",
        "human_principal",
        "session_id",
        "runtime_sandbox",
        "trust_score",
    ]
    present_map = {f.name: f.present for f in fields}
    hit = sum(1 for n in scored if present_map.get(n))
    score = hit / len(scored) if scored else 0.0
    for n in REQUIRED_FIELDS:
        if not present_map.get(n):
            gaps.append(f"required field missing: {n}")

    return DecisionBOM(
        decision_id=decision_id,
        timestamp=ts,
        completeness_score=round(score, 3),
        fields=fields,
        sources_queried=sources,
        gaps=gaps,
        raw=raw,
    )


def write_decision_bom(ctx: ProjectContext, bom: DecisionBOM) -> Path:
    out = ctx.aegis_dir / "exports" / "bom"
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{bom.decision_id}.json"
    path.write_text(json.dumps(bom.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / f"{bom.decision_id}.md").write_text(bom.to_markdown(), encoding="utf-8")
    return path

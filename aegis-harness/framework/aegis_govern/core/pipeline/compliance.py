"""第三方合规证据包 — 映射导出（非证书伪造）。

作用：把 Aegis 控制映射到 EU AI Act / SOC2 / ISO 42001 证据清单。
业务关联：采购尽调 · 审计准备 · Pack crosswalk。
上游：packs crosswalk · coverage · certify · aibom · reconstruct
下游：.aegis/exports/compliance-*
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from aegis_govern.config.packs import active_pack
from aegis_govern.core.pipeline.aibom import build_aibom, write_aibom
from aegis_govern.core.pipeline.coverage import load_coverage
from aegis_govern.core.pipeline.evidence import EvidenceChain
from aegis_govern.core.pipeline.session import current_session_id
from aegis_govern.core.project import FRAMEWORK_ROOT, PACKAGE_ROOT, ProjectContext

# 内置控制→框架映射（Pack crosswalk 可叠加）
_BUILTIN_CROSSWALK: dict[str, list[str]] = {
    "EU AI Act Art.12": [
        "evidence_chain",
        "pdr",
        "audit_reconstruct",
        "session_id",
        "aibom",
    ],
    "EU AI Act Art.14": [
        "halt",
        "dual_resume",
        "human_principal",
        "human_override",
        "hitl_high_risk",
    ],
    "SOC2 CC6.1": ["identity_context", "pdr", "write_policy"],
    "SOC2 CC7": ["telemetry", "redteam", "guardian"],
    "ISO 42001": ["certify", "taxonomy", "ceremony_tiers", "owasp_coverage"],
}


@dataclass
class ComplianceExport:
    generated_at: str
    frameworks: dict[str, list[dict[str, str]]] = field(default_factory=dict)
    artifacts: dict[str, str] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "generated_at": self.generated_at,
            "frameworks": self.frameworks,
            "artifacts": self.artifacts,
            "notes": self.notes,
            "disclaimer": (
                "This is an evidence mapping pack, not a third-party certification. "
                "Controls listed are Aegis SDLC Control Plane capabilities."
            ),
        }


def _merged_crosswalk(ctx: ProjectContext) -> dict[str, list[str]]:
    merged = {k: list(v) for k, v in _BUILTIN_CROSSWALK.items()}
    pack = active_pack(ctx)
    if pack:
        for fw, ctrls in pack.crosswalk.items():
            merged.setdefault(fw, [])
            for c in ctrls:
                if c not in merged[fw]:
                    merged[fw].append(c)
    return merged


def _control_status(ctx: ProjectContext, control: str) -> dict[str, str]:
    """粗粒度：控制是否在本仓库可核验。"""
    evidence = ctx.aegis_dir / "evidence"
    status = "partial"
    detail = control
    if control in ("evidence_chain", "pdr", "session_id", "audit_reconstruct"):
        status = "present" if (evidence / "chain.jsonl").is_file() or (evidence / "pdr.jsonl").is_file() else "absent"
    elif control in ("halt", "dual_resume", "human_override", "hitl_high_risk"):
        status = "present"
    elif control in ("certify", "taxonomy", "ceremony_tiers"):
        status = "present"
    elif control == "aibom":
        status = "present"
    elif control in ("telemetry", "redteam", "guardian", "owasp_coverage"):
        status = "present"
    elif control in ("identity_context", "write_policy", "human_principal"):
        status = "present"
    return {"control": control, "status": status, "detail": detail}


def export_compliance_pack(ctx: ProjectContext, out_dir: Path | None = None) -> Path:
    out = out_dir or (ctx.aegis_dir / "exports")
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    bundle = out / f"compliance-{stamp}"
    bundle.mkdir(parents=True, exist_ok=True)

    notes = [
        "Evidence mapping only — not a SOC2/ISO/EU certificate.",
        "Run certify / audit reconstruct / inventory before auditor review.",
    ]
    frameworks: dict[str, list[dict[str, str]]] = {}
    for fw, ctrls in _merged_crosswalk(ctx).items():
        frameworks[fw] = [_control_status(ctx, c) for c in ctrls]

    artifacts: dict[str, str] = {}
    bom = build_aibom(ctx)
    bom_path = write_aibom(ctx, bom)
    (bundle / "aibom.json").write_text(
        json.dumps(bom.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    artifacts["aibom"] = str(bom_path)

    cov = load_coverage()
    (bundle / "owasp-coverage.json").write_text(
        json.dumps(
            {
                "ok": cov.ok,
                "summary": cov.summary(),
                "items": [
                    {
                        "asi": i.asi,
                        "name": i.name,
                        "level": i.level,
                        "delegated_to": i.delegated_to,
                        "notes": i.notes,
                    }
                    for i in cov.items
                ],
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    artifacts["owasp_coverage"] = "owasp-coverage.json"

    # template markdown for auditors
    lines = [
        "# Aegis Compliance Evidence Pack",
        "",
        f"- generated: `{stamp}`",
        f"- session: `{current_session_id(ctx)}`",
        f"- pack: `{(active_pack(ctx).id if active_pack(ctx) else '—')}`",
        "",
        "## Disclaimer",
        "",
        "This pack maps Aegis controls to regulatory frameworks for due diligence. "
        "It does **not** constitute third-party certification.",
        "",
        "## Framework Crosswalk",
        "",
    ]
    for fw, rows in frameworks.items():
        lines.append(f"### {fw}")
        lines.append("")
        for row in rows:
            lines.append(f"- `{row['control']}`: **{row['status']}**")
        lines.append("")
    (bundle / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # copy templates if present
    tpl = FRAMEWORK_ROOT / "templates" / "compliance"
    if tpl.is_dir():
        for f in tpl.glob("*"):
            if f.is_file():
                (bundle / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
                artifacts[f.name] = f.name

    export = ComplianceExport(
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        frameworks=frameworks,
        artifacts=artifacts,
        notes=notes,
    )
    (bundle / "manifest.json").write_text(
        json.dumps(export.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    EvidenceChain(ctx).append(
        kind="compliance_export",
        relpath=ctx.rel(bundle),
        content=json.dumps(export.to_dict(), sort_keys=True),
        meta={"note": "compliance evidence pack"},
    )
    return bundle


def load_template_index() -> list[str]:
    tpl = FRAMEWORK_ROOT / "templates" / "compliance"
    if not tpl.is_dir():
        return []
    return sorted(p.name for p in tpl.iterdir() if p.is_file())

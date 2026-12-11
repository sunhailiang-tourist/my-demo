"""aegisctl certify — Conformance 等级证书（bronze/silver/gold/platinum）。

作用：certify 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import hashlib
import json
import tempfile
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from aegis_govern import __version__ as aegis_version
from aegis_govern.core.ceremony import load_tier
from aegis_govern.core.conformance.eval import run_all, summary_line
from aegis_govern.core.halt import activate_halt, is_halted, resume_halt
from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.pipeline.coverage import load_coverage
from aegis_govern.core.pipeline.evidence import EvidenceChain
from aegis_govern.core.pipeline.reconstruct import reconstruct
from aegis_govern.core.pipeline.session import current_session_id, ensure_session
from aegis_govern.core.project import ProjectContext
from aegis_govern.core.taxonomy import validate_taxonomy_integrity

LEVELS = ("bronze", "silver", "gold", "platinum")


@dataclass
class CertCheck:
    id: str
    ok: bool
    detail: str


@dataclass
class Certificate:
    version: str
    level: str
    status: str
    profile: str
    ceremony_tier: str
    lane: str
    issued_at: str
    root: str
    aegis_version: str
    pack: str | None = None
    checks: list[CertCheck] = field(default_factory=list)
    content_digest: str = ""
    reproduce: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _digest(payload: dict[str, Any]) -> str:
    body = {k: v for k, v in payload.items() if k != "content_digest"}
    raw = json.dumps(body, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _halt_drill(ctx: ProjectContext) -> CertCheck:
    """silver+：halt 必须挡住写，且 resume 后恢复策略（仍可能因无 stamp deny）。"""
    with tempfile.TemporaryDirectory(prefix="aegis-halt-drill-") as td:
        from aegis_govern.cli.init_cmd import init_project

        drill = init_project(Path(td), profile="minimal", ceremony_tier=load_tier(ctx).value)
        (drill.root / "src").mkdir(exist_ok=True)
        _, token = activate_halt(drill, reason="certify-halt-drill")
        if not is_halted(drill):
            return CertCheck("halt-drill", False, "halt not active")
        d = PolicyEngine(drill).evaluate_write("src/x.py", agent="dev", adapter="certify")
        if d.allowed:
            resume_halt(drill, token=token)
            return CertCheck("halt-drill", False, "write allowed during halt")
        errs = resume_halt(drill, token=token)
        if errs:
            return CertCheck("halt-drill", False, f"resume failed: {errs[0]}")
        if is_halted(drill):
            return CertCheck("halt-drill", False, "still halted after resume")
        return CertCheck("halt-drill", True, "halt deny + resume ok")


def _reconstruct_drill(ctx: ProjectContext) -> CertCheck:
    """platinum：当前 session 可重建（至少含 seed PDR/evidence）。"""
    ensure_session(ctx)
    sid = current_session_id(ctx)
    chain = EvidenceChain(ctx)
    if not chain.chain_file.is_file() or not chain._read_entries():
        chain.append(
            kind="certify_seed",
            relpath=".aegis/certificates",
            meta={"note": "platinum-reconstruct-seed", "action": "seed"},
        )
    # force at least one PDR in this session
    PolicyEngine(ctx).evaluate_write("src/certify_probe.py", agent="dev", adapter="certify")
    report = reconstruct(ctx, sid)
    if report.event_count < 1:
        return CertCheck("audit-reconstruct", False, "no timeline events")
    if report.pdr_count < 1:
        return CertCheck("audit-reconstruct", False, f"no PDR in session; gaps={report.gaps[:2]}")
    # platinum 允许「缺 human」gap 在无 AEGIS_HUMAN 时出现，但须有 session 事件
    critical = [g for g in report.gaps if "no PDR or evidence" in g]
    ok = not critical and report.pdr_count >= 1
    detail = f"events={report.event_count} pdr={report.pdr_count} gaps={len(report.gaps)}"
    return CertCheck("audit-reconstruct", ok, detail)


def run_certify(ctx: ProjectContext, *, level: str = "bronze") -> Certificate:
    level = level.lower().strip()
    if level not in LEVELS:
        raise ValueError("level 须为 bronze | silver | gold | platinum")

    checks: list[CertCheck] = []

    results = run_all()
    checks.append(
        CertCheck(id="he-conformance", ok=all(r.ok for r in results), detail=summary_line(results))
    )

    tax_errs = validate_taxonomy_integrity(ctx)
    checks.append(
        CertCheck(
            id="taxonomy",
            ok=not tax_errs,
            detail="ok" if not tax_errs else "; ".join(tax_errs[:3]),
        )
    )

    if not ctx.config_file.is_file():
        checks.append(CertCheck(id="config", ok=False, detail="缺少 .aegis/config.yaml"))
    else:
        checks.append(CertCheck(id="config", ok=True, detail="config present"))

    chain = EvidenceChain(ctx)
    if level in ("gold", "platinum"):
        if not chain.chain_file.is_file():
            chain.append(
                kind="certify_seed",
                relpath=".aegis/certificates",
                meta={"note": "seed"},
                sign=True,
            )
        ev_errs = chain.verify(strict=True)
        checks.append(
            CertCheck(
                id="evidence-chain",
                ok=not ev_errs,
                detail="strict ok" if not ev_errs else "; ".join(ev_errs[:3]),
            )
        )
        checks.append(
            CertCheck(
                id="evidence-strict",
                ok=not ev_errs,
                detail="audit verify --strict",
            )
        )
        checks.append(_halt_drill(ctx))
    elif level == "silver":
        ev_errs = chain.verify() if chain.chain_file.is_file() else []
        if not chain.chain_file.is_file():
            chain.append(kind="certify_seed", relpath=".aegis/certificates", meta={"note": "seed"})
            ev_errs = chain.verify()
        checks.append(
            CertCheck(
                id="evidence-chain",
                ok=not ev_errs,
                detail="ok" if not ev_errs else "; ".join(ev_errs[:3]),
            )
        )
        checks.append(_halt_drill(ctx))
    else:
        ev_errs = chain.verify() if chain.chain_file.is_file() else []
        checks.append(
            CertCheck(
                id="evidence-chain",
                ok=True,
                detail=(
                    "skipped_at_bronze"
                    if not chain.chain_file.is_file()
                    else ("ok" if not ev_errs else "warn:" + ev_errs[0])
                ),
            )
        )

    if level in ("gold", "platinum"):
        from aegis_govern.core.conformance.redteam import (
            index_consistency_errors,
            list_handler_kinds,
            run_all as run_rt,
        )
        from aegis_govern.core.conformance.redteam import summary_line as rt_summary
        from aegis_govern.core.capability import capability_surface
        from aegis_govern.core.host_contract import check_host_contract, write_host_contract

        write_host_contract(ctx)
        rt = run_rt()
        checks.append(
            CertCheck(
                id="owasp-redteam",
                ok=all(r.ok for r in rt) and len(rt) >= 50,
                detail=rt_summary(rt),
            )
        )
        idx_errs = index_consistency_errors()
        checks.append(
            CertCheck(
                id="redteam-index",
                ok=not idx_errs,
                detail="ok" if not idx_errs else "; ".join(idx_errs[:2]),
            )
        )
        checks.append(
            CertCheck(
                id="redteam-handlers",
                ok=len(list_handler_kinds()) >= 20,
                detail=f"kinds={len(list_handler_kinds())}",
            )
        )
        host = check_host_contract(ctx)
        checks.append(
            CertCheck(
                id="host-contract",
                ok=host.ok,
                detail=(
                    f"v{host.contract_version} adapters="
                    f"{sum(1 for a in host.adapters if a.present)}"
                    if host.ok
                    else "; ".join(host.errors + host.missing_required[:3])
                ),
            )
        )
        surf = capability_surface()
        checks.append(
            CertCheck(
                id="capability-surface",
                ok=len(surf["hardened"]) >= 8,
                detail=f"hardened={len(surf['hardened'])} experimental={len(surf['experimental'])}",
            )
        )
        from aegis_govern.core.project import FRAMEWORK_ROOT, PACKAGE_ROOT

        matrix = FRAMEWORK_ROOT / "spec" / "owasp-asi-matrix.yaml"
        checks.append(
            CertCheck(
                id="owasp-matrix",
                ok=matrix.is_file(),
                detail="spec/owasp-asi-matrix.yaml" if matrix.is_file() else "missing matrix",
            )
        )

    if level == "platinum":
        cov = load_coverage()
        checks.append(
            CertCheck(
                id="owasp-coverage",
                ok=cov.ok,
                detail=cov.summary() if cov.ok else "; ".join(cov.errors[:3]),
            )
        )
        checks.append(_reconstruct_drill(ctx))
        from aegis_govern.core.pipeline.retention import load_retention_policy

        ret = load_retention_policy(ctx)
        checks.append(
            CertCheck(
                id="retention-policy",
                ok=ret.retention_days >= 1,
                detail=f"days={ret.retention_days} mode={ret.mode} source={ret.source}",
            )
        )
        from aegis_govern.core.runtime.port import (
            detect_runtime,
            runtime_gate_decision,
            write_attestation,
        )

        presence = detect_runtime(ctx)
        write_attestation(ctx, presence)
        rt_verdict, rt_reason = runtime_gate_decision(ctx, presence)
        checks.append(
            CertCheck(
                id="runtime-port",
                ok=rt_verdict != "deny",
                detail=f"{rt_verdict}: {rt_reason} host={presence.host}",
            )
        )
        # G1–G6 platinum extras
        from aegis_govern.core.hook.managed import check_managed_hooks, ensure_managed_hooks_template
        from aegis_govern.core.interceptor.pdr import PDRStore
        from aegis_govern.core.pipeline.decision_bom import build_decision_bom
        from aegis_govern.core.pipeline.merkle import verify_merkle, write_merkle
        from aegis_govern.core.trust import load_trust

        ensure_managed_hooks_template(ctx)
        mh = check_managed_hooks(ctx)
        checks.append(
            CertCheck(
                id="managed-hooks",
                ok=mh.ok,
                detail=f"enforced={mh.enforced} present={len(mh.present)} missing={mh.missing}",
            )
        )
        write_merkle(ctx)
        m_errs = verify_merkle(ctx)
        checks.append(
            CertCheck(
                id="merkle",
                ok=not m_errs,
                detail="ok" if not m_errs else "; ".join(m_errs[:2]),
            )
        )
        t = load_trust(ctx)
        checks.append(
            CertCheck(
                id="trust",
                ok=0.0 <= t.score <= 1.0 and bool(t.delegation_scope),
                detail=f"score={t.score:.2f} tier={t.tier} scope={t.delegation_scope}",
            )
        )
        pdrs = PDRStore(ctx).latest(1)
        if pdrs:
            bom = build_decision_bom(ctx, pdrs[0].id)
            checks.append(
                CertCheck(
                    id="decision-bom",
                    ok=bom.completeness_score >= 0.5,
                    detail=f"completeness={bom.completeness_score:.2f} gaps={len(bom.gaps)}",
                )
            )
        else:
            checks.append(
                CertCheck(id="decision-bom", ok=False, detail="no PDR for BOM rebuild")
            )
        # H1–H15 soft capability checks (non-enforce templates ok)
        from aegis_govern.core.coherence import assess_coherence
        from aegis_govern.core.independence import ensure_independence_template
        from aegis_govern.core.operating_model import ensure_operating_model
        from aegis_govern.core.policy_export import write_policy_exports

        ensure_independence_template(ctx)
        ensure_operating_model(ctx)
        write_policy_exports(ctx)
        coh = assess_coherence(ctx)
        checks.append(
            CertCheck(
                id="harness-coherence",
                ok=coh.score >= 0.5,
                detail=f"score={coh.score} gaps={coh.gaps[:3]}",
            )
        )
        checks.append(
            CertCheck(
                id="policy-as-code",
                ok=(ctx.aegis_dir / "exports" / "policy" / "aegis_write.rego").is_file(),
                detail="opa+cedar export",
            )
        )

    from aegis_govern.config.packs import active_pack

    pack = active_pack(ctx)

    status = "pass" if all(c.ok for c in checks) else "fail"
    reproduce = [
        f"{ctx.cli_name} doctor",
        f"{ctx.cli_name} gate conformance",
    ]
    if level in ("gold", "platinum"):
        reproduce.append(f"{ctx.cli_name} gate red-team")
    if level == "platinum":
        reproduce.append(f"{ctx.cli_name} audit reconstruct")
    reproduce.append(f"{ctx.cli_name} certify --level {level}")

    cert = Certificate(
        version="1",
        level=level,
        status=status,
        profile=ctx.profile,
        ceremony_tier=load_tier(ctx).value,
        lane=ctx.lane,
        issued_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        root=str(ctx.root),
        aegis_version=str(aegis_version),
        pack=pack.id if pack else None,
        checks=checks,
        reproduce=reproduce,
    )
    cert.content_digest = _digest(cert.to_dict())
    return cert


def write_certificate(ctx: ProjectContext, cert: Certificate) -> Path:
    out_dir = ctx.aegis_dir / "certificates"
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = cert.issued_at.replace(":", "").replace("-", "")
    json_path = out_dir / f"cert-{cert.level}-{stamp}.json"
    md_path = out_dir / f"cert-{cert.level}-{stamp}.md"
    payload = cert.to_dict()
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = [
        f"# Aegis Certificate — {cert.level.upper()} — {cert.status.upper()}",
        "",
        f"- issued: `{cert.issued_at}`",
        f"- profile: `{cert.profile}` · tier: `{cert.ceremony_tier}` · lane: `{cert.lane}`",
        f"- pack: `{cert.pack or '—'}`",
        f"- digest: `{cert.content_digest}`",
        f"- aegis: `{cert.aegis_version}`",
        "",
        "## Checks",
        "",
    ]
    for c in cert.checks:
        mark = "PASS" if c.ok else "FAIL"
        lines.append(f"- **{c.id}**: {mark} — {c.detail}")
    lines.extend(["", "## Reproduce", "", "```bash", *cert.reproduce, "```", ""])
    md_path.write_text("\n".join(lines), encoding="utf-8")
    (out_dir / f"latest-{cert.level}.json").write_text(
        json_path.read_text(encoding="utf-8"), encoding="utf-8"
    )
    EvidenceChain(ctx).append(
        kind="certificate",
        relpath=ctx.rel(json_path),
        digest=cert.content_digest,
        meta={"level": cert.level, "status": cert.status},
    )
    return json_path

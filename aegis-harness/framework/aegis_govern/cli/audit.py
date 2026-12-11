"""aegisctl audit — 证据链校验 · 导出 · 会话重建 · 留存。

作用：audit 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from aegis_govern.core.pipeline.evidence import EvidenceChain
from aegis_govern.core.pipeline.reconstruct import reconstruct, write_reconstruct_artifact
from aegis_govern.core.pipeline.retention import apply_retention, load_retention_policy
from aegis_govern.core.pipeline.session import current_session_id, ensure_session, rotate_session
from aegis_govern.core.project import ProjectContext


def audit_verify(ctx: ProjectContext, *, strict: bool = False) -> int:
    errors = EvidenceChain(ctx).verify(strict=strict)
    merkle = ctx.aegis_dir / "evidence" / "merkle.json"
    if merkle.is_file():
        from aegis_govern.core.pipeline.merkle import verify_merkle

        errors.extend(verify_merkle(ctx))
    if errors:
        label = "Evidence chain STRICT FAILED:" if strict else "Evidence chain FAILED:"
        print(label, file=sys.stderr)
        for e in errors:
            print(f"  {e}", file=sys.stderr)
        return 1
    print("Evidence chain OK" + (" (strict)" if strict else ""))
    return 0


def audit_export(
    ctx: ProjectContext,
    out: Path | None,
    *,
    from_ts: str | None = None,
    to_ts: str | None = None,
    session_id: str | None = None,
) -> int:
    out_dir = out or (ctx.aegis_dir / "exports")
    bundle = EvidenceChain(ctx).export_bundle(
        out_dir, from_ts=from_ts, to_ts=to_ts, session_id=session_id
    )
    print(f"Audit bundle exported: {bundle}")
    pdr_idx = bundle / "pdr-index.json"
    if pdr_idx.is_file():
        print(f"  PDR index: {pdr_idx}")
    timeline = bundle / "timeline.json"
    if timeline.is_file():
        print(f"  Timeline:  {timeline}")
    return 0


def audit_reconstruct(ctx: ProjectContext, session_id: str | None) -> int:
    sid = session_id or current_session_id(ctx)
    report = reconstruct(ctx, sid)
    path = write_reconstruct_artifact(ctx, report)
    print(report.to_markdown())
    print(f"Wrote: {path}")
    return 0 if report.ok else 1


def audit_session_show(ctx: ProjectContext) -> int:
    sess = ensure_session(ctx)
    print(f"session_id: {sess.session_id}")
    print(f"  started_at: {sess.started_at}")
    print(f"  source:     {sess.source}")
    print(f"  human:      {sess.human_principal}")
    print(f"  agent:      {sess.agent_id}")
    print(f"  lane:       {sess.lane}")
    return 0


def audit_session_rotate(ctx: ProjectContext) -> int:
    sess = rotate_session(ctx)
    print(f"OK: new session_id={sess.session_id}")
    return 0


def audit_retain(ctx: ProjectContext, *, apply: bool = False) -> int:
    policy = load_retention_policy(ctx)
    report = apply_retention(ctx, dry_run=not apply)
    print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    print(
        f"policy: retention_days={policy.retention_days} mode={policy.mode} source={policy.source}"
    )
    if not apply:
        print("Dry-run only. Re-run with --apply to archive/delete expired rows.")
    return 0


def audit_compliance(ctx: ProjectContext, out: Path | None = None) -> int:
    from aegis_govern.core.pipeline.compliance import export_compliance_pack
    from aegis_govern.core.telemetry import emit

    bundle = export_compliance_pack(ctx, out)
    emit(ctx, "aegis.audit.export", {"kind": "compliance", "path": str(bundle)})
    print(f"Compliance evidence pack: {bundle}")
    print(f"  manifest: {bundle / 'manifest.json'}")
    return 0


def cmd_inventory(ctx: ProjectContext) -> int:
    from aegis_govern.core.pipeline.aibom import build_aibom, write_aibom
    from aegis_govern.core.telemetry import emit

    bom = build_aibom(ctx)
    path = write_aibom(ctx, bom)
    emit(ctx, "aegis.inventory", {"digest": bom.content_digest, "components": str(len(bom.components))})
    print(json.dumps(bom.to_dict(), indent=2, ensure_ascii=False))
    print(f"Wrote: {path}")
    return 0


def audit_bom(ctx: ProjectContext, decision_id: str) -> int:
    from aegis_govern.core.pipeline.decision_bom import build_decision_bom, write_decision_bom

    bom = build_decision_bom(ctx, decision_id)
    path = write_decision_bom(ctx, bom)
    print(bom.to_markdown())
    print(f"Wrote: {path}")
    return 0 if bom.completeness_score >= 0.5 else 1


def audit_merkle(ctx: ProjectContext) -> int:
    from aegis_govern.core.pipeline.merkle import verify_merkle, write_merkle

    path = write_merkle(ctx)
    errs = verify_merkle(ctx)
    print(f"Merkle written: {path}")
    if errs:
        for e in errs:
            print(f"  ERR: {e}", file=sys.stderr)
        return 1
    print("Merkle OK")
    return 0


def audit_anchor(ctx: ProjectContext, *, note: str = "") -> int:
    from aegis_govern.core.pipeline.merkle import write_anchor

    path = write_anchor(ctx, note=note)
    print(f"Anchor written: {path}")
    return 0


def audit_pilot(ctx: ProjectContext) -> int:
    from aegis_govern.core.benchmark import write_pilot_pack

    path = write_pilot_pack(ctx)
    print(f"Pilot pack: {path}")
    return 0


def cmd_hooks_check(ctx: ProjectContext) -> int:
    from aegis_govern.core.hook.managed import check_managed_hooks, ensure_managed_hooks_template

    ensure_managed_hooks_template(ctx)
    report = check_managed_hooks(ctx)
    print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    if report.missing:
        print("Missing hooks:", ", ".join(report.missing), file=sys.stderr)
    if report.hash_mismatch:
        print("Hash mismatch:", "; ".join(report.hash_mismatch), file=sys.stderr)
    if report.enforced and not report.ok:
        return 1
    return 0


def cmd_benchmark(ctx: ProjectContext) -> int:
    import tempfile

    from aegis_govern.core.benchmark import run_benchmark, write_benchmark

    with tempfile.TemporaryDirectory(prefix="aegis-bench-") as tmp:
        report = run_benchmark(Path(tmp))
    path = write_benchmark(ctx, report)
    print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    print(f"Wrote: {path}")
    return 0 if report.block_rate >= 1.0 else 1

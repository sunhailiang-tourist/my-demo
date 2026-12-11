"""H1–H15 CLI：independence · policy · circuit · identity · gateway · instinct · …

作用：trust_cmds 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from aegis_govern.core.project import ProjectContext


def cmd_independence(ctx: ProjectContext, sub: str, **kwargs: object) -> int:
    from aegis_govern.core.independence import (
        check_independence,
        ensure_independence_template,
        verify_latest_review,
        write_review_attestation,
    )

    ensure_independence_template(ctx)
    if sub == "check":
        rep = check_independence(ctx)
        print(json.dumps(rep.to_dict(), indent=2, ensure_ascii=False))
        return 0 if rep.ok else 1
    if sub == "attest":
        implement = str(kwargs.get("implement") or "cursor")
        reviewers = list(kwargs.get("reviewers") or ["codex", "human"])
        try:
            path = write_review_attestation(
                ctx,
                implement=implement,
                reviewers=[str(r) for r in reviewers],
                subject=str(kwargs.get("subject") or "delivery"),
            )
        except ValueError as exc:
            print(f"ERR: {exc}", file=sys.stderr)
            return 1
        print(f"Wrote: {path}")
        return 0
    if sub == "verify":
        errs = verify_latest_review(ctx)
        if errs:
            for e in errs:
                print(f"ERR: {e}", file=sys.stderr)
            return 1
        print("Independence / DSSE OK")
        return 0
    return 1


def cmd_policy_export(ctx: ProjectContext) -> int:
    from aegis_govern.core.policy_export import write_policy_exports

    paths = write_policy_exports(ctx)
    for k, p in paths.items():
        print(f"{k}: {p}")
    return 0


def cmd_circuit(ctx: ProjectContext, sub: str) -> int:
    from aegis_govern.core.circuit import load_circuit_policy, read_circuit, reset_circuit

    if sub == "status":
        pol = load_circuit_policy(ctx)
        st = read_circuit(ctx)
        print(json.dumps({"policy": pol.__dict__, "state": st.to_dict()}, indent=2))
        return 1 if st.tripped else 0
    if sub == "reset":
        st = reset_circuit(ctx)
        print(json.dumps(st.to_dict(), indent=2))
        return 0
    return 1


def cmd_identity_issue(ctx: ProjectContext, *, agent: str, scope: str, ttl: int) -> int:
    from aegis_govern.core.credential import credential_export_env, issue_credential

    cred = issue_credential(ctx, agent_id=agent, scope=scope, ttl_seconds=ttl)
    print(json.dumps(cred.to_dict(), indent=2))
    print(f"export AEGIS_AGENT_CRED={credential_export_env(cred)}")
    return 0


def cmd_gateway(ctx: ProjectContext, path: str, *, delete: bool, approved: bool) -> int:
    from aegis_govern.core.gateway import decide_gateway
    from aegis_govern.core.gate.policy import WritePolicy

    biz = WritePolicy(ctx).is_business_path(path)
    d = decide_gateway(ctx, path, delete=delete, business=biz, approved=approved)
    print(json.dumps(d.to_dict(), indent=2, ensure_ascii=False))
    return 0 if d.verdict.value == "proceed" else 1


def cmd_instinct(ctx: ProjectContext) -> int:
    from aegis_govern.core.instinct import evolve_instincts

    rep = evolve_instincts(ctx)
    print(json.dumps(rep.to_dict(), indent=2, ensure_ascii=False))
    print(f"Wrote: {rep.path}")
    return 0


def cmd_operating_model(ctx: ProjectContext, sub: str, **kwargs: object) -> int:
    from aegis_govern.core.operating_model import (
        check_decision_authority,
        ensure_operating_model,
        load_operating_model,
    )

    ensure_operating_model(ctx)
    if sub == "show":
        print(json.dumps(load_operating_model(ctx).to_dict(), indent=2, ensure_ascii=False))
        return 0
    if sub == "check":
        kind = str(kwargs.get("kind") or "compliance_signoff")
        actor = str(kwargs.get("actor") or "agent")
        errs = check_decision_authority(ctx, kind, actor=actor)
        if errs:
            for e in errs:
                print(f"ERR: {e}", file=sys.stderr)
            return 1
        print("OK")
        return 0
    return 1


def cmd_behaviour(ctx: ProjectContext, sub: str) -> int:
    from aegis_govern.core.behaviour import build_manifest, check_behaviour, ensure_behaviour_readme

    ensure_behaviour_readme(ctx)
    if sub == "manifest":
        path = build_manifest(ctx)
        print(f"Wrote: {path}")
        return 0
    if sub == "check":
        rep = check_behaviour(ctx)
        print(json.dumps(rep.to_dict(), indent=2, ensure_ascii=False))
        return 0 if rep.ok else 1
    return 1


def cmd_monitor(ctx: ProjectContext) -> int:
    from aegis_govern.core.monitoring import export_monitoring_pack

    path = export_monitoring_pack(ctx)
    print(f"Wrote: {path}")
    return 0


def cmd_cab(ctx: ProjectContext, out: Path | None) -> int:
    from aegis_govern.core.monitoring import export_cab_pack

    path = export_cab_pack(ctx, out)
    print(f"CAB bundle: {path}")
    print("Disclaimer: evidence pack only — NOT a certificate. See docs/CAB.md")
    return 0


def cmd_freeze_status() -> int:
    from aegis_govern.core.freeze import freeze_status

    print(freeze_status().to_text())
    return 0


def cmd_coherence(ctx: ProjectContext) -> int:
    from aegis_govern.core.coherence import assess_coherence

    rep = assess_coherence(ctx)
    print(json.dumps(rep.to_dict(), indent=2, ensure_ascii=False))
    return 0 if rep.score >= 0.6 else 1


def cmd_transparency(ctx: ProjectContext, *, verify_only: bool = False, note: str = "") -> int:
    from aegis_govern.core.pipeline.transparency import append_transparency_entry, verify_transparency

    if not verify_only:
        entry = append_transparency_entry(ctx, note=note)
        print(json.dumps(entry, indent=2, ensure_ascii=False))
    errs = verify_transparency(ctx)
    if errs:
        for e in errs:
            print(f"ERR: {e}", file=sys.stderr)
        return 1
    print("Transparency OK")
    return 0


def cmd_peer_benchmark(ctx: ProjectContext) -> int:
    """H13：在内部基准旁附加对标说明（非伪造竞品跑分）。"""
    from aegis_govern.core.benchmark import run_benchmark, write_benchmark

    import tempfile

    with tempfile.TemporaryDirectory(prefix="aegis-peer-") as tmp:
        report = run_benchmark(Path(tmp))
    path = write_benchmark(ctx, report)
    peer = ctx.aegis_dir / "exports" / "benchmark" / "peer-matrix.md"
    peer.write_text(
        f"""# Peer Benchmark Matrix (H13)

Aegis block_rate={report.block_rate} ({report.aegis_blocked}/{report.total})

| Peer | What to compare | Note |
|------|-----------------|------|
| SCALE Engine | Shield hooks + evidence | Run their preflight on same corpus |
| Harness Studio | Adversarial P4 | Maker≠Checker score |
| AI-SDLC | DSSE independence | IndependenceViolated count |
| AGT | Runtime rings | Sandbox proof depth |

This file records Aegis numbers only; peer cells are operator-filled after dogfood.
""",
        encoding="utf-8",
    )
    print(json.dumps(report.to_dict(), indent=2, ensure_ascii=False))
    print(f"Wrote: {path}")
    print(f"Peer matrix: {peer}")
    return 0 if report.block_rate >= 1.0 else 1

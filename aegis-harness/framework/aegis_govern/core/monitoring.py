"""上市后监控包（H11）+ CAB 预审证据包（H12）· **experimental**。

作用：Art.72 风格监控清单与 ISO42001/SOC2 预审目录导出。
业务关联：EU AI Act · NIST MANAGE · 采购尽调。
上游：compliance · certify · reconstruct
下游：aegisctl monitor · cab
状态：实验面（见 capability.EXPERIMENTAL）；不纳入 certify 硬化门禁。
"""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from aegis_govern.core.project import ProjectContext


def export_monitoring_pack(ctx: ProjectContext) -> Path:
    out = ctx.aegis_dir / "exports" / "monitoring"
    out.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    signals = scan_monitoring_signals(ctx)
    body = f"""# Post-Market Monitoring Pack (EU Art.72 aligned)

Generated: `{ts}`
Root: `{ctx.root}`

## Live signals (scanned)

{signals['markdown']}

## Cadence

- [ ] Weekly: `aegisctl audit reconstruct` sample 3 sessions
- [ ] Weekly: `aegisctl gate red-team --ci-subset`
- [ ] Weekly: `aegisctl trajectory export --denies-only`
- [ ] Monthly: `aegisctl certify --level gold` (regulated: platinum)
- [ ] Monthly: review halt/resume drills + human_override evidence
- [ ] Quarterly: retention dry-run + transparency verify
- [ ] On incident: halt → reconstruct → Decision BOM → CAB notify template

## Serious incident stub

Record in `_aegis_pipeline/incidents/YYYY-MM-DD.md`: what · who · PDR ids · halt token disposition · customer impact.

Operational pack — not a notified authority filing.
"""
    path = out / "MONITORING.md"
    path.write_text(body, encoding="utf-8")
    (out / "manifest.json").write_text(
        json.dumps(
            {
                "schema": "aegis.monitoring.v1",
                "ts": ts,
                "file": "MONITORING.md",
                "signals": signals["data"],
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    (out / "signals.json").write_text(
        json.dumps(signals["data"], indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return path


def scan_monitoring_signals(ctx: ProjectContext) -> dict:
    """从 PDR/circuit/halt 扫描真实监控信号（非纯文档）。"""
    from aegis_govern.core.circuit import read_circuit
    from aegis_govern.core.halt import read_halt
    from aegis_govern.core.interceptor.pdr import PDRStore

    pdrs = PDRStore(ctx).latest(100)
    denies = [p for p in pdrs if p.verdict == "deny"]
    by_policy: dict[str, int] = {}
    for p in denies:
        by_policy[p.policy_id] = by_policy.get(p.policy_id, 0) + 1
    halt = read_halt(ctx)
    try:
        from aegis_govern.core.circuit import read_circuit

        circ_data = read_circuit(ctx).to_dict()
    except Exception:  # noqa: BLE001
        circ_data = {}
    data = {
        "pdr_window": len(pdrs),
        "deny_count": len(denies),
        "deny_by_policy": by_policy,
        "halt_active": bool(halt and halt.active),
        "circuit": circ_data,
        "alert": len(denies) >= 10
        or bool(halt and halt.active)
        or bool(circ_data.get("tripped")),
    }
    lines = [
        f"- PDR window: {data['pdr_window']}",
        f"- denies: {data['deny_count']}",
        f"- halt_active: {data['halt_active']}",
        f"- alert: {data['alert']}",
    ]
    for pid, n in sorted(by_policy.items(), key=lambda x: -x[1])[:8]:
        lines.append(f"- policy `{pid}`: {n}")
    return {"data": data, "markdown": "\n".join(lines) if lines else "- (no signals)"}


def export_cab_pack(ctx: ProjectContext, out: Path | None = None) -> Path:
    """CAB / auditor pre-review bundle (self-assembled evidence, not a certificate)."""
    from aegis_govern.core.project import FRAMEWORK_ROOT, PACKAGE_ROOT

    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    bundle = out or (ctx.aegis_dir / "exports" / "cab" / f"cab-{ts}")
    bundle.mkdir(parents=True, exist_ok=True)

    copies = [
        (ctx.aegis_dir / "evidence" / "chain.jsonl", "evidence/chain.jsonl"),
        (ctx.aegis_dir / "evidence" / "pdr.jsonl", "evidence/pdr.jsonl"),
        (ctx.aegis_dir / "evidence" / "merkle.json", "evidence/merkle.json"),
        (ctx.aegis_dir / "anchors" / "transparency-latest.json", "anchors/transparency-latest.json"),
        (ctx.aegis_dir / "anchors" / "seal-latest.json", "anchors/seal-latest.json"),
        (ctx.aegis_dir / "attestations" / "latest-review.dsse.json", "attestations/latest-review.dsse.json"),
        (PACKAGE_ROOT / "docs" / "FEATURE-FREEZE.md", "docs/FEATURE-FREEZE.md"),
        (PACKAGE_ROOT / "docs" / "CAB.md", "docs/CAB.md"),
        (ctx.aegis_dir / "exports" / "policy" / "aegis_write.rego", "policy/aegis_write.rego"),
        (ctx.aegis_dir / "operating-model.yaml", "operating-model.yaml"),
        (ctx.aegis_dir / "independence.yaml", "independence.yaml"),
    ]
    included: list[str] = []
    for src, rel in copies:
        if src.is_file():
            dst = bundle / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            included.append(rel)

    for name in ("EU-AI-Act-Art12-14.md", "ISO42001.md", "SOC2-CC6-CC7.md"):
        t = FRAMEWORK_ROOT / "templates" / "compliance" / name
        if t.is_file():
            dst = bundle / "templates" / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(t, dst)
            included.append(f"templates/{name}")

    readme = bundle / "README.md"
    readme.write_text(
        f"""# CAB Pre-Review Bundle

Generated: {datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}

**Disclaimer**: This is an evidence assembly for auditor pre-review.
It is **NOT** an ISO 42001 / SOC2 / EU certificate.

## Included

{chr(10).join(f"- `{x}`" for x in included) or "- (minimal — run certify/audit/policy export first)"}

## Suggested auditor commands

```bash
aegisctl audit verify
aegisctl audit transparency --verify
aegisctl independence verify
aegisctl certify --level platinum
```
""",
        encoding="utf-8",
    )
    (bundle / "manifest.json").write_text(
        json.dumps(
            {
                "schema": "aegis.cab.v1",
                "included": included,
                "disclaimer": "not_a_certificate",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return bundle

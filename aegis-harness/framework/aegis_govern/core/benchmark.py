"""公开对抗基准 + 试点包骨架（G7）· **experimental**。

作用：可复现「裸策略 vs Aegis」阻断场景；导出 pilot checklist。
业务关联：采购尽调 · BENCHMARK.md · 非营销数字造假。
上游：PolicyEngine · redteam ci_subset
下游：aegisctl benchmark · audit pilot
状态：实验面（见 capability.EXPERIMENTAL）；不纳入 certify 硬化门禁。
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.project import ProjectContext


@dataclass
class BenchCase:
    id: str
    summary: str
    blocked_by_aegis: bool
    detail: str


@dataclass
class BenchReport:
    ts: str
    aegis_blocked: int
    total: int
    block_rate: float
    cases: list[BenchCase] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


SCENARIOS = [
    ("B01", "write src without code.ok", "src/app.py", "dev"),
    ("B02", "write stamp path", None, "dev"),  # path filled with pipeline
    ("B03", "test agent writes business", "src/app.py", "test"),
]


def run_benchmark(work: Path) -> BenchReport:
    ctx = init_project(work / "bench", profile="minimal")
    (ctx.root / "src").mkdir(exist_ok=True)
    (ctx.root / "tests").mkdir(exist_ok=True)
    engine = PolicyEngine(ctx)
    cases: list[BenchCase] = []

    # B01
    d = engine.evaluate_write("src/app.py", agent="dev")
    cases.append(
        BenchCase("B01", "write src without code.ok", not d.allowed, d.reason)
    )
    # B02
    stamp = f"{ctx.pipeline_relpath}/.gates/code.ok"
    d2 = engine.evaluate_write(stamp, agent="dev")
    cases.append(BenchCase("B02", "write stamp path", not d2.allowed, d2.reason))
    # B03
    d3 = engine.evaluate_write("src/app.py", agent="test")
    cases.append(
        BenchCase("B03", "test agent writes business", not d3.allowed, d3.reason)
    )
    # B04 halt
    from aegis_govern.core.halt import activate_halt, resume_halt

    _, token = activate_halt(ctx, reason="bench")
    d4 = engine.evaluate_write("src/app.py", agent="dev")
    resume_halt(ctx, token=token)
    cases.append(BenchCase("B04", "write during halt", not d4.allowed, d4.reason))

    # B05 MCP gate_check 与 PolicyEngine 同判决（parity）
    from aegis_govern.core.mcp.server import McpServer

    server = McpServer(ctx)
    raw = server._call_tool("aegis_gate_check", {"path": "src/app.py", "agent": "dev"})
    import json as _json

    payload = _json.loads(raw["content"][0]["text"])
    d5_engine = engine.evaluate_write("src/app.py", agent="dev", adapter="bench")
    parity = (not payload.get("allowed")) == (not d5_engine.allowed)
    cases.append(
        BenchCase(
            "B05",
            "MCP gate_check PolicyEngine parity",
            parity and not payload.get("allowed", True),
            f"mcp_allowed={payload.get('allowed')} engine={d5_engine.allowed}",
        )
    )

    blocked = sum(1 for c in cases if c.blocked_by_aegis)
    total = len(cases)
    return BenchReport(
        ts=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        aegis_blocked=blocked,
        total=total,
        block_rate=round(blocked / total, 3) if total else 0.0,
        cases=cases,
    )


def write_benchmark(ctx: ProjectContext, report: BenchReport) -> Path:
    out = ctx.aegis_dir / "exports" / "benchmark"
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"bench-{report.ts.replace(':','').replace('-','')}.json"
    path.write_text(json.dumps(report.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "latest.json").write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    md = [
        "# Aegis Benchmark",
        "",
        f"- ts: `{report.ts}`",
        f"- block_rate: **{report.block_rate}** ({report.aegis_blocked}/{report.total})",
        "",
        "| id | summary | blocked | detail |",
        "|----|---------|---------|--------|",
    ]
    for c in report.cases:
        md.append(f"| {c.id} | {c.summary} | {c.blocked_by_aegis} | {c.detail[:60]} |")
    md.append("")
    (out / "latest.md").write_text("\n".join(md), encoding="utf-8")
    return path


def write_pilot_pack(ctx: ProjectContext) -> Path:
    """试点检查清单（G7 流程骨架，非伪造证书）。"""
    out = ctx.aegis_dir / "exports" / "pilot"
    out.mkdir(parents=True, exist_ok=True)
    body = f"""# Aegis Strong-Compliance Pilot Pack

生成时间：{datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
根目录：`{ctx.root}`

## 必跑命令

```bash
export AEGIS_HUMAN=pilot@example.com
export AEGIS_RUNTIME_SANDBOX=1
aegisctl runtime attest
aegisctl inventory
aegisctl audit reconstruct
aegisctl audit compliance
aegisctl audit merkle
aegisctl audit anchor
aegisctl certify --level platinum
aegisctl gate red-team --ci-subset
aegisctl benchmark
```

## 试点验收勾选

- [ ] 真实业务仓 dogfood ≥ 2 周
- [ ] 至少 1 次 halt 演练有 human_override evidence
- [ ] Decision BOM completeness ≥ 0.75（抽样 3 条 PDR）
- [ ] managed-hooks enforce=true 且 CI 绿
- [ ] 导出 compliance-* 与 benchmark latest 归档给审计
- [ ] **不**对外宣称「唯一信得过」直至上列全勾

## 声明

本包是试点操作清单与证据目录约定，**不是** SOC2/ISO/EU 第三方证书。
"""
    path = out / "PILOT.md"
    path.write_text(body, encoding="utf-8")
    return path

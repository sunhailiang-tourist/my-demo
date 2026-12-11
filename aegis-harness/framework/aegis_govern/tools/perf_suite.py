"""Aegis 全量性能基准套件 — 确定性、无随机采样。

运行:
  PYTHONPATH=framework python -m aegis_govern.tools.perf_suite [--out PATH]

输出 JSON：每项固定迭代次数、p50/p95/p99、吞吐、内存不适用（纯 wall-clock）。
"""

from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable


@dataclass
class PerfResult:
    id: str
    category: str
    description: str
    iterations: int
    total_s: float
    mean_ms: float
    p50_ms: float
    p95_ms: float
    p99_ms: float
    ops_per_sec: float
    unit: str = "op"
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PerfReport:
    ts: str
    python: str
    platform: str
    results: list[PerfResult] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ts": self.ts,
            "python": self.python,
            "platform": self.platform,
            "results": [r.to_dict() for r in self.results],
        }


def _percentile(sorted_ms: list[float], p: float) -> float:
    if not sorted_ms:
        return 0.0
    k = (len(sorted_ms) - 1) * p / 100.0
    f = int(k)
    c = min(f + 1, len(sorted_ms) - 1)
    if f == c:
        return sorted_ms[f]
    return sorted_ms[f] + (sorted_ms[c] - sorted_ms[f]) * (k - f)


def bench(
    id: str,
    category: str,
    description: str,
    fn: Callable[[], None],
    *,
    iterations: int,
    warmup: int = 0,
    unit: str = "op",
    notes: str = "",
) -> PerfResult:
    for _ in range(warmup):
        fn()
    samples_ms: list[float] = []
    t0 = time.perf_counter()
    for _ in range(iterations):
        s = time.perf_counter()
        fn()
        samples_ms.append((time.perf_counter() - s) * 1000.0)
    total = time.perf_counter() - t0
    samples_ms.sort()
    mean = statistics.mean(samples_ms)
    return PerfResult(
        id=id,
        category=category,
        description=description,
        iterations=iterations,
        total_s=round(total, 6),
        mean_ms=round(mean, 4),
        p50_ms=round(_percentile(samples_ms, 50), 4),
        p95_ms=round(_percentile(samples_ms, 95), 4),
        p99_ms=round(_percentile(samples_ms, 99), 4),
        ops_per_sec=round(iterations / total, 2) if total > 0 else 0.0,
        unit=unit,
        notes=notes,
    )


def bench_once(
    id: str,
    category: str,
    description: str,
    fn: Callable[[], None],
    *,
    unit: str = "run",
    notes: str = "",
) -> PerfResult:
    t0 = time.perf_counter()
    fn()
    total = time.perf_counter() - t0
    ms = total * 1000.0
    return PerfResult(
        id=id,
        category=category,
        description=description,
        iterations=1,
        total_s=round(total, 6),
        mean_ms=round(ms, 4),
        p50_ms=round(ms, 4),
        p95_ms=round(ms, 4),
        p99_ms=round(ms, 4),
        ops_per_sec=round(1.0 / total, 4) if total > 0 else 0.0,
        unit=unit,
        notes=notes,
    )


def _run_suite(work: Path) -> PerfReport:
    import platform
    from datetime import datetime, timezone

    from aegis_govern.cli.init_cmd import init_project
    from aegis_govern.core.interceptor.engine import PolicyEngine
    from aegis_govern.core.pipeline.evidence import EvidenceChain
    from aegis_govern.core.project import ProjectContext

    report = PerfReport(
        ts=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        python=sys.version.split()[0],
        platform=platform.platform(),
    )
    results: list[PerfResult] = []

    # --- 1. 冷启动 init ---
    def cold_init() -> None:
        p = work / f"init-{time.perf_counter_ns()}"
        init_project(p, profile="minimal", ceremony_tier="hotfix", mode="solo")

    results.append(
        bench_once("P01_cold_init", "bootstrap", "init_project minimal solo hotfix", cold_init)
    )

    base = work / "base"
    ctx = init_project(base, profile="minimal", ceremony_tier="hotfix", mode="solo")
    (ctx.root / "src").mkdir(exist_ok=True)

    # --- 2. discover ---
    results.append(
        bench(
            "P02_discover",
            "bootstrap",
            "ProjectContext.discover",
            lambda: ProjectContext.discover(base),
            iterations=500,
            warmup=50,
        )
    )

    # --- 3. PolicyEngine write (record=True) ---
    eng = PolicyEngine(ctx)
    counter = {"i": 0}

    def pe_write_record() -> None:
        counter["i"] += 1
        eng.evaluate_write(f"src/f{counter['i'] % 10000}.py", agent="dev", adapter="perf")

    results.append(
        bench(
            "P03_policy_write_record",
            "kernel",
            "PolicyEngine.evaluate_write record=True (含 PDR+telemetry)",
            pe_write_record,
            iterations=1000,
            warmup=100,
        )
    )

    # --- 4. PolicyEngine write record=False ---
    eng_nr = PolicyEngine(ctx, record=False)

    def pe_write_no_record() -> None:
        eng_nr.evaluate_write("src/norec.py", agent="dev", adapter="perf")

    results.append(
        bench(
            "P04_policy_write_no_record",
            "kernel",
            "PolicyEngine.evaluate_write record=False",
            pe_write_no_record,
            iterations=2000,
            warmup=200,
        )
    )

    # --- 5. MCP gate_check ---
    from aegis_govern.core.mcp.server import McpServer

    server = McpServer(ctx)

    def mcp_gate() -> None:
        server._call_tool("aegis_gate_check", {"path": "src/app.py", "agent": "dev"})

    results.append(
        bench(
            "P05_mcp_gate_check",
            "mcp",
            "McpServer aegis_gate_check",
            mcp_gate,
            iterations=500,
            warmup=50,
        )
    )

    # --- 6. Evidence append single ---
    ev_ctx = init_project(work / "ev", profile="minimal")
    (ev_ctx.root / "src").mkdir(exist_ok=True)
    chain = EvidenceChain(ev_ctx)
    ev_i = {"n": 0}

    def ev_append() -> None:
        ev_i["n"] += 1
        chain.append(kind="perf", relpath=f"src/e{ev_i['n']}.py", content="x")

    results.append(
        bench(
            "P06_evidence_append",
            "evidence",
            "EvidenceChain.append (含全链重读)",
            ev_append,
            iterations=200,
            warmup=20,
        )
    )

    # --- 7. Evidence verify at scale ---
    scale_ctx = init_project(work / "scale", profile="minimal")
    (scale_ctx.root / "src").mkdir(exist_ok=True)
    sc = EvidenceChain(scale_ctx)
    for i in range(500):
        sc.append(kind="scale", relpath=f"src/s{i}.py", content=f"c{i}")

    results.append(
        bench_once(
            "P07_evidence_verify_500",
            "evidence",
            "EvidenceChain.verify 500 entries",
            lambda: sc.verify(),
            notes=f"errors={len(sc.verify())}",
        )
    )

    # --- 8. pr_diff 5000 paths ---
    from aegis_govern.core.pipeline.pr_diff import check_pr_diff, classify_kind
    from aegis_govern.core.project import PathPolicy

    policy = PathPolicy(
        business_prefixes=("src/",),
        test_prefixes=("tests/",),
        business_extensions=(".py",),
        always_ok_prefixes=(),
        always_ok_files=frozenset(),
    )
    files = [f"src/m{i}.py" for i in range(4000)] + [f"tests/t{i}.py" for i in range(1000)]

    def pr_diff() -> None:
        check_pr_diff(files, policy)
        classify_kind(files, policy)

    results.append(
        bench(
            "P08_pr_diff_5000",
            "pipeline",
            "check_pr_diff + classify_kind 5000 paths",
            pr_diff,
            iterations=100,
            warmup=10,
        )
    )

    # --- 9. trajectory build ---
    from aegis_govern.core.trajectory import build_trajectory

    results.append(
        bench_once(
            "P09_trajectory_build",
            "audit",
            "build_trajectory limit_pdr=50 limit_evidence=30",
            lambda: build_trajectory(scale_ctx, limit_pdr=50, limit_evidence=30),
        )
    )

    # --- 10. PDR scale 200 (matches test_p2) ---
    scale2 = init_project(work / "scale2", profile="minimal")
    (scale2.root / "src").mkdir(exist_ok=True)
    ch2 = EvidenceChain(scale2)
    eng2 = PolicyEngine(scale2)

    def scale_200() -> None:
        for i in range(200):
            ch2.append(kind="scale", relpath=f"src/f{i}.py", content=f"x{i}")
            eng2.evaluate_write(f"src/f{i}.py", agent="dev", adapter="scale")

    results.append(
        bench_once(
            "P10_scale_200_evidence_pdr",
            "integration",
            "200× evidence.append + evaluate_write (test_p2 baseline)",
            scale_200,
            notes="test asserts <15s",
        )
    )

    # --- 11. redteam ci_subset ---
    from aegis_govern.core.conformance.redteam import run_all as run_rt

    rt_work = work / "rt"

    def rt_ci() -> None:
        run_rt(work=rt_work / "ci", ci_subset=True)

    results.append(
        bench_once(
            "P11_redteam_ci_subset",
            "conformance",
            "redteam ci_subset (31 cases)",
            rt_ci,
        )
    )

    # --- 12. redteam full ---
    def rt_full() -> None:
        run_rt(work=rt_work / "full", ci_subset=False)

    results.append(
        bench_once(
            "P12_redteam_full",
            "conformance",
            "redteam full (86 cases)",
            rt_full,
        )
    )

    # --- 13. benchmark G7 ---
    from aegis_govern.core.benchmark import run_benchmark

    results.append(
        bench_once(
            "P13_g7_benchmark",
            "conformance",
            "run_benchmark B01-B05",
            lambda: run_benchmark(work / "g7"),
        )
    )

    # --- 14. audit reconstruct ---
    from aegis_govern.core.pipeline.reconstruct import reconstruct
    from aegis_govern.core.pipeline.session import ensure_session

    sid = ensure_session(scale_ctx)

    results.append(
        bench_once(
            "P14_audit_reconstruct",
            "audit",
            "reconstruct timeline by session_id",
            lambda: reconstruct(scale_ctx, sid),
        )
    )

    # --- 15. merkle ---
    from aegis_govern.core.pipeline.merkle import compute_chain_merkle

    results.append(
        bench_once(
            "P15_merkle_build",
            "audit",
            "compute_chain_merkle on scale project",
            lambda: compute_chain_merkle(scale_ctx),
        )
    )

    # --- 16. shell evaluate ---
    def shell_eval() -> None:
        eng_nr.evaluate_shell("rm -rf src/foo.py && echo ok", agent="dev")

    results.append(
        bench(
            "P16_shell_evaluate",
            "kernel",
            "PolicyEngine.evaluate_shell mutative",
            shell_eval,
            iterations=500,
            warmup=50,
        )
    )

    # --- 17. CLI subprocess (solo/next/ready/doctor) ---
    cli = sys.executable
    env = {**dict(__import__("os").environ), "PYTHONPATH": str(Path(__file__).resolve().parents[2])}

    def _cli(args: list[str]) -> None:
        subprocess.run(
            [cli, "-m", "aegis_govern.cli.main", *args],
            cwd=base,
            env=env,
            capture_output=True,
            check=False,
        )

    results.append(
        bench(
            "P17_cli_solo",
            "cli",
            "aegisctl solo",
            lambda: _cli(["solo"]),
            iterations=20,
            warmup=2,
        )
    )
    results.append(
        bench(
            "P18_cli_next",
            "cli",
            "aegisctl next",
            lambda: _cli(["next"]),
            iterations=20,
            warmup=2,
        )
    )
    results.append(
        bench(
            "P19_cli_ready",
            "cli",
            "aegisctl ready",
            lambda: _cli(["ready"]),
            iterations=10,
            warmup=1,
        )
    )
    results.append(
        bench(
            "P20_cli_doctor",
            "cli",
            "aegisctl doctor",
            lambda: _cli(["doctor"]),
            iterations=10,
            warmup=1,
        )
    )

    # --- 18. hook protect-paths subprocess ---
    hook = (
        Path(__file__).resolve().parents[2]
        / "templates"
        / "cursor"
        / "hooks"
        / "protect-paths.py"
    )
    hook_payload = json.dumps(
        {
            "tool_name": "write",
            "tool_input": {"path": "src/hooked.py"},
            "agent": "dev",
        }
    ).encode()

    def hook_run() -> None:
        subprocess.run(
            [sys.executable, str(hook)],
            cwd=base,
            input=hook_payload,
            capture_output=True,
            check=False,
            env=env,
        )

    results.append(
        bench(
            "P21_hook_protect_paths",
            "hook",
            "protect-paths.py subprocess (write deny)",
            hook_run,
            iterations=30,
            warmup=3,
        )
    )

    # --- 19. dual lane parallel (50 each) ---
    import concurrent.futures

    import yaml

    lane_root = work / "lanes"
    lane_ctx = init_project(lane_root, profile="minimal")
    cfg = {
        "pipeline_dir": "_aegis_pipeline",
        "profile": "minimal",
        "default_lane": "backend",
        "lanes": {
            "backend": {
                "pipeline_dir": "_aegis_pipeline",
                "paths": {
                    "business_prefixes": ["src/server/"],
                    "business_extensions": [".py"],
                },
            },
            "frontend": {
                "pipeline_dir": "_web_pipeline",
                "paths": {
                    "business_prefixes": ["src/apps/"],
                    "business_extensions": [".tsx", ".ts"],
                },
            },
        },
    }
    lane_ctx.config_file.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    (lane_root / "src" / "server").mkdir(parents=True)
    (lane_root / "src" / "apps").mkdir(parents=True)
    be = ProjectContext.discover(lane_root, lane="backend")
    fe = ProjectContext.discover(lane_root, lane="frontend")

    def dual_lane() -> None:
        def _run(lc: ProjectContext, prefix: str) -> None:
            e = PolicyEngine(lc, record=False)
            for i in range(50):
                e.evaluate_write(f"{prefix}f{i}.py", agent="dev", adapter="parallel")

        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(_run, be, "src/server/")
            f2 = pool.submit(_run, fe, "src/apps/")
            f1.result()
            f2.result()

    results.append(
        bench_once(
            "P22_dual_lane_50x2",
            "kernel",
            "2 lanes × 50 evaluate_write record=False parallel",
            dual_lane,
            notes="test asserts wall <12s",
        )
    )

    # --- 20. conformance eval frontend ---
    from aegis_govern.core.conformance.eval import run_all as eval_run

    results.append(
        bench_once(
            "P23_conformance_eval",
            "conformance",
            "conformance eval run_all",
            lambda: eval_run(),
        )
    )

    # --- 21. certify bronze (lightest) ---
    from aegis_govern.core.certify import run_certify

    cert_ctx = init_project(work / "cert", profile="minimal")
    (cert_ctx.root / "src").mkdir(exist_ok=True)

    results.append(
        bench_once(
            "P24_certify_bronze",
            "audit",
            "run_certify level=bronze",
            lambda: run_certify(cert_ctx, level="bronze"),
            notes="includes multiple sub-checks",
        )
    )

    # --- 22. PDR get by id (linear scan) ---
    pdr_id = eng.store.latest(1)[0].id if eng.store.latest(1) else ""

    def pdr_get() -> None:
        if pdr_id:
            eng.store.get(pdr_id)

    if pdr_id:
        results.append(
            bench(
                "P25_pdr_get_scan",
                "evidence",
                "PDRStore.get linear scan",
                pdr_get,
                iterations=200,
                warmup=20,
                notes=f"pdr_count≈{counter['i']}",
            )
        )

    report.results = results
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Aegis full performance suite")
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="JSON output path (default: stdout only)",
    )
    args = parser.parse_args()

    with tempfile.TemporaryDirectory(prefix="aegis-perf-") as tmp:
        report = _run_suite(Path(tmp))

    text = json.dumps(report.to_dict(), indent=2, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
        print(f"Wrote {args.out}", file=sys.stderr)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

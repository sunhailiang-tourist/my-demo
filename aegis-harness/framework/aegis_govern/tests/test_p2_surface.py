"""P2: trajectory · host contract · heal · scale · redteam registry · capabilities."""

from __future__ import annotations

import time
from pathlib import Path

from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.conformance.redteam import list_handler_kinds, register_handler
from aegis_govern.core.capability import CAPABILITY_VERSION, capability_surface
from aegis_govern.core.heal import heal_sensors
from aegis_govern.core.host_contract import check_host_contract, write_host_contract
from aegis_govern.core.trajectory import build_trajectory, export_trajectory
from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.pipeline.evidence import EvidenceChain


def test_trajectory_export(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    (ctx.root / "src").mkdir(exist_ok=True)
    PolicyEngine(ctx).evaluate_write("src/a.py", agent="dev")
    path = export_trajectory(ctx)
    assert path.is_file()
    assert path.with_suffix(".md").is_file()
    pack = build_trajectory(ctx, denies_only=True)
    assert pack.schema == "aegis.trajectory.v1"
    assert len(pack.denies) >= 1


def test_host_contract(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal", mode="solo")
    p = write_host_contract(ctx)
    assert p.is_file()
    rep = check_host_contract(ctx)
    assert rep.contract_version
    assert any(a.id == "cursor" for a in rep.adapters)


def test_heal_does_not_require_stamps(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    res = heal_sensors(ctx, tier="contracts", skip_pytest=True)
    assert "不写" in " ".join(res.notes) or any("stamp" in n.lower() for n in res.notes)
    assert isinstance(res.ok, bool)


def test_redteam_register_handler() -> None:
    kinds = list_handler_kinds()
    assert len(kinds) >= 20
    assert "write_without_code_ok" in kinds

    def _dummy(work, case):  # noqa: ANN001
        from aegis_govern.core.conformance.redteam import RedTeamResult

        return RedTeamResult(case["id"], True, "dummy", case["kind"])

    register_handler("p2_dummy_kind", _dummy)
    assert "p2_dummy_kind" in list_handler_kinds()


def test_capability_surface_version() -> None:
    surf = capability_surface()
    assert surf["aegis_version"] == CAPABILITY_VERSION
    assert "stamp_vertical_chain" in surf["hardened"]
    assert "agent_loop" in surf["non_goals"]


def test_evidence_pdr_scale_baseline(tmp_path: Path) -> None:
    """规模基线：追加 200 条证据+判决，校验与导出应在可接受时间内。"""
    ctx = init_project(tmp_path, profile="minimal")
    (ctx.root / "src").mkdir(exist_ok=True)
    chain = EvidenceChain(ctx)
    eng = PolicyEngine(ctx)
    t0 = time.perf_counter()
    for i in range(200):
        chain.append(kind="scale", relpath=f"src/f{i}.py", content=f"x{i}")
        eng.evaluate_write(f"src/f{i}.py", agent="dev", adapter="scale")
    elapsed = time.perf_counter() - t0
    assert elapsed < 15.0, f"scale append too slow: {elapsed:.2f}s"
    t1 = time.perf_counter()
    assert chain.verify() == []
    pack = build_trajectory(ctx, limit_pdr=50, limit_evidence=30)
    assert len(pack.events) >= 1
    assert time.perf_counter() - t1 < 5.0


def test_dual_lane_parallel_evaluate(tmp_path: Path) -> None:
    """双 lane 并行判决：各自 pipeline，不串写 stamp。"""
    import concurrent.futures

    import yaml

    from aegis_govern.core.project import ProjectContext

    ctx = init_project(tmp_path, profile="minimal")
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
    ctx.config_file.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    (tmp_path / "src" / "server").mkdir(parents=True)
    (tmp_path / "src" / "apps").mkdir(parents=True)
    be = ProjectContext.discover(tmp_path, lane="backend")
    fe = ProjectContext.discover(tmp_path, lane="frontend")

    def _run(lane_ctx: ProjectContext, prefix: str) -> float:
        eng = PolicyEngine(lane_ctx)
        t0 = time.perf_counter()
        for i in range(50):
            eng.evaluate_write(f"{prefix}f{i}.py", agent="dev", adapter="parallel")
        return time.perf_counter() - t0

    t0 = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(_run, be, "src/server/")
        f2 = pool.submit(_run, fe, "src/apps/")
        e1, e2 = f1.result(), f2.result()
    wall = time.perf_counter() - t0
    assert e1 < 8.0 and e2 < 8.0, (e1, e2)
    assert wall < 12.0, wall
    assert be.pipeline_relpath != fe.pipeline_relpath


def test_pr_diff_large_list_latency() -> None:
    """大批量路径列表的 pr-diff 纯计算延迟基线（不走 git）。"""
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
    t0 = time.perf_counter()
    errs = check_pr_diff(files, policy)
    kind = classify_kind(files, policy)
    elapsed = time.perf_counter() - t0
    assert errs == []
    assert kind == "dev"
    assert elapsed < 1.0, f"pr_diff too slow: {elapsed:.3f}s"

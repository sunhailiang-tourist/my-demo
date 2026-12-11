"""P0–P3 性能优化回归测试。"""

from __future__ import annotations

import json
import tempfile
import time
from pathlib import Path

from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.ceremony import load_policy
from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.interceptor.pdr import PDRStore
from aegis_govern.core.pipeline.evidence import EvidenceChain
from aegis_govern.core.pipeline.merkle import compute_chain_merkle, note_chain_leaf


def test_config_cache_speed(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    t0 = time.perf_counter()
    for _ in range(500):
        load_policy(ctx)
    elapsed = time.perf_counter() - t0
    assert elapsed < 0.5, f"cached load_policy too slow: {elapsed:.3f}s"


def test_policy_engine_faster_after_p0(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    (ctx.root / "src").mkdir()
    eng = PolicyEngine(ctx, record=True)
    t0 = time.perf_counter()
    for i in range(200):
        eng.evaluate_write(f"src/f{i}.py", agent="dev", adapter="perf")
    elapsed = time.perf_counter() - t0
    assert elapsed < 4.0, f"200 writes too slow: {elapsed:.2f}s"


def test_evidence_tail_append(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    chain = EvidenceChain(ctx)
    t0 = time.perf_counter()
    for i in range(300):
        chain.append(kind="perf", relpath=f"src/e{i}.py", content="x")
    elapsed = time.perf_counter() - t0
    assert elapsed < 2.0, f"300 evidence appends too slow: {elapsed:.2f}s"


def test_pdr_index_get(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    (ctx.root / "src").mkdir()
    eng = PolicyEngine(ctx)
    for i in range(50):
        eng.evaluate_write(f"src/g{i}.py", agent="dev")
    store = eng.store
    latest = store.latest(1)[0]
    t0 = time.perf_counter()
    for _ in range(100):
        got = store.get(latest.id)
        assert got is not None
    elapsed = time.perf_counter() - t0
    assert elapsed < 0.5, f"pdr get too slow: {elapsed:.3f}s"
    assert (ctx.aegis_dir / "evidence" / "pdr.idx.json").is_file()


def test_incremental_merkle(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    chain = EvidenceChain(ctx)
    for i in range(5):
        e = chain.append(kind="m", relpath=f"a{i}.txt", content=str(i))
        note_chain_leaf(ctx, e.hash)
    m1 = compute_chain_merkle(ctx)
    chain.append(kind="m", relpath="a5.txt", content="5")
    m2 = compute_chain_merkle(ctx)
    assert m1["leaf_count"] + 1 == m2["leaf_count"]
    assert m1["root"] != m2["root"]


def test_hookd_gate_write(tmp_path: Path) -> None:
    import os
    import socket

    if hasattr(socket, "AF_UNIX") and len(str(tmp_path)) > 90:
        import pytest

        pytest.skip("AF_UNIX path too long in this temp dir")

    from aegis_govern.core.daemon.client import call
    from aegis_govern.core.daemon.hookd import HookDaemon

    # macOS 临时目录路径过长时 AF_UNIX 会失败
    short = Path("/tmp") / f"aegis-hookd-{os.getpid()}"
    short.mkdir(parents=True, exist_ok=True)
    ctx = init_project(short, profile="minimal")
    (ctx.root / "src").mkdir()
    daemon = HookDaemon(ctx.root)
    import threading

    th = threading.Thread(target=daemon.serve_forever, daemon=True)
    th.start()
    time.sleep(0.2)
    try:
        resp = call(
            "gate_write",
            {"path": "src/x.py", "agent": "dev", "adapter": "test", "root": str(ctx.root)},
            root=ctx.root,
            timeout=3.0,
        )
        assert resp is not None
        assert resp.get("ok")
        assert resp.get("allowed") is False
    finally:
        try:
            call("shutdown", root=ctx.root, timeout=1.0)
        except Exception:  # noqa: BLE001
            pass

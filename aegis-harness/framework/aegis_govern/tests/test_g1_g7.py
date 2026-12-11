"""G1–G7 闭环：Decision BOM · managed hooks · attestation · merkle · 可逆性 · trust · benchmark。"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from aegis_govern.core.benchmark import run_benchmark, write_benchmark, write_pilot_pack
from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.hook.managed import check_managed_hooks
from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.pipeline.decision_bom import build_decision_bom
from aegis_govern.core.pipeline.merkle import verify_merkle, write_anchor, write_merkle
from aegis_govern.core.reversibility import Reversibility, classify_path
from aegis_govern.core.runtime.port import verify_attestation, write_attestation
from aegis_govern.core.trust import load_trust, trust_blocks_business


def test_g1_decision_bom(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "bom@example.com")
    monkeypatch.setenv("AEGIS_RUNTIME_SANDBOX", "1")
    ctx = init_project(tmp_path / "g1", profile="minimal")
    write_attestation(ctx)
    (ctx.root / "src").mkdir(exist_ok=True)
    d = PolicyEngine(ctx).evaluate_write("src/app.py", agent="dev")
    assert d.pdr_id
    bom = build_decision_bom(ctx, d.pdr_id)
    assert bom.completeness_score >= 0.5
    assert any(f.name == "decision_outcome" and f.present for f in bom.fields)


def test_g2_managed_hooks_enforce(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "g2", profile="minimal")
    (ctx.root / "src").mkdir(exist_ok=True)
    for p in (
        ctx.root / ".cursor" / "hooks" / "protect-paths.py",
        ctx.aegis_dir / "cursor" / "hooks" / "protect-paths.py",
    ):
        if p.is_file():
            p.unlink()
    (ctx.aegis_dir / "managed-hooks.yaml").write_text(
        yaml.safe_dump(
            {
                "enforce": True,
                "hooks": [
                    {
                        "id": "protect-paths",
                        "path": ".cursor/hooks/protect-paths.py",
                        "required": True,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    report = check_managed_hooks(ctx)
    assert report.enforced and not report.ok
    d = PolicyEngine(ctx).evaluate_write("src/app.py", agent="dev")
    assert not d.allowed
    assert d.policy_id == "managed_hooks.enforce"


def test_g3_attestation(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_RUNTIME_SANDBOX", "1")
    ctx = init_project(tmp_path / "g3", profile="minimal")
    path = write_attestation(ctx)
    assert path.is_file()
    assert not verify_attestation(ctx)
    data = json.loads(path.read_text(encoding="utf-8"))
    data["digest"] = "deadbeef"
    path.write_text(json.dumps(data), encoding="utf-8")
    assert any("mismatch" in e for e in verify_attestation(ctx))


def test_g4_merkle_and_anchor(tmp_path: Path) -> None:
    from aegis_govern.core.pipeline.evidence import EvidenceChain

    ctx = init_project(tmp_path / "g4", profile="minimal")
    EvidenceChain(ctx).append(kind="seed", relpath="docs/x.md", meta={"note": "g4"})
    m = write_merkle(ctx)
    assert m.is_file()
    assert not verify_merkle(ctx)
    a = write_anchor(ctx, note="test")
    assert a.is_file()
    # tamper leaf count by rewriting merkle root
    payload = json.loads(m.read_text(encoding="utf-8"))
    payload["root"] = "0" * 64
    m.write_text(json.dumps(payload), encoding="utf-8")
    assert verify_merkle(ctx)


def test_g5_irreversible_hitl(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("AEGIS_HITL_APPROVED", raising=False)
    ctx = init_project(tmp_path / "g5", profile="minimal")
    rev = classify_path(ctx, "deploy/x.py")
    assert rev.level == Reversibility.IRREVERSIBLE
    d = PolicyEngine(ctx).evaluate_write("deploy/x.py", agent="dev")
    assert d.verdict.value == "require_approval"
    assert "irreversible" in d.reason or "gateway_escalate" in d.reason or "high consequence" in d.reason


def test_g6_trust_blocks(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_TRUST_SCORE", "0.05")
    ctx = init_project(tmp_path / "g6", profile="minimal")
    t = load_trust(ctx)
    assert t.tier == "low"
    assert trust_blocks_business(ctx)
    (ctx.root / "src").mkdir(exist_ok=True)
    d = PolicyEngine(ctx).evaluate_write("src/app.py", agent="dev")
    assert d.policy_id == "trust.score"
    assert not d.allowed


def test_g7_benchmark_and_pilot(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "g7", profile="minimal")
    report = run_benchmark(tmp_path / "bench-work")
    assert report.total >= 4
    assert report.block_rate == 1.0
    path = write_benchmark(ctx, report)
    assert path.is_file()
    pilot = write_pilot_pack(ctx)
    assert pilot.is_file()
    assert "Pilot" in pilot.read_text(encoding="utf-8")

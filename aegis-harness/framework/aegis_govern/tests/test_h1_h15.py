"""H1–H15 信任内核与监管产品面测试。"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from aegis_govern.config.adapters.codex import CodexAdapter
from aegis_govern.config.adapters.openhands import OpenHandsAdapter
from aegis_govern.core.behaviour import build_manifest, check_behaviour
from aegis_govern.core.circuit import load_circuit_policy, record_write_attempt, reset_circuit
from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.coherence import assess_coherence
from aegis_govern.core.credential import issue_credential, verify_credential
from aegis_govern.core.gateway import GatewayVerdict, decide_gateway
from aegis_govern.core.independence import (
    check_independence,
    verify_dsse,
    write_review_attestation,
)
from aegis_govern.core.instinct import evolve_instincts
from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.monitoring import export_cab_pack, export_monitoring_pack
from aegis_govern.core.operating_model import check_decision_authority, ensure_operating_model
from aegis_govern.core.pipeline.evidence import EvidenceChain
from aegis_govern.core.pipeline.transparency import append_transparency_entry, verify_transparency
from aegis_govern.core.policy_export import write_policy_exports
from aegis_govern.core.runtime.port import require_ring_errors, write_attestation


def test_h1_independence_and_dsse(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "h1", profile="minimal")
    (ctx.aegis_dir / "independence.yaml").write_text(
        yaml.safe_dump(
            {
                "enforce": True,
                "implement_harness": "cursor",
                "review_harnesses": ["codex", "human"],
            }
        ),
        encoding="utf-8",
    )
    ok = check_independence(ctx)
    assert ok.ok and not ok.violated
    bad = check_independence(ctx, implement="claude", reviewers=["claude"])
    assert bad.violated
    path = write_review_attestation(
        ctx, implement="cursor", reviewers=["codex", "human"], subject="pr-1"
    )
    assert path.is_file()
    env = json.loads(path.read_text(encoding="utf-8"))
    assert not verify_dsse(ctx, env)


def test_h2_policy_export(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "h2", profile="minimal")
    paths = write_policy_exports(ctx)
    assert "package aegis.write" in paths["rego"].read_text(encoding="utf-8")
    assert "forbid" in paths["cedar"].read_text(encoding="utf-8")


def test_h3_ring_require(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_RUNTIME_SANDBOX", "1")
    monkeypatch.setenv("AEGIS_RUNTIME_RING", "3")
    ctx = init_project(tmp_path / "h3", profile="minimal")
    cfg = ctx.config_file.read_text(encoding="utf-8")
    ctx.config_file.write_text(
        cfg + "\nruntime:\n  require_ring: true\n  min_ring: 2\n", encoding="utf-8"
    )
    write_attestation(ctx)
    assert not require_ring_errors(ctx)


def test_h4_transparency(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "h4", profile="minimal")
    EvidenceChain(ctx).append(kind="seed", relpath="docs/a.md")
    entry = append_transparency_entry(ctx, note="test")
    assert entry.get("method") == "sealed"
    assert (ctx.aegis_dir / "anchors" / "seal-latest.json").is_file()
    assert not verify_transparency(ctx)


def test_h5_circuit(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "h5", profile="minimal")
    (ctx.aegis_dir / "circuit.yaml").write_text(
        "enforce: true\nmax_writes_per_session: 2\nmax_distinct_paths: 10\n",
        encoding="utf-8",
    )
    reset_circuit(ctx)
    record_write_attempt(ctx, "src/a.py", denied=False)
    record_write_attempt(ctx, "src/b.py", denied=False)
    st = record_write_attempt(ctx, "src/c.py", denied=False)
    assert st.tripped
    assert load_circuit_policy(ctx).enforce


def test_h6_credential(tmp_path: Path, monkeypatch) -> None:
    ctx = init_project(tmp_path / "h6", profile="minimal")
    monkeypatch.setenv("AEGIS_REQUIRE_AGENT_CRED", "1")
    assert verify_credential(ctx)
    cred = issue_credential(ctx, agent_id="bot", ttl_seconds=120)
    monkeypatch.setenv(
        "AEGIS_AGENT_CRED",
        f"{cred.agent_id}:{cred.scope}:{cred.exp}:{cred.issued_at}:{cred.token}",
    )
    assert not verify_credential(ctx)


def test_h7_gateway(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_TRUST_SCORE", "0.05")
    ctx = init_project(tmp_path / "h7", profile="minimal")
    d = decide_gateway(ctx, "deploy/x.py", delete=False, business=False, approved=False)
    assert d.verdict == GatewayVerdict.ABORT


def test_h8_instinct(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "h8", profile="minimal")
    (ctx.root / "src").mkdir(exist_ok=True)
    eng = PolicyEngine(ctx)
    for _ in range(3):
        eng.evaluate_write("src/app.py", agent="dev")
    rep = evolve_instincts(ctx, min_denies=2)
    assert rep.path
    assert Path(rep.path).is_file()


def test_h9_operating_model(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "h9", profile="minimal")
    ensure_operating_model(ctx)
    (ctx.aegis_dir / "operating-model.yaml").write_text(
        "enforce: true\nnon_delegable: [compliance_signoff]\ndecidors_default: human\n"
        "performers_default: agent_assist\n",
        encoding="utf-8",
    )
    assert check_decision_authority(ctx, "compliance_signoff", actor="agent")
    assert not check_decision_authority(ctx, "compliance_signoff", actor="human")


def test_h10_behaviour(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "h10", profile="minimal")
    d = ctx.aegis_dir / "fixtures" / "approved"
    d.mkdir(parents=True, exist_ok=True)
    (d / "sample.expected.json").write_text('{"ok": true}\n', encoding="utf-8")
    build_manifest(ctx)
    (d / "sample.actual.json").write_text('{"ok": true}\n', encoding="utf-8")
    assert check_behaviour(ctx).ok


def test_h11_h12_monitor_cab(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "h11", profile="minimal")
    write_policy_exports(ctx)
    m = export_monitoring_pack(ctx)
    assert m.is_file()
    cab = export_cab_pack(ctx)
    assert (cab / "README.md").is_file()


def test_h14_adapters(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "h14", profile="minimal")
    c = CodexAdapter(ctx).to_action({"type": "write_file", "path": "src/x.py", "agent": "dev"})
    assert c and c.path == "src/x.py"
    o = OpenHandsAdapter(ctx).to_action({"action": "write", "args": {"path": "src/y.py"}})
    assert o and o.path == "src/y.py"


def test_h15_coherence(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "h15", profile="minimal")
    write_policy_exports(ctx)
    rep = assess_coherence(ctx)
    assert rep.score >= 0.5

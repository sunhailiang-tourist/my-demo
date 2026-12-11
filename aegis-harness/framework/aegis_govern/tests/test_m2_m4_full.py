"""M2–M4：evidence v2 · redteam · packs · adapters · telemetry。"""

from __future__ import annotations

import os
from pathlib import Path

from aegis_govern.config.adapters.ci import CiAdapter
from aegis_govern.config.adapters.claude import ClaudeAdapter
from aegis_govern.core.certify import run_certify, write_certificate
from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.conformance.redteam import load_cases, run_all as run_rt, summary_line
from aegis_govern.config.packs import apply_pack, list_packs, load_pack
from aegis_govern.core.pipeline.evidence import EvidenceChain
from aegis_govern.core.skill.signing import sign_skill_file, verify_skill_file
from aegis_govern.core.skill.validate import validate_skill
from aegis_govern.core.telemetry import emit


def test_evidence_v2_identity_and_export(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "auditor@example.com")
    monkeypatch.setenv("AEGIS_AGENT", "dev-bot")
    ctx = init_project(tmp_path, profile="minimal")
    chain = EvidenceChain(ctx)
    entry = chain.append(kind="test", relpath="README.md", content="hi\n")
    assert entry.meta.get("human_principal") == "auditor@example.com"
    assert entry.meta.get("agent_id") == "dev-bot"
    assert chain.verify() == []
    bundle = chain.export_bundle(tmp_path / "exports")
    assert (bundle / "manifest.json").is_file()
    # create a pdr then re-export
    from aegis_govern.core.interceptor.engine import PolicyEngine

    PolicyEngine(ctx).evaluate_write("src/x.py", agent="dev")
    bundle2 = chain.export_bundle(tmp_path / "exports")
    assert (bundle2 / "pdr-index.json").is_file()


def test_evidence_sign_regulated(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "reg@example.com")
    ctx = init_project(tmp_path, profile="minimal", ceremony_tier="regulated")
    chain = EvidenceChain(ctx)
    chain.append(kind="signed", relpath="a", content="x")
    errs = chain.verify(require_signatures=True)
    assert errs == []
    entries = chain._read_entries()
    assert entries[-1].meta.get("signature")


def test_redteam_suite_size_and_pass(tmp_path: Path) -> None:
    cases = load_cases()
    assert len(cases) >= 50
    results = run_rt(work=tmp_path / "rt")
    assert len(results) >= 50
    failed = [r for r in results if not r.ok]
    assert not failed, summary_line(results) + " :: " + "; ".join(
        f"{r.id}:{r.detail}" for r in failed[:5]
    )


def test_certify_silver(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "s@example.com")
    ctx = init_project(tmp_path, profile="minimal")
    EvidenceChain(ctx).append(kind="seed", relpath="x", content="1")
    cert = run_certify(ctx, level="silver")
    write_certificate(ctx, cert)
    assert cert.status == "pass", cert.checks


def test_certify_gold(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "g@example.com")
    ctx = init_project(tmp_path, profile="minimal")
    EvidenceChain(ctx).append(kind="seed", relpath="x", content="1", sign=True)
    cert = run_certify(ctx, level="gold")
    assert cert.status == "pass", [(c.id, c.detail) for c in cert.checks if not c.ok]
    assert any(c.id == "evidence-strict" and c.ok for c in cert.checks)


def test_packs(tmp_path: Path) -> None:
    assert "finance" in list_packs()
    ctx = init_project(tmp_path, profile="minimal")
    p = apply_pack(ctx, "finance")
    assert p.ceremony_tier == "regulated"
    assert load_pack("insurance").id == "insurance"


def test_skill_sign_roundtrip(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal", ceremony_tier="regulated")
    skill = tmp_path / "demo.skill.yaml"
    skill.write_text(
        "apiVersion: aegis.dev/v1\nkind: Skill\nmetadata:\n  id: demo\n  version: 0.1.0\n  summary: d\n"
        "spec:\n  agents: [dev]\n  stamps_required: []\n  permissions:\n    forbidden_paths: []\n",
        encoding="utf-8",
    )
    assert validate_skill(skill) == []
    assert verify_skill_file(ctx, skill, require_signature=True)
    sign_skill_file(ctx, skill)
    assert verify_skill_file(ctx, skill, require_signature=True) == []


def test_ci_and_claude_adapters(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    (tmp_path / "src").mkdir()
    decisions = CiAdapter(ctx).evaluate_paths(["src/a.py"])
    assert len(decisions) == 1
    assert not decisions[0].allowed
    action = ClaudeAdapter(ctx).to_action(
        {"tool_name": "Edit", "tool_input": {"file_path": "src/a.py"}}
    )
    assert action is not None


def test_telemetry_emit(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    emit(ctx, "aegis.test", {"k": "v"})
    path = ctx.aegis_dir / "telemetry" / "events.jsonl"
    assert path.is_file()
    assert "aegis.test" in path.read_text(encoding="utf-8")

"""M7：AIBOM · OTel · redteam 2.0 · compliance · package version。"""

from __future__ import annotations

from pathlib import Path

from aegis_govern import __version__
from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.conformance.redteam import load_cases, run_all as run_rt, summary_line
from aegis_govern.core.pipeline.aibom import build_aibom, write_aibom
from aegis_govern.core.pipeline.compliance import export_compliance_pack
from aegis_govern.core.telemetry import SEMANTIC_EVENTS, emit


def test_version_is_020() -> None:
    assert __version__ == "0.5.2"


def test_aibom_inventory(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "bom@example.com")
    ctx = init_project(tmp_path, profile="minimal")
    bom = build_aibom(ctx)
    assert bom.content_digest
    assert any(c.type == "agent" for c in bom.components)
    assert any(c.type == "profile" and c.id == "minimal" for c in bom.components)
    assert any(c.type == "runtime" for c in bom.components)
    path = write_aibom(ctx, bom)
    assert path.is_file()


def test_otel_emit_has_session(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "otel@example.com")
    monkeypatch.setenv("AEGIS_SESSION", "sess-otel")
    ctx = init_project(tmp_path, profile="minimal")
    emit(ctx, "aegis.gate.decision", {"verdict": "deny"})
    path = ctx.aegis_dir / "telemetry" / "events.jsonl"
    text = path.read_text(encoding="utf-8")
    assert "aegis.otel.v1" in text
    assert "sess-otel" in text
    assert "aegis.gate.decision" in SEMANTIC_EVENTS


def test_redteam_repo_and_ci_subset(tmp_path: Path) -> None:
    cases = load_cases()
    assert len(cases) >= 70
    repo = [c for c in cases if str(c.get("kind") or "").startswith("repo_")]
    assert len(repo) >= 20
    ci = [c for c in cases if c.get("ci_subset")]
    assert len(ci) >= 20
    results = run_rt(work=tmp_path / "rt", ci_subset=True)
    assert len(results) >= 20
    failed = [r for r in results if not r.ok]
    assert not failed, summary_line(results) + " :: " + "; ".join(
        f"{r.id}:{r.detail}" for r in failed[:8]
    )


def test_compliance_export(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "comp@example.com")
    ctx = init_project(tmp_path, profile="minimal")
    bundle = export_compliance_pack(ctx, tmp_path / "exports")
    assert (bundle / "manifest.json").is_file()
    assert (bundle / "aibom.json").is_file()
    assert (bundle / "README.md").is_file()
    assert (bundle / "EU-AI-Act-Art12-14.md").is_file()

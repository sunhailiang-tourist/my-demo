"""M5：Audit Session · reconstruct · retention · coverage · platinum。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from aegis_govern.core.certify import run_certify
from aegis_govern.cli.control_plane import cmd_halt
from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.pipeline.coverage import load_coverage
from aegis_govern.core.pipeline.evidence import EvidenceChain
from aegis_govern.core.pipeline.reconstruct import reconstruct
from aegis_govern.core.pipeline.retention import apply_retention, load_retention_policy
from aegis_govern.core.pipeline.session import current_session_id, ensure_session, rotate_session


def test_session_persisted(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("AEGIS_SESSION", raising=False)
    monkeypatch.delenv("CURSOR_SESSION_ID", raising=False)
    monkeypatch.setenv("AEGIS_HUMAN", "auditor@example.com")
    ctx = init_project(tmp_path, profile="minimal")
    a = ensure_session(ctx)
    b = ensure_session(ctx)
    assert a.session_id == b.session_id
    assert (tmp_path / ".aegis" / "session.json").is_file()
    rotated = rotate_session(ctx)
    assert rotated.session_id != a.session_id


def test_reconstruct_timeline(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "auditor@example.com")
    monkeypatch.setenv("AEGIS_SESSION", "sess-m5-demo")
    ctx = init_project(tmp_path, profile="minimal")
    (tmp_path / "src").mkdir()
    PolicyEngine(ctx).evaluate_write("src/a.py", agent="dev")
    EvidenceChain(ctx).append(kind="plan", relpath="plan.md", content="x", meta={"plan_ref": "p1", "ac_ref": "AC-1"})
    sid = current_session_id(ctx)
    assert sid == "sess-m5-demo"
    report = reconstruct(ctx, sid)
    assert report.pdr_count >= 1
    assert report.evidence_count >= 1
    assert report.event_count >= 2
    assert report.ok or "missing human" not in " ".join(report.gaps)


def test_human_override_on_halt(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "ops@example.com")
    monkeypatch.setenv("AEGIS_SESSION", "sess-halt")
    ctx = init_project(tmp_path, profile="minimal")
    assert cmd_halt(ctx, reason="incident") == 0
    # extract token from halt by reading — resume needs token from activate; cmd_halt prints it
    # use activate path via halt.json token — cmd_halt already stored hash; get token from re-activate? 
    # Instead read evidence for override
    entries = EvidenceChain(ctx)._read_entries()
    kinds = [e.kind for e in entries]
    assert "human_override" in kinds
    overrides = [e for e in entries if e.kind == "human_override"]
    assert any(e.meta.get("override_kind") == "halt" for e in overrides)
    report = reconstruct(ctx, "sess-halt")
    assert report.override_count >= 1


def test_export_date_and_session_filter(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "a@example.com")
    monkeypatch.setenv("AEGIS_SESSION", "sess-filter")
    ctx = init_project(tmp_path, profile="minimal")
    chain = EvidenceChain(ctx)
    chain.append(kind="old", relpath="a", content="1")
    # mutate last entry ts to past for filter test by rewriting file is fragile;
    # instead export with future from_ts should exclude — use far future from
    future = (datetime.now(timezone.utc) + timedelta(days=2)).strftime("%Y-%m-%d")
    bundle_empty = chain.export_bundle(tmp_path / "ex1", from_ts=future)
    lines = (bundle_empty / "chain.jsonl").read_text(encoding="utf-8").strip().splitlines()
    # audit_export append creates a new entry AFTER filter copy — filtered chain may be empty
    assert len([ln for ln in lines if ln.strip()]) == 0
    bundle = chain.export_bundle(tmp_path / "ex2", session_id="sess-filter")
    assert (bundle / "timeline.json").is_file()
    assert (bundle / "manifest.json").is_file()


def test_retention_dry_run_and_apply(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "a@example.com")
    ctx = init_project(tmp_path, profile="minimal")
    # short retention via config
    cfg = (tmp_path / ".aegis" / "config.yaml").read_text(encoding="utf-8")
    (tmp_path / ".aegis" / "config.yaml").write_text(
        cfg + "\nretention_days: 1\nretention_mode: archive\n", encoding="utf-8"
    )
    chain = EvidenceChain(ctx)
    chain.append(kind="fresh", relpath="f", content="1")
    # inject old row
    old_ts = (datetime.now(timezone.utc) - timedelta(days=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
    path = chain.chain_file
    rows = path.read_text(encoding="utf-8").splitlines()
    import json

    data = json.loads(rows[0])
    data["ts"] = old_ts
    # keep hash as-is (verify may fail for mutated — append separate old-looking via rewrite carefully)
    # Better: write a second file line with valid structure for retention only (retention doesn't rehash)
    old_entry = {
        "seq": 99,
        "prev": "x",
        "hash": "0" * 64,
        "kind": "stale",
        "relpath": "old",
        "ts": old_ts,
        "meta": {"content_digest": "1"},
    }
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(old_entry) + "\n")

    policy = load_retention_policy(ctx)
    assert policy.retention_days == 1
    dry = apply_retention(ctx, dry_run=True)
    assert dry.chain_removed >= 1
    applied = apply_retention(ctx, dry_run=False)
    assert applied.chain_removed >= 1
    assert applied.archive_dir is not None
    assert Path(applied.archive_dir).is_dir()


def test_owasp_coverage_table() -> None:
    cov = load_coverage()
    assert cov.ok, cov.errors
    assert len(cov.items) == 10
    levels = {i.level for i in cov.items}
    assert "Full" in levels
    assert "Delegated" in levels
    assert "Partial" in levels
    asi05 = next(i for i in cov.items if i.asi == "ASI05")
    assert asi05.level == "Delegated"
    assert asi05.delegated_to


def test_certify_platinum(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "plat@example.com")
    monkeypatch.setenv("AEGIS_SESSION", "sess-platinum")
    ctx = init_project(tmp_path, profile="minimal")
    (tmp_path / "src").mkdir()
    EvidenceChain(ctx).append(kind="seed", relpath="x", content="1", sign=True)
    cert = run_certify(ctx, level="platinum")
    assert cert.status == "pass", [(c.id, c.detail) for c in cert.checks if not c.ok]
    ids = {c.id for c in cert.checks}
    assert "owasp-coverage" in ids
    assert "audit-reconstruct" in ids
    assert "retention-policy" in ids
    assert "evidence-strict" in ids
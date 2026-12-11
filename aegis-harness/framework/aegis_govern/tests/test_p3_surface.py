"""#9/#10/#24 continuation surface tests."""

from __future__ import annotations

from pathlib import Path

from aegis_govern.cli.audit import audit_verify
from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.pipeline.evidence import EvidenceChain


def test_audit_verify_strict_rejects_unsigned(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "strict@example.com")
    ctx = init_project(tmp_path, profile="minimal")
    EvidenceChain(ctx).append(kind="seed", relpath="x", content="unsigned")
    assert audit_verify(ctx, strict=False) == 0
    assert audit_verify(ctx, strict=True) == 1


def test_audit_verify_strict_ok_signed(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "strict2@example.com")
    ctx = init_project(tmp_path, profile="minimal")
    EvidenceChain(ctx).append(kind="seed", relpath="x", content="signed", sign=True)
    assert audit_verify(ctx, strict=True) == 0


def test_strict_detects_forged_stamp_ref(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("AEGIS_HUMAN", "forge@example.com")
    ctx = init_project(tmp_path, profile="minimal")
    gates = ctx.gates_dir
    gates.mkdir(parents=True, exist_ok=True)
    stamp = gates / "materials.ok"
    stamp.write_text("ok=1\n", encoding="utf-8")
    EvidenceChain(ctx).append(
        kind="stamp:materials",
        relpath=ctx.rel(stamp),
        content=stamp.read_text(encoding="utf-8"),
        sign=True,
    )
    assert audit_verify(ctx, strict=True) == 0
    stamp.write_text("ok=TAMPERED\n", encoding="utf-8")
    assert audit_verify(ctx, strict=True) == 1


def test_todo_fullstack_example_assets_present() -> None:
    from aegis_govern.core.project import FRAMEWORK_ROOT

    root = FRAMEWORK_ROOT / "examples" / "todo-fullstack"
    assert (root / "README.md").is_file()
    assert (root / "WALKTHROUGH.md").is_file()
    assert (root / "walkthrough" / "fixtures" / "backend" / "plan-todos.md").is_file()
    assert (root / "walkthrough" / "fixtures" / "backend" / "materials-todos.md").is_file()
    assert (root / "walkthrough" / "fixtures" / "frontend" / "plan-todos.md").is_file()
    assert (root / "walkthrough" / "fixtures" / "frontend" / "materials-todos.md").is_file()
    assert (root / "src" / "server" / "todos.py").is_file()
    assert (root / "src" / "apps" / "web" / "Todos.tsx").is_file()

"""可用性收尾：enforcement · Claude adapter · pack 交货面。"""

from __future__ import annotations

from pathlib import Path

import yaml

from aegis_govern.config.adapters.claude import ClaudeAdapter
from aegis_govern.cli.init_cmd import init_project
from aegis_govern.config.packs import apply_pack
from aegis_govern.core.usability import enforcement_errors, usability_status


def test_pr_blocks_when_hooks_missing(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "u1", profile="minimal")
    for p in (
        ctx.root / ".cursor" / "hooks" / "protect-paths.py",
        ctx.aegis_dir / "cursor" / "hooks" / "protect-paths.py",
    ):
        if p.is_file():
            p.unlink()
    (ctx.aegis_dir / "managed-hooks.yaml").write_text(
        "enforce: true\nhooks:\n  - id: protect-paths\n    path: .cursor/hooks/protect-paths.py\n    required: true\n",
        encoding="utf-8",
    )
    errs = enforcement_errors(ctx, stage="pr")
    assert errs and "managed_hooks" in errs[0]


def test_pr_ok_when_hooks_present(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "u2", profile="minimal")
    aegis_hook = ctx.aegis_dir / "cursor" / "hooks" / "protect-paths.py"
    assert aegis_hook.is_file()
    (ctx.aegis_dir / "managed-hooks.yaml").write_text(
        "enforce: true\nhooks:\n"
        "  - id: protect-paths-aegis\n    path: .aegis/cursor/hooks/protect-paths.py\n"
        "    required: true\n",
        encoding="utf-8",
    )
    assert enforcement_errors(ctx, stage="pr") == []


def test_delivery_requires_dsse_when_pack_like(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "u3", profile="minimal")
    apply_pack(ctx, "finance")
    # pack sets require_dsse; no attestation yet
    errs = enforcement_errors(ctx, stage="delivery")
    assert any("dsse" in e.lower() or "require_ring" in e.lower() or "ring" in e.lower() for e in errs)


def test_claude_adapter_and_init_hook(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "u4", profile="minimal")
    assert (ctx.root / ".claude" / "hooks" / "protect-paths.py").is_file() or (
        ctx.aegis_dir / "claude" / "hooks" / "protect-paths.py"
    ).is_file()
    d = ClaudeAdapter(ctx).evaluate_payload(
        {"tool_name": "Edit", "tool_input": {"file_path": "src/a.py"}}
    )
    assert d is not None
    assert not d.allowed


def test_usability_status_shape(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "u5", profile="minimal")
    st = usability_status(ctx)
    assert "hooks_enforced" in st
    assert "pr_blockers" in st
    assert isinstance(st["pr_blockers"], list)

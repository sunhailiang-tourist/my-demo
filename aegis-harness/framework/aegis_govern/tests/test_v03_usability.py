"""v0.3 Usability Top Tier — new · cursor sync · hook host · apply-safe."""

from __future__ import annotations

import shutil
from pathlib import Path

from aegis_govern import __version__
from aegis_govern.cli.init_cmd import init_project, init_readiness_errors
from aegis_govern.cli.new_cmd import new_project
from aegis_govern.core.hook.host_sync import (
    cursor_hook_at_host,
    mcp_config_at_host,
    sync_cursor_host,
)
from aegis_govern.core.loop import apply_safe_next
from aegis_govern.core.solo import solo_doctor_errors
from aegis_govern.tests.helpers import seed_git_pre_commit


def test_version_030() -> None:
    assert __version__ == "0.5.2"


def test_init_solo_syncs_cursor_host(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "i1", profile="minimal", mode="solo")
    seed_git_pre_commit(ctx.root)
    assert cursor_hook_at_host(ctx)
    assert mcp_config_at_host(ctx)
    assert solo_doctor_errors(ctx) == []


def test_cursor_sync_idempotent(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "i2", profile="minimal", mode="solo")
    rep = sync_cursor_host(ctx)
    assert rep.ok
    assert cursor_hook_at_host(ctx)


def test_new_project_minimal(tmp_path: Path) -> None:
    root = tmp_path / "myapp"
    ctx, blockers = new_project(root, git_init=True, skip_daemon=True)
    seed_git_pre_commit(root)
    blockers = init_readiness_errors(ctx)
    assert not blockers
    assert (root / "src" / "minapp" / "core.py").is_file()
    assert cursor_hook_at_host(ctx)


def test_new_project_no_git_is_blocker(tmp_path: Path) -> None:
    root = tmp_path / "nogit"
    _ctx, blockers = new_project(root, git_init=False, skip_daemon=True)
    assert any("missing .git" in b for b in blockers)


def test_apply_safe_materials_solo_hotfix(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "i3", profile="minimal", mode="solo")
    rc, msg = apply_safe_next(ctx)
    assert rc == 0
    assert "materials" in msg.lower() or "applied" in msg.lower()


def test_solo_cockpit_cursor_block(tmp_path: Path) -> None:
    from aegis_govern.core.solo import format_solo_cockpit

    ctx = init_project(tmp_path / "i4", profile="minimal", mode="solo")
    text = format_solo_cockpit(ctx).text()
    assert "Cursor / 终端" in text
    assert "材料已齐" in text or "确认规划" in text

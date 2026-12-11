"""自动托管 coding：setup · 双轨 · stacks · lane 路径绑定。"""

from __future__ import annotations

from pathlib import Path

from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.hook.protect_paths import resolve_lane_for_path
from aegis_govern.core.hosting import (
    get_stack,
    hosting_doctor_errors,
    hosting_status,
    install_stack,
    list_stacks,
    setup_hosted_coding,
)
from aegis_govern.core.project import ProjectContext


def test_list_official_stacks() -> None:
    ids = {s.id for s in list_stacks()}
    assert {"fastapi", "react-ts", "vue3-ts"} <= ids
    assert get_stack("fastapi").target == "src/server"


def test_setup_hosted_coding_fullstack(tmp_path: Path) -> None:
    root = tmp_path / "app"
    root.mkdir()
    report = setup_hosted_coding(
        root,
        profile="fullstack",
        mode="solo",
        stacks=["fastapi", "react-ts"],
    )
    assert "backend" in report.lanes and "frontend" in report.lanes
    assert (root / ".git").is_dir()
    assert (root / "scripts" / "activate.sh").is_file()
    assert (root / "src" / "server" / "app" / "main.py").is_file()
    assert (root / "src" / "apps" / "web" / "package.json").is_file()
    assert (root / "_aegis_pipeline" / "workflow_state.md").is_file()
    assert (root / "_web_pipeline" / "workflow_state.md").is_file()
    assert (root / ".aegis" / "cursor" / "mcp.json").is_file() or (
        root / ".cursor" / "mcp.json"
    ).is_file()

    ctx = ProjectContext.from_root(root)
    assert ctx.list_lanes() == ["backend", "frontend"]
    st = hosting_status(ctx)
    assert st["dual_lane"] is True
    assert st["ready"] is True
    assert hosting_doctor_errors(ctx) == []


def test_lane_binds_server_vs_apps(tmp_path: Path) -> None:
    root = tmp_path / "dual"
    setup_hosted_coding(root, profile="fullstack", mode="solo", stacks=[])
    base = ProjectContext.from_root(root)
    be = resolve_lane_for_path(base, "src/server/app/main.py")
    fe = resolve_lane_for_path(base, "src/apps/web/src/App.tsx")
    assert be.lane == "backend"
    assert be.pipeline_relpath == "_aegis_pipeline"
    assert fe.lane == "frontend"
    assert fe.pipeline_relpath == "_web_pipeline"


def test_stack_conflict_react_vue(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "c1", profile="fullstack", mode="solo")
    install_stack(ctx, "react-ts")
    try:
        install_stack(ctx, "vue3-ts")
        raise AssertionError("expected conflict")
    except RuntimeError as exc:
        assert "conflicts" in str(exc)


def test_init_fullstack_enables_lanes(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "fs", profile="fullstack", mode="solo")
    ctx = ProjectContext.from_root(ctx.root)
    assert "backend" in ctx.list_lanes()
    assert (ctx.root / "src" / "server" / "README.md").is_file()

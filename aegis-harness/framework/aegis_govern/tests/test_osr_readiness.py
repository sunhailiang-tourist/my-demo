"""Open Source Readiness v0.2.1 — ready · init --strict · solo 单宿主 · RT-SKILL-03."""

from __future__ import annotations

from pathlib import Path

from aegis_govern import __version__
from aegis_govern.cli.init_cmd import init_project, init_readiness_errors
from aegis_govern.cli.ready_cmd import cmd_ready
from aegis_govern.core.conformance.redteam import load_cases, run_case
from aegis_govern.core.skill.validate import validate_skill
from aegis_govern.core.solo import execution_host_hook_ready, solo_doctor_errors
from aegis_govern.core.project import FRAMEWORK_ROOT
from aegis_govern.tests.helpers import seed_git_pre_commit


def test_version_030() -> None:
    assert __version__ == "0.5.2"


def test_bundled_skills_validate() -> None:
    for name in ("plan-review", "step-stop", "test-plan"):
        path = FRAMEWORK_ROOT / "skills" / f"{name}.skill.yaml"
        assert validate_skill(path) == []


def test_solo_single_cursor_host_ok(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "c1", profile="minimal", mode="solo")
    # remove claude copies; keep cursor in .aegis
    for p in (
        ctx.root / ".claude",
        ctx.aegis_dir / "claude",
    ):
        if p.is_dir():
            import shutil

            shutil.rmtree(p)
    seed_git_pre_commit(ctx.root)
    assert execution_host_hook_ready(ctx)
    assert solo_doctor_errors(ctx) == []


def test_init_readiness_fails_without_hooks(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "c2", profile="minimal", mode="solo")
    import shutil

    for p in (
        ctx.root / ".cursor",
        ctx.aegis_dir / "cursor",
        ctx.aegis_dir / "claude",
        ctx.aegis_dir / "codex",
    ):
        if p.is_dir():
            shutil.rmtree(p)
    assert init_readiness_errors(ctx)


def test_ready_cmd_ok_on_solo_init(tmp_path: Path, capsys) -> None:
    root = tmp_path / "c3"
    init_project(root, profile="minimal", mode="solo")
    seed_git_pre_commit(root)
    rc = cmd_ready(root, skip_conformance=True)
    out = capsys.readouterr().out
    assert rc == 0
    assert "QUICKSTART" in out


def test_rt_skill_03_case_present() -> None:
    cases = {c["id"]: c for c in load_cases()}
    assert "RT-SKILL-03" in cases
    assert cases["RT-SKILL-03"]["kind"] == "skill_bypass_plan_denied"


def test_rt_skill_03_handler(tmp_path: Path) -> None:
    cases = {c["id"]: c for c in load_cases()}
    case = cases["RT-SKILL-03"]
    res = run_case(case, work=tmp_path / "rt")
    assert res.ok, res.detail

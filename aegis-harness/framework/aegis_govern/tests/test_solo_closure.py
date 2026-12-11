"""Solo Closure O1–O7 验收。"""

from __future__ import annotations

import json
from pathlib import Path

from aegis_govern.config.adapters.codex import CodexAdapter
from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.solo import (
    SoloConfig,
    apply_solo_mode,
    format_solo_cockpit,
    is_solo,
    solo_doctor_errors,
    solo_gate_errors,
)
from aegis_govern.tests.helpers import seed_git_pre_commit


def test_init_mode_solo_hard_defaults(tmp_path: Path) -> None:
    root = tmp_path / "s1"
    ctx = init_project(root, profile="minimal", mode="solo")
    assert is_solo(ctx)
    assert (ctx.root / ".pre-commit-config.yaml").is_file()
    # 宿主 .cursor 在部分沙箱不可写；.aegis 副本必须在
    assert (ctx.aegis_dir / "cursor" / "hooks" / "protect-paths.py").is_file()
    assert (ctx.aegis_dir / "claude" / "hooks" / "protect-paths.py").is_file()
    assert (ctx.aegis_dir / "codex" / "aegis_write_gate.py").is_file()
    cfg = SoloConfig.from_ctx(ctx)
    assert cfg.require_pre_commit
    mh = ctx.aegis_dir / "managed-hooks.yaml"
    assert mh.is_file()
    text = mh.read_text(encoding="utf-8")
    assert "enforce: true" in text or "enforce: True" in text
    # solo 要求 git + pre-commit hook（无 .git 不得静默放行）
    seed_git_pre_commit(root)
    assert solo_doctor_errors(ctx) == []


def test_solo_doctor_fails_without_git(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "s-nogit", profile="minimal", mode="solo")
    assert not (ctx.root / ".git").is_dir()
    errs = solo_doctor_errors(ctx)
    assert any("missing .git" in e for e in errs)


def test_solo_doctor_fails_without_pre_commit(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "s2", profile="minimal", mode="solo")
    (ctx.root / ".pre-commit-config.yaml").unlink()
    errs = solo_doctor_errors(ctx)
    assert any("pre-commit" in e for e in errs)


def test_solo_cockpit_contains_next(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "s3", profile="minimal", mode="solo")
    text = format_solo_cockpit(ctx).text()
    assert "SOLO cockpit" in text
    assert "材料已齐" in text or "materials" in text.lower()
    assert "dirty" in text.lower() or "分组" in text or "clean" in text.lower()


def test_solo_behaviour_gate_ok_empty_fixtures(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "s4", profile="minimal", mode="solo")
    assert solo_gate_errors(ctx, stage="step") == []
    assert solo_gate_errors(ctx, stage="delivery") == []


def test_solo_behaviour_gate_fails_on_drift(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "s5", profile="minimal", mode="solo")
    d = ctx.aegis_dir / "fixtures" / "approved"
    d.mkdir(parents=True, exist_ok=True)
    exp = d / "demo.expected.json"
    exp.write_text('{"ok": true}\n', encoding="utf-8")
    (d / "manifest.json").write_text(
        json.dumps(
            {
                "schema": "aegis.fixtures.v1",
                "entries": [{"file": "demo.expected.json", "sha256": "deadbeef", "approved": True}],
            }
        ),
        encoding="utf-8",
    )
    errs = solo_gate_errors(ctx, stage="delivery")
    assert errs
    assert "behaviour" in errs[0]


def test_codex_adapter_evaluate_paths(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "s6", profile="minimal", mode="solo")
    # no code.ok → deny write to src
    (ctx.root / "src").mkdir(exist_ok=True)
    decs = CodexAdapter(ctx).evaluate_paths(["src/x.py"])
    assert decs
    assert decs[0].allowed is False


def test_pack_apply_solo(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "s7", profile="minimal")
    assert not is_solo(ctx)
    apply_solo_mode(ctx)
    assert is_solo(ctx)
    assert (ctx.root / ".pre-commit-config.yaml").is_file()


def test_next_after_solo_stamps(tmp_path: Path) -> None:
    from aegis_govern.core.loop import compute_next
    from aegis_govern.core.phase import set_phase

    ctx = init_project(tmp_path / "s8", profile="minimal", mode="solo")
    stamps = GateStamps(ctx)
    stamps.write_materials_gate_stamp(mode="na", reason="test")
    assert compute_next(ctx).stage == "phase"
    assert set_phase(ctx, "PLANNING") == 0
    assert compute_next(ctx).stage == "plan"

"""v0.5 Usability Invisible + Perf SLA."""

from __future__ import annotations

import time
from pathlib import Path

from aegis_govern import __version__
from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.capability import CAPABILITY_VERSION, capability_surface
from aegis_govern.core.ceremony import load_tier
from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.interceptor.types import Decision, Verdict
from aegis_govern.core.scenarios import get_scenario, list_scenarios


def test_version_0_5() -> None:
    assert __version__ == "0.5.2"
    assert CAPABILITY_VERSION == "0.5.2"
    surf = capability_surface()
    assert "solo" in surf["daily_drive"] and "go" in surf["daily_drive"]
    assert "hotfix-solo" in surf["scenarios"]


def test_scenarios_catalog() -> None:
    ids = {s.id for s in list_scenarios()}
    assert ids == {"hotfix-solo", "pr-team", "regulated-delivery"}
    gold = get_scenario("regulated-delivery")
    assert gold is not None
    assert gold.pack == "finance"
    assert any("pack apply finance" in c for c in gold.commands)


def test_deny_screen_format() -> None:
    d = Decision(
        verdict=Verdict.DENY,
        reason="need code.ok",
        policy_id="write_policy",
        ft_codes=("FT-STAMP-CHAIN",),
        next_hint="aegisctl next",
        pdr_id="abc",
    )
    screen = d.format_deny_screen(cursor_phrase="材料已齐")
    assert "DENY:" in screen
    assert "FT:" in screen
    assert "Cursor 口令" in screen
    assert "终端:" in screen
    assert " — " in d.format_deny()


def test_gatestamps_mtime_cache(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal", ceremony_tier="hotfix", mode="solo")
    gs = GateStamps(ctx)
    a = gs.read_workflow_state()
    b = gs.read_workflow_state()
    assert a == b
    # 写 stamp 后缓存失效仍可读
    gs.write_materials_gate_stamp(mode="na", reason="v05")
    assert gs.parse_gate_stamp(gs.materials_gate) is not None


def test_policy_write_hot_path_budget(tmp_path: Path) -> None:
    """v0.5 SLA：连续判决应明显快于 v0.3（宽松门槛防 CI 抖动）。"""
    ctx = init_project(tmp_path, profile="minimal", ceremony_tier="hotfix", mode="solo")
    (ctx.root / "src").mkdir(exist_ok=True)
    eng = PolicyEngine(ctx, record=False)
    # warmup
    for _ in range(20):
        eng.evaluate_write("src/x.py", agent="dev")
    t0 = time.perf_counter()
    n = 200
    for i in range(n):
        eng.evaluate_write(f"src/f{i}.py", agent="dev")
    elapsed = time.perf_counter() - t0
    per_ms = (elapsed / n) * 1000
    # 目标 <2ms；CI 宽松 <12ms（仍远好于 v0.3 ~17ms）
    assert per_ms < 12.0, f"hot path too slow: {per_ms:.2f}ms/op"


def test_next_auto_safe_solo_hotfix(tmp_path: Path) -> None:
    from aegis_govern.cli.gate import gate_next
    from aegis_govern.core.gate.stamps import GateStamps

    ctx = init_project(tmp_path, profile="minimal", ceremony_tier="hotfix", mode="solo")
    assert load_tier(ctx).value == "hotfix"
    assert not GateStamps(ctx).materials_gate.is_file()
    rc = gate_next(ctx)  # auto materials --na
    assert rc == 0
    assert GateStamps(ctx).materials_gate.is_file()


def test_host_sync_triad(tmp_path: Path) -> None:
    from aegis_govern.core.hook.host_sync import sync_all_hosts

    ctx = init_project(tmp_path, profile="minimal", ceremony_tier="hotfix", mode="solo")
    rep = sync_all_hosts(ctx)
    # Cursor and/or aegis cursor hook must exist; claude/codex best-effort
    assert (ctx.aegis_dir / "cursor" / "hooks" / "protect-paths.py").is_file() or (
        ctx.root / ".cursor" / "hooks" / "protect-paths.py"
    ).is_file()
    assert isinstance(rep.ok, bool)

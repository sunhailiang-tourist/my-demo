"""M1 控制面：ceremony · halt · PDR · certify · interceptor。"""

from __future__ import annotations

from pathlib import Path

from aegis_govern.config.adapters.cursor import CursorAdapter
from aegis_govern.core.ceremony import CeremonyTier, load_tier, set_tier
from aegis_govern.core.certify import run_certify, write_certificate
from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.halt import activate_halt, is_halted, resume_halt
from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.interceptor.pdr import PDRStore
from aegis_govern.core.project import ProjectContext


def test_ceremony_tier_roundtrip(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal", ceremony_tier="hotfix")
    assert load_tier(ctx) == CeremonyTier.HOTFIX
    set_tier(ctx, "regulated")
    assert load_tier(ctx) == CeremonyTier.REGULATED


def test_halt_blocks_write_and_records_pdr(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    (tmp_path / "src").mkdir()
    state, token = activate_halt(ctx, reason="test-incident")
    assert state.active
    assert is_halted(ctx)

    engine = PolicyEngine(ctx)
    decision = engine.evaluate_write("src/app.py", agent="dev", adapter="test")
    assert not decision.allowed
    assert decision.pdr_id
    assert "halt" in decision.reason.lower() or decision.policy_id.startswith("halt")

    store = PDRStore(ctx)
    pdr = store.get(decision.pdr_id)
    assert pdr is not None
    assert pdr.verdict == "deny"

    errs = resume_halt(ctx, token=token)
    assert errs == []
    assert not is_halted(ctx)

    # still need code.ok for business write
    decision2 = engine.evaluate_write("src/app.py", agent="dev", adapter="test")
    assert not decision2.allowed
    assert decision2.required_stamp == "code.ok"


def test_cursor_adapter_to_action(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    adapter = CursorAdapter(ctx)
    action = adapter.to_action(
        {
            "tool_name": "Write",
            "tool_input": {"path": "src/foo.py", "contents": "x=1\n"},
        }
    )
    assert action is not None
    assert action.path == "src/foo.py"


def test_certify_bronze(tmp_path: Path) -> None:
    ctx = init_project(tmp_path, profile="minimal")
    cert = run_certify(ctx, level="bronze")
    path = write_certificate(ctx, cert)
    assert path.is_file()
    assert cert.content_digest
    # HE suite should pass in isolation
    assert cert.status == "pass"
    assert cert.level == "bronze"

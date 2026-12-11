"""S0–S4 机制收尾：freeze · pack final_defaults · sealed transparency。"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.freeze import freeze_status
from aegis_govern.config.packs import apply_pack
from aegis_govern.core.pipeline.evidence import EvidenceChain
from aegis_govern.core.pipeline.transparency import (
    append_transparency_entry,
    seal_path,
    verify_transparency,
)


def test_s0_freeze_status() -> None:
    st = freeze_status()
    assert st.frozen is True
    assert "stamp_vertical_chain" in st.kernel_closed
    assert "new_gap_mechanism_tables" in st.forbidden
    text = st.to_text()
    assert "ACTIVE" in text
    assert "FEATURE-FREEZE" in text


def test_s1_pack_final_defaults(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "s1", profile="minimal")
    apply_pack(ctx, "finance")
    cfg = yaml.safe_load(ctx.config_file.read_text(encoding="utf-8")) or {}
    assert cfg.get("pack") == "finance"
    assert cfg.get("transparency", {}).get("method") == "sealed"
    assert (cfg.get("runtime") or {}).get("require_ring") is True
    ind = yaml.safe_load((ctx.aegis_dir / "independence.yaml").read_text(encoding="utf-8"))
    assert ind.get("enforce") is True
    circ = yaml.safe_load((ctx.aegis_dir / "circuit.yaml").read_text(encoding="utf-8"))
    assert circ.get("enforce") is True
    om = yaml.safe_load((ctx.aegis_dir / "operating-model.yaml").read_text(encoding="utf-8"))
    assert om.get("enforce") is True
    mh = yaml.safe_load((ctx.aegis_dir / "managed-hooks.yaml").read_text(encoding="utf-8"))
    assert mh.get("enforce") is True


def test_s2_sealed_transparency(tmp_path: Path) -> None:
    ctx = init_project(tmp_path / "s2", profile="minimal")
    EvidenceChain(ctx).append(kind="seed", relpath="docs/a.md")
    entry = append_transparency_entry(ctx, note="wrapup")
    assert entry.get("method") == "sealed"
    assert entry.get("schema") == "aegis.transparency.v2"
    seal = json.loads(seal_path(ctx).read_text(encoding="utf-8"))
    assert seal.get("merkle_root") == entry.get("merkle_root")
    assert seal.get("signature") == entry.get("signature")
    assert verify_transparency(ctx) == []

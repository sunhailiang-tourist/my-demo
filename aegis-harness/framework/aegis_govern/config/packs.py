"""Compliance Pack 加载器 — 行业差异化不进内核。

作用：packs 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from aegis_govern.core.project import FRAMEWORK_ROOT, PACKAGE_ROOT, ProjectContext


@dataclass(frozen=True)
class Pack:
    id: str
    name: str
    ceremony_tier: str
    controls: list[str]
    crosswalk: dict[str, list[str]]
    raw: dict[str, Any]


def packs_root() -> Path:
    p = FRAMEWORK_ROOT / "packs"
    if p.is_dir():
        return p
    return Path(__file__).resolve().parents[2] / "packs"


def list_packs() -> list[str]:
    root = packs_root()
    if not root.is_dir():
        return []
    return sorted(d.name for d in root.iterdir() if d.is_dir() and (d / "pack.yaml").is_file())


def load_pack(pack_id: str) -> Pack:
    path = packs_root() / pack_id / "pack.yaml"
    if not path.is_file():
        raise FileNotFoundError(f"pack not found: {pack_id} ({path})")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return Pack(
        id=str(data.get("id") or pack_id),
        name=str(data.get("name") or pack_id),
        ceremony_tier=str(data.get("ceremony_tier") or "regulated"),
        controls=[str(x) for x in (data.get("controls") or [])],
        crosswalk={str(k): [str(i) for i in v] for k, v in (data.get("crosswalk") or {}).items()},
        raw=data,
    )


def apply_pack(ctx: ProjectContext, pack_id: str) -> Pack:
    """写入 config pack_id + ceremony_tier，并应用 S1 final_defaults。"""
    from aegis_govern.core.ceremony import set_tier

    pack = load_pack(pack_id)
    data: dict[str, Any] = {}
    if ctx.config_file.is_file():
        data = yaml.safe_load(ctx.config_file.read_text(encoding="utf-8")) or {}
    data["pack"] = pack.id
    data["ceremony_tier"] = pack.ceremony_tier

    defaults = pack.raw.get("final_defaults") or {}
    if isinstance(defaults, dict):
        _apply_final_defaults(ctx, data, defaults)

    ctx.aegis_dir.mkdir(parents=True, exist_ok=True)
    ctx.config_file.write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )
    set_tier(ctx, pack.ceremony_tier)
    readme = packs_root() / pack_id / "README.md"
    if readme.is_file():
        dest = ctx.aegis_dir / "packs" / pack_id
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "README.md").write_text(readme.read_text(encoding="utf-8"), encoding="utf-8")
        (dest / "pack.yaml").write_text(
            (packs_root() / pack_id / "pack.yaml").read_text(encoding="utf-8"), encoding="utf-8"
        )
    return pack


def _apply_final_defaults(ctx: ProjectContext, config: dict[str, Any], defaults: dict[str, Any]) -> None:
    """S1：把 regulated 收尾默认写入 config / 侧车 yaml（不扩 kernel）。"""
    if defaults.get("runtime") and isinstance(defaults["runtime"], dict):
        config["runtime"] = {**(config.get("runtime") or {}), **defaults["runtime"]}
    if defaults.get("identity") and isinstance(defaults["identity"], dict):
        config["identity"] = {**(config.get("identity") or {}), **defaults["identity"]}
    if defaults.get("trust") and isinstance(defaults["trust"], dict):
        config["trust"] = {**(config.get("trust") or {}), **defaults["trust"]}

    if defaults.get("independence") and isinstance(defaults["independence"], dict):
        ind = ctx.aegis_dir / "independence.yaml"
        existing: dict[str, Any] = {}
        if ind.is_file():
            existing = yaml.safe_load(ind.read_text(encoding="utf-8")) or {}
        if not isinstance(existing, dict):
            existing = {}
        existing.update(defaults["independence"])
        existing.setdefault("implement_harness", "cursor")
        existing.setdefault("review_harnesses", ["codex", "human"])
        existing.setdefault("require_dsse", True)
        ctx.aegis_dir.mkdir(parents=True, exist_ok=True)
        ind.write_text(yaml.safe_dump(existing, allow_unicode=True, sort_keys=False), encoding="utf-8")

    if defaults.get("managed_hooks") and isinstance(defaults["managed_hooks"], dict):
        from aegis_govern.core.hook.managed import ensure_managed_hooks_template, managed_hooks_file

        ensure_managed_hooks_template(ctx)
        mh_path = managed_hooks_file(ctx)
        mh: dict[str, Any] = {}
        if mh_path.is_file():
            mh = yaml.safe_load(mh_path.read_text(encoding="utf-8")) or {}
        if not isinstance(mh, dict):
            mh = {}
        mh.update(defaults["managed_hooks"])
        mh_path.write_text(yaml.safe_dump(mh, allow_unicode=True, sort_keys=False), encoding="utf-8")

    if defaults.get("circuit") and isinstance(defaults["circuit"], dict):
        cpath = ctx.aegis_dir / "circuit.yaml"
        circ: dict[str, Any] = {}
        if cpath.is_file():
            circ = yaml.safe_load(cpath.read_text(encoding="utf-8")) or {}
        if not isinstance(circ, dict):
            circ = {}
        circ.update(defaults["circuit"])
        cpath.write_text(yaml.safe_dump(circ, allow_unicode=True, sort_keys=False), encoding="utf-8")

    if defaults.get("operating_model") and isinstance(defaults["operating_model"], dict):
        from aegis_govern.core.operating_model import ensure_operating_model

        ensure_operating_model(ctx)
        op = ctx.aegis_dir / "operating-model.yaml"
        om: dict[str, Any] = {}
        if op.is_file():
            om = yaml.safe_load(op.read_text(encoding="utf-8")) or {}
        if not isinstance(om, dict):
            om = {}
        om.update(defaults["operating_model"])
        op.write_text(yaml.safe_dump(om, allow_unicode=True, sort_keys=False), encoding="utf-8")

    if defaults.get("transparency") and isinstance(defaults["transparency"], dict):
        config["transparency"] = {
            **(config.get("transparency") or {}),
            **defaults["transparency"],
        }

    if defaults.get("solo") and isinstance(defaults["solo"], dict):
        config["solo"] = {**(config.get("solo") or {}), **defaults["solo"]}
        if defaults["solo"].get("enabled"):
            config["mode"] = "solo"


def active_pack(ctx: ProjectContext) -> Pack | None:
    if not ctx.config_file.is_file():
        return None
    data = yaml.safe_load(ctx.config_file.read_text(encoding="utf-8")) or {}
    pid = data.get("pack")
    if not pid:
        return None
    try:
        return load_pack(str(pid))
    except FileNotFoundError:
        return None

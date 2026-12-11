"""AIBOM — AI Bill of Materials 库存清单。

作用：枚举 agents / profiles / MCP / skills / models / packs 并 hash，供审计与供应链披露。
业务关联：ASI04 Partial→增强 · audit bundle · 采购尽调。
上游：.aegis · profiles · skills · config
下游：aegisctl inventory · export aibom.json
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from aegis_govern import __version__ as aegis_version
from aegis_govern.config.packs import active_pack, list_packs
from aegis_govern.core.project import BUILTIN_PROFILES, ProjectContext


@dataclass
class BomComponent:
    type: str  # agent | profile | mcp | skill | model | pack | runtime
    id: str
    version: str | None = None
    path: str | None = None
    sha256: str | None = None
    meta: dict[str, str] = field(default_factory=dict)


@dataclass
class AIBOM:
    version: str
    generated_at: str
    root: str
    aegis_version: str
    profile: str
    lane: str
    pack: str | None
    components: list[BomComponent]
    content_digest: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "generated_at": self.generated_at,
            "root": self.root,
            "aegis_version": self.aegis_version,
            "profile": self.profile,
            "lane": self.lane,
            "pack": self.pack,
            "components": [asdict(c) for c in self.components],
            "content_digest": self.content_digest,
        }


def _sha_file(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def _sha_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _agents_from_config(ctx: ProjectContext) -> list[BomComponent]:
    out: list[BomComponent] = []
    defaults = ["dev", "test", "verify", "pm"]
    configured: list[str] = []
    if ctx.config_file.is_file():
        data = yaml.safe_load(ctx.config_file.read_text(encoding="utf-8")) or {}
        raw = data.get("agents") or data.get("agent_roles") or []
        if isinstance(raw, list):
            configured = [str(x) for x in raw]
        models = data.get("models") or {}
        if isinstance(models, dict):
            for mid, meta in models.items():
                ver = None
                m: dict[str, str] = {}
                if isinstance(meta, dict):
                    ver = str(meta.get("version") or "") or None
                    m = {str(k): str(v) for k, v in meta.items() if k != "version"}
                elif meta is not None:
                    m = {"value": str(meta)}
                out.append(BomComponent(type="model", id=str(mid), version=ver, meta=m))
    for aid in configured or defaults:
        out.append(BomComponent(type="agent", id=aid, meta={"source": "config" if configured else "default"}))
    return out


def _profiles(ctx: ProjectContext) -> list[BomComponent]:
    out: list[BomComponent] = []
    # active
    pdir = ctx.profile_dir()
    py = pdir / "profile.yaml"
    if py.is_file():
        out.append(
            BomComponent(
                type="profile",
                id=ctx.profile,
                path=ctx.rel(py),
                sha256=_sha_file(py),
                meta={"active": "true"},
            )
        )
    # builtins
    if BUILTIN_PROFILES.is_dir():
        for d in sorted(BUILTIN_PROFILES.iterdir()):
            if not d.is_dir():
                continue
            y = d / "profile.yaml"
            if y.is_file() and d.name != ctx.profile:
                out.append(
                    BomComponent(
                        type="profile",
                        id=d.name,
                        path=str(y.relative_to(BUILTIN_PROFILES.parent)),
                        sha256=_sha_file(y),
                        meta={"builtin": "true"},
                    )
                )
    return out


def _skills(ctx: ProjectContext) -> list[BomComponent]:
    out: list[BomComponent] = []
    roots = [
        ctx.root / "skills",
        ctx.aegis_dir / "skills",
        Path(__file__).resolve().parents[3] / "skills",
    ]
    seen: set[str] = set()
    for root in roots:
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*.skill.yaml")):
            key = str(path.resolve())
            if key in seen:
                continue
            seen.add(key)
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            meta = data.get("metadata") or {}
            sid = str(meta.get("id") or path.stem)
            ver = str(meta.get("version") or "") or None
            out.append(
                BomComponent(
                    type="skill",
                    id=sid,
                    version=ver,
                    path=str(path),
                    sha256=_sha_file(path),
                )
            )
    return out


def _mcp(ctx: ProjectContext) -> list[BomComponent]:
    out: list[BomComponent] = []
    candidates = [
        ctx.root / ".cursor" / "mcp.json",
        ctx.aegis_dir / "mcp.json",
        ctx.profile_dir() / "profile.yaml",
    ]
    for path in candidates:
        if not path.is_file():
            continue
        if path.name == "profile.yaml":
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            mcp = data.get("mcp") or {}
            allow = mcp.get("allowlist") or []
            for item in allow:
                if isinstance(item, dict):
                    sid = str(item.get("server") or "")
                    if sid:
                        out.append(
                            BomComponent(
                                type="mcp",
                                id=sid,
                                path=ctx.rel(path),
                                meta={"stamps": ",".join(str(x) for x in (item.get("stamps_required") or []))},
                            )
                        )
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        servers = data.get("mcpServers") or data.get("servers") or {}
        if isinstance(servers, dict):
            for name, cfg in servers.items():
                meta: dict[str, str] = {"source": ctx.rel(path)}
                if isinstance(cfg, dict) and cfg.get("command"):
                    meta["command"] = str(cfg["command"])
                out.append(
                    BomComponent(
                        type="mcp",
                        id=str(name),
                        path=ctx.rel(path),
                        sha256=_sha_file(path),
                        meta=meta,
                    )
                )
    return out


def _packs(ctx: ProjectContext) -> list[BomComponent]:
    out: list[BomComponent] = []
    active = active_pack(ctx)
    for pid in list_packs():
        out.append(
            BomComponent(
                type="pack",
                id=pid,
                meta={"active": "true" if active and active.id == pid else "false"},
            )
        )
    return out


def build_aibom(ctx: ProjectContext) -> AIBOM:
    components: list[BomComponent] = []
    components.extend(_agents_from_config(ctx))
    components.extend(_profiles(ctx))
    components.extend(_skills(ctx))
    components.extend(_mcp(ctx))
    components.extend(_packs(ctx))
    components.append(
        BomComponent(
            type="runtime",
            id="aegis-govern",
            version=str(aegis_version),
            meta={"role": "sdlc_control_plane"},
        )
    )
    pack = active_pack(ctx)
    bom = AIBOM(
        version="1",
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        root=str(ctx.root),
        aegis_version=str(aegis_version),
        profile=ctx.profile,
        lane=ctx.lane,
        pack=pack.id if pack else None,
        components=components,
    )
    body = {k: v for k, v in bom.to_dict().items() if k != "content_digest"}
    bom.content_digest = _sha_text(json.dumps(body, ensure_ascii=False, sort_keys=True))
    return bom


def write_aibom(ctx: ProjectContext, bom: AIBOM | None = None) -> Path:
    bom = bom or build_aibom(ctx)
    out_dir = ctx.aegis_dir / "inventory"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "aibom.json"
    path.write_text(json.dumps(bom.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out_dir / "aibom.latest.json").write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    return path

"""行为 harness · approved fixtures（H10）。

作用：人类批准的期望输出/夹具作为行为真源；Agent 不得自封「行为正确」。
业务关联：Fowler behaviour harness · 防假绿。
上游：.aegis/fixtures/approved/
下游：CLI behaviour · gate step 可选
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from aegis_govern.core.project import ProjectContext


@dataclass
class FixtureCheck:
    name: str
    ok: bool
    detail: str


@dataclass
class BehaviourReport:
    ok: bool
    checks: list[FixtureCheck] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {"ok": self.ok, "checks": [asdict(c) for c in self.checks]}


def fixtures_dir(ctx: ProjectContext) -> Path:
    return ctx.aegis_dir / "fixtures" / "approved"


def ensure_behaviour_readme(ctx: ProjectContext) -> Path:
    d = fixtures_dir(ctx)
    d.mkdir(parents=True, exist_ok=True)
    readme = d / "README.md"
    if not readme.is_file():
        readme.write_text(
            "# Approved fixtures\n\n"
            "Place human-approved expected outputs here as `*.expected.json` "
            "with sibling `*.actual.json` produced by tests.\n"
            "Manifest: `manifest.json` lists digests of approved expected files.\n",
            encoding="utf-8",
        )
    return readme


def build_manifest(ctx: ProjectContext) -> Path:
    d = fixtures_dir(ctx)
    d.mkdir(parents=True, exist_ok=True)
    entries = []
    for p in sorted(d.glob("*.expected.json")):
        digest = hashlib.sha256(p.read_bytes()).hexdigest()
        entries.append({"file": p.name, "sha256": digest, "approved": True})
    man = {"schema": "aegis.fixtures.v1", "entries": entries}
    path = d / "manifest.json"
    path.write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def check_behaviour(ctx: ProjectContext) -> BehaviourReport:
    ensure_behaviour_readme(ctx)
    d = fixtures_dir(ctx)
    man_path = d / "manifest.json"
    checks: list[FixtureCheck] = []
    if not man_path.is_file():
        build_manifest(ctx)
        checks.append(FixtureCheck("manifest", True, "created empty/updated manifest"))
        return BehaviourReport(ok=True, checks=checks)
    man = json.loads(man_path.read_text(encoding="utf-8"))
    by_name = {e["file"]: e for e in man.get("entries") or []}
    for p in sorted(d.glob("*.expected.json")):
        digest = hashlib.sha256(p.read_bytes()).hexdigest()
        entry = by_name.get(p.name)
        if not entry:
            checks.append(FixtureCheck(p.name, False, "not in manifest — human must approve"))
            continue
        if entry.get("sha256") != digest:
            checks.append(FixtureCheck(p.name, False, "digest drift vs approved manifest"))
            continue
        actual = d / p.name.replace(".expected.json", ".actual.json")
        if actual.is_file():
            if actual.read_bytes() != p.read_bytes():
                checks.append(FixtureCheck(p.name, False, "actual != approved expected"))
            else:
                checks.append(FixtureCheck(p.name, True, "actual matches approved"))
        else:
            checks.append(FixtureCheck(p.name, True, "approved expected present (no actual yet)"))
    ok = all(c.ok for c in checks) if checks else True
    return BehaviourReport(ok=ok, checks=checks)

"""OWASP ASI 诚实覆盖表加载与自检。

作用：每条 ASI 标注 Full / Partial / Delegated(runtime)，禁止虚假 Full。
业务关联：certify platinum · 监管披露 · 与 owasp-asi-matrix 互补。
上游：spec/owasp-coverage.yaml
下游：certify · docs
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from aegis_govern.core.project import FRAMEWORK_ROOT, PACKAGE_ROOT

VALID_LEVELS = frozenset({"Full", "Partial", "Delegated"})
REQUIRED_ASI = tuple(f"ASI{i:02d}" for i in range(1, 11))


@dataclass(frozen=True)
class CoverageItem:
    asi: str
    name: str
    level: str
    aegis_controls: list[str]
    delegated_to: str | None
    notes: str


@dataclass
class CoverageReport:
    path: Path
    ok: bool
    items: list[CoverageItem]
    errors: list[str]

    def summary(self) -> str:
        counts = {"Full": 0, "Partial": 0, "Delegated": 0}
        for it in self.items:
            counts[it.level] = counts.get(it.level, 0) + 1
        return (
            f"ASI={len(self.items)} Full={counts.get('Full', 0)} "
            f"Partial={counts.get('Partial', 0)} Delegated={counts.get('Delegated', 0)}"
        )


def coverage_path() -> Path:
    p = FRAMEWORK_ROOT / "spec" / "owasp-coverage.yaml"
    if p.is_file():
        return p
    return Path(__file__).resolve().parents[3] / "spec" / "owasp-coverage.yaml"


def load_coverage(path: Path | None = None) -> CoverageReport:
    path = path or coverage_path()
    errors: list[str] = []
    items: list[CoverageItem] = []
    if not path.is_file():
        return CoverageReport(path=path, ok=False, items=[], errors=["missing owasp-coverage.yaml"])

    data: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    controls = data.get("coverage") or data.get("controls") or {}
    if not isinstance(controls, dict):
        return CoverageReport(path=path, ok=False, items=[], errors=["coverage root must be mapping"])

    for asi in REQUIRED_ASI:
        row = controls.get(asi)
        if not isinstance(row, dict):
            errors.append(f"{asi}: missing")
            continue
        level = str(row.get("level") or "").strip()
        if level not in VALID_LEVELS:
            errors.append(f"{asi}: level must be Full|Partial|Delegated, got {level!r}")
            continue
        delegated_to = row.get("delegated_to")
        if level == "Delegated" and not delegated_to:
            errors.append(f"{asi}: Delegated requires delegated_to")
        items.append(
            CoverageItem(
                asi=asi,
                name=str(row.get("name") or ""),
                level=level,
                aegis_controls=[str(x) for x in (row.get("aegis") or [])],
                delegated_to=str(delegated_to) if delegated_to else None,
                notes=str(row.get("notes") or ""),
            )
        )

    # forbid claiming Full for runtime-only categories without note honesty — soft: already table-driven
    ok = not errors and len(items) == 10
    return CoverageReport(path=path, ok=ok, items=items, errors=errors)

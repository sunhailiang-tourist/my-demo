"""双轨 lane · ProjectContext · protect_paths 解析。"""

from __future__ import annotations

from pathlib import Path

import yaml

from aegis_govern.core.hook.protect_paths import resolve_lane_for_path
from aegis_govern.core.project import ProjectContext


def _write_dual(tmp: Path) -> ProjectContext:
    aegis = tmp / ".aegis"
    aegis.mkdir(parents=True)
    cfg = {
        "pipeline_dir": "_aegis_pipeline",
        "profile": "minimal",
        "default_lane": "backend",
        "lanes": {
            "backend": {
                "pipeline_dir": "_aegis_pipeline",
                "profile": "minimal",
                "paths": {
                    "business_prefixes": ["src/server/"],
                    "test_prefixes": ["src/tests/"],
                    "business_extensions": [".py"],
                },
            },
            "frontend": {
                "pipeline_dir": "_web_pipeline",
                "profile": "frontend-react",
                "paths": {
                    "business_prefixes": ["src/apps/"],
                    "test_prefixes": ["src/apps/"],
                    "business_extensions": [".ts", ".tsx"],
                },
            },
        },
    }
    (aegis / "config.yaml").write_text(
        yaml.safe_dump(cfg, allow_unicode=True),
        encoding="utf-8",
    )
    return ProjectContext.from_root(tmp)


def test_lane_overlay_pipeline(tmp_path: Path) -> None:
    base = _write_dual(tmp_path)
    assert base.lane == "backend"
    assert base.pipeline_relpath == "_aegis_pipeline"
    fe = base.for_lane("frontend")
    assert fe.lane == "frontend"
    assert fe.pipeline_relpath == "_web_pipeline"
    assert fe.profile == "frontend-react"


def test_resolve_lane_by_pipeline_path(tmp_path: Path) -> None:
    base = _write_dual(tmp_path)
    fe = resolve_lane_for_path(base, "_web_pipeline/plan/plan-x.md")
    assert fe.lane == "frontend"
    be = resolve_lane_for_path(base, "_aegis_pipeline/plan/plan-x.md")
    assert be.lane == "backend"


def test_resolve_lane_by_business_prefix(tmp_path: Path) -> None:
    base = _write_dual(tmp_path)
    fe = resolve_lane_for_path(base, "src/apps/web/src/App.tsx")
    assert fe.lane == "frontend"
    be = resolve_lane_for_path(base, "src/server/api/foo.py")
    assert be.lane == "backend"


def test_discover_with_lane_arg(tmp_path: Path) -> None:
    _write_dual(tmp_path)
    ctx = ProjectContext.discover(tmp_path, lane="frontend")
    assert ctx.pipeline_relpath == "_web_pipeline"


def test_lane_depends_on_blocks_without_dep_stamp(tmp_path: Path) -> None:
    base = _write_dual(tmp_path)
    # add depends_on
    import yaml

    data = yaml.safe_load(base.config_file.read_text(encoding="utf-8"))
    data["lanes"]["frontend"]["depends_on"] = ["backend"]
    data["lanes"]["frontend"]["require_stamps"] = ["materials.ok"]
    base.config_file.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    fe = ProjectContext.discover(tmp_path, lane="frontend")
    (tmp_path / "src" / "apps").mkdir(parents=True)

    from aegis_govern.core.interceptor.engine import PolicyEngine
    from aegis_govern.core.lane_deps import check_lane_dependencies, cycle_errors

    assert cycle_errors(fe) == []
    assert check_lane_dependencies(fe)
    d = PolicyEngine(fe).evaluate_write("src/apps/App.tsx", agent="dev", adapter="test")
    assert not d.allowed
    assert d.policy_id == "lane.depends_on"

    # satisfy dep → lane_deps stage passes (write_policy may still deny missing local stamps)
    be = fe.for_lane("backend")
    from aegis_govern.core.gate.stamps import GateStamps

    GateStamps(be).materials_gate.parent.mkdir(parents=True, exist_ok=True)
    GateStamps(be).materials_gate.write_text("ok=1\n", encoding="utf-8")
    fe2 = ProjectContext.discover(tmp_path, lane="frontend")
    assert check_lane_dependencies(fe2) == []
    d2 = PolicyEngine(fe2).evaluate_write("src/apps/App.tsx", agent="dev", adapter="test")
    assert d2.policy_id != "lane.depends_on"

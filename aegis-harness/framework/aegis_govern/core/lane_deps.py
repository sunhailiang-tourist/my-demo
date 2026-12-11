"""跨 Lane 依赖图 — 只读 stamp，不改垂直链语义。

作用：lanes.<name>.depends_on 要求依赖 lane 已具备指定 stamp，否则 DENY。
业务关联：fullstack 双轨一致性 · RT 交叉 deny · P1/#9。
上游：ProjectContext._lanes_cfg · GateStamps
下游：interceptor.stages · redteam · commit-check（可选）
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.project import ProjectContext

DEFAULT_REQUIRE = ("materials.ok",)

STAMP_ATTR = {
    "materials.ok": "materials_gate",
    "plan.ok": "plan_gate",
    "test.ok": "test_gate",
    "code.ok": "code_gate",
}


@dataclass
class LaneDepError:
    lane: str
    dep: str
    missing: list[str] = field(default_factory=list)

    def message(self) -> str:
        miss = ",".join(self.missing) or "?"
        return f"lane {self.lane!r} depends on {self.dep!r} missing stamps: {miss}"


def _lane_cfg(ctx: ProjectContext, lane: str) -> dict[str, Any]:
    raw = getattr(ctx, "_lanes_cfg", {}) or {}
    cfg = raw.get(lane) or {}
    return cfg if isinstance(cfg, dict) else {}


def depends_on_names(ctx: ProjectContext, lane: str | None = None) -> list[str]:
    """返回依赖 lane 名列表（不含 require 细节）。"""
    name = lane or ctx.lane
    cfg = _lane_cfg(ctx, name)
    deps = cfg.get("depends_on") or []
    out: list[str] = []
    for item in deps:
        if isinstance(item, str):
            out.append(item)
        elif isinstance(item, dict) and item.get("lane"):
            out.append(str(item["lane"]))
    return out


def require_stamps_for_dep(ctx: ProjectContext, lane: str, dep: str) -> tuple[str, ...]:
    cfg = _lane_cfg(ctx, lane)
    deps = cfg.get("depends_on") or []
    for item in deps:
        if isinstance(item, str) and item == dep:
            req = cfg.get("require_stamps") or list(DEFAULT_REQUIRE)
            return tuple(str(x) for x in req)
        if isinstance(item, dict) and str(item.get("lane")) == dep:
            req = item.get("require") or item.get("require_stamps") or cfg.get("require_stamps")
            if req:
                return tuple(str(x) for x in req)
            return DEFAULT_REQUIRE
    return DEFAULT_REQUIRE


def cycle_errors(ctx: ProjectContext) -> list[str]:
    """检测 depends_on 环。"""
    lanes = ctx.list_lanes()
    if not lanes or lanes == ["default"]:
        return []
    graph = {n: depends_on_names(ctx, n) for n in lanes}
    visiting: set[str] = set()
    done: set[str] = set()
    errs: list[str] = []

    def dfs(n: str, stack: list[str]) -> None:
        if n in done:
            return
        if n in visiting:
            errs.append("cycle: " + " → ".join(stack + [n]))
            return
        visiting.add(n)
        for d in graph.get(n) or []:
            if d not in graph:
                errs.append(f"unknown depends_on lane {d!r} from {n!r}")
                continue
            dfs(d, stack + [n])
        visiting.discard(n)
        done.add(n)

    for n in lanes:
        dfs(n, [])
    return errs


def check_lane_dependencies(
    ctx: ProjectContext,
    *,
    lane: str | None = None,
) -> list[LaneDepError]:
    """当前 lane 的 depends_on 是否满足（缺 stamp → error）。"""
    name = lane or ctx.lane
    if not name or name == "default":
        return []
    errs: list[LaneDepError] = []
    for dep in depends_on_names(ctx, name):
        try:
            dep_ctx = ctx.for_lane(dep)
        except Exception:  # noqa: BLE001
            errs.append(LaneDepError(lane=name, dep=dep, missing=["<lane-missing>"]))
            continue
        stamps = GateStamps(dep_ctx)
        missing: list[str] = []
        for stamp_name in require_stamps_for_dep(ctx, name, dep):
            attr = STAMP_ATTR.get(stamp_name)
            if not attr:
                missing.append(f"{stamp_name}?<unknown>")
                continue
            path = getattr(stamps, attr)
            if not path.is_file():
                missing.append(stamp_name)
        if missing:
            errs.append(LaneDepError(lane=name, dep=dep, missing=missing))
    return errs


def lane_dependency_deny_reason(ctx: ProjectContext) -> str | None:
    """供 PolicyEngine 使用的首条人话原因。"""
    cyc = cycle_errors(ctx)
    if cyc:
        return "lane depends_on 图非法: " + cyc[0]
    errs = check_lane_dependencies(ctx)
    if not errs:
        return None
    return errs[0].message()

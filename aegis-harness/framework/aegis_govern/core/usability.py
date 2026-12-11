"""可用性收尾门禁 — 拦截到达率硬化（非新机制表）。

作用：gate pr/delivery 在 enforce 时强制 hooks / independence / runtime 证明。
业务关联：控制力收尾 C1/C2/C3 · FEATURE-FREEZE 允许的 Pack/接线收紧。
上游：managed-hooks · independence · runtime.port
下游：gate pr · gate delivery · doctor
"""

from __future__ import annotations

from typing import Any

import yaml

from aegis_govern.core.project import ProjectContext


def enforcement_errors(
    ctx: ProjectContext,
    *,
    stage: str = "pr",
) -> list[str]:
    """stage: pr | delivery。pr 侧重 hook 不可缺；delivery 叠加 independence/runtime。"""
    errs: list[str] = []
    cli = ctx.cli_name

    from aegis_govern.core.hook.managed import check_managed_hooks

    mh = check_managed_hooks(ctx)
    if mh.enforced and not mh.ok:
        detail = "; ".join(mh.missing + mh.hash_mismatch) or "hooks incomplete"
        errs.append(
            f"managed_hooks.enforce: {detail} — 修复后 {cli} doctor · {cli} hooks"
        )

    if stage == "delivery":
        from aegis_govern.core.independence import (
            check_independence,
            load_independence_policy,
        )

        pol = load_independence_policy(ctx)
        if pol.enforce:
            rep = check_independence(ctx)
            if not rep.ok:
                errs.append(f"independence.enforce: {rep.reason} — {cli} independence check")
            if pol.require_dsse:
                att = ctx.aegis_dir / "attestations" / "latest-review.dsse.json"
                if not att.is_file():
                    errs.append(
                        "independence.require_dsse: missing attestations/latest-review.dsse.json "
                        f"— {cli} independence attest --reviewer codex"
                    )

        from aegis_govern.core.runtime.port import require_ring_errors

        for e in require_ring_errors(ctx):
            errs.append(e)

    return errs


def usability_status(ctx: ProjectContext) -> dict[str, Any]:
    """doctor / freeze 旁路状态摘要。"""
    from aegis_govern.core.hook.managed import check_managed_hooks
    from aegis_govern.core.independence import load_independence_policy

    mh = check_managed_hooks(ctx)
    pol = load_independence_policy(ctx)
    cfg: dict[str, Any] = {}
    if ctx.config_file.is_file():
        cfg = yaml.safe_load(ctx.config_file.read_text(encoding="utf-8")) or {}
    rt = cfg.get("runtime") if isinstance(cfg, dict) else {}
    if not isinstance(rt, dict):
        rt = {}
    return {
        "hooks_enforced": mh.enforced,
        "hooks_ok": mh.ok,
        "hooks_missing": mh.missing,
        "independence_enforce": pol.enforce,
        "require_ring": bool(rt.get("require_ring")),
        "pr_blockers": enforcement_errors(ctx, stage="pr"),
        "delivery_blockers": enforcement_errors(ctx, stage="delivery"),
    }

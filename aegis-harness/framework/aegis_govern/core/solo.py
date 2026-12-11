"""单人成军 Solo Closure（O1–O7）— 有限封顶包，非新 G/H 机制表。

作用：默认打满拦截 · 一人态势舱 · solo Pack 语义左移 · 三宿主到达 · deny→next 提示。
业务关联：ONE-PERSON-LOOP · docs/SOLO-CLOSURE.md · Feature Freeze 允许的 Pack/接线。
上游：ProjectContext · GateStamps · managed-hooks · PDR · instinct · behaviour
下游：init --mode solo · doctor · aegisctl solo · gate step/delivery · loop.next
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from aegis_govern.core.project import ProjectContext

SOLO_MODE = "solo"
SOLO_PACK_ID = "solo"


@dataclass
class SoloConfig:
    enabled: bool = False
    hard: bool = False
    require_pre_commit: bool = True
    require_behaviour_on_step: bool = True
    require_behaviour_on_delivery: bool = True
    require_nonempty_behaviour: bool = False
    inject_instinct_tips: bool = True

    @classmethod
    def from_ctx(cls, ctx: ProjectContext) -> SoloConfig:
        data = _load_config(ctx)
        mode = str(data.get("mode") or "").strip().lower()
        solo = data.get("solo") if isinstance(data.get("solo"), dict) else {}
        pack = str(data.get("pack") or "").strip().lower()
        enabled = (
            mode in (SOLO_MODE, "hard-solo", "hard_solo")
            or pack == SOLO_PACK_ID
            or bool(solo.get("enabled"))
        )
        hard = bool(solo.get("hard")) or mode in ("hard-solo", "hard_solo")
        if not enabled:
            return cls(enabled=False)
        return cls(
            enabled=True,
            hard=hard,
            require_pre_commit=bool(solo.get("require_pre_commit", True)),
            require_behaviour_on_step=bool(solo.get("require_behaviour_on_step", True)),
            require_behaviour_on_delivery=bool(
                solo.get("require_behaviour_on_delivery", True)
            ),
            require_nonempty_behaviour=bool(
                solo.get("require_nonempty_behaviour", hard)
            ),
            inject_instinct_tips=bool(solo.get("inject_instinct_tips", True)),
        )


def _load_config(ctx: ProjectContext) -> dict[str, Any]:
    if not ctx.config_file.is_file():
        return {}
    data = yaml.safe_load(ctx.config_file.read_text(encoding="utf-8")) or {}
    return data if isinstance(data, dict) else {}


def is_solo(ctx: ProjectContext) -> bool:
    return SoloConfig.from_ctx(ctx).enabled


def apply_solo_mode(ctx: ProjectContext, *, hard: bool = False) -> None:
    """O1：写入 solo 模式 + 应用 solo Pack 默认 + 自动落盘 pre-commit。"""
    from aegis_govern.core.ceremony import set_tier
    from aegis_govern.config.packs import apply_pack
    from aegis_govern.core.reach import ensure_radius_template, load_radius, save_radius

    apply_pack(ctx, SOLO_PACK_ID)
    # solo 默认 hotfix（低仪式）；hard-solo 升 standard
    set_tier(ctx, "standard" if hard else "hotfix")
    data = _load_config(ctx)
    data["mode"] = "hard-solo" if hard else SOLO_MODE
    prev = data.get("solo") if isinstance(data.get("solo"), dict) else {}
    solo = {
        "enabled": True,
        "require_pre_commit": True,
        "require_behaviour_on_step": True,
        "require_behaviour_on_delivery": True,
        "inject_instinct_tips": True,
        **{k: v for k, v in prev.items() if k not in ("hard", "require_nonempty_behaviour")},
        "hard": hard,
        "require_nonempty_behaviour": hard or bool(prev.get("require_nonempty_behaviour")),
    }
    data["solo"] = solo
    if hard:
        data["reach"] = {**(data.get("reach") or {}), "radius_enforce": True}
        rt = data.get("runtime") if isinstance(data.get("runtime"), dict) else {}
        rt = {
            **rt,
            "require_sandbox": True,
            "missing_sandbox": "deny",
            "require_ring": True,
            "min_ring": int(rt.get("min_ring") or 2),
        }
        data["runtime"] = rt
    else:
        data["reach"] = {**(data.get("reach") or {}), "radius_enforce": False}
    ctx.aegis_dir.mkdir(parents=True, exist_ok=True)
    ctx.config_file.write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )
    _install_pre_commit_config(ctx)
    from aegis_govern.core.hook.host_sync import install_pre_commit_hooks, sync_all_hosts

    sync_all_hosts(ctx)
    install_pre_commit_hooks(ctx, skip_if_no_binary=True)
    ensure_radius_template(ctx)
    if hard:
        cfg = load_radius(ctx)
        cfg.enforce = True
        save_radius(ctx, cfg)


def _install_pre_commit_config(ctx: ProjectContext) -> None:
    """O1：solo 默认把 pre-commit 拷到仓库根（不覆盖已有自定义时可合并 tip）。"""
    from aegis_govern.core.project import FRAMEWORK_ROOT, PACKAGE_ROOT

    src = FRAMEWORK_ROOT / "templates" / "git" / "pre-commit-config.solo.yaml"
    if not src.is_file():
        src = FRAMEWORK_ROOT / "templates" / "git" / "pre-commit-config.yaml"
    dst = ctx.root / ".pre-commit-config.yaml"
    if src.is_file():
        if not dst.is_file():
            dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
        tip = ctx.aegis_dir / "git" / "INSTALL-PRE-COMMIT.txt"
        tip.parent.mkdir(parents=True, exist_ok=True)
        tip.write_text(
            "Solo mode: .pre-commit-config.yaml installed at repo root.\n"
            "Run once:\n"
            "  pip install pre-commit\n"
            "  pre-commit install && pre-commit install --hook-type pre-push\n"
            "Commit gate: pre-commit runs aegisctl commit-check.\n",
            encoding="utf-8",
        )


def _ensure_host_hooks(ctx: ProjectContext) -> None:
    """确保 Cursor/Claude protect-paths 在宿主可见路径。"""
    import shutil

    from aegis_govern.core.project import FRAMEWORK_ROOT, PACKAGE_ROOT

    pairs = [
        (
            FRAMEWORK_ROOT / "templates" / "cursor" / "hooks" / "protect-paths.py",
            ctx.root / ".cursor" / "hooks" / "protect-paths.py",
        ),
        (
            FRAMEWORK_ROOT / "templates" / "claude" / "hooks" / "protect-paths.py",
            ctx.root / ".claude" / "hooks" / "protect-paths.py",
        ),
        (
            FRAMEWORK_ROOT / "templates" / "codex" / "aegis_write_gate.py",
            ctx.root / ".aegis" / "codex" / "aegis_write_gate.py",
        ),
    ]
    for src, dst in pairs:
        if not src.is_file():
            continue
        try:
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.is_file():
                shutil.copy2(src, dst)
        except OSError:
            pass


def execution_host_hook_ready(ctx: ProjectContext) -> bool:
    """至少一个执行宿主 hook 就绪（Cursor / Claude / Codex）。"""
    candidates = (
        ctx.root / ".cursor" / "hooks" / "protect-paths.py",
        ctx.aegis_dir / "cursor" / "hooks" / "protect-paths.py",
        ctx.root / ".claude" / "hooks" / "protect-paths.py",
        ctx.aegis_dir / "claude" / "hooks" / "protect-paths.py",
        ctx.aegis_dir / "codex" / "aegis_write_gate.py",
    )
    return any(p.is_file() for p in candidates)


def solo_doctor_errors(ctx: ProjectContext) -> list[str]:
    """O1：solo 下缺 hook / pre-commit / enforce → ERR（非 WARN）。"""
    cfg = SoloConfig.from_ctx(ctx)
    if not cfg.enabled:
        return []
    errs: list[str] = []
    cli = ctx.cli_name
    if not execution_host_hook_ready(ctx):
        errs.append(
            f"solo: missing execution host hook (Cursor / Claude / Codex) — "
            f"`{cli} cursor sync` or `{cli} init --mode solo`"
        )
    from aegis_govern.core.hook.host_sync import (
        cursor_hook_at_host,
        mcp_config_at_host,
        pre_commit_hooks_installed,
    )

    if not cursor_hook_at_host(ctx):
        errs.append(f"solo: protect-paths hook missing — `{cli} cursor sync`")
    if not mcp_config_at_host(ctx):
        errs.append(f"solo: mcp.json missing — `{cli} cursor sync`")
    if cfg.require_pre_commit and not (ctx.root / ".git").is_dir():
        errs.append(
            "solo: missing .git — run without `--no-git`, or `git init` then "
            "`pre-commit install` (commit hard-gate needs a git repo)"
        )
    elif cfg.require_pre_commit and (ctx.root / ".git").is_dir():
        if not pre_commit_hooks_installed(ctx):
            errs.append(
                "solo: pre-commit hooks not installed — "
                "pip install pre-commit && pre-commit install"
            )
    if cfg.require_pre_commit and not (ctx.root / ".pre-commit-config.yaml").is_file():
        errs.append(
            "solo: missing .pre-commit-config.yaml — commit must be hard-gated "
            f"(re-run `{cli} init --mode solo` or copy from .aegis/git/)"
        )
    from aegis_govern.core.hook.managed import check_managed_hooks

    mh = check_managed_hooks(ctx)
    if not mh.enforced:
        errs.append(
            "solo: managed_hooks.enforce must be true — "
            f"`{cli} pack apply solo` or init --mode solo"
        )
    elif not mh.ok:
        detail = "; ".join(mh.missing + mh.hash_mismatch) or "incomplete"
        errs.append(f"solo: managed hooks not ok: {detail}")
    return errs


def solo_gate_errors(ctx: ProjectContext, *, stage: str) -> list[str]:
    """O3：solo Pack 下 step/delivery 绑 behaviour（regression 已由 gate 本体负责）。"""
    cfg = SoloConfig.from_ctx(ctx)
    if not cfg.enabled:
        return []
    need = (
        cfg.require_behaviour_on_step
        if stage == "step"
        else cfg.require_behaviour_on_delivery
        if stage == "delivery"
        else False
    )
    if not need:
        return []
    from aegis_govern.core.behaviour import check_behaviour, ensure_behaviour_readme

    ensure_behaviour_readme(ctx)
    rep = check_behaviour(ctx)
    if cfg.require_nonempty_behaviour:
        from aegis_govern.core.behaviour import fixtures_dir

        expected = list(fixtures_dir(ctx).glob("*.expected.json"))
        if not expected:
            return [
                f"solo.behaviour({stage}): hard-solo 要求非空 approved fixtures — "
                f"添加 .aegis/fixtures/approved/*.expected.json 后 "
                f"{ctx.cli_name} behaviour manifest"
            ]
    if not rep.ok:
        bad = [c for c in rep.checks if not c.ok]
        detail = "; ".join(f"{c.name}: {c.detail}" for c in bad[:5]) or "behaviour failed"
        return [
            f"solo.behaviour({stage}): {detail} — "
            f"{ctx.cli_name} behaviour check · approve fixtures under .aegis/fixtures/approved/"
        ]
    return []


def recent_deny_tips(ctx: ProjectContext, *, limit: int = 3) -> list[str]:
    """O5：最近 PDR deny → 给 next/solo 的提示。"""
    tips: list[str] = []
    try:
        from aegis_govern.core.interceptor.pdr import PDRStore

        for p in PDRStore(ctx).latest(40):
            if p.verdict != "deny":
                continue
            tips.append(f"deny {p.policy_id}: {p.reason}"[:120])
            if len(tips) >= limit:
                break
    except Exception:  # noqa: BLE001
        return tips
    # merge instinct latest if present
    latest = ctx.aegis_dir / "instincts" / "latest.yaml"
    if latest.is_file():
        try:
            data = yaml.safe_load(latest.read_text(encoding="utf-8")) or {}
            for inst in (data.get("instincts") or [])[:2]:
                if isinstance(inst, dict) and inst.get("guide_draft"):
                    tips.append(f"instinct: {inst['guide_draft']}"[:120])
        except Exception:  # noqa: BLE001
            pass
    return tips[: limit + 2]


def _git_dirty_groups(ctx: ProjectContext) -> list[str]:
    """O2：未提交文件按顶层目录粗分组（不做多仓 OS）。"""
    try:
        r = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=ctx.root,
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ["(git unavailable)"]
    if r.returncode != 0:
        return ["(not a git repo or git error)"]
    groups: dict[str, int] = {}
    for line in (r.stdout or "").splitlines():
        if len(line) < 4:
            continue
        path = line[3:].strip()
        if " -> " in path:
            path = path.split(" -> ", 1)[-1]
        top = path.split("/", 1)[0] if path else "?"
        groups[top] = groups.get(top, 0) + 1
    if not groups:
        return ["(clean)"]
    return [f"{k}: {n} files" for k, n in sorted(groups.items(), key=lambda x: -x[1])]


@dataclass
class SoloCockpit:
    lines: list[str] = field(default_factory=list)

    def text(self) -> str:
        return "\n".join(self.lines)


def format_solo_cockpit(ctx: ProjectContext) -> SoloCockpit:
    """O2：一人态势舱。"""
    from aegis_govern.core.flow_view import flow_ascii, guides_sensors_summary
    from aegis_govern.core.gate.stamps import GateStamps
    from aegis_govern.core.loop import compute_next, format_next

    stamps = GateStamps(ctx)
    st = stamps.stamp_status()
    state = stamps.read_workflow_state()
    nxt = compute_next(ctx)
    guides, sensors, score = guides_sensors_summary(ctx)
    lines = [
        "Aegis SOLO cockpit — 单人成军态势",
        f"  mode:   {'solo' if is_solo(ctx) else 'standard'}",
        f"  phase:  {state.get('phase') or '—'}",
        f"  step:   {state.get('step') or '—'}",
        f"  agent:  {state.get('agent') or '—'}  (solo 写路径可自动推断角色)",
        f"  stamps: m={st['materials']} p={st['plan']} t={st['test']} c={st['code']}",
        "",
        "— flow —",
        *[f"  {ln}" for ln in flow_ascii(ctx).splitlines()],
        "",
        f"— guides / sensors (coherence={score:.2f}) —",
        "  guides:",
        *([f"    · {g}" for g in guides[:6]] if guides else ["    · (none)"]),
        "  sensors:",
        *([f"    · {s}" for s in sensors[:6]] if sensors else ["    · (none)"]),
        "",
        "— next —",
        *["  " + ln if ln else "" for ln in format_next(ctx, nxt).splitlines()[6:]],
        "",
        "— Cursor / 终端 —",
        f"  在 Cursor 输入口令: 「{nxt.human}」",
        f"  Agent 提示: {nxt.agent}",
        f"  终端执行: {nxt.command}",
        "",
        "— dirty (grouped) —",
        *[f"  {g}" for g in _git_dirty_groups(ctx)],
        "",
        "— recent denies / PDR —",
    ]
    tips = recent_deny_tips(ctx)
    if tips:
        lines.extend(f"  ! {t}" for t in tips)
    else:
        lines.append("  (none)")
    # Decision BOM 摘要（最近一条）
    try:
        from aegis_govern.core.interceptor.pdr import PDRStore
        from aegis_govern.core.pipeline.decision_bom import build_decision_bom

        latest = PDRStore(ctx).latest(1)
        if latest:
            bom = build_decision_bom(ctx, latest[0].id)
            lines.extend(
                [
                    "",
                    "— last decision BOM —",
                    f"  id={bom.decision_id} completeness={bom.completeness_score:.2f}",
                    f"  gaps={', '.join(bom.gaps[:3]) or '—'}",
                    f"  tip: {ctx.cli_name} audit bom --id {latest[0].id}",
                ]
            )
    except Exception:  # noqa: BLE001
        pass
    lines.extend(
        [
            "",
            f"  drive: {ctx.cli_name} solo · {ctx.cli_name} next · {ctx.cli_name} go · {ctx.cli_name} check",
            f"  fail:  {ctx.cli_name} trajectory export --denies-only · {ctx.cli_name} instinct",
            f"  tip: {ctx.cli_name} doctor · {ctx.cli_name} drive · framework/docs/QUICKSTART.md",
        ]
    )
    return SoloCockpit(lines=lines)


def enrich_next_with_instincts(ctx: ProjectContext, text: str) -> str:
    """O5：把 deny/instinct 提示附到 next 输出。"""
    cfg = SoloConfig.from_ctx(ctx)
    if cfg.enabled and not cfg.inject_instinct_tips:
        return text
    tips = recent_deny_tips(ctx, limit=2)
    if not tips:
        return text
    extra = ["", "  instincts / recent denies:"]
    extra.extend(f"    - {t}" for t in tips)
    return text + "\n".join(extra) + "\n"

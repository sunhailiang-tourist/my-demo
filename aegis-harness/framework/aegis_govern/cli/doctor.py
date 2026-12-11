"""aegisctl doctor — 自检。

作用：doctor 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

from aegis_govern.core.ceremony import load_tier
from aegis_govern.core.conformance.eval import run_all, summary_line
from aegis_govern.core.halt import read_halt
from aegis_govern.core.loop import compute_next, format_next
from aegis_govern.core.project import ProjectContext


def _fix_hint(msg: str, ctx: ProjectContext) -> str:
    """给 ERR/WARN 附带可复制修复命令。"""
    cli = ctx.cli_name
    lower = msg.lower()
    if "init" in lower or "config" in lower:
        return f"{msg}  →  修复: {cli} init --profile minimal ."
    if "protect-paths" in lower or "hook" in lower:
        return (
            f"{msg}  →  修复: {cli} init --mode solo .  "
            "# 或链接 .aegis/cursor/hooks → .cursor/hooks/"
        )
    if "profile" in lower:
        return f"{msg}  →  修复: 检查 .aegis/config.yaml profile 字段"
    if "halt" in lower:
        return f"{msg}  →  修复: {cli} resume --token <token>"
    if "managed-hooks" in lower:
        return f"{msg}  →  修复: 对齐 .aegis/managed-hooks.yaml 与实际 hook 哈希"
    if "hosting" in lower or "dual" in lower:
        return f"{msg}  →  修复: {cli} setup --profile fullstack"
    return f"{msg}  →  修复: {cli} next · {cli} solo"


def doctor(ctx: ProjectContext, *, skip_conformance: bool = False) -> int:
    errors: list[str] = []
    warnings: list[str] = []

    if not ctx.config_file.is_file():
        errors.append(f"缺少 {ctx.config_file.relative_to(ctx.root)} — 运行 aegisctl init")
    if not ctx.state_file.is_file():
        warnings.append(f"缺少 {ctx.pipeline_relpath}/workflow_state.md")
    if not ctx.gates_dir.is_dir():
        warnings.append(f"缺少 {ctx.pipeline_relpath}/.gates/（首次 gate 会自动创建）")

    hook = ctx.root / ".cursor" / "hooks" / "protect-paths.py"
    aegis_hook = ctx.aegis_dir / "cursor" / "hooks" / "protect-paths.py"
    if not hook.is_file() and not aegis_hook.is_file():
        warnings.append("缺少 protect-paths hook — 运行 init 或从 .aegis/cursor/ 链接到 .cursor/hooks/")
    elif not hook.is_file() and aegis_hook.is_file():
        warnings.append("Hook 在 .aegis/cursor/hooks/ — 请链接到 .cursor/hooks/ 以启用 Cursor 机械门禁")

    rules = (
        list((ctx.root / ".cursor" / "rules").glob("*.mdc"))
        if (ctx.root / ".cursor" / "rules").is_dir()
        else []
    )
    if not rules:
        warnings.append("缺少 .cursor/rules/ Agent 规则")

    if not ctx.profile_dir().is_dir():
        errors.append(f"Profile 不存在：{ctx.profile}")

    halt = read_halt(ctx)
    if halt and halt.active:
        warnings.append(f"halt ACTIVE — {halt.reason}（{ctx.cli_name} resume --token …）")

    from aegis_govern.core.hook.managed import check_managed_hooks, ensure_managed_hooks_template

    ensure_managed_hooks_template(ctx)
    mh = check_managed_hooks(ctx)
    if mh.missing or mh.hash_mismatch:
        msg = "managed-hooks: " + "; ".join(mh.missing + mh.hash_mismatch)
        if mh.enforced:
            errors.append(msg)
        else:
            warnings.append(msg + "（enforce=false）")

    from aegis_govern.core.usability import usability_status

    ust = usability_status(ctx)
    if ust["pr_blockers"]:
        for b in ust["pr_blockers"]:
            errors.append(f"usability/pr: {b}")
    elif ust["delivery_blockers"]:
        for b in ust["delivery_blockers"]:
            warnings.append(f"usability/delivery: {b}")

    claude_hook = ctx.root / ".claude" / "hooks" / "protect-paths.py"
    if not claude_hook.is_file():
        warnings.append(
            "缺少 .claude/hooks/protect-paths.py — Claude Code 请合并 templates/claude/settings.hooks.json"
        )

    from aegis_govern.core.solo import is_solo, solo_doctor_errors

    for e in solo_doctor_errors(ctx):
        errors.append(e)

    from aegis_govern.core.hosting import hosting_doctor_errors, hosting_status

    for e in hosting_doctor_errors(ctx):
        errors.append(e)
    hstat = hosting_status(ctx)

    from aegis_govern.core.conformance.redteam import index_consistency_errors
    from aegis_govern.core.host_contract import (
        check_host_contract,
        multi_host_consistency_errors,
        write_host_contract,
    )
    from aegis_govern.core.freeze import kernel_layout_errors

    write_host_contract(ctx)
    for e in index_consistency_errors():
        warnings.append(f"redteam-index: {e}")
    for e in kernel_layout_errors():
        errors.append(f"freeze: {e}")
    host = check_host_contract(ctx)
    if not host.ok:
        warnings.append(
            "host-contract: "
            + ("; ".join(host.errors + host.missing_required[:3]) or "incomplete")
        )
    for e in multi_host_consistency_errors(ctx):
        warnings.append(e)

    print("Aegis doctor")
    print(f"  root:    {ctx.root}")
    print(f"  profile: {ctx.profile}")
    print(f"  tier:    {load_tier(ctx).value}")
    print(f"  mode:    {'solo' if is_solo(ctx) else 'standard'}")
    print(f"  lane:    {ctx.lane}")
    if hstat.get("hosting_enabled"):
        print(
            f"  hosting: ready={hstat['ready']} dual={hstat['dual_lane']} "
            f"stacks={list((hstat.get('stacks_installed') or {}).keys())}"
        )
    print(f"  hooks:   enforce={ust['hooks_enforced']} ok={ust['hooks_ok']}")
    print("  drive:   solo · next · go · check  # 日常四动词")
    try:
        nxt = compute_next(ctx)
        print(f"  next:    [{nxt.stage}] 口令「{nxt.human}」→ {nxt.command}")
    except Exception:  # noqa: BLE001
        print(
            f"  next:    {ctx.cli_name} "
            f"{'solo' if is_solo(ctx) else 'next'}"
        )

    if warnings:
        print("— WARNINGS —")
        for w in warnings:
            print(f"  WARN: {_fix_hint(w, ctx)}")
        print("")

    if errors:
        print("— BLOCKERS —")
        for e in errors:
            print(f"  BLOCKER: {_fix_hint(e, ctx)}")
        return 1

    if not skip_conformance:
        results = run_all()
        failed = [r for r in results if not r.ok]
        if failed:
            print(f"  ERR:  {summary_line(results)}")
            for r in failed:
                print(f"        {r.id}: {r.detail}")
            return 1
        print(f"  OK:   {summary_line(results)}")

    print("\nDoctor OK")
    print("--- next (copy) ---")
    print(format_next(ctx))
    return 0

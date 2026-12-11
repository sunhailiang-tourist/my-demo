"""aegisctl init — 脚手架生成。

作用：init_cmd 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import shutil
from pathlib import Path

import yaml

from aegis_govern.core.project import FRAMEWORK_ROOT, PACKAGE_ROOT, ProjectContext

TEMPLATES = FRAMEWORK_ROOT / "templates"


def _copy_tree(src: Path, dst: Path) -> None:
    if not src.is_dir():
        return
    for item in src.rglob("*"):
        rel = item.relative_to(src)
        target = dst / rel
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)


def _apply_profile_init(ctx: ProjectContext, profile: str) -> None:
    profile_yaml = FRAMEWORK_ROOT / "profiles" / profile / "profile.yaml"
    if not profile_yaml.is_file():
        return
    data = yaml.safe_load(profile_yaml.read_text(encoding="utf-8")) or {}
    init_cfg = data.get("init") or {}
    if init_cfg.get("pipeline_dir"):
        ctx.pipeline_relpath = str(init_cfg["pipeline_dir"])
    if init_cfg.get("contracts_dir"):
        ctx.contracts_dir = str(init_cfg["contracts_dir"])
    ctx.profile = profile
    ctx.write_config()


def init_project(
    root: Path,
    *,
    profile: str = "minimal",
    ceremony_tier: str = "standard",
    mode: str | None = None,
    skip_pre_commit: bool = False,
    skip_daemon: bool = False,
) -> ProjectContext:
    root = root.resolve()
    ctx = ProjectContext(root=root, profile=profile)
    _apply_profile_init(ctx, profile)

    # ceremony_tier 写入 config（在 write_config 之后再设，避免被覆盖）
    from aegis_govern.core.ceremony import set_tier

    pipeline = ctx.pipeline_dir
    pipeline.mkdir(parents=True, exist_ok=True)
    (pipeline / ".gates").mkdir(exist_ok=True)

    wf = TEMPLATES / "pipeline" / "workflow_state.md"
    if wf.is_file() and not ctx.state_file.is_file():
        ctx.state_file.write_text(wf.read_text(encoding="utf-8"), encoding="utf-8")

    arch = TEMPLATES / "aegis" / "architecture.lock.yaml"
    arch_dst = ctx.aegis_dir / "architecture.lock.yaml"
    if arch.is_file() and not arch_dst.is_file():
        arch_dst.parent.mkdir(parents=True, exist_ok=True)
        arch_dst.write_text(arch.read_text(encoding="utf-8"), encoding="utf-8")

    cursor_src = TEMPLATES / "cursor"
    aegis_cursor = ctx.aegis_dir / "cursor"
    _copy_tree(cursor_src, aegis_cursor)

    cursor_dst = root / ".cursor"
    try:
        _copy_tree(cursor_src, cursor_dst)
    except OSError:
        pass  # 沙箱/权限受限时仍可用 .aegis/cursor/

    claude_src = TEMPLATES / "claude"
    if claude_src.is_dir():
        _copy_tree(claude_src, ctx.aegis_dir / "claude")
        try:
            _copy_tree(claude_src, root / ".claude")
        except OSError:
            pass

    profile_src = FRAMEWORK_ROOT / "profiles" / profile
    profile_dst = ctx.aegis_dir / "profiles" / profile
    _copy_tree(profile_src, profile_dst)

    skills_src = FRAMEWORK_ROOT / "skills"
    if skills_src.is_dir():
        _copy_tree(skills_src, ctx.aegis_dir / "skills")

    # 确保 config 存在后再写 tier
    if not ctx.config_file.is_file():
        ctx.write_config()
    set_tier(ctx, ceremony_tier)

    # 种子 approval_fatigue（profile 声明优先；config 可覆盖）——标准档一等公民
    try:
        data = yaml.safe_load(ctx.config_file.read_text(encoding="utf-8")) or {}
        if "approval_fatigue" not in data and "fatigue" not in data:
            data["approval_fatigue"] = {
                "auto_low_risk": True,
                "hitl_high_risk": ceremony_tier == "regulated",
            }
            ctx.config_file.write_text(
                yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
                encoding="utf-8",
            )
    except OSError:
        pass

    from aegis_govern.core.hook.managed import ensure_managed_hooks_template

    ensure_managed_hooks_template(ctx)
    from aegis_govern.core.independence import ensure_independence_template
    from aegis_govern.core.operating_model import ensure_operating_model
    from aegis_govern.core.behaviour import ensure_behaviour_readme

    ensure_independence_template(ctx)
    ensure_operating_model(ctx)
    ensure_behaviour_readme(ctx)

    git_src = TEMPLATES / "git"
    if git_src.is_dir():
        git_dst = ctx.aegis_dir / "git"
        _copy_tree(git_src, git_dst)
        # 宿主 scripts/ 可选包装（不强制覆盖已有）
        host_scripts = root / "scripts"
        try:
            host_scripts.mkdir(parents=True, exist_ok=True)
            for name in ("venv_exec.sh", "check_uv_lock.sh"):
                src = git_src / name
                dst = host_scripts / name
                if src.is_file() and not dst.is_file():
                    shutil.copy2(src, dst)
                    try:
                        dst.chmod(dst.stat().st_mode | 0o111)
                    except OSError:
                        pass
            tip = ctx.aegis_dir / "git" / "INSTALL-PRE-COMMIT.txt"
            tip.write_text(
                "Copy to repo root:\n"
                "  cp .aegis/git/pre-commit-config.yaml .pre-commit-config.yaml\n"
                "  # adjust scripts/venv_exec.sh paths if needed\n"
                "  pre-commit install && pre-commit install --hook-type pre-push\n"
                "Or use Solo Closure: aegisctl init --mode solo（自动安装）\n",
                encoding="utf-8",
            )
        except OSError:
            pass

    # Solo Closure O1：默认打满（hooks enforce + pre-commit + solo Pack）
    mode_l = (mode or "").strip().lower()
    if mode_l in ("solo", "hard-solo", "hard_solo"):
        from aegis_govern.core.solo import apply_solo_mode

        apply_solo_mode(ctx, hard=mode_l in ("hard-solo", "hard_solo"))

    # fullstack / hosting：init 时即写入双轨 + 业务布局（栈仍用 setup/scaffold）
    profile_yaml = FRAMEWORK_ROOT / "profiles" / profile / "profile.yaml"
    if profile_yaml.is_file():
        pdata = yaml.safe_load(profile_yaml.read_text(encoding="utf-8")) or {}
        init_cfg = pdata.get("init") or {}
        hosting = pdata.get("hosting") or {}
        if init_cfg.get("enable_lanes") or hosting.get("lanes"):
            from aegis_govern.core.hosting import apply_dual_lanes, ensure_business_layout

            ensure_business_layout(ctx)
            apply_dual_lanes(ctx, profile=profile)
            ctx = ProjectContext.from_root(root)

    from aegis_govern.core.hook.host_sync import install_pre_commit_hooks, sync_all_hosts

    sync_all_hosts(ctx)
    if mode_l in ("solo", "hard-solo", "hard_solo") and not skip_pre_commit:
        install_pre_commit_hooks(ctx, skip_if_no_binary=True)

    import os

    no_daemon = skip_daemon or os.environ.get("AEGIS_NO_DAEMON", "").lower() in (
        "1",
        "true",
        "yes",
    )
    if not no_daemon:
        try:
            from aegis_govern.cli.daemon_cmd import cmd_daemon_start

            cmd_daemon_start(ctx, foreground=False)
        except Exception:  # noqa: BLE001 — daemon 失败不阻断 init
            pass

    return ctx


def init_readiness_errors(ctx: ProjectContext) -> list[str]:
    """init/ready/setup 共用的就绪 blocker 列表。"""
    from aegis_govern.core.solo import execution_host_hook_ready, is_solo, solo_doctor_errors

    if is_solo(ctx):
        return solo_doctor_errors(ctx)
    if not execution_host_hook_ready(ctx):
        return [
            f"missing execution host hook (Cursor / Claude / Codex) — "
            f"`{ctx.cli_name} init --mode solo`"
        ]
    return []


def format_init_readiness(ctx: ProjectContext, errors: list[str]) -> str:
    if not errors:
        return ""
    lines = ["", "— BLOCKERS —"]
    for e in errors:
        lines.append(f"  BLOCKER: {e}")
    lines.append(f"  →  {ctx.cli_name} ready")
    return "\n".join(lines)


def init_message(ctx: ProjectContext) -> str:
    from aegis_govern.core.ceremony import load_tier
    from aegis_govern.core.solo import is_solo

    solo = is_solo(ctx)
    return (
        f"Aegis Harness initialized at {ctx.root}\n"
        f"  profile:  {ctx.profile}\n"
        f"  tier:     {load_tier(ctx).value}\n"
        f"  mode:     {'solo' if solo else 'standard'}\n"
        f"  pipeline: {ctx.pipeline_relpath}/\n"
        f"  config:   .aegis/config.yaml\n"
        f"\nQuickstart: framework/docs/QUICKSTART.md\n"
        f"Next: {ctx.cli_name} ready && {ctx.cli_name} {'solo' if solo else 'next'}\n"
        f"Commit: {ctx.cli_name} commit-check\n"
        f"MCP: Reload Cursor MCP after first init (Settings → MCP)"
        + (
            "\nPre-commit: auto-install when git + pre-commit in PATH"
            if solo
            else f"\nPre-commit tip: .aegis/git/INSTALL-PRE-COMMIT.txt"
        )
    )

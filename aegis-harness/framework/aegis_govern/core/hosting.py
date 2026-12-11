"""自动托管 coding — 布局 · 双轨 lanes · 官方栈 · setup 闭环。

作用：把脚手架落入 src/server|apps，并写入 lanes，使 hooks 按路径绑定 stamp。
业务关联：一人成军接入 · fullstack Profile · Console/setup CLI。
上游：aegisctl setup/scaffold/console · init。
下游：ProjectContext.lanes · protect-paths · 业务目录。
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from aegis_govern.core.project import FRAMEWORK_ROOT, ProjectContext

LAYOUT_README: dict[str, str] = {
    "src/server": (
        "# `src/server/` — 服务端\n\n"
        "**是什么**：后端业务实现。\n\n"
        "**托管**：backend lane · `_aegis_pipeline` stamp。\n\n"
        "安装栈：`aegisctl scaffold --stack fastapi`\n"
    ),
    "src/apps": (
        "# `src/apps/` — 客户端\n\n"
        "**是什么**：前端/客户端应用。\n\n"
        "**托管**：frontend lane · `_web_pipeline` stamp。\n\n"
        "安装栈：`aegisctl scaffold --stack react-ts`\n"
    ),
    "src/tests": (
        "# `src/tests/` — 验收测试\n\n"
        "**是什么**：业务验收（pytest / 前端测试入口）。\n\n"
        "**托管**：test_prefixes；Test Agent 可写，Dev 勿偷改断言意图。\n"
    ),
}


@dataclass(frozen=True)
class StackInfo:
    """官方栈登记。"""

    id: str
    label: str
    target: str
    lane: str
    summary: str
    conflicts: tuple[str, ...] = ()


@dataclass
class SetupReport:
    """setup / scaffold 结果摘要。"""

    root: Path
    profile: str
    mode: str
    layout_created: list[str] = field(default_factory=list)
    stacks_installed: list[str] = field(default_factory=list)
    lanes: list[str] = field(default_factory=list)
    mcp_enabled: bool = False
    messages: list[str] = field(default_factory=list)


def stacks_root() -> Path:
    """官方栈根目录。"""
    return FRAMEWORK_ROOT / "stacks"


def load_stack_manifest() -> dict[str, Any]:
    """读取 stacks/manifest.yaml。"""
    path = stacks_root() / "manifest.yaml"
    if not path.is_file():
        return {"stacks": {}}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {"stacks": {}}


def list_stacks() -> list[StackInfo]:
    """列出可安装官方栈。"""
    raw = load_stack_manifest().get("stacks") or {}
    out: list[StackInfo] = []
    for sid, meta in raw.items():
        if not isinstance(meta, dict):
            continue
        out.append(
            StackInfo(
                id=str(meta.get("id") or sid),
                label=str(meta.get("label") or sid),
                target=str(meta.get("target") or ""),
                lane=str(meta.get("lane") or ""),
                summary=str(meta.get("summary") or ""),
                conflicts=tuple(meta.get("conflicts") or ()),
            )
        )
    return out


def get_stack(stack_id: str) -> StackInfo | None:
    for s in list_stacks():
        if s.id == stack_id:
            return s
    return None


def _profile_hosting(profile: str) -> dict[str, Any]:
    py = FRAMEWORK_ROOT / "profiles" / profile / "profile.yaml"
    if not py.is_file():
        return {}
    data = yaml.safe_load(py.read_text(encoding="utf-8")) or {}
    return dict(data.get("hosting") or {})


def ensure_business_layout(ctx: ProjectContext) -> list[str]:
    """确保 src/server · src/apps · src/tests 存在且有 README。"""
    hosting = _profile_hosting(ctx.profile)
    dirs = list(hosting.get("layout") or LAYOUT_README.keys())
    created: list[str] = []
    for rel in dirs:
        rel = str(rel).rstrip("/")
        target = ctx.root / rel
        readme = target / "README.md"
        target.mkdir(parents=True, exist_ok=True)
        if not readme.is_file():
            body = LAYOUT_README.get(rel) or (
                f"# `{rel}/`\n\nAegis 业务目录。写码前须具备对应 lane 的 `code.ok`。\n"
            )
            readme.write_text(body, encoding="utf-8")
            created.append(rel)
        elif rel not in created and not any(target.iterdir()):
            created.append(rel)
    return created


def apply_dual_lanes(ctx: ProjectContext, *, profile: str | None = None) -> list[str]:
    """按 Profile hosting.lanes 写入双轨，并初始化两侧 pipeline。"""
    from aegis_govern.cli.init_cmd import TEMPLATES

    prof = profile or ctx.profile
    hosting = _profile_hosting(prof)
    lanes_cfg = hosting.get("lanes")
    if not isinstance(lanes_cfg, dict) or not lanes_cfg:
        return []

    # merge into live config
    data: dict[str, Any] = {}
    if ctx.config_file.is_file():
        data = yaml.safe_load(ctx.config_file.read_text(encoding="utf-8")) or {}
    data["profile"] = prof
    data["default_lane"] = data.get("default_lane") or "backend"
    data["lanes"] = dict(lanes_cfg)
    # top-level paths from profile (union)
    py = FRAMEWORK_ROOT / "profiles" / prof / "profile.yaml"
    if py.is_file():
        pdata = yaml.safe_load(py.read_text(encoding="utf-8")) or {}
        if pdata.get("paths"):
            data["paths"] = pdata["paths"]
        if (pdata.get("init") or {}).get("pipeline_dir"):
            data["pipeline_dir"] = pdata["init"]["pipeline_dir"]
    ctx.aegis_dir.mkdir(parents=True, exist_ok=True)
    ctx.config_file.write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    ctx._lanes_cfg = dict(lanes_cfg)

    # ensure both pipelines + workflow_state
    wf = TEMPLATES / "pipeline" / "workflow_state.md"
    for name, cfg in lanes_cfg.items():
        pipe = str((cfg or {}).get("pipeline_dir") or "")
        if not pipe:
            continue
        pdir = ctx.root / pipe
        pdir.mkdir(parents=True, exist_ok=True)
        (pdir / ".gates").mkdir(exist_ok=True)
        state = pdir / "workflow_state.md"
        if wf.is_file() and not state.is_file():
            state.write_text(wf.read_text(encoding="utf-8"), encoding="utf-8")
        # copy frontend-react profile assets when lane asks for it
        lane_profile = str((cfg or {}).get("profile") or "")
        if lane_profile:
            src = FRAMEWORK_ROOT / "profiles" / lane_profile
            dst = ctx.aegis_dir / "profiles" / lane_profile
            if src.is_dir() and not dst.is_dir():
                shutil.copytree(src, dst)

    return sorted(lanes_cfg.keys())


def ensure_mcp_template(ctx: ProjectContext) -> bool:
    """确保 mcp.json 含 aegis（优先 .cursor/，失败则 .aegis/cursor/）。"""
    import json

    src = FRAMEWORK_ROOT / "templates" / "cursor" / "mcp.json"
    if not src.is_file():
        return False
    template = json.loads(src.read_text(encoding="utf-8"))

    def _write(dst: Path) -> bool:
        try:
            dst.parent.mkdir(parents=True, exist_ok=True)
        except OSError:
            return False
        if not dst.is_file():
            dst.write_text(
                json.dumps(template, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            return True
        try:
            existing = json.loads(dst.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return False
        servers = existing.setdefault("mcpServers", {})
        if "aegis" not in servers:
            servers["aegis"] = template.get("mcpServers", {}).get("aegis", {})
            dst.write_text(
                json.dumps(existing, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            return True
        return False

    changed = _write(ctx.root / ".cursor" / "mcp.json")
    # 沙箱/权限拦 .cursor 时仍落盘到 .aegis，供手动链接
    changed = _write(ctx.aegis_dir / "cursor" / "mcp.json") or changed
    return changed


def _copy_stack_tree(src: Path, dst: Path, *, force: bool) -> None:
    for item in src.rglob("*"):
        if item.is_dir():
            continue
        rel = item.relative_to(src)
        target = dst / rel
        if target.is_file() and not force:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item, target)


def install_stack(ctx: ProjectContext, stack_id: str, *, force: bool = False) -> Path:
    """安装官方栈到目标目录。"""
    info = get_stack(stack_id)
    if info is None:
        raise ValueError(f"unknown stack: {stack_id}")
    src = stacks_root() / stack_id
    if not src.is_dir():
        raise FileNotFoundError(f"stack template missing: {src}")

    # conflict check
    for other in info.conflicts:
        o = get_stack(other)
        if not o:
            continue
        marker = ctx.root / o.target / "package.json"
        if marker.is_file() and not force:
            raise RuntimeError(
                f"stack {stack_id} conflicts with installed {other} at {o.target} "
                f"(use --force to overwrite)"
            )

    dst = ctx.root / info.target
    dst.mkdir(parents=True, exist_ok=True)
    _copy_stack_tree(src, dst, force=force)
    # marker for hosting doctor
    stamp = ctx.aegis_dir / "hosting" / "stacks.yaml"
    stamp.parent.mkdir(parents=True, exist_ok=True)
    data: dict[str, Any] = {}
    if stamp.is_file():
        data = yaml.safe_load(stamp.read_text(encoding="utf-8")) or {}
    installed = dict(data.get("installed") or {})
    installed[stack_id] = {"target": info.target, "lane": info.lane}
    # drop conflicting ids
    for c in info.conflicts:
        installed.pop(c, None)
    data["installed"] = installed
    stamp.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return dst


def installed_stacks(ctx: ProjectContext) -> dict[str, Any]:
    stamp = ctx.aegis_dir / "hosting" / "stacks.yaml"
    if not stamp.is_file():
        return {}
    data = yaml.safe_load(stamp.read_text(encoding="utf-8")) or {}
    return dict(data.get("installed") or {})


def hosting_status(ctx: ProjectContext) -> dict[str, Any]:
    """托管就绪摘要（供 Console / doctor）。"""
    hosting = _profile_hosting(ctx.profile)
    lanes = ctx.list_lanes()
    has_dual = "backend" in lanes and "frontend" in lanes
    layout_ok = all((ctx.root / d).is_dir() for d in (hosting.get("layout") or LAYOUT_README))
    hook = (ctx.root / ".cursor" / "hooks" / "protect-paths.py").is_file() or (
        ctx.aegis_dir / "cursor" / "hooks" / "protect-paths.py"
    ).is_file()
    mcp = (ctx.root / ".cursor" / "mcp.json").is_file() or (
        ctx.aegis_dir / "cursor" / "mcp.json"
    ).is_file()
    return {
        "profile": ctx.profile,
        "hosting_enabled": bool(hosting.get("enabled")),
        "layout_ok": layout_ok,
        "lanes": lanes,
        "dual_lane": has_dual,
        "hooks_present": hook,
        "stacks_installed": installed_stacks(ctx),
        "mcp": mcp,
        "ready": bool(
            ctx.config_file.is_file()
            and layout_ok
            and hook
            and (has_dual or not hosting.get("enabled") or not hosting.get("lanes"))
        ),
    }


def hosting_doctor_errors(ctx: ProjectContext) -> list[str]:
    """fullstack / hosting.enabled 时的硬自检。"""
    hosting = _profile_hosting(ctx.profile)
    if not hosting.get("enabled"):
        # still warn soft if src layout missing? skip
        return []
    errs: list[str] = []
    for rel in hosting.get("layout") or LAYOUT_README:
        p = ctx.root / str(rel)
        if not p.is_dir():
            errs.append(f"hosting: missing layout {rel}/ — run `aegisctl setup` or `scaffold --layout`")
        elif not (p / "README.md").is_file():
            errs.append(f"hosting: missing {rel}/README.md")
    if hosting.get("lanes"):
        lanes = ctx.list_lanes()
        for name in hosting["lanes"]:
            if name not in lanes or lanes == ["default"]:
                errs.append(
                    f"hosting: lane '{name}' not configured — "
                    f"`aegisctl setup --profile {ctx.profile}` or `scaffold --lanes`"
                )
                break
        for name, cfg in (hosting.get("lanes") or {}).items():
            pipe = str((cfg or {}).get("pipeline_dir") or "")
            if pipe and not (ctx.root / pipe / "workflow_state.md").is_file():
                errs.append(f"hosting: missing {pipe}/workflow_state.md for lane {name}")
    if not (
        (ctx.root / ".cursor" / "hooks" / "protect-paths.py").is_file()
        or (ctx.aegis_dir / "cursor" / "hooks" / "protect-paths.py").is_file()
    ):
        errs.append("hosting: protect-paths hook missing — coding 不会自动拦截")
    return errs


def setup_hosted_coding(
    root: Path,
    *,
    profile: str = "fullstack",
    ceremony_tier: str = "standard",
    mode: str = "solo",
    stacks: list[str] | None = None,
    enable_mcp: bool = True,
    force_stacks: bool = False,
    git_init: bool = True,
    skip_pre_commit: bool = False,
) -> SetupReport:
    """一步打满：git → init → 双轨 → 布局 → 栈 → MCP → pre-commit。"""
    import subprocess

    from aegis_govern.cli.init_cmd import init_project
    from aegis_govern.core.hook.host_sync import install_pre_commit_hooks

    root = root.resolve()
    root.mkdir(parents=True, exist_ok=True)

    if git_init and not (root / ".git").is_dir():
        subprocess.run(
            ["git", "init"],
            cwd=root,
            check=False,
            capture_output=True,
            text=True,
        )

    hosting = _profile_hosting(profile)
    if stacks is None:
        stacks = list(hosting.get("default_stacks") or [])

    ctx = init_project(root, profile=profile, ceremony_tier=ceremony_tier, mode=mode)
    report = SetupReport(root=root, profile=profile, mode=mode or "standard")

    report.lanes = apply_dual_lanes(ctx, profile=profile)
    # reload ctx after lanes write
    ctx = ProjectContext.from_root(root)

    for sid in stacks:
        if not sid:
            continue
        try:
            install_stack(ctx, sid, force=force_stacks)
            report.stacks_installed.append(sid)
        except Exception as exc:  # noqa: BLE001 — 汇总报告
            report.messages.append(f"stack {sid}: {exc}")

    report.layout_created = ensure_business_layout(ctx)

    # frontend activate stub（缺省不失败）
    activate = root / "scripts" / "activate.sh"
    if not activate.is_file():
        activate.parent.mkdir(parents=True, exist_ok=True)
        activate.write_text(
            "#!/usr/bin/env bash\n# Aegis fullstack stub — replace with real FE activate\n"
            "echo 'activate.sh stub OK'\nexit 0\n",
            encoding="utf-8",
        )
        try:
            activate.chmod(activate.stat().st_mode | 0o111)
        except OSError:
            pass
        report.messages.append("scripts/activate.sh stub installed")

    if enable_mcp:
        report.mcp_enabled = ensure_mcp_template(ctx)

    if not skip_pre_commit:
        rep = install_pre_commit_hooks(ctx, skip_if_no_binary=True)
        if rep.notes:
            report.messages.extend(rep.notes)
        if rep.errors:
            report.messages.extend(rep.errors)

    report.messages.append(
        "Hosted coding ready: write src/server → backend stamps; "
        "src/apps → frontend stamps (IDE hooks required)."
    )
    return report


def format_setup_report(report: SetupReport, *, cli: str = "aegisctl") -> str:
    lines = [
        f"Aegis hosted coding setup @ {report.root}",
        f"  profile: {report.profile}",
        f"  mode:    {report.mode}",
        f"  lanes:   {', '.join(report.lanes) or '(none)'}",
        f"  layout:  {', '.join(report.layout_created) or '(already present)'}",
        f"  stacks:  {', '.join(report.stacks_installed) or '(none)'}",
        f"  mcp:     {'enabled' if report.mcp_enabled else 'unchanged/skipped'}",
        "",
        "Next:",
        f"  {cli} ready",
        f"  {cli} solo   # or next",
        "  Open Cursor → 【Dev模式启动】 / 【WebDev模式启动】",
        "  Docs: framework/docs/HOSTED-CODING.md",
    ]
    for m in report.messages:
        lines.append(f"  note: {m}")
    return "\n".join(lines)

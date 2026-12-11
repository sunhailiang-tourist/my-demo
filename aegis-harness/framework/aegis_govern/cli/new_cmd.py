"""aegisctl new — 空项目脚手架 + solo init + ready（v0.5）。"""

from __future__ import annotations

import subprocess
from pathlib import Path

from aegis_govern.cli.init_cmd import init_project, init_readiness_errors
from aegis_govern.core.project import ProjectContext


def _scaffold_minimal(root: Path) -> None:
    (root / "src" / "minapp").mkdir(parents=True, exist_ok=True)
    (root / "tests").mkdir(parents=True, exist_ok=True)
    core = root / "src" / "minapp" / "core.py"
    if not core.is_file():
        core.write_text(
            '"""\n'
            "作用：最小业务入口（scaffold）。\n"
            "业务关联：aegisctl new minimal 模板。\n"
            "上游：plan / materials（solo hotfix 可 N/A）。\n"
            "下游：tests/test_core.py。\n"
            '"""\n\n\n'
            "def greet(name: str) -> str:\n"
            '    """功能：问候；业务：scaffold；参数：name；返回：str；上游：调用方；下游：无。"""\n'
            '    return f"Hello, {name}!"\n',
            encoding="utf-8",
        )
    test_f = root / "tests" / "test_core.py"
    if not test_f.is_file():
        test_f.write_text(
            'from minapp.core import greet\n\n\ndef test_greet():\n'
            '    assert greet("aegis") == "Hello, aegis!"\n',
            encoding="utf-8",
        )
    readme = root / "README.md"
    if not readme.is_file():
        readme.write_text(
            "# My App\n\n```bash\naegisctl solo\naegisctl next\n```\n",
            encoding="utf-8",
        )


def new_project(
    path: Path,
    *,
    template: str = "minimal",
    git_init: bool = True,
    skip_pre_commit: bool = False,
    skip_daemon: bool = False,
) -> tuple[ProjectContext, list[str]]:
    root = path.resolve()
    if root.exists() and any(root.iterdir()):
        raise FileExistsError(f"target not empty: {root}")
    root.mkdir(parents=True, exist_ok=True)

    if template == "minimal":
        _scaffold_minimal(root)
    else:
        _scaffold_minimal(root)

    if git_init and not (root / ".git").is_dir():
        subprocess.run(
            ["git", "init"],
            cwd=root,
            check=False,
            capture_output=True,
            text=True,
        )

    ctx = init_project(
        root,
        profile="minimal",
        ceremony_tier="hotfix",
        mode="solo",
        skip_pre_commit=skip_pre_commit,
        skip_daemon=skip_daemon,
    )
    blockers = list(init_readiness_errors(ctx))
    return ctx, blockers


def cmd_new(
    path: Path,
    *,
    template: str = "minimal",
    no_git: bool = False,
    skip_pre_commit: bool = False,
    skip_daemon: bool = False,
) -> int:
    cli = "aegisctl"
    try:
        ctx, blockers = new_project(
            path,
            template=template,
            git_init=not no_git,
            skip_pre_commit=skip_pre_commit,
            skip_daemon=skip_daemon,
        )
    except FileExistsError as exc:
        print(f"ERR: {exc}")
        return 1

    print(f"Aegis project created @ {ctx.root}")
    print(f"  template: {template}")
    print(f"  profile:  minimal · mode: solo · tier: hotfix")
    print("")
    print("Daily drive (v0.5):")
    print(f"  {cli} solo")
    print(f"  {cli} next")
    print(f"  {cli} go")
    print(f"  {cli} check")
    print("")
    print("  Reload Cursor MCP after first open (Settings → MCP)")
    print(f"  Failure loop: {cli} trajectory export --denies-only · {cli} instinct")
    print("  Walkthrough: framework/examples/minimal/WALKTHROUGH.md")

    if blockers:
        print("")
        print("— BLOCKERS —")
        for b in blockers:
            print(f"  BLOCKER: {b}")
        print(f"  →  cd {ctx.root} && {cli} cursor sync && {cli} ready")
        return 1

    print("")
    print(f"Ready — run: {cli} ready")
    return 0

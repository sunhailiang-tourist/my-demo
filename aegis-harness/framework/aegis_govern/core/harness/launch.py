"""运行 Profile 捆绑的检查脚本（注入 AEGIS_PROJECT_ROOT · PYTHONPATH）。

作用：launch 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from aegis_govern.core.project import FRAMEWORK_ROOT, ProjectContext


def run_profile_script(ctx: ProjectContext, script_relpath: str, *, extra_args: list[str] | None = None) -> int:
    """执行 `{profile_dir}/scripts/<script_relpath>`，cwd=消费方项目根。"""
    script = ctx.profile_dir() / "scripts" / script_relpath
    if not script.is_file():
        # fullstack 顶层 profile 无 scripts 时，回退到 lane/前端 profile
        fallbacks = [
            ctx.aegis_dir / "profiles" / "frontend-react" / "scripts" / script_relpath,
            FRAMEWORK_ROOT / "profiles" / "frontend-react" / "scripts" / script_relpath,
        ]
        for cand in fallbacks:
            if cand.is_file():
                script = cand
                break
    if not script.is_file():
        print(f"harness launch FAILED: missing {script}", file=sys.stderr)
        return 1
    scripts_dir = script.parent
    env = os.environ.copy()
    env["AEGIS_PROJECT_ROOT"] = str(ctx.root.resolve())
    if ctx.lane and ctx.lane != "default":
        env["AEGIS_LANE"] = ctx.lane
    py_paths = [str(ctx.root / "src"), str(scripts_dir)]
    if env.get("PYTHONPATH"):
        py_paths.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(py_paths)
    cmd = [sys.executable, str(script), *(extra_args or [])]
    return subprocess.run(cmd, cwd=ctx.root, env=env).returncode


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if not args:
        print("Usage: python -m aegis_govern.core.harness.launch <script.py> [args...]", file=sys.stderr)
        return 2
    lane = os.environ.get("AEGIS_LANE") or None
    ctx = ProjectContext.discover(lane=lane)
    return run_profile_script(ctx, args[0], extra_args=args[1:])


if __name__ == "__main__":
    raise SystemExit(main())

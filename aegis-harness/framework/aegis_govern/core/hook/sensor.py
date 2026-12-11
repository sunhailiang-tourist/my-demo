"""编辑后 scoped 传感器（py_compile + ruff · L4 P1）。

作用：sensor 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import py_compile
import subprocess
import sys
from pathlib import Path

from aegis_govern.core.project import ProjectContext


def is_business_path(ctx: ProjectContext, rel: str) -> bool:
    norm = rel.replace("\\", "/").lstrip("./")
    pol = ctx.path_policy
    if not any(norm.endswith(ext) for ext in pol.business_extensions):
        return False
    return any(norm.startswith(p) for p in pol.business_prefixes)


def scoped_check(ctx: ProjectContext, rel_path: str) -> tuple[bool, str]:
    norm = rel_path.replace("\\", "/").lstrip("./")
    path = ctx.root / norm
    if not path.is_file():
        return True, ""

    lines: list[str] = [f"【传感器 FT-SENSOR-LINT】已编辑 `{norm}`"]
    ok = True

    try:
        py_compile.compile(str(path), doraise=True)
        lines.append("- py_compile: OK")
    except py_compile.PyCompileError as exc:
        ok = False
        lines.extend(
            [
                "- py_compile: FAIL",
                f"- 错误：{exc.msg}",
                "- 修复步骤：修正语法后再继续",
            ]
        )

    try:
        proc = subprocess.run(
            [sys.executable, "-m", "ruff", "check", str(path)],
            cwd=ctx.root,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        lines.append("- ruff: 跳过（未安装或超时）")
    else:
        if proc.returncode == 0:
            lines.append("- ruff check: OK")
        else:
            ok = False
            out = (proc.stdout or proc.stderr or "").strip()[:1500]
            lines.extend(["- ruff check: FAIL", "```", out or "(no output)", "```"])

    if ok:
        lines.append(
            f"- 下一步：改完本 Step 后跑 `{ctx.cli_name} harness --tier auto`；"
            "停机前确保 step-stop 含 UI字段对账 + 运行时证据"
        )
    return ok, "\n".join(lines)

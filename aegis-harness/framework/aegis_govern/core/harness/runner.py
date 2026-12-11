"""Profile 驱动的 Harness 静态检查 runner（tier: contracts → boundaries → step/full）。

作用：runner 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import os
import shlex
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from aegis_govern.core.project import ProjectContext

TIER_ORDER = ("contracts", "boundaries", "step", "full")
TIER_LABEL = {
    "contracts": "L0 · contracts",
    "boundaries": "L1 · boundaries",
    "step": "L2 · step (static harness)",
    "full": "full · step stop / CI",
}


@dataclass
class CheckResult:
    check_id: str
    label: str
    ok: bool
    detail: str


def _tier_rank(tier: str) -> int:
    order = {name: i for i, name in enumerate(TIER_ORDER)}
    return order.get(tier, len(order))


def _max_tier(a: str, b: str) -> str:
    return a if _tier_rank(a) >= _tier_rank(b) else b


def resolve_python(ctx: ProjectContext) -> str:
    venv_py = ctx.root / ".venv" / "bin" / "python"
    if venv_py.is_file():
        return str(venv_py)
    return sys.executable


def _load_profile_harness(ctx: ProjectContext) -> dict[str, Any]:
    profile_yaml = ctx.profile_dir() / "profile.yaml"
    if not profile_yaml.is_file():
        return {}
    data = yaml.safe_load(profile_yaml.read_text(encoding="utf-8")) or {}
    return data.get("harness") or {}


def expand_command(ctx: ProjectContext, cmd: str) -> str:
    """展开 profile 命令模板变量。"""
    return cmd.format(
        python=resolve_python(ctx),
        root=str(ctx.root),
        profile_dir=str(ctx.profile_dir()),
        tier="{tier}",
    )


def git_changed_paths(ctx: ProjectContext) -> list[str]:
    """Staged + unstaged + untracked paths（相对仓库根）。"""
    paths: set[str] = set()
    cmds = [
        ["git", "diff", "--name-only", "HEAD"],
        ["git", "diff", "--name-only", "--cached"],
        ["git", "ls-files", "--others", "--exclude-standard"],
    ]
    for cmd in cmds:
        try:
            r = subprocess.run(
                cmd,
                cwd=ctx.root,
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
        except OSError:
            return []
        if r.returncode != 0:
            continue
        for line in r.stdout.splitlines():
            line = line.strip().replace("\\", "/")
            if line:
                paths.add(line)
    return sorted(paths)


def tier_from_paths(ctx: ProjectContext, paths: list[str]) -> str:
    """Profile 可配置 tier_from_paths；缺省为通用启发式。"""
    harness = _load_profile_harness(ctx)
    rules = harness.get("tier_from_paths") or {}
    if not paths:
        return str(rules.get("default_tier", "full"))
    tier = str(rules.get("base_tier", "contracts"))
    path_rules: list[dict[str, Any]] = rules.get("rules") or []
    if not path_rules:
        # 通用缺省（minimal / 无 contracts 仓库）
        for p in paths:
            norm = p.replace("\\", "/")
            if norm.startswith("contracts/"):
                tier = _max_tier(tier, "contracts")
            if "registry" in norm or "/api/" in norm:
                tier = _max_tier(tier, "boundaries")
            if norm.endswith(".py") and norm.startswith("src/"):
                tier = _max_tier(tier, "step")
        return tier
    for p in paths:
        norm = p.replace("\\", "/")
        for rule in path_rules:
            prefix = str(rule.get("prefix", ""))
            if prefix and norm.startswith(prefix):
                tier = _max_tier(tier, str(rule.get("tier", "step")))
                break
            glob = rule.get("glob")
            if glob:
                import fnmatch

                if fnmatch.fnmatch(norm, str(glob)):
                    tier = _max_tier(tier, str(rule.get("tier", "step")))
    return tier


def infer_tier_from_git(ctx: ProjectContext) -> str:
    paths = git_changed_paths(ctx)
    detected = tier_from_paths(ctx, paths)
    print(f"Harness auto → tier={detected} ({TIER_LABEL.get(detected, detected)})")
    return detected


def pytest_available() -> bool:
    r = subprocess.run(
        [sys.executable, "-m", "pytest", "--version"],
        capture_output=True,
    )
    return r.returncode == 0


def harness_subprocess_cmd(
    ctx: ProjectContext,
    *,
    tier: str,
    pytest_k: str | None = None,
    extra: list[str] | None = None,
) -> list[str] | None:
    """Profile 配置的外部 harness runner（可选；缺省走内置 runner）。"""
    harness = _load_profile_harness(ctx)
    tpl = harness.get("subprocess_cmd")
    if not tpl:
        return None
    cmd = shlex.split(expand_command(ctx, tpl).replace("{tier}", tier))
    if pytest_k:
        cmd.extend(["--pytest", pytest_k])
    if extra:
        cmd.extend(extra)
    return cmd


def run_pytest_paths(
    ctx: ProjectContext,
    paths: list[str],
    *,
    exclude_pending: bool = False,
    verbose: bool = True,
    extra_args: list[str] | None = None,
) -> tuple[int, str]:
    existing = [p for p in paths if (ctx.root / p).exists()]
    if not existing:
        return 0, "no test paths — skipped"
    cmd = [resolve_python(ctx), "-m", "pytest", *existing]
    if verbose:
        cmd.extend(["-v", "--tb=short"])
    else:
        cmd.append("-q")
    if exclude_pending:
        cmd.extend(["-m", "not pending"])
    if extra_args:
        cmd.extend(extra_args)
    env = os.environ.copy()
    src = ctx.root / "src"
    if src.is_dir():
        prev = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = str(src) if not prev else f"{src}{os.pathsep}{prev}"
    try:
        p = subprocess.run(
            cmd, cwd=ctx.root, capture_output=True, text=True, timeout=600, env=env
        )
    except subprocess.TimeoutExpired:
        return 1, "pytest timeout"
    out = ((p.stdout or "") + (p.stderr or "")).strip()
    return p.returncode, out


def profile_pytest_paths(ctx: ProjectContext, key: str) -> list[str]:
    harness = _load_profile_harness(ctx)
    return list(harness.get(key) or [])


def checks_for_tier(harness: dict[str, Any], tier: str) -> list[dict[str, Any]]:
    all_checks: list[dict[str, Any]] = harness.get("checks") or []
    if tier in ("step", "full"):
        min_rank = _tier_rank("step")
    else:
        min_rank = _tier_rank(tier)
    out: list[dict[str, Any]] = []
    for chk in all_checks:
        chk_tiers: list[str] = chk.get("tiers") or ["full"]
        if tier in chk_tiers:
            out.append(chk)
        elif tier == "full" and "step" in chk_tiers:
            out.append(chk)
        elif min_rank <= max(_tier_rank(t) for t in chk_tiers):
            if any(_tier_rank(t) >= min_rank for t in chk_tiers):
                out.append(chk)
    seen: set[str] = set()
    deduped: list[dict[str, Any]] = []
    for chk in out:
        cid = str(chk.get("id", chk.get("command", "")))
        if cid in seen:
            continue
        seen.add(cid)
        deduped.append(chk)
    return deduped


def run_check(ctx: ProjectContext, chk: dict[str, Any], *, tier: str) -> CheckResult:
    cid = str(chk.get("id", "check"))
    label = str(chk.get("label", cid))
    raw_cmd = str(chk.get("command", "")).strip()
    if not raw_cmd:
        return CheckResult(cid, label, False, "empty command")
    cmd_str = expand_command(ctx, raw_cmd).replace("{tier}", tier)
    use_shell = bool(chk.get("shell", False))  # 默认 argv；需 shell 时 profile 显式 shell: true
    env = os.environ.copy()
    env["AEGIS_HARNESS_TIER"] = tier
    env["DEVKIT_HARNESS_TIER"] = tier
    env["AEGIS_PROJECT_ROOT"] = str(ctx.root.resolve())
    if ctx.lane and ctx.lane != "default":
        env["AEGIS_LANE"] = ctx.lane
    try:
        if use_shell:
            p = subprocess.run(
                cmd_str,
                shell=True,
                cwd=ctx.root,
                capture_output=True,
                text=True,
                timeout=int(chk.get("timeout", 300)),
                env=env,
            )
        else:
            p = subprocess.run(
                shlex.split(cmd_str),
                cwd=ctx.root,
                capture_output=True,
                text=True,
                timeout=int(chk.get("timeout", 300)),
                env=env,
            )
    except subprocess.TimeoutExpired:
        return CheckResult(cid, label, False, "timeout")
    detail = (p.stderr or p.stdout or "").strip().splitlines()
    tail = "\n".join(detail[-8:]) if detail else f"exit {p.returncode}"
    return CheckResult(cid, label, p.returncode == 0, tail)


def run_pytest(
    ctx: ProjectContext,
    harness: dict[str, Any],
    *,
    pytest_k: str | None = None,
    extra: list[str] | None = None,
) -> CheckResult:
    paths: list[str] = harness.get("pytest_paths") or ["tests"]
    existing = [p for p in paths if (ctx.root / p).exists()]
    if not existing:
        return CheckResult("pytest", "pytest", True, "no test paths — skipped")
    cmd = [resolve_python(ctx), "-m", "pytest", "-q", *existing]
    if pytest_k:
        cmd.extend(["-k", pytest_k])
    if extra:
        cmd.extend(extra)
    env = os.environ.copy()
    src = ctx.root / "src"
    if src.is_dir():
        prev = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = str(src) if not prev else f"{src}{os.pathsep}{prev}"
    try:
        p = subprocess.run(
            cmd, cwd=ctx.root, capture_output=True, text=True, timeout=600, env=env
        )
    except subprocess.TimeoutExpired:
        return CheckResult("pytest", "pytest", False, "timeout")
    detail = (p.stderr or p.stdout or "").strip().splitlines()
    tail = "\n".join(detail[-8:]) if detail else f"exit {p.returncode}"
    return CheckResult("pytest", "pytest", p.returncode == 0, tail)


def run_harness(
    ctx: ProjectContext,
    *,
    tier: str = "full",
    pytest_k: str | None = None,
    pytest_extra: list[str] | None = None,
    skip_pytest: bool = False,
) -> tuple[list[CheckResult], str]:
    harness = _load_profile_harness(ctx)
    if tier == "auto":
        tier = infer_tier_from_git(ctx)
    effective = tier if tier in TIER_ORDER else "full"
    label = TIER_LABEL.get(effective, effective)
    os.environ["AEGIS_HARNESS_TIER"] = effective
    os.environ["DEVKIT_HARNESS_TIER"] = effective
    py = resolve_python(ctx)
    if py != sys.executable:
        print(f"Harness python: {py} (project .venv)")
    checks = checks_for_tier(harness, effective)
    print(f"Aegis Harness · {label} · {len(checks)} check(s)")
    results: list[CheckResult] = []
    for chk in checks:
        print(f"\n── {chk.get('label', chk.get('id'))}")
        results.append(run_check(ctx, chk, tier=effective))
    if not skip_pytest and effective in ("step", "full") and pytest_k:
        print(f"\n── pytest -k {pytest_k!r}")
        results.append(
            run_pytest(ctx, harness, pytest_k=pytest_k, extra=pytest_extra)
        )
    elif not skip_pytest and effective in ("step", "full") and not pytest_k:
        results.append(run_pytest(ctx, harness))
    return results, label

"""Cursor preToolUse hook — Aegis stamp 路径保护（fail closed · 多 lane）。

作用：按路径绑定 lane 的 pipeline/.gates stamp，阻断无 stamp 写业务码。
业务关联：步步流绝对门禁 · 前后端双轨并行。
上游：Cursor hooks.json · ProjectContext.lanes
下游：deny/allow JSON
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.gate.step_chain import StepChain
from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.project import ProjectContext


def _base_ctx() -> ProjectContext:
    return ProjectContext.discover()


def norm_path(raw: str, root: Path) -> str:
    p = raw.replace("\\", "/").lstrip("./")
    try:
        full = Path(p)
        if full.is_absolute():
            return full.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        pass
    return str(p).replace("\\", "/")


def extract_path(payload: dict, root: Path) -> str | None:
    tool_input = payload.get("tool_input") or payload.get("arguments") or {}
    if isinstance(tool_input, dict):
        for key in ("path", "file_path", "target_file"):
            if key in tool_input:
                return norm_path(str(tool_input[key]), root)
    return None


def extract_tool_input(payload: dict) -> dict:
    tool_input = payload.get("tool_input") or payload.get("arguments") or {}
    return tool_input if isinstance(tool_input, dict) else {}


def deny(user: str, agent: str) -> None:
    out = {"permission": "deny", "user_message": user, "agent_message": agent}
    print(json.dumps(out, ensure_ascii=False))
    sys.exit(2)


def allow() -> None:
    print(json.dumps({"permission": "allow"}))
    sys.exit(0)


def simulate_file_content(tool: str, path: str, tool_input: dict, root: Path) -> str | None:
    full = root / path
    if tool == "Write":
        return tool_input.get("contents") or tool_input.get("content")
    if tool == "StrReplace" and full.is_file():
        old = tool_input.get("old_string", "")
        new = tool_input.get("new_string", "")
        text = full.read_text(encoding="utf-8")
        if old not in text:
            return None
        return text.replace(old, new, 1)
    return None


def is_migration_path(path: str) -> bool:
    return (
        path.startswith("src/server/db/migrations/versions/")
        or path.startswith("alembic/versions/")
    ) and path.endswith(".py")


def is_src_code_path(path: str) -> bool:
    return path.startswith("src/") and path.endswith((".py", ".sql", ".ts", ".tsx", ".js", ".jsx"))


def is_plan_draft_path(path: str, pipeline_prefix: str) -> bool:
    return (
        path.startswith(pipeline_prefix)
        and "/plan/plan-" in path
        and path.endswith(".md")
    )


def is_materials_draft_path(path: str, pipeline_prefix: str) -> bool:
    return (
        path.startswith(pipeline_prefix)
        and "/plan/materials-" in path
        and path.endswith(".md")
    )


def is_pm_draft_path(path: str, pipeline_prefix: str) -> bool:
    return "/pm/" in path and path.startswith(pipeline_prefix)


def is_pipeline_readme_path(path: str, pipeline_prefix: str) -> bool:
    if path == f"{pipeline_prefix}README.md":
        return True
    return path.startswith(pipeline_prefix) and path.endswith("/README.md")


def is_chain_pipeline_artifact(path: str, pipeline_prefix: str) -> bool:
    if not path.startswith(pipeline_prefix):
        return False
    name = Path(path).name
    if name.startswith("step-stop-"):
        return True
    if "-step" in name and name.endswith("-regression.md") and name.startswith("test-"):
        return True
    if name.startswith("verify-") and "-step" in name and name.endswith(".md"):
        return True
    return False


def is_frontend_tooling_path(path: str) -> bool:
    """App 内 scripts / .cursor 允许（治理脚本自身）。"""
    if re.match(r"^src/apps/[^/]+/scripts/", path) and path.endswith((".py", ".sh")):
        return True
    if re.match(r"^src/apps/[^/]+/\.cursor/", path):
        return True
    return False


def resolve_lane_for_path(base: ProjectContext, path: str) -> ProjectContext:
    """按路径绑定最具体的 lane（pipeline 前缀优先，再 business_prefixes 最长匹配）。"""
    lanes = base.list_lanes()
    if lanes == ["default"] and not base._lanes_cfg:
        return base

    best: ProjectContext | None = None
    best_score = -1

    for name in lanes:
        lane_ctx = base.for_lane(name)
        score = 0
        pipe = f"{lane_ctx.pipeline_relpath}/"
        if path.startswith(pipe):
            score = 1000 + len(pipe)
        else:
            for pref in lane_ctx.path_policy.business_prefixes:
                if path.startswith(pref):
                    score = max(score, len(pref))
            for pref in lane_ctx.path_policy.test_prefixes:
                if path.startswith(pref):
                    score = max(score, len(pref))
            # nested app web pipeline: src/apps/foo/_web_pipeline/
            if f"/{lane_ctx.pipeline_relpath}/" in f"/{path}":
                score = max(score, 500 + len(lane_ctx.pipeline_relpath))
        if score > best_score:
            best_score = score
            best = lane_ctx

    if best is not None and best_score > 0:
        return best
    return base


def check_step_chain(ctx: ProjectContext, *, step: int, mode: str) -> list[str]:
    chain = StepChain(ctx)
    if mode == "start_dev":
        return chain.validate_can_start_step_dev(step)
    if mode == "test_accept":
        return chain.validate_step_dev_done(step)
    if mode == "verify":
        return chain.validate_step_test_done(step, require_pass=True)
    if mode == "closed":
        return chain.validate_step_chain_closed(step, require_pass=True)
    return [f"联动门禁：未知 mode={mode}"]


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        deny("Hook 无法解析输入", "protect-paths hook JSON error")
        return

    tool = str(payload.get("tool_name") or payload.get("tool") or "")
    tool_input = extract_tool_input(payload)

    # Reach：Shell/Bash 改盘 → 与 Write 同策略（不改步步流 stamp）
    if tool in ("Shell", "Bash", "shell", "bash", "run_terminal_cmd") or (
        tool_input.get("command") and tool not in ("Write", "StrReplace", "Delete", "ApplyPatch", "edit_file")
    ):
        cmd = str(tool_input.get("command") or tool_input.get("cmd") or "")
        from aegis_govern.core.reach import looks_mutative

        if not looks_mutative(cmd):
            allow()
            return
        base = _base_ctx()
        engine = PolicyEngine(base)
        decision = engine.evaluate_shell(cmd, agent="dev", adapter="cursor")
        if decision.allowed:
            allow()
            return
        deny(decision.format_deny(), decision.format_deny())
        return

    if tool not in ("Write", "StrReplace", "Delete", "ApplyPatch", "edit_file"):
        allow()
        return

    base = _base_ctx()
    root = base.root
    path = extract_path(payload, root)
    if not path:
        allow()
        return

    if is_frontend_tooling_path(path):
        allow()
        return

    ctx = resolve_lane_for_path(base, path)
    stamps = GateStamps(ctx)
    chain = StepChain(ctx)
    pol = ctx.path_policy
    pipeline_prefix = f"{ctx.pipeline_relpath}/"
    cli = ctx.cli_name
    lane_hint = f" --lane {ctx.lane}" if ctx.lane and ctx.lane != "default" else ""
    engine = PolicyEngine(ctx)

    tool_input = extract_tool_input(payload)
    state = stamps.read_workflow_state()
    from aegis_govern.core.agent_infer import infer_agent_for_path

    agent = infer_agent_for_path(ctx, path, declared=state.get("agent", "dev"))
    try:
        current_step = int(state.get("step", "1") or "1")
    except ValueError:
        current_step = 1

    # .gates/* — 一律走 PolicyEngine（与 MCP/CI 同判决）
    if path.startswith(f"{pipeline_prefix}.gates/") or (
        f"/{ctx.pipeline_relpath}/.gates/" in f"/{path}"
    ) or (
        any(seg == ".gates" for seg in Path(path).parts)
        and (path.endswith(".ok") or "/.gates/" in path)
    ):
        decision = engine.evaluate_write(
            path, agent=agent, adapter="cursor", tool=tool
        )
        if decision.allowed:
            allow()
            return
        deny(decision.format_deny(), decision.format_deny())
        return

    if path == f"{pipeline_prefix}workflow_state.md" or path.endswith(
        f"/{ctx.pipeline_relpath}/workflow_state.md"
    ):
        if tool == "Delete":
            deny("绝对门禁：禁止删除 workflow_state.md", "workflow_state is required.")
            return
        simulated = simulate_file_content(tool, path, tool_input, root)
        if simulated is None:
            deny(
                "绝对门禁：无法校验 workflow_state 编辑 — fail closed",
                "Could not simulate workflow_state edit.",
            )
            return
        ws_errors = stamps.validate_workflow_state_content(simulated)
        if ws_errors:
            deny(
                f"{ws_errors[0]} — 修复: {cli} status{lane_hint}",
                ws_errors[0],
            )
            return
        allow()
        return

    if is_materials_draft_path(path, pipeline_prefix) or (
        "/_web_pipeline/" in path and "/plan/materials-" in path and path.endswith(".md")
    ):
        allow()
        return

    if is_plan_draft_path(path, pipeline_prefix) or (
        f"/{ctx.pipeline_relpath}/" in f"/{path}"
        and "/plan/plan-" in path
        and path.endswith(".md")
    ):
        errors = stamps.validate_materials_stamp()
        if errors:
            deny(
                f"{errors[0]} — 修复: {cli} gate materials{lane_hint} · {cli} next{lane_hint}",
                errors[0],
            )
            return
        allow()
        return

    if is_pm_draft_path(path, pipeline_prefix):
        allow()
        return

    if is_pipeline_readme_path(path, pipeline_prefix):
        allow()
        return

    if is_chain_pipeline_artifact(path, pipeline_prefix) or (
        f"/{ctx.pipeline_relpath}/" in f"/{path}"
        and (
            Path(path).name.startswith("step-stop-")
            or (
                Path(path).name.startswith("test-")
                and Path(path).name.endswith("-regression.md")
            )
            or (
                Path(path).name.startswith("verify-")
                and Path(path).name.endswith(".md")
            )
        )
    ):
        step_num = StepChain.parse_step_from_pipeline_path(path)
        if "step-stop-" in path:
            errors = stamps.validate_code_stamp(step=step_num or current_step)
            if errors:
                deny(
                    f"{errors[0]} — 修复: {cli} gate start --step {step_num or current_step}{lane_hint}",
                    errors[0],
                )
                return
            if agent != "dev":
                deny(
                    f"step-stop 须 Dev agent 落盘 — 修复: {cli} status{lane_hint}",
                    "Set agent=dev for step-stop.",
                )
                return
        elif step_num is not None and "-regression.md" in path and "final" not in path:
            errors = stamps.validate_plan_stamp()
            if errors:
                deny(
                    f"{errors[0]} — 修复: {cli} gate plan{lane_hint}",
                    errors[0],
                )
                return
            chain_errors = check_step_chain(ctx, step=step_num, mode="test_accept")
            if chain_errors:
                deny(f"{chain_errors[0]} — 修复: {cli} next{lane_hint}", chain_errors[0])
                return
            if agent != "test":
                deny(
                    f"Test·Step {step_num} 验收须 agent=test — 修复: {cli} status{lane_hint}",
                    "Set agent=test.",
                )
                return
        elif step_num is not None and ("/verify/" in path or Path(path).name.startswith("verify-")):
            errors = stamps.validate_plan_stamp()
            if errors:
                deny(
                    f"{errors[0]} — 修复: {cli} gate plan{lane_hint}",
                    errors[0],
                )
                return
            chain_errors = check_step_chain(ctx, step=step_num, mode="verify")
            if chain_errors:
                deny(f"{chain_errors[0]} — 修复: {cli} next{lane_hint}", chain_errors[0])
                return
        allow()
        return

    if path.startswith(pipeline_prefix) or f"/{ctx.pipeline_relpath}/" in f"/{path}":
        errors = stamps.validate_plan_stamp()
        if errors:
            deny(
                f"{errors[0]} — 修复: {cli} gate plan{lane_hint} · {cli} next{lane_hint}",
                errors[0],
            )
            return
        allow()
        return

    if path in pol.always_ok_files:
        allow()
        return
    if path.endswith(".md") and not path.startswith(pipeline_prefix):
        allow()
        return
    if any(path.startswith(p) for p in pol.always_ok_prefixes):
        allow()
        return

    if any(path.startswith(p) for p in pol.test_prefixes):
        decision = engine.evaluate_write(path, agent=agent, adapter="cursor", tool=tool)
        if not decision.allowed:
            deny(decision.format_deny(), decision.format_deny())
            return
        allow()
        return

    is_business = any(path.startswith(p) for p in pol.business_prefixes) and any(
        path.endswith(ext) for ext in pol.business_extensions
    )
    # nested frontend app src
    if re.match(r"^src/apps/[^/]+/src/", path) and path.endswith(
        (".ts", ".tsx", ".js", ".jsx", ".css", ".mjs")
    ):
        is_business = True

    if is_business or is_migration_path(path):
        decision = engine.evaluate_write(path, agent=agent, adapter="cursor", tool=tool)
        if not decision.allowed:
            deny(decision.format_deny(), decision.format_deny())
            return
        chain_errors = check_step_chain(ctx, step=current_step, mode="start_dev")
        if chain_errors:
            deny(
                f"{chain_errors[0]} — 修复: {cli} next{lane_hint}",
                chain_errors[0],
            )
            return
        allow()
        return

    if is_src_code_path(path):
        deny(
            f"绝对门禁：未分类的 src 代码路径禁止写入 — {path} "
            f"— 修复: 检查 profile paths.business_prefixes · {cli} doctor",
            f"Blocked unclassified src path {path}.",
        )
        return

    allow()


if __name__ == "__main__":
    main()

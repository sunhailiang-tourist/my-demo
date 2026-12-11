"""Cursor preToolUse hook: Aegis stamp 路径保护 + Shell 改盘（fail closed）。

Reach & Radius：Write/Shell 同策略；不改步步流 stamp 垂直链。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def _bootstrap() -> None:
    here = Path(__file__).resolve()
    for p in here.parents:
        cand = p / "src"
        if (cand / "aegis_govern").is_dir():
            sys.path.insert(0, str(cand))
            return


def norm_path(raw: str) -> str:
    root = Path.cwd()
    p = Path(raw.replace("\\", "/").lstrip("./"))
    try:
        if p.is_absolute():
            return p.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        pass
    return str(p).replace("\\", "/")


def extract_path(payload: dict) -> str | None:
    tool_input = payload.get("tool_input") or payload.get("arguments") or {}
    if isinstance(tool_input, dict):
        for key in ("path", "file_path", "target_file"):
            if key in tool_input:
                return norm_path(str(tool_input[key]))
    return None


def extract_shell_command(payload: dict) -> str | None:
    tool = str(payload.get("tool_name") or payload.get("tool") or "").lower()
    tool_input = payload.get("tool_input") or payload.get("arguments") or {}
    if not isinstance(tool_input, dict):
        return None
    if tool in ("shell", "bash", "run_terminal_cmd", "terminal"):
        cmd = tool_input.get("command") or tool_input.get("cmd")
        return str(cmd) if cmd else None
    # Cursor 有时 tool_name 空，凭 command 字段
    if tool_input.get("command") and not extract_path(payload):
        return str(tool_input.get("command"))
    return None


def main() -> int:
    _bootstrap()
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0

    if not isinstance(payload, dict):
        return 0

    from aegis_govern.core.project import ProjectContext

    ctx = ProjectContext.discover()
    root = str(ctx.root)

    shell_cmd = extract_shell_command(payload)
    if shell_cmd is not None:
        from aegis_govern.core.reach import looks_mutative

        if not looks_mutative(shell_cmd):
            return 0
        try:
            from aegis_govern.core.daemon.client import call as daemon_call

            resp = daemon_call(
                "gate_shell",
                {"command": shell_cmd, "agent": "dev", "root": root},
                root=ctx.root,
            )
            if resp and resp.get("ok"):
                if not resp.get("allowed"):
                    reason = str(resp.get("deny_message") or resp.get("reason") or "denied")
                    try:
                        from aegis_govern.core.loop import compute_next

                        nxt = compute_next(ctx)
                        reason = (
                            f"{reason} | Cursor 口令:「{nxt.human}」| 终端:{nxt.command}"
                        )
                    except Exception:  # noqa: BLE001
                        pass
                    print(
                        json.dumps({"decision": "deny", "reason": reason}, ensure_ascii=False),
                        file=sys.stderr,
                    )
                    return 2
                return 0
        except Exception:  # noqa: BLE001
            pass
        from aegis_govern.core.interceptor.engine import PolicyEngine

        engine = PolicyEngine(ctx)
        decision = engine.evaluate_shell(shell_cmd, agent="dev", adapter="cursor")
        if not decision.allowed:
            reason = decision.format_deny()
            try:
                from aegis_govern.core.loop import compute_next

                nxt = compute_next(ctx)
                reason = (
                    f"{reason} | Cursor 口令:「{nxt.human}」| 终端:{nxt.command}"
                )
            except Exception:  # noqa: BLE001
                pass
            print(
                json.dumps(
                    {"decision": "deny", "reason": reason},
                    ensure_ascii=False,
                ),
                file=sys.stderr,
            )
            return 2
        return 0

    path = extract_path(payload)
    if not path:
        return 0

    try:
        from aegis_govern.core.daemon.client import call as daemon_call

        resp = daemon_call(
            "gate_write",
            {"path": path, "agent": "dev", "adapter": "cursor", "root": root},
            root=ctx.root,
        )
        if resp and resp.get("ok"):
            decision_allowed = bool(resp.get("allowed"))
            if not decision_allowed:
                reason = str(resp.get("deny_message") or resp.get("reason") or "denied")
                try:
                    from aegis_govern.core.loop import compute_next

                    nxt = compute_next(ctx)
                    reason = (
                        f"{reason} | Cursor 口令:「{nxt.human}」| 终端:{nxt.command}"
                    )
                except Exception:  # noqa: BLE001
                    pass
                print(
                    json.dumps({"decision": "deny", "reason": reason}, ensure_ascii=False),
                    file=sys.stderr,
                )
                return 2
            from aegis_govern.core.gate.policy import WritePolicy

            policy = WritePolicy(ctx)
            if policy.is_workflow_state_path(path):
                tool_input = payload.get("tool_input") or payload.get("arguments") or {}
                if isinstance(tool_input, dict) and "contents" in tool_input:
                    wf = policy.check_workflow_state_edit(str(tool_input["contents"]))
                    if not wf.allowed:
                        print(json.dumps({"decision": "deny", "reason": wf.reason}), file=sys.stderr)
                        return 2
            return 0
    except Exception:  # noqa: BLE001
        pass

    from aegis_govern.core.interceptor.engine import PolicyEngine

    engine = PolicyEngine(ctx)
    decision = engine.evaluate_write(path, agent="dev", adapter="cursor")

    # workflow_state 伪造 phase：保留原 WritePolicy 检查
    from aegis_govern.core.gate.policy import WritePolicy

    policy = WritePolicy(ctx)
    if policy.is_workflow_state_path(path):
        tool_input = payload.get("tool_input") or payload.get("arguments") or {}
        if isinstance(tool_input, dict) and "contents" in tool_input:
            wf = policy.check_workflow_state_edit(str(tool_input["contents"]))
            if not wf.allowed:
                print(json.dumps({"decision": "deny", "reason": wf.reason}), file=sys.stderr)
                return 2

    if not decision.allowed:
        reason = decision.format_deny()
        try:
            from aegis_govern.core.loop import compute_next

            nxt = compute_next(ctx)
            reason = (
                f"{reason} | Cursor 口令:「{nxt.human}」| 终端:{nxt.command}"
            )
        except Exception:  # noqa: BLE001
            pass
        print(
            json.dumps(
                {"decision": "deny", "reason": reason},
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

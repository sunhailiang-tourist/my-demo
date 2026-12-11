#!/usr/bin/env python3
"""Claude Code PreToolUse — Write/Edit + Bash 改盘同 PolicyEngine（Reach）。

步步流 stamp 垂直链不变；仅扩大拦截到达。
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
        if (p / "aegis_govern").is_dir():
            sys.path.insert(0, str(p))
            return


def main() -> None:
    _bootstrap()
    from aegis_govern.config.adapters.claude import ClaudeAdapter
    from aegis_govern.core.project import ProjectContext

    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        payload = {}

    ctx = ProjectContext.discover()
    adapter = ClaudeAdapter(ctx)
    decision = adapter.evaluate_payload(payload if isinstance(payload, dict) else {})
    if decision is None:
        print(json.dumps({"permissionDecision": "allow"}))
        return
    if decision.allowed:
        print(json.dumps({"permissionDecision": "allow", "pdr_id": decision.pdr_id}))
        return
    msg = decision.reason
    if decision.next_hint:
        msg = f"{msg} — {decision.next_hint}"
    print(
        json.dumps(
            {
                "permissionDecision": "deny",
                "permissionDecisionReason": msg,
                "pdr_id": decision.pdr_id,
                "policy_id": decision.policy_id,
            }
        )
    )
    sys.exit(0)


if __name__ == "__main__":
    main()

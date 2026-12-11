#!/usr/bin/env python3
"""Codex / 外部写路径门禁薄适配（O4）— stdin JSON → PolicyEngine → stdout JSON。

用法：echo '{"type":"write_file","path":"src/a.py"}' | python .aegis/codex/aegis_write_gate.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def main() -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError as exc:
        print(json.dumps({"allowed": False, "reason": f"invalid json: {exc}"}))
        return 2

    try:
        from aegis_govern.config.adapters.codex import CodexAdapter
        from aegis_govern.core.project import ProjectContext
    except ImportError:
        # 开发树：把 aegis-harness/src 塞进 path
        here = Path(__file__).resolve()
        for parent in here.parents:
            cand = parent / "src" / "aegis_govern"
            if cand.is_dir():
                sys.path.insert(0, str(parent / "src"))
                break
        from aegis_govern.config.adapters.codex import CodexAdapter
        from aegis_govern.core.project import ProjectContext

    try:
        ctx = ProjectContext.discover(Path.cwd())
        dec = CodexAdapter(ctx).evaluate_payload(payload)
        if dec is None:
            print(
                json.dumps(
                    {
                        "allowed": False,
                        "reason": "unrecognized payload — solo fail-closed",
                        "next_hint": "pass type=write_file|apply_patch and path=",
                    }
                )
            )
            return 1
        out = {
            "allowed": bool(dec.allowed),
            "reason": dec.reason,
            "next_hint": getattr(dec, "next_hint", None) or "",
            "policy_id": getattr(dec, "policy_id", "") or "",
        }
        print(json.dumps(out, ensure_ascii=False))
        return 0 if dec.allowed else 1
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"allowed": False, "reason": f"gate error: {exc}"}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

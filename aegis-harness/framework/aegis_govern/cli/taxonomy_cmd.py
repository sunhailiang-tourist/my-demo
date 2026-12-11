"""aegisctl taxonomy — validate / classify / list / draft。

作用：taxonomy_cmd 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import sys

from aegis_govern.core.project import ProjectContext
from aegis_govern.core.taxonomy import (
    all_entries,
    classify_from_text,
    format_feedback_stub,
    validate_taxonomy_integrity,
)


def taxonomy_cmd(ctx: ProjectContext, sub: str, *, codes: list[str] | None = None) -> int:
    if sub == "list":
        for e in all_entries():
            print(f"{e.code}\t{e.summary}")
        return 0
    if sub == "validate":
        errs = validate_taxonomy_integrity(ctx)
        if errs:
            for e in errs:
                print(e, file=sys.stderr)
            return 1
        print(f"Taxonomy OK ({len(all_entries())} codes)")
        return 0
    if sub == "classify":
        text = sys.stdin.read()
        hits = classify_from_text(text)
        if not hits:
            print("（未识别税则）")
            return 0
        for c in hits:
            print(c)
        return 0
    if sub == "draft":
        text = sys.stdin.read() if not codes else ""
        use = codes or classify_from_text(text)
        print(format_feedback_stub(use, evidence=text[:2000] if text else ""))
        return 0
    print(f"unknown taxonomy subcommand: {sub}", file=sys.stderr)
    return 2

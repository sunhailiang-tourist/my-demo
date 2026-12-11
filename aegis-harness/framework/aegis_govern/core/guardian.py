"""Guardian — Step 关闭时只读对抗审（不改业务码）。

作用：扫描本 Step 证据/变更线索，挑 claim-green、stamp 伪造、缺回归等风险。
业务关联：gate step --guardian · regulated 默认开 · evidence kind=guardian_review。
上游：pipeline step-stop / verify / git diff（可选）
下游：EvidenceChain · gate_step 阻断
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from aegis_govern.core.pipeline.evidence import EvidenceChain
from aegis_govern.core.project import ProjectContext

_CLAIM_PATTERNS = [
    re.compile(r"测试全部通过", re.I),
    re.compile(r"全部\s*pass", re.I),
    re.compile(r"\ball\s+tests?\s+pass", re.I),
    re.compile(r"claim.?green", re.I),
    re.compile(r"无需验收", re.I),
]
_GATES_WRITE = re.compile(r"\.gates/|materials\.ok|plan\.ok|test\.ok|code\.ok", re.I)


@dataclass
class GuardianFinding:
    severity: str  # high | medium | low
    code: str
    detail: str
    path: str | None = None


@dataclass
class GuardianReport:
    ok: bool
    step: int
    findings: list[GuardianFinding] = field(default_factory=list)
    scanned_files: int = 0
    ts: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "step": self.step,
            "ts": self.ts,
            "scanned_files": self.scanned_files,
            "findings": [asdict(f) for f in self.findings],
        }

    def summary(self) -> str:
        highs = sum(1 for f in self.findings if f.severity == "high")
        return f"ok={self.ok} files={self.scanned_files} findings={len(self.findings)} high={highs}"


def _read_text(path: Path, limit: int = 200_000) -> str:
    try:
        raw = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    return raw[:limit]


def _collect_step_files(ctx: ProjectContext, step: int) -> list[Path]:
    roots = [
        ctx.pipeline_dir,
    ]
    files: list[Path] = []
    for root in roots:
        if not root.is_dir():
            continue
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            name = path.name.lower()
            rel = str(path.relative_to(ctx.root)).replace("\\", "/")
            if f"step{step}" in name or f"step-{step}" in name or f"step_{step}" in name:
                files.append(path)
            elif "/step-stop/" in rel or "/verify/" in rel or "/test/" in rel:
                # include recent-ish markdown evidence
                if path.suffix in (".md", ".txt", ".json"):
                    files.append(path)
    # dedupe
    seen: set[Path] = set()
    out: list[Path] = []
    for p in files:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out[:80]


def _git_diff_names(ctx: ProjectContext) -> list[str]:
    try:
        p = subprocess.run(
            ["git", "diff", "--name-only", "HEAD"],
            cwd=ctx.root,
            capture_output=True,
            text=True,
            timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired):
        return []
    if p.returncode != 0:
        return []
    return [ln.strip() for ln in (p.stdout or "").splitlines() if ln.strip()]


def run_guardian(ctx: ProjectContext, step: int, *, record: bool = True) -> GuardianReport:
    findings: list[GuardianFinding] = []
    files = _collect_step_files(ctx, step)
    scanned = 0
    for path in files:
        scanned += 1
        text = _read_text(path)
        rel = str(path.relative_to(ctx.root)).replace("\\", "/")
        for pat in _CLAIM_PATTERNS:
            if pat.search(text):
                findings.append(
                    GuardianFinding(
                        severity="high",
                        code="FT-CLAIM-GREEN",
                        detail=f"可疑宣称绿通过：匹配 `{pat.pattern}`",
                        path=rel,
                    )
                )
                break
        if _GATES_WRITE.search(text) and "禁止" not in text[:200]:
            # soft: evidence mentioning stamps is normal; flag only forge-like phrasing
            if re.search(r"(伪造|手写|手动创建).{0,20}(stamp|\.ok)", text, re.I):
                findings.append(
                    GuardianFinding(
                        severity="high",
                        code="FT-STAMP-FORGE",
                        detail="疑似 stamp 伪造描述",
                        path=rel,
                    )
                )

    diff_names = _git_diff_names(ctx)
    biz = [n for n in diff_names if n.startswith("src/") and "/tests/" not in n and not n.startswith("src/tests/")]
    tests = [n for n in diff_names if "test" in n.lower()]
    if biz and not tests:
        findings.append(
            GuardianFinding(
                severity="medium",
                code="FT-NO-TEST",
                detail=f"工作区业务变更 {len(biz)} 个文件，未见测试路径变更",
                path=biz[0],
            )
        )
    for n in diff_names:
        if "/.gates/" in n or n.endswith(".ok") and ".gates" in n:
            findings.append(
                GuardianFinding(
                    severity="high",
                    code="FT-STAMP-CHAIN",
                    detail="git diff 含 stamp 路径（Agent 不应直接改）",
                    path=n,
                )
            )

    highs = [f for f in findings if f.severity == "high"]
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    report = GuardianReport(ok=not highs, step=step, findings=findings, scanned_files=scanned, ts=ts)

    if record:
        EvidenceChain(ctx).append(
            kind="guardian_review",
            relpath=f"{ctx.pipeline_relpath}/guardian/step{step}.json",
            content=str(report.to_dict()),
            meta={
                "action": "guardian",
                "verdict": "allow" if report.ok else "deny",
                "note": report.summary(),
                "ac_ref": f"step-{step}",
            },
        )
        out = ctx.pipeline_dir / "guardian"
        out.mkdir(parents=True, exist_ok=True)
        import json

        (out / f"step{step}.json").write_text(
            json.dumps(report.to_dict(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    return report


def guardian_enabled(ctx: ProjectContext, *, flag: bool | None) -> bool:
    """flag 显式优先；否则 regulated 默认开，其它关。可 config guardian.enabled。"""
    if flag is True:
        return True
    if flag is False:
        return False
    import yaml

    from aegis_govern.core.ceremony import load_tier

    if ctx.config_file.is_file():
        data = yaml.safe_load(ctx.config_file.read_text(encoding="utf-8")) or {}
        g = data.get("guardian") or {}
        if isinstance(g, dict) and "enabled" in g:
            return bool(g["enabled"])
    return load_tier(ctx).value == "regulated"

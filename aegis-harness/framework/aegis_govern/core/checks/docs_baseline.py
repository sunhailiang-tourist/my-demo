"""通用 docs 认知基线引擎（refresh · diff · gate）。

策略来源（优先）：
  1. Profile `gate.docs_baseline`
  2. `.aegis/docs-baseline-policy.yaml`

字段：docs_root · tier_a_globs · contract_pairs

无策略时 gate/diff/refresh 均 exit 0（skip）。

Usage:
  python -m aegis_govern.core.checks.docs_baseline refresh
  python -m aegis_govern.core.checks.docs_baseline diff
  python -m aegis_govern.core.checks.docs_baseline gate

作用：docs_baseline 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from aegis_govern.core.project import ProjectContext


@dataclass(frozen=True)
class DocsBaselinePolicy:
    docs_root: str
    tier_a_globs: tuple[str, ...]
    contract_pairs: tuple[tuple[str, str], ...]
    baseline_dir: str = ".aegis/docs-baseline"


def load_policy(ctx: ProjectContext) -> DocsBaselinePolicy | None:
    """无策略 → None（调用方 skip exit 0）。"""
    data: dict[str, Any] = {}

    profile_yaml = ctx.profile_dir() / "profile.yaml"
    if profile_yaml.is_file():
        pdata = yaml.safe_load(profile_yaml.read_text(encoding="utf-8")) or {}
        gate = pdata.get("gate") or {}
        if isinstance(gate.get("docs_baseline"), dict):
            data = dict(gate["docs_baseline"])

    policy_file = ctx.aegis_dir / "docs-baseline-policy.yaml"
    if policy_file.is_file():
        fdata = yaml.safe_load(policy_file.read_text(encoding="utf-8")) or {}
        # file overlays / fills profile
        merged = {**data, **fdata}
        data = merged

    if not data:
        return None

    docs_root = str(data.get("docs_root") or "docs/")
    globs = tuple(str(g) for g in (data.get("tier_a_globs") or []))
    pairs_raw = data.get("contract_pairs") or []
    pairs: list[tuple[str, str]] = []
    for item in pairs_raw:
        if isinstance(item, (list, tuple)) and len(item) >= 2:
            pairs.append((str(item[0]), str(item[1])))
        elif isinstance(item, dict) and "doc" in item and "contract" in item:
            pairs.append((str(item["doc"]), str(item["contract"])))
    baseline_dir = str(data.get("baseline_dir") or ".aegis/docs-baseline")
    return DocsBaselinePolicy(
        docs_root=docs_root.rstrip("/") + "/",
        tier_a_globs=globs,
        contract_pairs=tuple(pairs),
        baseline_dir=baseline_dir.rstrip("/"),
    )


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_tier_a(rel: str, policy: DocsBaselinePolicy) -> bool:
    for pattern in policy.tier_a_globs:
        if fnmatch.fnmatch(rel, pattern):
            return True
    return False


def _iter_docs(ctx: ProjectContext, policy: DocsBaselinePolicy) -> list[Path]:
    root = ctx.root / policy.docs_root.rstrip("/")
    if not root.is_dir():
        return []
    files: list[Path] = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        parts = p.relative_to(root).parts
        if any(part.startswith(".") for part in parts):
            continue
        if "__pycache__" in parts:
            continue
        files.append(p)
    return files


def _manifest_path(ctx: ProjectContext, policy: DocsBaselinePolicy) -> Path:
    return ctx.root / policy.baseline_dir / "manifest" / "MANIFEST.json"


def scan(ctx: ProjectContext, policy: DocsBaselinePolicy) -> dict[str, dict[str, Any]]:
    entries: dict[str, dict[str, Any]] = {}
    for path in _iter_docs(ctx, policy):
        rel = path.relative_to(ctx.root).as_posix()
        tier = "A" if _is_tier_a(rel, policy) else "B"
        entries[rel] = {
            "path": rel,
            "sha256": _sha256(path),
            "tier": tier,
            "size": path.stat().st_size,
        }
    return entries


def cmd_refresh(ctx: ProjectContext, policy: DocsBaselinePolicy) -> int:
    entries = scan(ctx, policy)
    man = _manifest_path(ctx, policy)
    man.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "version": 1,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "docs_root": policy.docs_root,
        "file_count": len(entries),
        "files": [entries[k] for k in sorted(entries)],
    }
    man.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    a_count = sum(1 for e in entries.values() if e["tier"] == "A")
    print(f"docs-baseline refreshed: {len(entries)} files (tier-A={a_count})")
    print(f"  Manifest: {man.relative_to(ctx.root).as_posix()}")
    return 0


def _load_manifest(ctx: ProjectContext, policy: DocsBaselinePolicy) -> dict[str, dict[str, Any]]:
    man = _manifest_path(ctx, policy)
    if not man.is_file():
        return {}
    data = json.loads(man.read_text(encoding="utf-8"))
    return {item["path"]: item for item in data.get("files", [])}


def _diff(
    current: dict[str, dict[str, Any]],
    baseline: dict[str, dict[str, Any]],
) -> tuple[list[str], list[str], list[str]]:
    cur, base = set(current), set(baseline)
    added = sorted(cur - base)
    removed = sorted(base - cur)
    modified = sorted(
        p for p in (cur & base) if current[p]["sha256"] != baseline[p]["sha256"]
    )
    return added, removed, modified


def cmd_diff(ctx: ProjectContext, policy: DocsBaselinePolicy) -> int:
    baseline = _load_manifest(ctx, policy)
    if not baseline:
        print("docs-baseline diff: no manifest — run refresh first (or skip)")
        return 0
    current = scan(ctx, policy)
    added, removed, modified = _diff(current, baseline)
    print(f"docs-baseline diff: +{len(added)} -{len(removed)} ~{len(modified)}")
    for label, paths in (("added", added), ("removed", removed), ("modified", modified)):
        for p in paths[:20]:
            tier = (current.get(p) or baseline.get(p) or {}).get("tier", "?")
            print(f"  [{label}][{tier}] {p}")
    return 0


def check_contract_pairs(ctx: ProjectContext, policy: DocsBaselinePolicy) -> list[str]:
    errors: list[str] = []
    for doc_rel, contract_rel in policy.contract_pairs:
        doc = ctx.root / doc_rel
        contract = ctx.root / contract_rel
        if not doc.is_file():
            continue
        if not contract.is_file():
            errors.append(f"contract pair missing: {doc_rel} → {contract_rel}")
            continue
        if _sha256(doc) != _sha256(contract):
            errors.append(f"contract pair drift: {doc_rel} ≠ {contract_rel}")
    return errors


def cmd_gate(ctx: ProjectContext, policy: DocsBaselinePolicy) -> int:
    """Fail only on tier-A drift vs manifest + contract_pairs mismatch."""
    errors: list[str] = []
    baseline = _load_manifest(ctx, policy)
    if not baseline:
        print("docs-baseline gate SKIPPED: no manifest (run refresh)")
        return 0

    current = scan(ctx, policy)
    added, removed, modified = _diff(current, baseline)

    def is_a(path: str) -> bool:
        entry = current.get(path) or baseline.get(path) or {}
        return entry.get("tier") == "A" or _is_tier_a(path, policy)

    for path in added + removed + modified:
        if is_a(path):
            errors.append(f"tier-A drift: {path}")

    errors.extend(check_contract_pairs(ctx, policy))

    if errors:
        print("docs-baseline gate FAILED:", file=sys.stderr)
        for e in errors:
            print(f"  {e}", file=sys.stderr)
        return 1
    print("docs-baseline gate OK")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Aegis generic docs baseline")
    p.add_argument("--root", type=Path, default=None)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("refresh", help="写 hash manifest")
    sub.add_parser("diff", help="对比当前 docs vs manifest")
    sub.add_parser("gate", help="tier-A 漂移失败；无策略则 skip")
    args = p.parse_args(argv)

    ctx = ProjectContext.discover(args.root or Path.cwd())
    policy = load_policy(ctx)
    if policy is None:
        print(f"docs-baseline {args.cmd} SKIPPED: no policy (profile or .aegis/)")
        return 0

    if args.cmd == "refresh":
        return cmd_refresh(ctx, policy)
    if args.cmd == "diff":
        return cmd_diff(ctx, policy)
    if args.cmd == "gate":
        return cmd_gate(ctx, policy)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

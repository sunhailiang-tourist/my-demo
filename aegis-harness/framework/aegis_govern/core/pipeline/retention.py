"""Evidence / PDR 留存策略（Pack retention_days）。

作用：按配置窗口归档或裁剪过期审计行；支持 export 时间过滤。
业务关联：金融/保险长留存 · audit export --from/--to。
上游：packs/*.yaml retention_days · .aegis/config.yaml
下游：audit retain · export_bundle
"""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import yaml

from aegis_govern.config.packs import active_pack
from aegis_govern.core.project import ProjectContext


@dataclass
class RetentionPolicy:
    retention_days: int
    mode: str  # archive | delete
    source: str  # pack | config | default


@dataclass
class RetentionReport:
    retention_days: int
    mode: str
    cutoff: str
    chain_before: int
    chain_kept: int
    chain_removed: int
    pdr_before: int
    pdr_kept: int
    pdr_removed: int
    archive_dir: str | None
    dry_run: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "retention_days": self.retention_days,
            "mode": self.mode,
            "cutoff": self.cutoff,
            "chain_before": self.chain_before,
            "chain_kept": self.chain_kept,
            "chain_removed": self.chain_removed,
            "pdr_before": self.pdr_before,
            "pdr_kept": self.pdr_kept,
            "pdr_removed": self.pdr_removed,
            "archive_dir": self.archive_dir,
            "dry_run": self.dry_run,
        }


def _now() -> datetime:
    return datetime.now(timezone.utc)


def parse_ts(ts: str | None) -> datetime | None:
    if not ts:
        return None
    raw = str(ts).strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    # allow date-only
    if len(raw) == 10 and raw[4] == "-" and raw[7] == "-":
        raw = raw + "T00:00:00+00:00"
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def load_retention_policy(ctx: ProjectContext) -> RetentionPolicy:
    days: int | None = None
    mode = "archive"
    source = "default"

    if ctx.config_file.is_file():
        data = yaml.safe_load(ctx.config_file.read_text(encoding="utf-8")) or {}
        if data.get("retention_days") is not None:
            days = int(data["retention_days"])
            source = "config"
        if data.get("retention_mode"):
            mode = str(data["retention_mode"]).strip().lower() or mode

    pack = active_pack(ctx)
    if pack is not None and days is None:
        raw = pack.raw.get("retention_days")
        if raw is not None:
            days = int(raw)
            source = "pack"
        if pack.raw.get("retention_mode"):
            mode = str(pack.raw["retention_mode"]).strip().lower() or mode

    if days is None:
        days = 365
        source = "default"
    if mode not in ("archive", "delete"):
        mode = "archive"
    return RetentionPolicy(retention_days=max(1, days), mode=mode, source=source)


def in_range(ts: str | None, *, from_ts: str | None, to_ts: str | None) -> bool:
    dt = parse_ts(ts)
    if dt is None:
        # undated rows kept on export unless both bounds set and we choose strict
        return from_ts is None and to_ts is None
    lo = parse_ts(from_ts) if from_ts else None
    hi = parse_ts(to_ts) if to_ts else None
    if lo and dt < lo:
        return False
    if hi and dt > hi:
        return False
    return True


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def apply_retention(ctx: ProjectContext, *, dry_run: bool = True) -> RetentionReport:
    policy = load_retention_policy(ctx)
    cutoff_dt = _now() - timedelta(days=policy.retention_days)
    cutoff = cutoff_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    evidence_dir = ctx.aegis_dir / "evidence"
    chain_path = evidence_dir / "chain.jsonl"
    pdr_path = evidence_dir / "pdr.jsonl"

    chain_rows = _read_jsonl(chain_path)
    pdr_rows = _read_jsonl(pdr_path)

    def _keep(row: dict[str, Any]) -> bool:
        dt = parse_ts(str(row.get("ts") or ""))
        if dt is None:
            return True
        return dt >= cutoff_dt

    chain_kept = [r for r in chain_rows if _keep(r)]
    chain_gone = [r for r in chain_rows if not _keep(r)]
    pdr_kept = [r for r in pdr_rows if _keep(r)]
    pdr_gone = [r for r in pdr_rows if not _keep(r)]

    archive_dir: str | None = None
    if not dry_run and (chain_gone or pdr_gone):
        if policy.mode == "archive":
            stamp = _now().strftime("%Y%m%dT%H%M%SZ")
            dest = ctx.aegis_dir / "archives" / f"retention-{stamp}"
            dest.mkdir(parents=True, exist_ok=True)
            if chain_gone:
                _write_jsonl(dest / "chain.jsonl", chain_gone)
            if pdr_gone:
                _write_jsonl(dest / "pdr.jsonl", pdr_gone)
            (dest / "manifest.json").write_text(
                json.dumps(
                    {
                        "cutoff": cutoff,
                        "mode": policy.mode,
                        "chain_removed": len(chain_gone),
                        "pdr_removed": len(pdr_gone),
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
            archive_dir = str(dest)
        _write_jsonl(chain_path, chain_kept)
        _write_jsonl(pdr_path, pdr_kept)
        # touch marker so evidence knows retention ran
        marker = evidence_dir / "retention-last.json"
        marker.write_text(
            json.dumps(
                {
                    "cutoff": cutoff,
                    "mode": policy.mode,
                    "ran_at": _now().strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "archive_dir": archive_dir,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
    elif not dry_run and policy.mode == "delete" and not (chain_gone or pdr_gone):
        pass

    return RetentionReport(
        retention_days=policy.retention_days,
        mode=policy.mode,
        cutoff=cutoff,
        chain_before=len(chain_rows),
        chain_kept=len(chain_kept),
        chain_removed=len(chain_gone),
        pdr_before=len(pdr_rows),
        pdr_kept=len(pdr_kept),
        pdr_removed=len(pdr_gone),
        archive_dir=archive_dir,
        dry_run=dry_run,
    )


def purge_archive(ctx: ProjectContext, archive_rel: str) -> None:
    """危险操作：物理删除某次 archive（需调用方确认）。"""
    path = Path(archive_rel)
    if not path.is_absolute():
        path = ctx.root / path
    if path.is_dir() and ctx.aegis_dir in path.parents:
        shutil.rmtree(path)

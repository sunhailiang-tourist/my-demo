"""
Agent 公共缓存路径：R8/R9 等纯临时产物不再落在批次「举一反三」目录。

布局：
  .cache/r8/{batch_key}/
  .cache/r9/{batch_key}/

批次侧仍保留交付资产：JSON / PDF / figures / _huohua / _recog（审计证据）。
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE_ROOT = ROOT / ".cache"


def batch_cache_key(batch_path: Path) -> str:
    """从批次 JSON 路径得到稳定键，如 数学_七上_第二单元_260910。"""
    p = batch_path.resolve()
    parts = list(p.parts)
    if "举一反三" in parts:
        i = parts.index("举一反三")
        key_parts = parts[max(0, i - 4) : i]
        if key_parts:
            return "_".join(key_parts)
    if "workspace" in parts:
        i = parts.index("workspace")
        rest = parts[i + 1 : -1]  # drop filename
        if rest:
            return "_".join(rest[-4:] if len(rest) > 4 else rest)
    return p.stem.replace(" ", "_")


def cache_dir(kind: str, batch_path: Path, *, create: bool = True) -> Path:
    """kind: r8 | r9 | …"""
    out = CACHE_ROOT / kind / batch_cache_key(batch_path)
    if create:
        out.mkdir(parents=True, exist_ok=True)
    return out


def legacy_batch_tmp(batch_path: Path, name: str) -> Path:
    """旧路径（批次内），仅用于兼容读/清理。"""
    return batch_path.parent / name

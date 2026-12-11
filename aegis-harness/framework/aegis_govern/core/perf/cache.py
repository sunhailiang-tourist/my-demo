"""mtime 感知 YAML / 项目级 memo 缓存（P0）。

避免每次 PolicyEngine 判决重复读 config.yaml / profile.yaml。
"""

from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import Any, Callable, TypeVar

import yaml

T = TypeVar("T")

_lock = threading.RLock()
_yaml_cache: dict[str, tuple[int, int, dict[str, Any]]] = {}
_memo_cache: dict[str, tuple[tuple[Any, ...], Any]] = {}


def _stat_pair(path: Path) -> tuple[int, int]:
    try:
        st = path.stat()
        return st.st_mtime_ns, st.st_size
    except OSError:
        return -1, -1


def read_yaml(path: Path) -> dict[str, Any]:
    """读取 YAML 映射；文件不存在返回 {}。"""
    if not path.is_file():
        return {}
    mtime_ns, size = _stat_pair(path)
    key = str(path.resolve())
    with _lock:
        hit = _yaml_cache.get(key)
        if hit is not None and hit[0] == mtime_ns and hit[1] == size:
            return hit[2]
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    data = raw if isinstance(raw, dict) else {}
    with _lock:
        _yaml_cache[key] = (mtime_ns, size, data)
    return data


def invalidate_path(path: Path) -> None:
    with _lock:
        _yaml_cache.pop(str(path.resolve()), None)


def invalidate_project(ctx: Any) -> None:
    """config / profile 变更后调用。"""
    invalidate_path(ctx.config_file)
    try:
        invalidate_path(ctx.profile_dir() / "profile.yaml")
    except OSError:
        pass
    root = str(ctx.root.resolve())
    with _lock:
        dead = [k for k in _memo_cache if k.startswith(root + ":")]
        for k in dead:
            del _memo_cache[k]


def project_memo(ctx: Any, namespace: str, key_parts: tuple[Any, ...], factory: Callable[[], T]) -> T:
    """按项目根 + namespace + 额外 key（如 env）缓存工厂结果。"""
    cfg_mtime = _stat_pair(ctx.config_file)
    prof = ctx.profile_dir() / "profile.yaml"
    prof_mtime = _stat_pair(prof)
    cache_key = (
        f"{ctx.root.resolve()}:{namespace}:{key_parts}:{cfg_mtime}:{prof_mtime}"
    )
    with _lock:
        hit = _memo_cache.get(cache_key)
        if hit is not None and hit[0] == key_parts:
            return hit[1]  # type: ignore[return-value]
    value = factory()
    with _lock:
        _memo_cache[cache_key] = (key_parts, value)
    return value


def env_trust_key() -> tuple[str, str]:
    return (
        os.environ.get("AEGIS_TRUST_SCORE", ""),
        os.environ.get("AEGIS_DELEGATION_SCOPE", ""),
    )

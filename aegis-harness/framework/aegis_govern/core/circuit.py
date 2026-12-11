"""级联熔断 · 预算 · blast-radius（H5）。

作用：限制单会话调用次数/路径扇出；超限 fail-closed。
业务关联：ASI08 · AGT SRE circuit breaker。
上游：.aegis/circuit.yaml · AEGIS_CIRCUIT_*
下游：PolicyEngine · CLI circuit
"""

from __future__ import annotations

import atexit
import json
import os
import threading
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from aegis_govern.core.perf.cache import project_memo, read_yaml
from aegis_govern.core.project import ProjectContext

_FLUSH_EVERY = int(os.environ.get("AEGIS_CIRCUIT_FLUSH_EVERY", "16"))
_FLUSH_SEC = float(os.environ.get("AEGIS_CIRCUIT_FLUSH_SEC", "0.05"))

_lock = threading.RLock()
_mem: dict[str, tuple[CircuitState, int, float]] = {}


@dataclass
class CircuitPolicy:
    max_writes_per_session: int = 200
    max_distinct_paths: int = 80
    max_denies_before_halt_hint: int = 20
    enforce: bool = False


@dataclass
class CircuitState:
    writes: int = 0
    denies: int = 0
    paths: list[str] = field(default_factory=list)
    tripped: bool = False
    reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _root_key(ctx: ProjectContext) -> str:
    return str(ctx.root.resolve())


def _state_path(ctx: ProjectContext) -> Path:
    return ctx.aegis_dir / "runtime" / "circuit_state.json"


def load_circuit_policy(ctx: ProjectContext) -> CircuitPolicy:
    def _load() -> CircuitPolicy:
        path = ctx.aegis_dir / "circuit.yaml"
        data: dict[str, Any] = {}
        if path.is_file():
            data = read_yaml(path)
        elif ctx.config_file.is_file():
            cfg = read_yaml(ctx.config_file)
            data = cfg.get("circuit") or {}
        if not isinstance(data, dict):
            data = {}
        env_enforce = os.environ.get("AEGIS_CIRCUIT_ENFORCE", "").lower() in (
            "1",
            "true",
            "yes",
        )
        return CircuitPolicy(
            max_writes_per_session=int(data.get("max_writes_per_session") or 200),
            max_distinct_paths=int(data.get("max_distinct_paths") or 80),
            max_denies_before_halt_hint=int(data.get("max_denies_before_halt_hint") or 20),
            enforce=bool(data.get("enforce", False)) or env_enforce,
        )

    return project_memo(ctx, "circuit_policy", (), _load)


def _load_disk_state(ctx: ProjectContext) -> CircuitState:
    path = _state_path(ctx)
    if not path.is_file():
        return CircuitState()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return CircuitState(
            writes=int(data.get("writes") or 0),
            denies=int(data.get("denies") or 0),
            paths=list(data.get("paths") or []),
            tripped=bool(data.get("tripped")),
            reason=str(data.get("reason") or ""),
        )
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        return CircuitState()


def read_circuit(ctx: ProjectContext) -> CircuitState:
    key = _root_key(ctx)
    with _lock:
        hit = _mem.get(key)
        if hit is not None:
            return hit[0]
    return _load_disk_state(ctx)


def write_circuit(ctx: ProjectContext, state: CircuitState) -> Path:
    path = _state_path(ctx)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = state.to_dict()
    payload["ts"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    key = _root_key(ctx)
    with _lock:
        dirty = _mem.get(key, (state, 0, time.perf_counter()))[1]
        _mem[key] = (state, dirty, time.perf_counter())
    return path


def flush_circuit(ctx: ProjectContext) -> None:
    key = _root_key(ctx)
    with _lock:
        hit = _mem.get(key)
        if hit is None:
            return
        state, _, _ = hit
        _mem[key] = (state, 0, time.perf_counter())
    write_circuit(ctx, state)


def reset_circuit(ctx: ProjectContext) -> CircuitState:
    state = CircuitState()
    write_circuit(ctx, state)
    key = _root_key(ctx)
    with _lock:
        _mem[key] = (state, 0, time.perf_counter())
    return state


def record_write_attempt(ctx: ProjectContext, path: str, *, denied: bool) -> CircuitState:
    pol = load_circuit_policy(ctx)
    key = _root_key(ctx)
    with _lock:
        hit = _mem.get(key)
        if hit is not None:
            state = hit[0]
        else:
            state = _load_disk_state(ctx)
        if denied:
            state.denies += 1
        else:
            state.writes += 1
            if path and path not in state.paths:
                state.paths.append(path)
        if pol.enforce:
            if state.writes > pol.max_writes_per_session:
                state.tripped = True
                state.reason = f"max_writes_per_session={pol.max_writes_per_session}"
            elif len(state.paths) > pol.max_distinct_paths:
                state.tripped = True
                state.reason = f"max_distinct_paths={pol.max_distinct_paths}"
        dirty = (hit[1] if hit else 0) + 1
        last_flush = hit[2] if hit else time.perf_counter()
        now = time.perf_counter()
        _mem[key] = (state, dirty, last_flush)
        need_flush = (
            dirty >= _FLUSH_EVERY
            or state.tripped
            or (now - last_flush) >= _FLUSH_SEC
        )
    if need_flush:
        flush_circuit(ctx)
    return state


def circuit_blocks(ctx: ProjectContext) -> list[str]:
    pol = load_circuit_policy(ctx)
    if not pol.enforce:
        return []
    state = read_circuit(ctx)
    if state.tripped:
        return [f"circuit_tripped: {state.reason}"]
    return []


def _flush_all_mem() -> None:
    with _lock:
        roots = list(_mem.keys())
    # roots are str paths; we cannot flush without ctx — best-effort skip


atexit.register(_flush_all_mem)

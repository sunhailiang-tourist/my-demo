"""PDR（Policy Decision Record）append-only 落盘。

作用：pdr 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import hashlib
import json
import threading
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from aegis_govern.core.interceptor.types import Action, Decision, Verdict
from aegis_govern.core.project import ProjectContext

_lock = threading.RLock()
_index_cache: dict[str, dict[str, int]] = {}


@dataclass
class PDR:
    id: str
    ts: str
    verdict: str
    action_type: str
    policy_id: str
    reason: str
    input_hash: str
    ceremony_tier: str
    lane: str
    ft_codes: list[str] = field(default_factory=list)
    path: str | None = None
    human_principal: str | None = None
    agent_id: str | None = None
    delegation_scope: str | None = None
    session_id: str | None = None
    required_stamp: str | None = None
    next_hint: str | None = None
    adapter: str | None = None
    # Evidence / Art.12 子集扩展字段
    plan_ref: str | None = None
    ac_ref: str | None = None
    override_kind: str | None = None

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, sort_keys=True)


class PDRStore:
    """`.aegis/evidence/pdr.jsonl` append-only + 字节偏移索引（P2）。"""

    def __init__(self, ctx: ProjectContext) -> None:
        self.ctx = ctx
        self.path = ctx.aegis_dir / "evidence" / "pdr.jsonl"
        self.index_path = ctx.aegis_dir / "evidence" / "pdr.idx.json"

    def _cache_key(self) -> str:
        return str(self.path.resolve())

    def _load_index(self) -> dict[str, int]:
        key = self._cache_key()
        with _lock:
            if key in _index_cache:
                return _index_cache[key]
        if not self.index_path.is_file():
            return {}
        try:
            data = json.loads(self.index_path.read_text(encoding="utf-8"))
            idx = data.get("offsets") or {}
            if isinstance(idx, dict):
                out = {str(k): int(v) for k, v in idx.items()}
                with _lock:
                    _index_cache[key] = out
                return out
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            pass
        return {}

    def _save_index(self, idx: dict[str, int]) -> None:
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"schema": "aegis.pdr.idx.v1", "offsets": idx}
        self.index_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        with _lock:
            _index_cache[self._cache_key()] = dict(idx)

    def append(self, pdr: PDR) -> PDR:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        line = pdr.to_json() + "\n"
        offset = self.path.stat().st_size if self.path.is_file() else 0
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(line)
        idx = self._load_index()
        idx[pdr.id] = offset
        self._save_index(idx)
        return pdr

    def _read_at_offset(self, offset: int) -> dict[str, Any] | None:
        if not self.path.is_file():
            return None
        with self.path.open("rb") as fh:
            fh.seek(offset)
            raw = fh.readline()
        if not raw:
            return None
        return json.loads(raw.decode("utf-8"))

    def get(self, pdr_id: str) -> PDR | None:
        idx = self._load_index()
        off = idx.get(pdr_id)
        if off is not None:
            data = self._read_at_offset(off)
            if data and data.get("id") == pdr_id:
                kwargs = {k: data.get(k) for k in PDR.__dataclass_fields__}
                if kwargs.get("ft_codes") is None:
                    kwargs["ft_codes"] = []
                return PDR(**kwargs)
        if not self.path.is_file():
            return None
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            data = json.loads(line)
            if data.get("id") == pdr_id:
                kwargs = {k: data.get(k) for k in PDR.__dataclass_fields__}
                if kwargs.get("ft_codes") is None:
                    kwargs["ft_codes"] = []
                return PDR(**kwargs)
        return None

    def latest(self, n: int = 20) -> list[PDR]:
        if not self.path.is_file():
            return []
        lines = [ln for ln in self.path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        out: list[PDR] = []
        for line in lines[-n:]:
            data = json.loads(line)
            kwargs = {k: data.get(k) for k in PDR.__dataclass_fields__}
            if kwargs.get("ft_codes") is None:
                kwargs["ft_codes"] = []
            out.append(PDR(**kwargs))
        return out


def input_hash(action: Action) -> str:
    payload = json.dumps(action.canonical(), ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def build_pdr(
    *,
    action: Action,
    decision: Decision,
    ceremony_tier: str,
    lane: str,
    human_principal: str | None,
    agent_id: str | None,
    delegation_scope: str | None,
    session_id: str | None,
    plan_ref: str | None = None,
    ac_ref: str | None = None,
    override_kind: str | None = None,
) -> PDR:
    meta = action.meta or {}
    return PDR(
        id=uuid.uuid4().hex[:16],
        ts=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        verdict=decision.verdict.value if isinstance(decision.verdict, Verdict) else str(decision.verdict),
        action_type=action.type.value,
        policy_id=decision.policy_id,
        reason=decision.reason,
        input_hash=input_hash(action),
        ceremony_tier=ceremony_tier,
        lane=lane,
        ft_codes=list(decision.ft_codes),
        path=action.path,
        human_principal=human_principal,
        agent_id=agent_id or action.agent,
        delegation_scope=delegation_scope,
        session_id=session_id,
        required_stamp=decision.required_stamp,
        next_hint=decision.next_hint,
        adapter=action.adapter,
        plan_ref=plan_ref or (str(meta["plan_ref"]) if meta.get("plan_ref") else None),
        ac_ref=ac_ref or (str(meta["ac_ref"]) if meta.get("ac_ref") else None),
        override_kind=override_kind
        or (str(meta["override_kind"]) if meta.get("override_kind") else None),
    )


def explain_pdr(pdr: PDR) -> str:
    lines = [
        f"PDR {pdr.id}",
        f"  time:     {pdr.ts}",
        f"  verdict:  {pdr.verdict}",
        f"  action:   {pdr.action_type} path={pdr.path}",
        f"  policy:   {pdr.policy_id}",
        f"  reason:   {pdr.reason}",
        f"  tier:     {pdr.ceremony_tier}  lane={pdr.lane}",
        f"  human:    {pdr.human_principal}",
        f"  agent:    {pdr.agent_id}",
    ]
    if pdr.ft_codes:
        lines.append(f"  ft_codes: {', '.join(pdr.ft_codes)}")
    if pdr.required_stamp:
        lines.append(f"  need:     {pdr.required_stamp}")
    if pdr.next_hint:
        lines.append(f"  next:     {pdr.next_hint}")
    return "\n".join(lines)


def pdr_to_dict(pdr: PDR) -> dict[str, Any]:
    return asdict(pdr)

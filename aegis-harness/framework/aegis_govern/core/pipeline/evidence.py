"""Tamper-evident 证据 hash chain（Evidence v3 · 身份 · session · 可选签名）。

作用：append-only SHA-256 链；绑定 human/agent/session；regulated 可 HMAC 签名。
业务关联：audit export/reconstruct · certify · Art.12 取证。
上游：gate / halt / audit / override
下游：.aegis/evidence/chain.jsonl · exports/
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from aegis_govern.core.ceremony import load_policy
from aegis_govern.core.identity import resolve_identity
from aegis_govern.core.pipeline.retention import in_range
from aegis_govern.core.pipeline.signing import load_or_create_key, sign_payload, verify_signature
from aegis_govern.core.project import ProjectContext

EVIDENCE_VERSION = "3"

GENESIS = "genesis"


@dataclass(frozen=True)
class ChainEntry:
    seq: int
    prev: str
    hash: str
    kind: str
    relpath: str
    ts: str
    meta: dict[str, str]

    def to_json(self) -> str:
        return json.dumps(
            {
                "seq": self.seq,
                "prev": self.prev,
                "hash": self.hash,
                "kind": self.kind,
                "relpath": self.relpath,
                "ts": self.ts,
                "meta": self.meta,
            },
            ensure_ascii=False,
            sort_keys=True,
        )


class EvidenceChain:
    """Append-only SHA-256 链 · 存于 .aegis/evidence/chain.jsonl。"""

    _tail_cache: dict[str, tuple[int, str, int]] = {}

    def __init__(self, ctx: ProjectContext) -> None:
        self.ctx = ctx
        self.chain_dir = ctx.aegis_dir / "evidence"
        self.chain_file = self.chain_dir / "chain.jsonl"

    def _cache_key(self) -> str:
        return str(self.chain_file.resolve())

    def _ensure_dir(self) -> None:
        self.chain_dir.mkdir(parents=True, exist_ok=True)

    def _read_tail(self) -> tuple[int, str]:
        """O(1) 读最后一行 hash（P1 tail cache）。"""
        key = self._cache_key()
        if self.chain_file.is_file():
            st = self.chain_file.stat()
            cached = self._tail_cache.get(key)
            if cached and cached[2] == st.st_mtime_ns:
                return cached[0], cached[1]
        if not self.chain_file.is_file():
            return 0, GENESIS
        last_line = ""
        with self.chain_file.open("rb") as fh:
            fh.seek(0, 2)
            pos = fh.tell()
            if pos == 0:
                return 0, GENESIS
            chunk = min(pos, 8192)
            fh.seek(pos - chunk)
            data = fh.read(chunk).decode("utf-8", errors="replace")
            lines = [ln for ln in data.splitlines() if ln.strip()]
            if lines:
                last_line = lines[-1]
        if not last_line:
            return 0, GENESIS
        entry = json.loads(last_line)
        seq = int(entry["seq"])
        prev_hash = str(entry["hash"])
        if self.chain_file.is_file():
            self._tail_cache[key] = (seq, prev_hash, self.chain_file.stat().st_mtime_ns)
        return seq, prev_hash

    def _invalidate_tail(self) -> None:
        self._tail_cache.pop(self._cache_key(), None)

    def _read_entries(self) -> list[ChainEntry]:
        if not self.chain_file.is_file():
            return []
        entries: list[ChainEntry] = []
        for line in self.chain_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            data = json.loads(line)
            entries.append(
                ChainEntry(
                    seq=int(data["seq"]),
                    prev=str(data["prev"]),
                    hash=str(data["hash"]),
                    kind=str(data["kind"]),
                    relpath=str(data["relpath"]),
                    ts=str(data["ts"]),
                    meta={str(k): str(v) for k, v in (data.get("meta") or {}).items()},
                )
            )
        return entries

    @staticmethod
    def content_digest(content: str | bytes) -> str:
        if isinstance(content, str):
            content = content.encode("utf-8")
        return hashlib.sha256(content).hexdigest()

    def _compute_hash(self, *, prev: str, kind: str, relpath: str, digest: str, ts: str) -> str:
        payload = f"{prev}|{kind}|{relpath}|{digest}|{ts}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def _sign_payload(self, *, prev: str, kind: str, relpath: str, digest: str, ts: str) -> str:
        return f"{prev}|{kind}|{relpath}|{digest}|{ts}"

    def append(
        self,
        *,
        kind: str,
        relpath: str,
        content: str | bytes | None = None,
        digest: str | None = None,
        meta: dict[str, str] | None = None,
        sign: bool | None = None,
    ) -> ChainEntry:
        self._ensure_dir()
        seq, prev = self._read_tail()
        seq += 1
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if digest is None:
            if content is None:
                digest = hashlib.sha256(relpath.encode()).hexdigest()
            else:
                digest = self.content_digest(content)
        meta = dict(meta or {})
        meta.setdefault("content_digest", digest)

        # Evidence v3 identity + Art.12 常用键（调用方可覆盖）
        from aegis_govern.core.pipeline.session import ensure_session

        ensure_session(self.ctx)
        ident = resolve_identity(self.ctx)
        if ident.human_principal:
            meta.setdefault("human_principal", ident.human_principal)
        if ident.agent_id:
            meta.setdefault("agent_id", ident.agent_id)
        if ident.delegation_scope:
            meta.setdefault("delegation_scope", ident.delegation_scope)
        if ident.session_id:
            meta.setdefault("session_id", ident.session_id)
        meta.setdefault("lane", self.ctx.lane)
        meta.setdefault("evidence_version", EVIDENCE_VERSION)

        policy = load_policy(self.ctx)
        do_sign = sign if sign is not None else policy.require_evidence_sign
        if do_sign:
            key = load_or_create_key(self.ctx)
            payload = self._sign_payload(
                prev=prev, kind=kind, relpath=relpath, digest=digest, ts=ts
            )
            meta["signature"] = sign_payload(key, payload)
            meta["signature_alg"] = "hmac-sha256"

        h = self._compute_hash(prev=prev, kind=kind, relpath=relpath, digest=digest, ts=ts)
        entry = ChainEntry(
            seq=seq,
            prev=prev,
            hash=h,
            kind=kind,
            relpath=relpath,
            ts=ts,
            meta=meta,
        )
        with self.chain_file.open("a", encoding="utf-8") as fh:
            fh.write(entry.to_json() + "\n")
        key = self._cache_key()
        if self.chain_file.is_file():
            self._tail_cache[key] = (seq, h, self.chain_file.stat().st_mtime_ns)
        from aegis_govern.core.pipeline.merkle import note_chain_leaf

        note_chain_leaf(self.ctx, h)
        return entry

    def verify(
        self,
        *,
        require_signatures: bool | None = None,
        strict: bool = False,
        max_future_skew_sec: int = 300,
    ) -> list[str]:
        """重算链 · 返回错误列表（空=完整）。

        strict=True：强制签名 + 时间单调/未来漂移 + .gates stamp 引用可核验。
        """
        self._invalidate_tail()
        errors: list[str] = []
        prev = GENESIS
        policy = load_policy(self.ctx)
        need_sig = (
            True
            if strict
            else (
                require_signatures
                if require_signatures is not None
                else policy.require_evidence_sign
            )
        )
        key = None
        if need_sig:
            try:
                key = load_or_create_key(self.ctx)
            except OSError as exc:
                errors.append(f"cannot load evidence key: {exc}")
                return errors

        last_ts: datetime | None = None
        now = datetime.now(timezone.utc)

        for i, entry in enumerate(self._read_entries(), start=1):
            if entry.seq != i:
                errors.append(f"seq mismatch at line {i}: expected {i} got {entry.seq}")
            if entry.prev != prev:
                errors.append(f"prev mismatch at seq {entry.seq}: expected {prev} got {entry.prev}")
            digest = entry.meta.get("content_digest")
            if digest:
                expected = self._compute_hash(
                    prev=entry.prev,
                    kind=entry.kind,
                    relpath=entry.relpath,
                    digest=digest,
                    ts=entry.ts,
                )
                if entry.hash != expected:
                    errors.append(f"hash mismatch at seq {entry.seq}")
            if need_sig and key is not None:
                sig = entry.meta.get("signature")
                if not sig:
                    errors.append(f"missing signature at seq {entry.seq}")
                else:
                    payload = self._sign_payload(
                        prev=entry.prev,
                        kind=entry.kind,
                        relpath=entry.relpath,
                        digest=str(digest or ""),
                        ts=entry.ts,
                    )
                    if not verify_signature(key, payload, sig):
                        errors.append(f"bad signature at seq {entry.seq}")

            if strict:
                ts = self._parse_ts(entry.ts)
                if ts is None:
                    errors.append(f"bad timestamp at seq {entry.seq}: {entry.ts!r}")
                else:
                    if last_ts is not None and ts < last_ts:
                        errors.append(
                            f"clock rewind at seq {entry.seq}: {entry.ts} < {last_ts.strftime('%Y-%m-%dT%H:%M:%SZ')}"
                        )
                    if ts > now and (ts - now).total_seconds() > max_future_skew_sec:
                        errors.append(f"future skew at seq {entry.seq}: {entry.ts}")
                    last_ts = ts
                errors.extend(self._strict_stamp_ref_errors(entry))

            prev = entry.hash
        return errors

    @staticmethod
    def _parse_ts(raw: str) -> datetime | None:
        text = (raw or "").strip()
        if not text:
            return None
        try:
            if text.endswith("Z"):
                text = text[:-1] + "+00:00"
            dt = datetime.fromisoformat(text)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)
        except ValueError:
            return None

    def _strict_stamp_ref_errors(self, entry: ChainEntry) -> list[str]:
        """严格模式：stamp 类条目的 relpath 必须存在且 content_digest 匹配。"""
        kind = entry.kind or ""
        rel = entry.relpath or ""
        if not (kind.startswith("stamp:") or rel.endswith(".ok") or "/.gates/" in rel.replace("\\", "/")):
            return []
        path = self.ctx.root / rel
        if not path.is_file():
            return [f"forged/missing stamp ref at seq {entry.seq}: {rel}"]
        digest = entry.meta.get("content_digest")
        if not digest:
            return [f"stamp ref missing content_digest at seq {entry.seq}"]
        live = self.content_digest(path.read_text(encoding="utf-8"))
        if live != digest:
            return [f"stamp content mismatch at seq {entry.seq}: {rel}"]
        return []

    def export_bundle(
        self,
        out_dir: Path,
        *,
        from_ts: str | None = None,
        to_ts: str | None = None,
        session_id: str | None = None,
    ) -> Path:
        """导出 audit bundle：chain + PDR + pipeline + stamps（可按时间/session 过滤）。"""
        out_dir.mkdir(parents=True, exist_ok=True)
        bundle = out_dir / f"audit-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
        bundle.mkdir(parents=True, exist_ok=True)

        def _chain_match(data: dict) -> bool:
            meta = data.get("meta") or {}
            if session_id and str(meta.get("session_id") or "") != session_id:
                return False
            return in_range(str(data.get("ts") or ""), from_ts=from_ts, to_ts=to_ts)

        def _pdr_match(data: dict) -> bool:
            if session_id and str(data.get("session_id") or "") != session_id:
                return False
            return in_range(str(data.get("ts") or ""), from_ts=from_ts, to_ts=to_ts)

        if self.chain_file.is_file():
            kept: list[str] = []
            for line in self.chain_file.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                data = json.loads(line)
                if from_ts or to_ts or session_id:
                    if not _chain_match(data):
                        continue
                kept.append(json.dumps(data, ensure_ascii=False, sort_keys=True))
            (bundle / "chain.jsonl").write_text("\n".join(kept) + ("\n" if kept else ""), encoding="utf-8")

        pdr_file = self.chain_dir / "pdr.jsonl"
        if pdr_file.is_file():
            pdr_lines: list[str] = []
            pdr_index: list[dict[str, str]] = []
            for line in pdr_file.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                data = json.loads(line)
                if from_ts or to_ts or session_id:
                    if not _pdr_match(data):
                        continue
                pdr_lines.append(json.dumps(data, ensure_ascii=False, sort_keys=True))
                pdr_index.append(
                    {
                        "id": str(data.get("id") or ""),
                        "verdict": str(data.get("verdict") or ""),
                        "action_type": str(data.get("action_type") or ""),
                        "path": str(data.get("path") or ""),
                        "ts": str(data.get("ts") or ""),
                        "session_id": str(data.get("session_id") or ""),
                        "human_principal": str(data.get("human_principal") or ""),
                        "plan_ref": str(data.get("plan_ref") or ""),
                        "ac_ref": str(data.get("ac_ref") or ""),
                    }
                )
            (bundle / "pdr.jsonl").write_text(
                "\n".join(pdr_lines) + ("\n" if pdr_lines else ""), encoding="utf-8"
            )
            (bundle / "pdr-index.json").write_text(
                json.dumps(pdr_index, indent=2, ensure_ascii=False), encoding="utf-8"
            )

        if session_id:
            from aegis_govern.core.pipeline.reconstruct import reconstruct, write_reconstruct_artifact

            report = reconstruct(self.ctx, session_id)
            (bundle / "timeline.json").write_text(
                json.dumps(report.to_dict(), indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            write_reconstruct_artifact(self.ctx, report)

        try:
            from aegis_govern.core.pipeline.aibom import build_aibom, write_aibom

            bom = build_aibom(self.ctx)
            write_aibom(self.ctx, bom)
            (bundle / "aibom.json").write_text(
                json.dumps(bom.to_dict(), indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
        except Exception:  # noqa: BLE001 — export 不因 aibom 失败中断
            pass

        index: list[dict[str, str]] = []
        pipeline = self.ctx.pipeline_dir
        if pipeline.is_dir():
            for path in sorted(pipeline.rglob("*")):
                if path.is_file():
                    rel = self.ctx.rel(path)
                    index.append(
                        {
                            "relpath": rel,
                            "sha256": self.content_digest(path.read_bytes()),
                            "size": str(path.stat().st_size),
                        }
                    )
        (bundle / "pipeline-index.json").write_text(
            json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        stamps_dir = self.ctx.gates_dir
        if stamps_dir.is_dir():
            stamp_snap = bundle / "stamps"
            stamp_snap.mkdir(exist_ok=True)
            for stamp in stamps_dir.glob("*.ok"):
                (stamp_snap / stamp.name).write_text(
                    stamp.read_text(encoding="utf-8"), encoding="utf-8"
                )

        from aegis_govern.core.ceremony import load_tier
        from aegis_govern.core.pipeline.retention import load_retention_policy

        ret = load_retention_policy(self.ctx)
        manifest = {
            "root": str(self.ctx.root),
            "profile": self.ctx.profile,
            "pipeline_dir": self.ctx.pipeline_relpath,
            "ceremony_tier": load_tier(self.ctx).value,
            "lane": self.ctx.lane,
            "evidence_version": EVIDENCE_VERSION,
            "filter": {
                "from_ts": from_ts,
                "to_ts": to_ts,
                "session_id": session_id,
            },
            "retention_days": ret.retention_days,
            "retention_mode": ret.mode,
            "chain_verify_errors": self.verify(),
            "exported_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        (bundle / "manifest.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        digest = self.content_digest((bundle / "manifest.json").read_text(encoding="utf-8"))
        self.append(kind="audit_export", relpath=self.ctx.rel(bundle), digest=digest)
        return bundle

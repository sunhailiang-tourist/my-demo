"""Runtime Port — 运行时共生抽象（不自研沙箱）。

作用：探测宿主是否提供 sandbox / 网络策略 / kill switch；Aegis 只证明委托存在。
业务关联：OWASP ASI05 Delegated · certify · regulated Pack。
上游：Cursor / Claude / CI / AGT 状态文件或环境变量
下游：PolicyEngine · CLI runtime check · coverage Delegated
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Protocol

import yaml

from aegis_govern.core.perf.cache import project_memo, read_yaml
from aegis_govern.core.project import ProjectContext


@dataclass
class RuntimePresence:
    """一次 Runtime Port 探测结果。"""

    sandbox: bool | None  # True/False/None=unknown
    network_policy: str  # restricted | open | unknown
    policy_engine: bool  # Aegis 控制面是否在场
    kill_switch: bool  # halt 可用
    host: str  # cursor | claude | ci | agt | unknown
    details: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        return d


@dataclass(frozen=True)
class RuntimePolicy:
    require_sandbox: bool
    missing_sandbox: str  # warn | deny
    source: str


class RuntimePort(Protocol):
    name: str

    def check(self) -> RuntimePresence: ...


def load_runtime_policy(ctx: ProjectContext) -> RuntimePolicy:
    from aegis_govern.config.packs import active_pack

    pack = active_pack(ctx)
    pack_id = pack.id if pack is not None else ""

    def _load() -> RuntimePolicy:
        require = False
        missing = "warn"
        source = "default"
        if ctx.config_file.is_file():
            data = read_yaml(ctx.config_file)
            rt = data.get("runtime") or {}
            if isinstance(rt, dict):
                if "require_sandbox" in rt:
                    require = bool(rt["require_sandbox"])
                    source = "config"
                if rt.get("missing_sandbox"):
                    missing = str(rt["missing_sandbox"]).strip().lower()
                    source = "config"
        if pack is not None:
            raw = pack.raw.get("runtime") or {}
            if isinstance(raw, dict):
                if "require_sandbox" in raw and source == "default":
                    require = bool(raw["require_sandbox"])
                    source = "pack"
                if raw.get("missing_sandbox") and source in ("default", "pack"):
                    missing = str(raw["missing_sandbox"]).strip().lower()
                    if source == "default":
                        source = "pack"
            if pack.ceremony_tier == "regulated" and source == "default":
                require = True
                missing = missing if missing in ("warn", "deny") else "warn"
                source = "pack_default"
        if missing not in ("warn", "deny"):
            missing = "warn"
        return RuntimePolicy(require_sandbox=require, missing_sandbox=missing, source=source)

    return project_memo(ctx, "runtime_policy", (pack_id,), _load)


def _truthy(raw: str | None) -> bool | None:
    if raw is None or not str(raw).strip():
        return None
    v = str(raw).strip().lower()
    if v in ("1", "true", "yes", "on", "restricted", "sandboxed"):
        return True
    if v in ("0", "false", "no", "off", "open", "unsandboxed"):
        return False
    return None


class EnvRuntimePort:
    """通用环境变量探测（所有宿主可用）。"""

    name = "env"

    def __init__(self, ctx: ProjectContext) -> None:
        self.ctx = ctx

    def check(self) -> RuntimePresence:
        details: dict[str, str] = {}
        sandbox = _truthy(os.environ.get("AEGIS_RUNTIME_SANDBOX"))
        if sandbox is not None:
            details["AEGIS_RUNTIME_SANDBOX"] = os.environ.get("AEGIS_RUNTIME_SANDBOX", "")
        net = os.environ.get("AEGIS_RUNTIME_NETWORK", "").strip().lower()
        if not net:
            net = "unknown"
        elif net not in ("restricted", "open", "unknown"):
            net = "restricted" if _truthy(net) else "open"

        host = "unknown"
        if os.environ.get("CURSOR_AGENT") or os.environ.get("CURSOR_TRACE_ID"):
            host = "cursor"
        elif os.environ.get("CLAUDE_CODE") or os.environ.get("CLAUDECODE"):
            host = "claude"
        elif os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS"):
            host = "ci"

        # workspace markers
        if (self.ctx.root / ".cursor").is_dir() and host == "unknown":
            host = "cursor"
            details["marker"] = ".cursor/"
        if os.environ.get("AEGIS_AGT_ENDPOINT") or os.environ.get("AEGIS_AGT_STATUS_FILE"):
            host = "agt"
            details["agt"] = "env"

        from aegis_govern.core.halt import halt_file

        kill = True  # Aegis always provides halt capability
        details["halt_file"] = str(halt_file(self.ctx).relative_to(self.ctx.root)) if self.ctx.aegis_dir.exists() else ".aegis/halt.json"

        return RuntimePresence(
            sandbox=sandbox,
            network_policy=net or "unknown",
            policy_engine=True,
            kill_switch=kill,
            host=host,
            details=details,
        )


class CursorRuntimePort:
    name = "cursor"

    def __init__(self, ctx: ProjectContext) -> None:
        self.ctx = ctx

    def check(self) -> RuntimePresence:
        base = EnvRuntimePort(self.ctx).check()
        details = dict(base.details)
        details["adapter"] = "cursor"
        sandbox = base.sandbox
        # Cursor sandbox often implied by agent session; still unknown unless env set
        if sandbox is None and (os.environ.get("CURSOR_AGENT") or (self.ctx.root / ".cursor").is_dir()):
            details["note"] = "cursor_host_detected_sandbox_unknown"
        net = base.network_policy
        if os.environ.get("CURSOR_NETWORK_DISABLED") in ("1", "true"):
            net = "restricted"
            sandbox = True if sandbox is None else sandbox
            details["CURSOR_NETWORK_DISABLED"] = "1"
        return RuntimePresence(
            sandbox=sandbox,
            network_policy=net,
            policy_engine=True,
            kill_switch=True,
            host="cursor",
            details=details,
        )


class ClaudeRuntimePort:
    name = "claude"

    def __init__(self, ctx: ProjectContext) -> None:
        self.ctx = ctx

    def check(self) -> RuntimePresence:
        base = EnvRuntimePort(self.ctx).check()
        details = dict(base.details)
        details["adapter"] = "claude"
        sandbox = base.sandbox
        if sandbox is None and (os.environ.get("CLAUDE_CODE") or os.environ.get("CLAUDECODE")):
            details["note"] = "claude_host_detected_sandbox_unknown"
        return RuntimePresence(
            sandbox=sandbox,
            network_policy=base.network_policy,
            policy_engine=True,
            kill_switch=True,
            host="claude",
            details=details,
        )


class CiRuntimePort:
    name = "ci"

    def __init__(self, ctx: ProjectContext) -> None:
        self.ctx = ctx

    def check(self) -> RuntimePresence:
        base = EnvRuntimePort(self.ctx).check()
        details = dict(base.details)
        details["adapter"] = "ci"
        # CI runners are typically isolated VMs; treat as sandboxed when CI=true unless contradicted
        sandbox = base.sandbox
        if sandbox is None and (os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS")):
            sandbox = True
            details["note"] = "ci_implied_sandbox"
        net = base.network_policy
        if net == "unknown" and os.environ.get("CI"):
            net = "restricted"
        return RuntimePresence(
            sandbox=sandbox,
            network_policy=net,
            policy_engine=True,
            kill_switch=True,
            host="ci",
            details=details,
        )


class AgtRuntimePort:
    """可选 AGT / 外部 Agent OS 薄适配：只读状态文件或环境，不 pip 依赖 AGT。"""

    name = "agt"

    def __init__(self, ctx: ProjectContext) -> None:
        self.ctx = ctx

    def check(self) -> RuntimePresence:
        details: dict[str, str] = {"adapter": "agt"}
        sandbox = _truthy(os.environ.get("AEGIS_AGT_SANDBOX"))
        net = os.environ.get("AEGIS_AGT_NETWORK", "unknown").strip().lower() or "unknown"
        status_path = os.environ.get("AEGIS_AGT_STATUS_FILE")
        if status_path:
            path = Path(status_path)
            if not path.is_absolute():
                path = self.ctx.root / path
            details["status_file"] = str(path)
            if path.is_file():
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError) as exc:
                    details["status_error"] = str(exc)
                    data = {}
                if "sandbox" in data and sandbox is None:
                    sandbox = bool(data["sandbox"])
                if data.get("network_policy"):
                    net = str(data["network_policy"])
                if data.get("kill_switch") is not None:
                    details["agt_kill_switch"] = str(bool(data["kill_switch"]))
            else:
                details["status_missing"] = "1"

        endpoint = os.environ.get("AEGIS_AGT_ENDPOINT")
        if endpoint:
            details["endpoint"] = endpoint

        return RuntimePresence(
            sandbox=sandbox,
            network_policy=net if net in ("restricted", "open", "unknown") else "unknown",
            policy_engine=True,
            kill_switch=True,
            host="agt",
            details=details,
        )


def detect_runtime(ctx: ProjectContext) -> RuntimePresence:
    """按宿主优先级合成一次 Presence（AGT > CI > Cursor > Claude > env）。"""
    env = EnvRuntimePort(ctx).check()
    if env.host == "agt" or os.environ.get("AEGIS_AGT_STATUS_FILE") or os.environ.get("AEGIS_AGT_ENDPOINT"):
        return AgtRuntimePort(ctx).check()
    if env.host == "ci" or os.environ.get("CI"):
        return CiRuntimePort(ctx).check()
    if env.host == "cursor" or (ctx.root / ".cursor").is_dir():
        return CursorRuntimePort(ctx).check()
    if env.host == "claude":
        return ClaudeRuntimePort(ctx).check()
    return env


def runtime_gate_decision(
    ctx: ProjectContext, presence: RuntimePresence | None = None
) -> tuple[str, str]:
    """返回 (verdict, reason)：allow | warn | deny。

    G3：优先看 attestation.json；无证明且 require_sandbox 时按 missing_sandbox。
    """
    policy = load_runtime_policy(ctx)
    presence = presence or detect_runtime(ctx)
    att = read_attestation(ctx)
    if att and att.get("sandbox") in ("1", "true", "True", True):
        return "allow", f"attested_sandbox host={att.get('host') or presence.host}"
    if not policy.require_sandbox:
        return "allow", f"runtime_ok host={presence.host}"
    if presence.sandbox is True:
        return "allow", f"sandbox_present host={presence.host}"
    msg = (
        f"runtime sandbox missing/unknown (host={presence.host}); "
        f"run `{ctx.cli_name} runtime attest` or set AEGIS_RUNTIME_SANDBOX=1"
    )
    if policy.missing_sandbox == "deny":
        return "deny", msg
    return "warn", msg


def write_attestation(ctx: ProjectContext, presence: RuntimePresence | None = None) -> Path:
    """落盘可核验的 runtime attestation（G3 + H3 rings）。"""
    import hashlib
    from datetime import datetime, timezone

    presence = presence or detect_runtime(ctx)
    # explicit env overrides unknown → attested claim
    if presence.sandbox is None and _truthy(os.environ.get("AEGIS_RUNTIME_SANDBOX")) is True:
        presence.sandbox = True
        presence.details = dict(presence.details)
        presence.details["attested_via"] = "AEGIS_RUNTIME_SANDBOX"

    ring = os.environ.get("AEGIS_RUNTIME_RING") or presence.details.get("ring")
    # AGT status file may carry ring
    status = os.environ.get("AEGIS_AGT_STATUS_FILE")
    if status and Path(status).is_file():
        try:
            data = json.loads(Path(status).read_text(encoding="utf-8"))
            if data.get("ring") is not None:
                ring = str(data["ring"])
            if data.get("privilege_ring") is not None:
                ring = str(data["privilege_ring"])
        except (OSError, json.JSONDecodeError):
            pass
    if ring is None and presence.sandbox is True:
        ring = "2"  # conventional: sandboxed userland ring
    if ring is None:
        ring = "unknown"

    out_dir = ctx.aegis_dir / "runtime"
    out_dir.mkdir(parents=True, exist_ok=True)
    payload: dict[str, Any] = {
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sandbox": bool(presence.sandbox) if presence.sandbox is not None else False,
        "sandbox_known": presence.sandbox is not None,
        "ring": str(ring),
        "ring_proven": str(ring) != "unknown" and (
            bool(status) or bool(os.environ.get("AEGIS_RUNTIME_RING"))
            or presence.details.get("attested_via") == "agt_status"
        ),
        "network_policy": presence.network_policy,
        "policy_engine": presence.policy_engine,
        "kill_switch": presence.kill_switch,
        "host": presence.host,
        "details": presence.details,
        "schema": "aegis.runtime.attestation.v2",
    }
    body = json.dumps({k: v for k, v in payload.items() if k != "digest"}, sort_keys=True)
    payload["digest"] = hashlib.sha256(body.encode()).hexdigest()
    path = out_dir / "attestation.json"
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def require_ring_errors(ctx: ProjectContext) -> list[str]:
    """H3：config.runtime.require_ring 时拒绝 unknown/unproven ring。"""
    policy = load_runtime_policy(ctx)
    require = False
    min_ring = None
    if ctx.config_file.is_file():
        data = yaml.safe_load(ctx.config_file.read_text(encoding="utf-8")) or {}
        rt = data.get("runtime") or {}
        if isinstance(rt, dict):
            require = bool(rt.get("require_ring", False))
            if rt.get("min_ring") is not None:
                min_ring = int(rt["min_ring"])
    if not require and not policy.require_sandbox:
        return []
    if not require:
        return []
    att = read_attestation(ctx)
    if not att:
        return ["require_ring: missing attestation — run runtime attest"]
    if str(att.get("ring") or "unknown") == "unknown":
        return ["require_ring: ring=unknown — set AEGIS_RUNTIME_RING or AGT status"]
    if not att.get("ring_proven"):
        return ["require_ring: ring not proven by host status/env"]
    if min_ring is not None:
        try:
            if int(att["ring"]) > min_ring:  # lower number = higher privilege typically 0=root
                # interpret: ring must be <= min_ring (more sandboxed)
                pass
            # For AGT-style: ring 3 = most restricted. Require ring >= min_ring if using that convention.
            # We document: higher ring number = more restricted. require ring >= min_ring.
            if int(att["ring"]) < min_ring:
                return [f"require_ring: ring={att['ring']} < min_ring={min_ring}"]
        except (TypeError, ValueError):
            return ["require_ring: ring not numeric"]
    return []


def read_attestation(ctx: ProjectContext) -> dict[str, Any] | None:
    path = ctx.aegis_dir / "runtime" / "attestation.json"
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def verify_attestation(ctx: ProjectContext) -> list[str]:
    import hashlib

    data = read_attestation(ctx)
    if not data:
        return ["missing runtime attestation — run aegisctl runtime attest"]
    digest = data.get("digest")
    body = json.dumps({k: v for k, v in data.items() if k != "digest"}, sort_keys=True)
    expected = hashlib.sha256(body.encode()).hexdigest()
    if digest != expected:
        return ["attestation digest mismatch (tampered?)"]
    if not data.get("sandbox"):
        return ["attestation present but sandbox=false"]
    return []

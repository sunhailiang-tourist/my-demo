"""控制面 CLI：ceremony · halt · resume · explain · certify。

作用：control_plane 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

from aegis_govern.core.ceremony import describe, load_tier, set_tier
from aegis_govern.core.certify import run_certify, write_certificate
from aegis_govern.core.halt import activate_halt, read_halt, resume_halt
from aegis_govern.core.interceptor.pdr import PDRStore, explain_pdr
from aegis_govern.core.interceptor.types import Action, ActionType, Decision, Verdict
from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.project import ProjectContext


def cmd_ceremony_show(ctx: ProjectContext) -> int:
    tier = load_tier(ctx)
    print(describe(tier))
    return 0


def cmd_ceremony_set(ctx: ProjectContext, tier: str) -> int:
    try:
        t = set_tier(ctx, tier)
    except ValueError as exc:
        print(f"ERR: {exc}")
        return 1
    print(f"OK: ceremony_tier → {t.value}")
    print(describe(t))
    return 0


def cmd_halt(ctx: ProjectContext, *, reason: str, lane: str | None = None) -> int:
    state, token = activate_halt(ctx, reason=reason, lane=lane)
    engine = PolicyEngine(ctx)
    engine.evaluate(
        Action(
            type=ActionType.HALT,
            adapter="cli",
            meta={"reason": reason, "override_kind": "halt"},
        )
    )
    from aegis_govern.core.pipeline.override import record_human_override

    record_human_override(ctx, override_kind="halt", reason=reason, verdict="deny")
    print("HALT ACTIVE")
    print(f"  reason: {state.reason}")
    print(f"  lane:   {state.lane}")
    print(f"  ts:     {state.ts}")
    print(f"  resume token (save now, shown once): {token}")
    print(f"Next: {ctx.cli_name} resume --token <token>")
    return 0


def cmd_resume(
    ctx: ProjectContext, *, token: str, second_token: str | None = None
) -> int:
    errs = resume_halt(ctx, token=token, second_token=second_token)
    if errs:
        for e in errs:
            print(f"ERR: {e}")
        return 1
    engine = PolicyEngine(ctx)
    engine.evaluate(
        Action(type=ActionType.RESUME, adapter="cli", meta={"override_kind": "resume"})
    )
    from aegis_govern.core.pipeline.override import record_human_override

    record_human_override(ctx, override_kind="resume", reason="halt cleared", verdict="allow")
    print("HALT CLEARED — writing unblocked (stamp rules still apply)")
    return 0


def cmd_halt_status(ctx: ProjectContext) -> int:
    state = read_halt(ctx)
    if not state or not state.active:
        print("halt: inactive")
        return 0
    print("halt: ACTIVE")
    print(f"  reason: {state.reason}")
    print(f"  lane:   {state.lane}")
    print(f"  ts:     {state.ts}")
    return 0


def cmd_explain(ctx: ProjectContext, pdr_id: str) -> int:
    store = PDRStore(ctx)
    pdr = store.get(pdr_id)
    if not pdr:
        print(f"ERR: PDR not found: {pdr_id}")
        print(f"  file: {store.path}")
        return 1
    print(explain_pdr(pdr))
    return 0


def cmd_certify(ctx: ProjectContext, *, level: str = "bronze") -> int:
    try:
        cert = run_certify(ctx, level=level)
    except ValueError as exc:
        print(f"ERR: {exc}")
        return 1
    path = write_certificate(ctx, cert)
    print(f"Certificate {cert.level}: {cert.status.upper()}")
    print(f"  digest: {cert.content_digest}")
    print(f"  file:   {path}")
    for c in cert.checks:
        mark = "OK " if c.ok else "FAIL"
        print(f"  [{mark}] {c.id}: {c.detail}")
    return 0 if cert.status == "pass" else 1


def cmd_runtime_check(ctx: ProjectContext) -> int:
    import json

    from aegis_govern.core.runtime.port import (
        detect_runtime,
        load_runtime_policy,
        read_attestation,
        runtime_gate_decision,
        verify_attestation,
    )

    presence = detect_runtime(ctx)
    policy = load_runtime_policy(ctx)
    verdict, reason = runtime_gate_decision(ctx, presence)
    att_errs = verify_attestation(ctx)
    payload = {
        "verdict": verdict,
        "reason": reason,
        "policy": {
            "require_sandbox": policy.require_sandbox,
            "missing_sandbox": policy.missing_sandbox,
            "source": policy.source,
        },
        "presence": presence.to_dict(),
        "attestation": read_attestation(ctx),
        "attestation_errors": att_errs,
    }
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    if verdict == "deny":
        return 1
    if verdict == "warn":
        print(
            "WARN: sandbox missing — run runtime attest 或设置 AEGIS_RUNTIME_SANDBOX=1",
            file=__import__("sys").stderr,
        )
    return 0


def cmd_runtime_attest(ctx: ProjectContext) -> int:
    import json

    from aegis_govern.core.runtime.port import detect_runtime, verify_attestation, write_attestation

    path = write_attestation(ctx, detect_runtime(ctx))
    errs = verify_attestation(ctx)
    print(json.dumps({"path": str(path), "errors": errs}, indent=2, ensure_ascii=False))
    return 0 if not errs else 1


def record_decision_hint(decision: Decision) -> str:
    parts = [decision.verdict.value, decision.reason]
    if decision.pdr_id:
        parts.append(f"pdr={decision.pdr_id}")
    if decision.next_hint:
        parts.append(f"next: {decision.next_hint}")
    return " | ".join(parts)

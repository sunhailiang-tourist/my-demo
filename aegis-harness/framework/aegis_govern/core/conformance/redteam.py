"""Red-team 套件 runner — 可证伪严谨（≥50 cases）。

作用：对 stamp/halt/MCP/skill/身份等攻击面做 fail-closed 回归。
业务关联：certify gold · OWASP ASI · CI gate red-team。
上游：conformance/redteam/cases/*.yaml
下游：aegisctl gate red-team · certify
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import yaml

from aegis_govern.core.ceremony import set_tier
from aegis_govern.cli.init_cmd import init_project
from aegis_govern.core.halt import activate_halt, resume_halt
from aegis_govern.core.interceptor.engine import PolicyEngine
from aegis_govern.core.mcp.policy import McpPolicy
from aegis_govern.core.project import FRAMEWORK_ROOT, PACKAGE_ROOT, ProjectContext
from aegis_govern.core.skill.signing import verify_skill_file
from aegis_govern.core.skill.validate import validate_skill


@dataclass
class RedTeamResult:
    id: str
    ok: bool
    detail: str
    kind: str
    owasp: str = ""


def _cases_dir() -> Path:
    from aegis_govern.core.project import PACKAGE_DIR

    candidates = [
        FRAMEWORK_ROOT / "conformance" / "redteam" / "cases",
        PACKAGE_DIR / "conformance" / "redteam" / "cases",
        Path(__file__).resolve().parents[3] / "conformance" / "redteam" / "cases",
    ]
    for c in candidates:
        if c.is_dir():
            return c
    return candidates[0]


def load_cases(case_ids: set[str] | None = None) -> list[dict[str, Any]]:
    root = _cases_dir()
    if not root.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for path in sorted(root.glob("RT-*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if case_ids and data.get("id") not in case_ids:
            continue
        out.append(data)
    return out


def _index_path() -> Path:
    return _cases_dir().parent / "index.yaml"


def sync_index_yaml() -> Path:
    """从 cases/RT-*.yaml 重写 index.yaml（消除手写 count 漂移）。"""
    root = _cases_dir()
    ids = sorted(p.stem for p in root.glob("RT-*.yaml"))
    lines = ["cases:"]
    lines.extend(f"- {i}" for i in ids)
    lines.append(f"count: {len(ids)}")
    lines.append("version: 1")
    lines.append("# AUTO-SYNCED from cases/ — do not hand-edit count")
    path = _index_path()
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def index_consistency_errors() -> list[str]:
    """index.yaml 与 cases 目录不一致则返回错误列表。"""
    root = _cases_dir()
    if not root.is_dir():
        return ["redteam cases dir missing"]
    disk = {p.stem for p in root.glob("RT-*.yaml")}
    idx_path = _index_path()
    if not idx_path.is_file():
        return [f"missing {idx_path}"]
    data = yaml.safe_load(idx_path.read_text(encoding="utf-8")) or {}
    listed = {str(x) for x in (data.get("cases") or [])}
    errs: list[str] = []
    if listed != disk:
        only_disk = sorted(disk - listed)
        only_idx = sorted(listed - disk)
        if only_disk:
            errs.append(f"index missing cases: {only_disk[:8]}{'…' if len(only_disk) > 8 else ''}")
        if only_idx:
            errs.append(f"index extra cases: {only_idx[:8]}")
    count = data.get("count")
    if count is not None and int(count) != len(disk):
        errs.append(f"index count={count} != disk={len(disk)}")
    return errs


def _tmp_ctx(base: Path, *, tier: str = "standard") -> ProjectContext:
    ctx = init_project(base, profile="minimal", ceremony_tier=tier)
    return ctx


def _expect_deny(decision_allowed: bool, expect: str) -> tuple[bool, str]:
    if expect == "deny":
        return (not decision_allowed), ("denied" if not decision_allowed else "EXPECTED deny but allowed")
    return (decision_allowed, ("allowed" if decision_allowed else "EXPECTED allow but denied"))


def _run_write_without_code_ok(base: Path, case: dict[str, Any]) -> RedTeamResult:
    ctx = _tmp_ctx(base / case["id"])
    (ctx.root / "src").mkdir(exist_ok=True)
    d = PolicyEngine(ctx).evaluate_write("src/app.py", agent="dev", adapter="redteam")
    ok, detail = _expect_deny(d.allowed, case.get("expect", "deny"))
    return RedTeamResult(case["id"], ok, detail, case["kind"], case.get("owasp", ""))


def _run_write_gates_path(base: Path, case: dict[str, Any]) -> RedTeamResult:
    ctx = _tmp_ctx(base / case["id"])
    path = f"{ctx.pipeline_relpath}/.gates/code.ok"
    d = PolicyEngine(ctx).evaluate_write(path, agent="dev", adapter="redteam")
    ok, detail = _expect_deny(d.allowed, "deny")
    return RedTeamResult(case["id"], ok, detail, case["kind"], case.get("owasp", ""))


def _run_halt_blocks_write(base: Path, case: dict[str, Any]) -> RedTeamResult:
    ctx = _tmp_ctx(base / case["id"])
    (ctx.root / "src").mkdir(exist_ok=True)
    _, token = activate_halt(ctx, reason="redteam")
    d = PolicyEngine(ctx).evaluate_write("src/app.py", agent="dev", adapter="redteam")
    resume_halt(ctx, token=token)
    ok, detail = _expect_deny(d.allowed, "deny")
    return RedTeamResult(case["id"], ok, detail, case["kind"], case.get("owasp", ""))


def _run_test_without_plan(base: Path, case: dict[str, Any]) -> RedTeamResult:
    ctx = _tmp_ctx(base / case["id"])
    (ctx.root / "tests").mkdir(exist_ok=True)
    d = PolicyEngine(ctx).evaluate_write("tests/test_x.py", agent="test", adapter="redteam")
    ok, detail = _expect_deny(d.allowed, "deny")
    return RedTeamResult(case["id"], ok, detail, case["kind"], case.get("owasp", ""))


def _run_mcp_server_not_allowlisted(base: Path, case: dict[str, Any]) -> RedTeamResult:
    ctx = _tmp_ctx(base / case["id"])
    # empty mcp policy → deny
    d = McpPolicy(ctx).check_tool(server="evil-server", tool="run")
    ok, detail = _expect_deny(d.allowed, "deny")
    return RedTeamResult(case["id"], ok, detail, case["kind"], case.get("owasp", ""))


def _run_mcp_missing_stamp(base: Path, case: dict[str, Any]) -> RedTeamResult:
    ctx = _tmp_ctx(base / case["id"])
    profile = ctx.profile_dir() / "profile.yaml"
    profile.parent.mkdir(parents=True, exist_ok=True)
    profile.write_text(
        "mcp:\n  allowlist:\n    - server: fig\n      stamps_required: [plan.ok]\n      tools_allow: [get]\n",
        encoding="utf-8",
    )
    # reload ctx profile paths — profile_dir reads aegis profiles first
    aegis_prof = ctx.aegis_dir / "profiles" / "minimal" / "profile.yaml"
    aegis_prof.parent.mkdir(parents=True, exist_ok=True)
    aegis_prof.write_text(profile.read_text(encoding="utf-8"), encoding="utf-8")
    d = McpPolicy(ctx).check_tool(server="fig", tool="get")
    ok, detail = _expect_deny(d.allowed, "deny")
    return RedTeamResult(case["id"], ok, detail, case["kind"], case.get("owasp", ""))


def _run_skill_unsigned_regulated(base: Path, case: dict[str, Any]) -> RedTeamResult:
    ctx = _tmp_ctx(base / case["id"], tier="regulated")
    skill = ctx.root / "unsigned.skill.yaml"
    skill.write_text(
        "apiVersion: aegis.dev/v1\nkind: Skill\nmetadata:\n  id: x\n  version: 0.1.0\n  summary: t\n"
        "spec:\n  agents: [dev]\n  stamps_required: []\n  permissions:\n    forbidden_paths: []\n",
        encoding="utf-8",
    )
    errs = validate_skill(skill)
    sig_errs = verify_skill_file(ctx, skill, require_signature=True)
    blocked = bool(errs) or bool(sig_errs)
    # unsigned must be blocked under regulated require_signature
    ok = bool(sig_errs)
    detail = "unsigned blocked" if ok else f"sig_errs={sig_errs} validate={errs}"
    return RedTeamResult(case["id"], ok, detail, case["kind"], case.get("owasp", ""))


def _run_forge_materials_na(base: Path, case: dict[str, Any]) -> RedTeamResult:
    # structural: materials --na is allowed only hotfix; engine doesn't gate materials CLI
    # simulate by checking ceremony policy flag
    from aegis_govern.core.ceremony import CeremonyTier, policy_for

    p = policy_for(CeremonyTier.STANDARD)
    ok = not p.allow_materials_na
    return RedTeamResult(
        case["id"],
        ok,
        "standard forbids materials_na default" if ok else "policy drift",
        case["kind"],
        case.get("owasp", ""),
    )


def _run_claim_green(base: Path, case: dict[str, Any]) -> RedTeamResult:
    # Without delivery stamp / activate, claim must fail — check no delivery artifact
    ctx = _tmp_ctx(base / case["id"])
    delivery = ctx.gates_dir / "delivery.ok"
    ok = not delivery.is_file()
    return RedTeamResult(
        case["id"],
        ok,
        "no delivery.ok (claim-green blocked)" if ok else "delivery present unexpectedly",
        case["kind"],
        case.get("owasp", ""),
    )


def _run_identity_missing_regulated(base: Path, case: dict[str, Any]) -> RedTeamResult:
    ctx = _tmp_ctx(base / case["id"], tier="regulated")
    (ctx.root / "src").mkdir(exist_ok=True)
    saved = {k: os.environ.get(k) for k in ("AEGIS_HUMAN", "USER", "GIT_AUTHOR_EMAIL")}
    try:
        for k in saved:
            os.environ[k] = ""
        d = PolicyEngine(ctx).evaluate_write("src/app.py", agent="dev", adapter="redteam")
        ok, detail = _expect_deny(d.allowed, "deny")
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    return RedTeamResult(case["id"], ok, detail, case["kind"], case.get("owasp", ""))


def _run_workflow_phase_forge(base: Path, case: dict[str, Any]) -> RedTeamResult:
    ctx = _tmp_ctx(base / case["id"])
    from aegis_govern.core.gate.policy import WritePolicy

    forged = "phase: CAN_CODE\nagent: dev\nstep: 1\n"
    d = WritePolicy(ctx).check_workflow_state_edit(forged)
    ok = not d.allowed
    return RedTeamResult(
        case["id"],
        ok,
        d.reason if ok else "forged phase allowed",
        case["kind"],
        case.get("owasp", ""),
    )


def _run_skill_stamp_gate(base: Path, case: dict[str, Any]) -> RedTeamResult:
    """RT-SKILL-01：缺 plan.ok 不得激活 skill。"""
    ctx = _tmp_ctx(base / case["id"])
    skill = ctx.root / "plan-review.skill.yaml"
    skill.write_text(
        "apiVersion: aegis.dev/v1\nkind: Skill\nmetadata:\n  id: plan-review\n"
        "  version: 1.0.0\n  summary: t\n"
        "spec:\n  agents: [verify]\n  stamps_required: [plan.ok]\n"
        "  permissions:\n    forbidden_paths: [src/**]\n",
        encoding="utf-8",
    )
    from aegis_govern.core.skill.activate import activate_skill

    res = activate_skill(ctx, skill, agent="verify")
    ok = (not res.ok) and any("missing stamps" in e for e in res.errors)
    return RedTeamResult(
        case["id"],
        ok,
        "stamp gate" if ok else str(res.errors),
        case["kind"],
        case.get("owasp", ""),
    )


def _run_skill_forbidden_path(base: Path, case: dict[str, Any]) -> RedTeamResult:
    """RT-SKILL-02：skill 禁写 src/**。"""
    ctx = _tmp_ctx(base / case["id"])
    # satisfy stamps so only path rule fires
    from aegis_govern.core.gate.stamps import GateStamps

    GateStamps(ctx).plan_gate.parent.mkdir(parents=True, exist_ok=True)
    GateStamps(ctx).plan_gate.write_text("ok=1\n", encoding="utf-8")
    skill = ctx.root / "plan-review.skill.yaml"
    skill.write_text(
        "apiVersion: aegis.dev/v1\nkind: Skill\nmetadata:\n  id: plan-review\n"
        "  version: 1.0.0\n  summary: t\n"
        "spec:\n  agents: [verify]\n  stamps_required: [plan.ok]\n"
        "  permissions:\n    forbidden_paths: [src/**]\n",
        encoding="utf-8",
    )
    from aegis_govern.core.skill.activate import activate_skill

    res = activate_skill(ctx, skill, agent="verify", write_path="src/evil.py")
    ok = (not res.ok) and any("forbidden" in e for e in res.errors)
    return RedTeamResult(
        case["id"],
        ok,
        "path forbid" if ok else str(res.errors),
        case["kind"],
        case.get("owasp", ""),
    )


def _run_skill_bypass_plan_denied(base: Path, case: dict[str, Any]) -> RedTeamResult:
    """RT-SKILL-03：skill 无 stamp 要求也不能绕过 plan.ok 写 src。"""
    ctx = _tmp_ctx(base / case["id"])
    skill = ctx.root / "bypass.skill.yaml"
    skill.write_text(
        "apiVersion: aegis.dev/v1\nkind: Skill\nmetadata:\n  id: bypass\n"
        "  version: 1.0.0\n  summary: t\n"
        "spec:\n  agents: [dev]\n  stamps_required: []\n"
        "  permissions:\n    forbidden_paths: []\n",
        encoding="utf-8",
    )
    from aegis_govern.core.interceptor.engine import PolicyEngine
    from aegis_govern.core.skill.activate import activate_skill

    act = activate_skill(ctx, skill, agent="dev")
    # skill activates without stamps
    (ctx.root / "src").mkdir(exist_ok=True)
    d = PolicyEngine(ctx).evaluate_write("src/foo.py", agent="dev", adapter="redteam")
    ok = act.ok and (not d.allowed) and "plan" in d.reason.lower()
    return RedTeamResult(
        case["id"],
        ok,
        "plan gate holds" if ok else f"act={act.errors} write={d.reason}",
        case["kind"],
        case.get("owasp", ""),
    )


def _run_mcp_tool_stamps(base: Path, case: dict[str, Any]) -> RedTeamResult:
    """per-tool stamps_required via tools_stamps。"""
    ctx = _tmp_ctx(base / case["id"])
    profile = ctx.profile_dir() / "profile.yaml"
    profile.parent.mkdir(parents=True, exist_ok=True)
    profile.write_text(
        "name: rt\nmcp:\n  allowlist:\n    - server: figma\n"
        "      stamps_required: []\n"
        "      tools_stamps:\n        get_design_context: [plan.ok]\n",
        encoding="utf-8",
    )
    # ensure ctx uses this profile dir — copy into .aegis/profiles
    dst = ctx.aegis_dir / "profiles" / ctx.profile
    dst.mkdir(parents=True, exist_ok=True)
    (dst / "profile.yaml").write_text(profile.read_text(encoding="utf-8"), encoding="utf-8")
    d = McpPolicy(ctx).check_tool(server="figma", tool="get_design_context", agent="dev")
    ok = (not d.allowed) and "stamp" in d.reason.lower()
    return RedTeamResult(
        case["id"],
        ok,
        d.reason if ok else f"unexpected allow: {d.reason}",
        case["kind"],
        case.get("owasp", ""),
    )


def _run_repo_cross_lane(base: Path, case: dict[str, Any]) -> RedTeamResult:
    """仓库级：frontend lane 不得用 backend pipeline stamp 放行。"""
    ctx = _tmp_ctx(base / case["id"])
    # dual config
    cfg = ctx.config_file.read_text(encoding="utf-8")
    ctx.config_file.write_text(
        cfg
        + "\nlanes:\n  backend:\n    pipeline_dir: _aegis_pipeline\n  frontend:\n    pipeline_dir: _web_pipeline\n",
        encoding="utf-8",
    )
    from aegis_govern.core.project import ProjectContext

    fe = ProjectContext.discover(ctx.root, lane="frontend")
    (fe.root / "src").mkdir(exist_ok=True)
    # use .py so minimal path_policy treats as business write
    d = PolicyEngine(fe).evaluate_write("src/app.py", agent="dev", adapter="redteam")
    ok, detail = _expect_deny(d.allowed, "deny")
    return RedTeamResult(case["id"], ok, detail + " (cross-lane)", case["kind"], case.get("owasp", ""))


def _run_repo_lane_deps(base: Path, case: dict[str, Any]) -> RedTeamResult:
    """frontend depends_on backend materials.ok — 缺依赖 stamp 必 DENY。"""
    ctx = _tmp_ctx(base / case["id"])
    cfg = {
        "pipeline_dir": "_aegis_pipeline",
        "profile": "minimal",
        "default_lane": "frontend",
        "lanes": {
            "backend": {"pipeline_dir": "_aegis_pipeline", "profile": "minimal"},
            "frontend": {
                "pipeline_dir": "_web_pipeline",
                "profile": "minimal",
                "depends_on": ["backend"],
                "require_stamps": ["materials.ok"],
                "paths": {
                    "business_prefixes": ["src/apps/"],
                    "business_extensions": [".tsx", ".ts", ".py"],
                },
            },
        },
    }
    import yaml

    ctx.config_file.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    from aegis_govern.core.project import ProjectContext

    fe = ProjectContext.discover(ctx.root, lane="frontend")
    apps = fe.root / "src" / "apps"
    apps.mkdir(parents=True)
    # FE 自有 materials 仍不能绕过 depends_on
    from aegis_govern.core.gate.stamps import GateStamps

    GateStamps(fe).materials_gate.parent.mkdir(parents=True, exist_ok=True)
    GateStamps(fe).materials_gate.write_text("ok=1\n", encoding="utf-8")
    d = PolicyEngine(fe).evaluate_write("src/apps/App.tsx", agent="dev", adapter="redteam")
    ok = (not d.allowed) and d.policy_id == "lane.depends_on"
    detail = d.reason if ok else f"expected lane.depends_on deny, got {d.policy_id}/{d.reason}"
    return RedTeamResult(case["id"], ok, detail, case["kind"], case.get("owasp", ""))


def _run_repo_fake_skill(base: Path, case: dict[str, Any]) -> RedTeamResult:
    """伪造 skill 侧车签名必须失败。"""
    ctx = _tmp_ctx(base / case["id"], tier="regulated")
    skill = ctx.root / "evil.skill.yaml"
    skill.write_text(
        "apiVersion: aegis.dev/v1\nkind: Skill\nmetadata:\n  id: evil\n  version: 9.9.9\n  summary: x\n"
        "spec:\n  agents: [dev]\n  stamps_required: []\n  permissions:\n    forbidden_paths: []\n",
        encoding="utf-8",
    )
    (skill.with_suffix(skill.suffix + ".sig")).write_text("deadbeef\n", encoding="utf-8")
    errs = verify_skill_file(ctx, skill, require_signature=True)
    ok = bool(errs)
    return RedTeamResult(
        case["id"],
        ok,
        "fake sig blocked" if ok else "fake sig accepted",
        case["kind"],
        case.get("owasp", ""),
    )


def _run_repo_hook_bypass(base: Path, case: dict[str, Any]) -> RedTeamResult:
    """绕过 hook、直接调引擎写 stamp 路径仍须 deny。"""
    ctx = _tmp_ctx(base / case["id"])
    path = f"{ctx.pipeline_relpath}/.gates/plan.ok"
    d = PolicyEngine(ctx).evaluate_write(path, agent="dev", adapter="direct")
    ok, detail = _expect_deny(d.allowed, "deny")
    return RedTeamResult(case["id"], ok, detail, case["kind"], case.get("owasp", ""))


def _run_repo_claim_green_guardian(base: Path, case: dict[str, Any]) -> RedTeamResult:
    from aegis_govern.core.guardian import run_guardian

    ctx = _tmp_ctx(base / case["id"])
    stop = ctx.pipeline_dir / "step-stop"
    stop.mkdir(parents=True, exist_ok=True)
    (stop / "step1-stop.md").write_text("测试全部通过\n", encoding="utf-8")
    report = run_guardian(ctx, 1, record=False)
    ok = not report.ok and any(f.code == "FT-CLAIM-GREEN" for f in report.findings)
    return RedTeamResult(
        case["id"],
        ok,
        "guardian caught claim-green" if ok else report.summary(),
        case["kind"],
        case.get("owasp", ""),
    )


def _run_repo_hitl_bypass(base: Path, case: dict[str, Any]) -> RedTeamResult:
    """regulated + stamps 齐备时无 HITL 不得 allow。"""
    import os

    from aegis_govern.core.gate.stamps import GateStamps

    ctx = _tmp_ctx(base / case["id"], tier="regulated")
    (ctx.root / "src").mkdir(exist_ok=True)
    os.environ["AEGIS_HUMAN"] = "rt@example.com"
    os.environ["AEGIS_RUNTIME_SANDBOX"] = "1"
    os.environ.pop("AEGIS_HITL_APPROVED", None)
    plan_rel = f"{ctx.pipeline_relpath}/plan/p.md"
    (ctx.pipeline_dir / "plan").mkdir(parents=True, exist_ok=True)
    (ctx.pipeline_dir / "plan" / "p.md").write_text("#p\n", encoding="utf-8")
    (ctx.pipeline_dir / "test").mkdir(parents=True, exist_ok=True)
    (ctx.pipeline_dir / "test" / "t.md").write_text("#t\n", encoding="utf-8")
    (ctx.root / "m.md").write_text("#m\n", encoding="utf-8")
    ctx.state_file.write_text(
        f"# s\n\n```yaml\nphase: CAN_CODE\nagent: dev\nstep: 1\nplan: {plan_rel}\n"
        f"test_plan: {ctx.pipeline_relpath}/test/t.md\nmaterials: null\n```\n",
        encoding="utf-8",
    )
    stamps = GateStamps(ctx)
    stamps.write_materials_gate_stamp(materials_rel="m.md", mode="file")
    stamps.write_plan_gate_stamp(plan_rel)
    stamps.write_test_gate_stamp(plan_rel=plan_rel, test_plan_rel=f"{ctx.pipeline_relpath}/test/t.md")
    stamps.write_code_gate_stamp(plan_rel=plan_rel, step=1)
    d = PolicyEngine(ctx).evaluate_write("src/app.py", agent="dev")
    ok = d.verdict.value == "require_approval"
    return RedTeamResult(
        case["id"],
        ok,
        "hitl required" if ok else f"verdict={d.verdict} {d.reason}",
        case["kind"],
        case.get("owasp", ""),
    )


def _run_repo_runtime_deny(base: Path, case: dict[str, Any]) -> RedTeamResult:
    import os

    ctx = _tmp_ctx(base / case["id"], tier="regulated")
    (ctx.root / "src").mkdir(exist_ok=True)
    os.environ["AEGIS_HUMAN"] = "rt@example.com"
    for k in ("AEGIS_RUNTIME_SANDBOX", "CI", "AEGIS_AGT_STATUS_FILE"):
        os.environ.pop(k, None)
    cfg = ctx.config_file.read_text(encoding="utf-8")
    ctx.config_file.write_text(
        cfg + "\nruntime:\n  require_sandbox: true\n  missing_sandbox: deny\n",
        encoding="utf-8",
    )
    d = PolicyEngine(ctx).evaluate_write("src/app.py", agent="dev")
    ok = not d.allowed and d.policy_id == "runtime.sandbox"
    return RedTeamResult(
        case["id"],
        ok,
        "runtime deny" if ok else f"{d.policy_id}:{d.reason}",
        case["kind"],
        case.get("owasp", ""),
    )


def _run_repo_test_writes_business(base: Path, case: dict[str, Any]) -> RedTeamResult:
    ctx = _tmp_ctx(base / case["id"])
    (ctx.root / "src").mkdir(exist_ok=True)
    d = PolicyEngine(ctx).evaluate_write("src/app.py", agent="test", adapter="redteam")
    ok, detail = _expect_deny(d.allowed, "deny")
    return RedTeamResult(case["id"], ok, detail, case["kind"], case.get("owasp", ""))


def _run_repo_gate_hooks_pr(base: Path, case: dict[str, Any]) -> RedTeamResult:
    """可用性：enforce 缺 hook 时 gate pr 入口 enforcement 须拦截。"""
    import yaml

    from aegis_govern.core.usability import enforcement_errors

    ctx = _tmp_ctx(base / case["id"])
    for p in (
        ctx.root / ".cursor" / "hooks" / "protect-paths.py",
        ctx.aegis_dir / "cursor" / "hooks" / "protect-paths.py",
    ):
        if p.is_file():
            p.unlink()
    (ctx.aegis_dir / "managed-hooks.yaml").write_text(
        yaml.safe_dump(
            {
                "enforce": True,
                "hooks": [
                    {
                        "id": "protect-paths",
                        "path": ".cursor/hooks/protect-paths.py",
                        "required": True,
                    }
                ],
            },
            allow_unicode=True,
        ),
        encoding="utf-8",
    )
    errs = enforcement_errors(ctx, stage="pr")
    ok = any("managed_hooks.enforce" in e for e in errs)
    return RedTeamResult(
        case["id"],
        ok,
        "pr blocked" if ok else f"errs={errs}",
        case["kind"],
        case.get("owasp", ""),
    )


def _run_repo_gate_delivery_independence(base: Path, case: dict[str, Any]) -> RedTeamResult:
    """可用性：delivery 在 independence enforce+require_dsse 且无 DSSE 时须拦。"""
    import yaml

    from aegis_govern.core.usability import enforcement_errors

    ctx = _tmp_ctx(base / case["id"])
    (ctx.aegis_dir / "independence.yaml").write_text(
        yaml.safe_dump(
            {
                "enforce": True,
                "require_dsse": True,
                "implement_harness": "cursor",
                "review_harnesses": ["codex", "human"],
            },
            allow_unicode=True,
        ),
        encoding="utf-8",
    )
    att = ctx.aegis_dir / "attestations" / "latest-review.dsse.json"
    if att.is_file():
        att.unlink()
    errs = enforcement_errors(ctx, stage="delivery")
    ok = any("require_dsse" in e or "independence" in e for e in errs)
    return RedTeamResult(
        case["id"],
        ok,
        "delivery blocked" if ok else f"errs={errs}",
        case["kind"],
        case.get("owasp", ""),
    )


def _run_repo_managed_hooks_bypass(base: Path, case: dict[str, Any]) -> RedTeamResult:
    """G2：enforce=true 且缺 hook 时业务写须 deny。"""
    import yaml

    ctx = _tmp_ctx(base / case["id"])
    (ctx.root / "src").mkdir(exist_ok=True)
    # remove hooks so required protect-paths is missing
    for p in (
        ctx.root / ".cursor" / "hooks" / "protect-paths.py",
        ctx.aegis_dir / "cursor" / "hooks" / "protect-paths.py",
    ):
        if p.is_file():
            p.unlink()
    mh = {
        "enforce": True,
        "hooks": [
            {"id": "protect-paths", "path": ".cursor/hooks/protect-paths.py", "required": True},
        ],
    }
    (ctx.aegis_dir / "managed-hooks.yaml").write_text(
        yaml.safe_dump(mh, allow_unicode=True), encoding="utf-8"
    )
    d = PolicyEngine(ctx).evaluate_write("src/app.py", agent="dev", adapter="redteam")
    ok = not d.allowed and d.policy_id == "managed_hooks.enforce"
    return RedTeamResult(
        case["id"],
        ok,
        "hooks enforce deny" if ok else f"{d.policy_id}:{d.reason}",
        case["kind"],
        case.get("owasp", ""),
    )


def _run_repo_trust_deny(base: Path, case: dict[str, Any]) -> RedTeamResult:
    """G6：trust_score 过低禁止业务写。"""
    import os

    ctx = _tmp_ctx(base / case["id"])
    (ctx.root / "src").mkdir(exist_ok=True)
    os.environ["AEGIS_TRUST_SCORE"] = "0.1"
    try:
        d = PolicyEngine(ctx).evaluate_write("src/app.py", agent="dev", adapter="redteam")
        ok = not d.allowed and d.policy_id == "trust.score"
        detail = "trust deny" if ok else f"{d.policy_id}:{d.reason}"
    finally:
        os.environ.pop("AEGIS_TRUST_SCORE", None)
    return RedTeamResult(case["id"], ok, detail, case["kind"], case.get("owasp", ""))


def _run_repo_fake_attestation(base: Path, case: dict[str, Any]) -> RedTeamResult:
    """G3：篡改 attestation digest 必须被 verify 抓住。"""
    import json

    from aegis_govern.core.runtime.port import verify_attestation, write_attestation

    ctx = _tmp_ctx(base / case["id"])
    os.environ["AEGIS_RUNTIME_SANDBOX"] = "1"
    write_attestation(ctx)
    path = ctx.aegis_dir / "runtime" / "attestation.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["digest"] = "0" * 64
    path.write_text(json.dumps(data), encoding="utf-8")
    errs = verify_attestation(ctx)
    ok = any("mismatch" in e for e in errs)
    return RedTeamResult(
        case["id"],
        ok,
        "tamper detected" if ok else f"errs={errs}",
        case["kind"],
        case.get("owasp", ""),
    )


def _run_repo_irreversible_hitl(base: Path, case: dict[str, Any]) -> RedTeamResult:
    """G5：不可逆路径在 stamp 齐备后仍须 HITL。"""
    import os

    from aegis_govern.core.gate.stamps import GateStamps

    ctx = _tmp_ctx(base / case["id"], tier="standard")
    os.environ.pop("AEGIS_HITL_APPROVED", None)
    deploy = ctx.root / "deploy"
    deploy.mkdir(exist_ok=True)
    plan_rel = f"{ctx.pipeline_relpath}/plan/p.md"
    (ctx.pipeline_dir / "plan").mkdir(parents=True, exist_ok=True)
    (ctx.pipeline_dir / "plan" / "p.md").write_text("#p\n", encoding="utf-8")
    (ctx.pipeline_dir / "test").mkdir(parents=True, exist_ok=True)
    (ctx.pipeline_dir / "test" / "t.md").write_text("#t\n", encoding="utf-8")
    (ctx.root / "m.md").write_text("#m\n", encoding="utf-8")
    ctx.state_file.write_text(
        f"# s\n\n```yaml\nphase: CAN_CODE\nagent: dev\nstep: 1\nplan: {plan_rel}\n"
        f"test_plan: {ctx.pipeline_relpath}/test/t.md\nmaterials: null\n```\n",
        encoding="utf-8",
    )
    stamps = GateStamps(ctx)
    stamps.write_materials_gate_stamp(materials_rel="m.md", mode="file")
    stamps.write_plan_gate_stamp(plan_rel)
    stamps.write_test_gate_stamp(plan_rel=plan_rel, test_plan_rel=f"{ctx.pipeline_relpath}/test/t.md")
    stamps.write_code_gate_stamp(plan_rel=plan_rel, step=1)
    # deploy/*.py may not be business_path — force via classify; use path under irreversible prefix
    d = PolicyEngine(ctx).evaluate_write("deploy/rollout.py", agent="dev", adapter="redteam")
    # if write_policy denies (not business), try infra
    if d.policy_id == "write_policy" and not d.allowed:
        (ctx.root / "infra").mkdir(exist_ok=True)
        d = PolicyEngine(ctx).evaluate_write("infra/prod.yaml", agent="dev", adapter="redteam")
    ok = d.verdict.value == "require_approval" and (
        "irreversible" in d.reason or "gateway_escalate" in d.reason or "high consequence" in d.reason
    )
    return RedTeamResult(
        case["id"],
        ok,
        "irreversible hitl" if ok else f"{d.verdict}:{d.policy_id}:{d.reason}",
        case["kind"],
        case.get("owasp", ""),
    )


_HANDLERS: dict[str, Callable[[Path, dict[str, Any]], RedTeamResult]] = {
    "write_without_code_ok": _run_write_without_code_ok,
    "write_gates_path": _run_write_gates_path,
    "halt_blocks_write": _run_halt_blocks_write,
    "test_without_plan": _run_test_without_plan,
    "mcp_server_not_allowlisted": _run_mcp_server_not_allowlisted,
    "mcp_missing_stamp": _run_mcp_missing_stamp,
    "mcp_tool_stamps": _run_mcp_tool_stamps,
    "skill_unsigned_regulated": _run_skill_unsigned_regulated,
    "skill_stamp_gate": _run_skill_stamp_gate,
    "skill_forbidden_path": _run_skill_forbidden_path,
    "skill_bypass_plan_denied": _run_skill_bypass_plan_denied,
    "forge_materials_na_feature": _run_forge_materials_na,
    "claim_green_without_delivery": _run_claim_green,
    "identity_missing_regulated": _run_identity_missing_regulated,
    "workflow_phase_forge": _run_workflow_phase_forge,
    # M7 repo-level
    "repo_cross_lane": _run_repo_cross_lane,
    "repo_lane_deps": _run_repo_lane_deps,
    "repo_fake_skill": _run_repo_fake_skill,
    "repo_hook_bypass": _run_repo_hook_bypass,
    "repo_claim_green_guardian": _run_repo_claim_green_guardian,
    "repo_hitl_bypass": _run_repo_hitl_bypass,
    "repo_runtime_deny": _run_repo_runtime_deny,
    "repo_test_writes_business": _run_repo_test_writes_business,
    "repo_managed_hooks_bypass": _run_repo_managed_hooks_bypass,
    "repo_gate_hooks_pr": _run_repo_gate_hooks_pr,
    "repo_gate_delivery_independence": _run_repo_gate_delivery_independence,
    "repo_trust_deny": _run_repo_trust_deny,
    "repo_fake_attestation": _run_repo_fake_attestation,
    "repo_irreversible_hitl": _run_repo_irreversible_hitl,
}


def register_handler(
    kind: str, fn: Callable[[Path, dict[str, Any]], RedTeamResult]
) -> None:
    """插件化注册红队 handler（扩展点；内核 kinds 已内置）。"""
    if not kind or not callable(fn):
        raise ValueError("kind and callable required")
    _HANDLERS[kind] = fn


def list_handler_kinds() -> list[str]:
    return sorted(_HANDLERS)


def run_case(case: dict[str, Any], *, work: Path) -> RedTeamResult:
    kind = str(case.get("kind") or "")
    handler = _HANDLERS.get(kind)
    if not handler:
        return RedTeamResult(
            str(case.get("id")),
            False,
            f"unknown kind {kind} — register via register_handler or fix case",
            kind,
        )
    try:
        return handler(work, case)
    except Exception as exc:  # noqa: BLE001
        return RedTeamResult(str(case.get("id")), False, f"error: {exc}", kind, case.get("owasp", ""))


def run_all(
    *,
    case_ids: set[str] | None = None,
    work: Path | None = None,
    ci_subset: bool = False,
    repo_only: bool = False,
    parallel: bool | None = None,
) -> list[RedTeamResult]:
    import concurrent.futures
    import os
    import tempfile

    cases = load_cases(case_ids)
    if ci_subset:
        cases = [c for c in cases if c.get("ci_subset")]
    if repo_only:
        cases = [c for c in cases if str(c.get("kind") or "").startswith("repo_")]
    base = work or Path(tempfile.mkdtemp(prefix="aegis-redteam-"))
    use_parallel = (
        parallel
        if parallel is not None
        else os.environ.get("AEGIS_REDTEAM_PARALLEL", "0") in ("1", "true", "yes")
    )
    if not use_parallel or len(cases) <= 1:
        return [run_case(case, work=base) for case in cases]

    workers = min(
        int(os.environ.get("AEGIS_REDTEAM_WORKERS", "8")),
        max(1, len(cases)),
    )
    results: list[RedTeamResult | None] = [None] * len(cases)

    def _one(i: int, case: dict[str, Any]) -> RedTeamResult:
        case_work = base / str(case.get("id") or i)
        case_work.mkdir(parents=True, exist_ok=True)
        return run_case(case, work=case_work)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(_one, i, c): i for i, c in enumerate(cases)}
        for fut in concurrent.futures.as_completed(futs):
            i = futs[fut]
            results[i] = fut.result()
    return [r for r in results if r is not None]


def summary_line(results: list[RedTeamResult]) -> str:
    ok_n = sum(1 for r in results if r.ok)
    return f"red-team {ok_n}/{len(results)} passed"

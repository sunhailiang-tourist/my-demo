"""aegisctl gate 子命令 — SH-步步流 T4.5 完整 parity（Aegis stamp/pipeline 真源）。

作用：gate 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

from aegis_govern.core.conformance.eval import run_all, summary_line
from aegis_govern.core.gate.stamps import GateStamps
from aegis_govern.core.gate.step_chain import StepChain
from aegis_govern.core.harness.runner import (
    expand_command,
    harness_subprocess_cmd,
    profile_pytest_paths,
    pytest_available,
    run_harness,
    run_pytest_paths,
)
from aegis_govern.core.pipeline.artifacts import PipelineArtifacts
from aegis_govern.core.pipeline.check import PipelineChecker
from aegis_govern.core.pipeline.regression import RegressionChecker
from aegis_govern.core.pipeline.verify import VerifyChecker
from aegis_govern.core.plan.spec import PlanSpec
from aegis_govern.core.project import ProjectContext


def shlex_split(cmd: str) -> list[str]:
    import shlex

    return shlex.split(cmd)


def _run_logged(ctx: ProjectContext, *, bucket: str, stem: str, cmd: list[str]) -> int:
    artifacts = PipelineArtifacts(ctx)
    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"\n▶ {' '.join(cmd)}")
    p = subprocess.run(cmd, cwd=ctx.root, capture_output=True, text=True)
    finished = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    stdout = (p.stdout or "").rstrip()
    stderr = (p.stderr or "").rstrip()
    body = "\n".join(
        [
            f"# Gate 结论：`{stem}`",
            "",
            f"- 时间(UTC): {started} → {finished}",
            f"- exit_code: {p.returncode}",
            f"- cmd: `{' '.join(cmd)}`",
            "",
            "## stdout",
            "```text",
            stdout,
            "```",
            "",
            "## stderr",
            "```text",
            stderr,
            "```",
            "",
        ]
    )
    ref = artifacts.write_artifact(bucket=bucket, stem=stem, content=body)
    print(f"Wrote {ref.relpath}")
    if p.returncode != 0:
        tail = "\n".join(stderr.splitlines()[-40:]) if stderr else ""
        if tail:
            print("\n--- stderr (tail) ---", file=sys.stderr)
            print(tail, file=sys.stderr)
    return p.returncode


def _run_logged_inline(
    ctx: ProjectContext,
    *,
    bucket: str,
    stem: str,
    label: str,
    errors: list[str],
) -> int:
    """内联校验落盘（plan spec / pipeline 等无子进程命令）。"""
    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ok = not errors
    body = "\n".join(
        [
            f"# Gate 结论：`{stem}`",
            "",
            f"- 时间(UTC): {started}",
            f"- check: {label}",
            f"- exit_code: {0 if ok else 1}",
            "",
            "## result",
            "```text",
            "OK" if ok else "\n".join(errors),
            "```",
            "",
        ]
    )
    ref = PipelineArtifacts(ctx).write_artifact(bucket=bucket, stem=stem, content=body)
    print(f"Wrote {ref.relpath}")
    if errors:
        for e in errors:
            print(f"  {e}", file=sys.stderr)
    return 0 if ok else 1


def _profile_gate(ctx: ProjectContext, gate_name: str) -> dict:
    profile_yaml = ctx.profile_dir() / "profile.yaml"
    if not profile_yaml.is_file():
        return {}
    data = yaml.safe_load(profile_yaml.read_text(encoding="utf-8")) or {}
    return dict((data.get("gate") or {}).get(gate_name) or {})


def _profile_cmd(ctx: ProjectContext, gate_name: str, check_id: str) -> str | None:
    cfg = _profile_gate(ctx, gate_name)
    for chk in cfg.get("extra_checks") or []:
        if str(chk.get("id")) == check_id:
            raw = str(chk.get("command", "")).strip()
            return expand_command(ctx, raw) if raw else None
    top = cfg.get(check_id)
    if isinstance(top, str):
        return expand_command(ctx, top.strip()) if top.strip() else None
    if isinstance(top, dict):
        raw = str(top.get("command", "")).strip()
        return expand_command(ctx, raw) if raw else None
    return None


def _run_profile_cmd(ctx: ProjectContext, command: str, *, bucket: str, stem: str) -> int:
    return _run_logged(
        ctx,
        bucket=bucket,
        stem=stem,
        cmd=command.split() if " " in command else [command],
    )


def _run_harness_logged(
    ctx: ProjectContext,
    *,
    tier: str,
    stem: str,
    pytest_k: str | None = None,
    extra: list[str] | None = None,
) -> int:
    ext = harness_subprocess_cmd(ctx, tier=tier, pytest_k=pytest_k, extra=extra)
    if ext:
        return _run_logged(ctx, bucket="dev", stem=stem, cmd=ext)
    cmd = [
        sys.executable,
        "-m",
        "aegis_govern.cli.main",
        "--root",
        str(ctx.root),
        "harness",
        "--tier",
        tier,
    ]
    if pytest_k:
        cmd.extend(["--pytest-k", pytest_k])
    return _run_logged(ctx, bucket="dev", stem=stem, cmd=cmd)


def _run_pytest_logged(
    ctx: ProjectContext,
    *,
    paths: list[str],
    bucket: str,
    stem: str,
    exclude_pending: bool,
) -> int:
    cmd = [sys.executable, "-m", "pytest", *paths, "-v", "--tb=short"]
    if exclude_pending:
        cmd.extend(["-m", "not pending"])
    existing = [p for p in paths if (ctx.root / p).exists()]
    if not existing:
        print(f"⚠ pytest paths missing — skip {stem}")
        return 0
    cmd = [sys.executable, "-m", "pytest", *existing, "-v", "--tb=short"]
    if exclude_pending:
        cmd.extend(["-m", "not pending"])
    env = {**__import__("os").environ}
    src = ctx.root / "src"
    if src.is_dir():
        prev = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = str(src) if not prev else f"{src}{__import__('os').pathsep}{prev}"
    # use logged runner with env via subprocess in _run_logged — inject via os.environ temporarily
    import os

    old = os.environ.get("PYTHONPATH")
    if src.is_dir():
        os.environ["PYTHONPATH"] = env["PYTHONPATH"]
    try:
        return _run_logged(ctx, bucket=bucket, stem=stem, cmd=cmd)
    finally:
        if old is None:
            os.environ.pop("PYTHONPATH", None)
        else:
            os.environ["PYTHONPATH"] = old


def gate_materials(ctx: ProjectContext, materials: Path | None, *, na: bool, reason: str) -> int:
    stamps = GateStamps(ctx)
    if na:
        if not reason.strip():
            print(
                "Gate materials FAILED: --na 须同时给 --reason（如 Bug修复/联调）",
                file=sys.stderr,
            )
            return 1
        stamps.write_materials_gate_stamp(mode="na", reason=reason.strip())
        print(f"Wrote {ctx.pipeline_relpath}/.gates/materials.ok (mode=na)")
        print(
            "\nGate materials OK (materials.ok mode=na)\n"
            "下一步：可进入 Step 0 / 规划；确认规划前更新 workflow_state.materials=na"
        )
        return 0
    if materials is None:
        print(
            "Gate materials FAILED: 须 --materials <path> 或 --na --reason …",
            file=sys.stderr,
        )
        return 1
    path = materials if materials.is_absolute() else ctx.root / materials
    if not path.is_file():
        print(f"Gate materials FAILED: 文件不存在 — {path}", file=sys.stderr)
        return 1
    text = path.read_text(encoding="utf-8")
    if "功能需求文案" not in text and "一句话目标" not in text:
        print(
            "Gate materials FAILED: materials 文件须含「功能需求文案」或「一句话目标」",
            file=sys.stderr,
        )
        return 1
    if "需求资料" not in text and "资料类型" not in text:
        print(
            "Gate materials FAILED: materials 文件须含「需求资料」表",
            file=sys.stderr,
        )
        return 1
    rel = ctx.rel(path)
    stamps.write_materials_gate_stamp(materials_rel=rel, mode="file")
    print(f"Wrote materials.ok (materials={rel})")
    print(
        "\nGate materials OK (materials.ok stamped)\n"
        "下一步：更新 workflow_state.materials=<相对路径> → 进入 Step 0 需求分析"
    )
    return 0


def gate_plan(ctx: ProjectContext, plan: Path | None) -> int:
    stamps = GateStamps(ctx)
    state = stamps.read_workflow_state()
    if state.get("phase") == "STEP0":
        print(
            "绝对门禁：phase=STEP0 — 须用户「可以继续」进入 PLANNING 后再「确认规划」",
            file=sys.stderr,
        )
        return 1
    plan_path = stamps.resolve_plan_path(state)
    if plan is not None:
        plan_path = plan if plan.is_absolute() else ctx.root / plan
    if plan_path is None or not plan_path.is_file():
        print(
            "绝对门禁：workflow_state.plan 未填写或文件不存在 — 禁止 gate plan",
            file=sys.stderr,
        )
        return 1
    mat_errors = stamps.validate_materials_for_plan(plan_path)
    if mat_errors:
        print("Gate plan FAILED — 材料准入绝对门禁:", file=sys.stderr)
        for err in mat_errors:
            print(f"  {err}", file=sys.stderr)
        return 1
    if _run_harness_logged(ctx, tier="contracts", stem="gate-plan_harness-contracts") != 0:
        return 1
    spec = PlanSpec(ctx)
    spec_errors = spec.check_plan(plan_path.resolve())
    if _run_logged_inline(
        ctx,
        bucket="dev",
        stem="gate-plan_check-plan-spec",
        label="check_plan_spec",
        errors=spec_errors,
    ):
        print("Gate plan FAILED — plan spec:", file=sys.stderr)
        return 1
    pipe_errors = PipelineChecker(ctx).run("plan")
    if _run_logged_inline(
        ctx,
        bucket="dev",
        stem="gate-plan_check-pipeline",
        label="check_pipeline --gate plan",
        errors=pipe_errors,
    ):
        print("Gate plan FAILED — pipeline:", file=sys.stderr)
        return 1
    plan_rel = ctx.rel(plan_path) if plan is not None else state.get("plan", "").strip()
    stamps.write_plan_gate_stamp(plan_rel)
    print("\nGate plan OK (analyze passed · plan.ok stamped)")
    return 0


def gate_test(ctx: ProjectContext) -> int:
    stamps = GateStamps(ctx)
    errors = stamps.validate_plan_confirmed(require_phase_min="CAN_TEST")
    if errors:
        print("Gate test FAILED — 确认规划绝对门禁:", file=sys.stderr)
        for e in errors:
            print(f"  {e}", file=sys.stderr)
        return 1
    pipe_errors = PipelineChecker(ctx).run("test")
    if _run_logged_inline(
        ctx,
        bucket="test",
        stem="gate-test_check-pipeline",
        label="check_pipeline --gate test",
        errors=pipe_errors,
    ):
        return 1
    state = stamps.read_workflow_state()
    plan_line = state.get("plan", "").strip()
    test_line = state.get("test_plan", "").strip()
    if not plan_line or not test_line:
        print("绝对门禁：workflow_state 缺少 plan 或 test_plan — 禁止写 test.ok", file=sys.stderr)
        return 1
    stamps.write_test_gate_stamp(plan_rel=plan_line, test_plan_rel=test_line)
    print("\nGate test OK (test.ok stamped)")
    return 0


def gate_start(ctx: ProjectContext, step: int) -> int:
    stamps = GateStamps(ctx)
    chain = StepChain(ctx)
    errors = stamps.validate_test_stamp()
    if errors:
        print("Gate start FAILED — 绝对门禁:", file=sys.stderr)
        for e in errors:
            print(f"  {e}", file=sys.stderr)
        return 1
    if step < 1:
        print("Gate start FAILED: --step 须 >= 1", file=sys.stderr)
        return 1
    if step > 1:
        prior = chain.validate_step_chain_closed(step - 1, require_pass=True)
        if prior:
            print("Gate start FAILED — 联动门禁:", file=sys.stderr)
            for e in prior:
                print(f"  {e}", file=sys.stderr)
            return 1
    state = stamps.read_workflow_state()
    plan_line = state.get("plan", "").strip()
    stamps.write_code_gate_stamp(plan_rel=plan_line, step=step)
    print(
        f"\nGate start OK (code.ok stamped for step {step})\n"
        "下一步：更新 workflow_state → phase=CAN_CODE · agent=dev · step=N"
    )
    return 0


def gate_verify(ctx: ProjectContext, step: int, *, require_pass: bool = True) -> int:
    errors = VerifyChecker(ctx).run(step, require_pass=require_pass)
    if _run_logged_inline(
        ctx,
        bucket="verify",
        stem=f"gate-verify_step{step}",
        label=f"check_verify --step {step}",
        errors=errors,
    ):
        return 1
    print("\nGate verify OK")
    return 0


def gate_step(
    ctx: ProjectContext,
    step: int,
    *,
    pytest_k: str | None = None,
    pytest_extra: list[str] | None = None,
    guardian: bool | None = None,
) -> int:
    stamps = GateStamps(ctx)
    chain = StepChain(ctx)
    confirm_errors = stamps.validate_plan_confirmed(require_phase_min="CAN_CODE")
    chain_errors = chain.validate_step_chain_closed(step, require_pass=True)
    if confirm_errors or chain_errors:
        print("Gate step FAILED — 联动门禁 (Dev→Test→Verify):", file=sys.stderr)
        for e in confirm_errors + chain_errors:
            print(f"  {e}", file=sys.stderr)
        from aegis_govern.core.feedback import print_remediation

        print_remediation(
            ctx, stage=f"gate.step:{step}", errors=confirm_errors + chain_errors
        )
        return 1
    if (
        _run_harness_logged(
            ctx,
            tier="full",
            stem=f"gate-step_harness-full_step{step}",
            pytest_k=pytest_k,
            extra=pytest_extra,
        )
        != 0
    ):
        from aegis_govern.core.feedback import print_remediation

        print_remediation(ctx, stage=f"gate.step.harness:{step}", errors=["harness full failed"])
        return 1
    if not pytest_k and pytest_available():
        cw = profile_pytest_paths(ctx, "pytest_contract_workflow") or [
            "src/tests/contract",
            "src/tests/workflow",
        ]
        if (
            _run_pytest_logged(
                ctx,
                paths=cw,
                bucket="test",
                stem=f"gate-step_pytest-contract-workflow_step{step}",
                exclude_pending=True,
            )
            != 0
        ):
            return 1
    static_cmd = _profile_cmd(ctx, "pr", "static_quality") or _profile_cmd(
        ctx, "step", "static_quality"
    )
    if static_cmd:
        if (
            _run_logged(
                ctx,
                bucket="dev",
                stem=f"gate-step_static-quality_step{step}",
                cmd=shlex_split(static_cmd),
            )
            != 0
        ):
            return 1
    reg_errors = RegressionChecker(ctx).run_step(step, require_pass=True)
    if _run_logged_inline(
        ctx,
        bucket="test",
        stem=f"gate-step_check-test-regression_step{step}",
        label=f"check_test_regression --step {step}",
        errors=reg_errors,
    ):
        return 1
    if gate_verify(ctx, step, require_pass=True) != 0:
        return 1
    pipe_errors = PipelineChecker(ctx).run("step", step=step)
    if _run_logged_inline(
        ctx,
        bucket="dev",
        stem=f"gate-step_check-pipeline_step{step}",
        label=f"check_pipeline --gate step --step {step}",
        errors=pipe_errors,
    ):
        return 1

    from aegis_govern.core.solo import solo_gate_errors

    beh_errs = solo_gate_errors(ctx, stage="step")
    if beh_errs:
        print("Gate step FAILED — solo behaviour:", file=sys.stderr)
        for e in beh_errs:
            print(f"  {e}", file=sys.stderr)
        return 1

    from aegis_govern.core.guardian import guardian_enabled, run_guardian

    if guardian_enabled(ctx, flag=guardian):
        report = run_guardian(ctx, step, record=True)
        print(f"Guardian: {report.summary()}")
        if not report.ok:
            print("Gate step FAILED — Guardian 对抗审:", file=sys.stderr)
            for f in report.findings:
                if f.severity == "high":
                    print(f"  [{f.code}] {f.detail} ({f.path})", file=sys.stderr)
            return 1

    stamps.clear_code_gate_stamp()
    print("\nGate step OK (harness · pytest · static · verify · guardian? · solo?)")
    print("code.ok 已作废 — 下一 Step 须用户「可以开始」+ gate start")
    return 0


def gate_delivery(ctx: ProjectContext) -> int:
    from aegis_govern.core.usability import enforcement_errors

    ue = enforcement_errors(ctx, stage="delivery")
    if ue:
        print("Gate delivery FAILED — usability enforcement:", file=sys.stderr)
        for e in ue:
            print(f"  {e}", file=sys.stderr)
        return 1
    from aegis_govern.core.solo import solo_gate_errors

    beh_errs = solo_gate_errors(ctx, stage="delivery")
    if beh_errs:
        print("Gate delivery FAILED — solo behaviour:", file=sys.stderr)
        for e in beh_errs:
            print(f"  {e}", file=sys.stderr)
        return 1
    stamps = GateStamps(ctx)
    errors = stamps.validate_plan_confirmed(require_phase_min="CAN_TEST")
    if errors:
        print("Gate delivery FAILED — 确认规划绝对门禁:", file=sys.stderr)
        for e in errors:
            print(f"  {e}", file=sys.stderr)
        return 1
    final_errors = RegressionChecker(ctx).run_final(require_pass=True)
    if _run_logged_inline(
        ctx,
        bucket="test",
        stem="gate-delivery_check-test-final-regression",
        label="check_test_regression --final",
        errors=final_errors,
    ):
        return 1

    # 前端 Profile：delivery_cmd（如 activate.sh）替代 pytest 全量
    harness = {}
    profile_yaml = ctx.profile_dir() / "profile.yaml"
    if profile_yaml.is_file():
        data = yaml.safe_load(profile_yaml.read_text(encoding="utf-8")) or {}
        harness = data.get("harness") or {}
    delivery_cmd = harness.get("delivery_cmd")
    if delivery_cmd:
        cmd = shlex_split(expand_command(ctx, str(delivery_cmd)))
        if _run_logged(ctx, bucket="test", stem="gate-delivery_profile-cmd", cmd=cmd) != 0:
            return 1
    else:
        if not pytest_available():
            print("⚠ pytest missing — uv sync --extra dev", file=sys.stderr)
            return 1
        full_paths = profile_pytest_paths(ctx, "pytest_full_regression") or [
            "src/tests/contract",
            "src/tests/workflow",
            "src/tests/integration",
            "tests",
        ]
        if (
            _run_pytest_logged(
                ctx,
                paths=full_paths,
                bucket="test",
                stem="gate-delivery_pytest-full-regression",
                exclude_pending=True,
            )
            != 0
        ):
            return 1
    pipe_errors = PipelineChecker(ctx).run("delivery")
    if _run_logged_inline(
        ctx,
        bucket="dev",
        stem="gate-delivery_check-pipeline",
        label="check_pipeline --gate delivery",
        errors=pipe_errors,
    ):
        return 1
    print("\nGate delivery OK (终轮回归 · 下一步: aegisctl commit-check → 可以提交)")
    return 0


def gate_pr(ctx: ProjectContext) -> int:
    from aegis_govern.core.usability import enforcement_errors

    ue = enforcement_errors(ctx, stage="pr")
    if ue:
        print("Gate pr FAILED — usability enforcement:", file=sys.stderr)
        for e in ue:
            print(f"  {e}", file=sys.stderr)
        return 1

    from aegis_govern.core.checks.comment_cli import run_check

    cerr, py_n, ts_n = run_check(ctx, "changed")
    if _run_logged_inline(
        ctx,
        bucket="dev",
        stem="gate-pr_comments-changed",
        label=f"comments --changed ({py_n} py / {ts_n} ts)",
        errors=cerr,
    ):
        return 1

    if _run_harness_logged(ctx, tier="full", stem="gate-pr_harness-full") != 0:
        return 1
    pipe_errors = PipelineChecker(ctx).run("state")
    if _run_logged_inline(
        ctx,
        bucket="dev",
        stem="gate-pr_check-pipeline-state",
        label="check_pipeline --gate state",
        errors=pipe_errors,
    ):
        return 1
    if not pytest_available():
        print("⚠ pytest missing — uv sync --extra dev", file=sys.stderr)
        return 1
    cw = profile_pytest_paths(ctx, "pytest_contract_workflow") or [
        "src/tests/contract",
        "src/tests/workflow",
    ]
    if (
        _run_pytest_logged(
            ctx,
            paths=cw,
            bucket="test",
            stem="gate-pr_pytest",
            exclude_pending=False,
        )
        != 0
    ):
        return 1
    for chk in _profile_gate(ctx, "pr").get("extra_checks") or []:
        raw = str(chk.get("command", "")).strip()
        cid = str(chk.get("id", "extra"))
        if not raw:
            continue
        cmd = shlex_split(expand_command(ctx, raw))
        if _run_logged(ctx, bucket="dev", stem=f"gate-pr_{cid}", cmd=cmd) != 0:
            print(f"Gate pr FAILED — {cid}", file=sys.stderr)
            return 1
    # pr-trace：有 PR body 时硬校验；无 body 则跳过（避免本地 gate pr 误杀）
    body = os.environ.get("AEGIS_PR_BODY") or os.environ.get("GITHUB_PR_BODY") or ""
    body_file = os.environ.get("AEGIS_PR_BODY_FILE")
    if body_file and Path(body_file).is_file():
        body = Path(body_file).read_text(encoding="utf-8")
    if body.strip() and _profile_gate(ctx, "pr_traceability"):
        from aegis_govern.core.pipeline.pr_traceability import check_pr_body

        terr = check_pr_body(ctx, body)
        if _run_logged_inline(
            ctx,
            bucket="dev",
            stem="gate-pr_pr-trace",
            label="pr-traceability",
            errors=terr,
        ):
            return 1
    print("\nGate pr OK (T4.5 full)")
    return 0


def gate_gate0(ctx: ProjectContext) -> int:
    if _run_harness_logged(ctx, tier="full", stem="gate-gate0_harness-full") != 0:
        return 1
    if not pytest_available():
        print("⚠ pytest missing — uv sync --extra dev", file=sys.stderr)
        return 1
    cw = profile_pytest_paths(ctx, "pytest_contract_workflow") or [
        "src/tests/contract",
        "src/tests/workflow",
    ]
    if (
        _run_pytest_logged(
            ctx,
            paths=cw,
            bucket="test",
            stem="gate-gate0_pytest",
            exclude_pending=True,
        )
        != 0
    ):
        return 1
    static_cmd = _profile_cmd(ctx, "pr", "static_quality")
    if static_cmd:
        if _run_logged(ctx, bucket="dev", stem="gate-gate0_static-quality", cmd=shlex_split(static_cmd)) != 0:
            return 1
    print("\nGate gate0 prep OK (enable full pytest in CI when AC suite green)")
    return 0


def gate_docs_sync(ctx: ProjectContext) -> int:
    cfg = _profile_gate(ctx, "docs_sync")
    cmd_str = cfg.get("command")
    if cmd_str:
        return _run_logged(
            ctx,
            bucket="dev",
            stem="gate-docs-sync",
            cmd=shlex_split(expand_command(ctx, str(cmd_str))),
        )
    # fallback: generic docs_baseline gate（无策略则 exit 0）
    return _run_logged(
        ctx,
        bucket="dev",
        stem="gate-docs-sync",
        cmd=[
            sys.executable,
            "-m",
            "aegis_govern.core.checks.docs_baseline",
            "--root",
            str(ctx.root),
            "gate",
        ],
    )


def gate_analyze(ctx: ProjectContext, plan: Path | None) -> int:
    stamps = GateStamps(ctx)
    state = stamps.read_workflow_state()
    plan_path = stamps.resolve_plan_path(state)
    if plan is not None:
        plan_path = plan if plan.is_absolute() else ctx.root / plan
    if plan_path is None or not plan_path.is_file():
        print("Gate analyze FAILED: plan 无效", file=sys.stderr)
        return 1
    errors = PlanSpec(ctx).check_plan(plan_path.resolve())
    return _run_logged_inline(
        ctx,
        bucket="dev",
        stem="gate-analyze_check-plan-spec",
        label="check_plan_spec",
        errors=errors,
    )


def gate_harness_eval(ctx: ProjectContext, case_ids: list[str] | None = None) -> int:
    ids = set(case_ids) if case_ids else None
    results = run_all(case_ids=ids)
    label = "harness-eval (HE-01..10)"

    # frontend ceremony / lane → 追加 WHE-01..05
    from aegis_govern.core.conformance.eval_frontend import (
        run_all as run_whe,
        should_run_whe,
        summary_line as whe_summary,
    )

    whe_results = []
    if should_run_whe(ctx):
        whe_ids = None
        if ids:
            whe_ids = {i for i in ids if i.startswith("WHE-")}
            # if user only asked HE-*, skip WHE; if mixed/empty filter, run matching WHE
            if not whe_ids and any(i.startswith("HE-") for i in ids):
                whe_ids = set()  # explicitly empty → skip
            elif not whe_ids:
                whe_ids = None  # run all WHE when no HE filter applied to WHE
        if whe_ids is None or whe_ids:
            whe_results = run_whe(case_ids=whe_ids or None)
            results = list(results) + list(whe_results)
            label = "harness-eval (HE + WHE)"

    errors = [f"{r.id} {r.name}: {r.detail}" for r in results if not r.ok]
    code = _run_logged_inline(
        ctx,
        bucket="dev",
        stem="gate-harness-eval",
        label=label,
        errors=errors,
    )
    for r in results:
        mark = "OK" if r.ok else "FAIL"
        print(f"  [{mark}] {r.id} {r.name} — {r.detail}")
    print(summary_line(results))
    if whe_results:
        print(whe_summary(whe_results))
    if code == 0:
        print("Gate harness-eval OK")
    return code


def gate_harness_gc(ctx: ProjectContext, *, strict: bool = False) -> int:
    from aegis_govern.core.harness.gc import run_gc

    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    code = run_gc(ctx, strict=strict)
    finished = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    body = "\n".join(
        [
            "# Gate 结论：`gate-harness-gc`",
            "",
            f"- 时间(UTC): {started} → {finished}",
            f"- strict: {strict}",
            f"- exit_code: {code}",
            "",
        ]
    )
    ref = PipelineArtifacts(ctx).write_artifact(
        bucket="dev", stem="gate-harness-gc", content=body
    )
    print(f"Wrote {ref.relpath}")
    return code


def gate_harness(
    ctx: ProjectContext,
    *,
    tier: str = "full",
    pytest_k: str | None = None,
    skip_pytest: bool = False,
) -> int:
    ext = harness_subprocess_cmd(ctx, tier=tier, pytest_k=pytest_k)
    if ext:
        print(f"\n▶ {' '.join(ext)}")
        return subprocess.run(ext, cwd=ctx.root).returncode
    results, tier_label = run_harness(
        ctx, tier=tier, pytest_k=pytest_k, skip_pytest=skip_pytest
    )
    for r in results:
        mark = "OK" if r.ok else "FAIL"
        print(f"  [{mark}] {r.check_id}: {r.label}")
        if not r.ok:
            print(f"         {r.detail}")
    failed = [r for r in results if not r.ok]
    print(f"Harness {tier_label}: {len(results) - len(failed)}/{len(results)} passed")
    return 0 if not failed else 1


def gate_red_team(
    ctx: ProjectContext,
    case_ids: list[str] | None = None,
    *,
    ci_subset: bool = False,
    repo_only: bool = False,
) -> int:
    from aegis_govern.core.conformance.redteam import run_all as run_rt
    from aegis_govern.core.conformance.redteam import summary_line as rt_summary

    ids = set(case_ids) if case_ids else None
    results = run_rt(case_ids=ids, ci_subset=ci_subset, repo_only=repo_only)
    for r in results:
        mark = "OK" if r.ok else "FAIL"
        print(f"  [{mark}] {r.id} ({r.kind}) — {r.detail}")
    print(rt_summary(results))
    return 0 if results and all(r.ok for r in results) else 1


def gate_conformance(ctx: ProjectContext, case_ids: set[str] | None = None) -> int:
    results = run_all(case_ids=case_ids)
    for r in results:
        mark = "OK" if r.ok else "FAIL"
        print(f"  [{mark}] {r.id} {r.name} — {r.detail}")
    print(summary_line(results))
    return 0 if all(r.ok for r in results) else 1


def gate_status(ctx: ProjectContext) -> int:
    from aegis_govern.core.flow_view import flow_ascii
    from aegis_govern.core.loop import compute_next, format_next

    stamps = GateStamps(ctx)
    state = stamps.read_workflow_state()
    status = stamps.stamp_status()
    print("Aegis Harness status")
    print(f"  root:     {ctx.root}")
    print(f"  profile:  {ctx.profile}")
    print(f"  pipeline: {ctx.pipeline_relpath}")
    print(f"  phase:    {state.get('phase', '—')}")
    print(f"  agent:    {state.get('agent', '—')}")
    print(f"  step:     {state.get('step', '—')}")
    print(
        f"  stamps:   materials={status['materials']} plan={status['plan']} "
        f"test={status['test']} code={status['code']}"
    )
    print()
    print(flow_ascii(ctx))
    print()
    print(format_next(ctx, compute_next(ctx)))
    print()
    print(f"  drive: {ctx.cli_name} solo · {ctx.cli_name} next · {ctx.cli_name} commit-check")
    return 0


def gate_next(
    ctx: ProjectContext,
    *,
    apply_safe: bool = False,
    force_manual: bool = False,
) -> int:
    from aegis_govern.core.ceremony import load_tier
    from aegis_govern.core.flow_view import flow_ascii
    from aegis_govern.core.loop import apply_safe_next, compute_next, format_next
    from aegis_govern.core.solo import enrich_next_with_instincts, is_solo

    auto = apply_safe and not force_manual
    if not force_manual and not apply_safe and is_solo(ctx) and load_tier(ctx).value == "hotfix":
        nxt = compute_next(ctx)
        if nxt.stage == "materials":
            auto = True

    if auto:
        rc, msg = apply_safe_next(ctx)
        print(msg)
        print(flow_ascii(ctx))
        print()
        print(enrich_next_with_instincts(ctx, format_next(ctx)))
        return 0 if rc == 0 else rc

    print(flow_ascii(ctx))
    print()
    print(enrich_next_with_instincts(ctx, format_next(ctx)))
    return 0


def gate_commit_check(ctx: ProjectContext) -> int:
    from aegis_govern.core.feedback import print_remediation
    from aegis_govern.core.loop import commit_check_errors
    from aegis_govern.core.solo import solo_doctor_errors

    errs = solo_doctor_errors(ctx) + commit_check_errors(ctx)
    if errs:
        print("Commit-check FAILED — 提交前硬门:", file=sys.stderr)
        for e in errs:
            print(f"  {e}", file=sys.stderr)
        print_remediation(ctx, stage="commit-check", errors=errs)
        print(
            f"  tip: {ctx.cli_name} next · {ctx.cli_name} solo · {ctx.cli_name} doctor",
            file=sys.stderr,
        )
        return 1
    print("Commit-check OK（hooks · comments · harness）— 可以提交")
    return 0

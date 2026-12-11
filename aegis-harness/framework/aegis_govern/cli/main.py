"""aegisctl CLI 入口。

作用：main 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import argparse
from pathlib import Path

from aegis_govern.cli.audit import (
    audit_anchor,
    audit_bom,
    audit_compliance,
    audit_export,
    audit_merkle,
    audit_pilot,
    audit_reconstruct,
    audit_retain,
    audit_session_rotate,
    audit_session_show,
    audit_verify,
    cmd_benchmark,
    cmd_hooks_check,
    cmd_inventory,
)
from aegis_govern.cli.control_plane import (
    cmd_ceremony_set,
    cmd_ceremony_show,
    cmd_certify,
    cmd_explain,
    cmd_halt,
    cmd_halt_status,
    cmd_resume,
)
from aegis_govern.cli.doctor import doctor
from aegis_govern.cli.gate import (
    gate_analyze,
    gate_conformance,
    gate_delivery,
    gate_docs_sync,
    gate_gate0,
    gate_harness,
    gate_harness_eval,
    gate_harness_gc,
    gate_materials,
    gate_plan,
    gate_pr,
    gate_red_team,
    gate_start,
    gate_status,
    gate_step,
    gate_test,
    gate_verify,
)
from aegis_govern.cli.init_cmd import (
    format_init_readiness,
    init_message,
    init_project,
    init_readiness_errors,
)
from aegis_govern.cli.mcp_cmd import mcp_serve
from aegis_govern.cli.skill_cmd import skill_activate, skill_sign, skill_validate
from aegis_govern.cli.taxonomy_cmd import taxonomy_cmd
from aegis_govern.core.project import ProjectContext


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="aegisctl",
        description="Aegis Harness — Agentic SDLC Control Plane",
    )
    parser.add_argument("--root", type=Path, default=None, help="项目根（默认向上发现 .aegis/）")
    parser.add_argument(
        "--lane",
        default=None,
        help="多轨 lane（如 backend / frontend；读 .aegis/config.yaml lanes）",
    )
    sub = parser.add_subparsers(dest="command")

    init_p = sub.add_parser("init", help="初始化 .aegis/ · pipeline · Cursor 模板")
    init_p.add_argument("--profile", default="minimal")
    init_p.add_argument(
        "--tier",
        default="standard",
        choices=["hotfix", "standard", "regulated"],
        help="ceremony_tier（默认 standard）",
    )
    init_p.add_argument(
        "--mode",
        default=None,
        choices=["solo", "hard-solo"],
        help="solo=单人成军打满；hard-solo=+radius/sandbox/ring/非空 fixtures",
    )
    init_p.add_argument(
        "--strict",
        action="store_true",
        help="就绪 blocker 存在时非零退出（推荐 solo 首次 init）",
    )
    init_p.add_argument(
        "--no-pre-commit",
        action="store_true",
        help="solo 下跳过 pre-commit 自动 install",
    )
    init_p.add_argument(
        "--no-daemon",
        action="store_true",
        help="跳过默认拉起 hookd（亦可用 AEGIS_NO_DAEMON=1）",
    )
    init_p.add_argument("path", nargs="?", type=Path, default=Path.cwd())

    new_p = sub.add_parser("new", help="创建空项目 + solo init + sync（v0.5）")
    new_p.add_argument("path", type=Path)
    new_p.add_argument("--template", default="minimal", choices=["minimal"])
    new_p.add_argument("--no-git", action="store_true")
    new_p.add_argument("--no-pre-commit", action="store_true")
    new_p.add_argument("--no-daemon", action="store_true")

    cursor_p = sub.add_parser("cursor", help="Cursor 宿主同步")
    cursor_sub = cursor_p.add_subparsers(dest="cursor_cmd", required=True)
    cursor_sync_p = cursor_sub.add_parser("sync", help="同步 hooks · rules · mcp.json → .cursor/")
    cursor_sync_p.add_argument("path", nargs="?", type=Path, default=Path.cwd())

    ready_p = sub.add_parser(
        "ready",
        help="开源就绪检查（QUICKSTART 黄金路径）",
    )
    ready_p.add_argument("--skip-conformance", action="store_true")
    ready_p.add_argument("path", nargs="?", type=Path, default=Path.cwd())

    setup_p = sub.add_parser(
        "setup",
        help="一步打满托管 coding：init(solo) + 双轨 + src 布局 + 官方栈 + MCP",
    )
    setup_p.add_argument("--profile", default="fullstack")
    setup_p.add_argument(
        "--tier",
        default="standard",
        choices=["hotfix", "standard", "regulated"],
    )
    setup_p.add_argument(
        "--mode",
        default="solo",
        choices=["solo", "hard-solo"],
    )
    setup_p.add_argument(
        "--stack",
        action="append",
        dest="stacks",
        default=None,
        help="官方栈（可重复）；默认 fastapi+react-ts",
    )
    setup_p.add_argument("--no-mcp", action="store_true")
    setup_p.add_argument("--force", action="store_true", help="覆盖已安装栈文件")
    setup_p.add_argument("--yes", action="store_true", help="非交互（保留兼容）")
    setup_p.add_argument("path", nargs="?", type=Path, default=Path.cwd())

    scaf_p = sub.add_parser("scaffold", help="业务布局 / 双轨 / 安装官方栈")
    scaf_p.add_argument("--list", action="store_true", dest="list_stacks")
    scaf_p.add_argument("--layout", action="store_true")
    scaf_p.add_argument("--lanes", action="store_true")
    scaf_p.add_argument("--stack", default=None)
    scaf_p.add_argument("--force", action="store_true")

    cons_p = sub.add_parser("console", help="本地上手台（双页 · 不写 stamp）")
    cons_p.add_argument("--host", default="127.0.0.1")
    cons_p.add_argument("--port", type=int, default=8765)
    cons_p.add_argument("--no-open", action="store_true", help="不自动打开浏览器")

    doc_p = sub.add_parser("doctor", help="hooks · profile · conformance 自检")
    doc_p.add_argument("--skip-conformance", action="store_true")

    cer = sub.add_parser("ceremony", help="仪式档位 hotfix|standard|regulated")
    cer_sub = cer.add_subparsers(dest="ceremony_cmd", required=True)
    cer_sub.add_parser("show", help="显示当前档位与开关")
    cer_set = cer_sub.add_parser("set", help="设置档位")
    cer_set.add_argument("tier", choices=["hotfix", "standard", "regulated"])

    halt_p = sub.add_parser("halt", help="Kill switch：冻结业务写路径")
    halt_p.add_argument("--reason", default="manual halt")
    halt_p.add_argument(
        "--only-lane",
        default=None,
        dest="halt_lane",
        help="仅冻结指定 lane（默认 *）",
    )
    halt_p.add_argument("--status", action="store_true", help="仅查看 halt 状态")

    resume_p = sub.add_parser("resume", help="解除 halt（需 token）")
    resume_p.add_argument("--token", required=True)
    resume_p.add_argument("--second-token", default=None, help="regulated 双人令牌")

    exp_p = sub.add_parser("explain", help="解释一条 PDR")
    exp_p.add_argument("pdr_id")

    cert_p = sub.add_parser("certify", help="出具 Conformance 证书")
    cert_p.add_argument(
        "--level",
        default="bronze",
        choices=["bronze", "silver", "gold", "platinum"],
    )

    sub.add_parser("status", help="stamp · phase · 下一步口令一览")
    next_p = sub.add_parser("next", help="一人闭环：下一句人类口令 + 下一命令（solo hotfix 自动安全步）")
    next_p.add_argument(
        "--apply-safe",
        action="store_true",
        help="强制自动执行无风险 gate（materials --na）",
    )
    next_p.add_argument(
        "--no-apply-safe",
        action="store_true",
        help="关闭 solo hotfix 默认自动安全步",
    )
    sub.add_parser(
        "solo",
        help="单人成军态势舱：next + dirty 分组 + denies（Solo Closure O2）",
    )
    # v0.5 驾驶舱别名（不删原命令）
    sub.add_parser("go", help="别名：advance --apply（按 next 执行既有 gate）")
    sub.add_parser("check", help="别名：commit-check（提交前硬门）")
    sub.add_parser(
        "drive",
        help="打印日常四动词：solo · next · go · check",
    )
    scen = sub.add_parser("scenario", help="产品场景：hotfix-solo / pr-team / regulated-delivery")
    scen_sub = scen.add_subparsers(dest="scenario_cmd", required=True)
    scen_sub.add_parser("list", help="列出场景")
    scen_show = scen_sub.add_parser("show", help="显示场景命令剧本")
    scen_show.add_argument("id", help="hotfix-solo | pr-team | regulated-delivery")
    adv = sub.add_parser(
        "advance",
        help="按 next 执行既有 gate（不改 stamp 语义）· Reach R3",
    )
    adv.add_argument("--apply", action="store_true", help="真正执行 gate")
    adv.add_argument("--na", action="store_true", help="materials 阶段允许 --na")
    adv.add_argument("--materials", type=Path, default=None)
    adv.add_argument("--plan", type=Path, default=None)
    adv.add_argument("--step", type=int, default=None)

    ph = sub.add_parser(
        "phase",
        help="推进 workflow_state.phase（可以继续→PLANNING 等；校验 stamp）",
    )
    ph_sub = ph.add_subparsers(dest="phase_cmd", required=True)
    ph_sub.add_parser("show", help="显示当前 phase")
    ph_set = ph_sub.add_parser("set", help="设置 phase（须满足 stamp 前置）")
    ph_set.add_argument(
        "target",
        help="STEP0 | PLANNING | CAN_TEST | CAN_CODE | DELIVERY",
    )

    rad = sub.add_parser("radius", help="Step 爆炸半径 allowlist（Reach R2）")
    rad_sub = rad.add_subparsers(dest="radius_cmd", required=True)
    rad_sub.add_parser("show", help="显示 .aegis/radius.yaml")
    rad_set = rad_sub.add_parser("set", help="设置本 Step 允许前缀")
    rad_set.add_argument("--step", type=int, required=True)
    rad_set.add_argument(
        "--allow",
        nargs="+",
        required=True,
        help="允许路径前缀，如 src/foo/ src/bar/",
    )
    rad_set.add_argument(
        "--enforce",
        action="store_true",
        help="同时打开 radius.enforce",
    )
    rad_sub.add_parser("off", help="关闭 enforce（保留 allow 配置）")

    sub.add_parser(
        "commit-check",
        help="提交前硬门：hooks · comments(changed) · harness auto",
    )

    harness_p = sub.add_parser("harness", help="Profile 静态 harness（tier L0–L2 + pytest）")
    harness_p.add_argument(
        "--tier",
        default="auto",
        choices=["contracts", "boundaries", "step", "full", "auto"],
    )
    harness_p.add_argument("--pytest-k", default=None, help="pytest -k 表达式")
    harness_p.add_argument("--skip-pytest", action="store_true")

    audit_p = sub.add_parser("audit", help="证据 hash chain 校验与导出")
    audit_sub = audit_p.add_subparsers(dest="audit_cmd", required=True)
    av = audit_sub.add_parser("verify", help="校验 chain.jsonl 完整性")
    av.add_argument(
        "--strict",
        action="store_true",
        help="强制签名 + 时间单调 + stamp 引用核验（gold/platinum 同口径）",
    )
    exp = audit_sub.add_parser("export", help="导出 audit bundle")
    exp.add_argument("--out", type=Path, default=None)
    exp.add_argument("--from", dest="from_ts", default=None, help="起始时间 ISO/日期")
    exp.add_argument("--to", dest="to_ts", default=None, help="结束时间 ISO/日期")
    exp.add_argument("--session", dest="session_id", default=None, help="按 session 过滤")
    rec = audit_sub.add_parser("reconstruct", help="按 session 重建审计时间线")
    rec.add_argument("--session", dest="session_id", default=None)
    sess = audit_sub.add_parser("session", help="显示/轮换 audit session")
    sess.add_argument("session_cmd", nargs="?", default="show", choices=["show", "rotate"])
    ret = audit_sub.add_parser("retain", help="按 retention_days 干跑/归档过期证据")
    ret.add_argument("--apply", action="store_true", help="实际归档/删除（默认 dry-run）")
    ac = audit_sub.add_parser("compliance", help="导出第三方合规证据映射包")
    ac.add_argument("--out", type=Path, default=None)
    bom_p = audit_sub.add_parser("bom", help="Decision BOM 重建（G1）")
    bom_p.add_argument("decision_id", help="PDR id")
    audit_sub.add_parser("merkle", help="计算并校验 Merkle root（G4）")
    anc = audit_sub.add_parser("anchor", help="外锚固化当前 Merkle root（G4）")
    anc.add_argument("--note", default="")
    audit_sub.add_parser("pilot", help="导出强合规试点检查清单（G7）")
    tr = audit_sub.add_parser("transparency", help="透明日志外锚（H4）")
    tr.add_argument("--verify", action="store_true", help="仅校验")
    tr.add_argument("--note", default="")

    inv_p = sub.add_parser("inventory", help="生成 AIBOM（AI Bill of Materials）")
    sub.add_parser("hooks", help="Managed hooks 旁证检查（G2）")
    sub.add_parser("benchmark", help="公开对抗基准（G7）")
    peer_p = sub.add_parser("peer-benchmark", help="对标矩阵 + 内部基准（H13）")

    ind = sub.add_parser("independence", help="跨 harness 独立性 + DSSE（H1）")
    ind_sub = ind.add_subparsers(dest="ind_cmd", required=True)
    ind_sub.add_parser("check")
    ia = ind_sub.add_parser("attest")
    ia.add_argument("--implement", default="cursor")
    ia.add_argument("--reviewer", action="append", dest="reviewers", default=None)
    ia.add_argument("--subject", default="delivery")
    ind_sub.add_parser("verify")

    pol = sub.add_parser("policy", help="Policy-as-Code 导出（H2）")
    pol_sub = pol.add_subparsers(dest="policy_cmd", required=True)
    pol_sub.add_parser("export", help="导出 OPA Rego + Cedar")

    circ = sub.add_parser("circuit", help="级联熔断 / 预算（H5）")
    circ_sub = circ.add_subparsers(dest="circuit_cmd", required=True)
    circ_sub.add_parser("status")
    circ_sub.add_parser("reset")

    ident = sub.add_parser("identity", help="Agent TTL 凭证（H6）")
    ident_sub = ident.add_subparsers(dest="identity_cmd", required=True)
    ii = ident_sub.add_parser("issue")
    ii.add_argument("--agent", default="agent")
    ii.add_argument("--scope", default="sdlc-write")
    ii.add_argument("--ttl", type=int, default=3600)

    gw = sub.add_parser("gateway", help="Decision Gateway（H7）")
    gw.add_argument("path")
    gw.add_argument("--delete", action="store_true")
    gw.add_argument("--approved", action="store_true")

    sub.add_parser("instinct", help="失败→约束进化（H8）")

    om = sub.add_parser("operating-model", help="执行权≠判断权（H9）")
    om_sub = om.add_subparsers(dest="om_cmd", required=True)
    om_sub.add_parser("show")
    omc = om_sub.add_parser("check")
    omc.add_argument("--kind", default="compliance_signoff")
    omc.add_argument("--actor", default="agent", choices=["human", "agent"])

    beh = sub.add_parser("behaviour", help="Approved fixtures（H10）")
    beh_sub = beh.add_subparsers(dest="beh_cmd", required=True)
    beh_sub.add_parser("check")
    beh_sub.add_parser("manifest")

    sub.add_parser("monitor", help="上市后监控包（H11）")
    cab = sub.add_parser("cab", help="CAB 预审证据包（H12）")
    cab.add_argument("--out", type=Path, default=None)

    fr = sub.add_parser("freeze", help="Feature Freeze 状态（S0）")
    fr_sub = fr.add_subparsers(dest="freeze_cmd", required=True)
    fr_sub.add_parser("status", help="打印冻结范围与允许/禁止变更")

    sub.add_parser("coherence", help="Guides/Sensors 连贯度（H15）")

    traj = sub.add_parser("trajectory", help="导出失败轨迹包（P2 dataset）")
    traj_sub = traj.add_subparsers(dest="traj_cmd", required=True)
    te = traj_sub.add_parser("export", help="导出 PDR/evidence 轨迹 JSON+MD")
    te.add_argument("--out", type=Path, default=None)
    te.add_argument("--denies-only", action="store_true")

    host_p = sub.add_parser("host", help="Host Capability 契约（P2）")
    host_sub = host_p.add_subparsers(dest="host_cmd", required=True)
    host_sub.add_parser("check", help="探测多宿主适配 + 契约")
    host_sub.add_parser("write", help="写入 .aegis/host-contract.json")

    heal_p = sub.add_parser("heal", help="传感器自愈重跑（不写 stamp）")
    heal_p.add_argument(
        "--tier",
        default="auto",
        choices=["contracts", "boundaries", "step", "full", "auto"],
    )
    heal_p.add_argument("--skip-pytest", action="store_true")
    heal_p.add_argument("-k", "--pytest-k", default=None)

    sub.add_parser("capabilities", help="打印已硬化/实验能力面")

    mcp_p = sub.add_parser("mcp", help="MCP Server（stdio）")
    mcp_sub = mcp_p.add_subparsers(dest="mcp_cmd", required=True)
    mcp_sub.add_parser("serve", help="启动 MCP stdio server")

    daemon_p = sub.add_parser("daemon", help="本地 hookd 守护进程（性能快路径）")
    daemon_sub = daemon_p.add_subparsers(dest="daemon_cmd", required=True)
    ds = daemon_sub.add_parser("start", help="后台启动 hookd")
    ds.add_argument("--foreground", action="store_true", help="前台运行（调试）")
    daemon_sub.add_parser("stop", help="停止 hookd")
    daemon_sub.add_parser("status", help="hookd 状态")

    skill_p = sub.add_parser("skill", help="Dev Skill 治理")
    skill_sub = skill_p.add_subparsers(dest="skill_cmd", required=True)
    sv = skill_sub.add_parser("validate", help="校验 aegis.skill.yaml（+ 验签）")
    sv.add_argument("path", type=Path)
    sa = skill_sub.add_parser("activate", help="激活门禁：stamps · 路径 · 签名")
    sa.add_argument("path", type=Path)
    sa.add_argument("--write", dest="write_path", default=None, help="拟写路径（校验 permissions）")
    sa.add_argument("--agent", default=None)
    ss = skill_sub.add_parser("sign", help="为 skill 生成 HMAC 签名侧车")
    ss.add_argument("path", type=Path)

    pack_p = sub.add_parser("pack", help="行业 Compliance Pack")
    pack_sub = pack_p.add_subparsers(dest="pack_cmd", required=True)
    pack_sub.add_parser("list", help="列出可用 Pack")
    pa = pack_sub.add_parser("apply", help="应用 Pack（ceremony + S1 final_defaults）")
    pa.add_argument("pack_id")
    pack_sub.add_parser("show", help="显示当前 Pack")

    rt_p = sub.add_parser("runtime", help="Runtime Port 探测（沙箱/网络委托）")
    rt_sub = rt_p.add_subparsers(dest="runtime_cmd", required=True)
    rt_sub.add_parser("check", help="探测宿主 sandbox / network / kill_switch")
    rt_sub.add_parser("attest", help="签发可核验 runtime attestation（G3）")

    tax_p = sub.add_parser("taxonomy", help="失败税则 FT-*")
    tax_sub = tax_p.add_subparsers(dest="tax_cmd", required=True)
    tax_sub.add_parser("list", help="列出税则")
    tax_sub.add_parser("validate", help="校验税则完整性")
    tax_sub.add_parser("classify", help="从 stdin 启发式归类")
    td = tax_sub.add_parser("draft", help="生成回灌草稿")
    td.add_argument("--codes", nargs="*", default=None)

    cm_p = sub.add_parser("comments", help="注释门禁 CMNT-C")
    cm_g = cm_p.add_mutually_exclusive_group(required=True)
    cm_g.add_argument("--staged", action="store_true")
    cm_g.add_argument("--changed", action="store_true")
    cm_g.add_argument("--full", action="store_true")
    cm_g.add_argument(
        "--commit-hook",
        action="store_true",
        help="交互式 pre-commit（TTY 确认后补骨架）",
    )
    cm_p.add_argument("--no-fields", action="store_true")
    cm_p.add_argument("--no-blocks", action="store_true")
    cm_p.add_argument("--no-platform-error", action="store_true")
    cm_p.add_argument(
        "--non-interactive",
        action="store_true",
        help="commit-hook 强制非交互（仅拦截）",
    )

    prt = sub.add_parser("pr-trace", help="PR body 追溯（plan 路径 + AC ID）")
    prt.add_argument("--body-file", type=Path, default=None)

    prd = sub.add_parser("pr-diff", help="PR diff 策略（业务须伴随测试）")
    prd.add_argument("--base", default="origin/main")
    prd.add_argument("--test-only-title", default=None)

    gate_p = sub.add_parser("gate", help="stamp 垂直链门禁")
    gate_sub = gate_p.add_subparsers(dest="gate_cmd", required=True)

    gm = gate_sub.add_parser("materials", help="材料已齐 → materials.ok")
    gm.add_argument("--materials", type=Path)
    gm.add_argument("--na", action="store_true")
    gm.add_argument("--reason", default="")

    gp = gate_sub.add_parser("plan", help="确认规划 → plan.ok")
    gp.add_argument("--plan", type=Path)

    gate_sub.add_parser("test", help="Test 就绪 → test.ok")

    gs = gate_sub.add_parser("start", help="可以开始 → code.ok")
    gs.add_argument("--step", type=int, required=True)

    gstep = gate_sub.add_parser("step", help="Step N 全链验收盘")
    gstep.add_argument("-k", "--pytest", metavar="EXPR", dest="pytest_k")
    gstep.add_argument("--step", type=int, default=1)
    gstep.add_argument(
        "--guardian",
        action="store_true",
        default=None,
        help="强制开启 Guardian 只读对抗审",
    )
    gstep.add_argument(
        "--no-guardian",
        action="store_true",
        help="强制关闭 Guardian（覆盖 regulated 默认）",
    )
    gstep.add_argument("pytest_extra", nargs="*")

    gv = gate_sub.add_parser("verify", help="Verify 回合检查")
    gv.add_argument("--step", type=int, required=True)
    gv.add_argument("--require-pass", action="store_true", default=True)

    gate_sub.add_parser("delivery", help="终轮回归验收盘")
    gate_sub.add_parser("pr", help="PR 验收盘")
    gate_sub.add_parser("gate0", help="Gate 0 准备验收盘")

    gate_sub.add_parser("docs-sync", help="docs 认知基线分级门禁")

    ga = gate_sub.add_parser("analyze", help="plan↔contracts 分析")
    ga.add_argument("--plan", type=Path)

    ge = gate_sub.add_parser("harness-eval", help="L4 harness 黄金题回归")
    ge.add_argument("--case", action="append", dest="cases")

    ggc = gate_sub.add_parser("harness-gc", help="L4 harness 熵清理扫描")
    ggc.add_argument("--strict", action="store_true")

    gc = gate_sub.add_parser("conformance", help="Aegis 内置 HE-01..10 黄金题")
    gc.add_argument("--case", action="append", dest="cases")

    grt = gate_sub.add_parser("red-team", help="OWASP 对齐红队套件（≥50 + repo）")
    grt.add_argument("--case", action="append", dest="cases")
    grt.add_argument(
        "--ci-subset",
        action="store_true",
        help="仅跑 ci_subset=true 用例（红队 2.0 CI 快路径）",
    )
    grt.add_argument(
        "--repo-only",
        action="store_true",
        help="仅跑 repo_* 仓库级用例",
    )

    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0

    if args.command == "new":
        from aegis_govern.cli.new_cmd import cmd_new

        return cmd_new(
            args.path,
            template=args.template,
            no_git=bool(args.no_git),
            skip_pre_commit=bool(args.no_pre_commit),
            skip_daemon=bool(getattr(args, "no_daemon", False)),
        )
    if args.command == "cursor":
        from aegis_govern.cli.cursor_cmd import cmd_cursor_sync

        return cmd_cursor_sync(getattr(args, "path", None) or Path.cwd())
    if args.command == "setup":
        from aegis_govern.cli.setup_cmd import cmd_setup

        return cmd_setup(
            args.path,
            profile=args.profile,
            tier=args.tier,
            mode=args.mode,
            stacks=args.stacks,
            no_mcp=bool(args.no_mcp),
            force=bool(args.force),
        )
    if args.command == "console":
        from aegis_govern.cli.console_cmd import cmd_console

        return cmd_console(
            args.root or Path.cwd(),
            host=args.host,
            port=args.port,
            open_browser=not bool(args.no_open),
        )
    if args.command == "init":
        ctx = init_project(
            args.path,
            profile=args.profile,
            ceremony_tier=args.tier,
            mode=getattr(args, "mode", None),
            skip_pre_commit=bool(getattr(args, "no_pre_commit", False)),
            skip_daemon=bool(getattr(args, "no_daemon", False)),
        )
        msg = init_message(ctx)
        blockers = init_readiness_errors(ctx)
        if blockers:
            msg += format_init_readiness(ctx, blockers)
        print(msg)
        if getattr(args, "strict", False) and blockers:
            return 1
        return 0

    if args.command == "ready":
        from aegis_govern.core.daemon.client import try_cli_dispatch

        rc = try_cli_dispatch(["ready"], root=args.path)
        if rc is not None:
            return rc
        from aegis_govern.cli.ready_cmd import cmd_ready

        return cmd_ready(
            args.path,
            skip_conformance=bool(getattr(args, "skip_conformance", False)),
        )

    ctx = ProjectContext.discover(args.root or Path.cwd(), lane=args.lane)

    if args.command == "daemon":
        from aegis_govern.cli.daemon_cmd import (
            cmd_daemon_start,
            cmd_daemon_status,
            cmd_daemon_stop,
        )

        if args.daemon_cmd == "start":
            return cmd_daemon_start(ctx, foreground=bool(getattr(args, "foreground", False)))
        if args.daemon_cmd == "stop":
            return cmd_daemon_stop(ctx)
        return cmd_daemon_status(ctx)

    if args.command in ("solo", "next", "doctor"):
        from aegis_govern.core.daemon.client import try_cli_dispatch

        if args.command != "next" or not bool(getattr(args, "apply_safe", False)):
            rc = try_cli_dispatch([args.command], root=ctx.root)
            if rc is not None:
                return rc

    if args.command == "scaffold":
        from aegis_govern.cli.setup_cmd import cmd_scaffold

        return cmd_scaffold(
            ctx,
            list_only=bool(args.list_stacks),
            layout=bool(args.layout),
            lanes=bool(args.lanes),
            stack=args.stack,
            force=bool(args.force),
        )
    if args.command == "doctor":
        return doctor(ctx, skip_conformance=args.skip_conformance)
    if args.command == "solo":
        from aegis_govern.core.solo import format_solo_cockpit

        print(format_solo_cockpit(ctx).text())
        return 0
    if args.command == "advance":
        from aegis_govern.core.advance import advance_apply, advance_message

        if not getattr(args, "apply", False):
            print(advance_message(ctx))
            return 0
        return advance_apply(
            ctx,
            na=bool(getattr(args, "na", False)),
            materials=getattr(args, "materials", None),
            plan=getattr(args, "plan", None),
            step=getattr(args, "step", None),
        )
    if args.command == "phase":
        from aegis_govern.core.phase import set_phase, show_phase

        if args.phase_cmd == "show":
            return show_phase(ctx)
        return set_phase(ctx, args.target)
    if args.command == "radius":
        from aegis_govern.core.reach import load_radius, save_radius, set_step_allow

        if args.radius_cmd == "show":
            import json

            print(json.dumps(load_radius(ctx).to_dict(), indent=2, ensure_ascii=False))
            return 0
        if args.radius_cmd == "set":
            cfg = set_step_allow(
                ctx,
                args.step,
                list(args.allow),
                enforce=True if getattr(args, "enforce", False) else None,
            )
            if getattr(args, "enforce", False):
                cfg.enforce = True
                save_radius(ctx, cfg)
            print(f"radius step {args.step}: {cfg.steps.get(str(args.step))}")
            print(f"  enforce: {load_radius(ctx).enforce}")
            return 0
        if args.radius_cmd == "off":
            cfg = load_radius(ctx)
            cfg.enforce = False
            save_radius(ctx, cfg)
            print("radius.enforce=false")
            return 0
    if args.command == "ceremony":
        if args.ceremony_cmd == "show":
            return cmd_ceremony_show(ctx)
        if args.ceremony_cmd == "set":
            return cmd_ceremony_set(ctx, args.tier)
    if args.command == "halt":
        if args.status:
            return cmd_halt_status(ctx)
        return cmd_halt(ctx, reason=args.reason, lane=getattr(args, "halt_lane", None))
    if args.command == "resume":
        return cmd_resume(ctx, token=args.token, second_token=args.second_token)
    if args.command == "explain":
        return cmd_explain(ctx, args.pdr_id)
    if args.command == "certify":
        return cmd_certify(ctx, level=args.level)
    if args.command == "status":
        return gate_status(ctx)
    if args.command == "next":
        from aegis_govern.cli.gate import gate_next

        apply = bool(getattr(args, "apply_safe", False))
        force_manual = bool(getattr(args, "no_apply_safe", False))
        return gate_next(ctx, apply_safe=apply, force_manual=force_manual)
    if args.command == "go":
        from aegis_govern.core.advance import advance_apply

        return advance_apply(ctx, na=True)
    if args.command == "check":
        from aegis_govern.cli.gate import gate_commit_check

        return gate_commit_check(ctx)
    if args.command == "drive":
        cli = ctx.cli_name
        print("Aegis daily drive (v0.5):")
        print(f"  {cli} solo     # 态势舱")
        print(f"  {cli} next     # 下一口令（solo hotfix 自动 materials --na）")
        print(f"  {cli} go       # 执行 next 指向的 gate（= advance --apply）")
        print(f"  {cli} check    # 提交前硬门（= commit-check）")
        print(f"  tip: {cli} trajectory export --denies-only  # 失败轨迹")
        print(f"  tip: {cli} instinct                     # DENY→约束提示")
        return 0
    if args.command == "scenario":
        from aegis_govern.core.scenarios import get_scenario, list_scenarios, scenario_to_dict

        if args.scenario_cmd == "list":
            for s in list_scenarios():
                print(f"{s.id:22} {s.title} — {s.summary}")
            return 0
        s = get_scenario(args.id)
        if not s:
            print(f"ERR: unknown scenario {args.id!r}")
            return 1
        d = scenario_to_dict(s)
        print(f"# {d['title']} ({d['id']})")
        print(f"# tier={d['ceremony_tier']} pack={d['pack']} mode={d['mode']}")
        print(f"# {d['summary']}")
        print("")
        for c in d["commands"]:
            print(c)
        if d["id"] == "regulated-delivery":
            print("")
            print("# PoC: framework/packs/finance/POC-1DAY.md")
        return 0
    if args.command == "commit-check":
        from aegis_govern.cli.gate import gate_commit_check

        return gate_commit_check(ctx)
    if args.command == "harness":
        return gate_harness(
            ctx,
            tier=args.tier,
            pytest_k=args.pytest_k,
            skip_pytest=args.skip_pytest,
        )
    if args.command == "audit":
        if args.audit_cmd == "verify":
            return audit_verify(ctx, strict=bool(getattr(args, "strict", False)))
        if args.audit_cmd == "export":
            return audit_export(
                ctx,
                args.out,
                from_ts=getattr(args, "from_ts", None),
                to_ts=getattr(args, "to_ts", None),
                session_id=getattr(args, "session_id", None),
            )
        if args.audit_cmd == "reconstruct":
            return audit_reconstruct(ctx, getattr(args, "session_id", None))
        if args.audit_cmd == "session":
            if getattr(args, "session_cmd", "show") == "rotate":
                return audit_session_rotate(ctx)
            return audit_session_show(ctx)
        if args.audit_cmd == "retain":
            return audit_retain(ctx, apply=bool(getattr(args, "apply", False)))
        if args.audit_cmd == "compliance":
            return audit_compliance(ctx, getattr(args, "out", None))
        if args.audit_cmd == "bom":
            return audit_bom(ctx, args.decision_id)
        if args.audit_cmd == "merkle":
            return audit_merkle(ctx)
        if args.audit_cmd == "anchor":
            return audit_anchor(ctx, note=getattr(args, "note", "") or "")
        if args.audit_cmd == "pilot":
            return audit_pilot(ctx)
        if args.audit_cmd == "transparency":
            from aegis_govern.cli.trust_cmds import cmd_transparency

            return cmd_transparency(
                ctx,
                verify_only=bool(getattr(args, "verify", False)),
                note=getattr(args, "note", "") or "",
            )
    if args.command == "inventory":
        return cmd_inventory(ctx)
    if args.command == "hooks":
        return cmd_hooks_check(ctx)
    if args.command == "benchmark":
        return cmd_benchmark(ctx)
    if args.command == "peer-benchmark":
        from aegis_govern.cli.trust_cmds import cmd_peer_benchmark

        return cmd_peer_benchmark(ctx)
    if args.command == "independence":
        from aegis_govern.cli.trust_cmds import cmd_independence

        revs = getattr(args, "reviewers", None) or ["codex", "human"]
        return cmd_independence(
            ctx,
            args.ind_cmd,
            implement=getattr(args, "implement", "cursor"),
            reviewers=revs,
            subject=getattr(args, "subject", "delivery"),
        )
    if args.command == "policy":
        from aegis_govern.cli.trust_cmds import cmd_policy_export

        if args.policy_cmd == "export":
            return cmd_policy_export(ctx)
    if args.command == "circuit":
        from aegis_govern.cli.trust_cmds import cmd_circuit

        return cmd_circuit(ctx, args.circuit_cmd)
    if args.command == "identity":
        from aegis_govern.cli.trust_cmds import cmd_identity_issue

        if args.identity_cmd == "issue":
            return cmd_identity_issue(
                ctx, agent=args.agent, scope=args.scope, ttl=args.ttl
            )
    if args.command == "gateway":
        from aegis_govern.cli.trust_cmds import cmd_gateway

        return cmd_gateway(
            ctx, args.path, delete=bool(args.delete), approved=bool(args.approved)
        )
    if args.command == "instinct":
        from aegis_govern.cli.trust_cmds import cmd_instinct

        return cmd_instinct(ctx)
    if args.command == "operating-model":
        from aegis_govern.cli.trust_cmds import cmd_operating_model

        return cmd_operating_model(
            ctx,
            args.om_cmd,
            kind=getattr(args, "kind", None),
            actor=getattr(args, "actor", None),
        )
    if args.command == "behaviour":
        from aegis_govern.cli.trust_cmds import cmd_behaviour

        return cmd_behaviour(ctx, args.beh_cmd)
    if args.command == "monitor":
        from aegis_govern.cli.trust_cmds import cmd_monitor

        return cmd_monitor(ctx)
    if args.command == "cab":
        from aegis_govern.cli.trust_cmds import cmd_cab

        return cmd_cab(ctx, getattr(args, "out", None))
    if args.command == "trajectory":
        from aegis_govern.core.trajectory import export_trajectory

        if args.traj_cmd == "export":
            path = export_trajectory(
                ctx, out=getattr(args, "out", None), denies_only=bool(args.denies_only)
            )
            print(f"Wrote {path}")
            print(f"  md: {path.with_suffix('.md')}")
            return 0
    if args.command == "host":
        import json as _json

        from aegis_govern.core.host_contract import (
            check_host_contract,
            multi_host_consistency_errors,
            write_host_contract,
        )

        if args.host_cmd == "write":
            p = write_host_contract(ctx)
            print(f"Wrote {p}")
            return 0
        if args.host_cmd == "check":
            rep = check_host_contract(ctx)
            print(_json.dumps(rep.to_dict(), indent=2, ensure_ascii=False))
            for e in multi_host_consistency_errors(ctx):
                print(f"WARN: {e}")
            return 0 if rep.ok else 1
    if args.command == "heal":
        import json as _json

        from aegis_govern.core.heal import heal_sensors

        res = heal_sensors(
            ctx,
            tier=args.tier,
            skip_pytest=bool(args.skip_pytest),
            pytest_k=args.pytest_k,
        )
        print(_json.dumps(res.to_dict(), indent=2, ensure_ascii=False))
        for n in res.notes:
            print(n)
        return 0 if res.ok else 1
    if args.command == "capabilities":
        import json as _json

        from aegis_govern.core.capability import capability_surface

        print(_json.dumps(capability_surface(), indent=2, ensure_ascii=False))
        return 0
    if args.command == "freeze":
        from aegis_govern.cli.trust_cmds import cmd_freeze_status

        if args.freeze_cmd == "status":
            return cmd_freeze_status()
    if args.command == "coherence":
        from aegis_govern.cli.trust_cmds import cmd_coherence

        return cmd_coherence(ctx)
    if args.command == "mcp":
        if args.mcp_cmd == "serve":
            return mcp_serve(ctx)
    if args.command == "skill":
        if args.skill_cmd == "validate":
            return skill_validate(args.path, ctx)
        if args.skill_cmd == "activate":
            return skill_activate(
                ctx,
                args.path,
                write_path=getattr(args, "write_path", None),
                agent=getattr(args, "agent", None),
            )
        if args.skill_cmd == "sign":
            return skill_sign(ctx, args.path)
    if args.command == "pack":
        from aegis_govern.config.packs import active_pack, apply_pack, list_packs, load_pack

        if args.pack_cmd == "list":
            for pid in list_packs():
                p = load_pack(pid)
                print(f"  {p.id}: {p.name} (tier={p.ceremony_tier})")
            return 0
        if args.pack_cmd == "apply":
            p = apply_pack(ctx, args.pack_id)
            print(f"Pack applied: {p.id} → ceremony_tier={p.ceremony_tier}")
            return 0
        if args.pack_cmd == "show":
            p = active_pack(ctx)
            if not p:
                print("No pack active")
                return 0
            print(f"{p.id}: {p.name}")
            print(f"  tier: {p.ceremony_tier}")
            print(f"  controls: {', '.join(p.controls)}")
            return 0
    if args.command == "runtime":
        if args.runtime_cmd == "check":
            from aegis_govern.cli.control_plane import cmd_runtime_check

            return cmd_runtime_check(ctx)
        if args.runtime_cmd == "attest":
            from aegis_govern.cli.control_plane import cmd_runtime_attest

            return cmd_runtime_attest(ctx)
    if args.command == "taxonomy":
        return taxonomy_cmd(ctx, args.tax_cmd, codes=getattr(args, "codes", None))
    if args.command == "comments":
        if getattr(args, "commit_hook", False):
            from aegis_govern.core.checks.comment_commit_hook import run_commit_hook

            return run_commit_hook(
                ctx,
                interactive=False if args.non_interactive else None,
            )
        from aegis_govern.core.checks.comment_cli import main as comments_main

        mode_args: list[str] = []
        if args.staged:
            mode_args.append("--staged")
        elif args.changed:
            mode_args.append("--changed")
        else:
            mode_args.append("--full")
        if args.no_fields:
            mode_args.append("--no-fields")
        if args.no_blocks:
            mode_args.append("--no-blocks")
        if args.no_platform_error:
            mode_args.append("--no-platform-error")
        mode_args.extend(["--root", str(ctx.root)])
        return comments_main(mode_args)
    if args.command == "pr-trace":
        from aegis_govern.core.pipeline.pr_traceability import main as pr_main

        argv_pr: list[str] = ["--root", str(ctx.root)]
        if args.body_file:
            argv_pr.extend(["--body-file", str(args.body_file)])
        return pr_main(argv_pr)
    if args.command == "pr-diff":
        from aegis_govern.core.pipeline.pr_diff import main as pr_diff_main

        argv_diff: list[str] = ["--root", str(ctx.root), "--base", args.base]
        if args.test_only_title:
            argv_diff.extend(["--test-only-title", args.test_only_title])
        return pr_diff_main(argv_diff)
    if args.command == "gate":
        if args.gate_cmd == "materials":
            return gate_materials(ctx, args.materials, na=args.na, reason=args.reason)
        if args.gate_cmd == "plan":
            return gate_plan(ctx, args.plan)
        if args.gate_cmd == "test":
            return gate_test(ctx)
        if args.gate_cmd == "start":
            return gate_start(ctx, args.step)
        if args.gate_cmd == "step":
            guardian_flag: bool | None = None
            if getattr(args, "no_guardian", False):
                guardian_flag = False
            elif getattr(args, "guardian", None):
                guardian_flag = True
            return gate_step(
                ctx,
                args.step,
                pytest_k=getattr(args, "pytest_k", None),
                pytest_extra=getattr(args, "pytest_extra", None) or None,
                guardian=guardian_flag,
            )
        if args.gate_cmd == "verify":
            return gate_verify(ctx, args.step, require_pass=args.require_pass)
        if args.gate_cmd == "delivery":
            return gate_delivery(ctx)
        if args.gate_cmd == "pr":
            return gate_pr(ctx)
        if args.gate_cmd == "gate0":
            return gate_gate0(ctx)
        if args.gate_cmd == "docs-sync":
            return gate_docs_sync(ctx)
        if args.gate_cmd == "analyze":
            return gate_analyze(ctx, args.plan)
        if args.gate_cmd == "harness-eval":
            return gate_harness_eval(ctx, getattr(args, "cases", None))
        if args.gate_cmd == "harness-gc":
            return gate_harness_gc(ctx, strict=args.strict)
        if args.gate_cmd == "conformance":
            ids = set(args.cases) if args.cases else None
            return gate_conformance(ctx, ids)
        if args.gate_cmd == "red-team":
            return gate_red_team(
                ctx,
                getattr(args, "cases", None),
                ci_subset=bool(getattr(args, "ci_subset", False)),
                repo_only=bool(getattr(args, "repo_only", False)),
            )

    return 1


if __name__ == "__main__":
    raise SystemExit(main())

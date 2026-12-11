"""Core 模块功能注册表。

作用：一处枚举内核子模块（职责 · 导入路径），便于发现与门禁。
业务关联：结构重组 · 开发者第一站。
上游：docs / doctor / 贡献者。
下游：get_core_module 动态导入。
"""

from __future__ import annotations

from dataclasses import dataclass
from importlib import import_module
from typing import Any


@dataclass(frozen=True)
class CoreModule:
    """内核登记项。

    功能：描述一个不可随意改动的核心能力包。
    业务含义：注册表注释门禁四字段。
    上游：registry 消费者。
    下游：实际 Python 包。
    参数：name/package/summary/problem/usage。
    返回：不可变登记。
    """

    name: str
    package: str
    summary: str
    problem: str
    usage: str


CORE_MODULES: tuple[CoreModule, ...] = (
    CoreModule(
        name="gate",
        package="aegis_govern.core.gate",
        summary="stamp 垂直链与 WritePolicy",
        problem="防止跳步写码与伪造 .gates/*",
        usage="from aegis_govern.core.gate.stamps import GateStamps",
    ),
    CoreModule(
        name="interceptor",
        package="aegis_govern.core.interceptor",
        summary="PolicyEngine 统一判决",
        problem="多宿主写盘意图归一 allow/deny",
        usage="from aegis_govern.core.interceptor.engine import PolicyEngine",
    ),
    CoreModule(
        name="pipeline",
        package="aegis_govern.core.pipeline",
        summary="证据链与验收落盘",
        problem="反黑盒：每步可机械核验",
        usage="from aegis_govern.core.pipeline.evidence import EvidenceChain",
    ),
    CoreModule(
        name="hook",
        package="aegis_govern.core.hook",
        summary="宿主拦截与 managed-hooks",
        problem="缺 hook 时业务写必须红",
        usage="aegisctl init --mode solo 安装 protect-paths",
    ),
    CoreModule(
        name="harness",
        package="aegis_govern.core.harness",
        summary="检查编排 runner",
        problem="按 profile tier 跑完静态/边界检查",
        usage="aegisctl harness --tier auto",
    ),
    CoreModule(
        name="plan",
        package="aegis_govern.core.plan",
        summary="PlanSpec 机械校验",
        problem="规划不可口头绿",
        usage="aegisctl gate plan",
    ),
    CoreModule(
        name="checks",
        package="aegis_govern.core.checks",
        summary="注释/架构锁/静态质量等检查实现",
        problem="commit-check / gate pr 复用同一套规则",
        usage="aegisctl comments --changed",
    ),
    CoreModule(
        name="runtime",
        package="aegis_govern.core.runtime",
        summary="Runtime Port（委托沙箱探针）",
        problem="要求隔离证明但不自研沙箱",
        usage="aegisctl runtime attest",
    ),
    CoreModule(
        name="conformance",
        package="aegis_govern.core.conformance",
        summary="HE/WHE 黄金题与红队执行",
        problem="改 gate/hook 后防治理回归",
        usage="aegisctl gate conformance",
    ),
    CoreModule(
        name="mcp",
        package="aegis_govern.core.mcp",
        summary="治理 MCP（不写业务 src）",
        problem="MCP 工具越权写码",
        usage="aegisctl mcp serve",
    ),
    CoreModule(
        name="skill",
        package="aegis_govern.core.skill",
        summary="Skill 清单校验",
        problem="Skill 诱导跳过确认规划",
        usage="aegisctl skill validate <path>",
    ),
    CoreModule(
        name="project",
        package="aegis_govern.core.project",
        summary="ProjectContext 路径真源",
        problem="pipeline/profile/lane 路径漂移",
        usage="from aegis_govern.core.project import ProjectContext",
    ),
    CoreModule(
        name="perf",
        package="aegis_govern.core.perf",
        summary="配置缓存与热路径快判",
        problem="PolicyEngine 重复读盘拖慢 IDE hook",
        usage="from aegis_govern.core.perf.cache import read_yaml",
    ),
    CoreModule(
        name="daemon",
        package="aegis_govern.core.daemon",
        summary="hookd Unix socket 守护进程",
        problem="子进程冷启动拖慢 protect-paths",
        usage="aegisctl daemon start",
    ),
)


def get_core_module(name: str) -> Any:
    """按登记名导入内核包。

    功能：动态加载 CORE_MODULES 中的包。
    业务含义：注册表驱动发现。
    上游：doctor / 调试脚本。
    下游：import_module。
    参数：name — 登记名（如 gate）。
    返回：已导入模块。
    异常：KeyError 未知名。
    """
    for m in CORE_MODULES:
        if m.name == name:
            return import_module(m.package)
    raise KeyError(f"unknown core module: {name}")

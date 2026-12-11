"""Reach & Radius — Shell 改盘与爆炸半径（不改步步流 stamp 垂直链）。

作用：把「会改仓库文件的 Shell」收成与 Write 同策略；Step 允许路径约束爆炸半径。
业务关联：单人成军可控增强 · docs/REACH-RADIUS.md · 步步流 materials→plan→test→code 不变。
上游：hooks · PolicyEngine · workflow_state.step
下游：deny PDR · aegisctl radius · protect-paths Shell 分支
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

import yaml

from aegis_govern.core.project import ProjectContext

# 仅识别「明显改盘」模式；不拦纯只读命令（保留步步流外的探索能力）
_REDIRECT = re.compile(
    r"(?:(?<!2)>(?!>)|>>)\s*['\"]?([^\s'\"|;&>]+)|"
    r"\btee(?:\s+-a)?\s+['\"]?([^\s'\"|;]+)",
    re.IGNORECASE,
)
_CP_MV = re.compile(
    r"\b(?:cp|mv|install)\b(?:\s+-[a-zA-Z0-9]+)*\s+\S+\s+['\"]?([^\s'\"|;]+)",
    re.IGNORECASE,
)
_RM = re.compile(
    r"\b(?:rm|unlink)\b(?:\s+-[a-zA-Z0-9]+)*\s+['\"]?([^\s'\"|;]+)",
    re.IGNORECASE,
)
_SED_I = re.compile(r"\bsed\s+.*\s+['\"]?([^\s'\"|;]+\.\w+)['\"]?\s*$", re.IGNORECASE)


def extract_mutative_paths(command: str) -> list[str]:
    """从 shell 命令抽出可能被改写/删除的路径（相对或字面）。"""
    if not command or not str(command).strip():
        return []
    cmd = str(command)
    found: list[str] = []
    for rx in (_REDIRECT, _CP_MV, _RM, _SED_I):
        for m in rx.finditer(cmd):
            for g in m.groups():
                if g:
                    p = g.strip().strip("'\"")
                    if p and p not in (".", "..") and not p.startswith("-"):
                        found.append(p.replace("\\", "/").lstrip("./"))
    # 去重保序
    out: list[str] = []
    seen: set[str] = set()
    for p in found:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


def looks_mutative(command: str) -> bool:
    return bool(extract_mutative_paths(command))


@dataclass
class RadiusConfig:
    enforce: bool = False
    # step -> allow prefixes
    steps: dict[str, list[str]] = field(default_factory=dict)
    # global allow (always)
    allow: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "enforce": self.enforce,
            "allow": list(self.allow),
            "steps": {k: list(v) for k, v in self.steps.items()},
        }


def radius_file(ctx: ProjectContext):
    return ctx.aegis_dir / "radius.yaml"


def load_radius(ctx: ProjectContext) -> RadiusConfig:
    path = radius_file(ctx)
    data: dict[str, Any] = {}
    if path.is_file():
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        data = {}
    # config.yaml reach.radius override
    if ctx.config_file.is_file():
        cfg = yaml.safe_load(ctx.config_file.read_text(encoding="utf-8")) or {}
        if isinstance(cfg, dict):
            reach = cfg.get("reach") if isinstance(cfg.get("reach"), dict) else {}
            if reach.get("radius_enforce") is not None and "enforce" not in data:
                data["enforce"] = bool(reach["radius_enforce"])
            solo = cfg.get("solo") if isinstance(cfg.get("solo"), dict) else {}
            if solo.get("hard") and data.get("enforce") is None:
                data["enforce"] = True
    steps_raw = data.get("steps") or {}
    steps: dict[str, list[str]] = {}
    if isinstance(steps_raw, dict):
        for k, v in steps_raw.items():
            items = v.get("allow") if isinstance(v, dict) else v
            if not isinstance(items, list):
                continue
            steps[str(k)] = [_norm_allow(x) for x in items if _norm_allow(x)]
    allow = [_norm_allow(x) for x in (data.get("allow") or []) if _norm_allow(x)]
    return RadiusConfig(
        enforce=bool(data.get("enforce", False)),
        steps=steps,
        allow=allow,
    )


def _norm_allow(raw: object) -> str:
    s = str(raw).replace("\\", "/").lstrip("./").strip()
    if not s:
        return ""
    leaf = s.rsplit("/", 1)[-1]
    if "." in leaf and not s.endswith("/"):
        return s  # file path
    return s if s.endswith("/") else s + "/"


def save_radius(ctx: ProjectContext, cfg: RadiusConfig) -> None:
    ctx.aegis_dir.mkdir(parents=True, exist_ok=True)
    radius_file(ctx).write_text(
        yaml.safe_dump(cfg.to_dict(), allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )


def set_step_allow(
    ctx: ProjectContext, step: int, allows: list[str], *, enforce: bool | None = None
) -> RadiusConfig:
    cfg = load_radius(ctx)
    if enforce is not None:
        cfg.enforce = enforce
    cfg.steps[str(step)] = [_norm_allow(a) for a in allows if _norm_allow(a)]
    save_radius(ctx, cfg)
    return cfg


def radius_errors(ctx: ProjectContext, path: str) -> list[str]:
    """业务路径若超出当前 Step 允许集 → 错误（不改 stamp，只加半径约束）。"""
    cfg = load_radius(ctx)
    if not cfg.enforce:
        return []
    from aegis_govern.core.gate.policy import WritePolicy

    wp = WritePolicy(ctx)
    path = wp.norm_path(path)
    if not wp.is_business_path(path):
        return []
    # 无任何 allow 定义时：enforce 下拒绝业务写，逼人先 radius set（防「假 enforce」）
    from aegis_govern.core.gate.stamps import GateStamps

    stamps = GateStamps(ctx)
    state = stamps.read_workflow_state()
    step = str(state.get("step") or "").strip()
    # workflow 常仍为 step:0；有 code.ok 时以 stamp 为准（不改垂直链，只对齐半径）
    if not step or step == "0":
        gate = stamps.parse_gate_stamp(stamps.code_gate) or {}
        if gate.get("step"):
            step = str(gate["step"])
        else:
            step = "1"
    allowed = list(cfg.allow) + list(cfg.steps.get(step) or [])
    if not allowed:
        return [
            f"radius.enforce: step {step} 未设置允许路径 — "
            f"{ctx.cli_name} radius set --step {step} --allow src/<pkg>/"
        ]
    for pref in allowed:
        pref_n = pref.lstrip("./")
        if path == pref_n.rstrip("/") or path.startswith(pref_n):
            return []
    return [
        f"radius: `{path}` 超出 Step {step} 允许集 {allowed} — "
        f"{ctx.cli_name} radius set --step {step} --allow …"
    ]


def ensure_radius_template(ctx: ProjectContext) -> None:
    """落盘 radius.yaml；若新建则预填 step1 = profile business_prefixes（可学默认）。"""
    path = radius_file(ctx)
    if path.is_file():
        return
    prefixes = list(ctx.path_policy.business_prefixes or ["src/"])
    # 测试路径也常在 step1 一并改：不默认放进 radius（防 Test 越权写业务）
    save_radius(
        ctx,
        RadiusConfig(
            enforce=False,
            allow=[],  # 全局空；仅 steps 预填，避免 set_step_allow 后仍被 src/ 放行
            steps={"1": list(prefixes)},
        ),
    )

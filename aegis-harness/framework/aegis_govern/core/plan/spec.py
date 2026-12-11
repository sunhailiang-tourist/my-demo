"""Plan markdown 结构门禁（通用 · contracts 可选）。

作用：spec 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

import re
from pathlib import Path

from aegis_govern.core.project import ProjectContext

AC_RE = re.compile(r"\b([A-Z][A-Z0-9]*-\d{2})\b")
HTTP_RE = re.compile(
    r"\b(GET|POST|PUT|PATCH|DELETE)\s+(/v1/[A-Za-z0-9_./{}-]+)",
    re.IGNORECASE,
)
TYPE_RE = re.compile(r"\*\*类型\*\*[：:]\s*(.+)")
MATERIALS_RE = re.compile(r"\*\*材料准入\*\*[：:]\s*(.+)")
STEP_HEAD_RE = re.compile(r"^###\s+Step\s+(\d+)\b", re.MULTILINE | re.IGNORECASE)
UI_HIT_RE = re.compile(
    r"命中(?:判定)?\*\*[：:]\s*\*?\*?\s*(是|否)|"
    r"\*\*命中(?:判定)?\*\*[：:]\s*(是|否)|"
    r"命中(?:判定)?[：:]\s*(是|否)",
)
FORBIDDEN_UI_STATUS = re.compile(r"待实现|未知|未确认")
LEGACY_MARK = re.compile(r"plan_format\s*[：:]\s*legacy", re.IGNORECASE)


class PlanSpec:
    def __init__(self, ctx: ProjectContext) -> None:
        self.ctx = ctx

    def latest_plan(self) -> Path | None:
        candidates = sorted(
            (
                p
                for p in self.ctx.pipeline_dir.glob("*/plan/plan-*.md")
                if "draft" not in p.name.lower()
            ),
            key=lambda p: p.stat().st_mtime,
        )
        return candidates[-1] if candidates else None

    def _acceptance_text(self) -> str:
        if not self.ctx.contracts_dir:
            return ""
        acc = self.ctx.root / self.ctx.contracts_dir / "acceptance"
        if not acc.is_dir():
            return ""
        parts = [p.read_text(encoding="utf-8") for p in sorted(acc.glob("*.md"))]
        return "\n".join(parts)

    def _openapi_text(self) -> str:
        if not self.ctx.contracts_dir:
            return ""
        oapi = self.ctx.root / self.ctx.contracts_dir / "openapi"
        if not oapi.is_dir():
            return ""
        parts = [p.read_text(encoding="utf-8") for p in sorted(oapi.glob("*.yaml"))]
        return "\n".join(parts)

    @staticmethod
    def _section_after(text: str, heading_pat: str) -> str:
        m = re.search(heading_pat, text, re.MULTILINE | re.IGNORECASE)
        if not m:
            return ""
        rest = text[m.end() :]
        nxt = re.search(r"\n##\s+", rest)
        return rest[: nxt.start()] if nxt else rest

    def _contracts_present(self) -> bool:
        if not self.ctx.contracts_dir:
            return False
        base = self.ctx.root / self.ctx.contracts_dir
        return (base / "acceptance").is_dir() or (base / "openapi").is_dir()

    def check_contracts(self, path: Path, text: str) -> list[str]:
        errors: list[str] = []
        ac_ids = sorted(set(AC_RE.findall(text)))
        acceptance = self._acceptance_text()
        openapi = self._openapi_text()
        if self._contracts_present() and not ac_ids:
            errors.append(
                f"{path}: no AC IDs found (expect G-01, STU-01, … — plan 须登记验收 ID)"
            )
            return errors
        if not ac_ids:
            return errors
        if not acceptance and not openapi:
            return errors
        for ac_id in ac_ids:
            if acceptance and ac_id not in acceptance:
                errors.append(f"{path}: AC {ac_id} not found in contracts acceptance")
        for method, api_path in sorted(set(HTTP_RE.findall(text))):
            norm_path = api_path.split("{")[0].rstrip("/")
            if openapi and norm_path and norm_path not in openapi:
                errors.append(f"{path}: {method.upper()} {api_path} not found in contracts openapi")
        return errors

    @staticmethod
    def check_structure_v2(path: Path, text: str) -> list[str]:
        errors: list[str] = []
        if not re.search(r"##\s*4[\.．]?\s*.*Step\s*总览", text, re.IGNORECASE):
            errors.append(f"{path}: 缺少「## 4. Step 总览」— plan v2 硬要求")
        steps = list(STEP_HEAD_RE.finditer(text))
        if not steps:
            errors.append(f"{path}: 缺少「### Step N」展开节")
            return errors
        for i, m in enumerate(steps):
            start = m.start()
            end = steps[i + 1].start() if i + 1 < len(steps) else len(text)
            chunk = text[start:end]
            cut = re.search(r"\n##\s+[^#]", chunk[1:])
            if cut:
                chunk = chunk[: cut.start() + 1]
            n = m.group(1)
            for label, pat in (
                ("函数", r"函数|6\.3"),
                ("文件落位", r"文件落位|6\.4"),
                ("入参", r"入参|6\.6"),
                ("返回", r"返回|6\.7"),
            ):
                if not re.search(pat, chunk, re.IGNORECASE):
                    errors.append(f"{path}: Step {n} 缺少「{label}」表/节")
        return errors

    @staticmethod
    def check_structure_web(path: Path, text: str) -> list[str]:
        """前端 lite：Step 总览或 Step 列表 + ### Step N + 路径/验收。"""
        errors: list[str] = []
        if not re.search(r"##\s*4[\.．]?\s*.*Step\s*总览|##\s*Step\s*总览", text, re.I):
            if not re.search(r"##\s*Step\s*列表", text, re.I):
                errors.append(f"{path.name}: 缺少「Step 总览」或「Step 列表」节")
        steps = list(STEP_HEAD_RE.finditer(text))
        if not steps:
            errors.append(f"{path.name}: 缺少「### Step N」展开")
            return errors
        for i, m in enumerate(steps):
            start = m.start()
            end = steps[i + 1].start() if i + 1 < len(steps) else len(text)
            chunk = text[start:end]
            n = m.group(1)
            if not re.search(r"路径|文件|src/", chunk):
                errors.append(f"{path.name}: Step {n} 缺少路径/文件说明")
            if not re.search(r"验收|AC|vitest|harness|boundary", chunk, re.I):
                errors.append(f"{path.name}: Step {n} 缺少验收盘说明")
        return errors

    @staticmethod
    def check_ui_web(path: Path, text: str) -> list[str]:
        """前端 lite：命中=是时禁止待实现/未知/未确认。"""
        hit = re.search(
            r"命中\*?\*?判定\*?\*?[：:]\s*\*?\*?\s*(是|否)",
            text,
        )
        if not hit or hit.group(1) != "是":
            return []
        if FORBIDDEN_UI_STATUS.search(text):
            return [f"{path.name}: UI 命中=是 仍含「待实现/未知/未确认」"]
        return []

    def plan_structure_mode(self) -> str:
        """v2（后端默认）| web-lite（前端仪式）。"""
        try:
            import yaml

            profile_yaml = self.ctx.profile_dir() / "profile.yaml"
            if profile_yaml.is_file():
                data = yaml.safe_load(profile_yaml.read_text(encoding="utf-8")) or {}
                gate = data.get("gate") or {}
                mode = gate.get("plan_structure")
                if mode:
                    return str(mode)
                if str(data.get("ceremony") or "") == "web":
                    return "web-lite"
        except OSError:
            pass
        if self.ctx.lane in ("frontend", "web"):
            return "web-lite"
        return "v2"

    def _resolve_materials_ref(self, plan_path: Path, raw: str, root: Path) -> Path | None:
        raw = raw.strip().strip("`").strip()
        if not raw or raw.upper().startswith("N/A"):
            return None
        token = re.split(r"[\s（(]", raw, maxsplit=1)[0].strip("`")
        p = Path(token)
        if not p.is_absolute():
            cand = root / token
            if cand.is_file():
                return cand
            sibling = plan_path.parent / Path(token).name
            if sibling.is_file():
                return sibling
        return p if p.is_file() else None

    def check_materials(self, path: Path, text: str) -> list[str]:
        errors: list[str] = []
        type_m = TYPE_RE.search(text)
        mat_m = MATERIALS_RE.search(text)
        type_val = type_m.group(1).strip() if type_m else ""
        mat_val = mat_m.group(1).strip() if mat_m else ""
        is_new = "新功能" in type_val
        hits = sorted(path.parent.glob("materials-*.md"))

        def mat_is_na(val: str) -> bool:
            return bool(re.search(r"\bN/A\b", val, re.IGNORECASE))

        if not is_new:
            if mat_m and not mat_is_na(mat_val):
                resolved = self._resolve_materials_ref(path, mat_val, self.ctx.root)
                if resolved is None and not hits:
                    errors.append(f"{path}: 材料准入未解析到文件（声明={mat_val!r}）")
            return errors

        if mat_m and mat_is_na(mat_val):
            errors.append(f"{path}: 类型=新功能 禁止「材料准入：N/A」")
            return errors
        if mat_m and not mat_is_na(mat_val):
            resolved = self._resolve_materials_ref(path, mat_val, self.ctx.root)
            if resolved is not None or hits:
                return errors
            errors.append(f"{path}: 材料准入未解析到文件（声明={mat_val!r}）")
            return errors
        if not hits:
            errors.append(f"{path}: 类型=新功能 须落盘 materials-*.md 或声明有效路径")
        return errors

    @staticmethod
    def check_ui_reconcile(path: Path, text: str) -> list[str]:
        errors: list[str] = []
        m = UI_HIT_RE.search(text)
        if not m:
            return errors
        hit = next(g for g in m.groups() if g)
        if hit != "是":
            return errors
        sec8 = PlanSpec._section_after(text, r"^##\s*8[\.．]?.*UI")
        if not sec8:
            errors.append(f"{path}: UI 对账命中=是，但缺少「## 8 … UI」节")
            return errors
        if not re.search(r"8\.2|接口字段对账", sec8):
            errors.append(f"{path}: UI 命中=是，缺少 §8.2 接口字段对账表")
        if FORBIDDEN_UI_STATUS.search(sec8):
            errors.append(f"{path}: UI §8 仍含「待实现/未知/未确认」")
        return errors

    def check_plan(self, path: Path, *, legacy: bool = False) -> list[str]:
        text = path.read_text(encoding="utf-8")
        errors = self.check_contracts(path, text)
        if legacy or LEGACY_MARK.search(text):
            return errors
        mode = self.plan_structure_mode()
        if mode == "web-lite":
            errors.extend(self.check_structure_web(path, text))
            errors.extend(self.check_materials(path, text))
            errors.extend(self.check_ui_web(path, text))
        else:
            errors.extend(self.check_structure_v2(path, text))
            errors.extend(self.check_materials(path, text))
            errors.extend(self.check_ui_reconcile(path, text))
        return errors

    def feedback_on_edit(self, relpath: str) -> str | None:
        """保存即时反馈（不写 stamp）：plan 路径 → check_plan 人话。"""
        norm = relpath.replace("\\", "/").lstrip("./")
        if "/plan/" not in norm and not norm.startswith("plan/"):
            return None
        if not norm.endswith(".md"):
            return None
        if "draft" in Path(norm).name.lower():
            return None
        path = self.ctx.root / norm
        if not path.is_file():
            return None
        errors = self.check_plan(path)
        if not errors:
            return f"[PlanSpec] OK — {norm}（可继续 aegisctl gate plan）"
        lines = "[PlanSpec] FAILED（未写 stamp；请改 plan 后再试）:\n"
        lines += "\n".join(f"  - {e}" for e in errors[:12])
        if len(errors) > 12:
            lines += f"\n  … +{len(errors) - 12} more"
        return lines

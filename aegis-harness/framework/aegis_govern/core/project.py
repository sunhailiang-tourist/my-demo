"""项目上下文：路径真源 · Profile · 多 lane 并行 pipeline。

作用：project 模块职责（见同目录 README）。
业务关联：Aegis 控制面 · 步步流 / PolicyEngine / evidence。
上游：cli · hooks · adapters · 调用本模块的内核组件。
下游：stamp/gate/harness/宿主落盘（见模块内符号）。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

# 本文件在 framework/aegis_govern/core/；包目录为 aegis_govern/
_CORE_DIR = Path(__file__).resolve().parent
PACKAGE_DIR = _CORE_DIR.parent if _CORE_DIR.name == "core" else _CORE_DIR


def _resolve_framework_root() -> Path:
    """定位 framework/ 树（editable）或包内扁平资产（wheel）。

    作用：所有框架资产（profiles/templates/docs/examples/引擎旁路资源）的根。
    业务关联：init/pack/console/conformance。
    上游：PACKAGE_DIR。
    下游：FRAMEWORK_ROOT · BUILTIN_PROFILES · docs/examples。
    """
    # wheel：force-include 后资产在 aegis_govern/{templates,profiles,…}
    if (PACKAGE_DIR / "templates").is_dir() and (PACKAGE_DIR / "profiles").is_dir():
        return PACKAGE_DIR
    for parent in _CORE_DIR.parents:
        # editable：…/framework/aegis_govern/core → parent=framework/
        if (
            parent.name == "framework"
            and (parent / "templates").is_dir()
            and (parent / "profiles").is_dir()
        ):
            return parent
        # 兼容：仓库根下仍有 framework/templates
        if (parent / "framework" / "templates").is_dir():
            return parent / "framework"
        # 旧布局：templates 与 profiles 直接在某根下
        if (parent / "templates").is_dir() and (parent / "profiles").is_dir():
            return parent
    return PACKAGE_DIR


def _resolve_repo_root(framework_root: Path) -> Path:
    """仓库根（含 pyproject.toml · src/）；wheel 时退回 framework_root。"""
    if (framework_root / "aegis_govern").is_dir():
        parent = framework_root.parent
        if (parent / "pyproject.toml").is_file() or (parent / "src").is_dir():
            return parent
    return framework_root


FRAMEWORK_ROOT = _resolve_framework_root()
# 历史名 PACKAGE_ROOT：资源根 = framework 树（docs/examples 也在此下）
PACKAGE_ROOT = FRAMEWORK_ROOT
REPO_ROOT = _resolve_repo_root(FRAMEWORK_ROOT)
BUILTIN_PROFILES = FRAMEWORK_ROOT / "profiles"


@dataclass
class PathPolicy:
    """写路径策略（Profile 可覆盖）。"""

    business_prefixes: tuple[str, ...] = ("src/",)
    test_prefixes: tuple[str, ...] = ("tests/", "src/tests/")
    business_extensions: tuple[str, ...] = (".py", ".ts", ".tsx", ".sql")
    always_ok_prefixes: tuple[str, ...] = (
        ".aegis/",
        ".cursor/",
        "docs/",
        ".github/",
    )
    always_ok_files: frozenset[str] = frozenset(
        {
            "pyproject.toml",
            "uv.lock",
            "README.md",
            "CODEOWNERS",
            ".pre-commit-config.yaml",
            ".gitignore",
        }
    )


@dataclass
class ProjectContext:
    """消费方仓库的 Aegis 治理上下文（可绑定 lane）。"""

    root: Path
    pipeline_relpath: str = "_aegis_pipeline"
    profile: str = "minimal"
    path_policy: PathPolicy = field(default_factory=PathPolicy)
    contracts_dir: str | None = None
    cli_name: str = "aegisctl"
    lane: str = "default"
    _lanes_cfg: dict[str, Any] = field(default_factory=dict, repr=False)

    @property
    def pipeline_dir(self) -> Path:
        return self.root / self.pipeline_relpath

    @property
    def aegis_dir(self) -> Path:
        return self.root / ".aegis"

    @property
    def gates_dir(self) -> Path:
        return self.pipeline_dir / ".gates"

    @property
    def state_file(self) -> Path:
        return self.pipeline_dir / "workflow_state.md"

    @property
    def config_file(self) -> Path:
        return self.aegis_dir / "config.yaml"

    def rel(self, path: Path) -> str:
        try:
            return path.resolve().relative_to(self.root.resolve()).as_posix()
        except ValueError:
            return str(path)

    def resolve_in_repo(self, raw: str) -> Path:
        p = Path(raw.strip())
        if p.is_absolute():
            return p
        return self.root / p

    @classmethod
    def discover(cls, start: Path | None = None, *, lane: str | None = None) -> ProjectContext:
        """从 cwd 向上查找 .aegis/config.yaml。"""
        import os

        if lane is None:
            lane = os.environ.get("AEGIS_LANE") or None
        cur = (start or Path.cwd()).resolve()
        for directory in (cur, *cur.parents):
            cfg = directory / ".aegis" / "config.yaml"
            if cfg.is_file():
                return cls.from_root(directory, lane=lane)
        return cls.from_root(cur, lane=lane)

    @classmethod
    def from_root(cls, root: Path, *, lane: str | None = None) -> ProjectContext:
        root = root.resolve()
        ctx = cls(root=root)
        if not ctx.config_file.is_file():
            return ctx
        data = yaml.safe_load(ctx.config_file.read_text(encoding="utf-8")) or {}
        ctx._lanes_cfg = dict(data.get("lanes") or {})
        default_lane = str(data.get("default_lane") or "default")
        active = lane or default_lane

        # top-level defaults
        ctx.pipeline_relpath = str(data.get("pipeline_dir", ctx.pipeline_relpath))
        ctx.profile = str(data.get("profile", ctx.profile))
        ctx.cli_name = str(data.get("cli_name", ctx.cli_name))
        ctx.contracts_dir = data.get("contracts_dir")
        ctx._apply_paths(data.get("paths") or {})

        lane_paths_applied = False
        # lane overlay
        if active and active in ctx._lanes_cfg:
            lane_cfg = ctx._lanes_cfg[active] or {}
            ctx.lane = active
            if lane_cfg.get("pipeline_dir"):
                ctx.pipeline_relpath = str(lane_cfg["pipeline_dir"])
            if lane_cfg.get("profile"):
                ctx.profile = str(lane_cfg["profile"])
            if lane_cfg.get("contracts_dir") is not None:
                ctx.contracts_dir = lane_cfg.get("contracts_dir")
            if lane_cfg.get("paths"):
                ctx._apply_paths(lane_cfg.get("paths") or {})
                lane_paths_applied = True
        else:
            ctx.lane = active if active in ctx._lanes_cfg else "default"

        # profile.yaml path overlays — 不覆盖 lane 已显式声明的 paths
        ctx._merge_profile_paths(override=not lane_paths_applied)
        return ctx

    def _apply_paths(self, paths: dict[str, Any]) -> None:
        if not paths:
            return
        self.path_policy = PathPolicy(
            business_prefixes=tuple(
                paths.get("business_prefixes", self.path_policy.business_prefixes)
            ),
            test_prefixes=tuple(paths.get("test_prefixes", self.path_policy.test_prefixes)),
            business_extensions=tuple(
                paths.get("business_extensions", self.path_policy.business_extensions)
            ),
            always_ok_prefixes=tuple(
                paths.get("always_ok_prefixes", self.path_policy.always_ok_prefixes)
            ),
            always_ok_files=frozenset(
                paths.get("always_ok_files", self.path_policy.always_ok_files)
            ),
        )

    def _merge_profile_paths(self, *, override: bool = True) -> None:
        profile_yaml = self.profile_dir() / "profile.yaml"
        if not profile_yaml.is_file():
            return
        data = yaml.safe_load(profile_yaml.read_text(encoding="utf-8")) or {}
        paths = data.get("paths") or {}
        if not paths:
            return
        if not override:
            # only fill always_ok from profile when lane locked business paths
            ao = paths.get("always_ok_prefixes")
            if ao:
                merged = tuple(
                    dict.fromkeys([*self.path_policy.always_ok_prefixes, *tuple(ao)])
                )
                self.path_policy = PathPolicy(
                    business_prefixes=self.path_policy.business_prefixes,
                    test_prefixes=self.path_policy.test_prefixes,
                    business_extensions=self.path_policy.business_extensions,
                    always_ok_prefixes=merged,
                    always_ok_files=self.path_policy.always_ok_files,
                )
            return
        bp = paths.get("business_prefixes")
        tp = paths.get("test_prefixes")
        be = paths.get("business_extensions")
        ao = paths.get("always_ok_prefixes")
        self.path_policy = PathPolicy(
            business_prefixes=tuple(bp) if bp else self.path_policy.business_prefixes,
            test_prefixes=tuple(tp) if tp else self.path_policy.test_prefixes,
            business_extensions=tuple(be) if be else self.path_policy.business_extensions,
            always_ok_prefixes=tuple(ao) if ao else self.path_policy.always_ok_prefixes,
            always_ok_files=self.path_policy.always_ok_files,
        )

    def for_lane(self, lane: str) -> ProjectContext:
        """返回绑定指定 lane 的新上下文。"""
        return ProjectContext.from_root(self.root, lane=lane)

    def list_lanes(self) -> list[str]:
        if not self._lanes_cfg:
            return ["default"]
        return sorted(self._lanes_cfg.keys())

    def profile_dir(self) -> Path:
        custom = self.aegis_dir / "profiles" / self.profile
        if custom.is_dir():
            return custom
        builtin = BUILTIN_PROFILES / self.profile
        if builtin.is_dir():
            return builtin
        return BUILTIN_PROFILES / "minimal"

    def dump_config(self) -> dict[str, Any]:
        ceremony_tier = "standard"
        if self.config_file.is_file():
            try:
                existing = yaml.safe_load(self.config_file.read_text(encoding="utf-8")) or {}
                ceremony_tier = str(existing.get("ceremony_tier") or "standard")
            except OSError:
                pass
        out: dict[str, Any] = {
            "pipeline_dir": self.pipeline_relpath,
            "profile": self.profile,
            "cli_name": self.cli_name,
            "contracts_dir": self.contracts_dir,
            "ceremony_tier": ceremony_tier,
            "default_lane": self.lane if self.lane != "default" else "default",
            "paths": {
                "business_prefixes": list(self.path_policy.business_prefixes),
                "test_prefixes": list(self.path_policy.test_prefixes),
                "business_extensions": list(self.path_policy.business_extensions),
                "always_ok_prefixes": list(self.path_policy.always_ok_prefixes),
                "always_ok_files": sorted(self.path_policy.always_ok_files),
            },
        }
        if self._lanes_cfg:
            out["lanes"] = self._lanes_cfg
        return out

    def write_config(self) -> None:
        self.aegis_dir.mkdir(parents=True, exist_ok=True)
        self.config_file.write_text(
            yaml.safe_dump(self.dump_config(), allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )

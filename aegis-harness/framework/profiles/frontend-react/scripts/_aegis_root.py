"""Frontend-react profile 脚本共享根路径（由 harness.launch 注入 AEGIS_PROJECT_ROOT）。"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

SCRIPTS = Path(__file__).resolve().parent


def project_root() -> Path:
    env = os.environ.get("AEGIS_PROJECT_ROOT")
    if env:
        return Path(env).resolve()
    try:
        from aegis_govern.core.project import ProjectContext

        return ProjectContext.discover().root
    except Exception:
        pass
    # editable：aegis-harness 嵌在消费方仓库内
    cand = SCRIPTS.resolve().parents[4]
    if (cand / ".aegis").is_dir() or (cand / "package.json").is_file():
        return cand
    return Path.cwd().resolve()


def load_frontend_harness(root: Path | None = None) -> dict[str, Any]:
    """优先 `.aegis/frontend-harness.yaml`，否则 profile.yaml harness.frontend。"""
    root = root or project_root()
    preferred = root / ".aegis" / "frontend-harness.yaml"
    if preferred.is_file():
        return yaml.safe_load(preferred.read_text(encoding="utf-8")) or {}
    try:
        from aegis_govern.core.project import ProjectContext

        ctx = ProjectContext.from_root(root)
        profile_yaml = ctx.profile_dir() / "profile.yaml"
        if profile_yaml.is_file():
            data = yaml.safe_load(profile_yaml.read_text(encoding="utf-8")) or {}
            return dict((data.get("harness") or {}).get("frontend") or {})
    except Exception:
        pass
    return {}

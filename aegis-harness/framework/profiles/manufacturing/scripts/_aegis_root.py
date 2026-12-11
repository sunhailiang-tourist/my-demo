"""Manufacturing profile 脚本共享根路径（由 harness.launch 注入 AEGIS_PROJECT_ROOT）。"""

from __future__ import annotations

import os
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent


def project_root() -> Path:
    env = os.environ.get("AEGIS_PROJECT_ROOT")
    if env:
        return Path(env).resolve()
    # 开发时：aegis-harness 嵌在消费方仓库内
    cand = SCRIPTS.resolve().parents[4]
    if (cand / "contracts").is_dir() or (cand / "src" / "server").is_dir():
        return cand
    return SCRIPTS.resolve().parents[1]

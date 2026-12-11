"""Test defaults for v0.5 — avoid spawning hookd in every tmp project."""

from __future__ import annotations

import os

# init/new 默认拉起 daemon；单测用临时长路径且无需 hookd
os.environ.setdefault("AEGIS_NO_DAEMON", "1")
# 遥测默认同步写盘，避免后台线程干扰
os.environ.setdefault("AEGIS_TELEMETRY_ASYNC", "0")

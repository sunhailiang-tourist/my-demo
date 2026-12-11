#!/usr/bin/env python3
"""Manufacturing Python 注释检查 — 委托 aegis comment_cli --full。"""
from __future__ import annotations

import sys

from aegis_govern.core.checks.comment_cli import main as comment_main
from _aegis_root import project_root


if __name__ == "__main__":
    root = project_root()
    raise SystemExit(comment_main(["--full", "--root", str(root)]))

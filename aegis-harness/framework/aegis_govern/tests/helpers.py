"""Shared test helpers (importable; conftest stays for pytest env only)."""

from __future__ import annotations

from pathlib import Path


def seed_git_pre_commit(root: Path) -> None:
    """Satisfy solo require_pre_commit without calling the real pre-commit binary."""
    hooks = root / ".git" / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    hook = hooks / "pre-commit"
    if not hook.is_file():
        hook.write_text("#!/bin/sh\n# pre-commit\n", encoding="utf-8")

"""
作用：Todos 列表业务入口（todo-fullstack 示例）。
业务关联：backend Step1 · plan-todos。
上游：gate start / plan AC-01。
下游：tests/test_todos.py · 前端 Todos 字段对齐。
"""

from __future__ import annotations


def list_todos() -> list[dict[str, str]]:
    """功能：列出 todos；业务：演示 API；参数：无；返回：list[dict]；上游：调用方；下游：测试/前端。"""
    return [
        {"id": "1", "title": "ship aegis dual-lane"},
        {"id": "2", "title": "audit verify --strict"},
    ]

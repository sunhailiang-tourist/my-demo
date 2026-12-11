"""
作用：backend todos 验收测试。
业务关联：AC-01 list_todos。
上游：src/server/todos.py。
下游：gate step / delivery。
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from server.todos import list_todos


def test_list_todos() -> None:
    """功能：验收 list_todos；业务：AC-01；参数：无；返回：断言；上游：todos；下游：pytest。"""
    items = list_todos()
    assert isinstance(items, list)
    assert items
    assert "title" in items[0]
    assert "id" in items[0]

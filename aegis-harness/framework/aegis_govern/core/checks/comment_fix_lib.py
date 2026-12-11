"""注释自动补齐库（CMNT-C · 仅补缺失项）。

作用：为交互式 commit hook / comment_fix CLI 提供 Python/TS 骨架补齐。
业务关联：双速双严 · 与 checks.comments 同范围。
上游：checks.comments · comment_commit_hook
下游：pre-commit 交互补齐
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

from aegis_govern.core.checks import comments as cg
from aegis_govern.core.project import ProjectContext

TS_EXPORT_FN = re.compile(
    r"(/\*\*[\s\S]*?\*/)\s*(export\s+(?:async\s+)?function\s+(\w+))",
    re.MULTILINE,
)
TS_EXPORT_BARE = re.compile(r"(?m)^export\s+(?:async\s+)?function\s+(\w+)")


def _rel_posix(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _generic_py_module_doc(rel: str) -> str:
    return (
        f'"""\n'
        f"模块：{rel}\n"
        f"作用：本文件在业务链中的职责（待按业务润色）。\n"
        f"业务关联：领域实现。\n"
        f"上游：见同目录 README 与调用方。\n"
        f"下游：见被调方与 service / domain 层。\n"
        f'"""\n\n'
    )


def _generic_py_func_doc(name: str) -> str:
    return (
        f'  """\n'
        f"  功能：{name} 业务处理。\n"
        f"  业务含义：见模块文件头（待润色）。\n"
        f"  上游：见文件头上游。\n"
        f"  下游：见文件头下游。\n"
        f"  参数：见函数签名。\n"
        f"  返回：见类型注解。\n"
        f"  异常：见实现与错误契约。\n"
        f'  """\n'
    )


def _generic_ts_file_header(rel: str) -> str:
    return (
        "/**\n"
        f" * 模块：{rel}\n"
        " * 作用：本模块在前端业务链中的职责（待润色）。\n"
        " * 怎么用：见 router/registry 与 pages contracts。\n"
        " * 解决：与 module-id 追踪链对齐。\n"
        " * 上游：见同目录 contracts README。\n"
        " * 下游：见调用方与 api/query hooks。\n"
        " * 关联：frontend harness 追踪链。\n"
        " */\n\n"
    )


def _generic_ts_export_jsdoc(name: str) -> str:
    return (
        f"/**\n"
        f" * 功能：{name} 导出函数。\n"
        f" * 业务含义：见同文件模块文件头。\n"
        f" * 上游：见文件头上游。\n"
        f" * 下游：见文件头下游。\n"
        f" * 怎么用：见 pages/contracts 追踪链。\n"
        f" */\n"
    )


def _insert_py_block_comment(source: str, node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    lines = source.splitlines(keepends=True)
    if not node.body:
        return source
    insert_at = node.body[0].lineno - 1
    indent = "  "
    if insert_at < len(lines):
        m = re.match(r"^(\s*)", lines[insert_at])
        if m and m.group(1):
            indent = m.group(1)
    snippet = f"{indent}# 业务：{node.name} 主体编排（见文件头上下游）\n"
    lines.insert(insert_at, snippet)
    return "".join(lines)


def _add_py_field_descriptions(source: str, tree: ast.Module) -> str:
    lines = source.splitlines()
    changed = False
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        if not cg._is_basemodel_class(node):
            continue
        for item in node.body:
            if not isinstance(item, ast.AnnAssign) or not isinstance(item.target, ast.Name):
                continue
            if cg._field_description_ok(item):
                continue
            if item.lineno > len(lines):
                continue
            line = lines[item.lineno - 1]
            fname = item.target.id
            if "Field(" in line and "description=" not in line:
                lines[item.lineno - 1] = line.replace(
                    "Field(",
                    f'Field(description="{fname} 字段（待润色）", ',
                    1,
                )
                changed = True
    if not changed:
        return source
    return "\n".join(lines) + ("\n" if source.endswith("\n") else "")


def fix_python_file(path: Path, *, root: Path | None = None) -> bool:
    """补齐 Python 注释缺失项；有改动返回 True。"""
    root = root or path.resolve().parents[0]
    while root.parent != root and not (root / ".aegis").is_dir() and not (root / ".git").is_dir():
        root = root.parent
    text = path.read_text(encoding="utf-8")
    rel = _rel_posix(path, root)
    original = text
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return False

    if not ast.get_docstring(tree):
        text = _generic_py_module_doc(rel) + text
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return False

    # functions missing docstring
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name.startswith("_"):
                continue
            if not ast.get_docstring(node):
                lines = text.splitlines(keepends=True)
                # insert after def line
                insert_at = node.lineno
                indent = "  "
                doc = _generic_py_func_doc(node.name)
                lines.insert(insert_at, doc)
                text = "".join(lines)
                try:
                    tree = ast.parse(text)
                except SyntaxError:
                    break

    try:
        tree = ast.parse(text)
    except SyntaxError:
        text = original
        return False

    text = _add_py_field_descriptions(text, tree)
    try:
        tree = ast.parse(text)
    except SyntaxError:
        pass
    else:
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                stmts = [
                    n
                    for n in node.body
                    if not isinstance(n, (ast.Pass, ast.Expr))
                    or (
                        isinstance(n, ast.Expr)
                        and not isinstance(getattr(n, "value", None), ast.Constant)
                    )
                ]
                if len(node.body) >= cg.BLOCK_COMMENT_MIN_STMTS:
                    # check existing block comment
                    has_block = False
                    for i, line in enumerate(text.splitlines()):
                        if i + 1 >= node.lineno and i + 1 <= (node.end_lineno or node.lineno):
                            if line.strip().startswith("#"):
                                has_block = True
                                break
                    if not has_block:
                        text = _insert_py_block_comment(text, node)
                        break

    if text != original:
        path.write_text(text, encoding="utf-8")
        return True
    return False


def fix_ts_file(path: Path, *, root: Path | None = None) -> bool:
    """补齐 TS 文件头 / export JSDoc；有改动返回 True。"""
    root = root or Path.cwd()
    text = path.read_text(encoding="utf-8")
    rel = _rel_posix(path, root)
    original = text
    if not text.lstrip().startswith("/**"):
        text = _generic_ts_file_header(rel) + text

    for m in list(TS_EXPORT_BARE.finditer(text)):
        name = m.group(1)
        # already has JSDoc immediately above?
        start = m.start()
        prefix = text[:start].rstrip()
        if prefix.endswith("*/"):
            continue
        jsdoc = _generic_ts_export_jsdoc(name)
        text = text[:start] + jsdoc + text[start:]

    if text != original:
        path.write_text(text, encoding="utf-8")
        return True
    return False


def fix_paths(
    py: list[Path],
    ts: list[Path],
    *,
    ctx: ProjectContext | None = None,
) -> list[str]:
    root = ctx.root if ctx else Path.cwd()
    changed: list[str] = []
    for path in py:
        if fix_python_file(path, root=root):
            changed.append(_rel_posix(path, root))
    for path in ts:
        if fix_ts_file(path, root=root):
            changed.append(_rel_posix(path, root))
    return changed

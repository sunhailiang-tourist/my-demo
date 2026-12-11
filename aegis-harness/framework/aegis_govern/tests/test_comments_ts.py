"""Frontend TS/JS comment gate unit tests."""

from __future__ import annotations

from pathlib import Path

from aegis_govern.core.checks import comments_ts as cts
from aegis_govern.core.checks.comments_ts import check_ts_file, check_tree, main


def test_export_missing_jsdoc() -> None:
    text = "export function foo() {\n  return 1;\n}\n"
    errs = check_ts_file(Path("src/foo.ts"), text)
    assert any("missing JSDoc" in e for e in errs)


def test_export_jsdoc_ok() -> None:
    text = '''
/**
 * 功能：示例
 * 上游：caller
 * 下游：api
 */
export function foo() {
  return 1;
}
'''
    assert check_ts_file(Path("src/foo.ts"), text) == []


def test_export_jsdoc_missing_chain() -> None:
    text = '''
/**
 * 功能：仅业务无链路
 */
export function bar() {
  return 1;
}
'''
    errs = check_ts_file(Path("src/bar.ts"), text)
    assert any("上游/下游" in e for e in errs)


def test_throws_needs_error_marker() -> None:
    text = '''
/**
 * 功能：失败
 * 上游：x
 * 下游：y
 */
export function boom() {
  throw new Error("x");
}
'''
    errs = check_ts_file(Path("src/boom.ts"), text)
    assert any("throws" in e for e in errs)


def test_skip_generated(tmp_path: Path) -> None:
    src = tmp_path / "src" / "api" / "generated"
    src.mkdir(parents=True)
    (src / "openapi.ts").write_text(
        "export function generated() { return 1; }\n",
        encoding="utf-8",
    )
    assert check_tree(tmp_path) == []


def test_check_tree_finds_violation(tmp_path: Path) -> None:
    src = tmp_path / "src"
    src.mkdir()
    (src / "bad.ts").write_text(
        "export function bad() { return 0; }\n",
        encoding="utf-8",
    )
    errs = check_tree(tmp_path)
    assert errs
    assert any("missing JSDoc" in e for e in errs)


def test_cli_ok_empty_src(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    assert main(["--root", str(tmp_path)]) == 0


def test_cli_fails_on_errors(tmp_path: Path) -> None:
    src = tmp_path / "src"
    src.mkdir()
    (src / "x.ts").write_text("export function x() { return 1; }\n", encoding="utf-8")
    assert main(["--root", str(tmp_path)]) == 1


def test_export_fn_regex() -> None:
    assert cts.EXPORT_FN.search(
        "/**\n * 功能\n * 上游\n */\nexport async function run() {}"
    )

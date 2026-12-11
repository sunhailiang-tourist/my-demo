"""Phase 5：pr_diff · architecture_lock · WHE frontend eval。"""

from __future__ import annotations

from pathlib import Path

import yaml

from aegis_govern.core.checks.architecture_lock import check_architecture_lock
from aegis_govern.core.conformance.eval_frontend import run_all as run_whe, should_run_whe
from aegis_govern.core.pipeline.pr_diff import check_pr_diff, classify_kind
from aegis_govern.core.project import PathPolicy, ProjectContext


def test_pr_diff_business_without_tests_fails() -> None:
    policy = PathPolicy(
        business_prefixes=("src/",),
        test_prefixes=("tests/",),
        business_extensions=(".ts", ".tsx", ".py"),
    )
    errors = check_pr_diff(["src/app/foo.tsx"], policy)
    assert errors
    assert "without test" in errors[0].lower() or "test changes" in errors[0]


def test_pr_diff_business_with_tests_ok() -> None:
    policy = PathPolicy(
        business_prefixes=("src/",),
        test_prefixes=("tests/", "e2e/"),
        business_extensions=(".ts", ".tsx"),
    )
    files = ["src/app/foo.tsx", "tests/foo.test.ts"]
    assert check_pr_diff(files, policy) == []
    assert classify_kind(files, policy) == "dev"


def test_pr_diff_test_only_title_blocks_business() -> None:
    policy = PathPolicy(business_prefixes=("src/",), test_prefixes=("tests/",))
    errors = check_pr_diff(
        ["src/x.py", "tests/t.py"],
        policy,
        test_only_title="[Test]",
    )
    assert any("Test-only" in e for e in errors)


def test_pr_diff_test_only_kind() -> None:
    policy = PathPolicy(business_prefixes=("src/",), test_prefixes=("tests/",))
    files = ["tests/a.py"]
    assert check_pr_diff(files, policy) == []
    assert classify_kind(files, policy) == "test-only"


def test_architecture_lock_missing_layer_path(tmp_path: Path) -> None:
    ctx = ProjectContext(root=tmp_path)
    lock = {
        "layers": [{"name": "application", "paths": ["src/"]}],
        "required_layers": ["application"],
    }
    errs = check_architecture_lock(ctx, lock=lock)
    assert any("path missing" in e for e in errs)


def test_architecture_lock_forbidden_write(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    ctx = ProjectContext(root=tmp_path)
    lock = {
        "layers": [{"name": "application", "paths": ["src/"]}],
        "forbidden_write_prefixes": ["vendor/"],
    }
    errs = check_architecture_lock(
        ctx, lock=lock, written_paths=["vendor/secret.py", "src/ok.py"]
    )
    assert any("forbidden" in e and "vendor/" in e for e in errs)
    assert not any("src/ok" in e for e in errs)


def test_architecture_lock_ok(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    ctx = ProjectContext(root=tmp_path)
    lock = {
        "layers": [{"name": "application", "paths": ["src/"]}],
        "required_layers": ["application"],
        "forbidden_write_prefixes": ["vendor/"],
    }
    assert check_architecture_lock(ctx, lock=lock, written_paths=["src/a.py"]) == []


def test_architecture_lock_sectors(tmp_path: Path) -> None:
    src = tmp_path / "src"
    (src / "api").mkdir(parents=True)
    (src / "pages").mkdir()
    ctx = ProjectContext(root=tmp_path)
    lock = {"sectors": ["api", "pages", "router"]}
    errs = check_architecture_lock(ctx, lock=lock)
    assert any("missing" in e and "router" in e for e in errs)

    (src / "router").mkdir()
    (src / "extra").mkdir()
    errs2 = check_architecture_lock(ctx, lock=lock)
    assert any("unexpected" in e and "extra" in e for e in errs2)

    (src / "extra").rmdir()
    assert check_architecture_lock(ctx, lock=lock) == []


def test_architecture_lock_forbidden_imports(tmp_path: Path) -> None:
    src = tmp_path / "src" / "pages"
    src.mkdir(parents=True)
    (src / "bad.ts").write_text(
        'import { x } from "../../server/kernel";\n',
        encoding="utf-8",
    )
    (src / "ok.ts").write_text("export const n = 1;\n", encoding="utf-8")
    ctx = ProjectContext(root=tmp_path)
    lock = {"forbidden_import_patterns": [r"server/kernel", "from ['\"]@legacy-core"]}
    errs = check_architecture_lock(ctx, lock=lock)
    assert any("forbidden import" in e and "bad.ts" in e for e in errs)
    assert not any("ok.ts" in e for e in errs)


def test_architecture_lock_forbidden_write_outside_app(tmp_path: Path) -> None:
    ctx = ProjectContext(root=tmp_path)
    lock = {
        "app_root": "apps/web",
        "forbidden_write_outside_app": ["server/", "templates/"],
    }
    errs = check_architecture_lock(
        ctx,
        lock=lock,
        written_paths=["server/core.py", "apps/web/src/a.ts"],
    )
    assert any("确认越权" in e and "server/" in e for e in errs)
    assert not any("apps/web" in e for e in errs)


def test_architecture_lock_doc_revision(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "arch.md").write_text("version A\n", encoding="utf-8")
    ctx = ProjectContext(root=tmp_path)
    lock = {
        "doc_revision_checks": [
            {"file": "docs/arch.md", "must_contain": "sectors"},
        ]
    }
    errs = check_architecture_lock(ctx, lock=lock)
    assert any("doc_revision" in e for e in errs)
    (docs / "arch.md").write_text("sectors locked\n", encoding="utf-8")
    assert check_architecture_lock(ctx, lock=lock) == []


def test_whe_all_green() -> None:
    results = run_whe()
    assert len(results) == 11
    assert all(r.ok for r in results), [f"{r.id}:{r.detail}" for r in results if not r.ok]


def test_should_run_whe_on_frontend_profile(tmp_path: Path) -> None:
    aegis = tmp_path / ".aegis"
    aegis.mkdir()
    (aegis / "config.yaml").write_text(
        "profile: frontend-react\npipeline_dir: _web_pipeline\n",
        encoding="utf-8",
    )
    # use builtin profile via from_root
    ctx = ProjectContext.from_root(tmp_path)
    # profile dir resolves to builtin frontend-react if available
    from aegis_govern.core.project import FRAMEWORK_ROOT

    profiles = FRAMEWORK_ROOT / "profiles" / "frontend-react"
    if profiles.is_dir():
        # ensure ceremony web via profile merge — from_root sets profile name
        assert ctx.profile == "frontend-react"
        assert should_run_whe(ctx) is True
    else:
        # fallback: lane
        ctx.lane = "frontend"
        assert should_run_whe(ctx) is True


def test_docs_baseline_skips_without_policy(tmp_path: Path) -> None:
    from aegis_govern.core.checks.docs_baseline import load_policy, main

    ctx = ProjectContext(root=tmp_path)
    assert load_policy(ctx) is None
    code = main(["--root", str(tmp_path), "gate"])
    assert code == 0


def test_docs_baseline_gate_tier_a(tmp_path: Path) -> None:
    from aegis_govern.core.checks import docs_baseline as db

    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "arch.md").write_text("v1\n", encoding="utf-8")
    aegis = tmp_path / ".aegis"
    aegis.mkdir()
    (aegis / "docs-baseline-policy.yaml").write_text(
        yaml.safe_dump(
            {
                "docs_root": "docs/",
                "tier_a_globs": ["docs/*.md"],
                "contract_pairs": [],
            }
        ),
        encoding="utf-8",
    )
    ctx = ProjectContext(root=tmp_path)
    policy = db.load_policy(ctx)
    assert policy is not None
    assert db.cmd_refresh(ctx, policy) == 0
    (docs / "arch.md").write_text("v2 drifted\n", encoding="utf-8")
    assert db.cmd_gate(ctx, policy) == 1

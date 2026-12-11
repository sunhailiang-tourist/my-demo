#!/usr/bin/env python3
"""
R9 论文级：PDF 逐页光栅审稿
- PyMuPDF 渲染每页
- 空白页 / 极淡页 / 水印字节 / 异常大图叠层启发式
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from cache_paths import cache_dir  # noqa: E402

try:
    import pymupdf as fitz
except ImportError:
    try:
        import fitz  # type: ignore
    except ImportError:
        print(json.dumps({"ok": False, "errors": ["需要 pymupdf"]}, ensure_ascii=False))
        sys.exit(1)

try:
    from PIL import Image
except ImportError:
    print(json.dumps({"ok": False, "errors": ["需要 Pillow"]}, ensure_ascii=False))
    sys.exit(1)

WATERMARKS = [
    "盗版必究".encode("utf-8"),
    "盗版必究".encode("gbk", errors="ignore"),
]


def page_ink_ratio(png_path: Path) -> float:
    im = Image.open(png_path).convert("L")
    hist = im.histogram()
    total = sum(hist) or 1
    # non-near-white
    ink = sum(hist[:240])
    return ink / total


def audit_pdf(pdf_path: Path, out_dir: Path) -> list[str]:
    errors: list[str] = []
    raw = pdf_path.read_bytes()
    for w in WATERMARKS:
        if w and w in raw:
            errors.append(f"{pdf_path.name} 含水量印特征字节")

    try:
        doc = fitz.open(pdf_path)
    except Exception as e:
        return [f"{pdf_path.name} 无法打开: {e}"]

    if doc.page_count < 1:
        errors.append(f"{pdf_path.name} 页数为 0")
        doc.close()
        return errors

    out_dir.mkdir(parents=True, exist_ok=True)
    for i in range(doc.page_count):
        page = doc.load_page(i)
        # 2x scale for audit
        pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
        png = out_dir / f"{pdf_path.stem}_p{i+1}.png"
        pix.save(str(png))
        ratio = page_ink_ratio(png)
        if ratio < 0.004:
            # 允许「最后一页空白」以外的情况才报错；末页空白仍报错（应修复导出）
            errors.append(f"{pdf_path.name} 第{i+1}页几乎空白（ink={ratio:.4f}）")
        # text extraction
        text = page.get_text("text") or ""
        if len(text.strip()) < 8 and ratio < 0.01:
            errors.append(f"{pdf_path.name} 第{i+1}页可抽取文本过少（疑似纯图事故或坏页）")
        elif len(text.strip()) < 8 and ratio >= 0.01:
            # 有墨迹但无字：可能是整页图，放行
            pass
        # 叠印启发：同一页图像块过多且文本很少——放宽
        imgs = page.get_images(full=True) or []
        if len(imgs) >= 8 and len(text.strip()) < 40:
            errors.append(
                f"{pdf_path.name} 第{i+1}页图片块异常多({len(imgs)})且文本少，疑似脏截图堆叠"
            )
    doc.close()
    return errors


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", required=True)
    ap.add_argument(
        "--allow-missing",
        action="store_true",
        help="内容门禁阶段允许尚无 PDF（finalize 导出后禁止）",
    )
    args = ap.parse_args()
    batch_path = Path(args.batch)
    if not batch_path.is_absolute():
        batch_path = ROOT / batch_path
    batch = json.loads(batch_path.read_text(encoding="utf-8"))

    if batch.get("e2e_pdf_pending") is True:
        # 已废止逃生口：仅当 CLI 显式 --allow-missing 才延后（由内容门禁调用）
        pass

    papers = batch.get("pdf_paths", {}).get("papers") or []
    if not papers:
        if args.allow_missing:
            print(
                json.dumps(
                    {"ok": True, "skipped": True, "reason": "pdf_deferred"},
                    ensure_ascii=False,
                )
            )
            return 0
        print(
            json.dumps(
                {
                    "ok": False,
                    "errors": ["R9 缺少 pdf_paths.papers（论文级成稿审页需要 PDF；禁止 e2e_pdf_pending 逃生）"],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1

    out_root = cache_dir("r9", batch_path, create=True)
    errors: list[str] = []
    checked = 0
    for paper in papers:
        paths = paper.get("pdf_paths") or paper
        for key in ("questions", "answer_solution", "answers", "solutions"):
            rel = paths.get(key) if isinstance(paths, dict) else None
            if not rel:
                continue
            abs_pdf = Path(rel) if Path(rel).is_absolute() else ROOT / rel
            if not abs_pdf.exists():
                errors.append(f"R9 PDF 不存在: {rel}")
                continue
            checked += 1
            errors.extend(audit_pdf(abs_pdf, out_root / abs_pdf.stem))

    ok = len(errors) == 0
    print(
        json.dumps(
            {"ok": ok, "pdfs_checked": checked, "errors": errors, "preview_dir": str(out_root)},
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""
附图绝对门禁：干净图 + 禁水印/原卷截图特征。
Usage:
  python3 scripts/verify-figures.py --batch path/to/batch.json
Exit 1 on any failure. Prints JSON report.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

WATERMARK_NEEDLES = [
    "盗版必究".encode("utf-8"),
    "盗版必究".encode("gbk", errors="ignore"),
    "新素养".encode("utf-8"),
    "仅供内部".encode("utf-8"),
    "扫码".encode("utf-8"),
]

FORBIDDEN_PATH_PARTS = ("/错题/", "\\错题\\", "/_tmp/pdf", "ocr_crop", "source_scan")
FORBIDDEN_SOURCES = {"source_scan", "ocr_crop", "wrongbook_crop", "pdf_screenshot"}


def resolve_fig(ref: str, batch: dict) -> Path | None:
    cands = []
    p = Path(ref)
    if p.is_absolute():
        cands.append(p)
    else:
        cands.append(ROOT / ref)
        bd = batch.get("batch_dir") or ""
        if bd:
            base = Path(bd) if Path(bd).is_absolute() else ROOT / bd
            cands += [
                base / ref,
                base / "举一反三" / ref,
                base / "举一反三" / "figures" / ref,
            ]
    for c in cands:
        if c.exists():
            return c
    return None


def needs_figure(stem: str) -> bool:
    return bool(re.search(r"如图|见下图|如下图|看图|按图|图中", stem or ""))


def scan_watermark_bytes(path: Path) -> list[str]:
    data = path.read_bytes()
    hits = []
    for n in WATERMARK_NEEDLES:
        if n and n in data:
            try:
                hits.append(n.decode("utf-8"))
            except Exception:
                hits.append(repr(n))
    return hits


def raster_sanity(path: Path) -> list[str]:
    """Heuristic: reject huge photo-like crops; prefer clean line art."""
    errs = []
    size = path.stat().st_size
    # Clean redrawn diagrams in this project are typically < 80KB
    if size > 250_000:
        errs.append(f"附图体积过大({size}B)，疑似原卷截图/照片，禁止使用")
    try:
        from PIL import Image

        im = Image.open(path).convert("RGB")
        w, h = im.size
        if w * h > 2_500_000:
            errs.append(f"附图分辨率过高({w}x{h})，疑似整页截图")
        # sample unique colors
        small = im.resize((64, 64))
        colors = len({px for px in small.getdata()})
        if colors > 800:
            errs.append(f"附图色彩过于复杂(unique≈{colors})，疑似扫描件/照片")
    except ImportError:
        pass
    except Exception as e:
        errs.append(f"附图无法打开: {e}")
    return errs


def check_obj(tag: str, obj: dict, batch: dict) -> list[str]:
    errors = []
    stem = obj.get("stem") or ""
    if not needs_figure(stem):
        return errors

    spec = obj.get("figure_spec")
    if not isinstance(spec, dict):
        errors.append(f"{tag} 需要图但缺少 figure_spec（视觉绝对门禁）")
        return errors

    if spec.get("clean") is not True:
        errors.append(f"{tag} figure_spec.clean 必须为 true")
    src = str(spec.get("source") or "")
    if src in FORBIDDEN_SOURCES or not src:
        errors.append(
            f"{tag} figure_spec.source 无效或禁止（须 redrawn|ascii|vector，禁截图类）: {src or '空'}"
        )

    must = spec.get("must_show") or []
    if not isinstance(must, list) or len(must) == 0:
        errors.append(f"{tag} figure_spec.must_show 不能为空（题干关键视觉要素）")

    ascii_text = str(obj.get("figure_ascii") or "")
    labels = spec.get("labels_in_image") or []
    corpus = ascii_text + "\n" + "\n".join(str(x) for x in labels)
    for m in must:
        token = str(m).strip()
        if not token:
            continue
        if token not in corpus:
            errors.append(
                f"{tag} 图文不一致：must_show「{token}」未出现在 figure_ascii/labels_in_image 中"
            )

    # file figures
    refs = list(obj.get("figure_paths") or []) + list(obj.get("image_refs") or [])
    if not refs and not ascii_text.strip():
        errors.append(f"{tag} 无 figure_paths/image_refs/figure_ascii")
    for ref in refs:
        path = resolve_fig(str(ref), batch)
        if not path:
            errors.append(f"{tag} 附图不存在: {ref}")
            continue
        sp = str(path).replace("\\", "/")
        for bad in FORBIDDEN_PATH_PARTS:
            if bad in sp:
                errors.append(f"{tag} 禁止使用错题/临时截图路径作附图: {ref}")
        for w in scan_watermark_bytes(path):
            errors.append(f"{tag} 附图含水印/原卷特征「{w}」: {ref}")
        for e in raster_sanity(path):
            errors.append(f"{tag} {e}: {ref}")

    pc = obj.get("precise_check") or {}
    if needs_figure(stem) and pc.get("stem_figure_aligned") is not True:
        errors.append(f"{tag} precise_check.stem_figure_aligned 必须为 true（图文已对齐确认）")

    return errors


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", required=True)
    args = ap.parse_args()
    batch_path = Path(args.batch)
    if not batch_path.is_absolute():
        batch_path = ROOT / batch_path
    batch = json.loads(batch_path.read_text(encoding="utf-8"))

    errors: list[str] = []
    checked = 0
    for item in batch.get("items") or []:
        tag = item.get("id") or f"book_no={item.get('book_no')}"
        blocks = [("原题", item.get("source") or {})]
        for v in item.get("variants") or []:
            blocks.append((f"变式{v.get('index')}", v))
        for label, obj in blocks:
            errs = check_obj(f"{tag} {label}", obj, batch)
            errors.extend(errs)
            if needs_figure(obj.get("stem") or ""):
                checked += 1

    ok = len(errors) == 0
    print(
        json.dumps(
            {"ok": ok, "figured_blocks": checked, "errors": errors},
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

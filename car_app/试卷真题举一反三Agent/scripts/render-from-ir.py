#!/usr/bin/env python3
"""
从 qa_ir.visual 规格驱动重绘附图（一步到位：图由真源生成，禁止手贴脏图）。
Usage:
  python3 scripts/render-from-ir.py --batch path/to/batch.json [--write]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = None  # type: ignore


def font(size: int):
    for p in (
        "/System/Library/Fonts/PingFang.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    ):
        try:
            return ImageFont.truetype(p, size=size)
        except Exception:
            continue
    return ImageFont.load_default()


def render_annulus(params: dict, labels: list[str], out: Path) -> None:
    R = float(params.get("R") or params.get("outer") or 180)
    # visual radius in px
    Rp = 160
    r_in_ratio = float(params.get("r_ratio") or 0.5)
    n = int(params.get("n") or 4)
    small_ratio = float(params.get("small_ratio") or 0.2)
    W, H = 640, 520
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    cx, cy = W // 2, H // 2 + 20
    d.ellipse([cx - Rp, cy - Rp, cx + Rp, cy + Rp], fill="#C8C8C8", outline="#222", width=2)
    rin = int(Rp * r_in_ratio)
    d.ellipse([cx - rin, cy - rin, cx + rin, cy + rin], fill="white", outline="#222", width=2)
    rs = max(8, int(Rp * small_ratio))
    for i in range(n):
        ang = 2 * math.pi * i / n + math.pi / n
        mid = (Rp + rin) / 2
        sx = cx + mid * math.cos(ang)
        sy = cy - mid * math.sin(ang)
        d.ellipse([sx - rs, sy - rs, sx + rs, sy + rs], fill="white", outline="#222", width=2)
    y = 16
    for lab in labels[:6]:
        d.text((24, y), str(lab), fill="#111", font=font(22))
        y += 28
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG")


def render_pinwheel(params: dict, labels: list[str], out: Path) -> None:
    W, H = 900, 420
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    # fig1
    x0, y0, rw, rh = 60, 90, 280, 160
    d.rectangle([x0, y0, x0 + rw, y0 + rh], outline="#222", width=2)
    d.line([x0 + rw // 2, y0, x0 + rw // 2, y0 + rh], fill="#666", width=1)
    d.line([x0, y0 + rh // 2, x0 + rw, y0 + rh // 2], fill="#666", width=1)
    d.text((x0 + rw // 2 - 20, y0 + rh + 12), "图①", fill="#222", font=font(22))
    m, n = 130.0, 90.0
    x1, y1 = 430.0, 70.0
    boxes = [
        (x1, y1, x1 + m, y1 + n),
        (x1 + m, y1, x1 + m + n, y1 + m),
        (x1 + n, y1 + m, x1 + m + n, y1 + m + n),
        (x1, y1 + n, x1 + n, y1 + m + n),
    ]
    for box in boxes:
        d.rectangle(list(box), outline="#222", width=2)
    d.rectangle([x1 + n, y1 + n, x1 + m, y1 + m], fill="#B0B0B0", outline="#222", width=2)
    d.text((x1 + (m + n) / 2 - 20, y1 + m + n + 12), "图②", fill="#222", font=font(22))
    d.text((40, 24), "；".join(str(x) for x in labels[:4]) or "拼图示意", fill="#111", font=font(24))
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG")


def render_flowchart(params: dict, labels: list[str], out: Path) -> None:
    W, H = 520, 700
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    fs = font(20)

    def box(x, y, w, h, text):
        d.rounded_rectangle([x, y, x + w, y + h], radius=8, outline="#222", width=2, fill="#fff")
        bb = d.textbbox((0, 0), text, font=fs)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        d.text((x + (w - tw) / 2, y + (h - th) / 2), text, fill="#111", font=fs)

    def diamond(x, y, w, h, text):
        cx, cy = x + w // 2, y + h // 2
        d.polygon([(cx, y), (x + w, cy), (cx, y + h), (x, cy)], outline="#222", fill="#fff")
        bb = d.textbbox((0, 0), text, font=fs)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        d.text((cx - tw / 2, cy - th / 2), text, fill="#111", font=fs)

    cx, bw, bh = 180, 160, 44
    mid = cx + bw // 2
    box(cx, 24, bw, bh, "开始")
    d.line([mid, 68, mid, 92], fill="#222", width=2)
    box(cx, 92, bw, bh, "输入 x")
    d.line([mid, 136, mid, 160], fill="#222", width=2)
    diamond(cx - 20, 160, 200, 72, "x 是奇数？")
    box(20, 268, 100, bh, "x←3x+1")
    box(380, 268, 100, bh, "x←x/2")
    diamond(cx - 20, 372, 200, 72, "x = 1？")
    box(cx, 488, bw, bh, "结束")
    y = 560
    for lab in labels[:5]:
        d.text((36, y), str(lab), fill="#333", font=font(20))
        y += 26
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG")


def render_diff_squares(params: dict, labels: list[str], out: Path) -> None:
    W, H = 720, 360
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    # big square with small hole concept as L-shade then rectangle
    d.rectangle([40, 60, 220, 240], outline="#222", width=2)
    d.rectangle([100, 120, 220, 240], fill="#ddd", outline="#222", width=2)
    d.text((80, 250), "图① a²-b²", fill="#111", font=font(22))
    d.rectangle([320, 100, 620, 220], outline="#222", width=2)
    d.text((400, 250), "图② (a-b)(a+b)", fill="#111", font=font(22))
    d.text((40, 20), "；".join(str(x) for x in labels[:4]), fill="#111", font=font(22))
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG")


RENDERERS = {
    "annulus_n_circles": render_annulus,
    "pinwheel_rect_square": render_pinwheel,
    "flowchart_collatz": render_flowchart,
    "diff_of_squares_puzzle": render_diff_squares,
    "square_cut_rect": render_diff_squares,
}


def main() -> int:
    if Image is None:
        print(json.dumps({"ok": False, "errors": ["需要 Pillow: pip/venv install pillow"]}, ensure_ascii=False))
        return 1
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", required=True)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    batch_path = Path(args.batch)
    if not batch_path.is_absolute():
        batch_path = ROOT / batch_path
    batch = json.loads(batch_path.read_text(encoding="utf-8"))
    out_root = batch_path.parent / "figures" / "ir_rendered"
    rendered = []
    errors = []

    for item in batch.get("items") or []:
        tag = item.get("id") or "item"
        blocks = [("source", item.get("source") or {})]
        for v in item.get("variants") or []:
            blocks.append((f"v{v.get('index')}", v))
        for label, obj in blocks:
            ir = obj.get("qa_ir") or {}
            visual = ir.get("visual") or {}
            kind = visual.get("kind")
            if kind in (None, "none", "ascii_only"):
                continue
            fn = RENDERERS.get(kind)
            if not fn:
                errors.append(f"{tag} {label} 无渲染器: {kind}")
                continue
            rel = f"ir_rendered/{tag}_{label}.png"
            out = batch_path.parent / "figures" / rel
            if args.write:
                fn(visual.get("params") or {}, visual.get("must_labels") or [], out)
                # ensure figure_paths includes ir render
                paths = list(obj.get("figure_paths") or [])
                if rel not in paths and out.name not in paths:
                    paths = [out.name if False else rel]
                    # store basename under figures/
                    paths = [rel]
                    obj["figure_paths"] = paths
                obj.setdefault("figure_ascii", "\n".join(visual.get("must_labels") or []))
                for lab in visual.get("must_labels") or []:
                    if lab not in (obj.get("figure_ascii") or ""):
                        obj["figure_ascii"] = (obj.get("figure_ascii") or "") + "\n" + lab
                spec = obj.setdefault("figure_spec", {})
                spec.update(
                    {
                        "clean": True,
                        "source": "redrawn",
                        "must_show": list(visual.get("must_labels") or []),
                        "labels_in_image": list(visual.get("must_labels") or []),
                    }
                )
            rendered.append({"item": tag, "block": label, "kind": kind, "path": str(out.relative_to(ROOT)) if out.exists() or args.write else rel})

    if args.write:
        batch_path.write_text(json.dumps(batch, ensure_ascii=False, indent=2), encoding="utf-8")

    ok = len(errors) == 0
    print(json.dumps({"ok": ok, "rendered": rendered, "errors": errors}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

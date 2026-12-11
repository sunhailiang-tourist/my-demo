#!/usr/bin/env python3
"""
R8 论文级：附图测量反证（FormalAnalyticGeo Measurer）
- 由 qa_ir.visual 重渲染 canonical 图，与交付附图做像素一致性
- 对圆环等做灰度像素测量，反推面积份额并与 params/答案交叉
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFont
except ImportError:
    print(json.dumps({"ok": False, "errors": ["需要 Pillow"]}, ensure_ascii=False))
    sys.exit(1)

# reuse renderers + 公共缓存路径
sys.path.insert(0, str(ROOT / "scripts"))
from importlib.util import module_from_spec, spec_from_file_location

from cache_paths import cache_dir  # noqa: E402

_spec = spec_from_file_location("render_from_ir", ROOT / "scripts" / "render-from-ir.py")
_mod = module_from_spec(_spec)
assert _spec.loader
_spec.loader.exec_module(_mod)
RENDERERS = _mod.RENDERERS


def resolve_fig(ref: str, batch: dict, batch_path: Path) -> Path | None:
    cands = [
        Path(ref) if Path(ref).is_absolute() else None,
        ROOT / ref,
        batch_path.parent / "figures" / ref,
        batch_path.parent / "figures" / Path(ref).name,
        batch_path.parent / ref,
    ]
    bd = batch.get("batch_dir") or ""
    if bd:
        base = Path(bd) if Path(bd).is_absolute() else ROOT / bd
        cands += [
            base / "举一反三" / "figures" / ref,
            base / "举一反三" / "figures" / Path(ref).name,
        ]
    for c in cands:
        if c and c.exists():
            return c
    return None


def ink_bbox(im: Image.Image, thr: int = 245):
    g = im.convert("L")
    mask = g.point(lambda p: 255 if p < thr else 0)
    return mask.getbbox()


def gray_fraction(im: Image.Image) -> float:
    """灰色像素占比（排除近白近黑）。"""
    rgb = im.convert("RGB")
    px = list(rgb.getdata())
    if not px:
        return 0.0
    gray = 0
    for r, g, b in px:
        if abs(r - g) < 20 and abs(g - b) < 20 and 80 <= r <= 220:
            gray += 1
    return gray / len(px)


def mse(a: Image.Image, b: Image.Image) -> float:
    a = a.convert("RGB").resize((256, 256))
    b = b.convert("RGB").resize((256, 256))
    diff = ImageChops.difference(a, b)
    h = diff.histogram()
    # mean square approx from hist
    sq = 0
    n = 0
    for ch in range(3):
        hist = h[ch * 256 : (ch + 1) * 256]
        for i, c in enumerate(hist):
            sq += (i**2) * c
            n += c
    return sq / max(n, 1)


def count_white_blobs_in_ring(im: Image.Image) -> int:
    """粗略统计环带内白洞（小圆）数量。"""
    rgb = im.convert("RGB")
    w, h = rgb.size
    # mark gray
    gray_mask = Image.new("1", (w, h), 0)
    gdraw = ImageDraw.Draw(gray_mask)
    white_candidates = []
    pix = rgb.load()
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            r, g, b = pix[x, y]
            if abs(r - g) < 25 and abs(g - b) < 25 and 90 <= r <= 210:
                gdraw.point((x, y), fill=1)
    # flood-fill white regions that are mostly surrounded — use connected components on near-white
    visited = [[False] * w for _ in range(h)]
    blobs = 0
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            if visited[y][x]:
                continue
            r, g, b = pix[x, y]
            if not (r > 240 and g > 240 and b > 240):
                continue
            # BFS
            stack = [(x, y)]
            visited[y][x] = True
            cells = 0
            minx = maxx = x
            miny = maxy = y
            border_gray = 0
            border_n = 0
            while stack:
                cx, cy = stack.pop()
                cells += 1
                minx = min(minx, cx)
                maxx = max(maxx, cx)
                miny = min(miny, cy)
                maxy = max(maxy, cy)
                for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
                    nx, ny = cx + dx, cy + dy
                    if nx < 0 or ny < 0 or nx >= w or ny >= h:
                        continue
                    if visited[ny][nx]:
                        continue
                    rr, gg, bb = pix[nx, ny]
                    if rr > 240 and gg > 240 and bb > 240:
                        visited[ny][nx] = True
                        stack.append((nx, ny))
                    else:
                        border_n += 1
                        if abs(rr - gg) < 30 and 80 <= rr <= 220:
                            border_gray += 1
            bw = maxx - minx + 1
            bh = maxy - miny + 1
            # small circular-ish blob with gray neighborhood
            if 40 <= cells <= 2500 and 0.6 <= bw / max(bh, 1) <= 1.6:
                if border_n > 0 and border_gray / border_n > 0.15:
                    blobs += 1
    return blobs


def theoretical_annulus_shade_ratio(params: dict) -> float | None:
    """外圆盘内灰色环（减内圆、尚未减小圆）的面积份额近似。"""
    r_ratio = float(params.get("r_ratio") or 0.5)
    # shade ≈ π(R²-r²)/πR² = 1 - r_ratio²
    return 1.0 - r_ratio * r_ratio


def measure_block(tag: str, obj: dict, batch: dict, batch_path: Path, tmp: Path) -> list[str]:
    errors: list[str] = []
    ir = obj.get("qa_ir") or {}
    visual = ir.get("visual") or {}
    kind = visual.get("kind") or "none"
    if kind in ("none", "ascii_only"):
        return errors

    renderer = RENDERERS.get(kind)
    if not renderer:
        errors.append(f"{tag} R8 无测量渲染器: {kind}")
        return errors

    params = visual.get("params") or {}
    labels = visual.get("must_labels") or []
    canon = tmp / f"{tag.replace('/', '_')}_canonical.png"
    renderer(params, labels, canon)

    refs = list(obj.get("figure_paths") or []) + list(obj.get("image_refs") or [])
    if not refs:
        errors.append(f"{tag} R8 配图题无 figure_paths，无法对照测量")
        return errors

    delivered = None
    for ref in refs:
        p = resolve_fig(str(ref), batch, batch_path)
        if p:
            delivered = p
            break
    if not delivered:
        # try ir_rendered name
        errors.append(f"{tag} R8 交付附图不存在: {refs}")
        return errors

    try:
        im_d = Image.open(delivered).convert("RGB")
        im_c = Image.open(canon).convert("RGB")
    except Exception as e:
        errors.append(f"{tag} R8 无法打开附图: {e}")
        return errors

    if ink_bbox(im_d) is None:
        errors.append(f"{tag} R8 交付附图疑似空白")
        return errors

    err = mse(im_d, im_c)
    # 同规格重绘应高度相似；阈值放宽以容忍抗锯齿
    if err > 1800:
        errors.append(
            f"{tag} R8 交付图与 IR 重渲染不一致（mse={err:.1f}>1800），图文规格可能漂移"
        )

    if kind == "annulus_n_circles":
        gf = gray_fraction(im_d)
        theo = theoretical_annulus_shade_ratio(params)
        if theo is not None:
            if gf < 0.02:
                errors.append(f"{tag} R8 圆环图灰色阴影过少（{gf:.3f}），测量失败")
            if theo > 0.05 and gf > theo * 1.8:
                errors.append(
                    f"{tag} R8 灰像素份额 {gf:.3f} 相对理论环 {theo:.3f} 异常偏高"
                )
        n_expect = int(params.get("n") or 0)
        blobs = count_white_blobs_in_ring(im_d) if n_expect else 0
        # 主门禁：与 IR 重渲染一致；白洞计数仅在 mse 偏高时强制
        if n_expect > 0 and blobs == 0 and err > 400:
            errors.append(
                f"{tag} R8 环内未测到白洞且与 canonical 差异较大（blobs=0,mse={err:.1f}）"
            )
        ans = str(obj.get("answer") or "")
        if "π" in ans or "pi" in ans.lower():
            keys = (ir.get("answer_keys") or {}).values()
            sol = str(obj.get("solution") or "")
            if keys and not any(str(k) and str(k) in ans + sol for k in keys):
                errors.append(f"{tag} R8 答案未覆盖 answer_keys（测量链路交叉失败）")

    if kind == "pinwheel_rect_square":
        gf = gray_fraction(im_d)
        if gf < 0.005:
            errors.append(f"{tag} R8 拼图中间阴影未测到灰像素")

    if kind == "flowchart_collatz":
        g = im_d.convert("L")
        data = list(g.getdata())
        dark = sum(1 for p in data if p < 80)
        if dark < 200:
            errors.append(f"{tag} R8 框图墨迹过少，不像有效流程图")

    if kind in ("diff_of_squares_puzzle", "square_cut_rect"):
        if ink_bbox(im_d) is None:
            errors.append(f"{tag} R8 平方差拼图附图空白")

    return errors


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", required=True)
    args = ap.parse_args()
    batch_path = Path(args.batch)
    if not batch_path.is_absolute():
        batch_path = ROOT / batch_path
    batch = json.loads(batch_path.read_text(encoding="utf-8"))
    tmp = cache_dir("r8", batch_path, create=True)

    errors: list[str] = []
    checked = 0
    for item in batch.get("items") or []:
        tag0 = item.get("id") or f"book_{item.get('book_no')}"
        blocks = [("原题", item.get("source") or {})]
        for v in item.get("variants") or []:
            blocks.append((f"变式{v.get('index')}", v))
        for label, obj in blocks:
            kind = ((obj.get("qa_ir") or {}).get("visual") or {}).get("kind") or "none"
            if kind in ("none", "ascii_only"):
                continue
            checked += 1
            errors.extend(measure_block(f"{tag0} {label}", obj, batch, batch_path, tmp))

    ok = len(errors) == 0
    print(json.dumps({"ok": ok, "measured_blocks": checked, "errors": errors}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

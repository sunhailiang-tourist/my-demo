#!/usr/bin/env python3
"""Paint a replaceable 2D wuxia world. Swap any PNG; keep the filename."""
from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

ROOT = Path(__file__).resolve().parents[1] / "assets"
INK = (32, 22, 16, 255)
INK2 = (48, 34, 26, 220)


def lerp(a, b, t):
    n = min(len(a), len(b))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(n))


def rgb(c, a=255):
    return (int(c[0]), int(c[1]), int(c[2]), a)


def new(w, h, color=(0, 0, 0, 0)):
    return Image.new("RGBA", (w, h), color)


def save(im, rel):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    out = im.convert("RGBA")
    out.save(p, "PNG")
    print("wrote", p.relative_to(ROOT.parent), out.size)


def vgrad(im, stops):
    """stops: list of (t, rgb) with t in 0..1."""
    w, h = im.size
    px = im.load()
    stops = sorted(stops)
    for y in range(h):
        t = y / max(1, h - 1)
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1 or i == len(stops) - 2:
                u = 0 if t1 == t0 else (t - t0) / (t1 - t0)
                u = max(0, min(1, u))
                col = rgb(lerp(c0, c1, u))
                break
        for x in range(w):
            px[x, y] = col


def grain(im, amount=12, seed=1, y0=0, y1=None):
    rnd = random.Random(seed)
    w, h = im.size
    y1 = h if y1 is None else y1
    px = im.load()
    n = (y1 - y0) * w // 18
    for _ in range(n):
        x = rnd.randint(0, w - 1)
        y = rnd.randint(y0, y1 - 1)
        c = px[x, y]
        j = rnd.randint(-amount, amount)
        px[x, y] = tuple(max(0, min(255, c[i] + j)) for i in range(3)) + (c[3],)


def glow(base, cx, cy, rx, ry, color, blur=18):
    layer = new(*base.size)
    d = ImageDraw.Draw(layer)
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=color)
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    return Image.alpha_composite(base, layer)


def stroke_poly(d, pts, fill, width=3, outline=INK):
    d.polygon(pts, fill=fill)
    if width > 0:
        d.line(pts + [pts[0]], fill=outline, width=width, joint="curve")


def ellipse(d, box, fill, width=0, outline=INK):
    if width <= 0:
        d.ellipse(box, fill=fill)
    else:
        d.ellipse(box, fill=fill, outline=outline, width=width)


def rr(d, box, r, fill, width=2, outline=INK):
    d.rounded_rectangle(box, r, fill=fill, outline=outline if width else None, width=width)


# ── landscape ──────────────────────────────────────────────


def dusk_sky(im, warm=True):
    if warm:
        vgrad(
            im,
            [
                (0.0, (48, 42, 78)),
                (0.28, (118, 72, 96)),
                (0.52, (214, 118, 78)),
                (0.72, (255, 196, 128)),
                (1.0, (214, 176, 122)),
            ],
        )
    else:
        vgrad(
            im,
            [
                (0.0, (28, 36, 52)),
                (0.4, (78, 92, 110)),
                (0.7, (186, 168, 148)),
                (1.0, (168, 140, 108)),
            ],
        )
    grain(im, 8, 3, 0, int(im.size[1] * 0.7))


def sun(im, x, y, r=90):
    im2 = glow(im, x, y, r * 2.4, r * 2.1, (255, 170, 90, 70), 28)
    im2 = glow(im2, x, y, r * 1.3, r * 1.2, (255, 220, 150, 90), 12)
    d = ImageDraw.Draw(im2)
    ellipse(d, [x - r, y - r, x + r, y + r], (255, 214, 140, 255), 0)
    return im2


def mountains(d, w, y, h, color, seed=0, ink=False):
    rnd = random.Random(seed)
    x = -80
    pts = [(0, y + h)]
    while x < w + 80:
        peak = y + rnd.randint(-int(h * 0.35), int(h * 0.15))
        x2 = x + rnd.randint(140, 280)
        pts.append((x + (x2 - x) * 0.45, peak))
        pts.append((x2, y + rnd.randint(0, int(h * 0.2))))
        x = x2
    pts += [(w, y + h), (0, y + h)]
    stroke_poly(d, pts, rgb(color), 2 if ink else 0)


def cloud(d, x, y, s=1.0, a=70):
    col = (255, 226, 200, a)
    ellipse(d, [x, y, x + 140 * s, y + 36 * s], col, 0)
    ellipse(d, [x + 40 * s, y - 16 * s, x + 160 * s, y + 28 * s], col, 0)
    ellipse(d, [x + 80 * s, y, x + 200 * s, y + 32 * s], col, 0)


def tiled_roof(d, x, y, w, h, color=(86, 48, 42, 255), ridge=(201, 162, 70, 255)):
    flare = int(w * 0.1)
    pts = [
        (x - flare, y + h),
        (x + int(w * 0.12), y + int(h * 0.38)),
        (x + w // 2, y),
        (x + int(w * 0.88), y + int(h * 0.38)),
        (x + w + flare, y + h),
    ]
    stroke_poly(d, pts, color, 3)
    # tile rows
    for i in range(5):
        t = 0.42 + i * 0.11
        y1 = y + int(h * t)
        inset = int(w * (0.08 + i * 0.015))
        d.arc(
            [x + inset, y1 - 10, x + w - inset, y1 + 18],
            200,
            340,
            fill=INK2,
            width=2,
        )
    # ridge
    d.line(
        [(x + int(w * 0.18), y + int(h * 0.34)), (x + int(w * 0.82), y + int(h * 0.34))],
        fill=ridge,
        width=5,
    )
    # ridge ornaments
    for ox in (x + int(w * 0.2), x + w // 2, x + int(w * 0.8)):
        ellipse(d, [ox - 6, y + int(h * 0.28) - 8, ox + 6, y + int(h * 0.28) + 6], ridge, 1)


def lattice(d, x, y, w, h, color=(48, 64, 86, 255)):
    rr(d, [x, y, x + w, y + h], 3, color, 2)
    inner = (210, 196, 168, 90)
    d.rectangle([x + 4, y + 4, x + w - 4, y + h - 4], fill=inner)
    for i in range(1, 4):
        xx = x + w * i / 4
        d.line([(xx, y + 4), (xx, y + h - 4)], fill=INK2, width=1)
    for j in range(1, 3):
        yy = y + h * j / 3
        d.line([(x + 4, yy), (x + w - 4, yy)], fill=INK2, width=1)


def lantern(base, x, y, s=1.0):
    gcol = (255, 140, 60, 80)
    base = glow(base, x + 10 * s, y + 16 * s, 28 * s, 32 * s, gcol, int(10 * s + 6))
    d = ImageDraw.Draw(base)
    d.rectangle([x + 4 * s, y - 8 * s, x + 16 * s, y], fill=(201, 162, 39, 255), outline=INK, width=2)
    rr(d, [x, y, x + 20 * s, y + 30 * s], 7 * s, (186, 46, 38, 255), 2)
    ellipse(d, [x + 5 * s, y + 7 * s, x + 15 * s, y + 18 * s], (255, 190, 110, 230), 0)
    d.line([(x + 10 * s, y + 30 * s), (x + 10 * s, y + 40 * s)], fill=INK, width=2)
    ellipse(d, [x + 7 * s, y + 38 * s, x + 13 * s, y + 46 * s], (201, 162, 39, 255), 1)
    return base


def tree(d, x, y, s=1.0, autumn=True):
    trunk = (92, 62, 40, 255)
    d.polygon(
        [
            (x + 18 * s, y + 20 * s),
            (x + 28 * s, y + 20 * s),
            (x + 32 * s, y + 130 * s),
            (x + 14 * s, y + 130 * s),
        ],
        fill=trunk,
        outline=INK,
    )
    d.line([(x + 22 * s, y + 50 * s), (x + 6 * s, y + 90 * s)], fill=trunk, width=max(3, int(5 * s)))
    d.line([(x + 24 * s, y + 40 * s), (x + 48 * s, y + 80 * s)], fill=trunk, width=max(3, int(4 * s)))
    leaves = [(138, 86, 48, 255), (176, 108, 52, 255), (120, 128, 64, 255)] if autumn else [(64, 110, 62, 255), (90, 140, 72, 255), (48, 92, 52, 255)]
    blobs = [(0, 10, 70, 70), (22, -16, 92, 52), (40, 8, 110, 72), (8, 28, 78, 92)]
    for i, (a, b, c, e) in enumerate(blobs):
        ellipse(d, [x + a * s, y + b * s, x + c * s, y + e * s], leaves[i % 3], 2)


def well(d, x, y):
    d.polygon([(x, y + 36), (x + 70, y + 36), (x + 60, y + 70), (x + 10, y + 70)], fill=(128, 118, 108, 255), outline=INK)
    ellipse(d, [x + 8, y + 22, x + 62, y + 48], (70, 78, 82, 255), 2)
    ellipse(d, [x + 18, y + 28, x + 52, y + 42], (36, 52, 64, 255), 0)
    d.rectangle([x + 8, y, x + 14, y + 30], fill=(90, 62, 40, 255), outline=INK, width=2)
    d.rectangle([x + 56, y, x + 62, y + 30], fill=(90, 62, 40, 255), outline=INK, width=2)
    tiled_roof(d, x - 4, y - 28, 78, 32, (96, 52, 46, 255))


def hall(d, x, y, w, h, door=True):
    plat = [
        (x - 16, y + h),
        (x, y + int(h * 0.78)),
        (x + w, y + int(h * 0.78)),
        (x + w + 16, y + h),
    ]
    stroke_poly(d, plat, (150, 118, 82, 255), 3)
    wall_y = y + int(h * 0.34)
    d.rectangle([x + 8, wall_y, x + w - 8, y + int(h * 0.8)], fill=(236, 224, 204, 255), outline=INK, width=3)
    # pillars
    for px in (x + 22, x + w // 2 - 8, x + w - 36):
        d.rectangle([px, wall_y, px + 16, y + int(h * 0.8)], fill=(96, 58, 38, 255), outline=INK, width=2)
    if door:
        dw = int(w * 0.18)
        dx = x + w // 2 - dw // 2
        d.rectangle([dx, wall_y + 28, dx + dw, y + int(h * 0.8)], fill=(72, 42, 30, 255), outline=INK, width=3)
        d.line([(dx + dw // 2, wall_y + 28), (dx + dw // 2, y + int(h * 0.8))], fill=INK, width=2)
        ellipse(d, [dx + dw // 2 + 6, wall_y + 70, dx + dw // 2 + 16, wall_y + 80], (201, 162, 39, 255), 1)
    lattice(d, x + 40, wall_y + 36, int(w * 0.16), int(h * 0.22))
    lattice(d, x + w - 40 - int(w * 0.16), wall_y + 36, int(w * 0.16), int(h * 0.22))
    tiled_roof(d, x - int(w * 0.06), y, int(w * 1.12), int(h * 0.42))


def bamboo(d, x, y, n=5, h=220):
    rnd = random.Random(int(x) + 9)
    for i in range(n):
        xx = x + i * 16 + rnd.randint(-4, 4)
        hh = h + rnd.randint(-30, 40)
        d.line([(xx, y), (xx, y + hh)], fill=(62, 108, 64, 255), width=5)
        for k in range(4):
            yy = y + 20 + k * (hh // 5)
            d.line([(xx - 6, yy), (xx + 6, yy)], fill=(42, 78, 48, 255), width=2)
            d.polygon(
                [(xx, yy - 8), (xx + 18, yy - 22), (xx + 8, yy - 6)],
                fill=(86, 140, 72, 230),
            )


# ── characters ─────────────────────────────────────────────


def eye(d, x, y, s, look=1):
    ellipse(d, [x, y, x + 18 * s, y + 11 * s], (250, 246, 240, 255), 1)
    ix = x + (6 + 3 * look) * s
    ellipse(d, [ix, y + 2 * s, ix + 8 * s, y + 9 * s], (48, 36, 28, 255), 0)
    ellipse(d, [ix + 2 * s, y + 3 * s, ix + 4.5 * s, y + 5.5 * s], (255, 255, 255, 255), 0)
    d.arc([x - 1, y - 4 * s, x + 19 * s, y + 8 * s], 200, 340, fill=INK, width=max(2, int(2 * s)))


def draw_person(kind):
    """Full-body wuxia sprite on transparent canvas."""
    W, H = 520, 860
    im = new(W, H)
    d = ImageDraw.Draw(im, "RGBA")
    cx, foot = W // 2, 820
    child = kind.startswith("child") or kind == "bully"
    baby = kind == "baby"
    female = kind in ("female", "child_female", "mother")
    s = 0.72 if child else (0.55 if baby else 1.0)
    skin = (242, 196, 168, 255)
    hair = (28, 20, 16, 255)
    if kind == "mother":
        skin = (228, 178, 148, 255)
    if kind == "bandit":
        skin = (214, 168, 136, 255)

    palette = {
        "male": dict(robe=(46, 86, 118, 255), sash=(164, 48, 42, 255), inner=(232, 220, 196, 255), pants=(42, 40, 48, 255)),
        "female": dict(robe=(236, 226, 210, 255), sash=(168, 42, 46, 255), inner=(120, 42, 48, 255), pants=(168, 42, 46, 255)),
        "child_male": dict(robe=(52, 92, 120, 255), sash=(176, 56, 46, 255), inner=(232, 220, 196, 255), pants=(48, 42, 40, 255)),
        "child_female": dict(robe=(236, 214, 196, 255), sash=(186, 64, 70, 255), inner=(186, 64, 70, 255), pants=(186, 64, 70, 255)),
        "mother": dict(robe=(118, 64, 50, 255), sash=(196, 150, 96, 255), inner=(232, 214, 186, 255), pants=(90, 50, 42, 255)),
        "bully": dict(robe=(110, 102, 92, 255), sash=(150, 40, 38, 255), inner=(210, 196, 176, 255), pants=(52, 44, 40, 255)),
        "bandit": dict(robe=(92, 54, 46, 255), sash=(160, 42, 38, 255), inner=(210, 186, 160, 255), pants=(48, 38, 34, 255)),
        "baby": dict(robe=(186, 46, 42, 255), sash=(201, 162, 39, 255), inner=(255, 236, 220, 255), pants=(186, 46, 42, 255)),
    }[kind]
    robe, sash, inner, pants = palette["robe"], palette["sash"], palette["inner"], palette["pants"]

    # ground shadow
    ellipse(d, [cx - 70 * s, foot - 8, cx + 70 * s, foot + 18], (20, 12, 8, 70), 0)

    if baby:
        # body 肚兜
        ellipse(d, [cx - 70, 430, cx + 70, 640], robe, 3)
        ellipse(d, [cx - 28, 470, cx + 28, 530], (201, 162, 39, 255), 0)
        # arms
        ellipse(d, [cx - 110, 470, cx - 58, 530], skin, 2)
        ellipse(d, [cx + 58, 450, cx + 118, 512], skin, 2)
        # legs
        ellipse(d, [cx - 50, 610, cx - 10, 700], skin, 2)
        ellipse(d, [cx + 10, 610, cx + 50, 700], skin, 2)
        # head
        hx, hy = cx, 320
        ellipse(d, [hx - 88, hy - 100, hx + 88, hy + 90], skin, 3)
        ellipse(d, [hx - 92, hy - 118, hx + 92, hy - 10], hair, 2)
        ellipse(d, [hx - 30, hy - 130, hx + 30, hy - 70], hair, 2)
        eye(d, hx - 42, hy - 8, 1.1, 1)
        eye(d, hx + 14, hy - 8, 1.1, 1)
        ellipse(d, [hx - 10, hy + 18, hx + 10, hy + 32], (224, 140, 128, 220), 0)
        d.arc([hx - 16, hy + 28, hx + 16, hy + 48], 20, 160, fill=(140, 70, 70, 255), width=2)
        im = im.filter(ImageFilter.SMOOTH)
        return im

    # shoes
    shoe = (36, 28, 24, 255)
    ellipse(d, [cx - 52 * s, foot - 18, cx - 8 * s, foot + 8], shoe, 2)
    ellipse(d, [cx + 8 * s, foot - 18, cx + 52 * s, foot + 8], shoe, 2)

    # legs
    ly0 = foot - 200 * s
    rr(d, [cx - 48 * s, ly0, cx - 14 * s, foot - 10], 10, pants, 2)
    rr(d, [cx + 14 * s, ly0, cx + 48 * s, foot - 10], 10, pants, 2)

    # skirt / robe hem
    hem_y = foot - 90 * s
    if female:
        stroke_poly(
            d,
            [
                (cx - 110 * s, hem_y),
                (cx - 70 * s, ly0 - 20 * s),
                (cx + 70 * s, ly0 - 20 * s),
                (cx + 110 * s, hem_y),
                (cx + 80 * s, foot - 20 * s),
                (cx - 80 * s, foot - 20 * s),
            ],
            sash if kind != "female" else robe,
            3,
        )
        if kind == "female":
            stroke_poly(
                d,
                [
                    (cx - 100 * s, hem_y + 10 * s),
                    (cx, ly0),
                    (cx + 100 * s, hem_y + 10 * s),
                    (cx + 70 * s, foot - 28 * s),
                    (cx - 70 * s, foot - 28 * s),
                ],
                sash,
                2,
            )

    # torso
    top = foot - 430 * s
    torso = [
        (cx - 78 * s, top + 50 * s),
        (cx - 58 * s, top),
        (cx + 58 * s, top),
        (cx + 78 * s, top + 50 * s),
        (cx + 68 * s, ly0),
        (cx - 68 * s, ly0),
    ]
    stroke_poly(d, torso, robe, 3)
    # inner collar
    stroke_poly(
        d,
        [
            (cx - 8 * s, top + 8 * s),
            (cx - 40 * s, top + 70 * s),
            (cx - 20 * s, top + 78 * s),
            (cx, top + 28 * s),
            (cx + 20 * s, top + 78 * s),
            (cx + 40 * s, top + 70 * s),
            (cx + 8 * s, top + 8 * s),
        ],
        inner,
        2,
    )
    # sash
    d.rectangle([cx - 70 * s, top + 150 * s, cx + 70 * s, top + 178 * s], fill=sash, outline=INK, width=2)
    ellipse(d, [cx - 12 * s, top + 148 * s, cx + 12 * s, top + 180 * s], (201, 162, 39, 255), 1)

    if kind == "mother":
        # apron
        stroke_poly(
            d,
            [
                (cx - 60 * s, top + 160 * s),
                (cx + 60 * s, top + 160 * s),
                (cx + 50 * s, ly0 + 10 * s),
                (cx - 50 * s, ly0 + 10 * s),
            ],
            (214, 186, 140, 255),
            2,
        )
    if kind == "bandit":
        # open jacket
        d.line([(cx, top + 20 * s), (cx, top + 150 * s)], fill=inner, width=int(10 * s))

    # arms
    hand = skin
    rr(d, [cx - 118 * s, top + 40 * s, cx - 78 * s, top + 200 * s], 14, robe, 2)
    rr(d, [cx + 78 * s, top + 40 * s, cx + 118 * s, top + 200 * s], 14, robe, 2)
    ellipse(d, [cx - 122 * s, top + 188 * s, cx - 86 * s, top + 228 * s], hand, 2)
    ellipse(d, [cx + 86 * s, top + 188 * s, cx + 122 * s, top + 228 * s], hand, 2)

    # head
    hx, hy = cx, top - 70 * s
    r = 72 * s
    # ears
    ellipse(d, [hx - r - 10 * s, hy - 8 * s, hx - r + 18 * s, hy + 28 * s], skin, 2)
    ellipse(d, [hx + r - 18 * s, hy - 8 * s, hx + r + 10 * s, hy + 28 * s], skin, 2)
    ellipse(d, [hx - r, hy - r * 0.95, hx + r, hy + r * 1.05], skin, 3)
    # hair back
    ellipse(d, [hx - r - 4, hy - r * 1.15, hx + r + 4, hy + 8 * s], hair, 2)

    if kind in ("female", "child_female"):
        # side locks / buns
        ellipse(d, [hx - r - 28 * s, hy - 10 * s, hx - r + 18 * s, hy + 70 * s], hair, 2)
        ellipse(d, [hx + r - 18 * s, hy - 10 * s, hx + r + 28 * s, hy + 70 * s], hair, 2)
        if kind == "child_female":
            ellipse(d, [hx - r - 8 * s, hy - r * 0.7, hx - 20 * s, hy - r * 0.15], hair, 2)
            ellipse(d, [hx + 20 * s, hy - r * 0.7, hx + r + 8 * s, hy - r * 0.15], hair, 2)
            ellipse(d, [hx - r - 4, hy - r * 0.85, hx - 28 * s, hy - r * 0.55], (186, 48, 48, 255), 1)
            ellipse(d, [hx + 28 * s, hy - r * 0.85, hx + r + 4, hy - r * 0.55], (186, 48, 48, 255), 1)
        else:
            # long hair
            stroke_poly(
                d,
                [
                    (hx - r - 6, hy + 10 * s),
                    (hx - r + 20 * s, hy + 160 * s),
                    (hx - 20 * s, hy + 40 * s),
                ],
                hair,
                2,
            )
            stroke_poly(
                d,
                [
                    (hx + r + 6, hy + 10 * s),
                    (hx + r - 20 * s, hy + 160 * s),
                    (hx + 20 * s, hy + 40 * s),
                ],
                hair,
                2,
            )
            ellipse(d, [hx - 16 * s, hy - r * 1.05, hx + 16 * s, hy - r * 0.55], hair, 2)
            ellipse(d, [hx - 8 * s, hy - r * 1.12, hx + 8 * s, hy - r * 0.9], (201, 162, 39, 255), 1)
    elif kind == "mother":
        ellipse(d, [hx - 40 * s, hy - r * 1.2, hx + 40 * s, hy - r * 0.4], hair, 2)
        ellipse(d, [hx - 12 * s, hy - r * 1.28, hx + 12 * s, hy - r * 0.95], hair, 2)
        ellipse(d, [hx - 8 * s, hy - r * 1.05, hx + 8 * s, hy - r * 0.85], (201, 162, 39, 255), 1)
    else:
        # topknot
        ellipse(d, [hx - 22 * s, hy - r * 1.25, hx + 22 * s, hy - r * 0.7], hair, 2)
        if kind != "child_male":
            ellipse(d, [hx - 8 * s, hy - r * 1.32, hx + 8 * s, hy - r * 1.08], (201, 162, 39, 255), 1)
        # bangs
        stroke_poly(
            d,
            [
                (hx - r * 0.85, hy - r * 0.2),
                (hx - r * 0.3, hy - r * 0.95),
                (hx, hy - r * 0.35),
                (hx + r * 0.3, hy - r * 0.95),
                (hx + r * 0.85, hy - r * 0.2),
                (hx + r * 0.5, hy - r * 0.55),
                (hx, hy - r * 0.15),
                (hx - r * 0.5, hy - r * 0.55),
            ],
            hair,
            2,
        )

    # face
    es = 1.05 if not child else 1.0
    eye(d, hx - 36 * s, hy - 8 * s, es, 1)
    eye(d, hx + 10 * s, hy - 8 * s, es, 1)
    # brows
    d.arc([hx - 40 * s, hy - 28 * s, hx - 10 * s, hy - 4 * s], 200, 340, fill=INK, width=3)
    d.arc([hx + 10 * s, hy - 28 * s, hx + 40 * s, hy - 4 * s], 200, 340, fill=INK, width=3)
    # nose
    d.line([(hx, hy + 6 * s), (hx - 4 * s, hy + 22 * s)], fill=(160, 110, 96, 255), width=2)
    d.line([(hx - 4 * s, hy + 22 * s), (hx + 6 * s, hy + 20 * s)], fill=(160, 110, 96, 255), width=2)
    # blush
    ellipse(d, [hx - 52 * s, hy + 18 * s, hx - 28 * s, hy + 36 * s], (232, 150, 140, 90), 0)
    ellipse(d, [hx + 28 * s, hy + 18 * s, hx + 52 * s, hy + 36 * s], (232, 150, 140, 90), 0)
    # mouth
    if kind in ("bully", "bandit"):
        d.arc([hx - 14 * s, hy + 28 * s, hx + 14 * s, hy + 48 * s], 200, 340, fill=(90, 40, 40, 255), width=2)
    else:
        d.arc([hx - 12 * s, hy + 26 * s, hx + 12 * s, hy + 46 * s], 20, 160, fill=(140, 70, 70, 255), width=2)

    if kind == "bandit":
        d.line([(hx + 18 * s, hy + 6 * s), (hx + 40 * s, hy + 18 * s)], fill=(90, 50, 44, 255), width=2)

    im = im.filter(ImageFilter.SMOOTH)
    return im


# ── items ──────────────────────────────────────────────────


def item_icon(tag):
    im = new(280, 280)
    d = ImageDraw.Draw(im, "RGBA")
    # lacquer plate
    ellipse(d, [18, 18, 262, 262], (42, 28, 20, 240), 0)
    ellipse(d, [28, 28, 252, 252], (86, 52, 32, 255), 3)
    ellipse(d, [40, 40, 240, 240], (120, 78, 42, 255), 0)
    ellipse(d, [48, 48, 232, 232], (201, 162, 70, 40), 0)

    if tag == "farm":
        d.polygon([(70, 80), (210, 70), (200, 100), (80, 110)], fill=(138, 96, 48, 255), outline=INK)
        d.rectangle([128, 90, 148, 210], fill=(92, 62, 36, 255), outline=INK, width=2)
        for i in range(5):
            d.line([(150, 70 + i * 8), (220, 40 + i * 10)], fill=(186, 150, 64, 255), width=3)
    elif tag == "money":
        ellipse(d, [86, 70, 194, 178], (214, 176, 72, 255), 3)
        d.rectangle([118, 108, 162, 140], fill=(42, 28, 20, 255))
        d.polygon([(70, 190), (110, 170), (150, 200), (110, 220)], fill=(196, 176, 150, 255), outline=INK)
        d.polygon([(150, 186), (190, 166), (230, 196), (190, 216)], fill=(196, 176, 150, 255), outline=INK)
    elif tag == "book":
        rr(d, [78, 62, 210, 214], 6, (56, 72, 118, 255), 3)
        d.rectangle([78, 62, 96, 214], fill=(201, 162, 70, 255), outline=INK, width=2)
        for i in range(5):
            d.line([(110, 88 + i * 22), (190, 88 + i * 22)], fill=(232, 220, 186, 200), width=2)
    elif tag == "office":
        rr(d, [88, 88, 192, 200], 8, (150, 40, 36, 255), 3)
        ellipse(d, [118, 70, 162, 108], (201, 162, 70, 255), 2)
        d.rectangle([132, 52, 148, 78], fill=(201, 162, 70, 255), outline=INK, width=2)
    elif tag == "martial":
        d.polygon([(132, 48), (148, 48), (146, 200), (134, 200)], fill=(214, 206, 186, 255), outline=INK)
        rr(d, [118, 188, 162, 228], 6, (92, 58, 36, 255), 2)
        d.arc([148, 56, 200, 90], 200, 20, fill=(186, 48, 42, 255), width=4)
    else:
        ellipse(d, [96, 86, 184, 174], (110, 158, 118, 255), 3)
        ellipse(d, [122, 112, 158, 148], (201, 162, 70, 255), 0)
        ellipse(d, [168, 150, 230, 210], (72, 58, 48, 255), 2)
        ellipse(d, [184, 160, 214, 178], (255, 220, 160, 80), 0)
    return im


# ── scenes ─────────────────────────────────────────────────


def bg_title():
    im = new(1920, 1080)
    dusk_sky(im)
    im = sun(im, 1480, 160, 100)
    d = ImageDraw.Draw(im, "RGBA")
    cloud(d, 120, 140, 1.4, 60)
    cloud(d, 700, 90, 1.1, 50)
    cloud(d, 1100, 180, 1.6, 40)
    mountains(d, 1920, 420, 220, (78, 70, 96), 1)
    mountains(d, 1920, 500, 200, (64, 72, 78), 2)
    mountains(d, 1920, 560, 180, (52, 62, 58), 3)
    # river
    stroke_poly(
        d,
        [(0, 820), (0, 700), (1920, 640), (1920, 860), (0, 900)],
        (64, 92, 108, 255),
        0,
    )
    d.polygon([(0, 760), (1920, 700), (1920, 730), (0, 800)], fill=(255, 190, 120, 50))
    # far village roofs
    for i, xx in enumerate((180, 340, 520, 1600, 1760)):
        tiled_roof(d, xx, 560 + (i % 3) * 12, 140, 70, (96, 50, 44, 255))
        d.rectangle([xx + 20, 620 + (i % 3) * 12, xx + 120, 700], fill=(232, 218, 196, 255), outline=INK, width=2)
    # main inn
    hall(d, 620, 430, 680, 420)
    bamboo(d, 80, 560, 7, 260)
    bamboo(d, 1740, 520, 6, 280)
    tree(d, 160, 620, 2.0)
    tree(d, 1680, 600, 2.2)
    im = lantern(im, 700, 620, 1.8)
    im = lantern(im, 1180, 610, 1.8)
    im = lantern(im, 900, 600, 1.5)
    d = ImageDraw.Draw(im, "RGBA")
    # foreground terrace empty for sprites
    stroke_poly(
        d,
        [(0, 1080), (0, 860), (200, 820), (1720, 800), (1920, 850), (1920, 1080)],
        (138, 104, 70, 255),
        0,
    )
    grain(im, 14, 9, 800, 1080)
    # steps
    for i in range(4):
        y = 840 + i * 18
        d.polygon(
            [(480 + i * 8, y), (1440 - i * 8, y - 8), (1440 - i * 8, y + 14), (480 + i * 8, y + 22)],
            fill=(120, 90, 62, 255),
            outline=INK,
        )
    im = ImageEnhance.Contrast(im).enhance(1.08)
    im = ImageEnhance.Color(im).enhance(1.12)
    save(im, "bg/title.png")


def bg_gender():
    im = new(1920, 1080, (28, 20, 16, 255))
    vgrad(
        im,
        [
            (0.0, (38, 28, 24)),
            (0.45, (72, 48, 36)),
            (1.0, (48, 32, 24)),
        ],
    )
    d = ImageDraw.Draw(im, "RGBA")
    # back wall
    d.rectangle([0, 0, 1920, 640], fill=(64, 42, 32, 255))
    # lattice windows with dusk
    for i, xx in enumerate((220, 520, 1280, 1580)):
        lattice(d, xx, 140, 180, 280, (40, 28, 22, 255))
        d.rectangle([xx + 10, 150, xx + 170, 410], fill=(255, 170, 90, 40))
    # beams
    d.rectangle([0, 80, 1920, 120], fill=(92, 58, 38, 255), outline=INK, width=3)
    d.rectangle([0, 520, 1920, 560], fill=(92, 58, 38, 255), outline=INK, width=3)
    for x in (160, 480, 960, 1440, 1760):
        d.rectangle([x, 80, x + 36, 780], fill=(96, 58, 36, 255), outline=INK, width=3)
        d.rectangle([x - 8, 80, x + 44, 110], fill=(201, 162, 70, 255), outline=INK, width=2)
    # incense
    d.rectangle([900, 500, 1020, 560], fill=(42, 28, 20, 255), outline=INK, width=2)
    for i in range(3):
        d.line([(930 + i * 30, 500), (930 + i * 30, 430)], fill=(210, 196, 176, 255), width=2)
        ellipse(d, [920 + i * 30, 360, 960 + i * 30, 430], (220, 214, 200, 50), 0)
    # floor boards
    vgrad_floor = new(1920, 500)
    vf = vgrad_floor
    px = vf.load()
    for y in range(500):
        t = y / 499
        c = rgb(lerp((110, 78, 52), (72, 50, 34), t))
        for x in range(1920):
            px[x, y] = c
    im.paste(vf, (0, 580))
    d = ImageDraw.Draw(im, "RGBA")
    for i in range(12):
        y = 600 + i * 40
        d.line([(0, y), (1920, y)], fill=(48, 32, 22, 90), width=2)
    im = lantern(im, 500, 200, 1.7)
    im = lantern(im, 1380, 200, 1.7)
    im = lantern(im, 920, 160, 1.4)
    # light shafts
    shaft = new(1920, 1080)
    sd = ImageDraw.Draw(shaft)
    sd.polygon([(240, 150), (400, 150), (520, 1080), (80, 1080)], fill=(255, 186, 110, 28))
    sd.polygon([(1580, 150), (1740, 150), (1840, 1080), (1400, 1080)], fill=(255, 186, 110, 22))
    shaft = shaft.filter(ImageFilter.GaussianBlur(8))
    im = Image.alpha_composite(im, shaft)
    grain(im, 10, 4)
    save(im, "bg/gender.png")


def bg_grab():
    im = new(1920, 1080)
    vgrad(
        im,
        [
            (0.0, (72, 40, 36)),
            (0.4, (120, 64, 48)),
            (1.0, (64, 40, 32)),
        ],
    )
    d = ImageDraw.Draw(im, "RGBA")
    d.rectangle([0, 0, 1920, 520], fill=(86, 48, 40, 255))
    for x in (140, 1780):
        d.rectangle([x, 40, x + 40, 720], fill=(96, 58, 36, 255), outline=INK, width=3)
    lattice(d, 260, 80, 220, 300)
    lattice(d, 1440, 80, 220, 300)
    d.rectangle([260, 90, 480, 370], fill=(255, 160, 90, 35))
    d.rectangle([1450, 90, 1650, 370], fill=(255, 160, 90, 35))
    # bed
    rr(d, [620, 180, 1300, 360], 8, (150, 48, 42, 255), 3)
    d.rectangle([640, 200, 1280, 280], fill=(236, 214, 186, 255), outline=INK, width=2)
    im = lantern(im, 360, 80, 1.6)
    im = lantern(im, 1520, 80, 1.6)
    im = lantern(im, 920, 40, 1.8)
    d = ImageDraw.Draw(im, "RGBA")
    # floor
    d.rectangle([0, 620, 1920, 1080], fill=(96, 64, 42, 255))
    grain(im, 12, 6, 620, 1080)
    # round table
    ellipse(d, [430, 430, 1490, 980], (72, 42, 28, 255), 0)
    ellipse(d, [460, 450, 1460, 950], (138, 86, 48, 255), 4)
    ellipse(d, [500, 480, 1420, 910], (186, 132, 64, 255), 3)
    ellipse(d, [560, 520, 1360, 860], (150, 96, 52, 255), 2)
    ellipse(d, [600, 550, 1320, 830], (201, 162, 70, 50), 0)
    # table legs hint
    d.rectangle([700, 900, 740, 1040], fill=(72, 42, 28, 255), outline=INK, width=2)
    d.rectangle([1180, 900, 1220, 1040], fill=(72, 42, 28, 255), outline=INK, width=2)
    im = ImageEnhance.Color(im).enhance(1.1)
    save(im, "bg/grab.png")


def bg_yard():
    W, H = 2400, 1350
    im = new(W, H)
    dusk_sky(im)
    im = sun(im, 1960, 140, 80)
    d = ImageDraw.Draw(im, "RGBA")
    cloud(d, 200, 80, 1.3, 55)
    cloud(d, 900, 40, 1.0, 40)
    mountains(d, W, 260, 180, (86, 78, 104), 4)
    mountains(d, W, 340, 160, (70, 78, 82), 5)
    # far roofs over wall
    for xx in (200, 420, 1800, 2060):
        tiled_roof(d, xx, 300, 180, 80)

    # courtyard earth
    d.rectangle([0, 520, W, H], fill=(166, 128, 86, 255))
    grain(im, 16, 11, 520, H)
    # packed earth patches
    rnd = random.Random(7)
    dd = ImageDraw.Draw(im, "RGBA")
    for _ in range(80):
        x, y = rnd.randint(80, W - 80), rnd.randint(560, 1280)
        ellipse(dd, [x, y, x + rnd.randint(20, 70), y + rnd.randint(8, 20)], (150, 114, 76, 40), 0)

    # white walls
    d.rectangle([40, 430, W - 40, 510], fill=(236, 226, 208, 255), outline=INK, width=4)
    d.rectangle([40, 400, W - 40, 448], fill=(96, 50, 44, 255), outline=INK, width=3)
    d.rectangle([40, 430, 90, 1280], fill=(236, 226, 208, 255), outline=INK, width=4)
    d.rectangle([W - 90, 430, W - 40, 1280], fill=(236, 226, 208, 255), outline=INK, width=4)
    # moss
    for x in range(50, W - 50, 40):
        if rnd.random() < 0.35:
            ellipse(d, [x, 500, x + 18, 514], (90, 120, 70, 120), 0)

    # main house north
    hall(d, 780, 180, 840, 400)
    # side rooms
    hall(d, 120, 300, 420, 280, door=False)
    hall(d, 1860, 300, 420, 280, door=False)

    tree(d, 180, 620, 2.4)
    tree(d, 2050, 580, 2.6, autumn=True)
    well(d, 2060, 900)
    # water vat
    ellipse(d, [220, 980, 340, 1060], (90, 86, 80, 255), 3)
    ellipse(d, [240, 970, 320, 1010], (70, 110, 120, 255), 2)

    # stone path across courtyard (walkable center stays open)
    for i in range(11):
        x = 620 + i * 110
        y = 780 + (i % 2) * 28
        rr(d, [x, y, x + 88, y + 36], 6, (168, 142, 108, 255), 2)

    bamboo(d, 100, 700, 6, 200)
    bamboo(d, 2260, 720, 5, 180)

    im = lantern(im, 860, 430, 1.5)
    im = lantern(im, 1500, 420, 1.5)
    im = lantern(im, 240, 480, 1.2)
    im = lantern(im, 2100, 470, 1.2)

    d = ImageDraw.Draw(im, "RGBA")
    # south gate — interact at ~1200,1180
    d.rectangle([1080, 1080, 1110, 1288], fill=(86, 52, 34, 255), outline=INK, width=3)
    d.rectangle([1290, 1080, 1320, 1288], fill=(86, 52, 34, 255), outline=INK, width=3)
    tiled_roof(d, 1040, 1000, 320, 90, (96, 48, 42, 255))
    d.rectangle([1110, 1120, 1290, 1288], fill=(72, 44, 30, 180), outline=INK, width=2)
    d.line([(1200, 1120), (1200, 1288)], fill=INK, width=3)
    ellipse(d, [1210, 1188, 1228, 1206], (201, 162, 39, 255), 1)
    # outside path hint
    d.polygon([(1040, 1288), (1360, 1288), (1500, 1350), (900, 1350)], fill=(120, 92, 62, 255))

    grain(im, 10, 8, 0, 400)
    im = ImageEnhance.Contrast(im).enhance(1.06)
    im = ImageEnhance.Color(im).enhance(1.1)
    save(im, "bg/yard.png")


def bg_fight():
    im = new(1920, 1080)
    dusk_sky(im)
    im = sun(im, 240, 120, 70)
    d = ImageDraw.Draw(im, "RGBA")
    mountains(d, 1920, 300, 200, (74, 70, 88), 8)
    mountains(d, 1920, 400, 180, (58, 68, 62), 9)
    bamboo(d, 1480, 280, 10, 420)
    bamboo(d, 40, 340, 6, 360)
    # mill / wall
    d.rectangle([80, 480, 420, 720], fill=(150, 140, 128, 255), outline=INK, width=3)
    ellipse(d, [140, 420, 360, 640], (128, 118, 108, 255), 3)
    for a in range(0, 360, 30):
        rad = math.radians(a)
        d.line(
            [250, 530, 250 + math.cos(rad) * 90, 530 + math.sin(rad) * 90],
            fill=INK2,
            width=2,
        )
    tiled_roof(d, 1280, 360, 240, 100)
    d.rectangle([1320, 450, 1500, 620], fill=(232, 218, 196, 255), outline=INK, width=2)
    # road
    stroke_poly(
        d,
        [(0, 1080), (0, 640), (1920, 600), (1920, 1080)],
        (150, 114, 76, 255),
        0,
    )
    grain(im, 16, 12, 600, 1080)
    d = ImageDraw.Draw(im, "RGBA")
    d.polygon([(200, 1080), (700, 680), (1240, 660), (1720, 1080)], fill=(138, 102, 66, 255))
    # fallen leaves
    rnd = random.Random(3)
    for _ in range(40):
        x, y = rnd.randint(100, 1800), rnd.randint(640, 1000)
        ellipse(d, [x, y, x + 14, y + 8], (176, 96, 48, 180), 0)
    im = lantern(im, 430, 430, 1.4)
    im = lantern(im, 1280, 400, 1.3)
    im = ImageEnhance.Color(im).enhance(1.12)
    save(im, "bg/fight.png")


def main():
    ROOT.mkdir(exist_ok=True)
    bg_title()
    bg_gender()
    bg_grab()
    bg_yard()
    bg_fight()
    for k in ["male", "female", "baby", "child_male", "child_female", "mother", "bully", "bandit"]:
        save(draw_person(k), f"char/{k}.png")
    for tag in ["farm", "money", "book", "office", "martial", "fate"]:
        save(item_icon(tag), f"item/{tag}.png")
    print("done")


if __name__ == "__main__":
    main()

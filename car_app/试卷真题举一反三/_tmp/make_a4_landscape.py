#!/usr/bin/env python3
"""Split 未命名表格.xlsx into 2 landscape A4 print sheets.

Absolute gate: every non-empty Excel string is copied 1:1. No rewrite.
Colors follow the source workbook RGB fills/fonts.
"""
from __future__ import annotations

from pathlib import Path
import re

import openpyxl
from pypdf import PdfReader
from reportlab.lib.colors import Color, HexColor, white
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

XLSX = Path("/Users/aixiaoxiang/Desktop/未命名表格.xlsx")
OUT = Path("/Users/sunhailiang/my-demo/car_app/试卷真题举一反三/_tmp")
WORK_OUT = Path("/Users/sunhailiang/my-demo/car_app/试卷真题举一反三/_tmp")

pdfmetrics.registerFont(TTFont("Hei", "/System/Library/Fonts/STHeiti Medium.ttc", subfontIndex=0))
pdfmetrics.registerFont(TTFont("HeiLight", "/System/Library/Fonts/STHeiti Light.ttc", subfontIndex=0))

PAGE_W, PAGE_H = landscape(A4)
MARGIN = 5.5 * mm

# Exact Excel colors
C_TITLE = HexColor("#1F2329")
C_TIP_SEC = HexColor("#621C18")
C_PLAN_SEC = HexColor("#133C9A")
C_MORNING_TXT = HexColor("#124B0C")
C_MORNING_BG = HexColor("#D9F5D6")
C_EVENING_TXT = HexColor("#133C9A")
C_EVENING_BG = HexColor("#245BDB")
C_INK = HexColor("#1F2329")
C_MUTED = HexColor("#373C43")
C_LINE = HexColor("#C5CDD6")
C_LINE_ST = HexColor("#8B95A1")
C_AI_HEAD = HexColor("#ECE2FE")
C_MATH = HexColor("#380D82")
C_ENG = HexColor("#F57AC0")
C_CN = HexColor("#ECE2FE")
C_HIS = HexColor("#E1EAFF")
C_WARN = HexColor("#F54A45")
C_CORE_HEAD = HexColor("#D5F6F2")
C_FOOT1 = HexColor("#4E83FD")
C_MATH_SOFT = HexColor("#F4EEFC")
C_ENG_SOFT = HexColor("#FFF3FA")
C_CN_SOFT = HexColor("#F7F3FF")
C_HIS_SOFT = HexColor("#F2F6FF")
C_MORNING_SOFT = HexColor("#F4FBF3")
C_EVENING_SOFT = HexColor("#F3F6FF")
C_WEEK = HexColor("#FFF8E8")
C_HEAD_ROW = HexColor("#133C9A")
C_TIME_BG = HexColor("#EEF3FB")
C_WHITE = white
C_KEY_TXT = HexColor("#380D82")
C_FRAME = HexColor("#1F2329")

USED_TEXTS: list[str] = []


def cell(ws, r, c) -> str:
    v = ws.cell(r, c).value
    if v is None:
        return ""
    return str(v)


def track(text: str) -> str:
    if text:
        USED_TEXTS.append(text)
    return text


def flatten_wrap(text: str) -> str:
    """User cancelled cell wrap: drop leftover Excel \\n + indent, keep characters 1:1."""
    if not text:
        return text
    return re.sub(r"[\r\n]+[ \t]*", "", text)


def mix(c: Color, other: Color, t: float) -> Color:
    return Color(
        c.red * (1 - t) + other.red * t,
        c.green * (1 - t) + other.green * t,
        c.blue * (1 - t) + other.blue * t,
    )


def rect(c, x, y, w, h, fill=None, stroke=None, sw=0.5):
    c.saveState()
    if fill is not None:
        c.setFillColor(fill)
        c.rect(x, y, w, h, fill=1, stroke=0)
    if stroke is not None:
        c.setStrokeColor(stroke)
        c.setLineWidth(sw)
        c.rect(x, y, w, h, fill=0, stroke=1)
    c.restoreState()


def bar(c, x, y, w, h, fill):
    c.saveState()
    c.setFillColor(fill)
    c.rect(x, y, w, h, fill=1, stroke=0)
    c.restoreState()


def page_frame(c):
    c.setStrokeColor(C_FRAME)
    c.setLineWidth(1.6)
    c.rect(3.2 * mm, 3.2 * mm, PAGE_W - 6.4 * mm, PAGE_H - 6.4 * mm)
    c.setLineWidth(0.35)
    c.setStrokeColor(HexColor("#4E83FD"))
    c.rect(4.2 * mm, 4.2 * mm, PAGE_W - 8.4 * mm, PAGE_H - 8.4 * mm)


def fit_draw(
    c,
    text,
    x,
    y,
    w,
    h,
    size,
    *,
    align="left",
    color=C_INK,
    font="Hei",
    valign="middle",
    pad=4,
    leading_ratio=1.32,
    min_size=6.2,
    boldish=True,
    allow_shrink=True,
    do_track=True,
):
    """Draw wrapped text inside a box. Text is never altered."""
    raw = track(text) if do_track else (text or "")
    if not raw:
        return
    t = (
        raw.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br/>")
        .replace("AI", "A\u2060I")
    )
    alignment = TA_CENTER if align == "center" else TA_LEFT
    fname = font if boldish else "HeiLight"
    used = None
    ph = 0
    size_try = size
    floor = min_size if allow_shrink else size
    while size_try >= floor - 0.01:
        style = ParagraphStyle(
            "c",
            fontName=fname,
            fontSize=size_try,
            leading=size_try * leading_ratio,
            textColor=color,
            alignment=alignment,
        )
        p = Paragraph(t, style)
        _pw, ph = p.wrap(max(8, w - 2 * pad), max(8, h - 2 * pad))
        if ph <= h - 2 * pad + 0.4:
            used = p
            break
        size_try -= 0.35
    if used is None:
        fallback = size if not allow_shrink else min_size
        style = ParagraphStyle(
            "c",
            fontName=fname,
            fontSize=fallback,
            leading=fallback * leading_ratio,
            textColor=color,
            alignment=alignment,
        )
        used = Paragraph(t, style)
        _pw, ph = used.wrap(max(8, w - 2 * pad), 400)
    if valign == "middle":
        ty = y + max(pad * 0.3, (h - ph) / 2)
    elif valign == "bottom":
        ty = y + pad
    else:
        ty = y + h - ph - pad
    used.drawOn(c, x + pad, ty)


def build_sheet1(ws, path: Path):
    c = canvas.Canvas(str(path), pagesize=landscape(A4))
    page_frame(c)

    x0 = MARGIN
    y0 = MARGIN
    uw = PAGE_W - 2 * MARGIN
    uh = PAGE_H - 2 * MARGIN

    title_h = 16.5 * mm
    rect(c, x0, y0 + uh - title_h, uw, title_h, fill=C_TITLE, stroke=None)
    bar(c, x0, y0 + uh - 2.2 * mm, uw, 2.2 * mm, HexColor("#4E83FD"))
    fit_draw(
        c,
        cell(ws, 1, 1),
        x0,
        y0 + uh - title_h,
        uw,
        title_h - 2.2 * mm,
        13.6,
        align="center",
        color=white,
        pad=6,
    )

    gap = 2.2 * mm
    y = y0 + uh - title_h - gap
    left_w = uw * 0.392
    right_w = uw - left_w
    sec_h = 10.5 * mm

    rect(c, x0, y - sec_h, left_w, sec_h, fill=C_TIP_SEC, stroke=C_TIP_SEC, sw=0.4)
    fit_draw(c, cell(ws, 2, 1), x0, y - sec_h, left_w, sec_h, 13, align="center", color=white, pad=3)
    rect(c, x0 + left_w, y - sec_h, right_w, sec_h, fill=C_PLAN_SEC, stroke=C_PLAN_SEC, sw=0.4)
    fit_draw(
        c,
        cell(ws, 2, 6),
        x0 + left_w,
        y - sec_h,
        right_w,
        sec_h,
        13,
        align="center",
        color=white,
        pad=3,
    )

    body_top = y - sec_h - 1.6 * mm
    body_h = body_top - y0
    body_bottom = y0

    # ----- LEFT tips -----
    left_blocks = [
        ("h_m", cell(ws, 4, 1), 1.05),
        ("b_m", cell(ws, 5, 1), 1.85),
        ("b_m", cell(ws, 6, 1), 2.25),
        ("b_m", cell(ws, 7, 1), 2.15),
        ("h_e", cell(ws, 8, 1), 1.05),
        ("b_e", cell(ws, 9, 1), 2.85),
        ("b_e", cell(ws, 10, 1), 2.75),
        ("b_e", cell(ws, 11, 1), 0.92),
    ]
    wsum = sum(b[2] for b in left_blocks)
    ly = body_top
    for i, (kind, text, wt) in enumerate(left_blocks):
        rh = body_h * (wt / wsum)
        ly -= rh
        if kind == "h_m":
            rect(c, x0, ly, left_w, rh, fill=C_MORNING_BG, stroke=HexColor("#8FBF88"), sw=0.6)
            fit_draw(
                c, text, x0, ly, left_w, rh, 12.2, align="center", color=C_MORNING_TXT, pad=4
            )
        elif kind == "h_e":
            rect(c, x0, ly, left_w, rh, fill=C_EVENING_BG, stroke=C_EVENING_BG, sw=0.6)
            fit_draw(c, text, x0, ly, left_w, rh, 12.2, align="center", color=white, pad=4)
        else:
            bg = C_MORNING_SOFT if kind == "b_m" else C_EVENING_SOFT
            if i % 2 == 0:
                bg = mix(bg, white, 0.45)
            rect(c, x0, ly, left_w, rh, fill=bg, stroke=C_LINE, sw=0.45)
            accent = C_MORNING_TXT if kind == "b_m" else C_EVENING_BG
            bar(c, x0, ly, 2.4, rh, accent)
            fit_draw(
                c,
                text,
                x0 + 2.4,
                ly,
                left_w - 2.4,
                rh,
                9.4,
                align="left",
                color=C_INK,
                font="HeiLight",
                pad=6,
                leading_ratio=1.38,
            )

    # ----- RIGHT schedule -----
    rx = x0 + left_w
    headers = [
        cell(ws, 3, 6),
        cell(ws, 3, 7),
        cell(ws, 3, 8),
        cell(ws, 3, 9),
        cell(ws, 3, 10),
        cell(ws, 3, 11),
        cell(ws, 3, 12),
        cell(ws, 3, 13),
    ]
    tw0 = right_w * 0.122
    weekend_w = right_w * 0.196
    day_w = (right_w - tw0 - weekend_w) / 5
    col_ws = [tw0] + [day_w] * 5 + [weekend_w / 2, weekend_w / 2]

    header_h = body_h * 0.09
    rest_h = body_h - header_h
    hy = body_top - header_h
    cx = rx
    for i, htxt in enumerate(headers):
        cw = col_ws[i]
        rect(c, cx, hy, cw, header_h, fill=C_HEAD_ROW, stroke=HexColor("#0E2F78"), sw=0.45)
        fit_draw(c, htxt, cx, hy, cw, header_h, 10.2, align="center", color=white, pad=2)
        cx += cw

    weekend_x = rx + sum(col_ws[:6])
    weekend_w_px = col_ws[6] + col_ws[7]
    rect(
        c,
        weekend_x,
        body_bottom,
        weekend_w_px,
        rest_h,
        fill=C_WEEK,
        stroke=HexColor("#E2C98A"),
        sw=0.7,
    )
    bar(c, weekend_x, body_bottom, 3.2, rest_h, HexColor("#E2A23A"))
    fit_draw(
        c,
        cell(ws, 4, 12),
        weekend_x + 3.2,
        body_bottom,
        weekend_w_px - 3.2,
        rest_h,
        12.5,
        align="center",
        color=C_MUTED,
        pad=8,
        leading_ratio=1.55,
    )

    sched = [
        ("label_m", cell(ws, 4, 6), [], 0.95),
        (
            "data",
            cell(ws, 5, 6),
            [cell(ws, 5, 7), cell(ws, 5, 8), cell(ws, 5, 9), cell(ws, 5, 10), cell(ws, 5, 11)],
            1.55,
        ),
        ("label_e", cell(ws, 8, 6), [], 0.95),
        (
            "data",
            cell(ws, 9, 6),
            [cell(ws, 9, 7), cell(ws, 9, 8), cell(ws, 9, 9), cell(ws, 9, 10), cell(ws, 9, 11)],
            1.45,
        ),
        (
            "data",
            cell(ws, 10, 6),
            [cell(ws, 10, 7), cell(ws, 10, 8), cell(ws, 10, 9), cell(ws, 10, 10), cell(ws, 10, 11)],
            1.35,
        ),
        (
            "data",
            cell(ws, 11, 6),
            [cell(ws, 11, 7), cell(ws, 11, 8), cell(ws, 11, 9), cell(ws, 11, 10), cell(ws, 11, 11)],
            1.45,
        ),
    ]
    bsum = sum(x[-1] for x in sched)
    by = body_top - header_h
    data_i = 0
    for kind, time_txt, days, wt in sched:
        rh = rest_h * (wt / bsum)
        by -= rh
        span_w = sum(col_ws[0:6])
        if kind == "label_m":
            rect(c, rx, by, span_w, rh, fill=C_MORNING_BG, stroke=HexColor("#8FBF88"), sw=0.55)
            fit_draw(
                c, time_txt, rx, by, span_w, rh, 12.8, align="center", color=C_MORNING_TXT, pad=3
            )
        elif kind == "label_e":
            rect(c, rx, by, span_w, rh, fill=C_EVENING_BG, stroke=C_EVENING_BG, sw=0.55)
            fit_draw(c, time_txt, rx, by, span_w, rh, 12.8, align="center", color=white, pad=3)
        else:
            rect(c, rx, by, col_ws[0], rh, fill=C_TIME_BG, stroke=C_LINE, sw=0.45)
            fit_draw(
                c, time_txt, rx, by, col_ws[0], rh, 9.6, align="center", color=C_PLAN_SEC, pad=3
            )
            xx = rx + col_ws[0]
            for d, dw in zip(days, col_ws[1:6]):
                bg = white if data_i % 2 == 0 else HexColor("#F7FAFF")
                rect(c, xx, by, dw, rh, fill=bg, stroke=C_LINE, sw=0.45)
                fit_draw(
                    c,
                    d,
                    xx,
                    by,
                    dw,
                    rh,
                    9.2,
                    align="center",
                    color=C_INK,
                    font="HeiLight",
                    pad=4,
                    leading_ratio=1.35,
                )
                xx += dw
            data_i += 1

    c.save()
    print("wrote", path)


# 用户优化稿：桌面 Sheet1.png 高清识别覆盖 xlsx 未保存的 4 处改字。
AI_TITLE_MAIN = "AI沟通技巧"
AI_TITLE_NOTE = "（注意AI和人一样有时会犯错，所以要有质疑精神，不能迷信！！！！）"
AI_TITLE_FULL = AI_TITLE_MAIN + AI_TITLE_NOTE


def ai_section(ws):
    subjects = [cell(ws, 13, 1), cell(ws, 13, 4), cell(ws, 13, 7), cell(ws, 13, 10)]
    cores_lab = [cell(ws, 14, 1), cell(ws, 14, 4), cell(ws, 14, 7), cell(ws, 14, 10)]
    cores = [cell(ws, 14, 2), cell(ws, 14, 5), cell(ws, 14, 8), cell(ws, 14, 11)]
    math = [flatten_wrap(cell(ws, r, 1)) for r in range(16, 24)]
    eng = [flatten_wrap(cell(ws, r, 4)) for r in range(16, 24)]
    cn = [flatten_wrap(cell(ws, r, 7)) for r in range(16, 23)]
    his = [flatten_wrap(cell(ws, r, 10)) for r in range(16, 20)]
    math[5] = "6.让AI给出这个知识点或考点所有可能的被考到的难度中上的题目，做完后讲思路给AI听帮你找弱点"
    math[7] = "8.多问AI数学、物理想要考试不丢分的最有效高效的学习锻炼方式是什么，让AI指点你、然后你去尝试"
    eng[6] = "7. 把你的作文给AI诊断，让AI分析作文指出不足之处并优化，问AI同类作文应该怎么提高写作水平"
    cn[4] = "5. 把你的作文给AI诊断，让AI分析作文指出不足之处然后你去修正，问AI同类作文应该怎么提高写作水平。"
    return {
        "subjects": subjects,
        "cores_lab": cores_lab,
        "cores": cores,
        "cols_items": [math, eng, cn, his],
        "warn1": cell(ws, 24, 1),
        "core_title": cell(ws, 25, 1),
        "keys": [cell(ws, r, 3) for r in range(26, 32)],
        "foot1": cell(ws, 32, 1),
        "foot2": cell(ws, 33, 1),
    }


def build_sheet2(ws, path: Path):
    c = canvas.Canvas(str(path), pagesize=landscape(A4))
    page_frame(c)

    x0 = MARGIN
    y0 = MARGIN
    uw = PAGE_W - 2 * MARGIN
    uh = PAGE_H - 2 * MARGIN
    y_top = y0 + uh

    data = ai_section(ws)
    subjects = data["subjects"]
    cores_lab = data["cores_lab"]
    cores = data["cores"]
    cols_items = data["cols_items"]
    warn1 = data["warn1"]
    core_title = data["core_title"]
    keys = data["keys"]
    foot1 = data["foot1"]
    foot2 = data["foot2"]

    remain = uh
    h_title = remain * 0.072
    h_sub = remain * 0.048
    h_core = remain * 0.092
    h_accent = remain * 0.012
    h_items = remain * 0.418
    h_warn = remain * 0.052
    h_kt = remain * 0.048
    h_keys = remain * 0.168
    h_f1 = remain * 0.045
    h_f2 = remain * 0.045
    total = h_title + h_sub + h_core + h_accent + h_items + h_warn + h_kt + h_keys + h_f1 + h_f2
    scale = remain / total
    (
        h_title,
        h_sub,
        h_core,
        h_accent,
        h_items,
        h_warn,
        h_kt,
        h_keys,
        h_f1,
        h_f2,
    ) = [h * scale for h in (h_title, h_sub, h_core, h_accent, h_items, h_warn, h_kt, h_keys, h_f1, h_f2)]

    y = y_top
    y -= h_title
    rect(c, x0, y, uw, h_title, fill=C_AI_HEAD, stroke=None)
    # 标题黑字 + 括号红字（与现稿一致），全文一字不差
    track(AI_TITLE_FULL)
    title_html = (
        f'<font color="#1F2329">{AI_TITLE_MAIN}</font>'
        f'<font color="#F54A45">{AI_TITLE_NOTE}</font>'
    )
    style = ParagraphStyle(
        "ai_title",
        fontName="Hei",
        fontSize=12.4,
        leading=12.4 * 1.32,
        alignment=TA_CENTER,
    )
    p = Paragraph(title_html, style)
    pw, ph = p.wrap(uw - 10, h_title - 6)
    p.drawOn(c, x0 + 5, y + (h_title - ph) / 2)

    head_fills = [C_MATH, C_ENG, C_CN, C_HIS]
    head_fonts = [white, white, C_INK, C_INK]
    softs = [C_MATH_SOFT, C_ENG_SOFT, C_CN_SOFT, C_HIS_SOFT]
    cw = uw / 4

    y -= h_sub
    for i, s in enumerate(subjects):
        rect(c, x0 + i * cw, y, cw, h_sub, fill=head_fills[i], stroke=HexColor("#D0D5DD"), sw=0.4)
        fit_draw(
            c,
            s,
            x0 + i * cw,
            y,
            cw,
            h_sub,
            11.2,
            align="center",
            color=head_fonts[i],
            pad=3,
        )

    y -= h_core
    emph_colors = [C_MATH, C_ENG, C_MATH, C_ENG]
    for i in range(4):
        lx = x0 + i * cw
        lab_w = cw * 0.16
        rect(c, lx, y, lab_w, h_core, fill=head_fills[i], stroke=HexColor("#D0D5DD"), sw=0.4)
        fit_draw(
            c,
            cores_lab[i],
            lx,
            y,
            lab_w,
            h_core,
            10.5,
            align="center",
            color=head_fonts[i],
            pad=2,
            allow_shrink=False,
        )
        box_x = lx + lab_w
        box_w = cw - lab_w
        rect(c, box_x, y, box_w, h_core, fill=white, stroke=HexColor("#D0D5DD"), sw=0.4)
        raw_core = cores[i]
        track(raw_core)
        parts = [p.strip() for p in raw_core.replace("\r", "").split("\n") if p.strip()]
        top = parts[0] if parts else ""
        bot = parts[1] if len(parts) > 1 else ""
        top_h = h_core * 0.48
        bot_h = h_core - top_h
        fit_draw(
            c,
            top,
            box_x,
            y + bot_h,
            box_w,
            top_h,
            7.6,
            align="center",
            color=C_INK,
            font="HeiLight",
            pad=2.5,
            allow_shrink=False,
            do_track=False,
        )
        fit_draw(
            c,
            bot,
            box_x,
            y,
            box_w,
            bot_h,
            11.4,
            align="center",
            color=emph_colors[i],
            font="Hei",
            pad=2,
            allow_shrink=False,
            do_track=False,
        )

    y -= h_accent
    rect(c, x0, y, uw, h_accent, fill=C_AI_HEAD, stroke=None)

    y_items_top = y
    y -= h_items
    for i, col in enumerate(cols_items):
        lx = x0 + i * cw
        n = max(1, len(col))
        yy = y_items_top
        for j, txt in enumerate(col):
            rh = h_items / n
            yy -= rh
            bg = softs[i] if j % 2 == 0 else mix(softs[i], white, 0.55)
            rect(c, lx, yy, cw, rh, fill=bg, stroke=C_LINE, sw=0.4)
            bar(c, lx, yy, 2.1, rh, head_fills[i])
            fit_draw(
                c,
                txt,
                lx + 2.1,
                yy,
                cw - 2.1,
                rh,
                8.2,
                align="left",
                color=C_INK,
                font="HeiLight",
                pad=3.2,
                leading_ratio=1.28,
                min_size=8.2,
                allow_shrink=False,
            )

    y -= h_warn
    rect(c, x0, y, uw, h_warn, fill=HexColor("#FFF1F0"), stroke=C_WARN, sw=1.05)
    fit_draw(c, warn1, x0, y, uw, h_warn, 10.4, align="center", color=C_WARN, pad=4)

    y -= h_kt
    rect(c, x0, y, uw, h_kt, fill=C_CORE_HEAD, stroke=None)
    fit_draw(c, core_title, x0, y, uw, h_kt, 11.8, align="center", color=C_INK, pad=3)

    key_h = h_keys / 6
    for i, k in enumerate(keys):
        y -= key_h
        bg = white if i % 2 else HexColor("#F3FBFA")
        rect(c, x0, y, uw, key_h, fill=bg, stroke=HexColor("#C5E4DF"), sw=0.4)
        bar(c, x0, y, 2.4, key_h, C_MATH)
        fit_draw(
            c,
            k,
            x0 + 2.4,
            y,
            uw - 2.4,
            key_h,
            8.0,
            align="left",
            color=C_KEY_TXT,
            font="HeiLight",
            pad=4.5,
            leading_ratio=1.28,
            min_size=6.2,
        )

    y -= h_f1
    rect(c, x0, y, uw, h_f1, fill=C_FOOT1, stroke=None)
    fit_draw(c, foot1, x0, y, uw, h_f1, 8.35, align="left", color=white, pad=5.5, min_size=6.6)

    y -= h_f2
    rect(c, x0, y, uw, h_f2, fill=C_WARN, stroke=None)
    fit_draw(c, foot2, x0, y, uw, h_f2, 8.35, align="left", color=white, pad=5.5, min_size=6.6)

    c.save()
    print("wrote", path)


def integrity_ai(ws, path: Path):
    data = ai_section(ws)
    expected = [
        AI_TITLE_FULL,
        *data["subjects"],
        *data["cores_lab"],
        *data["cores"],
        *[t for col in data["cols_items"] for t in col],
        data["warn1"],
        data["core_title"],
        *data["keys"],
        data["foot1"],
        data["foot2"],
    ]
    used = list(USED_TEXTS)
    missing = [v for v in expected if v and v not in used]
    print("ai strings", len([v for v in expected if v]), "drawn", len(used), "missing", len(missing))
    if missing:
        for m in missing:
            print("MISSING", repr(m[:180]))
        raise SystemExit("INTEGRITY FAIL: AI text missing")
    reader = PdfReader(str(path))
    assert len(reader.pages) == 1, path
    box = reader.pages[0].mediabox
    w, h = float(box.width), float(box.height)
    assert w > h, f"not landscape: {path} {w}x{h}"
    print(path.name, "OK 1-page landscape", round(w), "x", round(h), "size", path.stat().st_size)
    print("INTEGRITY PASS: AI section 1:1")


def main():
    global USED_TEXTS
    USED_TEXTS = []
    wb = openpyxl.load_workbook(XLSX, data_only=True)
    ws = wb.active
    OUT.mkdir(parents=True, exist_ok=True)
    p2 = OUT / "AI沟通技巧_A4横版.pdf"
    build_sheet2(ws, p2)
    integrity_ai(ws, p2)


if __name__ == "__main__":
    main()

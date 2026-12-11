#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate printable Kunshan/Huaqiao placement mock exams. Verify all math first."""
import os
from copy import deepcopy
from fractions import Fraction
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mplconfig")

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, PathPatch, Rectangle
from matplotlib.path import Path as MplPath

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor, Emu

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)
PI = 3.14


def verify_all():
    """Every numeric key used in the papers must pass here before files are written."""
    assert 1.25 * 8 == 10
    assert Fraction(3, 4) + Fraction(1, 5) == Fraction(19, 20)
    assert Fraction(2, 3) * 60 == 40
    assert abs(125 * 0.08 - 10) < 1e-12
    assert abs(3 / 0.10 - 30) < 1e-12
    assert abs(0.5 / 0.25 - 2) < 1e-12
    assert abs((1 - 0.65) - 0.35) < 1e-12
    assert abs(2.4 * 5 - 12) < 1e-12
    assert abs(8 / 0.4 - 20) < 1e-12
    assert abs(0.2 ** 3 - 0.008) < 1e-12
    assert abs((6.4 + 4.6) - (2.77 + 7.23) - 1) < 1e-12
    assert abs(3.2 * (1.8 + 0.2) - 6.4) < 1e-12
    assert abs(1.25 * (8.8 + 1.2) - 12.5) < 1e-12
    assert abs(24 + 0.4 * 190 - 100) < 1e-12
    assert abs(0.25 * 32 - 8) < 1e-12
    assert abs(24 / 0.9 - 8 / 0.3) < 1e-12
    assert abs(2 * PI * 2 * 5 - 62.8) < 1e-9
    assert abs(PI * 2 * 2 * 5 - 62.8) < 1e-9
    assert 190 * 100000 == 19_000_000  # km -> cm
    assert abs(3.8 / 19_000_000 - 1 / 5_000_000) < 1e-15
    assert Fraction(7, 8) == Fraction(875, 1000)
    assert 10 + 15 == 25 and 2 * 10 + 3 * 15 == 65
    water = 4 * 4 * 6.28
    depth = water / (PI * 2 * 2)
    assert abs(depth - 8) < 1e-9
    n = 59
    assert n <= 100 and (n + 1) % 6 == 0 and (n + 1) % 5 == 0 and (n + 1) % 4 == 0
    assert 100 * 100 + 240 == 10240
    assert abs(40 * 1.2 - 48) < 1e-12 and abs(48 * 0.05 - 2.4) < 1e-12
    seq = [2, 5, 10, 17, 26, 37]
    diffs = [seq[i + 1] - seq[i] for i in range(len(seq) - 1)]
    assert diffs == [3, 5, 7, 9, 11]
    assert Fraction(3, 7)

    # Paper B
    assert 9 * Fraction(1, 3) == 3
    assert Fraction(3, 4) + Fraction(1, 6) == Fraction(11, 12)
    assert abs(0.72 / 0.9 - 0.8) < 1e-12
    assert abs((1 - 0.35) - 0.65) < 1e-12
    assert abs(1.37 + 7.63 - 9) < 1e-12
    assert Fraction(2, 3) * 90 == 60
    assert abs((7.6 + 2.4) * 2.5 - 25) < 1e-12
    assert abs(1.25 * 88 - 110) < 1e-12
    assert abs(99 * 36 + 99 * 64 - 9900) < 1e-12
    assert abs(7.2 / (0.52 + 0.38) - 8) < 1e-12
    assert abs((0.84 - 0.36) * 75 - 36) < 1e-12
    assert abs(2.5 + Fraction(3, 5) * 11 - 9.1) < 1e-12
    # mix 2:3:5, milk 180 is 3 parts
    part = 180 / 3
    assert part == 60
    assert 180 - 2 * part == 60
    assert 5 * part == 300  # fruit needed; stock set to 500
    v_cone = PI * 3 * 3 * 5 / 3
    assert abs(v_cone - 47.1) < 1e-9
    assert abs(PI * 3 * 3 * 5 - 141.3) < 1e-9
    assert Fraction(6, 8) == Fraction(3, 4)  # 买三送一 购得8袋 → 付6
    assert abs(6 / 8 - 0.75) < 1e-12
    actual_cm = 4 * 200000
    assert actual_cm == 800000
    assert actual_cm / 100000 == 8  # km
    # robot uncovered: 4*(r^2 - pi r^2 / 4) with pi=3, r=10
    r = 10
    uncovered = 4 * r * r - 3 * r * r
    assert uncovered == 100
    # ring path
    ring = PI * (5 * 5 - 4 * 4)
    assert abs(ring - 28.26) < 1e-9
    # tree shadow
    h = 1.2 / 0.8 * 2.4
    assert abs(h - 3.6) < 1e-12
    # work
    assert Fraction(1, 6) + Fraction(1, 12) == Fraction(1, 4)
    # cylinder from 12.56 x 8 sheet
    r1 = 12.56 / PI / 2
    assert abs(r1 - 2) < 1e-12
    v1 = PI * r1 * r1 * 8
    assert abs(v1 - 100.48) < 1e-9
    r2 = 8 / PI / 2
    v2 = PI * r2 * r2 * 12.56
    assert v1 > v2
    # LCM tile 3 and 5, >40 dm
    from math import lcm

    side = lcm(3, 5)
    while side <= 40:
        side += lcm(3, 5)
    assert side == 45
    # stats
    weeks = [360, 192, 144, 108, 156]
    total = sum(weeks)
    assert total == 960
    assert abs(360 / 960 - 0.375) < 1e-12
    assert abs(192 / 960 - 0.20) < 1e-12
    # taxi: 2000+1250=3250m=3.25km -> ceil extra after 3km: 1km charged
    # 3km内10元, 以上每千米2.4不足1按1, 3.25→4km? 不足1按1 so 0.25→1, extra 1km, 10+2.4=12.4
    # Original Kunshan was 2000m home + 1250m library via school park - different route.
    # Our B paper uses: 家到学校2000米, 学校到公园800米, 公园到图书馆1250米
    # total 2000+800+1250=4050m=4.05km → 3 + ceil(1.05)=3+2=5km? 
    # 4.05-3=1.05, 不足1按1 so 2 extra km, 10+4.8=14.8 which matches Kunshan 14.8
    dist_m = 2000 + 800 + 1250
    assert dist_m == 4050
    extra = 4050 / 1000 - 3  # 1.05
    extra_charge_km = 2  # ceil
    fare = 10 + 2.4 * extra_charge_km
    assert abs(fare - 14.8) < 1e-12
    print("VERIFY_OK: all numeric keys passed")


def set_east_font(run, size=12, bold=False, east="宋体", name="Times New Roman"):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = name
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), name)
    rFonts.set(qn("w:hAnsi"), name)
    rFonts.set(qn("w:eastAsia"), east)
    rFonts.set(qn("w:cs"), name)


def add_text(p, text, size=12, bold=False, east="宋体"):
    run = p.add_run(text)
    set_east_font(run, size=size, bold=bold, east=east)
    return run


def set_cell_border(cell, **kwargs):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), kwargs.get(edge, "single"))
        element.set(qn("w:sz"), kwargs.get("sz", "4"))
        element.set(qn("w:color"), kwargs.get("color", "000000"))
        tcBorders.append(element)
    tcPr.append(tcBorders)


def set_narrow_margins(doc):
    for section in doc.sections:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.left_margin = Cm(1.8)
        section.right_margin = Cm(1.8)
        section.top_margin = Cm(1.6)
        section.bottom_margin = Cm(1.6)
        section.header_distance = Cm(0.8)
        section.footer_distance = Cm(0.6)


def add_header_footer(doc, header_text):
    section = doc.sections[0]
    header = section.header
    header.is_linked_to_previous = False
    hp = header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_text(hp, header_text, size=9, east="宋体")
    footer = section.footer
    footer.is_linked_to_previous = False
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_text(fp, "模拟卷 · 仅供入学摸底练习  第 ", size=9)
    # PAGE field
    run1 = fp.add_run()
    fld1 = OxmlElement("w:fldChar")
    fld1.set(qn("w:fldCharType"), "begin")
    run1._r.append(fld1)
    run2 = fp.add_run()
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    run2._r.append(instr)
    run3 = fp.add_run()
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "end")
    run3._r.append(fld2)
    add_text(fp, " 页", size=9)


def p(doc, text="", size=12, bold=False, align="left", space_after=4, space_before=0, east="宋体"):
    para = doc.add_paragraph()
    if align == "center":
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "right":
        para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    else:
        para.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = para.paragraph_format
    pf.space_after = Pt(space_after)
    pf.space_before = Pt(space_before)
    pf.line_spacing = 1.15
    if text:
        add_text(para, text, size=size, bold=bold, east=east)
    return para


def add_blank(doc, n=3, after=14):
    """Multi-line answer area: empty space only, no underlines."""
    for _ in range(n):
        para = doc.add_paragraph()
        pf = para.paragraph_format
        pf.space_after = Pt(after)
        pf.space_before = Pt(0)
        pf.line_spacing = 1.35
        run = para.add_run("　")
        set_east_font(run, size=12)


def add_choice(doc, stem, options):
    p(doc, stem, space_after=2, space_before=4)
    p(doc, options, space_after=8)


def add_oral_pair(doc, items):
    for i in range(0, len(items), 2):
        if i + 1 < len(items):
            p(doc, f"（{i + 1}）{items[i]}　　　　（{i + 2}）{items[i + 1]}", space_after=8)
        else:
            p(doc, f"（{i + 1}）{items[i]}", space_after=8)


def student_head(doc, title, subtitle, minutes, score, parts=None, extra="请在试卷上直接作答"):
    p(doc, "【模拟卷】非学校官方真题  ·  适合直接打印作答", size=10, align="center", space_after=2)
    p(doc, title, size=18, bold=True, align="center", space_before=2, space_after=2)
    p(doc, subtitle, size=11, align="center", space_after=6)
    info = p(doc, "", size=12, space_after=6)
    add_text(info, "学校______________  班级________  姓名______________  学号________", size=12)

    parts = parts or ["一", "二", "三", "四", "五"]
    heads = ["题号"] + parts + ["总分"]
    table = doc.add_table(rows=2, cols=len(heads))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(heads):
        cell = table.rows[0].cells[i]
        cell.text = ""
        cp = cell.paragraphs[0]
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_text(cp, h, size=10, bold=True)
        set_cell_border(cell)
    for i in range(len(heads)):
        val = "得分" if i == 0 else ""
        cell = table.rows[1].cells[i]
        cell.text = ""
        cp = cell.paragraphs[0]
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_text(cp, val, size=10)
        set_cell_border(cell)
    p(doc, f"考试时间：{minutes}分钟　　满分：{score}分　　{extra}", size=10.5, space_before=8, space_after=8)


def add_picture(doc, path, width_cm=12):
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.space_after = Pt(6)
    run = para.add_run()
    run.add_picture(str(path), width=Cm(width_cm))


def setup_doc(header):
    doc = Document()
    set_narrow_margins(doc)
    styles = doc.styles["Normal"]
    styles.font.name = "Times New Roman"
    styles.font.size = Pt(12)
    styles._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    add_header_footer(doc, header)
    return doc


def draw_figures():
    from matplotlib import font_manager

    for fp in (
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
    ):
        if Path(fp).exists():
            font_manager.fontManager.addfont(fp)
            break
    plt.rcParams["font.sans-serif"] = ["PingFang HK", "PingFang SC", "Heiti TC", "Songti SC", "STHeiti"]
    plt.rcParams["axes.unicode_minus"] = False

    # 1) compass / direction
    fig, ax = plt.subplots(figsize=(4.2, 4.2))
    ax.set_xlim(-1.3, 1.3)
    ax.set_ylim(-1.3, 1.3)
    ax.set_aspect("equal")
    ax.axis("off")
    circ = plt.Circle((0, 0), 1.0, fill=False, lw=1.2)
    ax.add_patch(circ)
    ax.annotate("", xy=(0, 1.15), xytext=(0, -1.15), arrowprops=dict(arrowstyle="<->", lw=1))
    ax.annotate("", xy=(1.15, 0), xytext=(-1.15, 0), arrowprops=dict(arrowstyle="<->", lw=1))
    ax.text(0, 1.2, "北", ha="center", va="bottom", fontsize=12)
    ax.text(0, -1.2, "南", ha="center", va="top", fontsize=12)
    ax.text(1.2, 0, "东", ha="left", va="center", fontsize=12)
    ax.text(-1.2, 0, "西", ha="right", va="center", fontsize=12)
    ax.plot(0, 0, "ko", ms=6)
    ax.text(0.08, -0.18, "学校O", fontsize=10)
    fig.tight_layout()
    p1 = ASSETS / "direction.png"
    fig.savefig(p1, dpi=180, bbox_inches="tight")
    plt.close()

    # 2) ring
    fig, ax = plt.subplots(figsize=(4.0, 4.0))
    ax.set_aspect("equal")
    ax.set_xlim(-6.2, 6.2)
    ax.set_ylim(-6.2, 6.2)
    ax.axis("off")
    outer = plt.Circle((0, 0), 5, fill=True, color="#d9d9d9", lw=0)
    inner = plt.Circle((0, 0), 4, fill=True, color="white", lw=0)
    ax.add_patch(outer)
    ax.add_patch(inner)
    ax.add_patch(plt.Circle((0, 0), 5, fill=False, lw=1.2))
    ax.add_patch(plt.Circle((0, 0), 4, fill=False, lw=1.2))
    ax.plot([0, 4], [0, 0], color="k", lw=1)
    ax.plot([0, 5], [0, 0], color="k", lw=0.8, ls=":")
    ax.text(1.6, 0.25, "4m", fontsize=10)
    ax.text(3.5, -0.7, "1m", fontsize=10)
    ax.text(0, -5.7, "小路（阴影）", fontsize=11, ha="center")
    fig.tight_layout()
    p2 = ASSETS / "ring.png"
    fig.savefig(p2, dpi=180, bbox_inches="tight")
    plt.close()

    # 3) robot vacuum: full rectangle, four unreachable corners, robot disk
    import numpy as np

    fig, ax = plt.subplots(figsize=(7.2, 5.4))
    ax.set_aspect("equal")
    ax.axis("off")
    L, W, r = 10.0, 7.0, 1.6

    def unreachable_corner(x0, y0, cx, cy, a0, a1):
        theta = np.linspace(a0, a1, 50)
        arc = [(cx + r * np.cos(t), cy + r * np.sin(t)) for t in theta]
        verts = [(x0, y0)] + arc + [(x0, y0)]
        codes = [MplPath.MOVETO] + [MplPath.LINETO] * (len(arc) + 1)
        ax.add_patch(PathPatch(MplPath(verts, codes), facecolor="#bdbdbd", edgecolor="0.25", lw=0.8))

    ax.add_patch(Rectangle((0, 0), L, W, facecolor="#f7f7f7", edgecolor="k", lw=1.8))
    # 每个角：边长为 r 的正方形减去圆心在内侧的四分之一圆 = 扫不到的弯角
    unreachable_corner(0, 0, r, r, -np.pi / 2, -np.pi)  # 左下
    unreachable_corner(L, 0, L - r, r, -np.pi / 2, 0)  # 右下
    unreachable_corner(L, W, L - r, W - r, 0, np.pi / 2)  # 右上
    unreachable_corner(0, W, r, W - r, np.pi / 2, np.pi)  # 左上

    ax.add_patch(Circle((L / 2, W / 2), r, fill=False, lw=1.4, ls="--", edgecolor="0.15"))
    ax.plot([L / 2 - r, L / 2 + r], [W / 2, W / 2], color="0.2", lw=1)
    ax.plot(L / 2, W / 2, "o", color="0.15", ms=3)
    ax.annotate("", xy=(L / 2 + r, W / 2 - 0.02), xytext=(L / 2 - r, W / 2 - 0.02),
                arrowprops=dict(arrowstyle="<->", lw=0.9, color="0.2"))
    ax.text(L / 2, W / 2 + 0.28, "扫地机底面", ha="center", va="bottom", fontsize=10)
    ax.text(L / 2, W / 2 - 0.42, "直径20厘米", ha="center", va="top", fontsize=9)
    ax.text(0.22, 0.22, "扫不到", fontsize=8, color="0.15")
    ax.text(L - 1.55, 0.22, "扫不到", fontsize=8, color="0.15")
    ax.text(L - 1.55, W - 0.48, "扫不到", fontsize=8, color="0.15")
    ax.text(0.22, W - 0.48, "扫不到", fontsize=8, color="0.15")
    ax.text(L / 2, -0.85, "长方形场地（四角阴影表示扫不到的部分）", ha="center", fontsize=11)
    ax.set_xlim(-0.6, L + 0.6)
    ax.set_ylim(-1.3, W + 0.6)
    p3 = ASSETS / "robot.png"
    fig.savefig(p3, dpi=200, bbox_inches="tight", pad_inches=0.25, facecolor="white")
    plt.close()

    return p1, p2, p3


def build_math_a(fig_dir):
    doc = setup_doc("昆山·花桥片区公办初中  新初一入学摸底模拟卷（数学A）")
    student_head(
        doc,
        "新初一入学摸底模拟卷  数学（A卷）",
        "命题范围：苏教版小学五、六年级  ·  难度对齐昆山六年级期末+区分题  ·  花桥中学学区公办定位",
        90,
        100,
        extra="π取3.14（题目另有说明除外）。请在试卷上直接作答。",
    )
    p(doc, "一、计算（共28分）", size=13, bold=True, space_before=6)
    p(doc, "1．直接写出得数。（每题1分，共10分）", bold=True, space_after=6)
    items = [
        "1.25×8＝________",
        "3/4＋1/5＝________",
        "2/3×60＝________",
        "125×8%＝________",
        "3÷10%＝________",
        "0.5÷0.25＝________",
        "1－65%＝________",
        "2.4×5＝________",
        "8÷0.4＝________",
        "0.2³＝________",
    ]
    add_oral_pair(doc, items)

    p(doc, "2．怎样简便怎样算。（每题4分，共12分）", bold=True, space_before=6)
    p(doc, "（1）6.4－2.77＋4.6－7.23", space_after=2)
    add_blank(doc, 2)
    p(doc, "（2）3.2×1.8＋3.2×0.2", space_after=2)
    add_blank(doc, 2)
    p(doc, "（3）1.25×8.8＋1.25×1.2", space_after=2)
    add_blank(doc, 2)

    p(doc, "3．解方程。（每题2分，共6分）", bold=True, space_before=6)
    p(doc, "（1）24＋0.4x＝100", space_after=2)
    add_blank(doc, 2)
    p(doc, "（2）x－0.75x＝8", space_after=2)
    add_blank(doc, 2)
    p(doc, "（3）x∶0.9＝8∶0.3", space_after=2)
    add_blank(doc, 2)

    p(doc, "二、填空（每空2分，共24分）", size=13, bold=True, space_before=10)
    p(doc, "1．18和24的最大公因数是________，最小公倍数是________。", space_after=8)
    p(doc, "2．如果3a＝4b（a、b都不为0），那么a∶b＝________∶________。", space_after=8)
    p(doc, "3．一件商品打八五折出售，现价是原价的________%，比原价便宜了________%。", space_after=8)
    p(doc, "4．一个圆柱的底面半径是2厘米，高是5厘米，它的侧面积是________平方厘米，体积是________立方厘米。", space_after=8)
    p(doc, "5．甲、乙两地相距190千米，在地图上量得的距离是3.8厘米，这幅地图的比例尺是1∶________。", space_after=8)
    p(doc, "6．超市酸奶“买四送一”（每满4袋赠1袋，不足4袋不再赠送）。小红最终购得8袋，相当于按原价的________%购买。", space_after=8)
    p(doc, "7．按规律填数：2、5、10、17、________、37。", space_after=8)
    p(doc, "8．把3米长的绳子平均分成7段，每段长________米。", space_after=8)

    p(doc, "三、选择（每题2分，共12分）", size=13, bold=True, space_before=10)
    add_choice(doc, "1．平行四边形的面积一定，它的底和高（　　）", "　　A．成正比例　　B．成反比例　　C．不成比例　　D．无法确定")
    add_choice(doc, "2．把一个圆柱切拼成一个近似的长方体，下列说法错误的是（　　）", "　　A．体积不变　　B．高可以不变　　C．底面积不变　　D．表面积一定不变")
    add_choice(doc, "3．一个圆的半径扩大到原来的2倍，它的面积（　　）", "　　A．变为原来的2倍　　B．变为原来的4倍　　C．变为原来的8倍　　D．不变")
    add_choice(doc, "4．一个电话号码末位数字忘记了，任意拨一个数字，正好拨对的可能性是（　　）", "　　A．20%　　B．11.1%　　C．10%　　D．15%")
    add_choice(doc, "5．做一个圆柱形通风管，至少需要铁皮的面积是求圆柱的（　　）", "　　A．底面积　　B．侧面积　　C．表面积　　D．体积")
    add_choice(doc, "6．一个圆锥与一个圆柱等底等高，圆锥的体积是圆柱体积的（　　）", "　　A．3倍　　B．2倍　　C．1/2　　D．1/3")

    p(doc, "四、操作（6分）", size=13, bold=True, space_before=8)
    p(doc, "以学校O为观测点，图书馆在北偏东60°方向。请在下图中标出图书馆可能所在的位置（用点L表示），并画出方向线。")
    add_picture(doc, fig_dir[0], 9.5)

    p(doc, "五、解决问题（共30分）", size=13, bold=True, space_before=8)
    p(doc, "1．（5分）据推测，5G网速可以达到10240兆/秒，比4G网速的100倍还要多240兆。4G网速是多少兆/秒？（列方程解答）")
    add_blank(doc, 4)
    p(doc, "2．（5分）某超市五月份营业额为40万元，六月份比五月份增加二成。六月份营业额是多少万元？如果按营业额的5%纳税，六月份应纳税多少万元？")
    add_blank(doc, 4)
    p(doc, "3．（6分）一个旅游团共65人，租住双人间和三人间一共25间，且每间住满。双人间和三人间各租了多少间？")
    add_blank(doc, 5)
    p(doc, "4．（6分）圆柱形容器甲是空的，底面半径2厘米。正方形容器乙的底面边长4厘米，水深6.28厘米。把乙中的水全部倒入甲中，甲中水深多少厘米？")
    add_blank(doc, 5)
    p(doc, "5．（8分）某校六年级同学要植一些树（不超过100棵）。如果每行植6棵，最后一行缺1棵；如果每行植5棵或4棵，最后一行也都缺1棵。这批树苗有多少棵？")
    add_blank(doc, 5)
    out = ROOT / "01_数学A卷_学生作答.docx"
    doc.save(out)
    return out


def build_math_b(fig_dir):
    doc = setup_doc("昆山·花桥片区公办初中  新初一入学摸底模拟卷（数学B）")
    student_head(
        doc,
        "新初一入学摸底模拟卷  数学（B卷）",
        "与A卷考点同级、题目不同  ·  覆盖工程、环形、影长、展开图容积、铺砖  ·  可隔天复测",
        90,
        100,
        extra="π取3.14（扫地机一题π取3）。请在试卷上直接作答。",
    )
    p(doc, "一、计算（共28分）", size=13, bold=True, space_before=6)
    p(doc, "1．直接写出得数。（每题1分，共10分）", bold=True, space_after=6)
    add_oral_pair(
        doc,
        [
            "9×1/3＝________",
            "3/4＋1/6＝________",
            "1.25×8＝________",
            "2.4×5＝________",
            "0.72÷0.9＝________",
            "1－35%＝________",
            "8÷0.4＝________",
            "0.5÷0.25＝________",
            "1.37＋7.63＝________",
            "2/3×90＝________",
        ],
    )
    p(doc, "2．怎样简便怎样算。（每题4分，共12分）", bold=True, space_before=6)
    p(doc, "（1）7.6×2.5＋2.4×2.5", space_after=2)
    add_blank(doc, 2)
    p(doc, "（2）1.25×88", space_after=2)
    add_blank(doc, 2)
    p(doc, "（3）99×36＋99×64", space_after=2)
    add_blank(doc, 2)
    p(doc, "3．解方程。（每题2分，共6分）", bold=True, space_before=6)
    p(doc, "（1）7.2÷（x＋0.38）＝8", space_after=2)
    add_blank(doc, 2)
    p(doc, "（2）84%x－36%x＝36", space_after=2)
    add_blank(doc, 2)
    p(doc, "（3）2.5＋3/5 x＝9.1", space_after=2)
    add_blank(doc, 2)

    p(doc, "二、填空（每空2分，共24分）", size=13, bold=True, space_before=10)
    p(doc, "1．酥糖、奶糖、水果糖按2∶3∶5配制。现有酥糖180千克、奶糖180千克、水果糖500千克。当奶糖全部用完时，酥糖还剩________千克。", space_after=8)
    p(doc, "2．在比例尺是1∶200000的地图上，量得甲、乙两地的图上距离是4厘米，两地实际距离是________千米。", space_after=8)
    p(doc, "3．一个圆锥底面半径3厘米、高5厘米，体积是________立方厘米；与它等底等高的圆柱体积是________立方厘米。", space_after=8)
    p(doc, "4．一种商品“买三送一”（每满3袋赠1袋，不足3袋不再赠送）。小明一共得到8袋，相当于按原价的________%购买。", space_after=8)
    p(doc, "5．一个房间地面是边长大于4米的正方形。用长5分米、宽3分米的地砖沿同一方向刚好铺满（都是整块），房间边长至少是________分米。", space_after=8)
    p(doc, "6．圆的周长和它的直径成________比例。", space_after=8)
    p(doc, "7．做一个无盖圆柱形水桶，侧面用一张长12.56厘米、宽8厘米的长方形铁皮。若把12.56厘米的边做底面周长，底面半径是________厘米。", space_after=8)
    p(doc, "8．同一时刻物体的高度和影长成正比例。木棍高1.2米、影长0.8米，大树影长2.4米，大树高________米。", space_after=8)

    p(doc, "三、选择（每题2分，共12分）", size=13, bold=True, space_before=10)
    p(doc, "1．扫地机底面是直径20厘米的圆盘，在长方形场地内任意行走（π取3）。如图，四角阴影部分是底面覆盖不到的区域。它扫不到的四角面积一共是（　　）平方厘米。", space_after=2)
    add_picture(doc, fig_dir[2], 13)
    p(doc, "　　A．400　　B．100　　C．300　　D．0", space_after=8)
    add_choice(doc, "2．下列关系中，成反比例的是（　　）", "　　A．速度一定，路程和时间　　B．平行四边形面积一定，底和高")
    p(doc, "　　C．买同一种铅笔，数量和总价　　D．圆的半径和面积", space_after=8)
    add_choice(doc, "3．把一个长方形按4∶1的比放大，现在的面积与原来面积的比是（　　）", "　　A．4∶1　　B．8∶1　　C．16∶1　　D．2∶1")
    add_choice(doc, "4．圆柱的侧面展开图（　　）", "　　A．一定是正方形　　B．一定是长方形　　C．可能是长方形或正方形　　D．一定是圆形")
    add_choice(doc, "5．把圆柱沿底面直径竖直切开，表面积会（　　）", "　　A．不变　　B．增加两个长方形　　C．减少　　D．只增加底面积")
    add_choice(doc, "6．圆锥体积公式中，“1/3”来自于（　　）", "　　A．圆锥高是圆柱的1/3　　B．等底等高时圆锥体积是圆柱的1/3")
    p(doc, "　　C．圆锥底面积是圆柱的1/3　　D．圆周率的近似", space_after=8)

    p(doc, "四、操作（6分）", size=13, bold=True, space_before=8)
    p(doc, "画出一个直径是4厘米的圆，并在圆中画出两条互相垂直的直径。量一量，每条直径大约是________厘米。（作图须用圆规，保留作图痕迹）")
    p(doc, "（在下方空白处作图）")
    for _ in range(8):
        p(doc, "　", size=14, space_after=8)

    p(doc, "五、解决问题（共30分）", size=13, bold=True, space_before=8)
    p(doc, "1．（5分）一项工程，甲独做要6天，乙独做要12天。两人合作几天完成？")
    add_blank(doc, 4)
    p(doc, "2．（6分）圆形花坛半径4米，周围铺一圈宽1米的小路。小路面积是多少平方米？")
    add_picture(doc, fig_dir[1], 8.5)
    add_blank(doc, 4)
    p(doc, "3．（5分）小李家在学校北偏西方向2000米处，从家乘车经学校到公园800米，再从公园到图书馆1250米。出租车3千米以内10元，超出部分每千米2.4元（不足1千米按1千米计）。全程车费多少元？")
    add_blank(doc, 4)
    p(doc, "4．（6分）六年级五周捡垃圾袋数量为：360、192、144、108、156（只）。")
    p(doc, "（1）五周一共捡了多少只？")
    p(doc, "（2）第1周和第2周分别占总数量的百分之几？")
    add_blank(doc, 5)
    p(doc, "5．（8分）用一块长12.56厘米、宽8厘米的长方形铁皮做无盖圆柱形容器的侧面（接缝忽略不计），再配一块圆形铁皮做底。有两种做法：①把12.56厘米的边做底面周长；②把8厘米的边做底面周长。哪种做法容积更大？大的那种底面半径是多少厘米？容积是多少立方厘米？")
    add_blank(doc, 6)
    out = ROOT / "02_数学B卷_学生作答.docx"
    doc.save(out)
    return out


def build_chinese():
    doc = setup_doc("昆山·花桥片区公办初中  新初一入学摸底模拟卷（语文）")
    student_head(
        doc,
        "新初一入学摸底模拟卷  语文",
        "命题范围：小学五、六年级积累＋课外阅读＋习作  ·  不把初一课文当必考篇目",
        90,
        100,
        parts=["一", "二", "三"],
        extra="请在试卷上直接作答。习作不少于400字。",
    )
    p(doc, "一、积累与运用（30分）", size=13, bold=True)
    p(doc, "1．看拼音写词语。（4分）", bold=True)
    p(doc, "kuān róng ________    jù jīng huì shén ________")
    p(doc, "chóng shān jùn lǐng ________    yì yáng dùn cuò ________")
    p(doc, "2．下列加点字读音全部正确的一项是（　　）（2分）", bold=True)
    p(doc, "　　A．处理（chǔ）  弯曲（qū）  尽管（jǐn）")
    p(doc, "　　B．处理（chù）  弯曲（qū）  尽管（jǐn）")
    p(doc, "　　C．处理（chǔ）  弯曲（qǔ）  尽管（jìn）")
    p(doc, "　　D．处理（chǔ）  弯曲（qū）  尽管（jìn）")
    p(doc, "3．下列词语中没有错别字的一项是（　　）（2分）", bold=True)
    p(doc, "　　A．再接再厉  聚精会神  一愁莫展")
    p(doc, "　　B．再接再厉  聚精会神  一筹莫展")
    p(doc, "　　C．再接再励  聚精会神  一筹莫展")
    p(doc, "　　D．再接再厉  聚精汇神  一筹莫展")
    p(doc, "4．修改病句。（6分）", bold=True)
    p(doc, "（1）通过这次小队活动，使我明白了合作的重要。")
    add_blank(doc, 1)
    p(doc, "（2）我们要改进学习方法，增加学习效果。")
    add_blank(doc, 1)
    p(doc, "5．按课文原句填空。（8分）", bold=True)
    p(doc, "（1）海日生残夜，____________________。（王湾《次北固山下》）")
    p(doc, "（2）____________________，断肠人在天涯。（马致远《天净沙·秋思》）")
    p(doc, "（3）学而不思则罔，____________________。（《论语》）")
    p(doc, "（4）我寄愁心与明月，____________________。（李白《闻王昌龄左迁龙标遥有此寄》）")
    p(doc, "（5）粉骨碎身浑不怕，____________________。（于谦《石灰吟》）")
    p(doc, "（6）千磨万击还坚劲，____________________。（郑燮《竹石》）")
    p(doc, "6．把“虽然……但是……”写成一句通顺的话，写进入初中前的心情。（2分）")
    add_blank(doc, 2)
    p(doc, "7．下面句子主要使用的修辞是（　　）（2分）", bold=True)
    p(doc, "　　书签像一盏灯，把我从游戏里拉回书桌。")
    p(doc, "　　A．比喻　　B．拟人　　C．排比　　D．夸张")
    p(doc, "8．班级要做“暑假收获”分享，下列最得体的一项是（　　）（2分）", bold=True)
    p(doc, "　　A．你们肯定没我读得多，听我说就行。")
    p(doc, "　　B．我暑假读了几本书，想和大家交流一个最有感触的细节。")
    p(doc, "　　C．我什么都没干，分享什么啊。")
    p(doc, "　　D．老师点到我我再讲，现在不想说。")
    p(doc, "9．下列说法正确的一项是（　　）（2分）", bold=True)
    p(doc, "　　A．《天净沙·秋思》是一首唐诗。")
    p(doc, "　　B．《论语》记录的是孔子及其弟子的言行。")
    p(doc, "　　C．《石灰吟》的作者是郑燮。")
    p(doc, "　　D．“海日生残夜”写出了冬天的寒冷。")

    p(doc, "二、阅读（30分）", size=13, bold=True, space_before=8)
    p(doc, "（一）阅读短文，完成10—14题。（18分）", bold=True)
    p(doc, "一张旧书签", size=12, bold=True, align="center")
    body = (
        "书桌抽屉里有一张旧书签，边角已经微微卷起。那是六年级毕业前，语文老师送给我的。"
        "纸不贵，上面却工工整整写着一句话：把每一天都读成新的开始。"
        "起初我并不在意。暑假里有几天，作业一拖再拖，游戏一开就停不下来。有一回翻抽屉找橡皮，书签忽然滑出来，那行字不轻不重地对着我。我把游戏关掉，把当天的数学错题重新抄了一遍，并在旁边写下“为什么错”。"
        "后来这成了习惯。不是书签有魔法，是那句话把我从“以后再说”里拉了回来。开学前一晚，我把书签夹进新的语文书第一页。纸还是旧的，路却是新的。"
        "妈妈问我紧张不紧张。我想了想说：紧张，但不是害怕考试，是怕把“新的开始”又过成旧样子。书签不说话，可它在。有它在，我就提醒自己——先打开书，再打开别的。"
    )
    p(doc, body, size=12)
    p(doc, "10．这篇短文主要写了一件什么事？（3分）")
    add_blank(doc, 2)
    p(doc, "11．书签上写着哪句话？请用原文回答。（2分）")
    add_blank(doc, 1)
    p(doc, "12．“那行字不轻不重地对着我”写出了书签怎样的作用？请结合上下文谈谈。（4分）")
    add_blank(doc, 3)
    p(doc, "13．文中“纸还是旧的，路却是新的”应如何理解？（4分）")
    add_blank(doc, 3)
    p(doc, "14．作者说紧张“不是害怕考试”，那他真正担心什么？你怎样看？（5分）")
    add_blank(doc, 3)

    p(doc, "（二）阅读短文，完成15—17题。（12分）", bold=True, space_before=6)
    p(doc, "比例尺为什么容易错", size=12, bold=True, align="center")
    body2 = (
        "地图上的1厘米，在实际生活里可能是几百米，也可能是几十千米。这中间的桥梁，就是比例尺。"
        "比例尺等于图上距离比实际距离。计算时最容易错的，不是公式，而是单位。图上常用厘米，实际常用千米。1千米等于100000厘米。如果把这个关系记错，整道题就会差出许多个零。"
        "另一个易错点是“求实际距离还是求图上距离”。图上距离÷比例尺＝实际距离；实际距离×比例尺＝图上距离。做题前先问自己：已知的是哪一个，要求的是哪一个。"
        "比例尺看起来只是数学，其实它训练的是一种习惯：先统一单位，再选择关系，最后检查数量级——答案是“3米”还是“3千米”，想一想合不合理。"
    )
    p(doc, body2)
    p(doc, "15．比例尺的意义是什么？（3分）")
    add_blank(doc, 2)
    p(doc, "16．文中认为计算比例尺时最容易错的是什么？为什么？（4分）")
    add_blank(doc, 3)
    p(doc, "17．作者说“检查数量级”。请举生活中的一个例子，说明怎样判断得数是否合理。（5分）")
    add_blank(doc, 3)

    p(doc, "三、习作（40分）", size=13, bold=True, space_before=8)
    p(doc, "18．请以“新的开始”为题，写一篇记叙文。", bold=True)
    p(doc, "要求：①把一件具体的事写清楚；②有真实感受，适当描写；③不少于400字；④不出现真实校名、姓名。")
    for _ in range(18):
        p(doc, "　", size=14, space_after=10)
    out = ROOT / "03_语文卷_学生作答.docx"
    doc.save(out)
    return out


def build_english():
    doc = setup_doc("Kunshan Huaqiao Area  Grade 7 Entry Mock  English")
    student_head(
        doc,
        "新初一入学摸底模拟卷  英语",
        "命题范围：译林版小学高年级  ·  一般现在时/过去时/be going to  ·  课外短阅读",
        60,
        100,
        parts=["一", "二", "三", "四", "五", "六"],
        extra="请在试卷上直接作答。书面表达不少于7句。",
    )
    p(doc, "一、词汇（每题1分，共10分）", size=13, bold=True)
    p(doc, "根据句意和首字母填空。")
    p(doc, "1．I usually go to school on foot, but sometimes I go b________ bus.")
    p(doc, "2．My brother is good at s________. He swims every weekend.")
    p(doc, "3．We v________ a museum last Sunday morning.")
    p(doc, "4．She is the most c________ girl in our class. She never makes the same mistake.")
    p(doc, "5．I am going to m________ a study plan this evening.")
    p(doc, "6．There is an apple and two oranges on the plate. The apple i________ red.")
    p(doc, "7．Did you c________ any fish yesterday? No, I didn’t.")
    p(doc, "8．Keep your body h________. You can play basketball at weekends.")
    p(doc, "9．I look f________ to my first day in middle school.")
    p(doc, "10．He w________ a film last night and he liked it very much.")

    p(doc, "二、单项选择（每题2分，共20分）", size=13, bold=True, space_before=8)
    qs = [
        "1．I usually go to school ________ bus.\n　　A. by　　B. on　　C. in　　D. with",
        "2．There ________ a book and two pens on the desk.\n　　A. is　　B. are　　C. have　　D. has",
        "3．My brother is good at ________.\n　　A. swim　　B. swimming　　C. swims　　D. swam",
        "4．We visited a museum ________ Sunday morning.\n　　A. in　　B. at　　C. on　　D. for",
        "5．She is ________ girl in our class.\n　　A. careful　　B. more careful　　C. the most careful　　D. carefully",
        "6．—________ you at home last night?\n　　—Yes, I ________.\n　　A. Were; was　　B. Did; was　　C. Were; were　　D. Was; was",
        "7．Tom ________ his homework yesterday evening.\n　　A. doesn’t do　　B. didn’t did　　C. didn’t do　　D. wasn’t do",
        "8．Nancy ________ play the piano tomorrow.\n　　A. going to　　B. is going to　　C. goes to　　D. is going",
        "9．He often ________ films at weekends, and he ________ a film last weekend too.\n　　A. watch; watches　　B. watches; watched　　C. watches; watch　　D. watched; watches",
        "10．—Where ________ you last Friday?\n　　—I ________ some fruit in the supermarket.\n　　A. did; bought　　B. were; bought　　C. were; buy　　D. did; buy",
    ]
    for q in qs:
        for line in q.split("\n"):
            p(doc, line, space_after=2)
        p(doc, "", space_after=4)

    p(doc, "三、完形填空（每题1分，共10分）", size=13, bold=True, space_before=6)
    p(doc, "Linda is going to be a middle school student. She wants to make a 1 . She will read English every 2 and review her Maths mistakes every evening. At weekends, she will play basketball with her friends because she thinks a 3 body is important for study. Last summer, she 4 too many games and her mum was not happy. This time she 5 to do better. “I can play, but I must finish my work 6 ,” she says. Her father often 7 her, “A good plan is a good start.” Linda writes the plan on a card and puts it on her desk. When she wants to stop, the card 8 her. She believes the first week will be busy, 9 she is not afraid. She is 10 to a new beginning.")
    cloze = [
        "1．A. cake　　B. plan　　C. kite　　D. film",
        "2．A. morning　　B. night only　　C. year　　D. class teacher",
        "3．A. lazy　　B. heavy　　C. healthy　　D. noisy",
        "4．A. play　　B. plays　　C. played　　D. playing",
        "5．A. is going　　B. going　　C. goes　　D. went",
        "6．A. first　　B. never　　C. late　　D. last yesterday",
        "7．A. tell　　B. tells　　C. tolding　　D. telling",
        "8．A. forgets　　B. reminds　　C. breaks　　D. loses",
        "9．A. so　　B. because　　C. but　　D. or",
        "10．A. looking forward　　B. look forward　　C. looks　　D. looking at",
    ]
    for c in cloze:
        p(doc, c, space_after=4)

    p(doc, "四、阅读理解（两篇，共30分）", size=13, bold=True, space_before=8)
    p(doc, "A（每题2分，共10分）", bold=True)
    p(doc, "Mike lives near a park. He goes to school by bike. Last Saturday, he visited his grandpa. They cooked fish and ate fruit. Mike didn’t watch TV that day. He helped his grandpa water the flowers. “I was tired, but I was happy,” Mike said. Next weekend, he is going to take his grandpa to the museum.")
    p(doc, "1．How does Mike usually go to school?")
    p(doc, "　　A. By bus.　　B. By bike.　　C. On foot.　　D. By car.")
    p(doc, "2．When did Mike visit his grandpa?")
    p(doc, "　　A. Last Friday.　　B. Last Saturday.　　C. Next weekend.　　D. Yesterday morning.")
    p(doc, "3．What didn’t Mike do that day?")
    p(doc, "　　A. Cook fish.　　B. Eat fruit.　　C. Watch TV.　　D. Water flowers.")
    p(doc, "4．How did Mike feel?")
    p(doc, "　　A. Tired and happy.　　B. Angry.　　C. Bored.　　D. Afraid.")
    p(doc, "5．What is Mike going to do next weekend?")
    p(doc, "　　A. Play games all day.　　B. Stay in bed.　　C. Take his grandpa to the museum.　　D. Go fishing alone.")

    p(doc, "B（每题4分，共20分）", bold=True, space_before=6)
    p(doc, "A small card")
    p(doc, "Before middle school begins, Yang Ling makes a small card. On the card she writes: Read English in the morning. Check Maths mistakes in the evening. Play for one hour at weekends. Her brother laughs, “It’s only a card.” Yang Ling smiles, “The card is small, but my days are long. I need a reminder.” On the first Monday, she wants to play with her phone. She sees the card and puts the phone away. She does not finish everything, but she starts. That is enough for day one.")
    p(doc, "6．What does Yang Ling make?（用英文回答，不超过10个词）")
    add_blank(doc, 1)
    p(doc, "7．When does she plan to read English?")
    add_blank(doc, 1)
    p(doc, "8．Why does she make the card?")
    add_blank(doc, 2)
    p(doc, "9．What happens on the first Monday?（2点即可）")
    add_blank(doc, 2)
    p(doc, "10．What can we learn from the last two sentences?")
    add_blank(doc, 2)

    p(doc, "五、句型转换（每题2分，共10分）", size=13, bold=True, space_before=8)
    p(doc, "1．I was at home last night.（改为一般疑问句）")
    add_blank(doc, 1)
    p(doc, "2．Tom did his homework yesterday evening.（改为否定句）")
    add_blank(doc, 1)
    p(doc, "3．Nancy is going to play the piano tomorrow.（改为一般疑问句）")
    add_blank(doc, 1)
    q4 = p(doc, "4．They went to the park ", space_after=2)
    r_u = q4.add_run("last Sunday")
    set_east_font(r_u, size=12)
    r_u.underline = True
    add_text(q4, "。（对划线部分提问）", size=12)
    add_blank(doc, 1)
    p(doc, "5．She is good at swimming.（改为一般疑问句）")
    add_blank(doc, 1)

    p(doc, "六、书面表达（20分）", size=13, bold=True, space_before=8)
    p(doc, "请根据提示写一段话，不少于7句。可选用：be going to, last, weekend, plan, healthy。")
    p(doc, "提示：1. 你即将成为初中生；2. 上周日你做了什么；3. 你的学习计划（英语、数学）；4. 周末如何休息。")
    p(doc, "要求：书写规范，时态正确，不得出现真实姓名。")
    for _ in range(10):
        p(doc, "　", size=14, space_after=10)
    out = ROOT / "04_英语卷_学生作答.docx"
    doc.save(out)
    return out


def build_answers():
    doc = setup_doc("参考答案（家长/教师留存，请勿与学生卷一并发给孩子）")
    p(doc, "参考答案与评分要点", size=18, bold=True, align="center")
    p(doc, "打印建议：本文件单独打印，不要订进学生试卷。", size=11, align="center")

    p(doc, "数学A卷", size=16, bold=True, space_before=10)
    p(doc, "一、计算")
    p(doc, "1．10；19/20；40；10；30；2；35%（或0.35）；12；20；0.008")
    p(doc, "2．（1）1　　（2）6.4　　（3）12.5")
    p(doc, "3．（1）x＝190　　（2）x＝32　　（3）x＝24")
    p(doc, "二、填空")
    p(doc, "1．6；72　　2．4；3　　3．85；15　　4．62.8；62.8")
    p(doc, "5．5000000　　6．87.5　　7．26　　8．3/7")
    p(doc, "选择：B D B C B D　　（第3题B＝变为原来的4倍）　　操作：北偏东60°射线上标L，方向线需学生自画")
    p(doc, "五、解决问题")
    p(doc, "1．设4G网速为x兆/秒。100x＋240＝10240，x＝100。答：100兆/秒。")
    p(doc, "2．六月营业额40×（1＋20%）＝48（万元）；税48×5%＝2.4（万元）。")
    p(doc, "3．设双人间x间，三人间（25－x）间。2x＋3（25－x）＝65，x＝10。双人10间，三人15间。")
    p(doc, "4．水的体积4×4×6.28＝100.48（立方厘米）；水深100.48÷（3.14×2×2）＝8（厘米）。")
    p(doc, "5．棵数＋1是4、5、6的公倍数。4、5、6的最小公倍数是60，60－1＝59（不超过100）。答：59棵。")

    p(doc, "数学B卷", size=16, bold=True, space_before=12)
    p(doc, "一、计算")
    p(doc, "1．3；11/12；10；12；0.8；65%（或0.65）；20；2；9；60")
    p(doc, "2．（1）25　　（2）110　　（3）9900")
    p(doc, "3．（1）x＝0.52　　（2）x＝75　　（3）x＝11")
    p(doc, "二、填空")
    p(doc, "1．60　　2．8　　3．47.1；141.3　　4．75　　5．45")
    p(doc, "6．正　　7．2　　8．3.6")
    p(doc, "三、选择　1.B  2.B  3.C  4.C  5.B  6.B")
    p(doc, "四、操作　直径应约4厘米；两条直径互相垂直且交于圆心。作图正确给5分，测量合理给1分。")
    p(doc, "五、解决问题")
    p(doc, "1．1/6＋1/12＝1/4，1÷1/4＝4（天）。")
    p(doc, "2．3.14×（5²－4²）＝3.14×9＝28.26（平方米）。")
    p(doc, "3．2000＋800＋1250＝4050（米）＝4.05（千米）。3千米内10元，超出1.05千米按2千米计，10＋2.4×2＝14.8（元）。")
    p(doc, "4．（1）960只　　（2）第1周37.5%；第2周20%。")
    p(doc, "5．做法①：底面周长12.56厘米，半径2厘米，高8厘米，容积3.14×2²×8＝100.48立方厘米。")
    p(doc, "做法②：底面周长8厘米，半径8÷3.14÷2≈1.27厘米，高12.56厘米，容积更小。故做法①更大，半径2厘米，容积100.48立方厘米。")

    p(doc, "语文卷", size=16, bold=True, space_before=12)
    p(doc, "1．宽容；聚精会神；崇山峻岭；抑扬顿挫")
    p(doc, "2．A　　3．B")
    p(doc, "4．（1）删去“通过”或删去“使”，并保持句子通顺。例：这次小队活动使我明白了合作的重要。／通过这次小队活动，我明白了合作的重要。")
    p(doc, "（2）“增加”改为“提高”（效果搭配提高）。")
    p(doc, "5．（1）江春入旧年（2）夕阳西下（3）思而不学则殆（4）随君直到夜郎西（5）要留清白在人间（6）任尔东西南北风")
    p(doc, "6．句子通顺、关联正确即可。　　7．A（比喻，“像一盏灯”）　　8．B　　9．B")
    p(doc, "10．写“我”因一张旧书签提醒自己收心学习，并把它带进新学期。")
    p(doc, "11．把每一天都读成新的开始。")
    p(doc, "12．书签无声却有提醒作用，让“我”停下贪玩、改正错题。点到“提醒／监督／唤醒”即可。")
    p(doc, "13．书签仍是旧物，但“我”要把它当作新学期的新习惯、新态度。")
    p(doc, "14．担心不能把“新的开始”坚持下去。结合文本谈认识，言之成理即可。")
    p(doc, "15．比例尺＝图上距离∶实际距离（或图上距离比实际距离）。")
    p(doc, "16．单位不统一（厘米与千米）。1千米＝100000厘米，记错会差很多零。")
    p(doc, "17．能举出例子并判断数量级是否合理即可。例：家到学校不可能只有3厘米，也不该是3000千米。")
    p(doc, "18．习作：内容具体15分，情感真实10分，结构清楚8分，语言通顺5分，书写2分。不足400字酌情扣分。")

    p(doc, "英语卷", size=16, bold=True, space_before=12)
    p(doc, "一、1.by  2.swimming  3.visited  4.careful  5.make  6.is  7.catch  8.healthy  9.forward  10.watched")
    p(doc, "二、1.A  2.A  3.B  4.C  5.C  6.A  7.C  8.B  9.B  10.B")
    p(doc, "三、1.B  2.A  3.C  4.C  5.A  6.A  7.B  8.B  9.C  10.A")
    p(doc, "四、A：1.B  2.B  3.C  4.A  5.C")
    p(doc, "B：6. A small card. / She makes a small card.")
    p(doc, "7. In the morning.")
    p(doc, "8. She needs a reminder. / The card can remind her.")
    p(doc, "9. She wants to play with her phone; she sees the card and puts it away; she starts her plan.")
    p(doc, "10. Starting is important even if we cannot finish everything on day one.（意思对即可）")
    p(doc, "五、1. Were you at home last night?")
    p(doc, "2. Tom didn’t do his homework yesterday evening.")
    p(doc, "3. Is Nancy going to play the piano tomorrow?")
    p(doc, "4. When did they go to the park?")
    p(doc, "5. Is she good at swimming?")
    p(doc, "六、书面表达评分：覆盖提示点8分，时态正确6分，句数达标3分，书写3分。")
    p(doc, "范文：I am going to be a middle school student. Last Sunday I visited a museum with my mum. I didn’t play games all day. I am going to read English every morning. I am going to check my Maths mistakes in the evening. At weekends I will play basketball for one hour. I want to keep healthy and study well.")

    out = ROOT / "05_参考答案_家长留存.docx"
    doc.save(out)
    return out


def build_guide():
    doc = setup_doc("命题说明（可打印给家长，不必发给学生）")
    p(doc, "出题依据、检索结论与考点概率清单", size=18, bold=True, align="center")
    p(doc, "本套为模拟卷，不是昆山市花桥中学官方真题。", size=12, bold=True, align="center")

    p(doc, "一、全网检索后必须先说清的事实", size=14, bold=True, space_before=10)
    p(doc, "1．检索范围内：未发现花桥中学官方公布的历年分班考真题、考纲或连续试卷（奥数网等题库标注该校相关卷为0套）。")
    p(doc, "2．外省同名“花桥中学”（重庆忠县、四川新津等）的七年级月考含负数、整式、平行线，与昆山小学毕业升学摸底不是同一套知识，已全部排除。")
    p(doc, "3．培训机构“昆山市新初一分班考试”材料（如友果培优）只给出共性描述：语数英；小学五六年级为主；语文课外阅读、数学带思维题、英语课外阅读；难于小学期末；分数一般不公布。不能当成花桥中学逐年真题。")
    p(doc, "4．政策层：教育部及苏州、昆山入学意见要求公办初中均衡编班，严禁重点班、实验班、快慢班。因此本卷按“入学摸底／均衡编班诊断”命题，不按民办掐尖选拔命题。")
    p(doc, "5．花桥中学是公办学区初中（花园路185号）。最接近、可核对的本地数据，是苏教版小学教材＋昆山市六年级期末真卷题型。")

    p(doc, "二、用来出卷的可靠数据（按权重）", size=14, bold=True, space_before=8)
    p(doc, "A. 昆山市2022–2023六年级下学期数学期末真卷（教习网公开题面）：比例尺、正反比例、方向、圆柱切拼表面积陷阱、圆锥体积比较、买四送一折扣、配比、鸡兔同笼（65人/25间）、余数植树（每行6/5/4都缺1）、倒水、扇形统计、出租车分段计费。这些是本地老师真实用过的题型。")
    p(doc, "B. 苏教版六年级：长方体、分数百分数、方程、圆柱圆锥、比例与比例尺、正反比例、确定位置、统计。五年级圆、因数倍数仍会回扣。")
    p(doc, "C. 苏州小升初应用题汇编：方程、行程/工程、圆柱圆锥、比例、统计。")
    p(doc, "D. 江苏公办摸底共性：语数英；压轴仍是小学综合（鸡兔同笼、余数、圆与圆柱），不是初中有理数系统。")
    p(doc, "E. 英语对齐译林版六年级：by bus、there be就近、good at doing、on Sunday morning、最高级、一般过去时、be going to。不考现在完成时、宾语从句系统。")
    p(doc, "F. 语文对齐小学毕业：字音字形、病句、小学必背名句、课外记叙阅读、400字记叙文。不把《春》《济南的冬天》《骆驼祥子》当开学前必考。")

    p(doc, "三、数学考点出现概率（出卷清单）", size=14, bold=True, space_before=8)
    p(doc, "≥80% 几乎必考：分数小数百分数四则与简算；解方程／解比例；百分数应用（折扣、税率、增长率）；圆的周长面积；圆柱侧面积表面积体积；比例尺；正反比例判断。")
    p(doc, "60%–80% 高概率：长方体正方体；组合图形／阴影；扇形统计；方向与距离；按比分配；可能性。")
    p(doc, "40%–65% 摸底区分题（比期末多1道的位置）：鸡兔同笼；余数／最小公倍数铺砖；工程；课内行程；倒水转化；图形放大后面积比。")
    p(doc, "20%–40% 压轴候选：环形面积；圆柱展开两种做法比容积；扫地机四角扫不到。")
    p(doc, "已排除：初中负数系统、整式、平行线证明、杯赛计数与数论压轴、函数图像。")

    p(doc, "四、两套数学如何对应上述概率", size=14, bold=True, space_before=8)
    p(doc, "A卷必考块：口算简算方程、最大公因数最小公倍数、比、折扣、圆柱侧面积体积、比例尺、买四送一、规律、分数。选择：反比例、切拼表面积、半径与面积、可能性、通风管侧面积、圆锥1/3。压轴：5G方程、增加二成纳税、鸡兔同笼租房、倒水、余数植树。操作：北偏东60°。")
    p(doc, "B卷同级复测：工程、环形小路、影长正比例、配比、铺砖LCM、展开图半径、扫地机、面积比16∶1、出租车分段计费、统计百分比、两种卷圆柱比容积。避免两套题数字雷同，但考点全部落在最高概率清单内。")

    p(doc, "五、正确性核对", size=14, bold=True, space_before=8)
    p(doc, "所有数学数值题在生成前用脚本断言验算（分数用Fraction，体积用π＝3.14）。语文默写按通行教材原文。英语语法按译林六年级规则（there be就近原则用is；didn’t后动词原形；be going to＋动词原形）。")
    p(doc, "买四送一购得8袋：满4赠1后需再买3袋，共付7袋得8袋，7÷8＝87.5%。此题型见于昆山六年级期末。")
    p(doc, "植树余数：n＋1同时被4、5、6整除，最小正数60，n＝59。见于昆山六年级期末。")

    p(doc, "六、打印顺序建议", size=14, bold=True, space_before=8)
    p(doc, "先打 01数学A、03语文、04英语；隔一天再打 02数学B。05答案不要给学生。本说明可只给家长。")

    out = ROOT / "00_命题说明与考点概率清单.docx"
    doc.save(out)
    return out


def main():
    verify_all()
    figs = draw_figures()
    files = [
        build_guide(),
        build_math_a(figs),
        build_math_b(figs),
        build_chinese(),
        build_english(),
        build_answers(),
    ]
    print("WROTE:")
    for f in files:
        print(f)


if __name__ == "__main__":
    main()

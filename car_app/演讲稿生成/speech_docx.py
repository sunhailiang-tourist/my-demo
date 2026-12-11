#!/usr/bin/env python3
"""Shared DOCX helpers for bilingual speech training docs."""

from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

EN_BLUE = RGBColor(0x1A, 0x3A, 0x6B)
ZH_GRAY = RGBColor(0x8A, 0x8A, 0x8A)
SYM_RED = RGBColor(0xC0, 0x00, 0x00)
SECTION = RGBColor(0xC9, 0x52, 0x20)
BLACK = RGBColor(0x22, 0x22, 0x22)
MUTED = RGBColor(0x99, 0x99, 0x99)

EN_SIZE = 14
ZH_SIZE = 11
SYM_SIZE = 16
TITLE_EN = 22
TITLE_ZH = 14
H2_SIZE = 13


def set_run_font(run, name_en="Calibri", name_zh="微软雅黑"):
    run.font.name = name_en
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), name_en)
    rFonts.set(qn("w:hAnsi"), name_en)
    rFonts.set(qn("w:eastAsia"), name_zh)
    rFonts.set(qn("w:cs"), name_en)


def add_para(doc, spacing_after=6, spacing_before=0, align=WD_ALIGN_PARAGRAPH.LEFT):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.space_after = Pt(spacing_after)
    pf.space_before = Pt(spacing_before)
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    return p


def add_text(p, text, *, size, color, bold=False, name_en="Calibri", name_zh="微软雅黑"):
    run = p.add_run(text)
    run.bold = bold
    run.font.size = Pt(size)
    run.font.color.rgb = color
    set_run_font(run, name_en, name_zh)
    return run


def add_mark(p, text):
    return add_text(p, text, size=SYM_SIZE, color=SYM_RED, bold=True)


def add_en(p, text, stress=False):
    return add_text(p, text, size=EN_SIZE, color=EN_BLUE, bold=stress)


def add_zh(p, text):
    return add_text(p, text, size=ZH_SIZE, color=ZH_GRAY, name_en="微软雅黑", name_zh="微软雅黑")


def write_en_line(doc, tokens, spacing_after=2):
    p = add_para(doc, spacing_after=spacing_after, spacing_before=8)
    for tok in tokens:
        kind = tok[0]
        if kind == "t":
            add_en(p, tok[1], stress=tok[2] if len(tok) > 2 else False)
        elif kind == "m":
            add_mark(p, tok[1])
        elif kind == "sp":
            add_en(p, " ")
    return p


def write_zh_line(doc, text, spacing_after=10):
    p = add_para(doc, spacing_after=spacing_after, spacing_before=0)
    add_zh(p, text)
    return p


def write_section_title(doc, text):
    p = add_para(doc, spacing_after=8, spacing_before=16)
    add_text(p, text, size=H2_SIZE, color=SECTION, bold=True, name_en="微软雅黑", name_zh="微软雅黑")


def write_body_bullet(doc, text, spacing_after=4):
    p = add_para(doc, spacing_after=spacing_after)
    add_text(p, text, size=11, color=BLACK, name_en="微软雅黑", name_zh="微软雅黑")


def L(*parts):
    tokens = []
    need_space = False
    for part in parts:
        if isinstance(part, tuple) and part[0] == "*":
            if need_space:
                tokens.append(("sp",))
            tokens.append(("t", part[1], True))
            need_space = True
        elif isinstance(part, tuple) and part[0] == "‿":
            tokens.append(("m", "‿"))
            need_space = False
        elif isinstance(part, tuple) and part[0] in ("/", "//"):
            tokens.append(("m", " " + part[0] + " "))
            need_space = False
        elif isinstance(part, tuple) and part[0] in ("↑", "↓"):
            tokens.append(("m", part[0]))
            need_space = True
        elif isinstance(part, str):
            if part in ('"', "'"):
                tokens.append(("t", part, False))
                need_space = False
            elif part and part[0] in ",.?!'" and tokens:
                tokens.append(("t", part, False))
                need_space = True
            else:
                if need_space:
                    tokens.append(("sp",))
                tokens.append(("t", part, False))
                need_space = True
        else:
            raise ValueError(part)
    return tokens


def new_doc():
    doc = Document()
    for section in doc.sections:
        section.top_margin = Cm(1.8)
        section.bottom_margin = Cm(1.8)
        section.left_margin = Cm(2.0)
        section.right_margin = Cm(2.0)
    return doc


def write_header(doc, title_en, title_zh, meta):
    p = add_para(doc, spacing_after=4, align=WD_ALIGN_PARAGRAPH.CENTER)
    add_text(p, title_en, size=TITLE_EN, color=EN_BLUE, bold=True)

    p = add_para(doc, spacing_after=6, align=WD_ALIGN_PARAGRAPH.CENTER)
    add_text(p, title_zh, size=TITLE_ZH, color=ZH_GRAY, name_en="微软雅黑", name_zh="微软雅黑")

    p = add_para(doc, spacing_after=14, align=WD_ALIGN_PARAGRAPH.CENTER)
    add_text(p, meta, size=9, color=MUTED, name_en="微软雅黑", name_zh="微软雅黑")

    p = add_para(doc, spacing_after=4)
    add_text(p, "朗读标记：", size=10, color=BLACK, bold=True, name_en="微软雅黑", name_zh="微软雅黑")
    add_text(p, "英文加粗", size=10, color=EN_BLUE, bold=True)
    add_text(p, " = 重读　", size=10, color=BLACK, name_en="微软雅黑", name_zh="微软雅黑")
    add_mark(p, "‿")
    add_text(p, " 连读（仅辅音收尾+元音开头）　", size=10, color=BLACK, name_en="微软雅黑", name_zh="微软雅黑")
    add_mark(p, "/")
    add_text(p, " 短停　", size=10, color=BLACK, name_en="微软雅黑", name_zh="微软雅黑")
    add_mark(p, "//")
    add_text(p, " 长停　", size=10, color=BLACK, name_en="微软雅黑", name_zh="微软雅黑")
    add_mark(p, "↑")
    add_text(p, " 升调　", size=10, color=BLACK, name_en="微软雅黑", name_zh="微软雅黑")
    add_mark(p, "↓")
    add_text(p, " 降调", size=10, color=BLACK, name_en="微软雅黑", name_zh="微软雅黑")

    p = add_para(doc, spacing_after=12)
    add_text(
        p,
        "说明：同一处不重复标升降；问句组内前问↑、末问↓。",
        size=9,
        color=MUTED,
        name_en="微软雅黑",
        name_zh="微软雅黑",
    )


def write_wordcount_note(doc, n):
    p = add_para(doc, spacing_after=4)
    add_text(
        p,
        f"（纯英文单词约 {n} 个；请用孩子真实语速计时，必要时再微调。）",
        size=9,
        color=MUTED,
        name_en="微软雅黑",
        name_zh="微软雅黑",
    )


def write_training(doc, emotions, body, keywords_en, keywords_zh):
    write_section_title(doc, "一、情绪设计")
    for line in emotions:
        write_body_bullet(doc, line)

    write_section_title(doc, "二、肢体动作")
    for line in body:
        write_body_bullet(doc, line)

    write_section_title(doc, "三、关键词串联故事")
    write_body_bullet(doc, keywords_en)
    write_body_bullet(doc, keywords_zh)

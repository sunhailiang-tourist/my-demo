#!/usr/bin/env python3
"""Generate Speech 1 DOCX: A Question from the Sea"""

from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = "/Users/sunhailiang/sunhailiang/my-demo/car_app/演讲稿生成/第一篇_A_Question_from_the_Sea_讨论版.docx"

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
    """tokens: ('t', text, stress?) | ('m', mark) | ('sp',)"""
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
    """Helper: build tokens. Words as str; stress as ('*', 'word'); marks as ('/',) ('//',) ('↑',) ('↓',) ('‿',)."""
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
                if part == '"' and need_space:
                    # opening or closing quote: attach closely
                    tokens.append(("t", part, False))
                    # if previous was word-like, this is closing; keep space for next
                    # heuristic: after closing quote, need space; after opening, no space
                    # opening when previous token ends sentence start — treat " after space/pause as opening
                    need_space = False  # next word sticks: "Where
                else:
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


def build():
    doc = Document()
    for section in doc.sections:
        section.top_margin = Cm(1.8)
        section.bottom_margin = Cm(1.8)
        section.left_margin = Cm(2.0)
        section.right_margin = Cm(2.0)

    # Title
    p = add_para(doc, spacing_after=4, align=WD_ALIGN_PARAGRAPH.CENTER)
    add_text(p, "A Question from the Sea", size=TITLE_EN, color=EN_BLUE, bold=True)

    p = add_para(doc, spacing_after=6, align=WD_ALIGN_PARAGRAPH.CENTER)
    add_text(p, "大海带来的一个问题", size=TITLE_ZH, color=ZH_GRAY, name_en="微软雅黑", name_zh="微软雅黑")

    p = add_para(doc, spacing_after=14, align=WD_ALIGN_PARAGRAPH.CENTER)
    add_text(
        p,
        "主稿终审版 · 约130词 · 目标朗读80–85秒（赛制90秒）· 赣榆海边 · 致知主线",
        size=9,
        color=MUTED,
        name_en="微软雅黑",
        name_zh="微软雅黑",
    )

    # Legend — no “符号不必读出” sentence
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

    # 1
    write_en_line(
        doc,
        L(
            "Last", ("*", "summer"), ",",
            "by", "the", ("*", "Yellow"), ("*", "Sea"),
            "in", ("*", "Ganyu"), ("/",),
            "I", ("*", "watched"), "the", ("*", "waves"),
            "rush", ("‿",), "onto", "the", ("*", "sand"), ",",
            "then", ("*", "quietly"), "slip", ("‿",), ("*", "away"), ("↓",),
        ),
    )
    write_zh_line(doc, "去年夏天，在赣榆的黄海边，我看着海浪冲上沙滩，又悄悄退回海里。")

    # 2 — 前问↑、末问↓；不在↑后再叠↓
    write_en_line(
        doc,
        L(
            "I", ("*", "asked"), ("*", "myself"), ",", ("/",),
            '"', ("*", "Where"), "do", "the", ("*", "waves"), ("*", "go"), ("↑",), "?",
            ("*", "Why"), "do", "they", ("*", "always"), "come", ("*", "back"), ("↓",), '?"',
        ),
    )
    write_zh_line(doc, "我问自己：“海浪去了哪里？为什么它们总是会回来？”")

    # 3
    write_en_line(
        doc,
        L(
            "That", ("*", "question"), "stayed", ("‿",), "in", "my", ("*", "mind"),
            "like", ("‿",), "a", ("*", "small"), ("*", "shell"),
            "in", "my", ("*", "pocket"), ("↓",),
        ),
    )
    write_zh_line(doc, "这个问题一直留在我心里，像口袋里的一枚小贝壳。")

    # 4
    write_en_line(
        doc,
        L(
            "I", ("*", "listened"), ("*", "carefully"), ("/",),
            "I", "looked", "for", ("*", "answers"), "in", ("*", "books"), ("/",),
            "I", "even", ("*", "asked"), "my", ("*", "father"), ("↓",),
        ),
    )
    write_zh_line(doc, "我仔细听，在书里找答案，甚至还问了爸爸。")

    # 5
    write_en_line(
        doc,
        L(
            "Then", ("‿",), "I", "learned", "about", "the", ("*", "tide"), ("//",),
            "how", "the", ("*", "moon"), "pulls", "the", ("*", "sea"), ",",
            "and", "how", "the", ("*", "sea"), ("*", "answers"), ("↓",),
        ),
    )
    write_zh_line(doc, "后来我了解了潮汐——月亮怎样拉动大海，大海又怎样回应。")

    # 6
    write_en_line(
        doc,
        L(
            ("*", "Suddenly"), ("/",),
            "the", ("*", "ocean"), "was", "no", ("*", "longer"),
            ("*", "just"), ("*", "blue"), ("*", "water"), ("↓",),
            "It", ("*", "became"), ("‿",), "a", ("*", "teacher"),
            "without", ("*", "walls"), ("↓",),
        ),
    )
    write_zh_line(doc, "突然间，大海不再只是蓝色的水，它变成了一位没有围墙的老师。")

    # 7
    write_en_line(
        doc,
        L(
            ("*", "So"), ("*", "now"), ",",
            "when", ("‿",), "I", "stand", "by", "the", ("*", "sea"), ",",
            "I", "don't", "only", "enjoy", "the", ("*", "wind"), ("↓",),
        ),
    )
    write_zh_line(doc, "所以现在，当我站在海边，我不只是享受海风。")

    # 8
    write_en_line(
        doc,
        L(
            "I", ("*", "listen"), ",", "I", ("*", "think"), ",", "and", ("‿",), "I", ("*", "speak"), ("//",),
            "letting", ("*", "one"), ("*", "question"), "from", "the", ("*", "sea"),
            ("*", "grow"), "into", ("‿",), "a", ("*", "young"), ("*", "voice"),
            "that", "seeks", ("*", "truth"),
            "and", "takes", ("*", "action"), ("↓",),
        ),
        spacing_after=2,
    )
    write_zh_line(doc, "我倾听，我思考，我也发声——让大海带来的一个问题，长成求真、行动的少年之声。", spacing_after=6)

    p = add_para(doc, spacing_after=4)
    add_text(
        p,
        "（纯英文单词约 130 个；请用孩子真实语速计时，必要时再微调。）",
        size=9,
        color=MUTED,
        name_en="微软雅黑",
        name_zh="微软雅黑",
    )

    write_section_title(doc, "一、情绪设计")
    write_body_bullet(doc, "疑惑：说 “Where do the waves go? Why do they always come back?” —— 眉头轻皱，像真的在问。")
    write_body_bullet(doc, "思考：说 “That question stayed in my mind…” 与找答案三句 —— 稍慢，像在回忆。")
    write_body_bullet(doc, "惊喜：说 “Suddenly… a teacher without walls.” —— 眼睛亮一点，嘴角上扬。")
    write_body_bullet(doc, "坚定：最后 “I listen, I think, and I speak… young voice…” —— 声音稳，像把问题轻轻交给未来，不喊口号。")

    write_section_title(doc, "二、肢体动作")
    write_body_bullet(doc, "站姿：双脚与肩同宽，肩放松，身体正向镜头；不要左右晃。")
    write_body_bullet(doc, "眼神：开场看镜头中心；问句时可微微抬头像看海；结尾再次直视镜头。")
    write_body_bullet(doc, "手势：① waves rush —— 右手向前轻轻一推再收回；② small shell —— 双手在胸前做小捧状；③ listen / think / speak —— 指耳→指头→手掌向前打开。动作小而清楚，不要连续比划。")

    write_section_title(doc, "三、关键词串联故事")
    write_body_bullet(doc, "Ganyu waves → Where / Why → shell in mind → listen · books · father → tide · moon → teacher without walls → listen · think · speak → young voice")
    write_body_bullet(doc, "中文串记：赣榆海浪 → 去哪/为何回来 → 心里小贝壳 → 听·书·问爸 → 潮汐月亮 → 没有围墙的老师 → 听想说 → 问题长成少年之声")

    doc.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    build()
